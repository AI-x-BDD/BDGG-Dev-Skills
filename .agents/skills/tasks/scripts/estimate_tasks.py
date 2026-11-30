# /// script
# requires-python = ">=3.10"
# dependencies = ["gherkin-official>=43.0.0,<44"]
# ///
"""估計一份以 Feature File 為單位的 tasks.md 的工時:每個 phase、每個故事、每個 Endpoint 的加總與車道的關鍵路徑,並和 spec.md 的時間預算比較。

計算方式:
  Scenario 數   Feature File phase 是標題那個檔以官方 Gherkin parser 編譯出、這次範圍的 Scenario 數,扣掉帶 @人工 的:
                Plan 的 truth-changes.md 登記成「(整個檔)」ADD 的檔與 acceptance 的檔算整個檔,
                既有的檔只算帶這次 plan 前綴標籤(@<前綴>-)的 Scenario;phase 裡的每個 🗑 移除任務另算 1;
                其他 phase(Setup、NFR 重構、全域測試區)的每個任務算 1
  延後          描述開頭(步驟標記之後)是 ⏸ 的未勾任務是延後的;phase 的任務全部延後時整個 phase 不算
  單價          前一次迭代完成報告裡「每 Scenario Z 分」的 Z;第一次迭代沒有前一次的完成報告時,以 --unit-minutes 直接給
                (兩者只能給一個)
  測試時間      Feature File phase 做完要跑一次完成條件,用 --endpoint-test-minutes 給的那個 Endpoint 的分鐘數;
                寫了 **Checkpoint** 的 phase 另加一次 --full-test-minutes(〈端點〉表每一列都跑一次的分鐘數)
  估時          Scenario 數 × 單價 + 測試時間
  加總          依 phase 的 **Story**(跨故事的 phase 自成一列,例如 US1、US2)與 **Endpoint** 加總
  關鍵路徑      同一個 Endpoint 的 phase 依編號串行;依賴矩陣填「依賴」的等那個 Feature File 的 phase;
                Setup 最先;跨端點、NFR 重構與全域測試區等前面所有 phase;最晚做完的時間就是關鍵路徑
  時間預算      Plan 的 spec.md 表頭 `**時間預算**` 的小時數;寫「不設」或沒有這一行時不比較;
                預算含規劃,比較的是「--elapsed-minutes + 關鍵路徑」
沒有單價(兩者都沒給,或完成報告裡沒有單價)或缺某個 Endpoint 的測試時間時,只列 Scenario 數並寫出缺什麼。
結果以 Markdown 寫到 stdout;參數或輸入檔有錯時 exit code 是 2。
"""

import argparse
import re
import sys
from pathlib import Path

from gherkin.parser import Parser
from gherkin.pickles.compiler import Compiler

PHASE_HEADING = re.compile(r"^## Phase (\d+):\s*(.*)$")
FEATURE_TITLE = re.compile(r"^`features/([^`]+\.feature)`$")
TASK_LINE = re.compile(r"^- \[([ xX])\] T\d{3}[a-z]?\b\s*((?:\[[^\]]*\]\s*)*)(.*)$")
STEP_MARK = re.compile(r"^(?:🔴|🟢|🔵|📏|🗑)[^::]*[::]\s*")
REMOVE = "🗑"
TRUTH = "specs/truth"
WHOLE_ADD = re.compile(r"^\|\s*`?(features/[^`|]+\.feature)`?\s*\|\s*(整個檔)\s*\|\s*ADD\s*\|")
FIELD = re.compile(r"^- \*\*(Endpoint|依賴|Story)\*\*\s*[::]\s*(.*)$")
CHECKPOINT = re.compile(r"^\*\*Checkpoint\*\*")
UNIT_PRICE = re.compile(r"每\s*Scenario\s*(\d+(?:\.\d+)?)\s*分")
BUDGET = re.compile(r"^\*\*時間預算\*\*\s*[::]\s*(.*)$")
HOURS = re.compile(r"(\d+(?:\.\d+)?)")
PAUSED = "⏸"
MANUAL = "@人工"


def read_text(path: Path, flag: str) -> str:
    if not path.is_file():
        print(f"錯誤: 找不到 {path}。{flag} 要給存在的檔案路徑。", file=sys.stderr)
        sys.exit(2)
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        print(f"錯誤: {path} 不是 UTF-8 編碼。請把它轉存成 UTF-8 再執行。", file=sys.stderr)
        sys.exit(2)


def endpoint_name(text: str) -> str:
    """Endpoint 欄去掉括號說明後的名稱。"""
    return re.split(r"[((]", text, maxsplit=1)[0].strip()


def scenario_count(path: Path, marker: str | None) -> int:
    """回傳一個 Feature File 以官方 parser 編譯出的 Scenario 數,扣掉繼承後帶 @人工 的;marker 有給時只算帶這個前綴標籤的 Scenario。"""
    text = read_text(path, "--plan / --repo")
    try:
        document = Parser().parse(text)
        document["uri"] = str(path)
        pickles = Compiler().compile(document)
    except Exception as error:  # gherkin 的語法錯誤種類很多,一律當成解析不了
        print(f"錯誤: {path} 無法用官方 Gherkin parser 解析:{error}。請先回 dsl-refine 修好這個檔再執行。", file=sys.stderr)
        sys.exit(2)
    names = [[tag["name"] for tag in pickle.get("tags", [])] for pickle in pickles]
    return sum(1 for tags in names if MANUAL not in tags and (marker is None or any(tag.startswith(marker) for tag in tags)))


def phase_kind(title: str) -> str:
    """phase 的種類:feature(標題是 Feature File 路徑)、setup、nfr、global 或 other。"""
    if FEATURE_TITLE.match(title):
        return "feature"
    if "Setup" in title:
        return "setup"
    if title.startswith("NFR 重構"):
        return "nfr"
    return "global" if title.startswith("全域測試區") else "other"


def read_matrix(text: str) -> dict[str, list[str]]:
    """讀〈端點〉表下方的 `### 依賴矩陣`:回傳 消費端 Feature File → 這一列填「依賴」的提供端 Feature File(「不依賴」的格不算)。"""
    result: dict[str, list[str]] = {}
    header: list[str] | None = None
    inside = False
    for line in text.splitlines():
        if line.strip() == "### 依賴矩陣":
            inside, header = True, None
            continue
        if inside and line.startswith("#"):
            break
        if not inside or not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if all(set(c) <= set("-: ") for c in cells):
            continue
        names = [(re.findall(r"`([^`]+)`", c) or [c])[0] for c in cells]
        if header is None:
            header = names
            continue
        for column, cell in zip(header[1:], cells[1:]):
            if cell.startswith("依賴") and column.endswith(".feature"):
                result.setdefault(names[0], []).append(column)
    return result


def read_phases(text: str) -> list[dict]:
    """回傳每個 phase 的編號、標題、種類、Feature File、Endpoint、Story、依賴、任務數(扣掉 ⏸)、其中 🗑 移除與其他任務各幾個、延後數與有沒有 Checkpoint。"""
    phases: list[dict | None] = []
    for line in text.splitlines():
        heading = PHASE_HEADING.match(line)
        if heading:
            title = heading.group(2).strip()
            feature = FEATURE_TITLE.match(title)
            phases.append({"number": int(heading.group(1)), "title": title, "kind": phase_kind(title),
                           "feature": feature.group(1) if feature else None, "endpoint": "", "story": "",
                           "depends": [], "tasks": 0, "paused": 0, "removes": 0, "bdd": 0, "checkpoint": False})
            continue
        if line.startswith("## "):
            phases.append(None)
            continue
        phase = phases[-1] if phases else None
        if phase is None:
            continue
        task = TASK_LINE.match(line)
        field = FIELD.match(line)
        if task:
            description = STEP_MARK.sub("", task.group(3), count=1).lstrip()
            if task.group(1) == " " and description.startswith(PAUSED):
                phase["paused"] += 1
            else:
                phase["tasks"] += 1
                phase["removes" if task.group(3).lstrip().startswith(REMOVE) else "bdd"] += 1
        elif field:
            name, value = field.groups()
            if name == "Endpoint":
                phase["endpoint"] = endpoint_name(value)
            elif name == "Story":
                phase["story"] = "、".join(f"US{n}" for n in re.findall(r"US(\d+)", value))
            else:
                phase["depends"] = [m.removeprefix("features/") for m in re.findall(r"`([^`]+\.feature)`", value)]
        elif CHECKPOINT.match(line):
            phase["checkpoint"] = True
    result = [p for p in phases if p]
    matrix = read_matrix(text)
    for phase in result:
        phase["depends"] = list(dict.fromkeys(phase["depends"] + [m.removeprefix("features/") for m in matrix.get(phase["feature"] or "", [])]))
        phase["skipped"] = phase["tasks"] == 0 and phase["paused"] > 0
    return result


def parse_endpoint_minutes(values: list[str]) -> dict[str, float]:
    """把 --endpoint-test-minutes 的 `<Endpoint 名稱或 E 編號>=<分鐘>` 轉成字典;格式不對時結束並說明。"""
    result: dict[str, float] = {}
    for value in values:
        name, _, minutes = value.partition("=")
        try:
            result[name.strip()] = float(minutes)
        except ValueError:
            print(f"錯誤: --endpoint-test-minutes 收到「{value}」;要寫成 `<Endpoint 名稱或 E 編號>=<分鐘>`,例如 `E2=1.5`、`跨端點=2`。", file=sys.stderr)
            sys.exit(2)
    return result


def endpoint_minutes(endpoint: str, table: dict[str, float]) -> float | None:
    """找出一個 Endpoint 的測試分鐘數:先比對完整名稱,再比對開頭的 E 編號。"""
    if endpoint in table:
        return table[endpoint]
    return table.get(endpoint.split(" ", 1)[0])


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


def critical_path(phases: list[dict]) -> float:
    """依車道、依賴與 phase 種類的先後算出每個 phase 最早做完的時間,回傳最晚的那一個。"""
    finish: dict[int, float] = {}
    by_feature = {p["feature"]: p["number"] for p in phases if p["feature"]}
    lane_last: dict[str, int] = {}
    setup_done = 0.0
    for phase in phases:
        start = setup_done
        if phase["kind"] == "feature" and not phase["feature"].startswith("acceptance/"):
            if phase["endpoint"] in lane_last:
                start = max(start, finish[lane_last[phase["endpoint"]]])
            for target in phase["depends"]:
                if by_feature.get(target) in finish:
                    start = max(start, finish[by_feature[target]])
            lane_last[phase["endpoint"]] = phase["number"]
        elif phase["kind"] != "setup":
            start = max([start, *finish.values()])
        finish[phase["number"]] = start + phase["minutes"]
        if phase["kind"] == "setup":
            setup_done = finish[phase["number"]]
    return max(finish.values(), default=0.0)


def fmt(minutes: float) -> str:
    return f"{minutes:.0f} 分(約 {minutes / 60:.1f} 小時)"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tasks", required=True, type=Path, help="要估時的 tasks.md 的路徑")
    parser.add_argument("--plan", required=True, type=Path, help="Plan 資料夾的路徑(spec.md、truth-changes.md 所在的資料夾);讀 spec.md 的時間預算、truth-changes.md 與 features/acceptance/")
    parser.add_argument("--repo", type=Path, help="專案根目錄(底下有 specs/truth);用來數端點 Feature File 這次範圍的 Scenario 數,省略時用 Plan 資料夾往上三層")
    price_source = parser.add_mutually_exclusive_group()
    price_source.add_argument("--previous-report", type=Path, help="前一次迭代的完成報告路徑;讀「每 Scenario Z 分」當單價;和 --unit-minutes 都省略時只列 Scenario 數")
    price_source.add_argument("--unit-minutes", type=float, help="每個 Scenario 幾分鐘,直接當單價(第一次迭代沒有前一次的完成報告時用,例如 `--unit-minutes 5`);要大於 0,不能和 --previous-report 一起給")
    parser.add_argument("--endpoint-test-minutes", action="append", default=[], help="一個 Endpoint 的完成條件跑一次要幾分鐘,寫成 `<Endpoint 名稱或 E 編號>=<分鐘>`(例如 `E2=1.5`、`跨端點=2`);每個 Endpoint 給一次")
    parser.add_argument("--full-test-minutes", type=float, default=0.0, help="〈端點〉表每一列都跑一次要幾分鐘;每個寫了 Checkpoint 的 phase 加一次,省略時是 0")
    parser.add_argument("--elapsed-minutes", type=float, default=0.0, help="這次迭代已用掉的分鐘數(specify 到 tasks 的規劃時間);時間預算含規劃,比較時要加上,省略時是 0")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    if not (args.plan / "spec.md").is_file():
        print(f"錯誤: {args.plan} 底下沒有 spec.md。--plan 要給 Plan 資料夾(spec.md 所在的資料夾),例如 specs/plans/004-chat-after-start。", file=sys.stderr)
        return 2
    plan = args.plan.resolve()
    repo = args.repo.resolve() if args.repo else plan.parents[2] if len(plan.parents) > 2 else plan
    truth = repo / TRUTH
    numbered = re.match(r"\d+", plan.name)
    if not numbered:
        print(f"錯誤: Plan 資料夾的名稱「{plan.name}」不是以編號開頭(例如 004-chat-after-start),無法得知 Truth 標籤的 plan 前綴。--plan 要給 specify 建立的 Plan 資料夾。", file=sys.stderr)
        return 2
    marker = f"@{numbered.group(0)}-"
    whole_added = {m.group(1) for line in read_text(plan / "truth-changes.md", "--plan").splitlines() if (m := WHOLE_ADD.match(line.strip()))}
    phases = read_phases(read_text(args.tasks, "--tasks"))
    if not phases:
        print(f"錯誤: {args.tasks} 裡沒有任何 `## Phase N:` 標題。--tasks 要給 /tasks 產出的 tasks.md。", file=sys.stderr)
        return 2

    def feature_path(feature: str) -> Path:
        return plan / "features" / feature if feature.startswith("acceptance/") else truth / "features" / feature

    missing = [p["feature"] for p in phases if p["feature"] and p["bdd"] and not feature_path(p["feature"]).is_file()]
    if missing:
        print(f"錯誤: tasks.md 的 phase 排了 🔴🟢🔵,但找不到它的 Feature File:{'、'.join(missing)}(端點的檔在 {truth / 'features'},acceptance 的檔在 {plan / 'features' / 'acceptance'})。"
              "確認 --plan 與 --repo;整個檔被刪的 phase 只排 🗑 移除。", file=sys.stderr)
        return 2
    for phase in phases:
        if phase["skipped"]:
            phase["scenarios"] = 0
        elif phase["feature"]:
            whole = phase["feature"].startswith("acceptance/") or f"features/{phase['feature']}" in whole_added
            counted = scenario_count(feature_path(phase["feature"]), None if whole else marker) if phase["bdd"] else 0
            phase["scenarios"] = counted + phase["removes"]
        else:
            phase["scenarios"] = phase["tasks"]

    price: float | None = None
    if args.unit_minutes is not None:
        if args.unit_minutes <= 0:
            print(f"錯誤: --unit-minutes 收到 {args.unit_minutes:g};每個 Scenario 的分鐘數要大於 0,例如 `--unit-minutes 5`。", file=sys.stderr)
            return 2
        price = args.unit_minutes
    elif args.previous_report:
        match = UNIT_PRICE.search(read_text(args.previous_report, "--previous-report"))
        price = float(match.group(1)) if match else None
    table = parse_endpoint_minutes(args.endpoint_test_minutes)
    lacking = sorted({p["endpoint"] or "(沒有 Endpoint)" for p in phases if p["kind"] == "feature" and not p["skipped"] and endpoint_minutes(p["endpoint"], table) is None})
    can_estimate = price is not None and not lacking
    for phase in phases:
        test = (endpoint_minutes(phase["endpoint"], table) or 0.0) if phase["kind"] == "feature" else 0.0
        if phase["checkpoint"]:
            test += args.full_test_minutes
        phase["minutes"] = phase["scenarios"] * price + test if can_estimate and not phase["skipped"] else 0.0

    tail = " 估時 |" if can_estimate else ""
    out = ["| Phase | Endpoint | Story | 任務數 | Scenario 數 | Checkpoint |" + tail, "|---|---|---|---|---|---|" + ("---|" if can_estimate else "")]
    for phase in phases:
        note = "(全部延後,不算)" if phase["skipped"] else ""
        row = f"| Phase {phase['number']}: {phase['title']}{note} | {phase['endpoint'] or '—'} | {phase['story'] or '—'} | {phase['tasks']} | {phase['scenarios']} | {'有' if phase['checkpoint'] else '—'} |"
        out.append(row + (f" {fmt(phase['minutes'])} |" if can_estimate else ""))
    active = [p for p in phases if not p["skipped"]]
    total_scenarios = sum(p["scenarios"] for p in active)
    total = sum(p["minutes"] for p in active)
    out.append(f"| **總計** | | | {sum(p['tasks'] for p in phases)} | {total_scenarios} | {sum(1 for p in active if p['checkpoint'])} |" + (f" {fmt(total)} |" if can_estimate else ""))
    out.append("")

    for label, key in (("Story", "story"), ("Endpoint", "endpoint")):
        groups: dict[str, list[dict]] = {}
        for phase in active:
            groups.setdefault(phase[key] or "—(Setup、NFR 重構、全域測試區)", []).append(phase)
        out += [f"| {label} | phase 數 | Scenario 數 |" + tail, "|---|---|---|" + ("---|" if can_estimate else "")]
        for name, members in groups.items():
            row = f"| {name} | {len(members)} | {sum(p['scenarios'] for p in members)} |"
            out.append(row + (f" {fmt(sum(p['minutes'] for p in members))} |" if can_estimate else ""))
        out.append("")

    if args.unit_minutes is not None:
        out.append(f"- 單價:每 Scenario {price:g} 分(--unit-minutes 直接給的,不是前一次迭代的實測);🗑 移除與 Setup、NFR 重構、全域測試區的每個任務算 1 個 Scenario")
    elif not args.previous_report:
        out.append("- 單價:沒有給 --previous-report 或 --unit-minutes")
    elif price is None:
        out.append(f"- 單價:`{args.previous_report}` 裡沒有「每 Scenario Z 分」")
    else:
        out.append(f"- 單價:每 Scenario {price:g} 分(`{args.previous_report}`);🗑 移除與 Setup、NFR 重構、全域測試區的每個任務算 1 個 Scenario")
    if lacking:
        out.append(f"- 測試時間:缺 {'、'.join(lacking)} 的 --endpoint-test-minutes")
    else:
        listed = "、".join(f"{k} {v:g} 分" for k, v in table.items()) or "沒有 Feature File phase"
        out.append(f"- 測試時間:{listed};Checkpoint 每次 {args.full_test_minutes:g} 分")
    path = critical_path(phases) if can_estimate else 0.0
    if can_estimate:
        out.append(f"- 估時:{total_scenarios} 個 Scenario × {price:g} 分 + 測試時間 = 合計 {fmt(total)};車道平行時的關鍵路徑 {fmt(path)}")
    else:
        reasons = ("沒有單價(給 --previous-report 或 --unit-minutes)," if price is None else "") + ("缺 Endpoint 的測試時間," if lacking else "")
        out.append(f"- 估時:{reasons}無法估時")

    budget_raw, budget_hours = read_budget_hours(read_text(plan / "spec.md", "--plan"))
    if budget_raw is None:
        out.append(f"- 時間預算:`{args.plan / 'spec.md'}` 的表頭沒有 `**時間預算**`")
    elif budget_hours is None:
        out.append(f"- 時間預算:{budget_raw}(不比較)")
    elif not can_estimate:
        out.append(f"- 時間預算:{budget_hours:g} 小時;無法估時,不比較")
    else:
        projected = args.elapsed_minutes + path
        over = projected - budget_hours * 60
        verdict = f"超出 {fmt(over)}" if over > 0 else "沒有超出"
        out.append(f"- 時間預算:{budget_hours:g} 小時(整次迭代);已用規劃 {args.elapsed_minutes:g} 分 + 關鍵路徑 {path:.0f} 分 = {projected:.0f} 分;{verdict}")

    sys.stdout.write("\n".join(out) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
