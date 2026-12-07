# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "gherkin-official>=43,<44",
# ]
# ///
"""檢查 dsl-refine 這次迭代在 specs/truth/features/<端點>/ 改出來的 Feature File:和 acceptance 的追溯、單一 When、和 truth-changes.md 對不對得上。

Truth 的端點資料夾裡有別次迭代的 Feature File 與標籤;這支腳本只看這次迭代的:
  - 這次迭代的 Example = 標籤裡有 `@<NNN>-…` 的 Example,<NNN> 是 Plan 資料夾名稱開頭的三位數(`004-chat-after-start` → 004)
  - 這次迭代改到的 Rule = Plan 的 truth-changes.md 登記為 ADD 或 MODIFY 的 `Rule「…」`,以及登記為 `(整個檔)` ADD 的檔裡的每一條 Rule
別次迭代的 Example 沒有對到這次的旅程、歷史檔裡有多個 When,都不報。

五項檢查,結果只由檔案內容決定,以 JSON 寫到 stdout;有任何一項不過時 exit code 是 1:
  1. 旅程覆蓋:acceptance 的每個 @旅程N,每個「適用」的端點至少有一個 Example 標 `@<NNN>-旅程N`。
     端點在自己 dsl.md「展開說明」表用一列 `@<NNN>-旅程N | 本端點沒有對應 | 原因` 宣告某旅程不適用本端點;
     宣告的旅程不要求覆蓋,但該端點不能有 Example 標到它,也必須寫原因,宣告的旅程要存在於 acceptance
  2. 來源 tag 對得上:這次迭代的每個 Example 都有 `@<NNN>-旅程N` 或 `@<NNN>-規格`,兩者不同時出現;旅程的 N 在 acceptance 裡存在,
     標 `@<NNN>-規格`(取自 spec.md、沒有旅程走到)的 Example 至少有一個 `@<NNN>-FR-…` 或 `@<NNN>-NFR-…`;
     登記為 ADD 的 Rule(或整個檔 ADD)底下的每個 Example 都要是這次迭代的 Example
  3. 單一 When:這次迭代改到的 Rule 底下,每個 Example 的動作步驟恰好 1 個。And、But 沿用它前一個步驟的類型,
     所以接在 When 後面的 And 也算動作步驟;Background 的步驟不算
  4. 清單對得上 Feature File:登記為 ADD、MODIFY 的 Rule 在那個檔裡找得到(標題是改完之後的);登記為 DELETE 的 Rule 已經不在;
     這次迭代的每個 Example 都在登記為 ADD 或 MODIFY 的 Rule 底下
  5. 依賴定義都判讀過(給 --impact 才檢查,沒給時結果是「未檢查」、不算不過):--impact 是
     `find_truth_impact.py --from-changes` 的 JSON;清單裡每條 MODIFY、DELETE 的 Rule 的 depends_on,每一項在 Plan 的
     `features/依賴定義判讀.md` 都被涵蓋:表是一個定義一列,依賴的定義欄相同、Rule 欄(多條以 <br> 分隔)含那條 Rule 即涵蓋
     (標題寫改之前或改之後的都認,句型的元素有沒有 Given/When/Then 前綴都認);清單登記為 `(整個檔)` DELETE 的檔沒有 Rule 標題,
     那一列的 Rule 欄寫了這個檔的任一條 Rule,或寫 `<端點>/<檔名>.feature (整個檔)`,即涵蓋;同一個定義只能有一列;
     每一列的還成立嗎只寫成立或不成立;成立的處置是「不改」;不成立的處置以 MODIFY 開頭,而且 truth-changes.md 有 dsl-refine
     登記的那個定義的 MODIFY 列。Rule 欄的 `同句搜出:<來源定義>` 是 dsl-refine 用不成立的那句話搜出的定義,腳本只核對它那一列
     的判定與處置,不核對有沒有搜齊(腳本看不到);表的 CH 欄不核對。
Scenario Outline 先看它自己的步驟序列,Examples 區塊的 tag 與 Outline 的 tag 一起算。
acceptance 是 Plan 自己的檔,旅程 tag 不帶前綴(`@旅程1`);寫成 `@<NNN>-旅程1` 也認。

限制:只檢查旅程層級的追溯,不檢查 acceptance 每個 Then 有沒有被展開;spec.md 的每條 FR 有沒有 Example 驗到,由 check_spec_coverage.py 檢查;每個 Rule 是不是只有一個驗證面向也判斷不了,要人工看。
清單和 git diff 一不一致、CH 有沒有登記,由 check_truth_changes.py 檢查,這支不重複。
"""

import argparse
import json
import re
import sys
from pathlib import Path

from gherkin.errors import CompositeParserException, ParserError
from gherkin.parser import Parser

JOURNEY = re.compile(r"^@(?:(\d{3})-)?旅程(\d+)$")
SPEC_SOURCE = "規格"
REQUIREMENT = re.compile(r"^@(\d{3})-N?FR-\d+$")
PLAN_DIR = re.compile(r"^(\d{3})-")
NO_COUNTERPART = "本端點沒有對應"
WHOLE_FILE = "(整個檔)"
LIST_COLUMNS = 5
JUDGEMENT_FILE = Path("features") / "依賴定義判讀.md"
JUDGEMENT_COLUMNS = ["CH", "Rule", "依賴的定義", "還成立嗎", "理由", "處置"]
RULE_CELL = re.compile(r"^`?([^`]+?\.feature)`?\s*Rule「(.*)」$")
WHOLE_CELL = re.compile(r"^`?([^`]+?\.feature)`?\s*" + re.escape(WHOLE_FILE) + "$")
RULE_SEPARATOR = re.compile(r"<br\s*/?>")
SEARCHED = re.compile(r"^同句搜出[::]\s*\S")
DEF_CELL = re.compile(r"^`?(features/[^`]+?/dsl\.md)`?\s*(.+)$")
STEP_PREFIX = re.compile(r"^(?:Given|When|Then) (?=句型「)")
OWNER = "dsl-refine"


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


def parse(path: Path) -> dict | None:
    text = read_text(path)
    if text is None:
        return None
    try:
        return Parser().parse(text)["feature"]
    except (CompositeParserException, ParserError) as error:
        print(f"錯誤: {path} 不是合法的 Gherkin:{error}。請先修正語法。", file=sys.stderr)
        return None


def scenarios(feature: dict) -> list[tuple[str | None, dict]]:
    """Feature 底下所有 Scenario 與 Scenario Outline,連同它所在 Rule 的標題(不在 Rule 裡的是 None)。"""
    found: list[tuple[str | None, dict]] = []
    for child in feature.get("children", []):
        if "scenario" in child:
            found.append((None, child["scenario"]))
        elif "rule" in child:
            found.extend((child["rule"]["name"], c["scenario"]) for c in child["rule"]["children"] if "scenario" in c)
    return found


def rule_titles(feature: dict) -> set[str]:
    return {child["rule"]["name"] for child in feature.get("children", []) if "rule" in child}


def declared_no_counterpart(folder: Path, prefix: str) -> dict[int, str] | None:
    """端點 dsl.md「展開說明」表裡 `@<NNN>-旅程N | 本端點沒有對應 | 原因` 的宣告,回傳 {N: 原因};只認這次迭代前綴的列,沒有 dsl.md 就是沒有宣告。"""
    path = folder / "dsl.md"
    if not path.is_file():
        return {}
    text = read_text(path)
    if text is None:
        return None
    declared: dict[int, str] = {}
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 3 or not line.lstrip().startswith("|"):
            continue
        match = JOURNEY.match(cells[0].strip("`"))
        if match and match.group(1) == prefix and cells[1].strip("`") == NO_COUNTERPART:
            declared[int(match.group(2))] = cells[2]
    return declared


def journeys_of(tags: list[dict], prefixes: tuple[str | None, ...]) -> set[int]:
    return {int(m.group(2)) for t in tags if (m := JOURNEY.match(t["name"])) and m.group(1) in prefixes}


def count_whens(steps: list[dict]) -> int:
    """動作步驟的數量。And、But 沿用前一個步驟的類型。"""
    current = None
    total = 0
    for step in steps:
        kind = step.get("keywordType")
        if kind in ("Context", "Action", "Outcome"):
            current = kind
        if current == "Action":
            total += 1
    return total


def rule_of(element: str) -> str | None:
    """清單「元素」欄的 `Rule「改完之後的標題」(原「舊標題」)` → 改完之後的標題;不是 Rule 的元素回傳 None。標題裡可以有「」。"""
    if not element.startswith("Rule「"):
        return None
    body = element[len("Rule「"):]
    if "」(原「" in body and body.endswith("」)"):
        return body[: body.rindex("」(原「")]
    return body[:-1] if body.endswith("」") else None


def read_changes(path: Path) -> dict[str, dict] | None:
    """truth-changes.md 裡登記在 Feature File 上的列 → {`features/<端點>/<檔名>`: {"whole": 動作或 None, "rules": {Rule 標題: 動作}}}。"""
    text = read_text(path)
    if text is None:
        return None
    changes: dict[str, dict] = {}
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip().startswith("|"):
            continue
        row = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
        if len(row) != LIST_COLUMNS or all(set(c) <= set("-: ") for c in row):
            continue
        name, element, action = row[0].strip("`"), row[1], row[2]
        if not name.endswith(".feature"):
            continue
        entry = changes.setdefault(name, {"whole": None, "rules": {}})
        if element == WHOLE_FILE:
            entry["whole"] = action
            continue
        title = rule_of(element)
        if title is None:
            print(f"錯誤: {path} 第 {number} 行的元素「{element}」看不懂。Feature File 的元素寫 `Rule「<改完之後的標題>」`(改了標題時後面接 `(原「<舊標題>」)`)或 `{WHOLE_FILE}`。", file=sys.stderr)
            return None
        entry["rules"][title] = action
    return changes


def split_row(line: str) -> list[str]:
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def norm_name(name: str) -> str:
    """定義的元素寫法:去掉外層反引號與句型前面的 Given/When/Then。"""
    return STEP_PREFIX.sub("", name.strip().strip("`"))


def old_title(element: str) -> str | None:
    if "」(原「" in element and element.endswith("」)"):
        return element[element.rindex("」(原「") + len("」(原「"):-2]
    return None


def check_dependencies(plan: Path, impact_path: Path) -> tuple[list[dict], str] | None:
    """〈依賴定義都判讀過〉:回傳 (不符項, 過的時候的證據);檔案讀不到或格式不對時印錯誤並回傳 None。"""
    text = read_text(impact_path)
    if text is None:
        return None
    try:
        impact = json.loads(text)
    except json.JSONDecodeError as error:
        print(f"錯誤: {impact_path} 不是 JSON:{error}。--impact 要給 find_truth_impact.py --from-changes 寫到 stdout 的那份 JSON。", file=sys.stderr)
        return None
    if not isinstance(impact, dict) or impact.get("mode") != "from-changes":
        print(f"錯誤: {impact_path} 不是 find_truth_impact.py --from-changes 的輸出(mode 不是 from-changes)。請用 --from-changes 重跑再給 --impact。", file=sys.stderr)
        return None
    items = []
    for element in impact.get("elements", []):
        truth_file = element.get("truth_file", "")
        if not truth_file.endswith(".feature") or element.get("action") not in ("MODIFY", "DELETE"):
            continue
        whole = element.get("element") == WHOLE_FILE
        titles = {rule_of(element.get("element", "")), old_title(element.get("element", ""))} - {None}
        for dep in element.get("depends_on", []):
            items.append({"feature": truth_file.removeprefix("features/"), "titles": titles, "whole": whole, "dsl": dep["dsl"], "name": norm_name(dep["name"])})
    if not items:
        return [], "清單裡 MODIFY、DELETE 的 Rule 沒有依賴任何 dsl.md 定義"

    table_path = plan / JUDGEMENT_FILE
    if not table_path.is_file():
        return [{"reason": f"{table_path} 不存在,清單裡 MODIFY、DELETE 的 Rule 依賴 {len(items)} 項 dsl.md 定義卻沒有判讀;依骨架 templates/依賴定義判讀.md 逐項寫出還成立嗎"}], ""
    table_text = read_text(table_path)
    if table_text is None:
        return None
    rows = []
    violations: list[dict] = []
    for number, line in enumerate(table_text.splitlines(), start=1):
        if not line.strip().startswith("|"):
            continue
        cells = split_row(line)
        if cells == JUDGEMENT_COLUMNS or all(set(c) <= set("-: ") for c in cells):
            continue
        def_cell = DEF_CELL.match(cells[2]) if len(cells) == len(JUDGEMENT_COLUMNS) else None
        if not def_cell:
            violations.append({"line": number, "reason": f"{table_path} 第 {number} 行看不懂;每列 {len(JUDGEMENT_COLUMNS)} 欄({'、'.join(JUDGEMENT_COLUMNS)}),依賴的定義欄寫 `features/<端點>/dsl.md` 加上 depends_on 的 name"})
            continue
        rules = set()
        for part in (p.strip() for p in RULE_SEPARATOR.split(cells[1]) if p.strip()):
            if (m := RULE_CELL.match(part)):
                rules.add((m.group(1), m.group(2)))
            elif (m := WHOLE_CELL.match(part)):
                rules.add((m.group(1), WHOLE_FILE))
            elif not SEARCHED.match(part):
                violations.append({"line": number, "reason": f"{table_path} 第 {number} 行的 Rule 欄「{part}」看不懂;每條寫 `<端點>/<檔名>.feature` Rule「標題」、整個檔 DELETE 時也可以寫 `<端點>/<檔名>.feature` (整個檔),或 同句搜出:<來源定義>,多條以 <br> 分隔"})
        rows.append({"line": number, "rules": rules, "dsl": def_cell.group(1), "name": norm_name(def_cell.group(2)), "holds": cells[3], "action": cells[5]})

    changes_text = read_text(plan / "truth-changes.md")
    if changes_text is None:
        return None
    modified = set()
    for line in changes_text.splitlines():
        cells = split_row(line) if line.strip().startswith("|") else []
        if len(cells) == LIST_COLUMNS and cells[2] == "MODIFY" and cells[3] == OWNER:
            modified.add((cells[0].strip("`"), norm_name(cells[1])))

    seen: dict[tuple, int] = {}
    for row in rows:
        key = (row["dsl"], row["name"])
        label = f"{table_path.name} 第 {row['line']} 行的 {row['dsl']} {row['name']}"
        if key in seen:
            violations.append({"line": row["line"], "reason": f"{label} 和第 {seen[key]} 行是同一個定義;一個定義一列,依賴它的 Rule 都寫進同一列的 Rule 欄"})
            continue
        seen[key] = row["line"]
        if row["holds"] not in ("成立", "不成立"):
            violations.append({"line": row["line"], "reason": f"{label}:還成立嗎寫了「{row['holds']}」,只能寫成立或不成立"})
        elif row["holds"] == "成立" and row["action"] != "不改":
            violations.append({"line": row["line"], "reason": f"{label}:判成成立,處置要寫「不改」"})
        elif row["holds"] == "不成立" and not row["action"].startswith("MODIFY"):
            violations.append({"line": row["line"], "reason": f"{label}:判成不成立,處置要寫 MODIFY,並就地改掉這個定義"})
        elif row["holds"] == "不成立" and key not in modified:
            violations.append({"line": row["line"], "reason": f"{label}:判成不成立,truth-changes.md 卻沒有 {OWNER} 登記的「`{row['dsl']}` | {row['name']} | MODIFY」;就地改掉這個定義並登記"})
    for item in items:
        covered = any(r["dsl"] == item["dsl"] and r["name"] == item["name"]
                      and any(f == item["feature"] and (item["whole"] or t in item["titles"]) for f, t in r["rules"]) for r in rows)
        if not covered:
            where = f"{item['feature']} {WHOLE_FILE}" if item["whole"] else f"{item['feature']} Rule「{'/'.join(sorted(item['titles']))}」"
            violations.append({"reason": f"{where} 依賴的 {item['dsl']} {item['name']} 沒有被 {JUDGEMENT_FILE.as_posix()} 的任何一列涵蓋;在那個定義的那一列的 Rule 欄加上這條 Rule(還沒有那一列就新增一列並判讀)"})
    broken = sum(1 for r in rows if r["holds"] == "不成立")
    return violations, f"{len(items)} 項依賴都被判讀表的 {len(rows)} 列涵蓋,其中 {broken} 個定義不成立,都已登記 MODIFY"


def check(rule: str, violations: list[dict], evidence: str) -> dict:
    return {
        "rule": rule,
        "result": "不過" if violations else "過",
        "evidence": ";".join(v["reason"] for v in violations) if violations else evidence,
        "violations": violations,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--plan", required=True, type=Path, help="這次迭代的 Plan 資料夾,例如 specs/plans/004-chat-after-start;plan 前綴取自資料夾名稱開頭的三位數,變更清單讀它底下的 truth-changes.md")
    parser.add_argument("--acceptance", action="append", type=Path, help="acceptance 的 Feature File 路徑,可重複給;沒給時用 <Plan 資料夾>/features/acceptance/ 底下每一個 .feature 檔")
    parser.add_argument(
        "--endpoints",
        required=True,
        action="append",
        type=Path,
        help="一個端點在 Truth 的資料夾,放該端點的 *.feature 與 dsl.md;每個端點給一次,例如 --endpoints specs/truth/features/backend --endpoints specs/truth/features/frontend",
    )
    parser.add_argument("--impact", type=Path, help="find_truth_impact.py --plan <Plan> --repo <專案根目錄> --from-changes 的 JSON 存成的檔;給了才檢查〈依賴定義都判讀過〉,沒給時那一項是「未檢查」")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    if not args.plan.is_dir():
        return fail(f"{args.plan} 不是資料夾。--plan 要給這次迭代的 Plan 資料夾(specs/plans/<NNN>-<簡稱>)。")
    named = PLAN_DIR.match(args.plan.resolve().name)
    if not named:
        return fail(f"Plan 資料夾的名稱是 {args.plan.resolve().name},開頭不是三位數的編號。--plan 要給 specs/plans/<NNN>-<簡稱> 這一層,例如 specs/plans/004-chat-after-start。")
    prefix = named.group(1)
    mine = f"@{prefix}-"

    acceptance_files = args.acceptance or sorted((args.plan / "features" / "acceptance").glob("*.feature"))
    if not acceptance_files:
        return fail(f"{args.plan / 'features' / 'acceptance'} 底下沒有 .feature 檔。請先用 spec-by-example 寫出這次迭代的 acceptance,或用 --acceptance 指定它的路徑。")
    required: set[int] = set()
    for path in acceptance_files:
        acceptance = parse(path)
        if acceptance is None:
            return 2
        for _, example in scenarios(acceptance):
            required |= journeys_of(example["tags"], (None, prefix))
    if not required:
        names = "、".join(str(p) for p in acceptance_files)
        return fail(f"{names} 裡沒有任何 @旅程N tag。這不是 spec-by-example 交出的總驗收 Feature File,請確認路徑。")

    changes = read_changes(args.plan / "truth-changes.md")
    if changes is None:
        return 2

    coverage_violations: list[dict] = []
    tag_violations: list[dict] = []
    when_violations: list[dict] = []
    list_violations: list[dict] = []
    per_endpoint: dict[str, dict] = {}

    for folder in args.endpoints:
        if not folder.is_dir():
            return fail(f"{folder} 不是資料夾。--endpoints 要給放端點 Feature File 的資料夾(specs/truth/features/<端點>)。")
        files = sorted(folder.glob("*.feature"))
        if not files:
            return fail(f"{folder} 底下沒有 .feature 檔。請確認這個端點的 Feature File 已經寫出來。")
        declared = declared_no_counterpart(folder, prefix)
        if declared is None:
            return 2
        for n, reason in sorted(declared.items()):
            if n not in required:
                coverage_violations.append({"endpoint": folder.name, "journey": n, "reason": f"端點 {folder.name} 的 dsl.md 宣告 @{prefix}-旅程{n} 沒有對應,acceptance 沒有這條旅程"})
            elif not reason:
                coverage_violations.append({"endpoint": folder.name, "journey": n, "reason": f"端點 {folder.name} 的 dsl.md 宣告 @{prefix}-旅程{n} 沒有對應,但沒有寫原因"})
        applicable = required - set(declared)
        covered: set[int] = set()
        example_count = 0
        checked_rules = 0
        seen_files: set[str] = set()
        for path in files:
            feature = parse(path)
            if feature is None:
                return 2
            listed_name = f"features/{folder.name}/{path.name}"
            seen_files.add(listed_name)
            entry = changes.get(listed_name, {"whole": None, "rules": {}})
            whole_added = entry["whole"] == "ADD"
            titles = rule_titles(feature)
            for title, action in entry["rules"].items():
                where = {"file": f"{folder.name}/{path.name}", "rule": title}
                if action in ("ADD", "MODIFY") and title not in titles:
                    list_violations.append({**where, "reason": f"truth-changes.md 登記 {where['file']} 的 Rule「{title}」是 {action},檔案裡卻沒有這個標題的 Rule。元素欄要寫改完之後的標題,和檔案裡的一字不差"})
                elif action == "DELETE" and title in titles:
                    list_violations.append({**where, "reason": f"truth-changes.md 登記 {where['file']} 的 Rule「{title}」是 DELETE,檔案裡卻還有這條 Rule。把它連同底下的 Example 刪掉,或改掉清單"})
            checked_rules += len(titles) if whole_added else sum(1 for t, a in entry["rules"].items() if a in ("ADD", "MODIFY") and t in titles)
            for title, example in scenarios(feature):
                action = entry["rules"].get(title) if title is not None else None
                added = whole_added or action == "ADD"
                in_scope = added or action == "MODIFY"
                where = {"file": f"{folder.name}/{path.name}", "line": example["location"]["line"], "example": example["name"]}
                blocks = example.get("examples", [])
                tag_sets = [example["tags"] + block["tags"] for block in blocks] or [example["tags"]]
                this_iteration = False
                for tags in tag_sets:
                    if not any(t["name"].startswith(mine) for t in tags):
                        if added:
                            tag_violations.append({**where, "reason": f"{where['file']} 第 {where['line']} 行「{example['name']}」在這次新增的 Rule 底下,卻沒有這次迭代的標籤。標上 @{prefix}-旅程N(取自 spec.md 時標 @{prefix}-{SPEC_SOURCE})、@{prefix}-<案例 ID> 與 @{prefix}-FR-…(Truth 裡的標籤一律帶 plan 前綴)"})
                        continue
                    this_iteration = True
                    found = journeys_of(tags, (prefix,))
                    covered |= found & required
                    from_spec = any(t["name"] == f"@{prefix}-{SPEC_SOURCE}" for t in tags)
                    if from_spec and found:
                        tag_violations.append({**where, "reason": f"{where['file']} 第 {where['line']} 行「{example['name']}」同時標了 @{prefix}-旅程N 與 @{prefix}-{SPEC_SOURCE}。旅程走到的只標旅程,拿掉 @{prefix}-{SPEC_SOURCE}"})
                    elif from_spec and not any((m := REQUIREMENT.match(t["name"])) and m.group(1) == prefix for t in tags):
                        tag_violations.append({**where, "reason": f"{where['file']} 第 {where['line']} 行「{example['name']}」標了 @{prefix}-{SPEC_SOURCE},卻沒有 @{prefix}-FR-… 或 @{prefix}-NFR-…。標上它取自的 spec.md 需求編號;取自沒有編號的邊界情況時,標它限制的那條 FR"})
                    elif not found and not from_spec:
                        tag_violations.append({**where, "reason": f"{where['file']} 第 {where['line']} 行「{example['name']}」有這次迭代的標籤,卻沒有 @{prefix}-旅程N 或 @{prefix}-{SPEC_SOURCE}。取自旅程就標旅程,取自 spec.md 寫明、沒有旅程走到的需求就標 @{prefix}-{SPEC_SOURCE};兩者都對不回的請刪掉(acceptance 與 spec.md 都沒定義)"})
                    for n in sorted(found & set(declared) & required):
                        tag_violations.append({**where, "reason": f"{where['file']} 第 {where['line']} 行「{example['name']}」標了 @{prefix}-旅程{n},但 {folder.name}/dsl.md 宣告這條旅程本端點沒有對應。二擇一:刪掉這個 Example,或改掉宣告"})
                    for n in sorted(found - required):
                        tag_violations.append({**where, "reason": f"{where['file']} 第 {where['line']} 行「{example['name']}」標了 @{prefix}-旅程{n},acceptance 沒有這條旅程"})
                if this_iteration:
                    example_count += 1
                    if not in_scope:
                        place = f"Rule「{title}」" if title is not None else "Feature 底下(不在任何 Rule 裡)"
                        list_violations.append({**where, "rule": title, "reason": f"{where['file']} 第 {where['line']} 行「{example['name']}」有這次迭代的標籤,它所在的 {place} 卻沒有在 truth-changes.md 登記為 ADD 或 MODIFY。補登記這條 Rule(整個檔是這次新增的就登記 {WHOLE_FILE})"})
                if in_scope:
                    whens = count_whens(example["steps"])
                    if whens != 1:
                        when_violations.append(
                            {
                                **where,
                                "whens": whens,
                                "reason": f"{where['file']} 第 {where['line']} 行「{example['name']}」有 {whens} 個動作步驟(When,或接在 When 後面的 And、But),要恰好 1 個:多的改成 Given `已…`",
                            }
                        )
        for listed_name, entry in sorted(changes.items()):
            if listed_name.startswith(f"features/{folder.name}/") and listed_name not in seen_files:
                kept = [t for t, a in entry["rules"].items() if a in ("ADD", "MODIFY")]
                if entry["whole"] == "ADD" or kept:
                    list_violations.append({"file": listed_name.removeprefix("features/"), "rule": None, "reason": f"truth-changes.md 登記了 {listed_name} 的新增或修改,{folder} 底下卻沒有這個檔"})
        for n in sorted(applicable - covered):
            coverage_violations.append({"endpoint": folder.name, "journey": n, "reason": f"端點 {folder.name} 沒有任何 Example 標 @{prefix}-旅程{n}。補上展開的 Example,或在 {folder.name}/dsl.md「展開說明」加一列 `@{prefix}-旅程{n} | {NO_COUNTERPART} | 原因`"})
        per_endpoint[folder.name] = {"files": len(files), "examples_this_iteration": example_count, "rules_checked": checked_rules, "journeys_covered": sorted(covered), "journeys_no_counterpart": sorted(declared)}

    names = "、".join(f.name for f in args.endpoints)
    checks = [
        check(f"旅程覆蓋:acceptance 的每個 @旅程N,每個適用的端點至少有一個 Example 標 @{prefix}-旅程N(宣告本端點沒有對應的除外)", coverage_violations, f"旅程 {sorted(required)} 在 {names} 都有 Example 標到,或宣告了本端點沒有對應"),
        check(f"來源 tag 對得上:這次迭代的每個 Example 都有 @{prefix}-旅程N 或 @{prefix}-{SPEC_SOURCE}(不同時出現),旅程的 N 在 acceptance 裡存在,標 {SPEC_SOURCE} 的帶 FR 或 NFR 編號;新增的 Rule 底下的 Example 都有這次迭代的標籤", tag_violations, f"這次迭代的每個 Example 都標了存在於 acceptance 的 @{prefix}-旅程N,或標了帶需求編號的 @{prefix}-{SPEC_SOURCE}"),
        check("單一 When:這次迭代改到的 Rule 底下,每個 Example 恰好一個動作步驟", when_violations, "登記為 ADD、MODIFY 的 Rule 底下,每個 Example 都恰好一個 When"),
        check("清單對得上 Feature File:登記為 ADD、MODIFY 的 Rule 找得到、DELETE 的已經不在,這次迭代的 Example 都在登記過的 Rule 底下", list_violations, "truth-changes.md 登記的 Rule 都和 Feature File 對得上"),
    ]
    dependency_rule = "依賴定義都判讀過:清單裡 MODIFY、DELETE 的 Rule 依賴的每個 dsl.md 定義在依賴定義判讀表都有一列,不成立的有 dsl-refine 的 MODIFY 列"
    if args.impact is None:
        checks.append({"rule": dependency_rule, "result": "未檢查", "evidence": "沒給 --impact", "violations": []})
    else:
        judged = check_dependencies(args.plan, args.impact)
        if judged is None:
            return 2
        checks.append(check(dependency_rule, *judged))
    failed = sum(len(c["violations"]) for c in checks)
    result = {
        "plan": args.plan.as_posix(),
        "prefix": prefix,
        "acceptance": [p.as_posix() for p in acceptance_files],
        "journeys": sorted(required),
        "passed": failed == 0,
        "checks": checks,
        "stats": {"endpoints": per_endpoint},
    }
    print(f"檢查了 {len(args.endpoints)} 個端點、這次迭代(前綴 {prefix})的 {sum(e['examples_this_iteration'] for e in per_endpoint.values())} 個 Example,{failed} 個不符項", file=sys.stderr)
    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
