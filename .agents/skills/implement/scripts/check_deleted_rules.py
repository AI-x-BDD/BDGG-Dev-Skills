# /// script
# requires-python = ">=3.10"
# dependencies = ["gherkin-official>=43.0.0,<44"]
# ///
"""🗑 移除之前的檢查:變更清單 DELETE 的 Rule,它在分支起點那一版的 Example 對現在的實作執行,必須失敗(舊行為已經不成立)。

要在 🟢、🔵 做完、🗑 刪掉 Step Definition 之前執行:舊 Example 靠還沒刪的 Step Definition 才跑得起來。
對象:Plan 的 truth-changes.md 裡 Truth 檔是 `features/<端點>/<檔名>.feature`、動作是 DELETE 的每一列(一條 Rule,或 `(整個檔)`);
      給 --phase 時只看那個 phase 標題的 Feature File,省略時是全部
舊 Example:從 spec.md 的 `**分支起點**:`<sha>`` 那一版以 git show 讀出 Feature File,取檔頭(Feature 與 Background)加上被刪的那條 Rule
      (連同 Rule 上方的 tag 行);`(整個檔)` 時是整個檔。寫成暫時的檔
      `<--repo>/specs/truth/features/<端點>/已刪除的Rule_<序號>_<檔名>.feature`,執行完一定刪掉;同名的檔已經存在時不執行,exit 2
指令:tasks.md〈端點〉表那個資料夾的「資料夾 Runner」(第三欄第一段反引號;給了 --runner 時改用它,用在 worktree 裡要讓匯入指向 worktree 的寫法),
      把指到 `specs/truth/features/<端點>` 的那一段換成暫時的檔(behave、cucumber-js 帶 `.feature`,其他 runner 不帶);
      在 `--repo` 以 shell 執行,解析 behave、playwright 或 cucumber-js 印出的計數
判定(每條被刪的 Rule 各一個):
      red            通過 0 個、失敗數不少於可執行的 Scenario 數,而且沒有 skipped、undefined、pending、interrupted 等未完成的:舊行為已經不成立
      still_green    有通過的 Scenario:舊行為還在,實作還沒有照 CH 改掉
      not_runnable   其餘(步驟 undefined、runner 起不來、計數看不懂、舊 Example 全是 @人工):沒有驗到,要標未驗證並寫出原因
結果以 JSON 寫到 stdout:rules(每條的 feature、element、ch、temp_file、command、scenarios、run、verdict、reason)、summary、
lines(驗收紀錄與報告要照貼的列)。全部是 red 時 exit code 是 0,有 still_green 或 not_runnable 時是 1,參數、檔案或 git 有問題時是 2。
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from gherkin.parser import Parser
from gherkin.pickles.compiler import Compiler

BASE = re.compile(r"^\*\*分支起點\*\*:`([0-9a-f]{7,40})`\s*$")
PHASE = re.compile(r"^## Phase (\d+):\s*`?([^`]+?)`?\s*$")
ENDPOINT_HEADING = re.compile(r"^## 端點\s*$")
RULE_LINE = re.compile(r"^\s*(?:Rule|規則)\s*:\s*(.*?)\s*$")
CODE = re.compile(r"`([^`]+)`")
ENDPOINT_ROW = re.compile(r"^(?:E\d+|跨端點)")
CELL_SPLIT = re.compile(r"(?<!\\)\|")
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
BEHAVE_LINE = re.compile(r"^\s*(\d+) scenarios? passed,(.*)$", re.MULTILINE)
BEHAVE_STEPS = re.compile(r"^\s*(\d+) steps? passed,(.*)$", re.MULTILINE)
PAIR = re.compile(r"(\d+) ([a-z][a-z ]*?)(?=,|$|\))")
PLAYWRIGHT_LINE = re.compile(r"^\s*(\d+) (passed|failed|flaky|skipped|did not run|interrupted)\b", re.MULTILINE)
CUCUMBER_LINE = re.compile(r"^\s*(\d+) scenarios? \(([^)]*)\)", re.MULTILINE)
WHOLE_FILE = "(整個檔)"
MANUAL = "@人工"
PREFIX = "已刪除的Rule"


def fail(message: str) -> None:
    print(f"錯誤: {message}", file=sys.stderr)
    sys.exit(2)


def read_text(path: Path, hint: str) -> str:
    if not path.is_file():
        fail(f"找不到 {path}。{hint}")
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        fail(f"{path} 不是 UTF-8 編碼。請把它轉存成 UTF-8 再執行。")
    return ""


def cells_of(line: str) -> list[str]:
    return [c.strip().replace("\\|", "|") for c in CELL_SPLIT.split(line.strip().strip("|"))]


def deleted_rows(text: str) -> list[dict]:
    """truth-changes.md 裡 Feature File 的 DELETE 列:path(相對於 specs/truth)、element、title(Rule 標題,整個檔時是 None)、ch。"""
    rows = []
    for line in text.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = cells_of(line)
        if len(cells) != 5 or cells[2] != "DELETE" or not cells[0].strip("`").endswith(".feature"):
            continue
        element = cells[1]
        title = None
        if element != WHOLE_FILE:
            if not (element.startswith("Rule「") and element.endswith("」")):
                fail(f"truth-changes.md 的 DELETE 列元素「{element}」看不懂;Feature File 的元素寫 Rule「標題」或 {WHOLE_FILE}。")
            title = element[len("Rule「"):-1]
        rows.append({"path": cells[0].strip("`").strip(), "element": element, "title": title,
                     "ch": "、".join(b.strip() for b in cells[4].split("、") if b.strip().startswith("CH-"))})
    return rows


def folder_runners(text: str) -> dict[str, str]:
    """讀 `## 端點` 表(到下一個 `#` 開頭的標題為止,`### 依賴矩陣` 不算進來;只收第一欄是 `E<數字>…` 或以「跨端點」開頭的列):資料夾 → 「資料夾 Runner」(第三欄第一段反引號)。"""
    runners: dict[str, str] = {}
    inside = False
    for line in text.splitlines():
        if ENDPOINT_HEADING.match(line):
            inside = True
            continue
        if inside and line.startswith("#"):  # 下一個標題(含 `### 依賴矩陣`)就是表的結尾
            break
        if not inside or not line.strip().startswith("|"):
            continue
        cells = cells_of(line)
        if len(cells) < 3 or not ENDPOINT_ROW.match(cells[0]):
            continue
        codes = CODE.findall(cells[2])
        if codes:
            runners[cells[1].strip("`").rstrip("/")] = codes[0]
    return runners


def extract(text: str, title: str | None) -> str | None:
    """取檔頭(第一條 Rule 之前)加上標題是 title 的那條 Rule(連同它上方緊貼的 tag 行);title 是 None 時回傳整個檔;找不到時回傳 None。"""
    if title is None:
        return text
    lines = text.splitlines()
    starts = [i for i, line in enumerate(lines) if RULE_LINE.match(line)]

    def block_start(i: int) -> int:
        while i > 0 and lines[i - 1].strip().startswith("@"):
            i -= 1
        return i

    wanted = next((i for i in starts if RULE_LINE.match(lines[i]).group(1) == title), None)
    if wanted is None:
        return None
    later = [block_start(i) for i in starts if i > wanted]
    head = lines[:block_start(starts[0])]
    body = lines[block_start(wanted):later[0] if later else len(lines)]
    return "\n".join(head + body).rstrip() + "\n"


def runnable_count(path: Path) -> int:
    doc = Parser().parse(path.read_text(encoding="utf-8"))
    doc["uri"] = str(path)
    return sum(1 for pickle in Compiler().compile(doc) if not any(t["name"] == MANUAL for t in pickle["tags"]))


def command_for(runner: str, folder: str, name: str) -> str | None:
    """把「資料夾 Runner」裡指到 specs/truth/features/<folder> 的那一段換成暫時的檔;找不到那一段時回傳 None。"""
    target = f"specs/truth/features/{folder}"
    tokens = runner.split(" ")
    hits = [i for i, t in enumerate(tokens)
            if "/" in t and (bare := re.sub(r"^(\.{1,2}/)+", "", t.strip("\"'").rstrip("/"))) and target.endswith(bare)]
    if not hits:
        return None
    suffix = name if "behave" in runner or "cucumber" in runner else name[:-len(".feature")]
    tokens[hits[-1]] = tokens[hits[-1]].rstrip("/") + "/" + suffix
    return " ".join(tokens)


def parse_counts(output: str) -> dict[str, int] | None:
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
        return counts
    cucumber = CUCUMBER_LINE.findall(text)
    if cucumber:
        counts = {name.strip(): int(n) for n, name in PAIR.findall(cucumber[-1][1])}
        counts.setdefault("passed", 0)
        return counts
    playwright = PLAYWRIGHT_LINE.findall(text)
    if playwright:
        counts = {name: int(n) for n, name in playwright}
        counts.setdefault("passed", 0)
        return counts
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tasks", required=True, type=Path, help="tasks.md 的路徑,讀裡面的 `## 端點` 表與 phase 標題")
    parser.add_argument("--plan", required=True, type=Path, help="Plan 資料夾的路徑(裡面有 spec.md 與 truth-changes.md),例如 specs/plans/004-rematch-same-room")
    parser.add_argument("--repo", required=True, type=Path, help="專案根目錄或這個 phase 的 worktree(git repo 的根,底下有 specs/truth);指令在這裡執行")
    parser.add_argument("--phase", type=int, help="只看這個 phase 標題的 Feature File(寫 phase 的序號,例如 5);省略時是清單裡每一列 DELETE")
    parser.add_argument("--runner", help="取代〈端點〉表的「資料夾 Runner」:worktree 裡要換成指向 worktree 原始碼的寫法時給完整指令,"
                                         "仍以 specs/truth/features/<端點> 結尾,例如 'cd backend && PYTHONPATH=$PWD uv run --no-sync behave --tags=\"not @人工\" ../specs/truth/features/backend';要和 --phase 一起給")
    parser.add_argument("--timeout", type=int, default=1800, help="每一條指令最多跑幾秒,預設 1800")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    tasks_text = read_text(args.tasks, "--tasks 要給 tasks.md 的路徑。")
    spec_lines = read_text(args.plan / "spec.md", "--plan 要給 Plan 資料夾(裡面有 spec.md)。").splitlines()
    rows = deleted_rows(read_text(args.plan / "truth-changes.md", "--plan 要給 Plan 資料夾(裡面有 truth-changes.md)。"))
    truth = args.repo / "specs" / "truth"
    if not truth.is_dir():
        fail(f"{args.repo} 底下沒有 specs/truth。--repo 要給專案根目錄或 worktree 的根。")
    base = next((m.group(1) for line in spec_lines if (m := BASE.match(line.strip()))), None)
    if base is None:
        fail(f"{args.plan / 'spec.md'} 沒有 `**分支起點**:`<sha>``,讀不到被刪的 Rule 改之前的版本。")
    if args.runner and args.phase is None:
        fail("--runner 只對一個端點有意義,要和 --phase 一起給。")
    if args.phase is not None:
        titles = {int(m.group(1)): m.group(2).strip() for line in tasks_text.splitlines() if (m := PHASE.match(line))}
        if args.phase not in titles:
            fail(f"--phase {args.phase} 在 {args.tasks} 裡找不到。這份 tasks.md 有:{'、'.join(f'Phase {n}' for n in sorted(titles))}。")
        rows = [row for row in rows if titles[args.phase].endswith(row["path"])]
    runners = folder_runners(tasks_text)

    results: list[dict] = []
    for number, row in enumerate(rows, start=1):
        folder = row["path"].split("/")[1]
        entry = {"feature": row["path"], "element": row["element"], "ch": row["ch"], "temp_file": None, "command": None,
                 "scenarios": 0, "run": None, "verdict": "not_runnable", "reason": ""}
        results.append(entry)
        shown = subprocess.run(["git", "-C", str(args.repo), "show", f"{base}:specs/truth/{row['path']}"], capture_output=True, text=True, encoding="utf-8")
        if shown.returncode != 0:
            fail(f"分支起點 {base} 讀不到 specs/truth/{row['path']}:{shown.stderr.strip()}。確認 --repo 是這個專案的 git 根目錄、清單的路徑沒有寫錯。")
        old = extract(shown.stdout, row["title"])
        if old is None:
            fail(f"分支起點 {base} 的 specs/truth/{row['path']} 裡沒有 {row['element']};清單 DELETE 的列要寫被刪掉那一條的原標題。")
        runner = args.runner or runners.get(folder)
        name = f"{PREFIX}_{number}_{Path(row['path']).name}"
        command = command_for(runner, folder, name) if runner else None
        if command is None:
            entry["reason"] = f"tasks.md〈端點〉表沒有 `{folder}/` 的資料夾 Runner,或指令裡沒有 specs/truth/features/{folder} 這一段,組不出只跑舊 Example 的指令"
            continue
        temp = truth / "features" / folder / name
        if temp.exists():
            fail(f"{temp} 已經存在;那是上一次執行留下的暫時檔,確認後刪掉再執行。")
        entry["temp_file"], entry["command"] = temp.relative_to(args.repo).as_posix(), command
        try:
            temp.write_text(old, encoding="utf-8")
            entry["scenarios"] = runnable_count(temp)
            if entry["scenarios"] == 0:
                entry["reason"] = "被刪的 Rule 的舊 Example 全部帶 @人工,沒有可以自動執行的"
                continue
            print(f"執行: {command}", file=sys.stderr)
            try:
                done = subprocess.run(command, shell=True, cwd=args.repo, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=args.timeout)
            except subprocess.TimeoutExpired:
                entry["reason"] = f"超過 {args.timeout} 秒沒有結束"
                continue
        finally:
            temp.unlink(missing_ok=True)
        output = ANSI.sub("", done.stdout + "\n" + done.stderr)
        counts = parse_counts(output)
        entry["run"] = {"exit_code": done.returncode, "counts": counts}
        if counts is None:
            entry["reason"] = "看不懂 runner 的輸出,取不到計數;輸出最後幾行:" + " / ".join(output.strip().splitlines()[-5:])
            continue
        passed, failed = counts.get("passed", 0), counts.get("failed", 0)
        blocked = {k: v for k, v in counts.items() if k not in ("passed", "failed") and v}
        expected = entry["scenarios"]
        if passed > 0:
            entry["verdict"] = "still_green"
            entry["reason"] = f"舊 Example 有 {passed} 個通過(失敗 {failed} 個):舊行為還在"
        elif failed >= expected and not blocked:
            entry["verdict"] = "red"
            entry["reason"] = f"舊 Example {failed} 個全部失敗:舊行為已經不成立"
        elif failed > 0 and blocked:
            entry["reason"] = f"舊 Example 沒有全部跑完:失敗 {failed} 個,另有 " + "、".join(f"{v} 個 {k}" for k, v in blocked.items()) + f"(可執行的 Scenario 共 {expected} 個)"
        elif failed > 0:
            entry["reason"] = f"舊 Example 只有 {failed} 個失敗,可執行的 Scenario 有 {expected} 個:其餘沒有被 Runner 選到"
        else:
            entry["reason"] = "舊 Example 沒有跑到斷言:" + ("、".join(f"{v} 個 {k}" for k, v in blocked.items()) or f"通過 0 個、失敗 0 個(結束碼 {done.returncode})")

    label = {"red": "紅(舊行為已不成立)", "still_green": "還是綠的(舊行為還在)", "not_runnable": "跑不起來(未驗證)"}
    lines = [f"- `{r['feature']}` {r['element']}({r['ch'] or '沒有 CH'}):{label[r['verdict']]};{r['reason']}" for r in results]
    summary = {"rules": len(results), **{v: sum(1 for r in results if r["verdict"] == v) for v in label}}
    print(json.dumps({"tasks": str(args.tasks), "plan": str(args.plan), "repo": str(args.repo), "base": base, "phase": args.phase,
                      "rules": results, "summary": summary, "lines": lines}, ensure_ascii=False, indent=2))
    print(f"被刪的 Rule {summary['rules']} 條:紅 {summary['red']}、還是綠的 {summary['still_green']}、跑不起來 {summary['not_runnable']}", file=sys.stderr)
    return 0 if summary["red"] == summary["rules"] else 1


if __name__ == "__main__":
    sys.exit(main())
