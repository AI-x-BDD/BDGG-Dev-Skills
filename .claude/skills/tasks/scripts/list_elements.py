# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml>=6,<7", "pydbml>=1.1,<2"]
# ///
"""列出一個 spec package 裡規格檔的每一個介面元素,錨點的寫法和 tasks.md 的 ⚙ 一致。

讀 contracts/ 底下的 *.asyncapi.yaml、*.openapi.yaml、*.dbml,prototype*/ 底下的 *.html 與 *.css,
deploy/ 底下(含子資料夾)的 compose.yaml、*.conf 與 Dockerfile。

輸出分成兩類:
  required  每一個都要出現在 tasks.md 某個 phase 或 Setup 任務的 ⚙(`§ 全檔` 不算),規則與 check_tasks.py 的介面覆蓋相同:
            AsyncAPI 的 operations、OpenAPI 的 path + method、DBML 的 Table、compose 的 services、反向代理的 location,
            加上 features/ 各 dsl.md「介面來源」表來源是「正式」的列點名、在規格檔裡找得到的元素
            (整列反引號裡的字串依序試原樣、`operations.<字串>`、`[data-state="<字串>"]`)
  anchors   可以拿來當 ⚙ 的錨點、不強制覆蓋:schema、channel、servers、DBML 欄位、沒被點名的原型 data-state、#id 與 .class、
            CSS 的 :root 與 @media、compose 服務底下的欄位、Dockerfile 指令
結果以 JSON 寫到 stdout;spec package 裡找不到任何規格檔時 exit code 是 1。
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


def collect(package: Path) -> tuple[list[dict], list[dict]]:
    required: list[dict] = []
    anchors: list[dict] = []

    def add(bucket: list[dict], path: Path, anchor: str, kind: str) -> None:
        item = {"file": path.relative_to(package).as_posix(), "anchor": anchor, "kind": kind}
        if item not in bucket:
            bucket.append(item)

    contracts = package / "contracts"
    for path in sorted(contracts.glob("*.asyncapi.yaml")) + sorted(contracts.glob("*.asyncapi.yml")):
        data = read_yaml(path)
        for name in data.get("operations") or {}:
            add(required, path, f"operations.{name}", "asyncapi-operation")
        for name in (data.get("components") or {}).get("schemas") or {}:
            add(anchors, path, f"components.schemas.{name}", "schema")
        for name, channel in (data.get("channels") or {}).items():
            add(anchors, path, f"channels.{name}", "channel")
            if isinstance(channel, dict) and "address" in channel:
                add(anchors, path, f"channels.{name}.address", "channel")
        if "servers" in data:
            add(anchors, path, "servers", "servers")
        if isinstance(data.get("info"), dict) and "description" in data["info"]:
            add(anchors, path, "info.description", "info")

    for path in sorted(contracts.glob("*.openapi.yaml")) + sorted(contracts.glob("*.openapi.yml")):
        data = read_yaml(path)
        for route, item in (data.get("paths") or {}).items():
            for method in item or {}:
                if method.lower() in HTTP_METHODS:
                    add(required, path, f"paths.{route}.{method.lower()}", "openapi-operation")
        for name in (data.get("components") or {}).get("schemas") or {}:
            add(anchors, path, f"components.schemas.{name}", "schema")
        if "servers" in data:
            add(anchors, path, "servers", "servers")

    for path in sorted(contracts.glob("*.dbml")):
        for table in read_dbml(path):
            add(required, path, f"Table {table_name(table)}", "dbml-table")
            for column in table.columns:
                add(anchors, path, f"Table {table_name(table)}.{column.name}", "dbml-column")

    for folder in sorted(p for p in package.glob("prototype*") if p.is_dir()):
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

    deploy = package / "deploy"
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


def named_anchor(anchor: str) -> bool:
    """dsl.md 點名時能比對的錨點:有 #、.、[、空白、: 或 @ 的才算,單純的 HTML 標籤名與 Dockerfile 指令不算。"""
    return any(mark in anchor for mark in "#.[ :@")


def resolve_spec_path(token: str, known: dict[str, set[str]], package_name: str, previous: str | None) -> str | None:
    """把 dsl.md 依據欄的路徑(`specs/<功能>/prototype/room.html`,或接在後面只寫檔名的 `game.html`)對到 spec package 裡的規格檔;
    指到別的 spec package 的檔回傳 None。"""
    token = token.strip()
    marker = f"{package_name}/"
    if marker in token:
        token = token.split(marker, 1)[1]
    elif token.startswith("specs/"):
        return None
    if token in known:
        return token
    if previous and "/" in previous and "/" not in token:
        sibling = previous.rsplit("/", 1)[0] + "/" + token
        if sibling in known:
            return sibling
    return None


def dsl_named(features: Path, package_name: str, known: dict[str, set[str]]) -> set[tuple[str, str]]:
    """回傳 features/ 各 dsl.md「介面來源」表裡,來源是「正式」的列點名、在 spec package 的規格檔裡找得到的 (檔案, 錨點)。"""
    named: set[tuple[str, str]] = set()
    for dsl in sorted(features.rglob("dsl.md")):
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
    parser.add_argument("--package", required=True, type=Path, help="spec package 的路徑(spec.md 所在的資料夾)")
    parser.add_argument("--features", type=Path, help="features/ 資料夾的路徑(讀各端點 dsl.md 的「介面來源」表);省略時用 <spec package>/features")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    if not (args.package / "spec.md").is_file():
        print(f"錯誤: {args.package} 底下沒有 spec.md。--package 要給 spec.md 所在的資料夾。", file=sys.stderr)
        return 2

    required, anchors = collect(args.package)
    features = args.features or args.package / "features"
    if args.features and not features.is_dir():
        print(f"錯誤: 找不到 {features}。--features 要給 features/ 資料夾的路徑。", file=sys.stderr)
        return 2
    if features.is_dir():
        known: dict[str, set[str]] = {}
        for item in required + anchors:
            known.setdefault(item["file"], set()).add(item["anchor"])
        named = dsl_named(features, args.package.resolve().name, known)
        for item in [a for a in anchors if (a["file"], a["anchor"]) in named]:
            anchors.remove(item)
            required.append({**item, "kind": item["kind"] + "(dsl.md 點名)"})
    if not required and not anchors:
        print(
            f"錯誤: {args.package} 底下找不到任何規格檔。請確認 contracts/、prototype*/、deploy/ 是否在這個資料夾裡。",
            file=sys.stderr,
        )
        return 1

    counts: dict[str, int] = {}
    for item in required:
        counts[item["kind"]] = counts.get(item["kind"], 0) + 1
    print(f"必須覆蓋的介面元素 {len(required)} 個,可當錨點的 {len(anchors)} 個", file=sys.stderr)
    json.dump(
        {"package": str(args.package), "required_counts": counts, "required": required, "anchors": anchors},
        sys.stdout,
        ensure_ascii=False,
        indent=2,
    )
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
