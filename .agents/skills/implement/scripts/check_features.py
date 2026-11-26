# /// script
# requires-python = ">=3.10"
# dependencies = ["gherkin-official>=43.0.0,<44"]
# ///
"""Acceptance Gate:檢查這次迭代要做的每個 Feature File 都有勾完的 phase,並以 strict 重跑它的 Runner,比對通過的 Scenario 數。

要有 phase 的檔:Plan 資料夾 `features/acceptance/` 底下每個 `.feature`,加上 `truth-changes.md` 有列的每個 Truth Feature File
      (`features/<端點>/<檔名>.feature`,相對於 `<--repo>/specs/truth`;ADD、MODIFY、DELETE 都算);specs/truth 裡清單沒列到的檔不在範圍內
對應:每個要有 phase 的檔要有一個 `## Phase N:` 標題是它路徑的 phase(反引號可有可無;路徑依序當成相對於 --repo、<--repo>/specs/truth、
      Plan 資料夾來找);那個 phase 的任務全部勾成 [X](⏸ 延後的算沒做完)。清單在這個檔有 ADD 或 MODIFY(或它是 acceptance)時 🔴、🟢、🔵 至少各一個;
      清單在這個檔有 DELETE 時至少一個 🗑 移除
Scenario 數:以官方 Gherkin parser 編譯出的 pickle 計(Scenario Outline 每個 Examples 列一個,tags 從 Feature、Rule、Examples 繼承);
      預期通過數 = 整個檔的 pickle 數 − 帶 `@人工` 的 pickle 數:既有的檔只改或只刪幾條 Rule 時,這次沒動的 Scenario 也要繼續通過。
      這次範圍的 Scenario 都帶 `@人工`、清單在這個檔又沒有 DELETE 的檔不排 phase,不算沒對上,只列進 manual
這次要做的 Scenario:scenarios 只列這次迭代的(扣掉 `@人工`),筆數是 todo:Plan 底下的檔是全部;specs/truth 底下的檔是 tag 帶這次 plan 前綴
      (Plan 資料夾名稱開頭的三位數,例如 `@004-US1-BE-01`)的那些,其餘的數在 untouched;清單在這個檔有 ADD 或 MODIFY、卻一個帶前綴的都沒有時
      當成全部並在 stderr 提醒;清單在這個檔只有 DELETE 時 todo 是 0
整個檔被刪:清單有一列元素是 `(整個檔)`、動作是 DELETE 而且檔已經不在時,phase 的任務都勾了就算對上,不跑 Runner(deleted 是 true)
重跑:對勾完的 phase,在 `--repo`(專案根目錄)以 shell 依序執行 phase 的 Runner(照 tasks.md 原文,不加旗標),解析 behave、
      playwright 或 cucumber-js 印出的計數;通過數要等於預期數,failed、skipped、undefined、pending、untested、flaky、did not run 都要是 0,
      結束碼要是 0。計數解析不了時 exit code 是 2,不猜
manual:範圍內每個帶 `@人工` 的 pickle,從 Feature File 掃出、和 tasks.md 無關;in_plan 是 true 的是這次迭代的(判法同上),
      manual_lines 是完成報告 `## 未驗證` 要照貼的列,只列這次迭代的;既有的檔裡別次迭代留下的 `@人工` 只計數(summary 的 manual_untouched)
範圍:和 plan_scope.py 的 --scope 同一套寫法;範圍內的檔 = 範圍碰到的 Feature File phase 的檔,加上 tag 帶到範圍內故事
      (`@US1`、`@US1-…` 或帶這次 plan 前綴的 `@004-US1-…`)卻沒有 phase 的檔;省略 --scope 時是全部要有 phase 的檔與 tasks.md 每個 Feature File phase 的檔
結果以 JSON 寫到 stdout:files(每個檔的 phase、任務、清單在這個檔的動作 actions、pickle 數、預期數、這次要做的 scenarios 清單與 todo、執行結果與 problems)、
uncovered、manual、manual_lines、truth_changes(變更清單的 Truth 檔數與 ADD、MODIFY、DELETE 各幾列)、summary。
全部對上時 exit code 是 0,有檔沒對上時是 1,參數、檔案、Gherkin 語法或 Runner 計數有問題時是 2。
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from gherkin.parser import Parser
from gherkin.pickles.compiler import Compiler

PHASE = re.compile(r"^## Phase (\d+):\s*(.+?)\s*$")
FIELD = re.compile(r"^- \*\*(Endpoint|Story|Runner)\*\*\s*[::]\s*(.*)$")
TASK = re.compile(r"^- \[([ xX])\] T(\d{3}[a-z]?)\b\s*(?:\[P\]\s*)?(?:\[(?:US\d+|G)\]\s*)?(.*)$")
STEPS = [("🔵 NFR 重構", "nfr-refactor"), ("🔴", "red"), ("🟢", "green"), ("🔵", "refactor"), ("📏", "measure"), ("🗑", "remove")]
STEP_MARK = re.compile(r"^(?:🔴|🟢|🔵|📏|🗑\ufe0f?)[^::]*[::]\s*")
CODE = re.compile(r"`([^`]+)`")
STORY_ID = re.compile(r"US\d+")
TAG_STORY = re.compile(r"^@(?:(\d{3})-)?(US\d+)(?:-|$)")
CASE_TAG = re.compile(r"^@((?:(\d{3})-)?(?:US\d+-[A-Z]+|G)-\d{2,3})$")
JOURNEY_TAG = re.compile(r"^@((?:(\d{3})-)?旅程\d+)$")
PLAN_NUMBER = re.compile(r"^(\d{3})-")
CELL_SPLIT = re.compile(r"(?<!\\)\|")
CHANGE_ACTIONS = ("ADD", "MODIFY", "DELETE")
WHOLE_FILE = "(整個檔)"
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
BEHAVE_LINE = re.compile(r"^\s*(\d+) scenarios? passed,(.*)$", re.MULTILINE)
BEHAVE_STEPS = re.compile(r"^\s*(\d+) steps? passed,(.*)$", re.MULTILINE)
PAIR = re.compile(r"(\d+) ([a-z][a-z ]*?)(?=,|$|\))")
PLAYWRIGHT_LINE = re.compile(r"^\s*(\d+) (passed|failed|flaky|skipped|did not run|interrupted)\b", re.MULTILINE)
CUCUMBER_LINE = re.compile(r"^\s*(\d+) scenarios? \(([^)]*)\)", re.MULTILINE)
MANUAL = "@人工"
BAD_STATES = ("failed", "skipped", "undefined", "pending", "untested", "flaky", "did not run", "interrupted", "ambiguous", "error", "errored")


def fail(message: str) -> None:
    print(f"錯誤: {message}", file=sys.stderr)
    sys.exit(2)


def read_text(path: Path, flag: str) -> str:
    if not path.is_file():
        fail(f"找不到 {path}。{flag}")
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        fail(f"{path} 不是 UTF-8 編碼。請把它轉存成 UTF-8 再執行。")
    return ""


def phase_kind(title: str) -> tuple[str, str | None]:
    bare = title.strip().strip("`").strip()
    if bare.endswith(".feature"):
        return "feature", bare
    lowered = title.lower()
    for name in ("setup", "foundational", "polish"):
        if lowered.startswith(name):
            return name, None
    if title.startswith("NFR 重構"):
        return "nfr-refactor", None
    if title.startswith("全域測試區"):
        return "global", None
    return "other", None


def parse_tasks(text: str) -> list[dict]:
    phases: list[dict] = []
    inside = False
    for line in text.splitlines():
        heading = PHASE.match(line)
        if heading:
            kind, feature = phase_kind(heading.group(2))
            phases.append({"number": int(heading.group(1)), "title": heading.group(2), "kind": kind, "feature_file": feature,
                           "endpoint": None, "stories": [], "runner": None, "tasks": []})
            inside = True
            continue
        if line.startswith("## "):
            inside = False
            continue
        if not inside:
            continue
        phase = phases[-1]
        field = FIELD.match(line)
        if field:
            name, value = field.groups()
            if name == "Endpoint":
                phase["endpoint"] = value.strip()
            elif name == "Story":
                phase["stories"] = list(dict.fromkeys(STORY_ID.findall(value)))
            else:
                codes = CODE.findall(value)
                phase["runner"] = codes[0] if codes else value.strip()
            continue
        task = TASK.match(line)
        if task:
            mark, number, description = task.groups()
            checked = mark in "xX"
            phase["tasks"].append({"id": f"T{number}", "step": next((n for icon, n in STEPS if description.startswith(icon)), None),
                                   "checked": checked, "paused": not checked and STEP_MARK.sub("", description).startswith("⏸")})
    return phases


def task_id_of(compact: str) -> str:
    digits = compact[1:].rstrip("abcdefghijklmnopqrstuvwxyz")
    return f"T{int(digits):03d}{compact[1 + len(digits):]}"


def select_phases(phases: list[dict], scope: str) -> tuple[list[int], set[str]]:
    """回傳範圍碰到的 phase 索引與範圍裡寫到的故事;寫法和 plan_scope.py 的 --scope 相同。"""
    chosen: set[int] = set()
    stories: set[str] = set()
    for raw in scope.split(","):
        token = raw.strip().strip("`")
        compact = token.replace(" ", "").lower()
        hit: list[int] = []
        if token.endswith(".feature"):
            hit = [i for i, p in enumerate(phases) if p["feature_file"]
                   and (p["feature_file"] == token or p["feature_file"].endswith("/" + token.lstrip("/")))]
        elif re.fullmatch(r"phase\d+", compact):
            hit = [i for i, p in enumerate(phases) if p["number"] == int(compact[5:])]
        elif re.fullmatch(r"us\d+", compact):
            story = f"US{int(compact[2:])}"
            stories.add(story)
            hit = [i for i, p in enumerate(phases) if story in p["stories"]]
        elif compact in ("nfr重構", "nfr"):
            hit = [i for i, p in enumerate(phases) if p["kind"] == "nfr-refactor"]
        elif compact == "跨端點":
            hit = [i for i, p in enumerate(phases) if (p["endpoint"] or "").startswith("跨端點")]
        elif compact in ("setup", "foundational", "polish", "global", "全域測試區", "全域"):
            kind = "global" if compact in ("全域測試區", "全域") else compact
            hit = [i for i, p in enumerate(phases) if p["kind"] == kind]
        elif re.fullmatch(r"t\d{1,3}[a-z]?", compact):
            wanted = task_id_of(compact)
            hit = [i for i, p in enumerate(phases) if any(t["id"] == wanted for t in p["tasks"])]
        else:
            fail(f"--scope 裡的「{token}」看不懂。可以寫 `Phase 2`、`US1`、`T030`、`Setup`、`NFR 重構`、`跨端點`、`全域測試區`、"
                 "Feature File 路徑(例如 `features/backend/傳送訊息.feature`),多個用逗號分開;省略或寫 `全部` 代表全部。")
        if not hit and not re.fullmatch(r"us\d+", compact):
            known = ", ".join(f"Phase {p['number']}" for p in phases)
            fail(f"--scope 的「{token}」在 tasks.md 裡找不到。這份 tasks.md 有:{known}。")
        chosen.update(hit)
    return sorted(chosen), stories


def load_changes(path: Path) -> list[dict]:
    """讀 truth-changes.md 的表:每一列的 Truth 檔(相對於 specs/truth)與動作;欄數不對或動作看不懂的列交給 check_truth_changes.py 報,這裡略過。"""
    rows: list[dict] = []
    for line in read_text(path, "--plan 要給 Plan 資料夾(裡面有 specify 建立的 truth-changes.md)。").splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in CELL_SPLIT.split(line.strip().strip("|"))]
        if len(cells) >= 3 and cells[2] in CHANGE_ACTIONS:
            rows.append({"path": cells[0].strip("`").strip(), "element": cells[1], "action": cells[2]})
    return rows


def load_pickles(path: Path) -> list[dict]:
    try:
        doc = Parser().parse(read_text(path, "Feature File 讀不到。"))
    except Exception as error:  # gherkin 的語法錯誤有好幾種類別,一律回報檔名與原因
        fail(f"{path} 不是合法的 Gherkin:{error}。先用 gherkin-and-dsl 或 dsl-refine 修好 Feature File 再跑 Gate。")
    doc["uri"] = str(path)
    return Compiler().compile(doc)


def case_of(pickle: dict, number: str | None) -> str | None:
    """pickle 繼承到的案例 ID:先找 `@US1-BE-08`、`@004-US1-BE-08` 這類,沒有再找 `@旅程1`;同一種裡帶這次 plan 前綴的優先。"""
    for pattern in (CASE_TAG, JOURNEY_TAG):
        found = [m for tag in pickle["tags"] if (m := pattern.match(tag["name"]))]
        found.sort(key=lambda m: m.group(2) != number)
        if found:
            return found[0].group(1)
    return None


def parse_counts(output: str) -> tuple[str, dict[str, int]] | None:
    """從 Runner 的輸出取出 Scenario 的計數;認得 behave、playwright、cucumber-js,都認不得時回傳 None。"""
    text = ANSI.sub("", output)
    behave = BEHAVE_LINE.findall(text)
    if behave:
        passed, rest = behave[-1]
        counts = {"passed": int(passed)}
        counts.update({name.strip(): int(n) for n, name in PAIR.findall(rest)})
        steps = BEHAVE_STEPS.findall(text)
        if steps:
            for n, name in PAIR.findall(steps[-1][1]):
                if name.strip() in ("undefined", "pending"):
                    counts[name.strip()] = counts.get(name.strip(), 0) + int(n)
        return "behave", counts
    cucumber = CUCUMBER_LINE.findall(text)
    if cucumber:
        total, inner = cucumber[-1]
        counts = {name.strip(): int(n) for n, name in PAIR.findall(inner)}
        counts.setdefault("passed", 0)
        counts["total"] = int(total)
        return "cucumber-js", counts
    playwright = PLAYWRIGHT_LINE.findall(text)
    if playwright:
        counts: dict[str, int] = {}
        for n, name in playwright:
            counts[name] = int(n)
        counts.setdefault("passed", 0)
        return "playwright", counts
    return None


def run_runner(command: str, repo: Path, timeout: int) -> dict:
    print(f"執行: {command}", file=sys.stderr)
    try:
        done = subprocess.run(command, shell=True, cwd=repo, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"command": command, "exit_code": None, "error": f"超過 {timeout} 秒沒有結束"}
    output = done.stdout + "\n" + done.stderr
    parsed = parse_counts(output)
    if parsed is None:
        tail = "\n".join(ANSI.sub("", output).strip().splitlines()[-15:])
        fail(f"看不懂這個 Runner 的輸出,取不到 Scenario 的計數(結束碼 {done.returncode}):`{command}`\n--- 輸出最後 15 行 ---\n{tail}\n"
             "要認得的是 behave 的「N scenarios passed, …」、playwright 的「N passed」或 cucumber-js 的「N scenarios (…)」;"
             "確認 Runner 照 tasks.md 原文、在專案根目錄(--repo)執行得起來。")
    kind, counts = parsed
    return {"command": command, "exit_code": done.returncode, "runner": kind, "counts": counts}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tasks", required=True, type=Path, help="tasks.md 的路徑")
    parser.add_argument("--plan", required=True, type=Path, help="Plan 資料夾的路徑(例如 specs/plans/004-chat-after-start),裡面有 truth-changes.md 與 features/acceptance/")
    parser.add_argument("--repo", required=True, type=Path, help="專案根目錄(底下有 specs/truth);phase 的 Runner(`cd backend && …` 這種寫法)在這裡執行")
    parser.add_argument("--scope", help="這次要做的範圍,寫法同 plan_scope.py:`Phase 2`、`US1`、`T030`、`NFR 重構`、`跨端點`、Feature File 路徑,多個用逗號分開;省略或寫 `全部` 代表全部")
    parser.add_argument("--timeout", type=int, default=1800, help="每一條 Runner 最多跑幾秒,預設 1800")
    args = parser.parse_args()
    if args.scope and args.scope.strip() == "全部":
        args.scope = None

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    phases = parse_tasks(read_text(args.tasks, "--tasks 要給 tasks.md 的路徑。"))
    if not phases:
        fail(f"{args.tasks} 裡沒有任何 `## Phase N:` 標題。--tasks 要給 tasks skill 產出的 tasks.md。")
    if not args.plan.is_dir():
        fail(f"找不到資料夾 {args.plan}。--plan 要給 Plan 資料夾(例如 specs/plans/004-chat-after-start)。")
    if not args.repo.is_dir():
        fail(f"找不到資料夾 {args.repo}。--repo 要給專案根目錄,也就是 Runner 開頭 `cd backend`、`cd frontend` 的那一層。")
    repo, plan = args.repo.resolve(), args.plan.resolve()
    truth = repo / "specs" / "truth"
    matched_number = PLAN_NUMBER.match(plan.name)
    number = matched_number.group(1) if matched_number else None
    if number is None:
        print(f"提醒: Plan 資料夾 {plan.name} 的名稱不是三位數開頭,認不出這次的 plan 前綴;specs/truth 底下的檔一律當成整個檔都是這次要做的。", file=sys.stderr)

    def key_of(path: Path) -> str:
        """給人看的路徑:specs/truth 底下的相對於 specs/truth,Plan 底下的相對於 Plan,其餘相對於專案根目錄。"""
        for base in (truth, plan, repo):
            if base in path.parents:
                return path.relative_to(base).as_posix()
        return path.as_posix()

    # 要有 phase 的檔:Plan 的 acceptance,加上變更清單有列的 Truth Feature File
    changes = load_changes(args.plan / "truth-changes.md")
    actions: dict[Path, list[str]] = {}
    deleted: set[Path] = set()
    listed_missing: list[str] = []
    for row in changes:
        if not row["path"].endswith(".feature"):
            continue
        path = (truth / row["path"]).resolve()
        if not path.is_file() and not (row["action"] == "DELETE" and row["element"] == WHOLE_FILE):
            if row["path"] not in listed_missing and path not in deleted:
                listed_missing.append(row["path"])
            continue
        if not path.is_file():
            deleted.add(path)
        if row["action"] not in actions.setdefault(path, []):
            actions[path].append(row["action"])
    listed_missing = [f for f in listed_missing if (truth / f).resolve() not in deleted]
    required: dict[Path, str] = {path: "truth-changes.md 的 " + "、".join(found) for path, found in actions.items()}
    acceptance = plan / "features" / "acceptance"
    for path in sorted(acceptance.rglob("*.feature")) if acceptance.is_dir() else []:
        required.setdefault(path.resolve(), "Plan 的 features/acceptance")

    def locate(title: str) -> Path | None:
        for base in (repo, truth, plan):
            if (base / title).is_file() or (base / title).resolve() in deleted:
                return (base / title).resolve()
        return None

    by_path: dict[Path, list[dict]] = {}
    unknown: dict[str, list[dict]] = {}
    for p in phases:
        if p["feature_file"]:
            path = locate(p["feature_file"])
            if path is None:
                unknown.setdefault(p["feature_file"], []).append(p)
                print(f"提醒: tasks.md 有 phase 的標題是 `{p['feature_file']}`,但 {repo}、{truth}、{plan} 底下都沒有這個檔。", file=sys.stderr)
            else:
                by_path.setdefault(path, []).append(p)
    for path in by_path:
        if truth in path.parents and path not in required:
            print(f"提醒: `{key_of(path)}` 有 phase,但 truth-changes.md 沒有列到這個檔。", file=sys.stderr)
    candidates = sorted(set(required) | set(by_path), key=key_of)
    if not candidates and not unknown and not listed_missing:
        fail(f"沒有任何要檢查的 Feature File:{acceptance} 底下沒有 .feature,truth-changes.md 沒有列到任何 Feature File,"
             "tasks.md 也沒有 Feature File phase。--plan 要給這次迭代的 Plan 資料夾、--repo 要給專案根目錄。")

    def in_plan(pickle: dict, path: Path) -> bool:
        """這個 pickle 是不是這次迭代要做的:Plan 底下的檔都是;specs/truth 底下的看 tag 有沒有這次的 plan 前綴。"""
        return truth not in path.parents or number is None or any(t["name"].startswith(f"@{number}-") for t in pickle["tags"])

    pickles = {path: [] if path in deleted else load_pickles(path) for path in candidates}
    if args.scope:
        chosen, stories = select_phases(phases, args.scope)
        wanted_titles = {phases[i]["feature_file"] for i in chosen if phases[i]["feature_file"]}
        wanted = {path for path, items in by_path.items() if any(p["feature_file"] in wanted_titles for p in items)}
        for path, items in pickles.items():
            tagged = {m.group(2) for pk in items for t in pk["tags"]
                      if (m := TAG_STORY.match(t["name"])) and m.group(1) in (None, number)}
            if path not in by_path and tagged & stories:
                wanted.add(path)
        in_scope = [path for path in candidates if path in wanted]
    else:
        wanted_titles = set(unknown)
        in_scope = candidates

    files: list[dict] = []
    uncovered: list[dict] = []
    manual: list[dict] = []
    missing = [f for f in unknown if not args.scope or f in wanted_titles]
    for f in missing:
        numbers = "、".join(f"Phase {p['number']}" for p in unknown[f])
        uncovered.append({"feature": f, "phase": unknown[f][0]["number"],
                          "problems": [f"{numbers} 的 Feature File 不存在(檔被刪或路徑寫錯)"]})
    if not args.scope:
        for f in listed_missing:
            uncovered.append({"feature": f, "phase": None,
                              "problems": ["truth-changes.md 登記了這個檔,specs/truth 底下卻沒有它,清單也沒有一列整個檔的 DELETE"]})
    for path in in_scope:
        key = key_of(path)
        items = pickles[path]
        manual_items = [pk for pk in items if any(t["name"] == MANUAL for t in pk["tags"])]
        runnable = [pk for pk in items if pk not in manual_items]
        found = actions.get(path, [])
        builds = not found or "ADD" in found or "MODIFY" in found  # 有這次要做出來的 Scenario(acceptance 與清單沒列到的檔也算)
        tagged = [pk for pk in items if in_plan(pk, path)]
        if builds and items and not tagged:
            print(f"提醒: `{key}` 沒有任何 tag 帶 `@{number}-` 的 Scenario,當成整個檔都是這次要做的。", file=sys.stderr)
            tagged = items
        mine = [pk for pk in runnable if pk in tagged] if builds else []
        for pk in manual_items:
            manual.append({"feature": key, "line": pk["location"]["line"], "case_id": case_of(pk, number), "scenario": pk["name"],
                           "in_plan": builds and pk in tagged})
        scenarios = [{"line": pk["location"]["line"], "case_id": case_of(pk, number), "scenario": pk["name"]} for pk in mine]
        expected = len(items) - len(manual_items)
        matched = by_path.get(path, [])
        entry = {"feature": key, "path": path.relative_to(repo).as_posix() if repo in path.parents else path.as_posix(),
                 "required_by": required.get(path), "actions": found, "deleted": path in deleted, "phase": None,
                 "pickles": len(items), "manual": len(manual_items), "expected": expected, "todo": len(scenarios),
                 "untouched": expected - len(scenarios), "scenarios": scenarios, "tasks": [], "runner": None, "run": None,
                 "problems": [], "ok": False}
        files.append(entry)
        if not matched:
            if "DELETE" not in found and not mine:
                entry["ok"] = True
                entry["problems"].append("這次範圍的 Scenario 都是 @人工,不排 phase,只列進 manual")
                continue
            entry["problems"].append(f"沒有 phase({required.get(path)})")
        elif len(matched) > 1:
            entry["problems"].append(f"有 {len(matched)} 個 phase 的標題都是這個檔:" + "、".join(f"Phase {p['number']}" for p in matched))
        if matched:
            phase = matched[0]
            entry["phase"] = phase["number"]
            entry["runner"] = phase["runner"]
            entry["tasks"] = [{"id": t["id"], "step": t["step"], "checked": t["checked"], "paused": t["paused"]} for t in phase["tasks"]]
            needed = (["red", "green", "refactor"] if builds and mine else []) + (["remove"] if "DELETE" in found else [])
            missing_steps = [s for s in needed if not any(t["step"] == s for t in phase["tasks"])]
            if missing_steps:
                entry["problems"].append("缺少步驟:" + "、".join({"red": "🔴", "green": "🟢", "refactor": "🔵", "remove": "🗑"}[s] for s in missing_steps))
            paused = [t["id"] for t in phase["tasks"] if t["paused"]]
            unchecked = [t["id"] for t in phase["tasks"] if not t["checked"] and not t["paused"]]
            if paused:
                entry["problems"].append("任務延後:" + "、".join(paused))
            if unchecked:
                entry["problems"].append("任務未勾選:" + "、".join(unchecked))
            if not phase["tasks"]:
                entry["problems"].append("phase 沒有任何任務")
            if not phase["runner"] and path not in deleted:
                entry["problems"].append("phase 沒有寫 Runner")
        if path in deleted:
            entry["ok"] = not entry["problems"]
            if not entry["ok"]:
                uncovered.append({"feature": key, "phase": entry["phase"], "problems": entry["problems"]})
            continue
        if not entry["problems"]:
            run = run_runner(entry["runner"], args.repo, args.timeout)
            entry["run"] = run
            if run.get("error"):
                entry["problems"].append(run["error"])
            else:
                counts = run["counts"]
                if counts.get("passed", 0) != expected:
                    entry["problems"].append(f"通過 {counts.get('passed', 0)} 個 Scenario,預期 {expected} 個(整個檔的 pickle {len(items)} − @人工 {len(manual_items)})")
                bad = {k: v for k, v in counts.items() if k in BAD_STATES and v}
                if bad:
                    entry["problems"].append("有 " + "、".join(f"{v} 個 {k}" for k, v in bad.items()))
                if run["exit_code"] != 0:
                    entry["problems"].append(f"Runner 結束碼是 {run['exit_code']}")
        entry["ok"] = not entry["problems"]
        if not entry["ok"]:
            uncovered.append({"feature": key, "phase": entry["phase"], "problems": entry["problems"]})

    manual_lines = [
        f"- `{('@' + m['case_id']) if m['case_id'] else m['scenario']}`(`{m['feature']}:{m['line']}` {m['scenario']}):"
        "帶 `@人工`,Runner 已排除,沒有自動驗證;怎麼驗:" for m in manual if m["in_plan"]
    ]
    result = {
        "tasks": str(args.tasks),
        "plan": str(args.plan),
        "repo": str(args.repo),
        "scope": args.scope or "全部",
        "files": files,
        "uncovered": uncovered,
        "manual": manual,
        "manual_lines": manual_lines,
        "truth_changes": {"files": len({row["path"] for row in changes}),
                          **{action: sum(1 for row in changes if row["action"] == action) for action in CHANGE_ACTIONS}},
        "summary": {"files": len(files) + len(uncovered) - sum(1 for f in files if not f["ok"]), "ok": sum(1 for f in files if f["ok"]),
                    "uncovered": len(uncovered), "expected_scenarios": sum(f["expected"] for f in files),
                    "todo_scenarios": sum(f["todo"] for f in files), "manual": len(manual_lines),
                    "manual_untouched": len(manual) - len(manual_lines)},
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    s = result["summary"]
    print(f"範圍內 {s['files']} 個 Feature File,{s['ok']} 個對上、{s['uncovered']} 個沒對上;預期通過 {s['expected_scenarios']} 個 Scenario(其中這次要做的 {s['todo_scenarios']} 個),這次的 @人工 {s['manual']} 個(別次迭代留下的 {s['manual_untouched']} 個)", file=sys.stderr)
    return 0 if not uncovered else 1


if __name__ == "__main__":
    sys.exit(main())
