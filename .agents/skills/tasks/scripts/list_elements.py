# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml>=6,<7", "pydbml>=1.1,<2"]
# ///
"""列出這次迭代的 Plan 要做出來的介面元素,錨點的寫法和 tasks.md 的 ⚙ 一致。

Truth(<專案根目錄>/specs/truth)是整個專案累積的,裡面大部分是別次迭代的元素;這次動到哪些,以 Plan 的 truth-changes.md 為準。
讀 specs/truth/contracts/ 底下的 *.asyncapi.yaml、*.openapi.yaml 與 specs/truth/data/ 底下的 *.dbml(Truth 的檔寫成 `specs/truth/…`),
Plan 的 ui*/ 底下的 *.html 與 *.css、deploy/ 底下(含子資料夾)的 compose.yaml、*.conf 與 Dockerfile(Plan 的檔寫成相對於 Plan 資料夾的路徑)。

輸出分成兩類:
  required  每一個都要出現在 tasks.md 某個 phase 或 Setup 任務的 ⚙(`§ 全檔` 不算),規則與 check_tasks.py 的介面覆蓋相同:
            truth-changes.md 裡 Truth 檔在 contracts/ 或 data/ 的每一列(ADD、MODIFY、DELETE,帶 action 與 basis),
            Plan 的 compose services、反向代理的 location,加上各 dsl.md「介面來源」表來源是「正式」的列點名、
            在這次 Plan 的原型(ui*/)裡找得到的元素(整列反引號裡的字串依序試原樣、`operations.<字串>`、`[data-state="<字串>"]`)
  anchors   可以拿來當 ⚙ 的錨點、不強制覆蓋:清單沒有登記的 operation、path、Table(別次迭代做好的),schema、message、channel、servers、
            DBML 欄位、沒被點名的原型 data-state、#id 與 .class、CSS 的 :root 與 @media、compose 服務底下的欄位、Dockerfile 指令
另外輸出 feature_files:清單登記的每個 Feature File(`features/<端點>/<檔名>.feature`)與它的列,以及 Plan 的 `features/acceptance/` 底下的檔;
dsl_changes:清單在各端點 dsl.md 登記的列。這兩項決定 tasks.md 要排哪些 phase、哪些既有的 Step Definition 要跟著改。
結果以 JSON 寫到 stdout;找不到任何規格檔與清單的列時 exit code 是 1,輸入有錯時是 2。
"""

import argparse
import json
import re
import sys
from pathlib import Path

import yaml
from pydbml import PyDBML

HTTP_METHODS = {"get", "put", "post", "delete", "patch", "head", "options", "trace"}
DATA_STATE = re.compile(r'data-state="([^"]+)"')
HTML_ID = re.compile(r'\bid="([^"]+)"')
HTML_CLASS = re.compile(r'\bclass="([^"]+)"')
CSS_AT_MEDIA = re.compile(r"(@media[^{]+?)\s*\{")
NGINX_LOCATION = re.compile(r"^\s*location\s+([^{]+?)\s*\{", re.MULTILINE)
DOCKER_INSTRUCTION = re.compile(r"^\s*([A-Z]+)\s", re.MULTILINE)
TABLE_ROW = re.compile(r"^\|(.*)\|\s*$")
BACKTICK = re.compile(r"`([^`]+)`")
TRUTH = "specs/truth"
ACTIONS = ["ADD", "MODIFY", "DELETE"]
CHANGE_COLUMNS = ["Truth 檔", "元素", "動作", "登記者", "依據"]


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        print(f"錯誤: {path} 不是 UTF-8 編碼。請把它轉存成 UTF-8 再執行。", file=sys.stderr)
        sys.exit(2)


def read_yaml(path: Path) -> dict:
    try:
        data = yaml.safe_load(read_text(path))
    except yaml.YAMLError as error:
        print(f"錯誤: {path} 不是合法的 YAML:{error}。請先修好這個檔再執行。", file=sys.stderr)
        sys.exit(2)
    return data if isinstance(data, dict) else {}


def read_dbml(path: Path) -> list:
    """回傳 pydbml 解析出的表;引號裡的 `{}` 與 note_id 這類欄位名稱交給解析器判斷,不自己切字串。"""
    try:
        return PyDBML(read_text(path)).tables
    except Exception as error:  # pydbml 的語法與參照錯誤種類很多,一律當成解析不了
        print(f"錯誤: {path} 不是 pydbml 解析得了的 DBML:{error}。請先回 data-plan 修好這個檔再執行。", file=sys.stderr)
        sys.exit(2)


def table_name(table) -> str:
    """和 DBML 原文的寫法一致:預設的 public schema 不寫出來。"""
    return table.name if table.schema == "public" else f"{table.schema}.{table.name}"


def collect(plan: Path, truth: Path) -> tuple[list[dict], list[dict]]:
    """回傳一定要覆蓋的(Plan 的部署元素;清單與 dsl.md 點名的另外算)與可以當錨點的元素。"""
    required: list[dict] = []
    anchors: list[dict] = []

    def add(bucket: list[dict], path: Path, anchor: str, kind: str) -> None:
        name = f"{TRUTH}/{path.relative_to(truth).as_posix()}" if path.is_relative_to(truth) else path.relative_to(plan).as_posix()
        item = {"file": name, "anchor": anchor, "kind": kind}
        if item not in bucket:
            bucket.append(item)

    contracts = truth / "contracts"
    for path in sorted(contracts.rglob("*.asyncapi.yaml")) + sorted(contracts.rglob("*.asyncapi.yml")):
        data = read_yaml(path)
        for name in data.get("operations") or {}:
            add(anchors, path, f"operations.{name}", "asyncapi-operation")
        for name in (data.get("components") or {}).get("schemas") or {}:
            add(anchors, path, f"components.schemas.{name}", "schema")
        for name in (data.get("components") or {}).get("messages") or {}:
            add(anchors, path, f"components.messages.{name}", "message")
        for name, channel in (data.get("channels") or {}).items():
            add(anchors, path, f"channels.{name}", "channel")
            if isinstance(channel, dict) and "address" in channel:
                add(anchors, path, f"channels.{name}.address", "channel")
        if "servers" in data:
            add(anchors, path, "servers", "servers")
        if isinstance(data.get("info"), dict) and "description" in data["info"]:
            add(anchors, path, "info.description", "info")

    for path in sorted(contracts.rglob("*.openapi.yaml")) + sorted(contracts.rglob("*.openapi.yml")):
        data = read_yaml(path)
        for route, item in (data.get("paths") or {}).items():
            for method in item or {}:
                if method.lower() in HTTP_METHODS:
                    add(anchors, path, f"paths.{route}.{method.lower()}", "openapi-operation")
        for name in (data.get("components") or {}).get("schemas") or {}:
            add(anchors, path, f"components.schemas.{name}", "schema")
        if "servers" in data:
            add(anchors, path, "servers", "servers")

    for path in sorted((truth / "data").rglob("*.dbml")):
        for table in read_dbml(path):
            add(anchors, path, f"Table {table_name(table)}", "dbml-table")
            for column in table.columns:
                add(anchors, path, f"Table {table_name(table)}.{column.name}", "dbml-column")

    for folder in sorted(p for p in plan.glob("ui*") if p.is_dir()):
        for path in sorted(folder.glob("*.html")):
            text = read_text(path)
            for state in DATA_STATE.findall(text):
                add(anchors, path, f'[data-state="{state}"]', "prototype-state")
            for element_id in HTML_ID.findall(text):
                add(anchors, path, f"#{element_id}", "prototype-id")
            for classes in HTML_CLASS.findall(text):
                for name in classes.split():
                    add(anchors, path, f".{name}", "prototype-class")
        for path in sorted(folder.glob("*.css")):
            text = read_text(path)
            if re.search(r":root\s*\{", text):
                add(anchors, path, ":root", "css")
            for media in CSS_AT_MEDIA.findall(text):
                add(anchors, path, " ".join(media.split()), "css")

    deploy = plan / "deploy"
    compose_names = {"compose.yaml", "compose.yml", "docker-compose.yaml", "docker-compose.yml"}
    for path in sorted(p for p in deploy.rglob("*") if p.name in compose_names and p.is_file()):
        for service, body in (read_yaml(path).get("services") or {}).items():
            add(required, path, f"services.{service}", "compose-service")
            for key in body or {}:
                add(anchors, path, f"services.{service}.{key}", "compose-field")
    for path in sorted(deploy.rglob("*.conf")):
        for location in NGINX_LOCATION.findall(read_text(path)):
            add(required, path, f"location {' '.join(location.split())}", "proxy-location")
    for path in sorted(deploy.rglob("Dockerfile*")):
        for instruction in DOCKER_INSTRUCTION.findall(read_text(path)):
            add(anchors, path, instruction, "dockerfile")
    return required, anchors


def table_cells(line: str) -> list[str] | None:
    """把一列 Markdown 表格切成儲存格;反引號裡的 `|` 不切。分隔列與非表格列回傳 None。"""
    match = TABLE_ROW.match(line.strip())
    if not match:
        return None
    cells, current, in_code = [], "", False
    for char in match.group(1):
        if char == "`":
            in_code = not in_code
        if char == "|" and not in_code:
            cells.append(current.strip())
            current = ""
        else:
            current += char
    cells.append(current.strip())
    if all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
        return None
    return cells


def read_changes(plan: Path) -> list[dict]:
    """回傳 Plan 的 truth-changes.md 每一列:path(相對於 specs/truth)、element、action、owner、basis(依據的編號)。
    列的格式與 git 的比對由 check_truth_changes.py 負責;這裡遇到看不懂的列就停下來。"""
    path = plan / "truth-changes.md"
    if not path.is_file():
        print(f"錯誤: 找不到 {path}。--plan 要給 Plan 資料夾(裡面有 spec.md 與 truth-changes.md);truth-changes.md 由 specify 建立。", file=sys.stderr)
        sys.exit(2)
    rows: list[dict] = []
    for number, line in enumerate(read_text(path).splitlines(), start=1):
        if not line.strip().startswith("|"):
            continue
        cells = table_cells(line)
        if not cells or cells == CHANGE_COLUMNS:
            continue
        if len(cells) != len(CHANGE_COLUMNS) or cells[2] not in ACTIONS:
            print(f"錯誤: {path} 第 {number} 行不是「{'、'.join(CHANGE_COLUMNS)}」五欄、動作是 {'、'.join(ACTIONS)} 之一的列:{line.strip()}。"
                  "請先跑 check_truth_changes.py,照它的結果回上游修好清單再執行。", file=sys.stderr)
            sys.exit(2)
        rows.append({"path": cells[0].strip("`"), "element": cells[1], "action": cells[2], "owner": cells[3],
                     "basis": [part.strip() for part in cells[4].split("、")]})
    return rows


def named_anchor(anchor: str) -> bool:
    """dsl.md 點名時能比對的錨點:有 #、.、[、空白、: 或 @ 的才算,單純的 HTML 標籤名與 Dockerfile 指令不算。"""
    return any(mark in anchor for mark in "#.[ :@")


def resolve_spec_path(token: str, known: dict[str, set[str]], package_name: str, previous: str | None) -> str | None:
    """把 dsl.md 依據欄的路徑(`specs/plans/<這次的 Plan>/ui/room.html`,或接在後面只寫檔名的 `game.html`)對到這次 Plan 裡的原型與部署檔;
    指到 specs/truth 或別次 Plan 的檔回傳 None(Truth 的元素要不要覆蓋,看變更清單)。"""
    token = token.strip()
    marker = f"{package_name}/"
    if marker in token:
        token = token.split(marker, 1)[1]
    elif token.startswith("specs/"):
        return None
    if token in known and not token.startswith(TRUTH + "/"):
        return token
    if previous and "/" in previous and "/" not in token:
        sibling = previous.rsplit("/", 1)[0] + "/" + token
        if sibling in known:
            return sibling
    return None


def dsl_named(dsl_files: list[Path], package_name: str, known: dict[str, set[str]]) -> set[tuple[str, str]]:
    """回傳各 dsl.md「介面來源」表裡,來源是「正式」的列點名、在這次 Plan 的原型與部署檔裡找得到的 (檔案, 錨點)。"""
    named: set[tuple[str, str]] = set()
    for dsl in dsl_files:
        in_table = False
        for line in read_text(dsl).splitlines():
            if line.startswith("## "):
                in_table = line.strip() == "## 介面來源"
                continue
            cells = table_cells(line) if in_table else None
            if not cells or len(cells) < 3 or cells[1] != "正式":
                continue
            files: list[str] = []
            previous: str | None = None
            for token in BACKTICK.findall(cells[2]):
                resolved = resolve_spec_path(token, known, package_name, previous)
                if resolved:
                    files.append(resolved)
                    previous = resolved
            tokens = BACKTICK.findall(" | ".join(cells))
            for file in files:
                for token in tokens:
                    for candidate in (token, f"operations.{token}", f'[data-state="{token}"]'):
                        if candidate in known[file] and named_anchor(candidate):
                            named.add((file, candidate))
                            break
    return named


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--plan", required=True, type=Path, help="Plan 資料夾的路徑(spec.md、truth-changes.md 所在的資料夾),例如 specs/plans/004-chat-after-start")
    parser.add_argument("--repo", type=Path, help="專案根目錄(底下有 specs/truth);省略時用 Plan 資料夾往上三層")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    if not (args.plan / "spec.md").is_file():
        print(f"錯誤: {args.plan} 底下沒有 spec.md。--plan 要給 Plan 資料夾(spec.md 所在的資料夾),例如 specs/plans/004-chat-after-start。", file=sys.stderr)
        return 2
    plan = args.plan.resolve()
    repo = args.repo.resolve() if args.repo else plan.parents[2] if len(plan.parents) > 2 else plan
    truth = repo / TRUTH
    if not truth.is_dir():
        print(f"錯誤: 找不到 {truth}。--repo 要給專案根目錄(底下有 specs/truth);Plan 不在 <專案根目錄>/specs/plans/ 底下時一定要給。", file=sys.stderr)
        return 2

    changes = read_changes(plan)
    required, anchors = collect(plan, truth)
    known: dict[str, set[str]] = {}
    for item in required + anchors:
        known.setdefault(item["file"], set()).add(item["anchor"])
    dsl_files = sorted((truth / "features").glob("*/dsl.md")) + sorted((plan / "features").rglob("dsl.md"))
    named = dsl_named(dsl_files, plan.name, known)
    for item in [a for a in anchors if (a["file"], a["anchor"]) in named]:
        anchors.remove(item)
        required.append({**item, "kind": item["kind"] + "(dsl.md 點名)"})

    feature_files: dict[str, list[dict]] = {}
    dsl_changes: list[dict] = []
    for row in changes:
        entry = {"element": row["element"], "action": row["action"], "basis": row["basis"]}
        if row["path"].startswith(("contracts/", "data/")):
            name = f"{TRUTH}/{row['path']}"
            anchor = row["element"].strip().strip("`")
            for item in [a for a in anchors if a["file"] == name and a["anchor"] == anchor]:
                anchors.remove(item)
            required.append({"file": name, "anchor": anchor, "kind": "變更清單", "action": row["action"], "basis": row["basis"]})
        elif row["path"].startswith("features/") and row["path"].endswith(".feature"):
            feature_files.setdefault(row["path"], []).append(entry)
        elif row["path"].startswith("features/") and row["path"].endswith("/dsl.md"):
            dsl_changes.append({"file": f"{TRUTH}/{row['path']}", **entry})
    acceptance = plan / "features" / "acceptance"
    for path in sorted(acceptance.rglob("*.feature")) if acceptance.is_dir() else []:
        feature_files.setdefault("features/acceptance/" + path.relative_to(acceptance).as_posix(), [])
    if not required and not anchors and not feature_files:
        print(
            f"錯誤: {plan / 'truth-changes.md'} 沒有任何列,{truth} 的 contracts/、data/ 與 {plan} 的 ui*/、deploy/、features/acceptance/ 也找不到任何檔。"
            "請確認 --plan 與 --repo,以及上游的 Skill 是否已經改完 Truth 並登記。",
            file=sys.stderr,
        )
        return 1

    counts: dict[str, int] = {}
    for item in required:
        counts[item["kind"]] = counts.get(item["kind"], 0) + 1
    print(f"必須覆蓋的介面元素 {len(required)} 個,可當錨點的 {len(anchors)} 個,這次範圍的 Feature File {len(feature_files)} 個", file=sys.stderr)
    json.dump(
        {"plan": str(args.plan), "repo": str(repo), "required_counts": counts, "required": required,
         "feature_files": feature_files, "dsl_changes": dsl_changes, "anchors": anchors},
        sys.stdout,
        ensure_ascii=False,
        indent=2,
    )
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
