# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "gherkin-official>=43,<44",
# ]
# ///
"""檢查 dsl-refine 展開出來的端點 Feature File 與 acceptance 的追溯關係,以及每個 Example 是不是單一 When。

三項檢查,結果只由檔案內容決定,以 JSON 寫到 stdout;有任何一項不過時 exit code 是 1:
  1. 旅程覆蓋:acceptance 的每個 @旅程N,每個「適用」的端點至少有一個 Example 標到。
     端點在自己 dsl.md「展開說明」表用一列 `@旅程N | 本端點沒有對應 | 原因` 宣告某旅程不適用本端點;
     宣告的旅程不要求覆蓋,但該端點不能有 Example 標到它,也必須寫原因,宣告的旅程要存在於 acceptance
  2. 旅程 tag 對得上:端點每個 Example 都有 @旅程N,而且 N 在 acceptance 裡存在
  3. 單一 When:端點每個 Example 的步驟裡,動作步驟恰好 1 個。And、But 沿用它前一個步驟的類型,
     所以接在 When 後面的 And 也算動作步驟;Background 的步驟不算
Scenario Outline 先看它自己的步驟序列,Examples 區塊的 tag 與 Outline 的 tag 一起算。

限制:只檢查旅程層級的追溯,不檢查 acceptance 每個 Then 有沒有被展開;每個 Rule 是不是只有一個驗證面向也判斷不了,要人工看。
"""

import argparse
import json
import re
import sys
from pathlib import Path

from gherkin.errors import CompositeParserException, ParserError
from gherkin.parser import Parser

JOURNEY = re.compile(r"^@旅程(\d+)$")
NO_COUNTERPART = "本端點沒有對應"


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


def scenarios(feature: dict) -> list[dict]:
    """Feature 底下所有 Scenario 與 Scenario Outline,包含 Rule 裡的。"""
    found = []
    for child in feature.get("children", []):
        if "scenario" in child:
            found.append(child["scenario"])
        elif "rule" in child:
            found.extend(c["scenario"] for c in child["rule"]["children"] if "scenario" in c)
    return found


def declared_no_counterpart(folder: Path) -> dict[int, str] | None:
    """端點 dsl.md「展開說明」表裡 `@旅程N | 本端點沒有對應 | 原因` 的宣告,回傳 {N: 原因};沒有 dsl.md 就是沒有宣告。"""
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
        if match and cells[1].strip("`") == NO_COUNTERPART:
            declared[int(match.group(1))] = cells[2]
    return declared


def journeys_of(tags: list[dict]) -> set[int]:
    return {int(m.group(1)) for t in tags if (m := JOURNEY.match(t["name"]))}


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


def check(rule: str, violations: list[dict], evidence: str) -> dict:
    return {
        "rule": rule,
        "result": "不過" if violations else "過",
        "evidence": ";".join(v["reason"] for v in violations) if violations else evidence,
        "violations": violations,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--acceptance", required=True, type=Path, help="acceptance 的 Feature File 路徑(features/acceptance/ 底下的 .feature 檔)")
    parser.add_argument(
        "--endpoints",
        required=True,
        action="append",
        type=Path,
        help="一個端點的資料夾,放該端點的 *.feature 與 dsl.md;每個端點給一次,例如 --endpoints features/backend --endpoints features/frontend",
    )
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    acceptance = parse(args.acceptance)
    if acceptance is None:
        return 2
    required = set()
    for example in scenarios(acceptance):
        required |= journeys_of(example["tags"])
    if not required:
        return fail(f"{args.acceptance} 裡沒有任何 @旅程N tag。這不是 spec-by-example 交出的總驗收 Feature File,請確認路徑。")

    coverage_violations: list[dict] = []
    tag_violations: list[dict] = []
    when_violations: list[dict] = []
    per_endpoint: dict[str, dict] = {}

    for folder in args.endpoints:
        if not folder.is_dir():
            return fail(f"{folder} 不是資料夾。--endpoints 要給放端點 Feature File 的資料夾。")
        files = sorted(folder.glob("*.feature"))
        if not files:
            return fail(f"{folder} 底下沒有 .feature 檔。請確認這個端點的 Feature File 已經寫出來。")
        declared = declared_no_counterpart(folder)
        if declared is None:
            return 2
        for n, reason in sorted(declared.items()):
            if n not in required:
                coverage_violations.append({"endpoint": folder.name, "journey": n, "reason": f"端點 {folder.name} 的 dsl.md 宣告 @旅程{n} 沒有對應,acceptance 沒有這條旅程"})
            elif not reason:
                coverage_violations.append({"endpoint": folder.name, "journey": n, "reason": f"端點 {folder.name} 的 dsl.md 宣告 @旅程{n} 沒有對應,但沒有寫原因"})
        applicable = required - set(declared)
        covered: set[int] = set()
        example_count = 0
        for path in files:
            feature = parse(path)
            if feature is None:
                return 2
            for example in scenarios(feature):
                example_count += 1
                blocks = example.get("examples", [])
                tag_sets = [example["tags"] + block["tags"] for block in blocks] or [example["tags"]]
                for tags in tag_sets:
                    found = journeys_of(tags)
                    covered |= found & required
                    where = {"file": f"{folder.name}/{path.name}", "line": example["location"]["line"], "example": example["name"]}
                    if not found:
                        tag_violations.append({**where, "reason": f"{where['file']} 第 {where['line']} 行「{example['name']}」沒有 @旅程N。它不屬於任何旅程,請刪掉(acceptance 沒定義)或標上旅程"})
                    for n in sorted(found & set(declared) & required):
                        tag_violations.append({**where, "reason": f"{where['file']} 第 {where['line']} 行「{example['name']}」標了 @旅程{n},但 {folder.name}/dsl.md 宣告這條旅程本端點沒有對應。二擇一:刪掉這個 Example,或改掉宣告"})
                    for n in sorted(found - required):
                        tag_violations.append({**where, "reason": f"{where['file']} 第 {where['line']} 行「{example['name']}」標了 @旅程{n},acceptance 沒有這條旅程"})
                whens = count_whens(example["steps"])
                if whens != 1:
                    when_violations.append(
                        {
                            "file": f"{folder.name}/{path.name}",
                            "line": example["location"]["line"],
                            "example": example["name"],
                            "whens": whens,
                            "reason": f"{folder.name}/{path.name} 第 {example['location']['line']} 行「{example['name']}」有 {whens} 個動作步驟(When,或接在 When 後面的 And、But),要恰好 1 個:多的改成 Given `已…`",
                        }
                    )
        for n in sorted(applicable - covered):
            coverage_violations.append({"endpoint": folder.name, "journey": n, "reason": f"端點 {folder.name} 沒有任何 Example 標 @旅程{n}"})
        per_endpoint[folder.name] = {"files": len(files), "examples": example_count, "journeys_covered": sorted(covered), "journeys_no_counterpart": sorted(declared)}

    names = "、".join(f.name for f in args.endpoints)
    checks = [
        check("旅程覆蓋:acceptance 的每個 @旅程N,每個適用的端點至少有一個 Example 標到(宣告本端點沒有對應的除外)", coverage_violations, f"旅程 {sorted(required)} 在 {names} 都有 Example 標到,或宣告了本端點沒有對應"),
        check("旅程 tag 對得上:每個端點 Example 都有 @旅程N,而且 N 在 acceptance 裡存在", tag_violations, "每個端點 Example 都標了存在於 acceptance 的 @旅程N"),
        check("單一 When:每個 Example 恰好一個動作步驟", when_violations, "每個 Example 都恰好一個 When"),
    ]
    failed = sum(len(c["violations"]) for c in checks)
    result = {
        "acceptance": str(args.acceptance),
        "journeys": sorted(required),
        "passed": failed == 0,
        "checks": checks,
        "stats": {"endpoints": per_endpoint},
    }
    print(f"檢查了 {len(args.endpoints)} 個端點、{sum(e['examples'] for e in per_endpoint.values())} 個 Example,{failed} 個不符項", file=sys.stderr)
    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
