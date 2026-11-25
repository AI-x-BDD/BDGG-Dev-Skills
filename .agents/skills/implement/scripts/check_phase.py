# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""檢查 tasks.md 裡一個 phase 的勾選狀態與 plan.md 待決問題表的格式。

任務        這個 phase 的每個任務是否都勾成 [X];任務編號可以帶一個小寫字尾(T001a、T001b,跨 repo 拆出的子任務),
            T001、T001a、T001b 是不同的任務;只查這個 phase,前面的 phase 由 plan_scope.py 的前置負責
⏸ 延後    描述開頭(在 [P]、[US1] 這類標籤與 🔴、🟢、🔵、📏、🗑 步驟標記之後)是 ⏸ 的未勾任務是排除或延後的任務,列在 paused_tasks,
            不算進 unchecked_tasks
phase 資訊  Feature File phase 的標題路徑(feature_file)、Endpoint 欄位與有沒有寫 Checkpoint,給 Checkpoint 報告用
待決問題    給了 --plan(Plan 資料夾或 plan.md 的路徑)時,plan.md「待決問題」表的每一列是否寫成
            「| Q<序號> | S<步驟>、tasks、testplan、dsl-refine 或 implement T<編號>(編號可帶小寫字尾,例如 T122b) | 問題 | 擋住 | 決定 |」;不符的列在 bad_question_rows
結果以 JSON 寫到 stdout;這個 phase 有沒勾、也沒延後的任務,或待決問題表有不符的列時 exit code 是 1,參數或檔案有誤時是 2。
"""

import argparse
import json
import re
import sys
from pathlib import Path

PHASE = re.compile(r"^## Phase (\d+):\s*(.+?)\s*$")
TASK = re.compile(r"^- \[([ xX])\] T(\d{3}[a-z]?)\b\s*((?:\[[^\]]*\]\s*)*)(.*)$")
ENDPOINT = re.compile(r"^- \*\*Endpoint\*\*\s*[::]\s*(.*)$")
CHECKPOINT = re.compile(r"^\*\*Checkpoint\*\*:\s*(.*)$")
PAUSED = "⏸"
STEP_MARK = re.compile(r"^(?:🔴|🟢|🔵|📏|🗑\ufe0f?)[^::]*[::]\s*")
QUESTION_HEADING = "## 待決問題"
QUESTION_LINE = re.compile(r"\| Q\d")
# 和 system-analysis 的 check_plan.py 同一個樣式:「提出的步驟」只能是一個 S<步驟>、tasks、testplan、dsl-refine 或一個 implement T<編號>(可帶小寫字尾);dsl-refine 是 testplan 退場後新增的值,舊的 testplan 照留
QUESTION_ROW = re.compile(r"^\| Q(\d+) \| (?:S(\d+)|tasks|testplan|dsl-refine|implement T\d+[a-z]?) \|(.*)\|((?:\\.|[^|\\])*)\|((?:\\.|[^|\\])*)\|$")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tasks", required=True, type=Path, help="tasks.md 的路徑")
    parser.add_argument("--phase", required=True, type=int, help="要檢查的 phase 序號,也就是 `## Phase N:` 的 N")
    parser.add_argument("--plan", type=Path, help="Plan 資料夾的路徑(讀裡面的 plan.md),也可以直接給 plan.md 的路徑;給了才檢查待決問題表每一列的格式")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    if not args.tasks.is_file():
        print(f"錯誤: 找不到 {args.tasks}。--tasks 要給 tasks.md 的路徑。", file=sys.stderr)
        return 2
    try:
        lines = args.tasks.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError:
        print(f"錯誤: {args.tasks} 不是 UTF-8 編碼。請把它轉存成 UTF-8 再執行。", file=sys.stderr)
        return 2

    checked: dict[str, bool] = {}
    paused: set[str] = set()
    phase_tasks: list[str] = []
    phases: list[int] = []
    title = endpoint = checkpoint = None
    current: int | None = None
    for line in lines:
        heading = PHASE.match(line)
        if heading:
            current = int(heading.group(1))
            phases.append(current)
            if current == args.phase:
                title = heading.group(2)
            continue
        if line.startswith("## "):
            current = None
            continue
        if current != args.phase:
            continue
        field = ENDPOINT.match(line)
        if field:
            endpoint = field.group(1).strip()
            continue
        mark = CHECKPOINT.match(line)
        if mark:
            checkpoint = mark.group(1)
            continue
        task = TASK.match(line)
        if task:
            task_id = f"T{task.group(2)}"
            checked[task_id] = task.group(1) in "xX"
            if not checked[task_id] and STEP_MARK.sub("", task.group(4)).startswith(PAUSED):
                paused.add(task_id)
            phase_tasks.append(task_id)

    if title is None:
        known = "、".join(str(n) for n in phases) or "沒有"
        print(f"錯誤: tasks.md 裡沒有 Phase {args.phase}。這份 tasks.md 的 phase 序號有:{known}。", file=sys.stderr)
        return 2

    unchecked_tasks = [t for t in phase_tasks if not checked[t] and t not in paused]
    paused_tasks = [t for t in phase_tasks if t in paused]

    bad_question_rows: list[dict] = []
    if args.plan is not None:
        if args.plan.is_dir():
            args.plan = args.plan / "plan.md"
        if not args.plan.is_file():
            print(f"錯誤: 找不到 {args.plan}。--plan 要給 Plan 資料夾(裡面有 plan.md)或 plan.md 的路徑。", file=sys.stderr)
            return 2
        try:
            plan_lines = args.plan.read_text(encoding="utf-8").splitlines()
        except UnicodeDecodeError:
            print(f"錯誤: {args.plan} 不是 UTF-8 編碼。請把它轉存成 UTF-8 再執行。", file=sys.stderr)
            return 2
        in_questions = False
        for number, line in enumerate(plan_lines, 1):
            if line.startswith("#") and not line.startswith("###"):  # 到下一個同級或更高的標題為止
                in_questions = line.strip() == QUESTION_HEADING
                continue
            row = line.strip()
            if in_questions and QUESTION_LINE.match(row) and not QUESTION_ROW.match(row):
                bad_question_rows.append({"line": number, "row": row[:120]})

    bare = title.strip().strip("`").strip()
    passed = not unchecked_tasks and not bad_question_rows
    result = {
        "tasks": str(args.tasks),
        "phase": args.phase,
        "title": title,
        "feature_file": bare if bare.endswith(".feature") else None,
        "endpoint": endpoint,
        "checkpoint": checkpoint,
        "passed": passed,
        "task_count": len(phase_tasks),
        "unchecked_tasks": unchecked_tasks,
        "paused_tasks": paused_tasks,
        "bad_question_rows": bad_question_rows,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print(
        f"Phase {args.phase}:{len(phase_tasks)} 個任務 {len(unchecked_tasks)} 個沒勾、{len(paused_tasks)} 個 ⏸ 延後"
        + (f";待決問題表 {len(bad_question_rows)} 列格式不符" if args.plan is not None else ""),
        file=sys.stderr,
    )
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
