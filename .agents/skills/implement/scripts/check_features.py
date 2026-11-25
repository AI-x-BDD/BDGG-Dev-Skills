# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""檢查範圍內每個 Feature File 的 @案例ID 是否都有已勾選的紅綠任務(Acceptance Gate 的前半)。

案例 ID:Feature File 的 tag 行(只有 `@標籤` 的那一行)裡,長得像 `@US1-BE-08`、`@G-01` 的標籤;
        dsl-refine 把它標在 Example 或 Scenario Outline 的 Examples 上。`@旅程1`、`@FR-002` 這類不是案例 ID。
範圍:和 plan_scope.py 的 --scope 同一套寫法與對齊規則(範圍碰到的 phase 整個納入);省略代表 tasks.md 的全部 phase。
      範圍內的案例 ID:`US<n>-…` 屬於範圍內的 User Story n 那個 phase,`G-…` 屬於範圍內的全域測試區 phase;
      範圍裡只有 Setup、Foundational、Polish 時,沒有任何案例 ID 在範圍內。
對得上:範圍內某個 phase 裡,有 🔴 任務與 🟢 任務的 🧪 都指到這個案例 ID(`X~Y` 展開),而且兩個任務都已勾選。
      例外:這個案例 ID 在 Feature File 裡出現的每個 tag 行都帶 `@人工`(只能人工驗)而且沒有 🔴🟢 任務時,
      改看有沒有已勾選的 📏 量測任務的 🧪 指到它;量測任務在 manual 欄,對上時 covered 為真。
結果以 JSON 寫到 stdout:
  case_ids   範圍內每個案例 ID:出現在哪些 Feature File 的哪一行、對到的 🔴 與 🟢 任務、兩個是否都勾了(covered)
  uncovered  沒有對得上的案例 ID 與原因:`沒有任務`(沒有 🔴 或沒有 🟢 任務指到它)或 `任務未勾選`
  summary    案例 ID 數、對得上的數目、沒對上的數目
找不到檔案、範圍寫錯、Feature Files 資料夾裡沒有任何案例 ID 時 exit code 是 2;其餘都是 0,沒對上的由呼叫者依 uncovered 判斷。
"""

import argparse
import json
import re
import sys
from pathlib import Path

PHASE = re.compile(r"^## Phase (\d+):\s*(.+?)\s*$")
STORY = re.compile(r"User Story (\d+)")
TASK = re.compile(r"^- \[([ xX])\] T(\d{3}[a-z]?)\b\s*(?:\[P\]\s*)?(?:\[(?:US(\d+)|G)\]\s*)?(.*)$")
STEPS = {"🔴": "red", "🟢": "green", "📏": "measure"}
CASES_LINE = re.compile(r"^\s+- 🧪 (.*)$")
CASE_ID = re.compile(r"((?:US\d+-[A-Z]+|G)-)(\d{2})(?:\s*[~～–]\s*@?(?:(?:US\d+-[A-Z]+|G)-)?(\d{2}))?")
FEATURE_TAG = re.compile(r"@((?:US\d+-[A-Z]+|G)-\d{2})(?![\w-])")
TAG_LINE = re.compile(r"^\s*@\S+(?:\s+@\S+)*\s*$")


def fail(message: str) -> None:
    print(f"錯誤: {message}", file=sys.stderr)
    sys.exit(2)


def read_text(path: Path, flag: str) -> str:
    if not path.is_file():
        fail(f"找不到 {path}。{flag}")
    return path.read_text(encoding="utf-8")


def phase_kind(title: str) -> str:
    lowered = title.lower()
    if lowered.startswith("setup"):
        return "setup"
    if lowered.startswith("foundational"):
        return "foundational"
    if STORY.search(title):
        return "story"
    if lowered.startswith("polish"):
        return "polish"
    if title.startswith("全域測試區"):
        return "global"
    return "other"


def case_ids(text: str) -> list[str]:
    """取出 🧪 行裡的 @案例ID;`@US5-BE-01~@US5-BE-18` 這種範圍展開成每一個。"""
    found: list[str] = []
    for prefix, start, end in CASE_ID.findall(text):
        for n in range(int(start), int(end or start) + 1):
            case = f"{prefix}{n:02d}"
            if case not in found:
                found.append(case)
    return found


def parse_tasks(text: str) -> list[dict]:
    phases: list[dict] = []
    current: dict | None = None
    for line in text.splitlines():
        heading = PHASE.match(line)
        if heading:
            title = heading.group(2)
            story = STORY.search(title)
            phases.append({"number": int(heading.group(1)), "title": title, "kind": phase_kind(title),
                           "story": f"US{story.group(1)}" if story else None, "tasks": []})
            current = None
            continue
        if line.startswith("## "):
            phases.append({"number": None, "title": line[3:].strip(), "kind": "outside", "story": None, "tasks": []})
            current = None
            continue
        if not phases:
            continue
        task = TASK.match(line)
        if task:
            mark, number, _story, description = task.groups()
            step = next((name for icon, name in STEPS.items() if description.startswith(icon)), None)
            current = {"id": f"T{number}", "step": step, "cases": [], "checked": mark in "xX"}
            phases[-1]["tasks"].append(current)
            continue
        cases = CASES_LINE.match(line)
        if cases and current:
            current["cases"] = case_ids(cases.group(1))
    return [p for p in phases if p["kind"] != "outside"]


def task_id_of(compact: str) -> str:
    digits = compact[1:].rstrip("abcdefghijklmnopqrstuvwxyz")
    return f"T{int(digits):03d}{compact[1 + len(digits):]}"


def select_phases(phases: list[dict], scope: str | None) -> list[int]:
    """回傳範圍碰到的 phase 的索引;寫法和 plan_scope.py 的 --scope 相同。"""
    if not scope:
        return list(range(len(phases)))
    chosen: set[int] = set()
    for raw in scope.split(","):
        token = raw.strip()
        compact = token.replace(" ", "").lower()
        hit: list[int] = []
        if re.fullmatch(r"phase\d+", compact):
            hit = [i for i, p in enumerate(phases) if p["number"] == int(compact[5:])]
        elif re.fullmatch(r"us\d+", compact):
            hit = [i for i, p in enumerate(phases) if p["story"] == f"US{int(compact[2:])}"]
        elif compact in ("setup", "foundational", "polish", "global", "全域測試區", "全域"):
            kind = "global" if compact in ("全域測試區", "全域") else compact
            hit = [i for i, p in enumerate(phases) if p["kind"] == kind]
        elif re.fullmatch(r"t\d{1,3}[a-z]?", compact):
            wanted = task_id_of(compact)
            hit = [i for i, p in enumerate(phases) if any(t["id"] == wanted for t in p["tasks"])]
        else:
            fail(f"--scope 裡的「{token}」看不懂。可以寫 `Phase 2`、`US1`、`T030`、`T001a`、`Setup`、`Foundational`、`全域測試區`、`Polish`,多個用逗號分開;省略代表全部。")
        if not hit:
            known = ", ".join(f"Phase {p['number']}" + (f"({p['story']})" if p["story"] else "") for p in phases)
            fail(f"--scope 的「{token}」在 tasks.md 裡找不到。這份 tasks.md 有:{known}。")
        chosen.update(hit)
    return sorted(chosen)


def feature_cases(features: Path) -> tuple[dict[str, list[str]], set[str]]:
    """讀資料夾裡每個 .feature 的 tag 行,回傳案例 ID 對應到的 `檔案:行號` 清單,以及只能人工驗的案例 ID(它出現的每個 tag 行都帶 `@人工`)。"""
    found: dict[str, list[str]] = {}
    automated: set[str] = set()
    manual: set[str] = set()
    for path in sorted(features.rglob("*.feature")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not TAG_LINE.match(line):
                continue
            is_manual = bool(re.search(r"(?<![\w-])@人工(?![\w-])", line))
            for case in FEATURE_TAG.findall(line):
                found.setdefault(case, []).append(f"{path.relative_to(features).as_posix()}:{number}")
                (manual if is_manual else automated).add(case)
    return found, manual - automated


def in_scope_case(case: str, stories: set[str], has_global: bool) -> bool:
    if case.startswith("G-"):
        return has_global
    return case.split("-", 1)[0] in stories


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tasks", required=True, type=Path, help="tasks.md 的路徑")
    parser.add_argument("--features", required=True, type=Path, help="Feature Files 所在的資料夾(例如 specs/<功能>/features),遞迴找 .feature")
    parser.add_argument("--scope", help="這次要做的範圍,寫法同 plan_scope.py:`Phase 2`、`US1`、`T030`、`Setup`、`Foundational`、`全域測試區`、`Polish`,多個用逗號分開;省略代表全部 phase")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    phases = parse_tasks(read_text(args.tasks, "--tasks 要給 tasks.md 的路徑。"))
    if not phases:
        fail(f"{args.tasks} 裡沒有任何 `## Phase N:` 標題。--tasks 要給 tasks skill 產出的 tasks.md。")
    if not args.features.is_dir():
        fail(f"找不到資料夾 {args.features}。--features 要給 Feature Files 所在的資料夾。")
    cases, manual_only = feature_cases(args.features)
    if not cases:
        fail(f"{args.features} 底下的 .feature 沒有任何 @案例ID(例如 @US1-BE-08)。--features 要給 dsl-refine 產出的 Feature Files 資料夾。")

    chosen = select_phases(phases, args.scope)
    in_scope = [phases[i] for i in chosen]
    stories = {p["story"] for p in in_scope if p["story"]}
    has_global = any(p["kind"] == "global" for p in in_scope)

    rows: list[dict] = []
    uncovered: list[dict] = []
    for case in sorted(cases):
        if not in_scope_case(case, stories, has_global):
            continue
        red = [t for p in in_scope for t in p["tasks"] if t["step"] == "red" and case in t["cases"]]
        green = [t for p in in_scope for t in p["tasks"] if t["step"] == "green" and case in t["cases"]]
        measure = [t for p in in_scope for t in p["tasks"] if t["step"] == "measure" and case in t["cases"]]
        red_done = bool(red) and all(t["checked"] for t in red)
        green_done = bool(green) and all(t["checked"] for t in green)
        by_measure = case in manual_only and not red and not green
        covered = (bool(measure) and all(t["checked"] for t in measure)) if by_measure else red_done and green_done
        rows.append({"id": case, "features": cases[case], "red": [t["id"] for t in red], "green": [t["id"] for t in green], "manual": [t["id"] for t in measure] if by_measure else [], "covered": covered})
        if not covered:
            if by_measure:
                reason = "沒有任務" if not measure else "任務未勾選"
            else:
                reason = "沒有任務" if not red or not green else "任務未勾選"
            uncovered.append({"id": case, "reason": reason, "red": [t["id"] for t in red], "green": [t["id"] for t in green], "manual": [t["id"] for t in measure] if by_measure else []})

    result = {
        "tasks": str(args.tasks),
        "features": str(args.features),
        "scope": args.scope or "全部",
        "case_ids": rows,
        "uncovered": uncovered,
        "summary": {"case_ids": len(rows), "covered": len(rows) - len(uncovered), "uncovered": len(uncovered)},
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    s = result["summary"]
    print(f"範圍內 {s['case_ids']} 個案例 ID,{s['covered']} 個有已勾選的紅綠任務,{s['uncovered']} 個沒對上", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
