# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""從設計文件列出宣稱可擴充的變化點(§6 Resulting Context)與模擬的需求變化(§5.3)。

§6 每個 `### 候N` 底下的 `#### Resulting Context` 表(| Force | 轉綠? | 理由 |):
- 「轉綠?」是「是」、而理由符合「擴充 X 時只要新增 Y,不必修改 Z」句型的列,列進 extensible:
  candidate(候N)、force、x、y、z(原文)、reason(理由原文)、assembly(同一筆紀錄 `- 組裝:` 後的原文,沒有為 null)。
  句型容許:擴充與 X、時與只要之間有沒有空白或逗號;逗號全形半形都可;X 可以是「新的狀態」這種片語;句型前後可以有別的句子。
- 「轉綠?」是「是」但不符合句型的列,列進 not_applicable(candidate、force、reason 原文)。
- 「轉綠?」是「否」的列不列。

§5.3 模擬需求變化表(| 改變原因 | 模擬的需求變化 | 動到的模組 | 結果 |)每一列列進 simulations:
reason、change、modules_text(動到的模組原文)、result、modules(從原文抽出的所有 `模N`,依出現順序、不重複)。

輸出 JSON 到 stdout(design、extensible、not_applicable、simulations、summary)。
exit code:正常 0;參數或檔案錯誤、找不到 §6 或 §5.3(或其中的表)2。
"""

import argparse
import json
import re
import sys
from pathlib import Path

EXTENSIBLE = re.compile(
    r"擴充\s*(?P<x>.+?)\s*時\s*[,,]?\s*只要\s*新增\s*(?P<y>.+?)\s*[,,]\s*不必\s*修改\s*(?P<z>.+?)\s*[。.;;]?\s*$"
)
ASSEMBLY = re.compile(r"^\s*-\s*組裝\s*[::]\s*(.*)$")
MODULE_ID = re.compile(r"模\d+")


def fail(message: str) -> None:
    print(f"錯誤: {message}", file=sys.stderr)
    sys.exit(2)


def cells(line: str) -> list[str]:
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def prose_lines(lines: list[str]) -> list[tuple[int, str]]:
    out, fenced = [], False
    for number, line in enumerate(lines, start=1):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if not fenced:
            out.append((number, line))
    return out


def section(numbered: list[tuple[int, str]], pattern: re.Pattern, level: int) -> list[tuple[int, str]] | None:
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


def tables(numbered: list[tuple[int, str]]) -> list[tuple[list[str], list[tuple[int, list[str]]]]]:
    result, i = [], 0
    while i < len(numbered):
        line = numbered[i][1]
        nxt = numbered[i + 1][1] if i + 1 < len(numbered) else ""
        if line.strip().startswith("|") and nxt.strip().startswith("|") and all(set(c) <= set("-: ") and c for c in cells(nxt)):
            header, rows = cells(line), []
            i += 2
            while i < len(numbered) and numbered[i][1].strip().startswith("|"):
                rows.append((numbered[i][0], cells(numbered[i][1])))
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


def candidate_records(section6: list[tuple[int, str]]) -> list[tuple[str, list[tuple[int, str]]]]:
    """把 §6 切成每個 `### 候N` 一段。"""
    records: list[tuple[str, list[tuple[int, str]]]] = []
    for number, line in section6:
        m = re.match(r"^###\s+(候\d+)(\s|$)", line)
        if m:
            records.append((m.group(1), []))
        elif re.match(r"^###\s", line):
            records.append(("", []))
        elif records:
            records[-1][1].append((number, line))
    return [r for r in records if r[0]]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--design", required=True, type=Path, help="設計文件的路徑(specs/truth/design/<端點>.md)")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    if not args.design.is_file():
        fail(f"找不到設計文件 {args.design};--design 要給 specs/truth/design/<端點>.md 的路徑。")
    try:
        lines = args.design.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError as exc:
        fail(f"設計文件 {args.design} 不是 UTF-8 文字檔({exc})。")
    numbered = prose_lines(lines)

    section6 = section(numbered, re.compile(r"^## 6\.(\s|$)"), 2)
    if section6 is None:
        fail(f"設計文件 {args.design} 裡找不到 `## 6. 模式紀錄`;格式以 design-plan 的 templates/design.md 為準。")
    section53 = section(numbered, re.compile(r"^### 5\.3(\s|$)"), 3)
    if section53 is None:
        fail(f"設計文件 {args.design} 裡找不到 `### 5.3 模擬需求變化`;格式以 design-plan 的 templates/design.md 為準。")

    extensible, not_applicable = [], []
    for candidate, record in candidate_records(section6):
        context = section(record, re.compile(r"^#### Resulting Context"), 4)
        if context is None:
            print(f"警告: {candidate} 沒有 `#### Resulting Context`,略過", file=sys.stderr)
            continue
        header, rows = find_table(context, "轉綠")
        if header is None:
            print(f"警告: {candidate} 的 Resulting Context 裡沒有表頭含「轉綠?」的表,略過", file=sys.stderr)
            continue
        assembly = next((m.group(1).strip() for _, line in context if (m := ASSEMBLY.match(line))), None)
        force_col, green_col, reason_col = column(header, "Force", 0), column(header, "轉綠", 1), column(header, "理由", 2)
        for number, row in rows:
            if not cell(row, green_col).startswith("是"):
                continue
            reason = cell(row, reason_col)
            m = EXTENSIBLE.search(reason)
            if m:
                extensible.append({"candidate": candidate, "force": cell(row, force_col), "line": number,
                                   "x": m.group("x"), "y": m.group("y"), "z": m.group("z"),
                                   "reason": reason, "assembly": assembly})
            else:
                not_applicable.append({"candidate": candidate, "force": cell(row, force_col), "line": number, "reason": reason})

    header, rows = find_table(section53, "模擬的需求變化")
    if header is None:
        fail(f"設計文件 {args.design} 的 §5.3 裡找不到表頭含「模擬的需求變化」的表。")
    reason_col, change_col = column(header, "改變原因", 0), column(header, "模擬的需求變化", 1)
    modules_col, result_col = column(header, "動到的模組", 2), column(header, "結果", 3)
    simulations = []
    for number, row in rows:
        text = cell(row, modules_col)
        modules = list(dict.fromkeys(MODULE_ID.findall(text)))
        simulations.append({"line": number, "reason": cell(row, reason_col), "change": cell(row, change_col),
                            "modules_text": text, "result": cell(row, result_col), "modules": modules})

    result = {
        "design": str(args.design),
        "extensible": extensible,
        "not_applicable": not_applicable,
        "simulations": simulations,
        "summary": {"extensible": len(extensible), "not_applicable": len(not_applicable), "simulations": len(simulations)},
    }
    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    print(f"可擴充 {len(extensible)} 列、不適用 {len(not_applicable)} 列、模擬需求變化 {len(simulations)} 列", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
