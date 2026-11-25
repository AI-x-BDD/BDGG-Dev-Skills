# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""把一個 Plan 標成已交付:檢查前置條件,過了才把 spec.md 檔頭的 `**狀態**` 那一行改成「已交付」。

前置條件:spec.md 檔頭(第一個 `## ` 標題之前)恰好有一行 `**狀態**:<值>`,值是 草稿、審查中、已核准 之一(已經是已交付就不再改);
          tasks.md 每個 `- [ ] T<編號>` 任務都勾成 [X],描述開頭(在 [P]、[US1] 這類標籤與 🔴、🟢、🔵、📏、🗑 步驟標記之後)是 ⏸ 的
          延後任務不算沒勾,列在 paused_tasks
寫入:只改 spec.md 的那一行,其餘每一個位元組(含換行字元)都不動;給 --check 時只檢查、不寫入
不做的事:不執行任何 git 指令;commit 由呼叫它的流程處理。branch_base 是 spec.md 檔頭 `**分支起點**` 的值,給完成報告用
結果以 JSON 寫到 stdout;前置條件有不過時 exit code 是 1(spec.md 不會被改),參數或檔案有誤時是 2。
"""

import argparse
import json
import re
import sys
from pathlib import Path

STATUS = re.compile(r"^(\*\*狀態\*\*[::])[ \t]*(.*?)[ \t]*$")
BASE = re.compile(r"^\*\*分支起點\*\*[::]\s*`([0-9a-f]{7,40})`\s*$")
TASK = re.compile(r"^- \[([ xX])\] T(\d{3}[a-z]?)\b\s*((?:\[[^\]]*\]\s*)*)(.*)$")
STEP_MARK = re.compile(r"^(?:🔴|🟢|🔵|📏|🗑\ufe0f?)[^::]*[::]\s*")
PAUSED = "⏸"
DELIVERED = "已交付"
OPEN_STATUSES = ["草稿", "審查中", "已核准"]

C_STATUS = "spec.md 的狀態還不是已交付"
C_TASKS = "tasks.md 沒有沒勾也沒延後的任務"


def read_raw(path: Path, what: str) -> str:
    """原樣讀進來(不轉換換行字元),寫回去時其餘的位元組才不會變。"""
    if not path.is_file():
        print(f"錯誤: 找不到 {path}。--plan 要給 Plan 資料夾(裡面有 {what}),例如 specs/plans/004-chat-after-start。", file=sys.stderr)
        sys.exit(2)
    try:
        with path.open(encoding="utf-8", newline="") as handle:
            return handle.read()
    except UnicodeDecodeError:
        print(f"錯誤: {path} 不是 UTF-8 編碼。請把它轉存成 UTF-8 再執行。", file=sys.stderr)
        sys.exit(2)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--plan", required=True, type=Path, help="Plan 資料夾的路徑(裡面有 spec.md 與 tasks.md),例如 specs/plans/004-chat-after-start")
    parser.add_argument("--check", action="store_true", help="只檢查前置條件、不改 spec.md;問使用者是否交付之前用")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    spec_path = args.plan / "spec.md"
    spec_lines = read_raw(spec_path, "spec.md").splitlines(keepends=True)
    task_lines = read_raw(args.plan / "tasks.md", "tasks.md").splitlines()

    problems: dict[str, list[str]] = {C_STATUS: [], C_TASKS: []}

    # spec.md 檔頭的狀態與分支起點
    status_at: list[int] = []
    base = None
    for index, line in enumerate(spec_lines):
        text = line.rstrip("\r\n")
        if text.startswith("## "):
            break
        if STATUS.match(text):
            status_at.append(index)
        found = BASE.match(text.strip())
        if found:
            base = found.group(1)
    status_before = None
    if len(status_at) != 1:
        problems[C_STATUS].append(f"spec.md 檔頭(第一個 `## ` 之前)要恰好有一行 `**狀態**:<值>`,現在有 {len(status_at)} 行;"
                                  "照 specify 的 spec.md 樣板補上或刪掉多的")
    else:
        status_before = STATUS.match(spec_lines[status_at[0]].rstrip("\r\n")).group(2)
        if status_before == DELIVERED:
            problems[C_STATUS].append(f"第 {status_at[0] + 1} 行的狀態已經是「{DELIVERED}」,這個 Plan 交付過了,不再改")
        elif status_before not in OPEN_STATUSES:
            problems[C_STATUS].append(f"第 {status_at[0] + 1} 行的狀態是「{status_before}」,要是 {'、'.join(OPEN_STATUSES)} 之一才能交付;"
                                      "先把它改成規定的值")

    # tasks.md 的勾選
    tasks: list[tuple[str, bool, bool]] = []
    for line in task_lines:
        task = TASK.match(line)
        if task:
            checked = task.group(1) in "xX"
            tasks.append((f"T{task.group(2)}", checked, not checked and STEP_MARK.sub("", task.group(4)).startswith(PAUSED)))
    unchecked = [task_id for task_id, checked, paused in tasks if not checked and not paused]
    paused_tasks = [task_id for task_id, _, paused in tasks if paused]
    if not tasks:
        problems[C_TASKS].append(f"{args.plan / 'tasks.md'} 裡沒有任何 `- [ ] T001 …` 這樣的任務列;確認 --plan 指到的是 tasks skill 產出 tasks.md 的那個 Plan")
    elif unchecked:
        problems[C_TASKS].append(f"還有 {len(unchecked)} 個任務沒勾:{'、'.join(unchecked)};做完並驗收後勾成 [X],或由使用者決定延後(描述開頭標 ⏸)再交付")

    passed = not any(problems.values())
    written = False
    if passed and not args.check:
        index = status_at[0]
        line = spec_lines[index]
        text = line.rstrip("\r\n")
        spec_lines[index] = STATUS.match(text).group(1) + DELIVERED + line[len(text):]
        with spec_path.open("w", encoding="utf-8", newline="") as handle:
            handle.write("".join(spec_lines))
        written = True

    result = {
        "plan": args.plan.as_posix(),
        "spec": spec_path.as_posix(),
        "passed": passed,
        "mode": "check" if args.check else "deliver",
        "written": written,
        "status_before": status_before,
        "status_after": DELIVERED if written else status_before,
        "status_line": status_at[0] + 1 if len(status_at) == 1 else None,
        "branch_base": base,
        "tasks": {"total": len(tasks), "checked": sum(1 for _, checked, _ in tasks if checked),
                  "unchecked_tasks": unchecked, "paused_tasks": paused_tasks},
        "checks": [{"rule": rule, "result": "不過" if reasons else "過", "problems": reasons} for rule, reasons in problems.items()],
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if written:
        print(f"{spec_path} 第 {status_at[0] + 1} 行:{status_before} → {DELIVERED}", file=sys.stderr)
    elif passed:
        print(f"前置條件都過(狀態「{status_before}」、{len(tasks)} 個任務 {len(paused_tasks)} 個 ⏸ 延後);--check 不寫入", file=sys.stderr)
    else:
        print("前置條件不過,spec.md 沒有改:" + ";".join(reason for reasons in problems.values() for reason in reasons), file=sys.stderr)
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
