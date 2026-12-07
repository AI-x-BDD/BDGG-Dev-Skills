# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "gherkin-official>=43,<44",
# ]
# ///
"""寫出這次 Plan 的需求覆蓋表,並檢查 spec.md 的每條 FR 都有端點的 Example 驗到,或在退回清單寫明交給誰。

讀三種輸入:
  - Plan 的 spec.md:`- **FR-003**:…`、`- **NFR-006**(適用:…):…` 這種開頭的每一行是一條需求
  - 每個 --endpoints 資料夾裡這次迭代的 Example:標籤裡有 `@<NNN>-…` 的 Example,<NNN> 是 Plan 資料夾名稱開頭的三位數;
    它的 `@<NNN>-FR-…`、`@<NNN>-NFR-…` 是它驗的需求,`@<NNN>-旅程N` 或 `@<NNN>-規格` 是它的來源,其餘 `@<NNN>-…` 是案例 ID
  - Plan 的 features/退回清單.md 裡表頭有「為什麼不寫成 Example」的那張表:每一列第一欄的 FR 編號是不寫成 Example 的需求,表頭「交給」那一欄是交給誰
  - 同一份退回清單裡表頭有「為什麼展不開」的那張表:「步驟原文」欄提到的 FR 編號是已退回使用者待釐清結果的需求,狀態寫「退回:待釐清」,
    這條 FR 還沒有 Example,但已經有人能回覆,所以不擋下一步;釐清後補上 Example 並刪掉那一列

寫出 --write 指定的需求覆蓋表(Markdown):每條 FR、NFR 一列,每個端點一欄列出驗它的 Rule 標題與案例 ID(標出旅程或規格),
最後一欄是狀態:有 Example、退回:<交給>、退回:待釐清 或 缺;NFR 只列不判。

三項檢查,結果以 JSON 寫到 stdout;有任何一項不過時 exit code 是 1,解析失敗或參數錯誤時是 2:
  1. 每條 FR 至少有一個 Example 標到它,或列在退回清單〈不寫成 Example 的需求〉,或在〈展不開的步驟〉的步驟原文寫明待釐清
  2. 標 `@<NNN>-規格` 的 Example 標的 FR、NFR 都存在於 spec.md
  3. 〈不寫成 Example 的需求〉列的 FR 存在於 spec.md,而且沒有 Example 標到它
"""

import argparse
import json
import re
import sys
from pathlib import Path

from gherkin.errors import CompositeParserException, ParserError
from gherkin.parser import Parser

PLAN_DIR = re.compile(r"^(\d{3})-")
SPEC_LINE = re.compile(r"^\s*-\s*\*\*((?:N)?FR-\d+)\*\*\s*(?:[((][^))]*[))])?\s*[::]\s*(.+?)\s*$")
REQUIREMENT_ID = re.compile(r"(?:N)?FR-\d+")
JOURNEY = re.compile(r"^旅程(\d+)$")
SPEC_SOURCE = "規格"
WAIVER_HEADER = "為什麼不寫成 Example"
TO_HEADER = "交給"
PENDING_HEADER = "為什麼展不開"
STEP_HEADER = "步驟原文"
PENDING_STATUS = "退回:待釐清"
SUMMARY_LIMIT = 40


def fail(message: str) -> int:
    print(f"錯誤: {message}", file=sys.stderr)
    return 2


def read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        print(f"錯誤: 找不到 {path}。請確認路徑。", file=sys.stderr)
    except UnicodeDecodeError:
        print(f"錯誤: {path} 不是 UTF-8 編碼。請轉存成 UTF-8 再執行。", file=sys.stderr)
    return None


def summary(text: str) -> str:
    first = re.split(r"[。;;]", text, maxsplit=1)[0]
    return first if len(first) <= SUMMARY_LIMIT else first[:SUMMARY_LIMIT] + "…"


def read_spec(path: Path) -> dict[str, str] | None:
    """spec.md 的需求,{編號: 第一句};同一編號出現多次時取第一次。"""
    text = read_text(path)
    if text is None:
        return None
    found: dict[str, str] = {}
    for line in text.splitlines():
        match = SPEC_LINE.match(line)
        if match and match.group(1) not in found:
            found[match.group(1)] = summary(match.group(2))
    return found


def split_row(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def read_waivers(path: Path) -> list[dict] | None:
    """退回清單〈不寫成 Example 的需求〉的每一列;沒有退回清單或沒有這張表時是空的。"""
    if not path.is_file():
        return []
    text = read_text(path)
    if text is None:
        return None
    rows: list[dict] = []
    to_column: int | None = None
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.lstrip().startswith("|"):
            to_column = None
            continue
        cells = split_row(line)
        if WAIVER_HEADER in cells:
            to_column = next((i for i, c in enumerate(cells) if c.startswith(TO_HEADER)), len(cells) - 1)
            continue
        if to_column is None or all(set(c) <= set("-: ") for c in cells):
            continue
        match = REQUIREMENT_ID.search(cells[0])
        rows.append({"line": number, "requirement": match.group(0) if match else None, "to": cells[to_column] if len(cells) > to_column else "", "text": cells[0]})
    return rows


def read_pending(path: Path) -> set[str] | None:
    """退回清單〈展不開的步驟〉「步驟原文」欄提到的 FR 編號:已退回使用者待釐清,還沒有 Example。"""
    if not path.is_file():
        return set()
    text = read_text(path)
    if text is None:
        return None
    found: set[str] = set()
    step_column: int | None = None
    for line in text.splitlines():
        if not line.lstrip().startswith("|"):
            step_column = None
            continue
        cells = split_row(line)
        if PENDING_HEADER in cells:
            step_column = next((i for i, c in enumerate(cells) if c == STEP_HEADER), None)
            continue
        if step_column is not None and len(cells) > step_column:
            found.update(m.group(0) for m in REQUIREMENT_ID.finditer(cells[step_column]) if m.group(0).startswith("FR-"))
    return found


def scenarios(feature: dict) -> list[tuple[str | None, dict]]:
    found: list[tuple[str | None, dict]] = []
    for child in feature.get("children", []):
        if "scenario" in child:
            found.append((None, child["scenario"]))
        elif "rule" in child:
            found.extend((child["rule"]["name"], c["scenario"]) for c in child["rule"]["children"] if "scenario" in c)
    return found


def read_examples(folder: Path, prefix: str) -> list[dict] | None:
    """這個端點這次迭代的每個 Example(Scenario Outline 的每個 Examples 區塊各算一個)。"""
    mine = f"@{prefix}-"
    found: list[dict] = []
    for path in sorted(folder.rglob("*.feature")):
        text = read_text(path)
        if text is None:
            return None
        try:
            feature = Parser().parse(text)["feature"]
        except (CompositeParserException, ParserError) as error:
            print(f"錯誤: {path} 不是合法的 Gherkin:{error}。請先修正語法。", file=sys.stderr)
            return None
        if feature is None:
            continue
        for rule, example in scenarios(feature):
            blocks = example.get("examples", [])
            tag_sets = [example["tags"] + block["tags"] for block in blocks] or [example["tags"]]
            for tags in tag_sets:
                names = [t["name"].removeprefix(mine) for t in tags if t["name"].startswith(mine)]
                if not names:
                    continue
                requirements = [n for n in names if REQUIREMENT_ID.fullmatch(n)]
                sources = [n for n in names if n == SPEC_SOURCE or JOURNEY.match(n)]
                cases = [n for n in names if n not in requirements and n not in sources]
                found.append(
                    {
                        "file": f"{folder.name}/{path.relative_to(folder).as_posix()}",
                        "line": example["location"]["line"],
                        "rule": rule if rule is not None else example["name"],
                        "case": cases[0] if cases else example["name"],
                        "source": "規格" if SPEC_SOURCE in sources else "、".join(sources) or "沒有來源",
                        "requirements": requirements,
                    }
                )
    return found


def cell(text: str) -> str:
    return text.replace("|", "\\|")


def render(spec: dict[str, str], endpoints: list[str], hits: dict[str, dict[str, list[dict]]], waived: dict[str, str], status: dict[str, str]) -> str:
    lines = ["# 需求覆蓋", "", "由 `check_spec_coverage.py` 產生,不要手改。每條需求一列,每個端點一欄列出驗它的 Rule 與案例 ID;NFR 只列不判。", ""]
    lines.append("| 需求 | 內容 | " + " | ".join(endpoints) + " | 狀態 |")
    lines.append("|---|---|" + "---|" * len(endpoints) + "---|")
    for requirement, text in spec.items():
        cells = []
        for endpoint in endpoints:
            grouped: dict[str, list[str]] = {}
            for hit in hits.get(requirement, {}).get(endpoint, []):
                grouped.setdefault(hit["rule"], []).append(f"{hit['case']} {hit['source']}")
            cells.append("<br>".join(f"{cell(rule)}({'、'.join(cases)})" for rule, cases in grouped.items()) or "—")
        lines.append(f"| {requirement} | {cell(text)} | " + " | ".join(cells) + f" | {status[requirement]} |")
    return "\n".join(lines) + "\n"


def check(rule: str, violations: list[dict], evidence: str) -> dict:
    return {"rule": rule, "result": "不過" if violations else "過", "evidence": evidence if not violations else f"{len(violations)} 個不符項", "violations": violations}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--plan", required=True, type=Path, help="這次 Plan 的資料夾(specs/plans/<NNN>-<名稱>),讀它的 spec.md 與 features/退回清單.md")
    parser.add_argument("--endpoints", required=True, type=Path, action="append", help="Truth 的一個端點資料夾(specs/truth/features/<端點>);每個端點給一次")
    parser.add_argument("--write", required=True, type=Path, help="需求覆蓋表要寫到的路徑,通常是 <Plan 資料夾>/features/需求覆蓋.md")
    args = parser.parse_args()

    match = PLAN_DIR.match(args.plan.name)
    if not match:
        return fail(f"--plan {args.plan} 的資料夾名稱不是 <三位數>-<名稱>。請給 specs/plans/ 底下這次 Plan 的資料夾")
    prefix = match.group(1)
    for folder in args.endpoints:
        if not folder.is_dir():
            return fail(f"--endpoints {folder} 不是資料夾。請給 specs/truth/features/<端點>")

    spec = read_spec(args.plan / "spec.md")
    if spec is None:
        return 2
    if not any(k.startswith("FR-") for k in spec):
        return fail(f"{args.plan / 'spec.md'} 裡找不到 `- **FR-001**:…` 這種寫法的需求。請確認 spec.md 照 specify 的格式寫")
    waivers = read_waivers(args.plan / "features" / "退回清單.md")
    if waivers is None:
        return 2

    pending = read_pending(args.plan / "features" / "退回清單.md")
    if pending is None:
        return 2

    endpoints = [folder.name for folder in args.endpoints]
    hits: dict[str, dict[str, list[dict]]] = {}
    source_violations: list[dict] = []
    for folder in args.endpoints:
        examples = read_examples(folder, prefix)
        if examples is None:
            return 2
        for example in examples:
            for requirement in example["requirements"]:
                hits.setdefault(requirement, {}).setdefault(folder.name, []).append(example)
                if example["source"] == SPEC_SOURCE and requirement not in spec:
                    source_violations.append({"file": example["file"], "line": example["line"], "requirement": requirement, "reason": f"{example['file']} 第 {example['line']} 行「{example['case']}」標了 @{prefix}-{SPEC_SOURCE} 與 @{prefix}-{requirement},spec.md 卻沒有 {requirement}。改標它真正取自的需求編號,或刪掉這個 Example(spec.md 沒寫的不展開)"})

    waived: dict[str, str] = {}
    waiver_violations: list[dict] = []
    for row in waivers:
        requirement = row["requirement"]
        if requirement is None:
            waiver_violations.append({"line": row["line"], "reason": f"退回清單第 {row['line']} 行〈不寫成 Example 的需求〉的第一欄「{row['text']}」沒有 FR 編號。寫成 `FR-003:<spec.md 的需求原文>`"})
        elif requirement not in spec:
            waiver_violations.append({"line": row["line"], "requirement": requirement, "reason": f"退回清單第 {row['line']} 行列了 {requirement},spec.md 卻沒有這條需求。改成 spec.md 裡的編號,或刪掉這一列"})
        elif requirement in hits:
            waiver_violations.append({"line": row["line"], "requirement": requirement, "reason": f"退回清單第 {row['line']} 行說 {requirement} 不寫成 Example,{'、'.join(hits[requirement])} 卻有 Example 標到它。二擇一:刪掉這一列,或拿掉那些 Example 的 @{prefix}-{requirement}"})
        else:
            waived[requirement] = row["to"]

    status: dict[str, str] = {}
    missing: list[dict] = []
    for requirement in spec:
        if requirement in hits:
            status[requirement] = "有 Example"
        elif requirement in waived:
            status[requirement] = f"退回:{waived[requirement]}"
        elif requirement in pending:
            status[requirement] = PENDING_STATUS
        elif requirement.startswith("FR-"):
            status[requirement] = "缺"
            missing.append({"requirement": requirement, "reason": f"{requirement}「{spec[requirement]}」沒有任何 Example 標 @{prefix}-{requirement}。照 spec.md 寫明的值在負責的端點補 Example(沒有旅程走到就標 @{prefix}-{SPEC_SOURCE}),或在退回清單〈不寫成 Example 的需求〉寫明交給量測、人工或結構;規格沒寫結果的,在〈展不開的步驟〉的步驟原文開頭寫 {requirement} 退回待釐清"})
        else:
            status[requirement] = "—"

    args.write.parent.mkdir(parents=True, exist_ok=True)
    args.write.write_text(render(spec, endpoints, hits, waived, status), encoding="utf-8")

    checks = [
        check("每條 FR 至少有一個 Example 標到它,或列在退回清單〈不寫成 Example 的需求〉、〈展不開的步驟〉", missing, "每條 FR 都有 Example 或寫明交給誰"),
        check(f"標 @{prefix}-{SPEC_SOURCE} 的 Example 標的 FR、NFR 都存在於 spec.md", source_violations, "規格的 Example 標的需求都在 spec.md"),
        check("〈不寫成 Example 的需求〉列的 FR 存在於 spec.md,而且沒有 Example 標到它", waiver_violations, f"退回清單列了 {len(waived)} 條不寫成 Example 的 FR,都對得上"),
    ]
    per_endpoint = {e: sorted(r for r, by in hits.items() if e in by and r.startswith("FR-")) for e in endpoints}
    passed = all(c["result"] == "過" for c in checks)
    bad = sum(len(c["violations"]) for c in checks)
    print(f"spec.md 有 {sum(k.startswith('FR-') for k in spec)} 條 FR、{sum(k.startswith('NFR-') for k in spec)} 條 NFR;{bad} 個不符項", file=sys.stderr)
    print(json.dumps({"plan": prefix, "written": str(args.write), "fr_by_endpoint": {e: len(v) for e, v in per_endpoint.items()}, "missing": [m["requirement"] for m in missing], "pending_clarification": [r for r in spec if status[r] == PENDING_STATUS], "checks": checks, "passed": passed}, ensure_ascii=False, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
