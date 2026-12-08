# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""檢查一個 phase 交回的憲法對照表是否完整:條文檔的每一條條文都有一列,而且那一列寫得出位置或不適用的原因。

只檢查完整性,不讀程式碼核對內容對不對;內容的正確性交給 Acceptance Gate 與評審。
條文檔是 constitution_rules.py 存下來的 JSON(articles 的每一條有 file 與 name)。
對照表是 Markdown 檔裡 `## 憲法對照` 底下的表,三欄:條文、結果、位置或原因。
  條文          寫成 <產出物>〈條文名稱〉,產出物是憲法檔的檔名去掉 .md(例如 step-definition〈檔名以 _steps 結尾〉)
  結果          只能是「符合」或「不適用」;寫「不符合」或其他字都算不過
  位置或原因    符合的要有至少一個 `檔案:行號`;不適用的要寫出原因
同一個檔還要有 `## 既有違反` 底下的表,表頭三欄照 bdd 驗收紀錄的樣板:條文、檔案、位置;沒有既有違反時留一列「無」。
條文檔沒有任何條文時直接通過,不需要對照表。
結果以 JSON 寫到 stdout;有任何一項不過時 exit code 是 1;條文檔或對照表讀不到時是 2。
"""

import argparse
import json
import re
import sys
from pathlib import Path

HEADING = "## 憲法對照"
EXISTING_HEADING = "## 既有違反"
EXISTING_COLUMNS = ["條文", "檔案", "位置"]
KEY = re.compile(r"^`?([\w.-]+)〈(.+)〉`?$")
LOCATION = re.compile(r"[^\s`|:]+\.[A-Za-z0-9]+:\d+")
PLACEHOLDER = {"", "無", "-", "—", "沒有"}


def fail(message: str) -> int:
    print(f"錯誤: {message}", file=sys.stderr)
    return 2


def table_header(text: str, heading: str) -> list[str] | None:
    """取出某個標題底下第一張表的表頭欄名;找不到標題回傳 None,標題底下沒有表回傳空清單。"""
    lines = text.splitlines()
    try:
        start = next(i for i, line in enumerate(lines) if line.strip() == heading)
    except StopIteration:
        return None
    for line in lines[start + 1 :]:
        if line.startswith("## "):
            break
        if line.strip().startswith("|"):
            return [c.strip() for c in line.strip().strip("|").split("|")]
    return []


def table_rows(text: str) -> list[list[str]] | None:
    """取出 `## 憲法對照` 底下第一張表的資料列;找不到這個標題時回傳 None。"""
    lines = text.splitlines()
    try:
        start = next(i for i, line in enumerate(lines) if line.strip() == HEADING)
    except StopIteration:
        return None
    rows: list[list[str]] = []
    for line in lines[start + 1 :]:
        if line.startswith("## "):
            break
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and (cells[0] == "條文" or set(cells[0]) <= {"-", ":"}):
            continue
        rows.append(cells)
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--articles", required=True, type=Path, help="constitution_rules.py 的輸出存成的 JSON 檔,例如 session 暫存區的 constitution.json")
    parser.add_argument("--table", required=True, type=Path, help="含 `## 憲法對照` 表的 Markdown 檔,例如 session 暫存區的 constitution-phase4.md;條文檔沒有條文時這個檔可以不存在")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    try:
        data = json.loads(args.articles.read_text(encoding="utf-8"))
        articles = data["articles"]
    except (OSError, json.JSONDecodeError, KeyError, TypeError) as error:
        return fail(f"讀不到條文檔 {args.articles}:{error};--articles 要給 constitution_rules.py 的 stdout 存成的 JSON 檔")

    expected = [(Path(a["file"]).stem, a["name"]) for a in articles]
    if not expected:
        print(json.dumps({"passed": True, "articles": 0, "rows": 0, "violations": [],
                          "note": "條文檔沒有條文,不需要對照表"}, ensure_ascii=False, indent=2))
        return 0

    try:
        text = args.table.read_text(encoding="utf-8")
        rows = table_rows(text)
    except OSError as error:
        return fail(f"讀不到對照表 {args.table}:{error};條文檔有 {len(expected)} 條條文,--table 要給含 `{HEADING}` 表的 Markdown 檔")
    if rows is None:
        return fail(f"{args.table} 裡沒有 `{HEADING}` 這個標題;對照表要放在它底下,三欄是 條文、結果、位置或原因")

    violations: list[dict] = []
    seen: dict[tuple[str, str], list[str]] = {}
    for cells in rows:
        key = KEY.match(cells[0]) if cells else None
        if not key or len(cells) < 3:
            violations.append({"row": " | ".join(cells), "message": "這一列不是三欄,或條文欄沒有寫成 <產出物>〈條文名稱〉"})
            continue
        seen[(key.group(1), key.group(2).strip())] = cells

    for artifact, name in expected:
        label = f"{artifact}〈{name}〉"
        cells = seen.get((artifact, name))
        if cells is None:
            violations.append({"row": label, "message": "對照表沒有這條條文的列"})
            continue
        result, detail = cells[1], cells[2]
        if result == "符合":
            if not LOCATION.search(detail):
                violations.append({"row": label, "message": f"結果是符合,但「{detail}」裡沒有 `檔案:行號`"})
        elif result == "不適用":
            if detail in PLACEHOLDER:
                violations.append({"row": label, "message": "結果是不適用,但沒有寫原因"})
        else:
            violations.append({"row": label, "message": f"結果欄是「{result}」;只能是「符合」或「不適用」,不符合的要改到符合才交回"})

    header = table_header(text, EXISTING_HEADING)
    if header is None:
        violations.append({"row": EXISTING_HEADING, "message": f"沒有 `{EXISTING_HEADING}` 這一段;沒有既有違反時也要留這一段,表裡寫一列「無」"})
    elif header != EXISTING_COLUMNS:
        found = "、".join(header) if header else "(沒有表)"
        violations.append({"row": EXISTING_HEADING, "message": f"`{EXISTING_HEADING}` 的表頭是「{found}」;要照樣板寫成「{'、'.join(EXISTING_COLUMNS)}」三欄"})

    extra = [f"{a}〈{n}〉" for (a, n) in seen if (a, n) not in expected]
    passed = not violations
    print(json.dumps({"passed": passed, "articles": len(expected), "rows": len(rows),
                      "violations": violations, "not_in_articles": extra}, ensure_ascii=False, indent=2))
    print(f"條文 {len(expected)} 條,對照表 {len(rows)} 列,{len(violations)} 個不符項", file=sys.stderr)
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
