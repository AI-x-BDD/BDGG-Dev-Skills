# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml>=6,<7", "pydbml>=1.1,<2"]
# ///
"""檢查一份 tasks.md 的錨點與介面覆蓋。

檢查項目:
  任務編號      T 編號依數字排序後從 T001 起不跳號、不重複,檔案裡的先後不限(補任務時新編號放進所屬的節);一個編號可以拆成帶小寫字尾的子任務(T003a、T003b,跨 repo 各一個),
                字尾從 a 起連續,拆了就不再同時寫不帶字尾的同號任務
  錨點          每個 ⚙ 與 📎 的引用都寫成 `檔案` § 錨點,不只寫檔名
  ⚙ 錨點存在    ⚙ 指到的規格檔在 spec package 裡,錨點(operation、path、schema、Table、data-state、#id、.class、
                services、location、Dockerfile 指令、CSS)在那個檔裡找得到;`§ 全檔` 代表整個檔
  📎 編號存在   📎 引用 spec.md 的 FR / NFR / SC、research.md 的 R、plan.md 的 Q 時,這些編號在那份文件裡找得到
  介面覆蓋      規格檔裡必須覆蓋的每個介面元素(與 list_elements.py 的 required 相同)都出現在某一張介面覆蓋表,
                那一列的實作欄與測試欄都有任務,表上的任務都存在,而且它的 ⚙ 列了那一列的元素
                (AsyncAPI operation 的訊息 payload 指到的 schema 也算列了那個 operation)
  SC 量測       spec.md 的每一條 SC 都在 `## SC 量測` 表上,量測任務存在,量測條件有寫
  步驟標記      [US<k>] 與 [G] 的任務都標了 🔴 /bdd Red、🟢 /bdd Green、🔵 /bdd Refactor、📏 量測 其中一種;
                不標步驟的任務只在 Setup
  紅綠成對      features/ 每個 `@案例ID`(acceptance 資料夾裡是 `@旅程N`)都有同一個三位數的 a(🔴)與 b(🟢),兩個的 🧪 都只指到這個案例
  量測任務      features/ 裡每個只帶 `@人工` 標籤的案例,都有一個 📏 任務的 🧪 指到它
  重構任務      每個有 🟢 任務的節(### 標題,沒有 ### 時是整個 phase),最後一個 🟢 之後有一個 🔵;補任務時節尾可以再接
                一組 🟢 與一個 🔵,每個 🔵 前面都要有還沒重構過的 🟢
  🧪 引用       🔴、🟢、🔵、📏 任務都有 🧪,寫成 `檔案` § 案例:`features/<端點>/<檔名>.feature` § @案例ID(X~Y 展開成範圍),
                或 `spec.md` § SC-編號 / NFR-編號;引用的 Feature File 與案例 ID 都在 features/ 裡,SC、NFR 都在 spec.md 裡
  Step Definition 與指令
                每個 🔴 任務以反引號寫出 Step Definition 檔(路徑含 step);🔴 與 🟢 任務的描述都寫出 `@案例ID` 與 🧪 的 Feature File 路徑
結果以 JSON 寫到 stdout;有任何一項不過時 exit code 是 1。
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
HTML_TAG = re.compile(r"<([a-z][a-z0-9]*)\b")
CSS_AT_MEDIA = re.compile(r"(@media[^{]+?)\s*\{")
NGINX_LOCATION = re.compile(r"^\s*location\s+([^{]+?)\s*\{", re.MULTILINE)
DOCKER_INSTRUCTION = re.compile(r"^\s*([A-Z]+)\s", re.MULTILINE)

TASK_LINE = re.compile(r"^- \[[ xX]\] T(\d{3}[a-z]?)\b")
SUB_LINE = re.compile(r"^\s+- (⚙|📎) (.*)$")
FLASK_LINE = re.compile(r"^\s+- 🧪 (.*)$")
STORY = re.compile(r"\[(US\d+|G)\]")
STEP = re.compile(r"\] (🔴 /bdd Red|🟢 /bdd Green|🔵 /bdd Refactor|📏 量測)")
STEP_NAMES = {"🔴 /bdd Red": "red", "🟢 /bdd Green": "green", "🔵 /bdd Refactor": "refactor", "📏 量測": "measure"}
CASE_ID = r"(?:US\d+-[A-Z]+-\d{2,3}|旅程\d+|SC-\d{3}|NFR-\d{3})"
CASE_TAG = re.compile(r"US\d+-[A-Z]+-\d{2,3}|旅程\d+")
CASE_REF = re.compile(rf"@?({CASE_ID})(?:\s*~\s*@?({CASE_ID}))?")
TAG_TOKEN = re.compile(r"@(\S+)")
PHASE_HEADING = re.compile(r"^## Phase \d+:\s*(.*)$")
REFERENCE = re.compile(r"^`([^`]+)`\s*§\s*(.+)$")
COVERAGE_HEADING = re.compile(r"^### 介面覆蓋[((](.+?)[))]")
SC_HEADING = re.compile(r"^## SC 量測")
SC_ROW = re.compile(r"^\| (SC-\d{3}) \| (.*?) \| (.*?) \|$")
COVERAGE_ROW = re.compile(r"^\| (`.+?) \| (.*?) \| (.*?) \|$")
TASK_ID = re.compile(r"T(\d{3}[a-z]?)(?![A-Za-z0-9])")
SPEC_ID = re.compile(r"\b((?:FR|NFR|SC)-\d{3})\b")
RESEARCH_ID = re.compile(r"\bR(\d+)\b")
PLAN_ID = re.compile(r"\bQ(\d+)\b")
OPEN = "(("
CLOSE = "))"

C_IDS = "任務編號從 T001 起不跳號、不重複"
C_ANCHOR = "每個 ⚙ 與 📎 的引用都寫到錨點"
C_GEAR = "⚙ 的錨點在規格檔裡找得到"
C_CLIP = "📎 的編號在依據文件裡找得到"
C_COVER = "必須覆蓋的介面元素都在介面覆蓋表上"
C_ROW = "介面覆蓋表的每一列都有存在、且 ⚙ 列了該元素的實作與測試任務"
C_SC = "每條 SC 都在 SC 量測表上,量測任務存在、量測條件有寫"
C_STEP = "故事與全域任務都標了步驟,不標步驟的只在 Setup"
C_PAIR = "每個 `@案例ID` 都有同一個三位數的紅燈 a 與綠燈 b"
C_MEASURE = "每個 `@人工` 案例都有量測任務"
C_REFACTOR = "每個有綠燈任務的節,最後一個綠燈之後有重構任務,每個重構任務前面都有綠燈"
C_FLASK = "步驟任務都有 🧪,引用的案例都在 features/ 與 spec.md 裡"
C_GREEN_FILE = "紅燈寫出 Step Definition 檔,紅綠都寫出同一個 Feature File 與 @案例ID"
CHECKS = [C_IDS, C_ANCHOR, C_GEAR, C_CLIP, C_COVER, C_ROW, C_SC, C_STEP, C_PAIR, C_MEASURE, C_REFACTOR, C_FLASK, C_GREEN_FILE]


def read_cases(features: Path) -> dict[str, dict]:
    """回傳 features/ 每個案例 ID 的資料:files 是它出現的 Feature File(寫成 features/<端點>/<檔名>.feature),
    kind 是 measure(它的每個 tag 行都帶 @人工)或 behavior。acceptance 資料夾的 Feature File 以 @旅程N 當案例 ID,
    其他資料夾的 @旅程N 只是追溯用的標籤,不算案例 ID。"""
    cases: dict[str, dict] = {}
    for path in sorted(features.rglob("*.feature")):
        relative = path.relative_to(features)
        rel = "features/" + relative.as_posix()
        in_acceptance = relative.parts[0] == "acceptance"
        for line in read_text(path).splitlines():
            if not line.strip().startswith("@"):
                continue
            tags = TAG_TOKEN.findall(line)
            manual = "人工" in tags
            for tag in tags:
                if not CASE_TAG.fullmatch(tag):
                    continue
                if tag.startswith("旅程") != in_acceptance:
                    continue
                info = cases.setdefault(tag, {"files": set(), "manual": []})
                info["files"].add(rel)
                info["manual"].append(manual)
    for info in cases.values():
        info["kind"] = "measure" if all(info["manual"]) else "behavior"
    return cases


def case_number(case_id: str) -> tuple[str, int]:
    """把案例 ID 拆成(前綴, 數字):US1-BE-08 是 (US1-BE-, 8)、旅程2 是 (旅程, 2)。"""
    match = re.fullmatch(r"(.*?)(\d+)", case_id)
    return match.group(1), int(match.group(2))


def expand_cases(text: str, known: set[str]) -> tuple[list[str], list[str], bool]:
    """把 🧪 § 後面的引用展開成案例 ID;回傳(找得到的,找不到的,有沒有寫範圍)。
    X~Y 的範圍取 known 裡同一個前綴、數字落在兩端之間的每個 ID,兩端都要在 known 裡。"""
    found: list[str] = []
    missing: list[str] = []
    ranged = False
    for match in CASE_REF.finditer(text):
        first, last = match.group(1), match.group(2)
        if not last:
            (found if first in known else missing).append(first)
            continue
        ranged = True
        for end in (first, last):
            if end not in known:
                missing.append(end)
        prefix, start = case_number(first)
        prefix_end, stop = case_number(last)
        if prefix != prefix_end:
            missing.append(f"{first}~{last}")
            continue
        found += [k for k in sorted(known, key=case_number) if case_number(k)[0] == prefix and start <= case_number(k)[1] <= stop]
    return found, missing, ranged


def step_definition_file(text: str) -> str | None:
    """回傳紅燈任務描述裡的 Step Definition 檔路徑:反引號裡第一個路徑含 step 的檔案。"""
    for token in re.findall(r"`([^`\s]+)`", text):
        if ("/" in token or re.search(r"\.\w+$", token)) and "step" in token.lower():
            return token
    return None


def read_flask(text: str, cases: dict[str, dict], spec_text: str) -> tuple[list[str], list[str], str | None]:
    """讀 🧪 的內容,寫成 `檔案` § 案例;回傳(案例 ID 或 SC、NFR 編號,問題,引用的 Feature File 路徑)。
    Feature File 的路徑要在 features/ 裡;單一案例要出現在那個檔裡;X~Y 範圍只檢查兩端都在 features/ 裡。"""
    parsed = REFERENCE.match(text.strip())
    if not parsed:
        return [], ["🧪 沒有寫成 `檔案` § 案例"], None
    name, rest = parsed.group(1).strip(), parsed.group(2)
    problems: list[str] = []
    if name.endswith(".feature"):
        known_files = {file for info in cases.values() for file in info["files"]}
        if not any(name.endswith(file) for file in known_files):
            problems.append(f"🧪 指到 `{name}`,features/ 裡沒有這個 Feature File 的案例")
        found, missing, ranged = expand_cases(rest, set(cases))
        problems += [f"🧪 引用 {case},features/ 裡沒有這個案例" for case in missing]
        if not ranged:
            problems += [f"🧪 引用 {case},但它不在 `{name}` 裡" for case in found if not any(name.endswith(file) for file in cases[case]["files"])]
        return found, problems, name
    if Path(name).name == "spec.md":
        ids = re.findall(r"\b((?:SC|NFR)-\d{3})\b", rest)
        problems += [f"🧪 引用 {item},spec.md 裡沒有這一條" for item in ids if not re.search(rf"\*\*{item}\*\*", spec_text)]
        if not ids:
            problems.append("🧪 指到 spec.md,但 § 後面沒有 SC-編號 或 NFR-編號")
        return ids, problems, None
    return [], [f"🧪 指到 `{name}`;🧪 只能指 features/ 的 Feature File 或 spec.md 的 SC、NFR"], None


def next_task_ids(previous: str | None) -> list[str]:
    """回傳緊接在 previous 之後可以出現的任務編號:下一個編號(不帶字尾或從 a 起拆),或同一個編號的下一個字尾。"""
    number = int(previous[1:4]) if previous else 0
    suffix = previous[4:] if previous else ""
    allowed = []
    if suffix and suffix < "z":
        allowed.append(f"T{number:03d}{chr(ord(suffix) + 1)}")
    allowed += [f"T{number + 1:03d}", f"T{number + 1:03d}a"]
    return allowed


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


def payload_schemas(node: object, document: dict, seen: set[str]) -> set[str]:
    """沿著 $ref 一路追下去,收集 operation 的訊息最後指到的 components.schemas 名稱。"""
    found: set[str] = set()
    if isinstance(node, dict):
        ref = node.get("$ref")
        if isinstance(ref, str) and ref.startswith("#/") and ref not in seen:
            seen.add(ref)
            parts = ref[2:].split("/")
            if parts[:2] == ["components", "schemas"] and len(parts) == 3:
                found.add(f"components.schemas.{parts[2]}")
            else:
                target: object = document
                for part in parts:
                    target = target.get(part, {}) if isinstance(target, dict) else {}
                found |= payload_schemas(target, document, seen)
        for key, value in node.items():
            if key != "$ref":
                found |= payload_schemas(value, document, seen)
    elif isinstance(node, list):
        for value in node:
            found |= payload_schemas(value, document, seen)
    return found


def collect(package: Path) -> tuple[set[tuple[str, str]], dict[str, set[str]], dict[tuple[str, str], set[str]]]:
    """回傳必須覆蓋的 (檔案, 錨點)、每個規格檔可以當錨點的字串,以及每個 operation 的訊息 schema;規則與 list_elements.py 相同。"""
    required: set[tuple[str, str]] = set()
    anchors: dict[str, set[str]] = {}
    message_schemas: dict[tuple[str, str], set[str]] = {}

    def add(path: Path, anchor: str, must_cover: bool = False) -> None:
        name = path.relative_to(package).as_posix()
        anchors.setdefault(name, set()).add(anchor)
        if must_cover:
            required.add((name, anchor))

    contracts = package / "contracts"
    for path in sorted(contracts.glob("*.asyncapi.yaml")) + sorted(contracts.glob("*.asyncapi.yml")):
        data = read_yaml(path)
        anchors.setdefault(path.relative_to(package).as_posix(), set())
        for name, operation in (data.get("operations") or {}).items():
            add(path, f"operations.{name}", True)
            schemas = payload_schemas((operation or {}).get("messages"), data, set())
            message_schemas[(path.relative_to(package).as_posix(), f"operations.{name}")] = schemas
        for name in (data.get("components") or {}).get("schemas") or {}:
            add(path, f"components.schemas.{name}")
        for name, channel in (data.get("channels") or {}).items():
            add(path, f"channels.{name}")
            if isinstance(channel, dict) and "address" in channel:
                add(path, f"channels.{name}.address")
        if "servers" in data:
            add(path, "servers")
        if isinstance(data.get("info"), dict) and "description" in data["info"]:
            add(path, "info.description")

    for path in sorted(contracts.glob("*.openapi.yaml")) + sorted(contracts.glob("*.openapi.yml")):
        data = read_yaml(path)
        anchors.setdefault(path.relative_to(package).as_posix(), set())
        for route, item in (data.get("paths") or {}).items():
            for method in item or {}:
                if method.lower() in HTTP_METHODS:
                    add(path, f"paths.{route}.{method.lower()}", True)
        for name in (data.get("components") or {}).get("schemas") or {}:
            add(path, f"components.schemas.{name}")
        if "servers" in data:
            add(path, "servers")

    for path in sorted(contracts.glob("*.dbml")):
        anchors.setdefault(path.relative_to(package).as_posix(), set())
        for table in read_dbml(path):
            add(path, f"Table {table_name(table)}", True)
            for column in table.columns:
                add(path, f"Table {table_name(table)}.{column.name}")

    for folder in sorted(p for p in package.glob("prototype*") if p.is_dir()):
        for path in sorted(folder.glob("*.html")):
            text = read_text(path)
            anchors.setdefault(path.relative_to(package).as_posix(), set())
            for state in DATA_STATE.findall(text):
                add(path, f'[data-state="{state}"]', True)
            if DATA_STATE.search(text):
                add(path, "[data-state]")
            for element_id in HTML_ID.findall(text):
                add(path, f"#{element_id}")
            for classes in HTML_CLASS.findall(text):
                for name in classes.split():
                    add(path, f".{name}")
            for tag in HTML_TAG.findall(text):
                add(path, tag)
        for path in sorted(folder.glob("*.css")):
            text = read_text(path)
            anchors.setdefault(path.relative_to(package).as_posix(), set())
            if re.search(r":root\s*\{", text):
                add(path, ":root")
            for media in CSS_AT_MEDIA.findall(text):
                add(path, " ".join(media.split()))

    deploy = package / "deploy"
    compose_names = {"compose.yaml", "compose.yml", "docker-compose.yaml", "docker-compose.yml"}
    for path in sorted(p for p in deploy.rglob("*") if p.name in compose_names and p.is_file()):
        anchors.setdefault(path.relative_to(package).as_posix(), set())
        for service, body in (read_yaml(path).get("services") or {}).items():
            add(path, f"services.{service}", True)
            for key in body or {}:
                add(path, f"services.{service}.{key}")
    for path in sorted(deploy.rglob("*.conf")):
        anchors.setdefault(path.relative_to(package).as_posix(), set())
        for location in NGINX_LOCATION.findall(read_text(path)):
            add(path, f"location {' '.join(location.split())}", True)
    for path in sorted(deploy.rglob("Dockerfile*")):
        anchors.setdefault(path.relative_to(package).as_posix(), set())
        for instruction in DOCKER_INSTRUCTION.findall(read_text(path)):
            add(path, instruction)
    for path in sorted(deploy.rglob(".env*")):
        anchors.setdefault(path.relative_to(package).as_posix(), set())
    return required, anchors, message_schemas


def split_references(text: str) -> list[str]:
    """以括號與反引號外的 `;` 切開一行裡的各個引用。"""
    parts, current, depth, in_code = [], "", 0, False
    for char in text:
        if char == "`":
            in_code = not in_code
        elif not in_code and char in OPEN:
            depth += 1
        elif not in_code and char in CLOSE:
            depth = max(0, depth - 1)
        if char in ";;" and not in_code and depth == 0:
            parts.append(current.strip())
            current = ""
        else:
            current += char
    if current.strip():
        parts.append(current.strip())
    return parts


def anchor_tokens(text: str) -> list[str]:
    """取出錨點區裡括號以外的反引號字串;括號裡的是欄位或補充說明,不當錨點。"""
    tokens, current, depth, in_code = [], "", 0, False
    for char in text:
        if char == "`":
            if in_code and depth == 0:
                tokens.append(current)
            in_code, current = not in_code, ""
        elif in_code:
            current += char
        elif char in OPEN:
            depth += 1
        elif char in CLOSE:
            depth = max(0, depth - 1)
    return tokens


def resolve_file(name: str, anchors: dict[str, set[str]], previous: str | None) -> str | None:
    """把引用裡的檔名對到 spec package 裡的檔;只寫檔名時以結尾比對,同資料夾的簡寫沿用上一個檔的資料夾。"""
    if name in anchors:
        return name
    matches = [key for key in anchors if key.endswith("/" + name)]
    if previous and "/" in previous:
        sibling = previous.rsplit("/", 1)[0] + "/" + name
        if sibling in anchors:
            return sibling
    return matches[0] if len(matches) == 1 else None


def expand(tokens: list[str], known: set[str]) -> list[tuple[str, bool]]:
    """把簡寫(`MatchStart`、`nickname-empty`)補成完整錨點;回傳 (錨點, 找不找得到)。"""
    result: list[tuple[str, bool]] = []
    previous = ""
    for token in tokens:
        candidates = [token]
        if previous.startswith('[data-state="'):
            candidates.append(f'[data-state="{token}"]')
        if "." in previous and not token.startswith(("#", ".", "[")):
            candidates.append(previous.rsplit(".", 1)[0] + "." + token)
        found = next((c for c in candidates if c in known or any(k.startswith(c + ".") for k in known)), None)
        result.append((found or token, found is not None))
        if found:
            previous = found
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tasks", required=True, type=Path, help="要檢查的 tasks.md 的路徑")
    parser.add_argument("--package", required=True, type=Path, help="spec package 的路徑(spec.md 所在的資料夾)")
    parser.add_argument("--features", required=True, type=Path, help="features/ 資料夾的路徑(底下是 dsl-refine 產出的 <端點>/ 與 acceptance/ 的 Feature File);從 tag 行讀案例 ID")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    if not args.tasks.is_file():
        print(f"錯誤: 找不到 {args.tasks}。--tasks 要給 tasks.md 的路徑。", file=sys.stderr)
        return 2
    if not (args.package / "spec.md").is_file():
        print(f"錯誤: {args.package} 底下沒有 spec.md。--package 要給 spec.md 所在的資料夾。", file=sys.stderr)
        return 2
    if not args.features.is_dir():
        print(f"錯誤: 找不到 {args.features}。--features 要給 features/ 資料夾的路徑。", file=sys.stderr)
        return 2
    cases = read_cases(args.features)
    if not cases:
        print(f"錯誤: {args.features} 底下的 Feature File 沒有任何 @案例ID(例如 @US1-BE-01)或 acceptance 的 @旅程N。先跑 dsl-refine。", file=sys.stderr)
        return 2

    required, anchors, message_schemas = collect(args.package)
    docs = {name: read_text(args.package / name) for name in ("spec.md", "research.md", "plan.md") if (args.package / name).is_file()}
    violations: dict[str, list[dict]] = {check: [] for check in CHECKS}

    def bad(check: str, line: int, text: str, reason: str) -> None:
        violations[check].append({"line": line, "text": text, "reason": reason})

    lines = read_text(args.tasks).splitlines()
    tasks: dict[str, dict] = {}
    order: list[str] = []
    current: str | None = None
    coverage: list[tuple[int, str, str, str, str]] = []
    table: str | None = None
    sc_rows: dict[str, tuple[int, str, str]] = {}
    in_sc_table = False
    phase_title = ""
    section = ""
    for number, line in enumerate(lines, start=1):
        if line.startswith("## "):
            in_sc_table = bool(SC_HEADING.match(line))
            phase_match = PHASE_HEADING.match(line)
            phase_title = phase_match.group(1) if phase_match else line[3:]
            section = phase_title
        elif line.startswith("### ") and not COVERAGE_HEADING.match(line) and not line.startswith("### 測試案例覆蓋"):
            section = phase_title + " › " + line[4:]
        sc_row = SC_ROW.match(line) if in_sc_table else None
        if sc_row:
            sc_rows[sc_row.group(1)] = (number, sc_row.group(2), sc_row.group(3))
            continue
        task = TASK_LINE.match(line)
        if task:
            current = "T" + task.group(1)
            if current in tasks:
                bad(C_IDS, number, line[:60], f"{current} 重複出現")
            story = STORY.search(line)
            step = STEP.search(line)
            tasks[current] = {
                "line": number, "gear": set(), "whole": set(), "text": line,
                "story": story.group(1) if story else None,
                "step": STEP_NAMES[step.group(1)] if step else None,
                "phase": phase_title, "section": section, "flask": None,
            }
            order.append(current)
            continue
        flask = FLASK_LINE.match(line)
        if flask and current:
            tasks[current]["flask"] = (number, flask.group(1))
            continue
        heading = COVERAGE_HEADING.match(line)
        if heading:
            table = heading.group(1)
            continue
        if line.startswith("#"):
            table = None
        row = COVERAGE_ROW.match(line)
        if table and row:
            coverage.append((number, table, row.group(1), row.group(2), row.group(3)))
            continue
        sub = SUB_LINE.match(line)
        if not (sub and current):
            if not line.startswith((" ", "\t")):
                current = None if line.strip() else current
            continue
        mark, body = sub.groups()
        previous_file: str | None = None
        for reference in split_references(body):
            parsed = REFERENCE.match(reference)
            if not parsed:
                bad(C_ANCHOR, number, reference, f"{current} 的 {mark} 引用沒有寫成 `檔案` § 錨點")
                continue
            name, anchor_text = parsed.groups()
            if mark == "📎":
                doc = Path(name).name
                if doc in docs:
                    pattern = {"spec.md": SPEC_ID, "research.md": RESEARCH_ID, "plan.md": PLAN_ID}[doc]
                    for match in pattern.finditer(anchor_text):
                        found = {
                            "spec.md": lambda m: re.search(rf"\*\*{re.escape(m.group(1))}\*\*", docs[doc]),
                            "research.md": lambda m: re.search(rf"^## R{m.group(1)}\.", docs[doc], re.MULTILINE),
                            "plan.md": lambda m: re.search(rf"^\| Q{m.group(1)} \|", docs[doc], re.MULTILINE),
                        }[doc](match)
                        if not found:
                            bad(C_CLIP, number, reference, f"{current} 引用的 {match.group(0)} 在 {doc} 裡找不到")
                continue
            resolved = resolve_file(name, anchors, previous_file)
            if not resolved:
                bad(C_GEAR, number, reference, f"{current} 的 ⚙ 指到 `{name}`,spec package 裡沒有這個規格檔")
                continue
            previous_file = resolved
            if anchor_text.strip().startswith("全檔"):
                tasks[current]["whole"].add(resolved)
                continue
            tokens = anchor_tokens(anchor_text)
            if not tokens:
                bad(C_GEAR, number, reference, f"{current} 的 ⚙ 在 § 後面沒有任何用反引號標出的錨點")
            for anchor, ok in expand(tokens, anchors[resolved]):
                if ok:
                    tasks[current]["gear"].add((resolved, anchor))
                else:
                    bad(C_GEAR, number, reference, f"{current} 的 ⚙ 錨點 `{anchor}` 在 `{resolved}` 裡找不到")

    # 編號依數字排序後檢查連號;檔案裡的先後不限(補任務時新編號放進所屬的節,既有編號不動)
    previous: str | None = None
    for index, task_id in enumerate(sorted(order, key=lambda t: (int(t[1:4]), t[4:])), start=1):
        allowed = next_task_ids(previous)
        if task_id not in allowed:
            bad(C_IDS, tasks[task_id]["line"], task_id, f"編號排序後第 {index} 個應該是 {' 或 '.join(allowed)},實際是 {task_id};編號要從 T001 起不跳號,補的任務從最大編號 +1 起取號")
            break
        previous = task_id

    def task_covers(task_id: str, elements: list[tuple[str, str]]) -> bool:
        info = tasks[task_id]
        for file, anchor in elements:
            if file in info["whole"]:
                return True
            if any(f == file and (a == anchor or a.startswith(anchor + ".") or anchor.startswith(a + ".")) for f, a in info["gear"]):
                return True
            # 合約測試列的是訊息的 schema;operation 的訊息指到這個 schema,就算列了這個 operation
            if any(f == file and a in message_schemas.get((file, anchor), set()) for f, a in info["gear"]):
                return True
        return False

    covered: set[tuple[str, str]] = set()
    for number, table_name, cell, implement, test in coverage:
        elements: list[tuple[str, str]] = []
        previous_file = None
        for reference in split_references(cell):
            parsed = REFERENCE.match(reference)
            if not parsed:
                bad(C_ROW, number, reference, f"介面覆蓋({table_name})的元素沒有寫成 `檔案` § 錨點")
                continue
            resolved = resolve_file(parsed.group(1), anchors, previous_file)
            if not resolved:
                bad(C_ROW, number, reference, f"介面覆蓋({table_name})指到 `{parsed.group(1)}`,spec package 裡沒有這個規格檔")
                continue
            previous_file = resolved
            for anchor, ok in expand(anchor_tokens(parsed.group(2)), anchors[resolved]):
                if ok:
                    elements.append((resolved, anchor))
        covered.update(elements)
        for column, cell_text in (("綠燈(實作)", implement), ("紅燈(測試)", test)):
            ids = ["T" + i for i in TASK_ID.findall(cell_text)]
            if not ids:
                bad(C_ROW, number, cell[:60], f"介面覆蓋({table_name})這一列的{column}欄沒有任務")
            for task_id in ids:
                if task_id not in tasks:
                    bad(C_ROW, number, cell[:60], f"介面覆蓋({table_name})的{column}欄寫了 {task_id},但沒有這個任務")
                elif elements and not task_covers(task_id, elements):
                    bad(C_ROW, number, cell[:60], f"介面覆蓋({table_name})的{column}欄寫了 {task_id},但它的 ⚙ 沒有列這一列的任何元素")

    for file, anchor in sorted(required - covered):
        bad(C_COVER, 0, f"{file} § {anchor}", "這個介面元素沒有出現在任何一張介面覆蓋表上")

    spec_scs = sorted(set(re.findall(r"^\s*- \*\*(SC-\d{3})\*\*", docs.get("spec.md", ""), re.MULTILINE)))
    for sc in spec_scs:
        if sc not in sc_rows:
            bad(C_SC, 0, sc, "這條 SC 不在 `## SC 量測` 表上;補一列量測任務與量測條件,沒有量到它的任務就加一個")
            continue
        number, cell, condition = sc_rows[sc]
        task_ids = ["T" + t for t in TASK_ID.findall(cell)]
        if not task_ids:
            bad(C_SC, number, cell[:60] or sc, f"{sc} 的量測任務欄沒有任務編號")
        for task_id in task_ids:
            if task_id not in tasks:
                bad(C_SC, number, cell[:60], f"{sc} 的量測任務寫了 {task_id},但沒有這個任務")
        if not condition.strip():
            bad(C_SC, number, sc, f"{sc} 的量測條件是空的;照抄 SC 寫的樣本、環境與門檻")

    refs: dict[str, list[str]] = {}
    feature_paths: dict[str, str | None] = {}
    for task_id in order:
        info = tasks[task_id]
        if info["story"] and not info["step"]:
            bad(C_STEP, info["line"], info["text"][:60], f"{task_id} 是 [{info['story']}] 的任務,卻沒有標 🔴 /bdd Red、🟢 /bdd Green、🔵 /bdd Refactor 或 📏 量測")
        if not info["story"] and not info["step"] and "Setup" not in info["phase"]:
            bad(C_STEP, info["line"], info["text"][:60], f"{task_id} 沒有標步驟,但不在 Setup;不標步驟的只限 Setup 的工具鏈設定、原樣複製規格檔、CI 設定")
        if not info["step"]:
            continue
        if not info["flask"]:
            bad(C_FLASK, info["line"], info["text"][:60], f"{task_id} 標了步驟,底下卻沒有 🧪 指到 Feature File 的案例或 spec.md 的 SC、NFR")
            refs[task_id] = []
            continue
        found, problems, feature_path = read_flask(info["flask"][1], cases, docs.get("spec.md", ""))
        refs[task_id] = found
        feature_paths[task_id] = feature_path
        for problem in problems:
            bad(C_FLASK, info["flask"][0], info["flask"][1][:60], f"{task_id} 的 {problem}")
        if not found and not problems:
            bad(C_FLASK, info["flask"][0], info["flask"][1][:60], f"{task_id} 的 🧪 沒有寫任何案例 ID")
        if info["step"] in ("red", "green"):
            suffix = "a" if info["step"] == "red" else "b"
            if not task_id.endswith(suffix):
                bad(C_PAIR, info["line"], task_id, f"{task_id} 是{'紅燈' if suffix == 'a' else '綠燈'},編號要以 {suffix} 結尾")
            if len(found) > 1:
                bad(C_PAIR, info["flask"][0], info["flask"][1][:60], f"{task_id} 的 🧪 指到 {len(found)} 個案例;一組紅綠只對應一個 @案例ID")
            if not feature_path:
                bad(C_FLASK, info["flask"][0], info["flask"][1][:60], f"{task_id} 的 🧪 要指到 features/ 的 Feature File 與 @案例ID")
    for task_id in order:
        info = tasks[task_id]
        if info["step"] not in ("red", "green"):
            continue
        if info["step"] == "red" and not step_definition_file(info["text"]):
            bad(C_GREEN_FILE, info["line"], task_id, f"{task_id} 的描述沒有用反引號寫出 Step Definition 檔路徑(路徑含 step);在紅燈描述寫「在 `<Step Definition 檔路徑>` 寫 …」")
        found = refs.get(task_id) or []
        path = feature_paths.get(task_id)
        if len(found) == 1 and path:
            if f"@{found[0]}" not in info["text"]:
                bad(C_GREEN_FILE, info["line"], task_id, f"{task_id} 的描述沒有寫出執行用的 @{found[0]}(例如 `--tags=@{found[0]}`)")
            if path not in info["text"]:
                bad(C_GREEN_FILE, info["line"], task_id, f"{task_id} 的描述沒有寫出 🧪 的 Feature File 路徑 `{path}`;執行指令要帶它")
    for case, data in cases.items():
        if data["kind"] == "measure":
            if not any(tasks[t]["step"] == "measure" and case in refs.get(t, []) for t in order):
                bad(C_MEASURE, 0, case, "這個 @人工 案例沒有 📏 量測任務的 🧪 指到它")
            continue
        reds = [t for t in order if tasks[t]["step"] == "red" and refs.get(t) == [case]]
        pair = [t for t in reds if t[:-1] + "b" in tasks and tasks[t[:-1] + "b"]["step"] == "green" and refs.get(t[:-1] + "b") == [case]]
        if not pair:
            bad(C_PAIR, 0, case, "這個 @案例ID 沒有同一個三位數的 🔴 a 與 🟢 b 任務,兩個的 🧪 都只指到它")
    sections: dict[str, list[str]] = {}
    for task_id in order:
        sections.setdefault(tasks[task_id]["section"], []).append(task_id)
    for name, ids in sections.items():
        greens = [t for t in ids if tasks[t]["step"] == "green"]
        refactors = [t for t in ids if tasks[t]["step"] == "refactor"]
        if not greens:
            for t in refactors:
                bad(C_REFACTOR, tasks[t]["line"], t, f"「{name}」沒有任何綠燈任務,不該有重構任務 {t}")
            continue
        # 照檔案順序走:每個重構任務前面要有還沒被重構過的綠燈;最後一個綠燈之後要有重構任務。
        # 補任務時,節尾會接一組新的紅綠燈與一個新的重構任務,所以一節可以有不只一個重構任務
        pending = 0
        for t in ids:
            if tasks[t]["step"] == "green":
                pending += 1
            elif tasks[t]["step"] == "refactor":
                if pending == 0:
                    bad(C_REFACTOR, tasks[t]["line"], t, f"{t} 前面沒有還沒重構過的綠燈任務;「{name}」的重構任務要接在一組綠燈之後")
                pending = 0
        if pending:
            bad(C_REFACTOR, tasks[greens[-1]]["line"], name, f"「{name}」最後一個綠燈 {greens[-1]} 之後沒有重構任務")

    behavior = sum(1 for data in cases.values() if data["kind"] == "behavior")
    measure = len(cases) - behavior
    evidence = {
        C_IDS: f"{len(order)} 個任務的編號從 T001 到 {max(order, key=lambda t: (int(t[1:4]), t[4:])) if order else 'T000'} 不跳號、不重複",
        C_ANCHOR: "每個 ⚙ 與 📎 的引用都有 § 錨點",
        C_GEAR: f"{sum(len(t['gear']) for t in tasks.values())} 個 ⚙ 錨點都在規格檔裡找得到",
        C_CLIP: "📎 引用的 FR / NFR / SC、R、Q 編號都找得到",
        C_COVER: f"{len(required)} 個必須覆蓋的介面元素都在介面覆蓋表上",
        C_ROW: f"{len(coverage)} 列介面覆蓋的實作與測試任務都存在且 ⚙ 列了該元素",
        C_SC: f"{len(spec_scs)} 條 SC 都有量測任務與量測條件",
        C_STEP: f"{sum(1 for t in tasks.values() if t['step'])} 個任務標了步驟,其餘 {sum(1 for t in tasks.values() if not t['step'])} 個都在 Setup",
        C_PAIR: f"features/ 的 {behavior} 個 @案例ID 都有一組紅綠任務",
        C_MEASURE: f"features/ 的 {measure} 個 @人工 案例都有量測任務",
        C_REFACTOR: "每個有綠燈任務的節,最後一個綠燈之後都有重構任務,每個重構任務前面都有綠燈",
        C_FLASK: "每個步驟任務的 🧪 都指到 features/ 的案例或 spec.md 的 SC、NFR",
        C_GREEN_FILE: "每個紅燈任務都寫出 Step Definition 檔,紅綠任務都寫出 @案例ID 與 Feature File 路徑",
    }
    checks = [
        {
            "check": check,
            "result": "不過" if violations[check] else "過",
            "evidence": ";".join(f"第 {v['line']} 行:{v['reason']}" if v["line"] else v["text"] + ":" + v["reason"] for v in violations[check][:20])
            if violations[check]
            else evidence[check],
            "violations": violations[check],
        }
        for check in CHECKS
    ]
    passed = not any(violations.values())
    print(f"檢查了 {len(order)} 個任務、{len(coverage)} 列介面覆蓋,{sum(len(v) for v in violations.values())} 個不符項", file=sys.stderr)
    json.dump({"tasks": str(args.tasks), "package": str(args.package), "features": str(args.features), "passed": passed, "checks": checks}, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
