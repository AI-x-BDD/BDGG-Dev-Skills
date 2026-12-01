# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""執行一個 phase(或一輪架構修正)的測試指令並存成證據:原始輸出、指令、結束碼、秒數與執行當下工作區的 tree 雜湊。

指令不由呼叫的人自己寫:--run 是 runner、green_scope、affected 時,從 --scope-file(plan_scope.py 的輸出,已經用 --rewrite 換成
指向 worktree 的寫法)取這個 phase 的指令,在 --repo(worktree 的根目錄)以 shell 依序執行,一條跑完才跑下一條。
  runner       這個 phase 的 Runner(整個檔)
  green_scope  這個 phase 的此刻應綠範圍(green_scope.commands 的每一條)
  affected     這個 phase 的被波及檔(affected 每個檔的 command);加 --source 時只跑以那些來源變更為來源的檔(多個來源取聯集,每個檔跑一次)
  command      --command 給的一條指令(只跑單一 Scenario 時用)
--label 是這次執行的用途:red(紅燈)、green(🟢 的全綠)、mutation(突變,要加 --source)、refactor-step(重構的一小步)、
refactor(重構結束)、remove(🗑 移除之後)、spot(主 agent 的抽查)、other。
一次突變多個來源:幾個來源變更的舊行為在實作裡是同一處時,--source 重複給(例如 --source A --source B),同時要給 --site "<檔:函式>"
          (舊行為所在的那一處實作);兩個以上的來源沒有 --site 時 exit code 是 2。這一次執行就是那幾個來源各自的突變證據。
突變共用:分開執行的兩次突變(不同次 run_evidence.py)用的是同一個改法(執行時的 tree 相同)時,較晚那一次要加 --shared-reason
          寫出兩個來源的實作為什麼是同一處;沒有理由,check_evidence.py 會判不過。
開一段:--init 建立證據資料夾並寫 segment.json(kind 是 "segment"、車道、這一段的 phase、委派時帶的模型、worktree、起點 commit),
          由主 agent 在委派前執行一次。讀 segment.json 時沒有 kind 的(舊檔)當成 segment。
架構修正輪(round):所有 Feature File phase 做完、架構驗收列出修正項之後,跨 phase 以 bdd Refactor 改產品碼的一輪,不屬於任何 phase。
  開一輪  --init --round N --tasks <tasks.md> --report <驗收報告>:segment.json 寫 kind 是 "round"、round、tasks、report(都存絕對路徑)、
          worktree、起點 commit(base,開輪時的 HEAD)與 model(--model 可給可不給);不需要 --lane、--phases
  回歸    --run regression:指令取自 --tasks(沒給時用 segment.json 的 tasks)`## 端點` 表每一列的回歸欄(標題含「回歸」的那一欄,
          沒有時取第四欄;第一段反引號是指令,寫「無」開頭或沒有指令的列不跑,解析方式和 check_regression.py 相同);
          --endpoint E2 只跑 Endpoint 開頭是 E2 的那一列。在 --repo 依序執行,每條一筆記錄,target 是 `regression[<Endpoint>]`
          (Endpoint 欄開頭的 E<序號>,沒有時用整格原文),記錄另有 endpoint 與 folder 欄
  記錄    round 段裡的記錄寫 round: N、phase: null,不需要 --phase(給了就是 exit 2);log 檔名是 `<序號>-r<N>-<label>-<對象>.log`。
          round 段可用的 --run 是 regression 與 command,--label 是 green(開輪前在起點 commit 跑的基準)、refactor-step、
          refactor(這一輪結束)、spot、other。phase 段也可以 --run regression(要給 --phase),記錄照 phase 段的寫法
tree 雜湊:用暫時的 index 把工作區沒被忽略的檔全部加進去再 write-tree(不動真正的 index);之後 commit 的 tree 和它相同,
          就代表那次測試跑的是被 commit 的那一份程式碼。HEAD 沒有追蹤的符號連結(連進 worktree 的相依)不算。
每次執行在證據資料夾存 `<序號>-p<phase>-<label>-<對象>.log`(原始輸出),並在 manifest.jsonl 追加一列;
每列記 sources(這次的來源變更,list)、site(--site,沒有時 null)與 source(= sources 的第一個,讓舊資料的讀法照舊)。
結果以 JSON 寫到 stdout:records(這次追加的每一列)與 all_green(每一條都結束碼 0、有通過的 Scenario,而且沒有 failed、skipped、undefined、pending)。
結束訊號:每次結束(含 --init 與參數、檔案、git 有問題的 exit 2)都寫 `<--dir>/last.json`:
          {"all_green": true|false|null, "seqs": [這次追加的序號], "seconds": 整數, "error": 錯誤訊息或 null, "finished": ISO 時間},
          並在 stdout 的最後一行印 `RESULT all_green=<true|false|error> seqs=<逗號分隔> seconds=<整數>`(--init 印 all_green=null)。
          開始執行時先刪掉 --dir 裡舊的 last.json,所以等結果的人可以用「last.json 出現」當條件;--dir 還沒解析出來(參數錯)
          或寫不進去時只印 RESULT 行(all_green=error)。
測試紅燈不算這支腳本失敗(exit code 仍是 0);參數、檔案或 git 有問題時 exit code 是 2。
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

LABELS = ("red", "green", "mutation", "refactor-step", "refactor", "remove", "spot", "other")
ROUND_LABELS = ("green", "refactor-step", "refactor", "spot", "other")
RUNS = ("runner", "green_scope", "affected", "command", "regression")
ROUND_RUNS = ("regression", "command")
ENDPOINT_HEADING = re.compile(r"^## 端點\s*$")
CODE = re.compile(r"`([^`]+)`")
ENDPOINT_ROW = re.compile(r"^(?:E\d+|跨端點)")
ENDPOINT_ID = re.compile(r"^(E\d+)\b")
CELL_SPLIT = re.compile(r"(?<!\\)\|")
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
BEHAVE_LINE = re.compile(r"^\s*(\d+) scenarios? passed,(.*)$", re.MULTILINE)
BEHAVE_STEPS = re.compile(r"^\s*(\d+) steps? passed,(.*)$", re.MULTILINE)
PAIR = re.compile(r"(\d+) ([a-z][a-z ]*?)(?=,|$|\))")
PLAYWRIGHT_LINE = re.compile(r"^\s*(\d+) (passed|failed|flaky|skipped|did not run|interrupted)\b", re.MULTILINE)
CUCUMBER_LINE = re.compile(r"^\s*(\d+) scenarios? \(([^)]*)\)", re.MULTILINE)
BAD = ("failed", "skipped", "undefined", "pending", "untested", "flaky", "did not run", "interrupted", "errored", "error")


STATE: dict = {"dir": None, "clock": time.monotonic(), "seqs": []}


def finish(all_green: bool | None, error: str | None = None) -> None:
    """寫 last.json(--dir 已知、資料夾在或建得出來時)並在 stdout 最後一行印 RESULT。"""
    seconds = round(time.monotonic() - STATE["clock"])
    seqs = list(STATE["seqs"])
    directory: Path | None = STATE["dir"]
    if directory is not None:
        try:
            directory.mkdir(exist_ok=True)
            signal = {"all_green": all_green, "seqs": seqs, "seconds": seconds, "error": error,
                      "finished": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            temp = directory / "last.json.tmp"
            temp.write_text(json.dumps(signal, ensure_ascii=False) + "\n", encoding="utf-8")
            temp.replace(directory / "last.json")
        except OSError as problem:
            print(f"錯誤: 寫不進 {directory / 'last.json'}:{problem}", file=sys.stderr)
    shown = "error" if error is not None else {True: "true", False: "false", None: "null"}[all_green]
    print(f"RESULT all_green={shown} seqs={','.join(str(n) for n in seqs)} seconds={seconds}", flush=True)


def fail(message: str) -> None:
    print(f"錯誤: {message}", file=sys.stderr)
    finish(None, message)
    sys.exit(2)


class Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:  # 參數錯也要印 RESULT 行
        self.print_usage(sys.stderr)
        fail(f"參數錯誤:{message}")


def git(repo: Path, *args: str, env: dict | None = None) -> str:
    done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", env=env)
    if done.returncode != 0:
        fail(f"`git {' '.join(args)}` 在 {repo} 失敗:{done.stderr.strip()}。--repo 要給 worktree 的根目錄。")
    return done.stdout.strip()


def tree_of(repo: Path) -> str:
    """工作區此刻的 tree 雜湊:暫時的 index 加進所有沒被忽略的檔,拿掉 HEAD 沒有追蹤的符號連結,再 write-tree。"""
    with tempfile.TemporaryDirectory() as tmp:
        env = {**os.environ, "GIT_INDEX_FILE": str(Path(tmp) / "index")}
        git(repo, "read-tree", "HEAD", env=env)
        tracked = set(git(repo, "ls-files", "-z", env=env).split("\0"))
        git(repo, "add", "-A", env=env)
        for line in git(repo, "ls-files", "-s", "-z", env=env).split("\0"):
            if line.startswith("120000 "):
                path = line.split("\t", 1)[1]
                if path not in tracked:
                    git(repo, "update-index", "--force-remove", "--", path, env=env)
        return git(repo, "write-tree", env=env)


def parse_counts(output: str) -> tuple[str, dict[str, int]] | None:
    """從 runner 的輸出取出 Scenario 的計數;認得 behave、cucumber-js、playwright,都認不得時回傳 None。"""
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
        counts = {name: int(n) for n, name in playwright}
        counts.setdefault("passed", 0)
        return "playwright", counts
    return None


def is_green(record: dict) -> bool:
    counts = record.get("counts")
    return bool(record["exit_code"] == 0 and counts and counts.get("passed", 0) > 0 and not any(counts.get(k, 0) for k in BAD))


def parse_endpoints(text: str) -> list[dict]:
    """讀 `## 端點` 表(和 check_regression.py 相同:到下一個 `#` 開頭的標題為止,`### 依賴矩陣` 不算進來;只收第一欄是 `E<數字>…`
    或以「跨端點」開頭的列):第一欄 Endpoint、第二欄資料夾、回歸欄的第一段反引號指令(以「無」開頭或沒有指令時是 None)。"""
    rows: list[dict] = []
    inside = False
    regression_index = 3
    for line in text.splitlines():
        if ENDPOINT_HEADING.match(line):
            inside = True
            continue
        if inside and line.startswith("#"):  # 下一個標題(含 `### 依賴矩陣`)就是表的結尾
            break
        if not inside or not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in CELL_SPLIT.split(line.strip().strip("|"))]
        if all(set(c) <= set("-: ") for c in cells):
            continue
        if cells[0] == "Endpoint":
            regression_index = next((i for i, c in enumerate(cells) if "回歸" in c), 3)
            continue
        if not ENDPOINT_ROW.match(cells[0]) or len(cells) <= regression_index:
            continue
        cell = cells[regression_index]
        codes = CODE.findall(cell)
        command = None if cell.startswith("無") or not codes else codes[0]
        rows.append({"endpoint": cells[0], "folder": cells[1].strip("`").rstrip("/"), "command": command})
    return rows


def endpoint_key(endpoint: str) -> str:
    """Endpoint 欄開頭的 E<序號>;沒有時(跨端點)用整格原文。"""
    match = ENDPOINT_ID.match(endpoint.strip())
    return match.group(1) if match else endpoint.strip()


def slug(text: str) -> str:
    return re.sub(r"[^\w.-]+", "_", text).strip("_")[:60]


def main() -> int:
    parser = Parser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dir", required=True, type=Path, help="這一段的證據資料夾(session 暫存區,不放在 worktree 裡)")
    parser.add_argument("--repo", required=True, type=Path, help="worktree 的根目錄;指令在這裡執行,tree 雜湊也算這裡的")
    parser.add_argument("--init", action="store_true", help="開一段:建立證據資料夾並寫 segment.json;phase 段要一起給 --lane、--phases、--model,"
                        "架構修正輪要一起給 --round、--tasks、--report(--model 可給)")
    parser.add_argument("--lane", help="--init 用:這一段的車道(例如 E2)")
    parser.add_argument("--phases", help="--init 用:這一段的 phase 序號,用逗號分開(例如 7,8,9)")
    parser.add_argument("--model", help="--init 用:委派這一段的 subagent 時帶的 model 參數(例如 sonnet)")
    parser.add_argument("--round", type=int, help="--init 用:開架構修正輪,這是第幾輪(例如 1);執行時可省略(取 segment.json 的),給了要和它相同")
    parser.add_argument("--tasks", type=Path, help="tasks.md 的路徑;--init --round 存進 segment.json,--run regression 從它的 `## 端點` 表取回歸指令")
    parser.add_argument("--report", type=Path, help="--init --round 用:列出架構修正項的驗收報告路徑(check_evidence.py 從它取點名的產品碼檔)")
    parser.add_argument("--endpoint", help="--run regression 用:只跑〈端點〉表 Endpoint 開頭是這個的那一列(例如 E2)")
    parser.add_argument("--scope-file", type=Path, help="plan_scope.py 的輸出存成的 JSON 檔(指令已經用 --rewrite 換成 worktree 的寫法)")
    parser.add_argument("--phase", type=int, help="這次執行屬於哪個 phase(序號)")
    parser.add_argument("--run", choices=RUNS, help="跑哪一組指令:runner、green_scope、affected 從 --scope-file 取,command 用 --command 給的,"
                        "regression 從 --tasks 的〈端點〉表回歸欄取")
    parser.add_argument("--label", choices=LABELS, help="這次執行的用途")
    parser.add_argument("--source", action="append", help="突變的來源變更,照 --scope-file 裡 affected 的 sources 原文;可重複給,兩個以上時要加 --site;"
                        "--run affected 時只跑以這些來源為來源的檔(取聯集)")
    parser.add_argument("--site", help="--source 給兩個以上時必給:這幾個來源的舊行為所在的那一處實作,寫成 <檔:函式>(例如 src/room.ts:closeRoom)")
    parser.add_argument("--shared-reason", help="--label mutation 用:這次的突變和另一個來源變更用的是同一個改法時,寫出兩個來源的實作為什麼是同一處")
    parser.add_argument("--command", help="--run command 用:要執行的那一條指令")
    parser.add_argument("--timeout", type=int, default=1800, help="每一條指令最多跑幾秒,預設 1800")
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    args = parser.parse_args()
    STATE["dir"] = args.dir
    (args.dir / "last.json").unlink(missing_ok=True)
    sources: list[str] = list(dict.fromkeys(args.source or []))

    repo = args.repo.resolve()
    if not repo.is_dir():
        fail(f"--repo 收到 {args.repo},不是資料夾;要給 worktree 的根目錄。")
    if args.init and args.round is not None:
        if not (args.tasks and args.report):
            fail("--init --round 要一起給 --tasks(tasks.md)與 --report(列出架構修正項的驗收報告)。")
        for path, what in ((args.tasks, "--tasks"), (args.report, "--report")):
            if not path.is_file():
                fail(f"{what} 收到 {path},找不到這個檔。")
        args.dir.mkdir(parents=True, exist_ok=True)
        target = args.dir / "segment.json"
        if target.exists():
            fail(f"{target} 已經存在;一輪用一個新的證據資料夾,不沿用別段或別輪的。")
        segment = {"kind": "round", "round": args.round, "tasks": str(args.tasks.resolve()), "report": str(args.report.resolve()),
                   "model": args.model, "worktree": str(repo), "base": git(repo, "rev-parse", "HEAD"),
                   "started": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        target.write_text(json.dumps(segment, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(segment, ensure_ascii=False, indent=2))
        finish(None)
        return 0
    if args.init:
        if not (args.lane and args.phases and args.model):
            fail("--init 要一起給 --lane、--phases 與 --model(委派時帶的 model 參數)。")
        try:
            numbers = [int(n) for n in args.phases.split(",")]
        except ValueError:
            fail(f"--phases 收到「{args.phases}」,要是用逗號分開的 phase 序號,例如 7,8,9。")
        args.dir.mkdir(parents=True, exist_ok=True)
        target = args.dir / "segment.json"
        if target.exists():
            fail(f"{target} 已經存在;一段用一個新的證據資料夾,不沿用別段的。")
        segment = {"kind": "segment", "lane": args.lane, "phases": numbers, "model": args.model, "worktree": str(repo),
                   "base": git(repo, "rev-parse", "HEAD"), "started": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        target.write_text(json.dumps(segment, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(segment, ensure_ascii=False, indent=2))
        finish(None)
        return 0

    if not (args.dir / "segment.json").is_file():
        fail(f"{args.dir} 裡沒有 segment.json;證據資料夾要先由主 agent 以 --init 開好,--dir 給同一個路徑。")
    segment = json.loads((args.dir / "segment.json").read_text(encoding="utf-8"))
    round_number = segment.get("round") if segment.get("kind") == "round" else None
    if round_number is not None:
        if not args.run or not args.label:
            fail("要給 --run 與 --label;開一輪時改用 --init --round。用 --help 看每個參數。")
        if args.phase is not None:
            fail(f"{args.dir} 是架構修正輪(round {round_number})的證據資料夾,不屬於任何 phase;不要給 --phase。")
        if args.round is not None and args.round != round_number:
            fail(f"--round 收到 {args.round},{args.dir}/segment.json 記的是 round {round_number};--dir 要給這一輪的證據資料夾。")
        if args.run not in ROUND_RUNS:
            fail(f"架構修正輪只能 --run {'、'.join(ROUND_RUNS)},收到 {args.run}。")
        if args.label not in ROUND_LABELS:
            fail(f"架構修正輪的 --label 只能是 {'、'.join(ROUND_LABELS)},收到 {args.label}。")
    elif args.phase is None or not args.run or not args.label:
        fail("要給 --phase、--run 與 --label;開一段時改用 --init。用 --help 看每個參數。")
    elif args.round is not None:
        fail(f"{args.dir} 是 phase 段的證據資料夾(segment.json 不是 kind round),不要給 --round;開一輪要用新的資料夾以 --init --round 開。")
    if args.label == "mutation" and not sources:
        fail("--label mutation 要給 --source(這次突變的來源變更,照 --scope-file 裡 affected 的 sources 原文)。")
    if len(sources) > 1 and not (args.site or "").strip():
        fail(f"--source 給了 {len(sources)} 個來源,要一起給 --site \"<檔:函式>\"(這幾個來源的舊行為所在的那一處實作);"
             "不是同一處時,每個來源分開執行、各用自己的改法。")

    jobs: list[tuple[str, str]] = []
    extra: dict[str, dict] = {}
    if args.run == "command":
        if not args.command:
            fail("--run command 要給 --command。")
        jobs.append(("command", args.command))
    elif args.run == "regression":
        tasks = args.tasks or (Path(segment["tasks"]) if segment.get("tasks") else None)
        if tasks is None or not tasks.is_file():
            fail(f"--run regression 要給 --tasks(tasks.md 的路徑),收到 {tasks}。")
        rows = [r for r in parse_endpoints(tasks.read_text(encoding="utf-8")) if r["command"]]
        if args.endpoint:
            wanted = args.endpoint.strip()
            rows = [r for r in rows if r["endpoint"] == wanted or endpoint_key(r["endpoint"]) == endpoint_key(wanted)]
            if not rows:
                fail(f"--endpoint 收到「{args.endpoint}」,{tasks} 的〈端點〉表沒有這個 Endpoint 有回歸指令的列。")
        if not rows:
            fail(f"{tasks} 的 `## 端點` 表沒有任何一列寫了回歸指令(回歸欄第一段反引號);--tasks 要給 tasks skill 產出的 tasks.md。")
        for r in rows:
            target = f"regression[{endpoint_key(r['endpoint'])}]"
            jobs.append((target, r["command"]))
            extra[target] = {"endpoint": r["endpoint"], "folder": r["folder"]}
    else:
        if not args.scope_file or not args.scope_file.is_file():
            fail(f"--run {args.run} 要給 --scope-file(plan_scope.py 的輸出存成的檔),收到 {args.scope_file}。")
        scope = json.loads(args.scope_file.read_text(encoding="utf-8"))
        phase = next((p for p in scope.get("phases", []) if p["number"] == args.phase), None)
        if phase is None:
            known = "、".join(str(p["number"]) for p in scope.get("phases", []))
            fail(f"--scope-file 裡沒有 Phase {args.phase};這份檔有的 phase:{known}。")
        if args.run == "runner":
            if not phase["runner"]:
                fail(f"Phase {args.phase} 沒有 Runner(整個檔被刪掉的 phase);改跑 --run green_scope。")
            jobs.append(("runner", phase["runner"]))
        elif args.run == "green_scope":
            commands = (phase.get("green_scope") or {}).get("commands") or []
            if not commands:
                fail(f"Phase {args.phase} 沒有此刻應綠範圍的指令;確認 --scope-file 是 plan_scope.py 對這份 tasks.md 的輸出。")
            jobs += [(f"green_scope[{i}]", c) for i, c in enumerate(commands)]
        else:
            entries = phase.get("affected") or []
            if sources:
                known = [s for e in entries for s in e["sources"]]
                for source in sources:
                    if source not in known:
                        fail(f"--source 收到「{source}」,Phase {args.phase} 的被波及檔沒有這個來源;有的來源:{';'.join(dict.fromkeys(known)) or '無'}。")
                entries = [e for e in entries if any(s in e["sources"] for s in sources)]
            for e in entries:
                if not e["command"]:
                    fail(f"被波及檔 `{e['feature_file']}` 在 --scope-file 裡沒有 command(〈端點〉表找不到它的資料夾 Runner),沒辦法只跑它。")
                jobs.append((f"affected:{e['feature_file']}", e["command"]))
            if not jobs:
                fail(f"Phase {args.phase} 沒有被波及檔,不需要 --run affected。")

    manifest = args.dir / "manifest.jsonl"
    seq = len(manifest.read_text(encoding="utf-8").splitlines()) if manifest.exists() else 0
    records = []
    for target, command in jobs:
        seq += 1
        tree, head = tree_of(repo), git(repo, "rev-parse", "HEAD")
        started = datetime.now(timezone.utc).isoformat(timespec="seconds")
        print(f"執行({target}): {command}", file=sys.stderr)
        clock = time.monotonic()
        try:
            done = subprocess.run(command, shell=True, cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace",
                                  timeout=args.timeout)
            output, exit_code = done.stdout + "\n" + done.stderr, done.returncode
        except subprocess.TimeoutExpired as error:
            output = f"{error.stdout or ''}\n{error.stderr or ''}\n超過 {args.timeout} 秒沒有結束"
            exit_code = None
        seconds = round(time.monotonic() - clock, 1)
        where = f"r{round_number}" if round_number is not None else f"p{args.phase}"
        log = f"{seq:03d}-{where}-{args.label}-{slug(target)}.log"
        (args.dir / log).write_text(output, encoding="utf-8")
        parsed = parse_counts(output)
        record = {"seq": seq, **({"round": round_number} if round_number is not None else {}), "phase": args.phase, "label": args.label, "target": target, "source": sources[0] if sources else None, "sources": sources,
                  "site": args.site, "shared_reason": args.shared_reason, "command": command,
                  "exit_code": exit_code, "seconds": seconds, "started": started, "tree": tree, "head": head,
                  "runner": parsed[0] if parsed else None, "counts": parsed[1] if parsed else None, "log": log, **extra.get(target, {})}
        with manifest.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        records.append(record)
        STATE["seqs"].append(seq)
        tail = "\n".join(ANSI.sub("", output).strip().splitlines()[-12:])
        print(f"--- {log} 最後 12 行 ---\n{tail}", file=sys.stderr)
    all_green = all(is_green(r) for r in records)
    print(json.dumps({"records": records, "all_green": all_green}, ensure_ascii=False, indent=2))
    finish(all_green)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError) as problem:  # 讀不到檔、JSON 壞掉、scope 缺欄位:照樣留下結束訊號
        fail(f"{type(problem).__name__}: {problem}")
