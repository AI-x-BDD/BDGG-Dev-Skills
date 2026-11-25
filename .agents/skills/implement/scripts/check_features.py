# /// script
# requires-python = ">=3.10"
# dependencies = ["gherkin-official>=43.0.0,<44"]
# ///
"""Acceptance Gate:檢查範圍內每個 Feature File 都有勾完的 phase,並以 strict 重跑它的 Runner,比對通過的 Scenario 數。

對應:`--features` 底下每個 `.feature` 要有一個 `## Phase N:` 標題等於它路徑(`<features 資料夾名>/<相對路徑>`,反引號可有可無)的 phase;
      那個 phase 的任務全部勾成 [X](⏸ 延後的算沒做完),而且 🔴、🟢、🔵 至少各一個
Scenario 數:以官方 Gherkin parser 編譯出的 pickle 計(Scenario Outline 每個 Examples 列一個,tags 從 Feature、Rule、Examples 繼承);
      預期通過數 = pickle 數 − 帶 `@人工` 的 pickle 數。整檔都是 `@人工` 的檔不排 phase,不算沒對上,只列進 manual
重跑:對勾完的 phase,在 `--repo`(專案根目錄)以 shell 依序執行 phase 的 Runner(照 tasks.md 原文,不加旗標),解析 behave、
      playwright 或 cucumber-js 印出的計數;通過數要等於預期數,failed、skipped、undefined、pending、untested、flaky、did not run 都要是 0,
      結束碼要是 0。計數解析不了時 exit code 是 2,不猜
manual:範圍內每個帶 `@人工` 的 pickle,從 Feature File 掃出、和 tasks.md 無關;manual_lines 是完成報告 `## 未驗證` 要照貼的列
範圍:和 plan_scope.py 的 --scope 同一套寫法;範圍內的檔 = 範圍碰到的 Feature File phase 的檔,加上 tag 帶到範圍內故事
      (`@US1` 或 `@US1-…`)卻沒有 phase 的檔;省略 --scope 時是 `--features` 底下全部的檔
結果以 JSON 寫到 stdout:files(每個檔的 phase、任務、pickle 數、預期數、扣掉 @人工 要做的 scenarios 清單、執行結果與 problems)、uncovered、manual、manual_lines、summary。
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
STEPS = [("🔵 NFR 重構", "nfr-refactor"), ("🔴", "red"), ("🟢", "green"), ("🔵", "refactor"), ("📏", "measure")]
STEP_MARK = re.compile(r"^(?:🔴|🟢|🔵|📏)[^::]*[::]\s*")
CODE = re.compile(r"`([^`]+)`")
STORY_ID = re.compile(r"US\d+")
TAG_STORY = re.compile(r"^@(US\d+)(?:-|$)")
CASE_TAG = re.compile(r"^@((?:US\d+-[A-Z]+|G)-\d{2,3})$")
JOURNEY_TAG = re.compile(r"^@(旅程\d+)$")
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
                 "Feature File 路徑(例如 `features/backend/傳送訊息.feature`),多個用逗號分開;省略代表全部。")
        if not hit and not re.fullmatch(r"us\d+", compact):
            known = ", ".join(f"Phase {p['number']}" for p in phases)
            fail(f"--scope 的「{token}」在 tasks.md 裡找不到。這份 tasks.md 有:{known}。")
        chosen.update(hit)
    return sorted(chosen), stories


def load_pickles(path: Path) -> list[dict]:
    try:
        doc = Parser().parse(read_text(path, "--features 底下的 .feature 讀不到。"))
    except Exception as error:  # gherkin 的語法錯誤有好幾種類別,一律回報檔名與原因
        fail(f"{path} 不是合法的 Gherkin:{error}。先用 gherkin-and-dsl 或 dsl-refine 修好 Feature File 再跑 Gate。")
    doc["uri"] = str(path)
    return Compiler().compile(doc)


def case_of(pickle: dict) -> str | None:
    """pickle 繼承到的案例 ID:先找 `@US1-BE-08` 這類,沒有再找 `@旅程1`。"""
    for pattern in (CASE_TAG, JOURNEY_TAG):
        for tag in pickle["tags"]:
            match = pattern.match(tag["name"])
            if match:
                return match.group(1)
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
    parser.add_argument("--features", required=True, type=Path, help="Feature Files 所在的資料夾(例如 specs/<功能>/features),遞迴找 .feature")
    parser.add_argument("--repo", required=True, type=Path, help="專案根目錄;phase 的 Runner(`cd backend && …` 這種寫法)在這裡執行")
    parser.add_argument("--scope", help="這次要做的範圍,寫法同 plan_scope.py:`Phase 2`、`US1`、`T030`、`NFR 重構`、`跨端點`、Feature File 路徑,多個用逗號分開;省略代表全部")
    parser.add_argument("--timeout", type=int, default=1800, help="每一條 Runner 最多跑幾秒,預設 1800")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    phases = parse_tasks(read_text(args.tasks, "--tasks 要給 tasks.md 的路徑。"))
    if not phases:
        fail(f"{args.tasks} 裡沒有任何 `## Phase N:` 標題。--tasks 要給 tasks skill 產出的 tasks.md。")
    if not args.features.is_dir():
        fail(f"找不到資料夾 {args.features}。--features 要給 Feature Files 所在的資料夾(例如 specs/<功能>/features)。")
    if not args.repo.is_dir():
        fail(f"找不到資料夾 {args.repo}。--repo 要給專案根目錄,也就是 Runner 開頭 `cd backend`、`cd frontend` 的那一層。")
    feature_paths = sorted(args.features.rglob("*.feature"))
    if not feature_paths:
        fail(f"{args.features} 底下沒有任何 .feature。--features 要給 dsl-refine 產出的 Feature Files 資料夾。")

    prefix = args.features.name
    def key_of(path: Path) -> str:
        return f"{prefix}/{path.relative_to(args.features).as_posix()}"

    by_feature: dict[str, list[dict]] = {}
    for p in phases:
        if p["feature_file"]:
            by_feature.setdefault(p["feature_file"], []).append(p)
    unknown = [f for f in by_feature if not (args.features.parent / f).is_file()]
    for f in unknown:
        print(f"提醒: tasks.md 有 phase 的標題是 `{f}`,但 {args.features} 底下沒有這個檔。", file=sys.stderr)

    pickles = {key_of(path): load_pickles(path) for path in feature_paths}
    if args.scope:
        chosen, stories = select_phases(phases, args.scope)
        wanted = {phases[i]["feature_file"] for i in chosen if phases[i]["feature_file"]}
        for key, items in pickles.items():
            tagged = {m.group(1) for pk in items for t in pk["tags"] if (m := TAG_STORY.match(t["name"]))}
            if key not in by_feature and tagged & stories:
                wanted.add(key)
        in_scope = [k for k in pickles if k in wanted]
    else:
        in_scope = list(pickles)

    files: list[dict] = []
    uncovered: list[dict] = []
    manual: list[dict] = []
    missing = [f for f in unknown if not args.scope or f in wanted]
    for f in missing:
        numbers = "、".join(f"Phase {p['number']}" for p in by_feature[f])
        uncovered.append({"feature": f, "phase": by_feature[f][0]["number"],
                          "problems": [f"{numbers} 的 Feature File 不存在(檔被刪或路徑寫錯)"]})
    for key in in_scope:
        items = pickles[key]
        manual_items = [pk for pk in items if any(t["name"] == MANUAL for t in pk["tags"])]
        for pk in manual_items:
            manual.append({"feature": key, "line": pk["location"]["line"], "case_id": case_of(pk), "scenario": pk["name"]})
        scenarios = [{"line": pk["location"]["line"], "case_id": case_of(pk), "scenario": pk["name"]}
                     for pk in items if pk not in manual_items]
        expected = len(items) - len(manual_items)
        matched = by_feature.get(key, [])
        entry = {"feature": key, "phase": None, "pickles": len(items), "manual": len(manual_items), "expected": expected,
                 "scenarios": scenarios, "tasks": [], "runner": None, "run": None, "problems": [], "ok": False}
        files.append(entry)
        if not matched:
            if expected == 0:
                entry["ok"] = True
                entry["problems"].append("整檔都是 @人工,不排 phase,只列進 manual")
                continue
            entry["problems"].append("沒有 phase")
        elif len(matched) > 1:
            entry["problems"].append(f"有 {len(matched)} 個 phase 的標題都是這個檔:" + "、".join(f"Phase {p['number']}" for p in matched))
        if matched:
            phase = matched[0]
            entry["phase"] = phase["number"]
            entry["runner"] = phase["runner"]
            entry["tasks"] = [{"id": t["id"], "step": t["step"], "checked": t["checked"], "paused": t["paused"]} for t in phase["tasks"]]
            missing_steps = [s for s in ("red", "green", "refactor") if not any(t["step"] == s for t in phase["tasks"])]
            if missing_steps:
                entry["problems"].append("缺少步驟:" + "、".join({"red": "🔴", "green": "🟢", "refactor": "🔵"}[s] for s in missing_steps))
            paused = [t["id"] for t in phase["tasks"] if t["paused"]]
            unchecked = [t["id"] for t in phase["tasks"] if not t["checked"] and not t["paused"]]
            if paused:
                entry["problems"].append("任務延後:" + "、".join(paused))
            if unchecked:
                entry["problems"].append("任務未勾選:" + "、".join(unchecked))
            if not phase["runner"]:
                entry["problems"].append("phase 沒有寫 Runner")
        if not entry["problems"]:
            run = run_runner(entry["runner"], args.repo, args.timeout)
            entry["run"] = run
            if run.get("error"):
                entry["problems"].append(run["error"])
            else:
                counts = run["counts"]
                if counts.get("passed", 0) != expected:
                    entry["problems"].append(f"通過 {counts.get('passed', 0)} 個 Scenario,預期 {expected} 個(pickle {len(items)} − @人工 {len(manual_items)})")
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
        "帶 `@人工`,Runner 已排除,沒有自動驗證;怎麼驗:" for m in manual
    ]
    result = {
        "tasks": str(args.tasks),
        "features": str(args.features),
        "repo": str(args.repo),
        "scope": args.scope or "全部",
        "files": files,
        "uncovered": uncovered,
        "manual": manual,
        "manual_lines": manual_lines,
        "summary": {"files": len(files) + len(missing), "ok": sum(1 for f in files if f["ok"]), "uncovered": len(uncovered),
                    "expected_scenarios": sum(f["expected"] for f in files), "manual": len(manual)},
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    s = result["summary"]
    print(f"範圍內 {s['files']} 個 Feature File,{s['ok']} 個對上、{s['uncovered']} 個沒對上;預期通過 {s['expected_scenarios']} 個 Scenario,@人工 {s['manual']} 個", file=sys.stderr)
    return 0 if not uncovered else 1


if __name__ == "__main__":
    sys.exit(main())
