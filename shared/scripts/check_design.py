# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""檢查 design-plan 交出、design-verify 回寫的設計文件(specs/truth/design/<端點>.md)的結構,格式以 templates/design.md 與 templates/design.example.md 為準。

檢查項目(每項一個 rule,結果「過」或「不過」,violations 帶行號與原因):
1. 必要章節都在:## 模式對照表、## 1.~## 6.,以及 ### 1.1、1.2、1.3、3.1、3.2、3.3、5.1、5.2、5.3。
2. 沒有殘留骨架的 `{{` 佔位。
3. 模式對照表:每列五欄都有值;「來自哪條需求」以「、」分隔,每一項都是 `<前綴>-FR-xxx` 或 `<前綴>-NFR-xxx`(可寫成 A~B 範圍);
   前綴等於這次 Plan 的編號時,該 FR、NFR 要在 --spec 的 spec.md 有 `- **FR-001**` 這樣的定義,其他前綴屬於前幾次的 Plan,只查格式;
   第一欄括號裡的第一個候編號在 §6 有 `### 候N` 標題;
   給 --verified 時(架構驗收 design-verify 回寫之後),「現在有幾種實作」只能寫整數或 `無抽象角色`,
   「哪個 Scenario 用到」按具體角色分開寫 `<具體角色> <個數> 個`、以「、」分隔(0 個也照寫),項數要等於實作數;
   沒有抽象角色時兩欄都寫 `無抽象角色`;沒給 --verified 時後兩欄只要有值(待驗收,或憲法取代後的寫法)。
   本腳本只讀當下的檔,不比對前一版:「修改既有設計文件時,沒動到的列保留架構驗收的值」由 design-plan 的規則管,這裡不檢查。
4. 流程清單(§1.1):入口操作欄每個反引號包住的名稱都在某個 --contract 的操作名裡;旅程欄是 `@旅程N`(多個以「、」分隔)。
5. §3.1 候選 Problem 判定:判定欄只能是「已解」或「掛著」。
6. 類別圖:每個 mermaid classDiagram 區塊裡,每個 class 最多一個 `<<…>>`(class 框內與 `<<…>> 類別名` 的寫法合併計算)。
7. 模組表(§5.1):Level 是 L0~L3,改變原因不是空的、不是 `?`。
8. §6 每一筆 `### 候N` 都有 Force 填空、分類、Problem、角色對照表、Resulting Context 五個 `####`;
   Resulting Context 表的「轉綠?」只能是「是」或「否」,而且有「- 組裝:」一行。
這次 Plan 的編號取自 --spec 所在資料夾名稱的前三碼(specs/plans/001-community-bot/spec.md 是 001)。
契約檔的操作名用簡單的行解析取得,不是完整的 YAML 解析器:OpenAPI 取每一行 `operationId: <名稱>` 的值;
AsyncAPI 取根層級(縮排 0)`operations:` 底下第一層的 key。限制:不支援 flow 寫法(`operations: {a: …}`)、錨點與別名、
多文件 YAML,也不讀 `$ref` 指到的外部檔;引號包住的 key 會去掉引號。
模式對照表只有表頭、沒有資料列是合法的「零模式」結果(候選 Problem 全被初步精煉化解或掛著、這次沒有套任何模式);
這時 §6 可以沒有任何 `### 候N`。找不到表頭含「用了什麼模式」的表才視為格式讀錯,exit code 2。
結果以 JSON 寫到 stdout(design、passed、checks);有任何一項不過時 exit code 是 1,全過是 0,參數或檔案錯誤是 2。
"""

import argparse
import json
import re
import sys
from pathlib import Path

REQUIRED_H2 = [("## 模式對照表", re.compile(r"^## 模式對照表\s*$"))] + [
    (f"## {n}.", re.compile(rf"^## {n}\.(\s|$)")) for n in range(1, 7)
]
REQUIRED_H3 = [(f"### {s}", re.compile(rf"^### {re.escape(s)}(\s|$)")) for s in
               ["1.1", "1.2", "1.3", "3.1", "3.2", "3.3", "5.1", "5.2", "5.3"]]
CANDIDATE_SUBSECTIONS = ["Force 填空", "分類", "Problem", "角色對照表", "Resulting Context"]

SPEC_ITEM = re.compile(r"^- \*\*((?:FR|NFR)-\d{3})\*\*")
PLAN_FOLDER = re.compile(r"^(\d{3})-")
REQ_ITEM = re.compile(r"^(\d{3})-((?:FR|NFR)-(\d{3}))$")
REQ_RANGE = re.compile(r"^(\d{3})-(FR|NFR)-(\d{3})\s*[~～–—]\s*(?:(\d{3})-(?:FR|NFR)-)?(\d{3})$")
PAREN = re.compile(r"[((]([^()()]*)[))]")
CANDIDATE_ID = re.compile(r"候(\d+)")
CANDIDATE_HEADING = re.compile(r"^### 候(\d+)(\s|$)")
JOURNEY = re.compile(r"^@旅程\d+$")
BACKTICK = re.compile(r"`([^`]+)`")
LEVEL = re.compile(r"^L[0-3]$")
STEREOTYPE = re.compile(r"<<[^<>]*>>")
CLASS_OPEN = re.compile(r"^\s*class\s+([A-Za-z_][\w]*)(?:~[^~]*~)?\s*(\{)?")
STANDALONE_STEREOTYPE = re.compile(r"^\s*<<[^<>]*>>\s+([A-Za-z_]\w*)\s*$")
ASSEMBLY = re.compile(r"^- 組裝\s*[::]")
YAML_KEY = re.compile(r"^(\s*)(\"[^\"]+\"|'[^']+'|[^\s:#][^:#]*?)\s*:(\s|$)")
COUNT_CELL = re.compile(r"^(\d+|無抽象角色)$")
ROLE_USE = re.compile(r"^[A-Za-z_]\w* \d+ 個$")
OPERATION_ID = re.compile(r"^\s*-?\s*operationId\s*:\s*[\"']?([^\"'#\s]+)")

R_SECTIONS = "必要章節都在"
R_PLACEHOLDER = "沒有殘留 {{ 佔位"
R_PATTERNS = "模式對照表每列欄位齊全、需求與候編號對得上"
R_FLOWS = "流程清單的入口操作在契約裡、旅程是 @旅程N"
R_VERDICT = "§3.1 判定只寫已解或掛著"
R_STEREOTYPE = "類別圖每個 class 最多一個 <<…>>"
R_MODULES = "模組表的 Level 是 L0~L3、改變原因有值"
R_RECORDS = "§6 每筆候N 的五段齊全、Resulting Context 合格"
RULES = [R_SECTIONS, R_PLACEHOLDER, R_PATTERNS, R_FLOWS, R_VERDICT, R_STEREOTYPE, R_MODULES, R_RECORDS]


def fail(message: str) -> None:
    print(f"錯誤: {message}", file=sys.stderr)
    sys.exit(2)


def read_text(path: Path, what: str, hint: str) -> str:
    if not path.is_file():
        fail(f"找不到{what} {path};{hint}")
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        fail(f"{what} {path} 不是 UTF-8 文字檔({exc});{hint}")
    return ""


def cells(line: str) -> list[str]:
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def prose_lines(lines: list[str]) -> list[tuple[int, str]]:
    """回傳不在 ``` 區塊裡的 (行號, 內容),標題與表格只認這些行。"""
    out, fenced = [], False
    for number, line in enumerate(lines, start=1):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if not fenced:
            out.append((number, line))
    return out


def section(numbered: list[tuple[int, str]], pattern: re.Pattern, level: int) -> list[tuple[int, str]] | None:
    """取出符合 pattern 的標題底下、到下一個同級或更高標題之前的行;找不到標題回 None。"""
    picked, inside, found = [], False, False
    for number, line in numbered:
        m = re.match(r"^(#+)\s", line)
        if m and len(m.group(1)) <= level:
            inside = len(m.group(1)) == level and bool(pattern.match(line))
            found = found or inside
            continue
        if inside:
            picked.append((number, line))
    return picked if found else None


def tables(numbered: list[tuple[int, str]]) -> list[tuple[list[str], list[tuple[int, str, list[str]]]]]:
    """取出一段行裡的 Markdown 表格:每個表是 (表頭, [(行號, 原文, 欄位)])。"""
    result, i = [], 0
    while i < len(numbered):
        number, line = numbered[i]
        nxt = numbered[i + 1][1] if i + 1 < len(numbered) else ""
        if line.strip().startswith("|") and nxt.strip().startswith("|") and all(set(c) <= set("-: ") and c for c in cells(nxt)):
            header, rows = cells(line), []
            i += 2
            while i < len(numbered) and numbered[i][1].strip().startswith("|"):
                rows.append((numbered[i][0], numbered[i][1].strip(), cells(numbered[i][1])))
                i += 1
            result.append((header, rows))
            continue
        i += 1
    return result


def find_table(numbered, keyword: str):
    for header, rows in tables(numbered or []):
        if any(keyword in h for h in header):
            return header, rows
    return None, []


def column(header: list[str], keyword: str, fallback: int) -> int:
    return next((i for i, h in enumerate(header) if keyword in h), fallback)


def cell(row: list[str], index: int) -> str:
    return row[index] if index < len(row) else ""


def contract_operations(text: str) -> set[str]:
    """用行解析取出 OpenAPI 的 operationId 與 AsyncAPI 根層級 operations 底下第一層的 key。"""
    ops: set[str] = set()
    in_operations, child_indent = False, None
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if m := OPERATION_ID.match(line):
            ops.add(m.group(1))
        indent = len(line) - len(line.lstrip(" "))
        if indent == 0:
            in_operations = re.match(r"^operations\s*:\s*(#.*)?$", line) is not None
            child_indent = None
            continue
        if in_operations and (m := YAML_KEY.match(line)):
            if child_indent is None:
                child_indent = indent
            if indent == child_indent:
                ops.add(m.group(2).strip("\"'"))
    return ops


def expand_requirement(part: str) -> list[tuple[str, str]] | None:
    """把一項需求編號拆成 [(前綴, FR-xxx)];看不懂回 None。"""
    if m := REQ_ITEM.match(part):
        return [(m.group(1), m.group(2))]
    if m := REQ_RANGE.match(part):
        prefix, kind, start, end_prefix, end = m.groups()
        if end_prefix and end_prefix != prefix or int(end) < int(start):
            return None
        return [(prefix, f"{kind}-{n:03d}") for n in range(int(start), int(end) + 1)]
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--design", required=True, type=Path, help="要檢查的設計文件路徑,例如 specs/truth/design/backend.md")
    parser.add_argument("--spec", required=True, type=Path, help="這次 Plan 的 spec.md 路徑,例如 specs/plans/001-community-bot/spec.md;資料夾名稱的前三碼是 plan 前綴")
    parser.add_argument("--verified", action="store_true", help="架構驗收(design-verify)回寫之後才給:模式對照表後兩欄不能還是「待驗收」")
    parser.add_argument("--contract", required=True, type=Path, action="append", help="這個端點的契約檔(OpenAPI 或 AsyncAPI YAML)路徑,例如 specs/truth/contracts/backend.asyncapi.yaml;有多份就重複給")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    lines = read_text(args.design, "設計文件", "--design 要給 specs/truth/design/<端點>.md 的路徑。").splitlines()
    spec_text = read_text(args.spec, " spec.md", "--spec 要給這次 Plan 資料夾裡的 spec.md 路徑。")
    folder = PLAN_FOLDER.match(args.spec.resolve().parent.name)
    if not folder:
        fail(f"--spec 所在的資料夾「{args.spec.resolve().parent.name}」不是 <三碼編號>-<名稱> 的形式,取不到 plan 前綴;--spec 要給 specs/plans/001-xxx/spec.md 這樣的路徑。")
    prefix = folder.group(1)
    defined = {m.group(1) for line in spec_text.splitlines() if (m := SPEC_ITEM.match(line.strip()))}
    operations: set[str] = set()
    for path in args.contract:
        found = contract_operations(read_text(path, "契約檔", "--contract 要給 OpenAPI 或 AsyncAPI 的 YAML 檔路徑。"))
        if not found:
            print(f"警告: 契約檔 {path} 裡沒有解析到任何操作名(AsyncAPI 根層級的 operations: 或 OpenAPI 的 operationId:)", file=sys.stderr)
        operations |= found

    violations: dict[str, list[dict]] = {rule: [] for rule in RULES}

    def bad(rule: str, number: int, text: str, reason: str) -> None:
        violations[rule].append({"line": number, "text": text, "reason": reason})

    prose = prose_lines(lines)

    # 1. 必要章節都在
    for label, pattern in REQUIRED_H2 + REQUIRED_H3:
        if not any(pattern.match(line) for _, line in prose):
            bad(R_SECTIONS, 0, "", f"找不到 `{label}` 開頭的標題;章節照 templates/design.md 的骨架寫")

    # 2. 沒有殘留 {{
    for number, line in enumerate(lines, start=1):
        if "{{" in line:
            bad(R_PLACEHOLDER, number, line.strip(), "還有骨架的 {{…}} 佔位沒有換成實際內容")

    # §6 的候編號
    records = section(prose, re.compile(r"^## 6\."), 2) or []
    record_ids: dict[str, int] = {}
    for number, line in records:
        if m := CANDIDATE_HEADING.match(line):
            record_ids[m.group(1)] = number

    # 3. 模式對照表
    header, rows = find_table(section(prose, REQUIRED_H2[0][1], 2), "用了什麼模式")
    if header is None:
        fail(f"{args.design} 的 `## 模式對照表` 底下解析不到表頭含「用了什麼模式」的表;確認 --design 給的是 design-plan 的設計文件、表格照 templates/design.md 的格式寫。")
    pattern_rows = len(rows)
    req_col = column(header, "來自哪條需求", 2)
    for number, text, row in rows:
        if len(row) != 5 or not all(row):
            bad(R_PATTERNS, number, text, "每一列要有 5 欄(用了什麼模式、解決哪個 Force、來自哪條需求、現在有幾種實作、哪個 Scenario 用到),每一格都要有值;後兩欄在架構驗收補之前寫「待驗收」")
        parts = [p.strip() for p in cell(row, req_col).split("、") if p.strip()]
        valid = 0
        for part in parts:
            expanded = expand_requirement(part)
            if expanded is None:
                bad(R_PATTERNS, number, text, f"需求「{part}」看不懂;寫成帶 plan 前綴的 {prefix}-FR-001 或 {prefix}-NFR-001,多個以「、」分隔")
                continue
            valid += 1
            for pre, item in expanded:
                if pre == prefix and item not in defined:
                    bad(R_PATTERNS, number, text, f"需求 {pre}-{item} 的前綴是這次的 Plan({prefix}),但 {item} 在 {args.spec} 裡沒有 `- **{item}**` 的定義")
        if not valid:
            bad(R_PATTERNS, number, text, f"「來自哪條需求」至少要有一個帶 plan 前綴的 FR 或 NFR 編號,例如 {prefix}-FR-001")
        if len(row) == 5 and args.verified:
            count, used = row[3], row[4]
            if not COUNT_CELL.match(count):
                bad(R_PATTERNS, number, text, f"「現在有幾種實作」寫「{count}」;架構驗收回寫之後只能寫整數或 無抽象角色")
            parts = [part.strip() for part in used.split("、")]
            if count == "無抽象角色" or used == "無抽象角色":
                if count != used:
                    bad(R_PATTERNS, number, text, "沒有抽象角色時,「現在有幾種實作」與「哪個 Scenario 用到」都寫 無抽象角色")
            elif not all(ROLE_USE.match(part) for part in parts):
                bad(R_PATTERNS, number, text, f"「哪個 Scenario 用到」寫「{used}」;架構驗收回寫之後按具體角色分開寫,「<具體角色> <個數> 個」以「、」分隔,例如 PreparingPhase 150 個、OverPhase 0 個")
            elif count.isdigit() and int(count) != len(parts):
                bad(R_PATTERNS, number, text, f"「現在有幾種實作」是 {count},「哪個 Scenario 用到」卻列了 {len(parts)} 個具體角色;每個具體角色各寫一項")
        paren = PAREN.search(cell(row, 0))
        candidate = CANDIDATE_ID.search(paren.group(1)) if paren else None
        if not candidate:
            bad(R_PATTERNS, number, text, "第一欄要在括號裡寫候編號,例如「狀態模式(候1)」")
        elif candidate.group(1) not in record_ids:
            bad(R_PATTERNS, number, text, f"候{candidate.group(1)} 在 §6 模式紀錄裡沒有 `### 候{candidate.group(1)}` 標題")

    # 4. 流程清單
    header, rows = find_table(section(prose, REQUIRED_H3[0][1], 3), "入口操作")
    if header is None:
        bad(R_FLOWS, 0, "", "§1.1 底下找不到表頭含「入口操作」的流程清單")
    op_col, journey_col = column(header or [], "入口操作", 3), column(header or [], "旅程", 2)
    for number, text, row in rows:
        names = BACKTICK.findall(cell(row, op_col))
        if not names:
            bad(R_FLOWS, number, text, "入口操作欄要寫契約的操作名稱,用反引號包住,例如 `receiveNewMessage`")
        for name in names:
            if name not in operations:
                bad(R_FLOWS, number, text, f"入口操作 `{name}` 在 --contract 給的契約檔裡找不到(AsyncAPI operations 的 key 或 OpenAPI 的 operationId);名稱要沿用契約")
        journeys = [j.strip() for j in cell(row, journey_col).split("、")]
        if not all(JOURNEY.match(j) for j in journeys):
            bad(R_FLOWS, number, text, f"旅程欄「{cell(row, journey_col)}」要寫 acceptance 的旅程 tag,例如 @旅程1,多個以「、」分隔")

    # 5. §3.1 判定
    header, rows = find_table(section(prose, REQUIRED_H3[3][1], 3), "判定")
    if header is None:
        bad(R_VERDICT, 0, "", "§3.1 底下找不到表頭含「判定」的候選 Problem 判定表")
    verdict_col = column(header or [], "判定", 2)
    for number, text, row in rows:
        if cell(row, verdict_col) not in ("已解", "掛著"):
            bad(R_VERDICT, number, text, f"判定「{cell(row, verdict_col)}」只能寫「已解」或「掛著」")

    # 6. 類別圖的 <<…>>
    i = 0
    while i < len(lines):
        if lines[i].strip().startswith("```mermaid"):
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            end = j
            while end < len(lines) and not lines[end].strip().startswith("```"):
                end += 1
            if j < end and lines[j].strip().startswith("classDiagram"):
                counts: dict[str, list[int]] = {}
                current = None
                for k in range(j + 1, end):
                    line = lines[k]
                    if current is not None:
                        if line.strip().startswith("}"):
                            current = None
                            continue
                        counts.setdefault(current, []).extend([k + 1] * len(STEREOTYPE.findall(line)))
                        continue
                    if m := CLASS_OPEN.match(line):
                        rest = line[m.end():]
                        counts.setdefault(m.group(1), []).extend([k + 1] * len(STEREOTYPE.findall(rest)))
                        if m.group(2) and "}" not in rest:
                            current = m.group(1)
                    elif m := STANDALONE_STEREOTYPE.match(line):
                        counts.setdefault(m.group(1), []).append(k + 1)
                for name, at in counts.items():
                    if len(at) > 1:
                        bad(R_STEREOTYPE, at[1], lines[at[1] - 1].strip(), f"class {name} 有 {len(at)} 個 <<…>>(第 {'、'.join(map(str, at))} 行);合成一個,例如 <<新增 interface>>")
            i = end + 1
            continue
        i += 1

    # 7. 模組表
    header, rows = find_table(section(prose, REQUIRED_H3[6][1], 3), "Level")
    if header is None:
        bad(R_MODULES, 0, "", "§5.1 底下找不到表頭含「Level」的模組表")
    level_col, reason_col = column(header or [], "Level", 3), column(header or [], "改變原因", 4)
    for number, text, row in rows:
        if not LEVEL.match(cell(row, level_col)):
            bad(R_MODULES, number, text, f"Level「{cell(row, level_col)}」只能是 L0、L1、L2 或 L3")
        if cell(row, reason_col) in ("", "?", "？"):
            bad(R_MODULES, number, text, "改變原因要寫核心競爭力、豐富的選項、整合的易用性或應用,加上說明與需求編號")

    # 8. §6 每筆候N
    if not record_ids and pattern_rows:
        bad(R_RECORDS, 0, "", "§6 模式紀錄底下沒有任何 `### 候N` 標題")
    for cid, heading_line in record_ids.items():
        block = section(records, re.compile(rf"^### 候{cid}(\s|$)"), 3) or []
        heading_text = lines[heading_line - 1].strip()
        subs = {line.strip()[5:].strip(): number for number, line in block if line.startswith("#### ")}
        for name in CANDIDATE_SUBSECTIONS:
            if name not in subs:
                bad(R_RECORDS, heading_line, heading_text, f"候{cid} 缺 `#### {name}`")
        resulting = section(block, re.compile(r"^#### Resulting Context\s*$"), 4)
        if resulting is None:
            continue
        header, rows = find_table(resulting, "轉綠")
        if header is None or not rows:
            bad(R_RECORDS, subs["Resulting Context"], heading_text, f"候{cid} 的 Resulting Context 底下沒有表頭含「轉綠?」的表,或表裡沒有資料列")
        green_col = column(header or [], "轉綠", 1)
        for number, text, row in rows:
            if cell(row, green_col) not in ("是", "否"):
                bad(R_RECORDS, number, text, f"候{cid} 的「轉綠?」寫了「{cell(row, green_col)}」,只能是「是」或「否」")
        if not any(ASSEMBLY.match(line.strip()) for _, line in resulting):
            bad(R_RECORDS, subs["Resulting Context"], heading_text, f"候{cid} 的 Resulting Context 少了「- 組裝:」一行,寫出誰建立哪些具體角色、怎麼交給 Context")

    checks = [{"rule": rule, "result": "不過" if violations[rule] else "過", "violations": violations[rule]} for rule in RULES]
    passed = not any(violations.values())
    report = {
        "design": args.design.as_posix(),
        "spec": args.spec.as_posix(),
        "contracts": [p.as_posix() for p in args.contract],
        "prefix": prefix,
        "passed": passed,
        "counts": {"operations": len(operations), "requirements": len(defined), "records": len(record_ids)},
        "checks": checks,
    }
    failed = [c["rule"] for c in checks if c["result"] == "不過"]
    print(f"{len(RULES) - len(failed)}/{len(RULES)} 項通過,{sum(len(v) for v in violations.values())} 個不符項" + (f";不過:{'、'.join(failed)}" if failed else ""), file=sys.stderr)
    json.dump(report, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
