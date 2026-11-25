# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml>=6,<7", "pydbml>=1.1,<2", "gherkin-official>=43.0.0,<44"]
# ///
"""檢查一份以 Feature File 為單位的 tasks.md:錨點、介面覆蓋、Feature File 與 phase、〈端點〉表、依賴、NFR 判斷表與量測。

檢查項目:
  任務編號        T 編號依數字排序後從 T001 起不跳號、不重複,檔案裡的先後不限;一般任務可以拆成帶小寫字尾的子任務
                  (T003a、T003b),字尾從 a 起連續,拆了就不再同時寫不帶字尾的同號任務
  錨點            phase 層與任務層的每個 ⚙ 與 📎 都寫成 `檔案` § 錨點
  ⚙ 錨點存在      ⚙ 指到的規格檔在 spec package 裡,錨點在那個檔裡找得到;`§ 全檔` 代表整個檔
  📎 編號存在     📎 引用 spec.md 的 FR / NFR / SC、research.md 的 R、plan.md 的 Q 時,這些編號找得到
  介面覆蓋        必須覆蓋的元素都出現在某個 phase 或任務的 ⚙(`§ 全檔` 不算);必須覆蓋的元素與 list_elements.py 同一套規則:
                  合約的 AsyncAPI operation 與 OpenAPI path + method、DBML Table、compose services、反向代理 location,
                  加上 features/ 各 dsl.md「介面來源」表來源是「正式」的列點名、在規格檔裡找得到的元素
  SC、NFR 量測    spec.md 每一條 SC、NFR,要嘛有 📏 任務的 🧪 指到它,要嘛寫在全域測試區的「**不排量測的 SC、NFR**」那一行
  步驟標記        任務列不寫 [US1]、[G]、[P] 這類標籤;Feature File phase 只放 🔴 /bdd Red、🟢 /bdd Green、🔵 /bdd Refactor,
                  🔵 NFR 重構只在 NFR 重構 phase,📏 量測只在全域測試區,不標步驟的只在 Setup
  🧪 引用         只有 📏 任務有 🧪,寫成 `spec.md` § SC-編號 / NFR-編號,而且找得到;其他任務不寫 🧪
  紅綠寫出檔案    🔴 以反引號寫出 Step Definition 檔(路徑含 step),🟢 以反引號寫出實作檔
  Feature File 與 phase
                  features/ 每個有可自動執行 Scenario 的 .feature 恰好一個 phase,標題是 `features/<端點>/<檔名>.feature`;
                  整檔的 Scenario 都帶 @人工 的檔不排 phase;phase 編號照位置從 1 起連號;
                  先後是 Setup、端點的 Feature File、acceptance 的 Feature File、NFR 重構、全域測試區
  三個任務        每個 Feature File phase 是一組以上的 🔴、🟢、🔵,同一組的編號連續、不帶字尾
  phase 欄位      Feature File phase 都有 Endpoint、Story、Runner、⚙、📎;Endpoint 是〈端點〉表的一列,
                  而且那一列的 `features/` 資料夾就是這個檔的資料夾;Story 的故事在 spec.md 裡,涵蓋檔裡 @US<n>- 的故事;
                  Runner 是〈端點〉表「本功能」的指令接上這個檔的路徑(可以不寫 .feature)
  〈端點〉表      `## 端點` 在第一個 phase 之前,features/ 每個要排 phase 的資料夾一列;名稱對得上 plan.md〈端點盤點〉的 E 編號與名稱,
                  acceptance 寫「跨端點」;「本功能」以 `specs/<功能>/features/<資料夾>` 結尾並帶 `--tags "not @人工"`,
                  「先前功能的回歸」不排除 @人工,沒有時寫「無」
  依賴            依賴寫的 Feature File 存在、有自己的 phase、在另一個 Endpoint,後面括號寫原因;跨端點的 phase 不寫依賴;
                  依賴加上同一個 Endpoint 依編號串行的先後,沒有循環
  NFR 判斷表      spec.md 有 NFR 時有 `## Phase N: NFR 重構`,判斷表每條 NFR 一列、判斷有寫;任務欄的任務都是 🔵 NFR 重構,
                  每個 🔵 NFR 重構任務都在表上,它的 📎 指到那一列的 NFR
  Checkpoint      端點的 Feature File phase 不寫 **Checkpoint**;跨端點、NFR 重構與全域測試區的 phase 都寫
  📎 涵蓋 tag 行  Feature File phase 的 📎 涵蓋那個檔 tag 行的每一個 @FR-、@NFR-、@SC-
結果以 JSON 寫到 stdout(含 element_phases:元素 → 列了它的 phase;lanes:Endpoint → phase;depends:phase → 依賴;
manual_only_files:整檔 @人工、不排 phase 的檔);有任何一項不過時 exit code 是 1,輸入有錯時是 2。
"""

import argparse
import json
import re
import sys
from pathlib import Path

import yaml
from gherkin.parser import Parser
from gherkin.pickles.compiler import Compiler
from pydbml import PyDBML

HTTP_METHODS = {"get", "put", "post", "delete", "patch", "head", "options", "trace"}
DATA_STATE = re.compile(r'data-state="([^"]+)"')
HTML_ID = re.compile(r'\bid="([^"]+)"')
HTML_CLASS = re.compile(r'\bclass="([^"]+)"')
HTML_TAG = re.compile(r"<([a-z][a-z0-9]*)\b")
CSS_AT_MEDIA = re.compile(r"(@media[^{]+?)\s*\{")
NGINX_LOCATION = re.compile(r"^\s*location\s+([^{]+?)\s*\{", re.MULTILINE)
DOCKER_INSTRUCTION = re.compile(r"^\s*([A-Z]+)\s", re.MULTILINE)

TASK_LINE = re.compile(r"^- \[[ xX]\] T(\d{3}[a-z]?)\b(.*)$")
LEADING_TAGS = re.compile(r"^\s*((?:\[[^\]]*\]\s*)+)")
STEP = re.compile(r"^\s*(🔴 /bdd Red|🟢 /bdd Green|🔵 /bdd Refactor|🔵 NFR 重構|📏 量測)")
STEP_NAMES = {"🔴 /bdd Red": "red", "🟢 /bdd Green": "green", "🔵 /bdd Refactor": "refactor", "🔵 NFR 重構": "nfr", "📏 量測": "measure"}
TASK_SUB = re.compile(r"^\s+- (⚙|📎|🧪) (.*)$")
PHASE_SUB = re.compile(r"^- (⚙|📎) (.*)$")
PHASE_FIELD = re.compile(r"^- \*\*(Endpoint|依賴|Story|Runner|不排量測的 SC、NFR)\*\*\s*[::]\s*(.*)$")
PHASE_HEADING = re.compile(r"^## Phase (\d+):\s*(.*)$")
FEATURE_TITLE = re.compile(r"^`(features/[^`]+\.feature)`$")
CHECKPOINT = re.compile(r"^\*\*Checkpoint\*\*")
TABLE_ROW = re.compile(r"^\|(.*)\|\s*$")
REFERENCE = re.compile(r"^`([^`]+)`\s*§\s*(.+)$")
TASK_ID = re.compile(r"T(\d{3}[a-z]?)(?![A-Za-z0-9])")
SPEC_ID = re.compile(r"\b((?:FR|NFR|SC)-\d{3})\b")
MEASURE_ID = re.compile(r"\b((?:SC|NFR)-\d{3})\b")
RESEARCH_ID = re.compile(r"\bR(\d+)\b")
PLAN_ID = re.compile(r"\bQ(\d+)\b")
STORY_ID = re.compile(r"US(\d+)")
TAG_TOKEN = re.compile(r"@(\S+)")
BACKTICK = re.compile(r"`([^`]+)`")
MANUAL = "@人工"
OPEN = "(("
CLOSE = "))"

C_IDS = "任務編號從 T001 起不跳號、不重複"
C_ANCHOR = "每個 ⚙ 與 📎 的引用都寫到錨點"
C_GEAR = "⚙ 的錨點在規格檔裡找得到"
C_CLIP = "📎 的編號在依據文件裡找得到"
C_COVER = "必須覆蓋的介面元素都出現在某個 phase 或任務的 ⚙"
C_SC = "每條 SC、NFR 都有 📏 量測,或寫在「不排量測的 SC、NFR」"
C_STEP = "任務列不寫標籤,每種步驟只在它所屬的 phase"
C_FLASK = "只有 📏 有 🧪,引用的 SC、NFR 都在 spec.md 裡"
C_GREEN_FILE = "🔴 寫出 Step Definition 檔,🟢 寫出實作檔"
C_FEATURE_PHASE = "每個 Feature File 恰好一個 phase,phase 的先後對"
C_TRIPLE = "每個 Feature File phase 是一組以上連號的 🔴、🟢、🔵"
C_FIELDS = "Feature File phase 都寫了 Endpoint、Story、Runner、⚙、📎,而且對得上"
C_ENDPOINT_TABLE = "〈端點〉表每個資料夾一列,名稱與指令對得上"
C_DEPEND = "依賴的 Feature File 存在、有 phase、在另一個 Endpoint,沒有循環"
C_NFR = "NFR 判斷表涵蓋每條 NFR,任務都是 🔵 NFR 重構"
C_CHECKPOINT = "只有跨端點、NFR 重構與全域測試區寫 Checkpoint"
C_CLIP_TAGS = "Feature File phase 的 📎 涵蓋 tag 行的 FR、NFR、SC"
CHECKS = [C_IDS, C_ANCHOR, C_GEAR, C_CLIP, C_COVER, C_SC, C_STEP, C_FLASK, C_GREEN_FILE, C_FEATURE_PHASE,
          C_TRIPLE, C_FIELDS, C_ENDPOINT_TABLE, C_DEPEND, C_NFR, C_CHECKPOINT, C_CLIP_TAGS]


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


def read_features(features: Path) -> dict[str, dict]:
    """回傳 features/ 每個 .feature(寫成 features/<資料夾>/<檔名>.feature)的資料:folder 是第一層資料夾,inner 是資料夾以下的路徑,
    pickles 是官方 parser 編譯出的 Scenario 數,manual 是其中繼承後帶 @人工 的數目,
    tag_ids 是 tag 行的 FR、NFR、SC 編號,stories 是 tag 行 @US<n>- 的故事編號。"""
    result: dict[str, dict] = {}
    for path in sorted(features.rglob("*.feature")):
        relative = path.relative_to(features)
        text = read_text(path)
        try:
            document = Parser().parse(text)
            document["uri"] = str(path)
            pickles = Compiler().compile(document)
        except Exception as error:  # gherkin 的語法錯誤種類很多,一律當成解析不了
            print(f"錯誤: {path} 無法用官方 Gherkin parser 解析:{error}。請先回 dsl-refine 修好這個檔再執行。", file=sys.stderr)
            sys.exit(2)
        manual = sum(1 for pickle in pickles if any(tag["name"] == MANUAL for tag in pickle.get("tags", [])))
        tag_ids: set[str] = set()
        stories: set[str] = set()
        for line in text.splitlines():
            if line.strip().startswith("@"):
                for tag in TAG_TOKEN.findall(line):
                    if re.fullmatch(r"(?:FR|NFR|SC)-\d{3}", tag):
                        tag_ids.add(tag)
                    story = re.fullmatch(r"US(\d+)-.+", tag)
                    if story:
                        stories.add(story.group(1))
        nested = len(relative.parts) > 1
        result["features/" + relative.as_posix()] = {
            "folder": relative.parts[0] if nested else "",
            "inner": Path(*relative.parts[1:]).as_posix() if nested else relative.as_posix(),
            "pickles": len(pickles), "manual": manual, "tag_ids": tag_ids, "stories": stories,
        }
    return result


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
    """回傳一定要覆蓋的 (檔案, 錨點)(dsl.md 點名的另外算)、每個規格檔可以當錨點的字串,以及每個 operation 的訊息 schema。"""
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
                add(path, f'[data-state="{state}"]')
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


def resolve_spec_path(token: str, anchors: dict[str, set[str]], package_name: str, previous: str | None) -> str | None:
    """把 dsl.md 依據欄的路徑(`specs/<功能>/prototype/room.html`,或接在後面只寫檔名的 `game.html`)對到 spec package 裡的規格檔;
    指到別的 spec package 的檔回傳 None。"""
    token = token.strip()
    marker = f"{package_name}/"
    if marker in token:
        token = token.split(marker, 1)[1]
    elif token.startswith("specs/"):
        return None
    if token in anchors:
        return token
    if previous and "/" in previous and "/" not in token:
        sibling = previous.rsplit("/", 1)[0] + "/" + token
        if sibling in anchors:
            return sibling
    return None


def dsl_required(features: Path, package_name: str, anchors: dict[str, set[str]]) -> set[tuple[str, str]]:
    """回傳 features/ 各 dsl.md「介面來源」表裡,來源是「正式」的列點名、在 spec package 的規格檔裡找得到的元素。
    依據欄裡反引號寫的規格檔是這一列的檔;整列反引號裡的字串依序試原樣、`operations.<字串>`、`[data-state="<字串>"]`,
    在那些檔裡找得到的就是點名的元素。"""
    required: set[tuple[str, str]] = set()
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
                resolved = resolve_spec_path(token, anchors, package_name, previous)
                if resolved:
                    files.append(resolved)
                    previous = resolved
            tokens = BACKTICK.findall(" | ".join(cells))
            for file in files:
                for token in tokens:
                    for candidate in (token, f"operations.{token}", f'[data-state="{token}"]'):
                        if candidate in anchors[file] and named_anchor(candidate):
                            required.add((file, candidate))
                            break
    return required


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


def code_path(text: str, must_contain: str = "") -> str | None:
    """回傳描述裡第一個以反引號寫出、看得出是檔案或資料夾的路徑;must_contain 有給時,路徑要含這個字(不分大小寫)。"""
    for token in BACKTICK.findall(text):
        if ("/" in token or re.search(r"\.\w+$", token)) and " " not in token and must_contain in token.lower():
            return token
    return None


def next_task_ids(previous: str | None) -> list[str]:
    """回傳緊接在 previous 之後可以出現的任務編號:下一個編號(不帶字尾或從 a 起拆),或同一個編號的下一個字尾。"""
    number = int(previous[1:4]) if previous else 0
    suffix = previous[4:] if previous else ""
    allowed = []
    if suffix and suffix < "z":
        allowed.append(f"T{number:03d}{chr(ord(suffix) + 1)}")
    allowed += [f"T{number + 1:03d}", f"T{number + 1:03d}a"]
    return allowed


def phase_kind(title: str) -> str:
    """phase 的種類:setup、feature(標題是 Feature File 路徑)、nfr、global 或 other。"""
    if FEATURE_TITLE.match(title):
        return "feature"
    if "Setup" in title:
        return "setup"
    if title.startswith("NFR 重構"):
        return "nfr"
    if title.startswith("全域測試區"):
        return "global"
    return "other"


def endpoint_name(text: str) -> str:
    """Endpoint 欄或表格第一欄去掉括號說明後的名稱。"""
    return re.split(r"[((]", text, maxsplit=1)[0].strip()


def plan_endpoints(plan: str) -> dict[str, str]:
    """回傳 plan.md〈端點盤點〉表的 E 編號 → 端點名稱(去掉括號說明)。"""
    result: dict[str, str] = {}
    in_section = False
    for line in plan.splitlines():
        if line.startswith("#"):
            in_section = "端點盤點" in line
            continue
        cells = table_cells(line) if in_section else None
        if cells and len(cells) >= 2 and re.fullmatch(r"E\d+", cells[0]):
            result[cells[0]] = endpoint_name(cells[1])
    return result


def find_cycle(graph: dict[str, set[str]]) -> list[str] | None:
    """在「phase → 它要等的 phase」的圖裡找一個循環;沒有時回傳 None。"""
    state: dict[str, int] = {}
    stack: list[str] = []

    def visit(node: str) -> list[str] | None:
        state[node] = 1
        stack.append(node)
        for target in sorted(graph.get(node, ())):
            if state.get(target) == 1:
                return stack[stack.index(target):] + [target]
            if not state.get(target):
                cycle = visit(target)
                if cycle:
                    return cycle
        stack.pop()
        state[node] = 2
        return None

    for node in sorted(graph):
        if not state.get(node):
            cycle = visit(node)
            if cycle:
                return cycle
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tasks", required=True, type=Path, help="要檢查的 tasks.md 的路徑")
    parser.add_argument("--package", required=True, type=Path, help="spec package 的路徑(spec.md 所在的資料夾)")
    parser.add_argument("--features", required=True, type=Path, help="features/ 資料夾的路徑(底下是 dsl-refine 產出的 <端點>/ 與 acceptance/ 的 Feature File 與 dsl.md)")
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
    feature_files = read_features(args.features)
    if not feature_files:
        print(f"錯誤: {args.features} 底下沒有任何 .feature。--features 要給 dsl-refine 產出的 features/ 資料夾;還沒有就先跑 dsl-refine。", file=sys.stderr)
        return 2

    package_name = args.package.resolve().name
    required, anchors, message_schemas = collect(args.package)
    required |= dsl_required(args.features, package_name, anchors)
    docs = {name: read_text(args.package / name) for name in ("spec.md", "research.md", "plan.md") if (args.package / name).is_file()}
    spec_text = docs["spec.md"]
    violations: dict[str, list[dict]] = {check: [] for check in CHECKS}

    def bad(check: str, line: int, text: str, reason: str) -> None:
        violations[check].append({"line": line, "text": text, "reason": reason})

    def check_reference(owner: str, number: int, mark: str, body: str, holder: dict) -> None:
        """檢查一行 ⚙ 或 📎 的每個引用,把 ⚙ 的錨點、§ 全檔 與 📎 的 spec.md 編號記到 holder。"""
        previous_file: str | None = None
        for reference in split_references(body):
            parsed = REFERENCE.match(reference)
            if not parsed:
                bad(C_ANCHOR, number, reference, f"{owner} 的 {mark} 引用沒有寫成 `檔案` § 錨點")
                continue
            name, anchor_text = parsed.groups()
            if mark == "📎":
                doc = Path(name).name
                if doc == "spec.md":
                    holder["clip_ids"].update(SPEC_ID.findall(anchor_text))
                if doc in docs:
                    pattern = {"spec.md": SPEC_ID, "research.md": RESEARCH_ID, "plan.md": PLAN_ID}[doc]
                    for match in pattern.finditer(anchor_text):
                        found = {
                            "spec.md": lambda m: re.search(rf"\*\*{re.escape(m.group(1))}\*\*", docs[doc]),
                            "research.md": lambda m: re.search(rf"^## R{m.group(1)}\.", docs[doc], re.MULTILINE),
                            "plan.md": lambda m: re.search(rf"^\| Q{m.group(1)} \|", docs[doc], re.MULTILINE),
                        }[doc](match)
                        if not found:
                            bad(C_CLIP, number, reference, f"{owner} 引用的 {match.group(0)} 在 {doc} 裡找不到")
                continue
            resolved = resolve_file(name, anchors, previous_file)
            if not resolved:
                bad(C_GEAR, number, reference, f"{owner} 的 ⚙ 指到 `{name}`,spec package 裡沒有這個規格檔")
                continue
            previous_file = resolved
            if anchor_text.strip().startswith("全檔"):
                holder["whole"].add(resolved)
                continue
            tokens = anchor_tokens(anchor_text)
            if not tokens:
                bad(C_GEAR, number, reference, f"{owner} 的 ⚙ 在 § 後面沒有任何用反引號標出的錨點")
            for anchor, ok in expand(tokens, anchors[resolved]):
                if ok:
                    holder["gear"].add((resolved, anchor))
                else:
                    bad(C_GEAR, number, reference, f"{owner} 的 ⚙ 錨點 `{anchor}` 在 `{resolved}` 裡找不到")

    lines = read_text(args.tasks).splitlines()
    tasks: dict[str, dict] = {}
    order: list[str] = []
    phases: list[dict] = []
    endpoint_rows: list[tuple[int, list[str]]] = []
    endpoint_heading: int | None = None
    section = ""
    current: str | None = None
    for number, line in enumerate(lines, start=1):
        heading = PHASE_HEADING.match(line)
        if heading:
            title = heading.group(2).strip()
            feature = FEATURE_TITLE.match(title)
            phases.append({
                "number": int(heading.group(1)), "title": title, "line": number, "kind": phase_kind(title),
                "feature": feature.group(1) if feature else None, "fields": {}, "gear": set(), "whole": set(),
                "clip_ids": set(), "marks": set(), "tasks": [], "checkpoint": None, "nfr_rows": [],
            })
            section, current = "phase", None
            continue
        if line.startswith("## "):
            section = "endpoints" if line.strip() == "## 端點" else "other"
            if section == "endpoints":
                endpoint_heading = number
            current = None
            continue
        if section == "endpoints":
            cells = table_cells(line)
            if cells and cells[0] != "Endpoint":
                endpoint_rows.append((number, cells))
            continue
        if section != "phase":
            continue
        phase = phases[-1]
        task = TASK_LINE.match(line)
        if task:
            current = "T" + task.group(1)
            if current in tasks:
                bad(C_IDS, number, line[:60], f"{current} 重複出現")
            rest = task.group(2)
            tags = LEADING_TAGS.match(rest)
            if tags:
                rest = rest[tags.end():]
            step = STEP.match(rest)
            tasks[current] = {
                "line": number, "text": line, "tags": tags.group(1).strip() if tags else None,
                "step": STEP_NAMES[step.group(1)] if step else None, "phase": phase,
                "gear": set(), "whole": set(), "clip_ids": set(), "flask": None,
            }
            phase["tasks"].append(current)
            order.append(current)
            continue
        sub = TASK_SUB.match(line)
        if sub and current:
            mark, body = sub.groups()
            if mark == "🧪":
                tasks[current]["flask"] = (number, body)
            else:
                check_reference(current, number, mark, body, tasks[current])
            continue
        if line.strip() and not line.startswith((" ", "\t")):
            current = None
        field = PHASE_FIELD.match(line)
        if field:
            phase["fields"][field.group(1)] = (number, field.group(2).strip())
            continue
        sub = PHASE_SUB.match(line)
        if sub:
            mark, body = sub.groups()
            phase["marks"].add(mark)
            check_reference(f"Phase {phase['number']} 的 phase 層", number, mark, body, phase)
            continue
        if CHECKPOINT.match(line):
            phase["checkpoint"] = number
            continue
        if phase["kind"] == "nfr":
            cells = table_cells(line)
            if cells and len(cells) >= 3 and cells[0] != "NFR":
                phase["nfr_rows"].append((number, cells))

    # 任務編號:依數字排序後檢查連號;檔案裡的先後不限
    previous: str | None = None
    for index, task_id in enumerate(sorted(order, key=lambda t: (int(t[1:4]), t[4:])), start=1):
        allowed = next_task_ids(previous)
        if task_id not in allowed:
            bad(C_IDS, tasks[task_id]["line"], task_id, f"編號排序後第 {index} 個應該是 {' 或 '.join(allowed)},實際是 {task_id};編號要從 T001 起不跳號,補的任務從最大編號 +1 起取號")
            break
        previous = task_id

    # 步驟標記、🧪、紅綠寫出的檔
    allowed_steps = {"setup": {None}, "feature": {"red", "green", "refactor"}, "nfr": {"nfr"}, "global": {"measure"}}
    step_label = {None: "不標步驟", "red": "🔴 /bdd Red", "green": "🟢 /bdd Green", "refactor": "🔵 /bdd Refactor", "nfr": "🔵 NFR 重構", "measure": "📏 量測"}
    phase_label = {"setup": "Setup", "feature": "Feature File phase", "nfr": "NFR 重構 phase", "global": "全域測試區"}
    measured: set[str] = set()
    for task_id in order:
        info = tasks[task_id]
        kind = info["phase"]["kind"]
        if info["tags"]:
            bad(C_STEP, info["line"], info["text"][:60], f"{task_id} 寫了 {info['tags']};任務列是 `T<編號> <步驟>:描述`,故事寫在 phase 的 **Story**,不寫 [US1]、[G]、[P]")
        allowed = allowed_steps.get(kind)
        if allowed is None:
            if info["step"] is None:
                bad(C_STEP, info["line"], info["text"][:60], f"{task_id} 沒有標步驟,但不在 Setup;不標步驟的只限 Setup 的工具鏈設定、原樣複製規格檔、CI 設定")
        elif info["step"] not in allowed:
            names = "、".join(step_label[s] for s in step_label if s in allowed)
            bad(C_STEP, info["line"], info["text"][:60], f"{task_id} 是「{step_label[info['step']]}」,但{phase_label[kind]}只放 {names}")
        if info["step"] == "measure":
            if not info["flask"]:
                bad(C_FLASK, info["line"], info["text"][:60], f"{task_id} 是 📏 量測,底下沒有 🧪 指到 spec.md 的 SC、NFR")
            else:
                flask_line, body = info["flask"]
                parsed = REFERENCE.match(body.strip())
                ids = MEASURE_ID.findall(parsed.group(2)) if parsed else []
                if not parsed or Path(parsed.group(1)).name != "spec.md" or not ids:
                    bad(C_FLASK, flask_line, body[:60], f"{task_id} 的 🧪 要寫成 `spec.md` § SC-編號 / NFR-編號")
                for item in ids:
                    if not re.search(rf"\*\*{item}\*\*", spec_text):
                        bad(C_FLASK, flask_line, body[:60], f"{task_id} 的 🧪 引用 {item},spec.md 裡沒有這一條")
                measured.update(ids)
        elif info["flask"]:
            bad(C_FLASK, info["flask"][0], info["flask"][1][:60], f"{task_id} 不是 📏 量測,不寫 🧪;Feature File 由 phase 標題決定,案例由 Runner 執行")
        if info["step"] == "red" and not code_path(info["text"], "step"):
            bad(C_GREEN_FILE, info["line"], task_id, f"{task_id} 的描述沒有用反引號寫出 Step Definition 檔路徑(路徑含 step);寫成「在 `<Step Definition 檔路徑>` 寫這個檔的 Step Definition」")
        if info["step"] == "green" and not code_path(info["text"]):
            bad(C_GREEN_FILE, info["line"], task_id, f"{task_id} 的描述沒有用反引號寫出要改的實作檔;寫成「在 `<實作檔路徑>` 讓這個檔全綠」")

    # Feature File 與 phase
    manual_only = sorted(path for path, data in feature_files.items() if data["pickles"] == data["manual"])
    need_phase = {path for path in feature_files if path not in manual_only}
    feature_phases: dict[str, dict] = {}
    for index, phase in enumerate(phases, start=1):
        if phase["number"] != index:
            bad(C_FEATURE_PHASE, phase["line"], f"Phase {phase['number']}", f"這是第 {index} 個 phase,編號應該是 Phase {index};phase 編號照位置從 1 起連號")
        if phase["kind"] == "other":
            bad(C_FEATURE_PHASE, phase["line"], phase["title"][:60], "phase 標題要是 Setup、`features/<端點>/<檔名>.feature`、NFR 重構或全域測試區其中一種")
        path = phase["feature"]
        if not path:
            continue
        if path not in feature_files:
            bad(C_FEATURE_PHASE, phase["line"], path, f"`{path}` 不在 {args.features} 裡;phase 標題要是 features/ 裡的 Feature File 路徑")
        elif path in manual_only:
            bad(C_FEATURE_PHASE, phase["line"], path, f"`{path}` 的 {feature_files[path]['pickles']} 個 Scenario 都帶 @人工,不排 phase;由 /implement 的完成報告列為待人工驗證")
        if path in feature_phases:
            bad(C_FEATURE_PHASE, phase["line"], path, f"`{path}` 已經有 Phase {feature_phases[path]['number']};一個 Feature File 只排一個 phase")
        else:
            feature_phases[path] = phase
    for path in sorted(need_phase - set(feature_phases)):
        data = feature_files[path]
        bad(C_FEATURE_PHASE, 0, path, f"這個 Feature File 有 {data['pickles'] - data['manual']} 個可自動執行的 Scenario,卻沒有標題是 `{path}` 的 phase")
    rank = {"setup": 0, "nfr": 3, "global": 4}
    highest = -1
    for phase in phases:
        if phase["kind"] == "feature":
            value = 2 if phase["feature"].startswith("features/acceptance/") else 1
        else:
            value = rank.get(phase["kind"], -1)
        if value < 0:
            continue
        if value < highest:
            bad(C_FEATURE_PHASE, phase["line"], phase["title"][:60], "phase 的先後要是 Setup、端點的 Feature File、`features/acceptance/` 的 Feature File、NFR 重構、全域測試區")
        highest = max(highest, value)

    # 三個任務
    for phase in phases:
        if phase["kind"] != "feature":
            continue
        ids = phase["tasks"]
        steps = [tasks[t]["step"] for t in ids]
        if not ids or len(ids) % 3 or any(steps[i:i + 3] != ["red", "green", "refactor"] for i in range(0, len(ids), 3)):
            listed = "、".join(f"{t} {step_label[s]}" for t, s in zip(ids, steps)) or "空的"
            bad(C_TRIPLE, phase["line"], phase["title"][:60], f"Phase {phase['number']} 的任務是 {listed};要是一組以上依序的 🔴 /bdd Red、🟢 /bdd Green、🔵 /bdd Refactor")
            continue
        for i in range(0, len(ids), 3):
            group = ids[i:i + 3]
            if any(len(t) != 4 for t in group):
                bad(C_TRIPLE, tasks[group[0]]["line"], "、".join(group), "Feature File phase 的 🔴🟢🔵 不帶字尾")
            elif [int(t[1:]) for t in group] != [int(group[0][1:]) + k for k in range(3)]:
                bad(C_TRIPLE, tasks[group[0]]["line"], "、".join(group), "同一組 🔴🟢🔵 的編號要連續")

    # 〈端點〉表
    rows: dict[str, dict] = {}
    if endpoint_heading is None:
        bad(C_ENDPOINT_TABLE, 0, "## 端點", "沒有 `## 端點` 表;放在 Format 之後、Phase 1 之前,一個 Endpoint 一列")
    elif phases and endpoint_heading > phases[0]["line"]:
        bad(C_ENDPOINT_TABLE, endpoint_heading, "## 端點", "`## 端點` 表要放在第一個 phase 之前")
    planned = plan_endpoints(docs.get("plan.md", ""))
    marker = f"{package_name}/features/"
    for number, cells in endpoint_rows:
        if len(cells) != 4:
            bad(C_ENDPOINT_TABLE, number, cells[0][:60], f"〈端點〉表每一列要有 4 欄(Endpoint、`features/` 資料夾、本功能、先前功能的回歸),這一列有 {len(cells)} 欄")
            continue
        name, folder_cell, own, regression = cells
        folder = folder_cell.strip("`").rstrip("/")
        commands = BACKTICK.findall(own)
        rows[name] = {"folder": folder, "own": commands}
        if folder == "acceptance":
            if name != "跨端點":
                bad(C_ENDPOINT_TABLE, number, name, "`acceptance/` 那一列的 Endpoint 寫「跨端點」")
        else:
            code = re.match(r"(E\d+)\s+(.+)$", name)
            if not code:
                bad(C_ENDPOINT_TABLE, number, name, "Endpoint 要寫成 `E<編號> <端點名稱>`,照 plan.md〈端點盤點〉")
            elif planned and planned.get(code.group(1)) != code.group(2).strip():
                bad(C_ENDPOINT_TABLE, number, name, f"plan.md〈端點盤點〉的 {code.group(1)} 是「{planned.get(code.group(1), '沒有這個編號')}」,〈端點〉表寫「{code.group(2).strip()}」")
        if len(commands) != 1:
            bad(C_ENDPOINT_TABLE, number, name, "「本功能」欄要以反引號寫出一行可以直接執行的指令")
        else:
            if "not @人工" not in commands[0]:
                bad(C_ENDPOINT_TABLE, number, name, "「本功能」的指令要帶 `--tags \"not @人工\"` 排除人工案例")
            if not commands[0].rstrip().endswith(marker + folder):
                bad(C_ENDPOINT_TABLE, number, name, f"「本功能」的指令要以 `specs/{marker}{folder}` 的完整路徑結尾,只跑本功能這個資料夾")
        if not regression.startswith("無"):
            if not BACKTICK.findall(regression):
                bad(C_ENDPOINT_TABLE, number, name, "「先前功能的回歸」以反引號寫出指令,沒有先前功能時寫「無」與原因")
            if "not @人工" in regression:
                bad(C_ENDPOINT_TABLE, number, name, "「先前功能的回歸」不排除 @人工")
    folders = {feature_files[path]["folder"] for path in need_phase}
    for folder in sorted(folders - {row["folder"] for row in rows.values()}):
        bad(C_ENDPOINT_TABLE, 0, folder, f"features/{folder}/ 有要排 phase 的 Feature File,〈端點〉表卻沒有這個資料夾的列")

    # phase 欄位、📎 涵蓋 tag 行、Checkpoint
    spec_stories = set(re.findall(r"^###\s*使用者故事\s*(\d+)", spec_text, re.MULTILINE))
    lanes: dict[str, list[str]] = {}
    for phase in phases:
        title = phase["title"][:60]
        if phase["kind"] in ("nfr", "global"):
            if not phase["checkpoint"]:
                bad(C_CHECKPOINT, phase["line"], title, f"Phase {phase['number']} {phase['title']} 要寫 **Checkpoint**")
            continue
        if phase["kind"] != "feature":
            continue
        path = phase["feature"]
        data = feature_files.get(path)
        fields = phase["fields"]
        for name in ("Endpoint", "Story", "Runner"):
            if name not in fields:
                bad(C_FIELDS, phase["line"], title, f"Phase {phase['number']} 沒有 **{name}** 欄位")
        for mark in ("⚙", "📎"):
            if mark not in phase["marks"]:
                bad(C_FIELDS, phase["line"], title, f"Phase {phase['number']} 沒有 phase 層的 {mark}")
        row = None
        if "Endpoint" in fields:
            line_no, value = fields["Endpoint"]
            row = rows.get(endpoint_name(value))
            if not row:
                bad(C_FIELDS, line_no, value[:60], f"Endpoint「{endpoint_name(value)}」不是〈端點〉表的任何一列")
            elif data and row["folder"] != data["folder"]:
                bad(C_FIELDS, line_no, value[:60], f"`{path}` 在 features/{data['folder']}/,但 Endpoint「{endpoint_name(value)}」那一列的資料夾是 {row['folder']}/")
            lanes.setdefault(endpoint_name(value), []).append(path)
        if "Story" in fields:
            line_no, value = fields["Story"]
            stories = set(STORY_ID.findall(value))
            if not stories:
                bad(C_FIELDS, line_no, value[:60], "Story 要寫 US<n>,橫跨幾個故事寫 `US1、US2`")
            for story in sorted(stories - spec_stories):
                bad(C_FIELDS, line_no, value[:60], f"Story 寫了 US{story},spec.md 沒有使用者故事 {story}")
            for story in sorted((data["stories"] if data else set()) - stories):
                bad(C_FIELDS, line_no, value[:60], f"`{path}` 有 @US{story}- 的案例,Story 卻沒有寫 US{story}")
        if "Runner" in fields and row and data and len(row["own"]) == 1:
            line_no, value = fields["Runner"]
            commands = BACKTICK.findall(value)
            base = row["own"][0].rstrip()
            inner = data["inner"]
            expected = {f"{base}/{inner}", f"{base}/{inner[:-len('.feature')]}"}
            if len(commands) != 1 or commands[0].strip() not in expected:
                bad(C_FIELDS, line_no, value[:60], f"Runner 要是〈端點〉表「本功能」的指令接上這個檔的路徑:`{base}/{inner}`(可以不寫 .feature)")
        if data:
            missing = sorted(data["tag_ids"] - phase["clip_ids"])
            if missing:
                bad(C_CLIP_TAGS, phase["line"], title, f"`{path}` 的 tag 行有 {'、'.join(missing)},Phase {phase['number']} 的 📎 沒有列")
        if path.startswith("features/acceptance/"):
            if not phase["checkpoint"]:
                bad(C_CHECKPOINT, phase["line"], title, f"跨端點的 Phase {phase['number']} 要寫 **Checkpoint**")
        elif phase["checkpoint"]:
            bad(C_CHECKPOINT, phase["checkpoint"], title, f"端點的 Feature File phase 不寫 **Checkpoint**,完成條件照 Format;Phase {phase['number']} 寫了")

    # 依賴:存在、有 phase、另一個 Endpoint、沒有循環(加上同一個 Endpoint 依編號串行的先後)
    depends: dict[str, list[str]] = {}
    graph: dict[str, set[str]] = {path: set() for path in feature_phases}
    for lane in lanes.values():
        for before, after in zip(lane, lane[1:]):
            graph.setdefault(after, set()).add(before)
    for path, phase in feature_phases.items():
        if "依賴" not in phase["fields"]:
            continue
        line_no, value = phase["fields"]["依賴"]
        if path.startswith("features/acceptance/"):
            bad(C_DEPEND, line_no, value[:60], "跨端點的 phase 等所有 Endpoint 的 phase 做完才開始,不寫依賴")
        targets = re.findall(r"`([^`]+\.feature)`(\s*[((])?", value)
        if not targets:
            bad(C_DEPEND, line_no, value[:60], "依賴要以反引號寫出 Feature File 路徑,沒有依賴就不寫這一行")
        own_endpoint = endpoint_name(phase["fields"].get("Endpoint", (0, ""))[1])
        for target, reason in targets:
            depends.setdefault(path, []).append(target)
            if not reason:
                bad(C_DEPEND, line_no, target, f"依賴 `{target}` 後面要用括號寫出原因(用到它的哪個行為,或共用哪個檔)")
            if target not in feature_files:
                bad(C_DEPEND, line_no, target, f"依賴的 `{target}` 不在 {args.features} 裡")
                continue
            target_phase = feature_phases.get(target)
            if not target_phase:
                bad(C_DEPEND, line_no, target, f"依賴的 `{target}` 在 tasks.md 沒有自己的 phase")
                continue
            if endpoint_name(target_phase["fields"].get("Endpoint", (0, ""))[1]) == own_endpoint:
                bad(C_DEPEND, line_no, target, f"`{target}` 和這個 phase 是同一個 Endpoint;同一個 Endpoint 依編號串行,不寫依賴")
            graph.setdefault(path, set()).add(target)
    cycle = find_cycle(graph)
    if cycle:
        bad(C_DEPEND, 0, " → ".join(cycle), "依賴加上同一個 Endpoint 依編號串行的先後形成循環,沒有一個 phase 能先開始")

    # NFR 判斷表
    spec_nfrs = sorted(set(re.findall(r"^\s*- \*\*(NFR-\d{3})\*\*", spec_text, re.MULTILINE)))
    spec_scs = sorted(set(re.findall(r"^\s*- \*\*(SC-\d{3})\*\*", spec_text, re.MULTILINE)))
    nfr_phases = [p for p in phases if p["kind"] == "nfr"]
    if spec_nfrs and not nfr_phases:
        bad(C_NFR, 0, "NFR 重構", f"spec.md 有 {len(spec_nfrs)} 條 NFR,tasks.md 卻沒有 `## Phase N: NFR 重構`")
    listed_tasks: set[str] = set()
    for phase in nfr_phases:
        seen: set[str] = set()
        for number, cells in phase["nfr_rows"]:
            nfr = re.match(r"(NFR-\d{3})", cells[0])
            if not nfr:
                continue
            seen.add(nfr.group(1))
            if not cells[1].strip():
                bad(C_NFR, number, nfr.group(1), f"{nfr.group(1)} 的判斷是空的;寫出有沒有缺口與證據")
            for task_id in ["T" + t for t in TASK_ID.findall(cells[2])]:
                listed_tasks.add(task_id)
                if task_id not in tasks:
                    bad(C_NFR, number, nfr.group(1), f"{nfr.group(1)} 的任務欄寫了 {task_id},但沒有這個任務")
                elif tasks[task_id]["step"] != "nfr":
                    bad(C_NFR, number, nfr.group(1), f"{nfr.group(1)} 的任務欄寫了 {task_id},它不是 🔵 NFR 重構")
                elif nfr.group(1) not in tasks[task_id]["clip_ids"]:
                    bad(C_NFR, tasks[task_id]["line"], task_id, f"{task_id} 補的是 {nfr.group(1)} 的缺口,它的 📎 卻沒有指到 {nfr.group(1)}")
        for nfr in spec_nfrs:
            if nfr not in seen:
                bad(C_NFR, phase["line"], nfr, f"NFR 判斷表沒有 {nfr} 這一列;每條 NFR 都寫出判斷與證據")
    for task_id in order:
        if tasks[task_id]["step"] == "nfr" and task_id not in listed_tasks:
            bad(C_NFR, tasks[task_id]["line"], task_id, f"{task_id} 是 🔵 NFR 重構,但不在 NFR 判斷表的任務欄")

    # SC、NFR 量測
    skipped: set[str] = set()
    skip_lines = [p["fields"]["不排量測的 SC、NFR"] for p in phases if p["kind"] == "global" and "不排量測的 SC、NFR" in p["fields"]]
    if not skip_lines:
        bad(C_SC, 0, "不排量測的 SC、NFR", "全域測試區沒有「- **不排量測的 SC、NFR**:…」這一行;每條都有量測時寫「無」")
    for line_no, value in skip_lines:
        for item in MEASURE_ID.findall(value):
            skipped.add(item)
            if not re.search(rf"\*\*{item}\*\*", spec_text):
                bad(C_SC, line_no, item, f"「不排量測的 SC、NFR」寫了 {item},spec.md 裡沒有這一條")
    for item in spec_scs + spec_nfrs:
        if item not in measured and item not in skipped:
            bad(C_SC, 0, item, f"{item} 沒有 📏 任務的 🧪 指到它,也不在「不排量測的 SC、NFR」那一行;排一個 📏,或寫進那一行並寫出理由")

    # 介面覆蓋:phase 層與任務層 ⚙ 的聯集,§ 全檔 不算
    owners = [(p["title"], p["gear"]) for p in phases] + [(tasks[t]["phase"]["title"], tasks[t]["gear"]) for t in order]
    titles_in_order = [p["title"] for p in phases]

    def covers(gear: set, file: str, anchor: str) -> bool:
        schemas = message_schemas.get((file, anchor), set())
        return any(f == file and (a == anchor or a.startswith(anchor + ".") or anchor.startswith(a + ".") or a in schemas) for f, a in gear)

    element_phases: dict[str, list[str]] = {}
    for file, anchor in sorted(required):
        titles = sorted({title for title, gear in owners if covers(gear, file, anchor)}, key=titles_in_order.index)
        element_phases[f"{file} § {anchor}"] = titles
        if not titles:
            bad(C_COVER, 0, f"{file} § {anchor}", "這個介面元素沒有出現在任何 phase 或任務的 ⚙(`§ 全檔` 不算);寫進第一個需要它的 phase 的 ⚙")

    evidence = {
        C_IDS: f"{len(order)} 個任務的編號從 T001 到 {max(order, key=lambda t: (int(t[1:4]), t[4:])) if order else 'T000'} 不跳號、不重複",
        C_ANCHOR: "每個 ⚙ 與 📎 的引用都有 § 錨點",
        C_GEAR: f"{sum(len(p['gear']) for p in phases) + sum(len(t['gear']) for t in tasks.values())} 個 ⚙ 錨點都在規格檔裡找得到",
        C_CLIP: "📎 引用的 FR / NFR / SC、R、Q 編號都找得到",
        C_COVER: f"{len(required)} 個必須覆蓋的介面元素都出現在某個 ⚙",
        C_SC: f"{len(spec_scs)} 條 SC、{len(spec_nfrs)} 條 NFR:{len(measured & set(spec_scs + spec_nfrs))} 條有 📏,其餘寫在「不排量測的 SC、NFR」",
        C_STEP: f"{len(order)} 個任務都沒有標籤,步驟都在所屬的 phase",
        C_FLASK: f"{sum(1 for t in tasks.values() if t['step'] == 'measure')} 個 📏 的 🧪 都指到 spec.md 的 SC、NFR,其他任務沒有 🧪",
        C_GREEN_FILE: "每個 🔴 都寫出 Step Definition 檔,每個 🟢 都寫出實作檔",
        C_FEATURE_PHASE: f"{len(need_phase)} 個 Feature File 各有一個 phase,{len(manual_only)} 個整檔 @人工 不排;phase 編號與先後都對",
        C_TRIPLE: f"{len(feature_phases)} 個 Feature File phase 都是連號的 🔴、🟢、🔵",
        C_FIELDS: "每個 Feature File phase 的 Endpoint、Story、Runner、⚙、📎 都在,而且對得上",
        C_ENDPOINT_TABLE: f"〈端點〉表 {len(rows)} 列,資料夾、名稱與指令都對得上",
        C_DEPEND: f"{sum(len(v) for v in depends.values())} 條依賴都指到另一個 Endpoint 的 phase,沒有循環",
        C_NFR: f"NFR 判斷表涵蓋 {len(spec_nfrs)} 條 NFR,{len(listed_tasks)} 個 🔵 NFR 重構任務都在表上",
        C_CHECKPOINT: "端點的 Feature File phase 都沒有 Checkpoint,跨端點、NFR 重構與全域測試區都有",
        C_CLIP_TAGS: "每個 Feature File phase 的 📎 都涵蓋 tag 行的 FR、NFR、SC",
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
    print(f"檢查了 {len(phases)} 個 phase、{len(order)} 個任務、{len(feature_files)} 個 Feature File,{sum(len(v) for v in violations.values())} 個不符項", file=sys.stderr)
    output = {
        "tasks": str(args.tasks), "package": str(args.package), "features": str(args.features), "passed": passed, "checks": checks,
        "element_phases": element_phases, "lanes": lanes, "depends": depends, "manual_only_files": manual_only,
        "feature_files": {path: {"pickles": data["pickles"], "manual": data["manual"]} for path, data in feature_files.items()},
    }
    json.dump(output, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
