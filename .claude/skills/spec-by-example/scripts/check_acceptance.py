# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "gherkin-official>=43,<44",
# ]
# ///
"""檢查一份總驗收 Feature File 的結構:能不能被官方 Gherkin parser 解析、有沒有 Rule、落點對不對、旅程與追溯 tag 對不對 spec.md、待確認的編號是否雙向對得上,
以及 spec.md「對既有行為的變更」的每條 CH 在檔頭 `# 變更:` 底下都有一行、MODIFY 的 CH 有旅程標 `@CH-<編號>`、DELETE 的 CH 沒有旅程標。

判 Gherkin-規範.md 與 旅程-規範.md 裡結果只由檔案內容決定的部分,結果以 JSON 寫到 stdout;
有任何一項不過時 exit code 是 1。步驟裡出現技術字眼只列為候選。
旅程的上限也在這裡判:主流程與變種各自的步數(只算 Example 自己的步驟,不含 Background)、Example 標題的字數、
主流程不能有「前一個動作被拒絕」、每條變種最多一次;上限可用參數調整。
"""

import argparse
import json
import re
import sys
from pathlib import Path

from gherkin.errors import CompositeParserException, ParserError
from gherkin.parser import Parser

TECH_WORDS = re.compile(
    r"HTTP|JSON|\bAPI\b|狀態碼|status code|data-testid|\b(?:GET|POST|PUT|PATCH|DELETE)\b|\s/[a-z][a-z0-9_-]*(?:/|\b)",
    re.IGNORECASE,
)
STORY = re.compile(r"^#{2,4}\s*使用者故事\s*(\d+)", re.MULTILINE)
HEADER_PENDING = re.compile(r"^#\s*\[待確認-(\d+)\]")
SPEC_CHANGE = re.compile(r"^- \*\*CH-(\d{3})\*\*[((]\s*(\S+?)\s*[))]", re.MULTILINE)
HEADER_CHANGE = re.compile(r"^#\s*\[CH-(\d{3})\]\s*(\S+)")


def fail(message: str, code: int = 2) -> int:
    print(f"錯誤: {message}", file=sys.stderr)
    return code


def read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        print(f"錯誤: 找不到 {path}。請確認路徑。", file=sys.stderr)
    except UnicodeDecodeError:
        print(f"錯誤: {path} 不是 UTF-8 編碼。請轉存成 UTF-8 再執行。", file=sys.stderr)
    return None


def check(rule: str, source: str, violations: list[dict], evidence: str) -> dict:
    return {
        "rule": rule,
        "source": source,
        "result": "不過" if violations else "過",
        "evidence": ";".join(v["reason"] for v in violations) if violations else evidence,
        "violations": violations,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--feature", required=True, type=Path, help="要檢查的總驗收 Feature File 的路徑(.feature 檔)")
    parser.add_argument("--spec", required=True, type=Path, help="這個功能的 spec.md 的路徑,用來對照使用者故事的追溯 tag")
    parser.add_argument("--max-main-steps", type=int, default=30, help="主流程最多幾步(只算 Example 自己的步驟,不含 Background),預設 30")
    parser.add_argument("--max-variant-steps", type=int, default=20, help="每條變種最多幾步(只算 Example 自己的步驟,不含 Background),預設 20")
    parser.add_argument("--max-title", type=int, default=50, help="Example 標題最多幾個字,預設 50")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    feature_text = read_text(args.feature)
    spec_text = read_text(args.spec)
    if feature_text is None or spec_text is None:
        return 2

    try:
        document = Parser().parse(feature_text)
    except (CompositeParserException, ParserError) as error:
        report = {
            "feature": str(args.feature),
            "passed": False,
            "checks": [
                check(
                    "Feature File 能被官方 Gherkin parser 解析",
                    "Gherkin-規範.md",
                    [{"line": 0, "reason": f"解析失敗:{error};請照錯誤訊息的行號修正關鍵字或縮排"}],
                    "",
                )
            ],
            "candidates": [],
            "stats": {},
        }
        json.dump(report, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
        return 1

    feature = document.get("feature")
    if not feature:
        return fail(f"{args.feature} 裡沒有 Feature。請確認檔案內容是 Feature File。")
    children = feature["children"]
    examples = [c["scenario"] for c in children if "scenario" in c]
    rules = [c["rule"] for c in children if "rule" in c]

    spec_stories = {int(n) for n in STORY.findall(spec_text)}
    if not spec_stories:
        return fail(f"{args.spec} 裡找不到「使用者故事 N」的標題。請確認 --spec 給的是 spec.md。")

    checks: list[dict] = []
    checks.append(check("Feature File 能被官方 Gherkin parser 解析", "Gherkin-規範.md", [], f"解析成功,{len(examples)} 個 Example"))

    checks.append(
        check(
            "不用 Rule 包裝",
            "Gherkin-規範.md",
            [{"line": r["location"]["line"], "reason": f"第 {r['location']['line']} 行用了 Rule:{r['name']};旅程要直接放在 Feature 底下"} for r in rules],
            "沒有 Rule",
        )
    )

    resolved = args.feature.resolve()
    parts = resolved.parts
    path_violations = []
    if len(parts) < 3 or parts[-2] != "acceptance" or parts[-3] != "features":
        path_violations.append({"line": 0, "reason": f"落點是 {args.feature};要放在 Plan 資料夾(specs/plans/<NNN>-<簡稱>/)的 features/acceptance/ 底下"})
    if len(parts) >= 5 and parts[-5:-3] == ("specs", "truth"):
        path_violations.append({"line": 0, "reason": f"落點是 {args.feature},在 specs/truth 底下;總驗收只屬於這次迭代,要放在 Plan 資料夾(specs/plans/<NNN>-<簡稱>/)的 features/acceptance/ 底下"})
    for folder in {resolved.parent, resolved.parent.parent}:
        if (folder / "dsl.md").exists():
            path_violations.append({"line": 0, "reason": f"{folder} 底下有 dsl.md;這一步不產 dsl.md"})
    checks.append(check("只產一份 feature,放在 features/acceptance/,不產 dsl.md", "Gherkin-規範.md", path_violations, "落點在 features/acceptance/,旁邊沒有 dsl.md"))

    journey_violations = []
    main_count = 0
    used_stories: set[int] = set()
    feature_pending: set[int] = set()
    feature_changes: dict[str, list[int]] = {}
    unknown_stories = []
    for example in examples:
        names = [t["name"] for t in example["tags"]]
        line = example["location"]["line"]
        if not any(re.fullmatch(r"@旅程\d+", n) for n in names):
            journey_violations.append({"line": line, "reason": f"第 {line} 行的 Example「{example['name']}」沒有 @旅程N tag"})
        kinds = [n for n in names if n in ("@主流程", "@變種")]
        if len(kinds) != 1:
            journey_violations.append({"line": line, "reason": f"第 {line} 行的 Example「{example['name']}」要有 @主流程 或 @變種 其中一個,實際是 {kinds or '都沒有'}"})
        main_count += kinds.count("@主流程")
        for n in names:
            story = re.fullmatch(r"@US(\d+)", n)
            if story:
                used_stories.add(int(story.group(1)))
                if int(story.group(1)) not in spec_stories:
                    unknown_stories.append({"line": line, "reason": f"第 {line} 行的 {n} 在 spec.md 找不到對應的使用者故事"})
            change = re.fullmatch(r"@CH-(\d+)", n)
            if change:
                feature_changes.setdefault(change.group(1), []).append(line)
            pending = re.fullmatch(r"@待確認-(\d+)", n)
            if pending:
                feature_pending.add(int(pending.group(1)))
    if examples and main_count != 1:
        journey_violations.append({"line": 0, "reason": f"@主流程 要剛好 1 個,實際有 {main_count} 個"})
    if not examples:
        journey_violations.append({"line": 0, "reason": "沒有任何 Example;至少要有 1 條主流程"})
    checks.append(check("每個 Example 是旅程:有 @旅程N、@主流程或@變種,且主流程剛好一條", "旅程-規範.md", journey_violations, f"{len(examples)} 個 Example 都有旅程 tag,主流程 1 條"))

    uncovered = sorted(spec_stories - used_stories)
    story_violations = unknown_stories + [{"line": 0, "reason": f"spec.md 的使用者故事 {n} 沒有任何旅程標 @US{n}"} for n in uncovered]
    checks.append(check("每個使用者故事都有旅程標 @US 追溯 tag", "旅程-規範.md", story_violations, f"使用者故事 {sorted(spec_stories)} 都被旅程標到"))

    header_pending: set[int] = set()
    for line in feature_text.splitlines():
        match = HEADER_PENDING.match(line.strip())
        if match:
            header_pending.add(int(match.group(1)))
    pending_violations = [
        {"line": 0, "reason": f"@待確認-{n} 有 tag 卻沒有檔頭的 `# [待確認-{n}]` 說明"} for n in sorted(feature_pending - header_pending)
    ] + [
        {"line": 0, "reason": f"檔頭列了 [待確認-{n}] 卻沒有任何旅程標 @待確認-{n}"} for n in sorted(header_pending - feature_pending)
    ]
    checks.append(check("檔頭的待確認編號與 @待確認-N tag 雙向對得上", "旅程-規範.md", pending_violations, f"待確認 {sorted(header_pending)} 檔頭與 tag 一致" if header_pending else "沒有待確認項"))

    spec_changes = {number: action for number, action in SPEC_CHANGE.findall(spec_text)}
    header_changes: dict[str, tuple[int, str]] = {}
    for number, line in enumerate(feature_text.splitlines(), start=1):
        match = HEADER_CHANGE.match(line.strip())
        if match:
            header_changes[match.group(1)] = (number, match.group(2))
    change_violations = []
    for ch, action in sorted(spec_changes.items()):
        if ch not in header_changes:
            change_violations.append({"line": 0, "reason": f"spec.md 的 CH-{ch}({action})在檔頭的 `# 變更:` 底下沒有一行 `#   [CH-{ch}] {action} …`"})
        elif header_changes[ch][1] != action:
            change_violations.append({"line": header_changes[ch][0], "reason": f"第 {header_changes[ch][0]} 行把 CH-{ch} 寫成 {header_changes[ch][1]},spec.md 寫的是 {action}"})
        if action == "MODIFY" and ch not in feature_changes:
            change_violations.append({"line": 0, "reason": f"CH-{ch} 是 MODIFY,卻沒有任何旅程標 @CH-{ch};至少要有一條旅程走到它改完之後的行為並標上"})
        if action == "DELETE" and ch in feature_changes:
            where = "、".join(str(n) for n in feature_changes[ch])
            change_violations.append({"line": feature_changes[ch][0], "reason": f"CH-{ch} 是 DELETE,第 {where} 行的旅程卻標了 @CH-{ch};被刪掉的行為不能出現在旅程裡,拿掉這個 tag 並確認步驟沒有依賴它"})
    for ch, (number, _) in sorted(header_changes.items()):
        if ch not in spec_changes:
            change_violations.append({"line": number, "reason": f"第 {number} 行列了 [CH-{ch}],spec.md 的「對既有行為的變更」沒有 CH-{ch}"})
    for ch, where in sorted(feature_changes.items()):
        if ch not in spec_changes:
            change_violations.append({"line": where[0], "reason": f"第 {'、'.join(str(n) for n in where)} 行標了 @CH-{ch},spec.md 的「對既有行為的變更」沒有 CH-{ch};編號照 spec.md 寫三位數,例如 @CH-001"})
    modify = sorted(ch for ch, action in spec_changes.items() if action == "MODIFY")
    delete = sorted(ch for ch, action in spec_changes.items() if action == "DELETE")
    checks.append(
        check(
            "每條 CH 在檔頭有一行,MODIFY 的有旅程標 @CH、DELETE 的沒有",
            "旅程-規範.md",
            change_violations,
            f"MODIFY 的 {['CH-' + c for c in modify]} 都有旅程標到,DELETE 的 {['CH-' + c for c in delete]} 沒有旅程標" if spec_changes else "spec.md 沒有 CH",
        )
    )

    limit_violations = []
    for example in examples:
        names = [t["name"] for t in example["tags"]]
        line = example["location"]["line"]
        journey = next((n for n in names if re.fullmatch(r"@旅程\d+", n)), "(沒有 @旅程N)")
        is_main = "@主流程" in names
        kind = "主流程" if is_main else "變種"
        steps = len(example["steps"])
        max_steps = args.max_main_steps if is_main else args.max_variant_steps
        if steps > max_steps:
            limit_violations.append({"line": line, "reason": f"第 {line} 行 {journey} 的{kind}有 {steps} 步,上限是 {max_steps} 步;回到旅程規劃,把擋下的情況移到變種或拆成另一條變種"})
        title = len(example["name"])
        if title > args.max_title:
            limit_violations.append({"line": line, "reason": f"第 {line} 行 {journey} 的標題有 {title} 字,上限是 {args.max_title} 字;標題只寫誰、什麼資料、走到哪裡"})
        rejected = [s["location"]["line"] for s in example["steps"] if s["text"].startswith("前一個動作被拒絕")]
        max_rejected = 0 if is_main else 1
        if len(rejected) > max_rejected:
            where = "、".join(str(n) for n in rejected)
            limit_violations.append({"line": line, "reason": f"第 {line} 行 {journey} 的{kind}有 {len(rejected)} 個「前一個動作被拒絕」(第 {where} 行),上限是 {max_rejected} 個;被擋下的情況放進變種,每條變種只帶一個分歧"})
    checks.append(
        check(
            "旅程的步數、標題字數與被拒絕次數在上限內",
            "旅程-規範.md",
            limit_violations,
            f"主流程 ≤ {args.max_main_steps} 步且沒有被拒絕,變種 ≤ {args.max_variant_steps} 步且最多被拒絕 1 次,標題 ≤ {args.max_title} 字",
        )
    )

    candidates = []
    stats = []
    steps_total = 0
    for container in ([c["background"] for c in children if "background" in c] + examples):
        for step in container["steps"]:
            steps_total += 1
            hit = TECH_WORDS.search(step["text"])
            if hit:
                candidates.append(
                    {
                        "rule": "步驟只用業務語言",
                        "line": step["location"]["line"],
                        "text": f"{step['keyword'].strip()} {step['text']}",
                        "reason": f"出現疑似技術字眼「{hit.group(0).strip()}」;請判斷這是不是買家或玩家看得到的字",
                    }
                )
    for example in examples:
        stats.append({"example": example["name"], "line": example["location"]["line"], "steps": len(example["steps"])})

    passed = all(c["result"] == "過" for c in checks)
    report = {
        "feature": str(args.feature),
        "passed": passed,
        "checks": checks,
        "candidates": candidates,
        "stats": {"examples": len(examples), "steps_total": steps_total, "per_example": stats},
    }
    print(f"檢查了 {len(examples)} 個 Example,{sum(len(c['violations']) for c in checks)} 個不符項,{len(candidates)} 個候選", file=sys.stderr)
    json.dump(report, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
