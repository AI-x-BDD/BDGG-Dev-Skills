# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""估計一份 tasks.md 每個 phase 的工時,並和 spec.md 的時間預算比較。

計算方式:
  任務數        每個 `## Phase` 標題底下的任務列(`- [ ] T001`、`- [x] T001a`…)數目;
                描述開頭(在 [US1] 這類標籤與 🔴、🟢、🔵、📏 步驟標記之後)是 ⏸ 的未勾任務是延後的,不算
  Checkpoint    phase 裡有 `**Checkpoint**` 行就算一次,一個 phase 最多一次;
                phase 的任務全部延後時不會執行,Checkpoint 也不算
  單價          前一次迭代完成報告裡「每任務 Z 分」的 Z
  全部測試時間  testplan.md § 測試指令表「全部」列的「大約時間」欄,取第一個數字與單位(分或秒)
  估時          任務數 × 單價 + Checkpoint 次數 × 全部測試時間
  時間預算      spec.md 表頭 `**時間預算**` 的小時數;寫「不設」或沒有這一行時不比較
                預算是整次迭代(含規劃),所以比較的是「已用的規劃時間 + 估時」;
                已用的規劃時間由 --elapsed-minutes 給,省略時當作 0
沒有前一次的單價時只列任務數,並寫「沒有前一次的單價,無法估時」。
結果以 Markdown 寫到 stdout;參數或輸入檔有錯時 exit code 是 2。
"""

import argparse
import re
import sys
from pathlib import Path

PHASE_HEADING = re.compile(r"^## Phase \d+:\s*(.*)$")
TASK_LINE = re.compile(r"^- \[([ xX])\] T\d{3}[a-z]?\b\s*((?:\[[^\]]*\]\s*)*)(.*)$")
STEP_MARK = re.compile(r"^(?:🔴|🟢|🔵|📏)[^::]*[::]\s*")
PAUSED = "⏸"
CHECKPOINT = re.compile(r"^\*\*Checkpoint\*\*")
UNIT_PRICE = re.compile(r"每任務\s*(\d+(?:\.\d+)?)\s*分")
DURATION = re.compile(r"(\d+(?:\.\d+)?)\s*(分|秒)")
BUDGET = re.compile(r"^\*\*時間預算\*\*\s*[::]\s*(.*)$")
HOURS = re.compile(r"(\d+(?:\.\d+)?)")


def read_text(path: Path, flag: str) -> str:
    if not path.is_file():
        print(f"錯誤: 找不到 {path}。{flag} 要給存在的檔案路徑。", file=sys.stderr)
        sys.exit(2)
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        print(f"錯誤: {path} 不是 UTF-8 編碼。請把它轉存成 UTF-8 再執行。", file=sys.stderr)
        sys.exit(2)


def read_phases(text: str) -> list[dict]:
    """回傳每個 phase 的標題、任務數(扣掉 ⏸ 延後)與 Checkpoint 次數(0 或 1);整個 phase 的任務都延後時 Checkpoint 是 0。"""
    phases: list[dict] = []
    for line in text.splitlines():
        heading = PHASE_HEADING.match(line)
        if heading:
            phases.append({"title": line[3:].strip(), "tasks": 0, "paused": 0, "checkpoints": 0})
        elif line.startswith("## "):
            phases.append({"title": None, "tasks": 0, "paused": 0, "checkpoints": 0})
        elif phases and phases[-1]["title"]:
            task = TASK_LINE.match(line)
            if task:
                description = STEP_MARK.sub("", task.group(3), count=1).lstrip()
                if task.group(1) == " " and description.startswith(PAUSED):
                    phases[-1]["paused"] += 1
                else:
                    phases[-1]["tasks"] += 1
            elif CHECKPOINT.match(line):
                phases[-1]["checkpoints"] = 1
    for phase in phases:
        if phase["paused"] and not phase["tasks"]:
            phase["checkpoints"] = 0
    return [p for p in phases if p["title"]]


def read_full_test_minutes(text: str) -> float | None:
    """回傳 testplan.md 測試指令表「全部」列的大約時間(分);找不到時回傳 None。"""
    header: list[str] | None = None
    for line in text.splitlines():
        if not line.startswith("|"):
            header = None
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if header is None:
            header = cells
            continue
        if "大約時間" not in header or not cells or cells[0] != "全部":
            continue
        index = header.index("大約時間")
        if index >= len(cells):
            return None
        match = DURATION.search(cells[index])
        if not match:
            return None
        value = float(match.group(1))
        return value if match.group(2) == "分" else value / 60
    return None


def read_budget_hours(text: str) -> tuple[str | None, float | None]:
    """回傳 spec.md 表頭時間預算的原文與小時數;沒有這一行時回傳(None, None),寫「不設」時小時數是 None。"""
    for line in text.splitlines():
        match = BUDGET.match(line.strip())
        if match:
            raw = match.group(1).strip()
            if "不設" in raw:
                return raw, None
            hours = HOURS.search(raw)
            return raw, float(hours.group(1)) if hours else None
    return None, None


def fmt(minutes: float) -> str:
    return f"{minutes:.0f} 分(約 {minutes / 60:.1f} 小時)"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tasks", required=True, type=Path, help="要估時的 tasks.md 的路徑")
    parser.add_argument("--testplan", required=True, type=Path, help="testplan.md 的路徑;讀 § 測試指令表「全部」列的大約時間")
    parser.add_argument("--previous-report", type=Path, help="前一次迭代的完成報告路徑;讀「每任務 Z 分」當單價,省略時只列任務數")
    parser.add_argument("--spec", type=Path, help="spec.md 的路徑;讀表頭的 **時間預算**,省略時不和預算比較")
    parser.add_argument("--elapsed-minutes", type=float, default=0.0, help="這次迭代已用掉的分鐘數(specify 到 tasks 的規劃時間);時間預算含規劃,比較時要加上,省略時是 0")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    phases = read_phases(read_text(args.tasks, "--tasks"))
    if not phases:
        print(f"錯誤: {args.tasks} 裡沒有任何 `## Phase N:` 標題。--tasks 要給 /tasks 產出的 tasks.md。", file=sys.stderr)
        return 2
    full_minutes = read_full_test_minutes(read_text(args.testplan, "--testplan"))
    price: float | None = None
    if args.previous_report:
        match = UNIT_PRICE.search(read_text(args.previous_report, "--previous-report"))
        price = float(match.group(1)) if match else None
    budget_raw, budget_hours = read_budget_hours(read_text(args.spec, "--spec")) if args.spec else (None, None)

    can_estimate = price is not None and full_minutes is not None
    out: list[str] = []
    if can_estimate:
        out += ["| Phase | 任務數 | Checkpoint | 估時 |", "|---|---|---|---|"]
    else:
        out += ["| Phase | 任務數 | Checkpoint |", "|---|---|---|"]
    total_tasks = total_checkpoints = 0
    total_minutes = 0.0
    for phase in phases:
        total_tasks += phase["tasks"]
        total_checkpoints += phase["checkpoints"]
        row = f"| {phase['title']} | {phase['tasks']} | {phase['checkpoints']} |"
        if can_estimate:
            minutes = phase["tasks"] * price + phase["checkpoints"] * full_minutes
            total_minutes += minutes
            row += f" {fmt(minutes)} |"
        out.append(row)
    total = f"| **總計** | {total_tasks} | {total_checkpoints} |"
    out.append(total + (f" {fmt(total_minutes)} |" if can_estimate else ""))
    out.append("")

    if not args.previous_report:
        out.append("- 單價:沒有給 --previous-report")
    elif price is None:
        out.append(f"- 單價:`{args.previous_report}` 裡沒有「每任務 Z 分」")
    else:
        out.append(f"- 單價:每任務 {price:g} 分(`{args.previous_report}`)")
    if full_minutes is None:
        out.append(f"- 全部測試的時間:`{args.testplan}` § 測試指令表的「全部」列沒有寫大約時間(分或秒)")
    else:
        out.append(f"- 全部測試的時間:{full_minutes:.1f} 分")
    if can_estimate:
        out.append(f"- 估時:{total_tasks} 個任務 × {price:g} 分 + {total_checkpoints} 次 Checkpoint × {full_minutes:.1f} 分 = {fmt(total_minutes)}")
    elif price is None:
        out.append("- 估時:沒有前一次的單價,無法估時")
    else:
        out.append("- 估時:沒有全部測試的時間,無法估時")

    if not args.spec:
        out.append("- 時間預算:沒有給 --spec")
    elif budget_raw is None:
        out.append(f"- 時間預算:`{args.spec}` 的表頭沒有 `**時間預算**`")
    elif budget_hours is None:
        out.append(f"- 時間預算:{budget_raw}(不比較)")
    elif not can_estimate:
        out.append(f"- 時間預算:{budget_hours:g} 小時;無法估時,不比較")
    else:
        projected = args.elapsed_minutes + total_minutes
        over = projected - budget_hours * 60
        verdict = f"超出 {fmt(over)}" if over > 0 else "沒有超出"
        out.append(f"- 時間預算:{budget_hours:g} 小時(整次迭代);已用規劃 {args.elapsed_minutes:g} 分 + 估時 {total_minutes:.0f} 分 = {projected:.0f} 分;{verdict}")

    sys.stdout.write("\n".join(out) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
