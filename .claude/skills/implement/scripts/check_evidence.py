# /// script
# requires-python = ">=3.10"
# dependencies = ["gherkin-official>=43.0.0,<44"]
# ///
"""核對 run_evidence.py 存下的證據,不重跑測試:一個 phase(或一輪架構修正)的 commit 是不是在全綠的那一份程式碼上、該有的執行與突變齊不齊。

核對一個 phase(--phase):
  全綠  🟢 的 commit(--green-commit)的 tree,要等於 label 是 green 的存檔裡,此刻應綠範圍每一條指令與每個被波及檔各自最後一次執行的 tree;
        那幾次都要結束碼 0,沒有 failed、skipped、undefined、pending;跑 phase Feature File 的指令與被波及檔,通過數要等於
        那些檔的 pickle 數 − `@人工`(官方 Gherkin parser,Scenario Outline 每個 Examples 列一個)
  突變  被波及檔每一個要做突變的來源變更(--scope-file 裡 affected 的 mutate;compatible 的不用),要有 label 是 mutation、帶那個來源的存檔,
        而且當時的 tree 和全綠那次不同;一個來源底下沒有任何檔變紅就不過,只有某個檔沒變紅的列在 unverified。
        還原不必重跑:commit 的 tree 等於全綠那次的 tree,就證明突變已經還原。
        一筆存檔帶多個來源(run_evidence.py 重複給 --source 並加 --site)時,那幾個來源各自算有了那個檔的突變證據,列在 shared_mutations
        並附 site;舊格式只有 source 的存檔照樣讀(當成只有那一個來源)。
        不同筆存檔、兩個來源的突變執行時的 tree 相同(同一個改法)時,較晚做的那個來源的存檔要有 shared_reason(run_evidence.py --shared-reason),
        沒有就不過;有理由的也列在 shared_mutations。理由與 site 成不成立由讀的人判斷
  重構  有 --refactor-commit 而且它的 tree 和 🟢 的不同時,label 是 refactor 的存檔要在它的 tree 上跑過此刻應綠範圍每一條,全綠,
        通過數和 🟢 那次一樣;沒有給、或 tree 相同(沒有重構),沿用 🟢 的結果
  移除  phase 有 🗑 時要給 --remove-commit,label 是 remove 的存檔要在它的 tree 上跑過此刻應綠範圍每一條,全綠
  紅燈  phase 有 🔴 時要有 label 是 red 的存檔;列在 red(計數與 log 路徑),是不是斷言不符由讀的人判斷
  改到的檔  每個 commit 改到的檔不能在 specs/truth/ 與 Plan 資料夾底下;changed_files 是這幾個 commit 改到的全部檔。
        🔴 任務描述以反引號寫到(點名)、卻沒被改到的檔分三類:
          untouched_control_only     這個 phase 的 🗑 與 🔴🟢 commit(--remove-commit、--green-commit)沒有改到任何檔(只放證據的空 commit)時,
                                     它點名的檔都列這裡
          untouched_changed_earlier  本分支先前的 commit 改過:分支起點(Plan 的 spec.md 檔頭 `**分支起點**`,和 check_truth_changes.py 同一個)
                                     之後、這個 phase 第一個 commit 之前的 commit 改過的檔
          untouched_red_files        其餘的;只有這一類要登記待決問題。spec.md 沒有分支起點時,沒辦法判斷先前改過,全部列這裡並寫進 notes
        這幾個 commit 改到、但這個 phase 任何任務(不只 🔴)描述都沒有以反引號寫到的檔(沒點名的檔),`specs/` 底下的除外,分兩類:
          unnamed_test_files     在這個 Endpoint 寫明的測試支援資料夾底下:--scope-file 的 endpoints 裡,Endpoint 和 phase 相同的那一列
                                 support_folders(tasks.md〈端點〉表的「測試支援資料夾」);可以改,列進回報,不影響 ok
          unnamed_product_files  其他的(產品碼);寫進 problems。不從 Runner 的 `cd <資料夾>` 推:`cd backend && pytest`、產品碼在
                                 backend/app/ 的專案,那樣推會把產品碼都當成測試支援檔。那一列沒有寫明 support_folders(寫「無」、
                                 舊 tasks.md 沒有這一欄、找不到那一列)時,沒點名的檔一律當產品碼,並寫進 notes
        任務描述寫的目錄(以 / 結尾,例如 🔵 的「範圍限 `public/`」)算點名了那個目錄底下的每個檔
  長指令  這個 phase 以 `--run command` 存下的執行裡,超過 120 秒的,或跑整個 features 資料夾的(指令以 `specs/truth/features` 或
        `specs/truth/features/<端點>` 結尾,沒有指到單一 .feature 或 Scenario),列在 warnings:seq、秒數、指令摘要、原因;不影響 ok
抽查(--spot):主 agent 以 `run_evidence.py --label spot --run green_scope` 重跑之後,比對每一條指令的計數和存檔裡最後被採用的那一次
        (refactor,沒有時 green,再沒有時 remove)完全相同;沒有加 --rebased 時 tree 也要相同
量測(--summary):每個 phase 的測試執行次數、秒數(依 label 分)、第一次到最後一次執行的間隔,以及 segment.json 記的車道與模型;
        warnings 列出每個 phase 和 --phase 同樣的長指令警告(多一個 phase 欄)。
        架構修正輪的證據資料夾(segment.json 的 kind 是 round)改成 rounds,每一輪一列:round、model、測試次數、秒數(含依 label 分)
        與間隔;warnings 多的是 round 欄。segment.json 沒有 kind 的舊檔當成 phase 段
核對一輪架構修正(--round N,跨 phase 的 bdd Refactor,不屬於任何 phase;segment.json 要是 run_evidence.py --init --round N 開的):
  端點  --tasks 的 `## 端點` 表每一列有回歸指令的(解析方式和 check_regression.py 相同),target 是 `regression[<Endpoint 開頭的 E<序號>>]`;
        寫「無」或沒有指令的列在 skipped。Scenario 數:`<--repo>/specs/truth/features/<資料夾>/` 底下全部 .feature 的 pickle 數
        (回歸指令不排除 @人工,所以是整個資料夾;和 check_regression.py 一樣,通過數等於 total − @人工 也算,那時 manual_excluded 列出那個端點)
  基準  label green 的 regression 記錄,tree 等於 --base-commit 的 tree,每個端點都有、全綠、通過數等於 Scenario 數;
        --base-commit 和 segment.json 的 base(開輪時的 HEAD)不同也不過
  重構後  tree_changed:--refactor-commit 的 tree 和 --base-commit 的是否不同(這一輪有沒有任何變化)。不同時要有 label refactor 的
        regression 記錄,tree 等於 --refactor-commit 的 tree,每個端點都有、全綠,通過數等於基準的,也等於 Scenario 數;
        相同時不要求 refactor 記錄(沿用基準),notes 寫明
  小步  label refactor-step 的 regression 記錄:有任何一筆時,每個端點的筆數要相同(每一小步都跑全部回歸,不加 --endpoint);
        某個端點比較少就寫進 problems。筆數列在 refactor_steps;一筆都沒有時不要求(一次改完直接 refactor)
  改到的檔  base..refactor 改到的檔(changed_files)不能有 `*.feature`、`dsl.md`、specs/truth/ 與 specs/plans/ 底下的檔,也不能有 runner 設定
        (只判檔名:behave.ini、cucumber.js、cucumber.cjs、cucumber.mjs、cucumber.yaml、cucumber.yml、cucumber.json、playwright*.config.*、
        pytest.ini;setup.cfg 的 behave 段不判),這些寫進 problems
  點名  驗收報告(segment.json 的 report)裡沒有以反引號寫到的改到的檔(含 Step Definition;寫到目錄、以 / 結尾的,算點名了它底下的每個檔;
        `檔:行` 或 `檔:函式` 也算點名那個檔),列在 unnamed_product_files,不算不過(拆委派殼、改 import 一定會動到呼叫方)
  ok = problems 為空
抽查一輪(--spot-round N):label spot 的 regression 記錄,每個端點和最後採用的那一次(refactor,沒有時 green)比對,
        計數與結束碼完全相同、tree 也相同(rebase 過加 --rebased 才不比 tree)
結果以 JSON 寫到 stdout。核對或抽查通過時 exit code 是 0,有不過的是 1,參數、檔案或 git 有問題時是 2。
"""

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime
from fnmatch import fnmatch
from pathlib import Path, PurePosixPath

from gherkin.parser import Parser
from gherkin.pickles.compiler import Compiler

BAD = ("failed", "skipped", "undefined", "pending", "untested", "flaky", "did not run", "interrupted", "errored", "error")
MANUAL = "@人工"
BASE = re.compile(r"^\*\*分支起點\*\*:`([0-9a-f]{7,40})`\s*$")
ENDPOINT_ID = re.compile(r"^(E\d+)\b")
WHOLE_FOLDER = re.compile(r"""(?:^|[\s/"'])specs/truth/features(?:/[^/\s"']+)?/?["']?$""")
CODE = re.compile(r"`([^`]+)`")
ENDPOINT_HEADING = re.compile(r"^## 端點\s*$")
ENDPOINT_ROW = re.compile(r"^(?:E\d+|跨端點)")
CELL_SPLIT = re.compile(r"(?<!\\)\|")
RUNNER_CONFIGS = ("behave.ini", "cucumber.js", "cucumber.cjs", "cucumber.mjs", "cucumber.yaml", "cucumber.yml", "cucumber.json",
                  "playwright*.config.*", "pytest.ini")
LONG_SECONDS = 120
COMMAND_CHARS = 160


def fail(message: str) -> None:
    print(f"錯誤: {message}", file=sys.stderr)
    sys.exit(2)


def git(repo: Path, *args: str) -> str:
    done = subprocess.run(["git", "-c", "core.quotepath=off", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8")
    if done.returncode != 0:
        fail(f"`git {' '.join(args)}` 在 {repo} 失敗:{done.stderr.strip()}。--repo 要給有這些 commit 的 worktree 或專案根目錄。")
    return done.stdout.strip()


def load_json(path: Path, what: str) -> dict:
    if not path.is_file():
        fail(f"找不到 {path}。{what}")
    return json.loads(path.read_text(encoding="utf-8"))


def load_manifest(directory: Path) -> list[dict]:
    path = directory / "manifest.jsonl"
    if not path.is_file():
        fail(f"{directory} 裡沒有 manifest.jsonl;--dir 要給 run_evidence.py 用的那個證據資料夾。")
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def expected_of(feature_files: list[str], repo: Path, plan: Path) -> int | None:
    """這幾個 Feature File 扣掉 @人工 的 pickle 數;有檔找不到時回傳 None(不比對通過數)。"""
    total = 0
    for name in feature_files:
        path = next((base / name for base in (repo / "specs" / "truth", repo, plan) if (base / name).is_file()), None)
        if path is None:
            return None
        document = Parser().parse(path.read_text(encoding="utf-8"))
        pickles = Compiler().compile({**document, "uri": name})
        total += sum(1 for pk in pickles if MANUAL not in {t["name"] for t in pk["tags"]})
    return total


def sources_of(record: dict) -> list[str]:
    """一筆存檔的來源:新格式讀 sources,舊格式只有 source 時當成只有它一個。"""
    if record.get("sources"):
        return list(record["sources"])
    return [record["source"]] if record.get("source") else []


def branch_base(plan: Path) -> str | None:
    """分支起點:Plan 的 spec.md 檔頭 `**分支起點**:`<sha>``(check_truth_changes.py 用的同一個);沒有時回傳 None。"""
    spec = plan / "spec.md"
    if not spec.is_file():
        return None
    return next((m.group(1) for line in spec.read_text(encoding="utf-8").splitlines() if (m := BASE.match(line.strip()))), None)


def support_folders(scope: dict, phase: dict) -> list[str] | None:
    """這個 phase 的 Endpoint 寫明的測試支援資料夾:段檔 endpoints 裡 Endpoint 相同(全文相同,或開頭的 `E<序號>` 相同)那一列的
    support_folders,每個以 / 結尾;找不到那一列,或那一列沒有寫明(空的、沒有這個欄位)時回傳 None。"""
    name = (phase.get("endpoint") or "").strip()
    key = ENDPOINT_ID.match(name)
    for row in scope.get("endpoints") or []:
        other = (row.get("endpoint") or "").strip()
        other_key = ENDPOINT_ID.match(other)
        if name and (other == name or (key and other_key and key.group(1) == other_key.group(1))):
            folders = [f.strip().removeprefix("./").rstrip("/") + "/" for f in row.get("support_folders") or []]
            folders = [f for f in folders if f.strip("/") not in ("", ".")]
            return folders or None
    return None


def long_runs(records: list[dict]) -> list[dict]:
    """`--run command` 存下的執行(target 是 command)裡,超過 120 秒或跑整個 features 資料夾的,每筆寫 seq、秒數、指令摘要與原因。"""
    found = []
    for r in records:
        if r.get("target") != "command":
            continue
        command = (r.get("command") or "").strip()
        reasons = []
        if (r.get("seconds") or 0) > LONG_SECONDS:
            reasons.append(f"超過 {LONG_SECONDS} 秒")
        if WHOLE_FOLDER.search(command):
            reasons.append("跑整個 features 資料夾,沒有指到單一 .feature 或 Scenario")
        if reasons:
            brief = command if len(command) <= COMMAND_CHARS else command[:COMMAND_CHARS - 1] + "…"
            found.append({"seq": r["seq"], "seconds": r["seconds"], "command": brief, "reason": ";".join(reasons), "log": r["log"]})
    return found


def green(record: dict) -> bool:
    counts = record.get("counts")
    return bool(record["exit_code"] == 0 and counts and counts.get("passed", 0) > 0 and not any(counts.get(k, 0) for k in BAD))


def describe(record: dict) -> str:
    return f"{record['log']}(結束碼 {record['exit_code']},計數 {json.dumps(record.get('counts'), ensure_ascii=False)})"


def final_set(records: list[dict], label: str, targets: list[tuple[str, int | None]], commit: str, repo: Path, problems: list[str]) -> dict[str, dict]:
    """每個對象取 label 相同、tree 等於 commit 的 tree 的最後一次執行;缺的、不綠的、通過數不符的寫進 problems。"""
    tree = git(repo, "rev-parse", f"{commit}^{{tree}}")
    picked: dict[str, dict] = {}
    for target, expected in targets:
        mine = [r for r in records if r["label"] == label and r["target"] == target]
        match = [r for r in mine if r["tree"] == tree]
        if not match:
            if mine:
                diff = git(repo, "diff-tree", "-r", "--name-only", mine[-1]["tree"], tree).splitlines()
                problems.append(f"{label} 的 {target}:最後一次執行({mine[-1]['log']})不是在 commit {commit[:8]} 的那一份程式碼上跑的,"
                                f"兩邊不同的檔:{'、'.join(diff[:8]) or '無'};在 commit 的內容上重跑,或把沒 commit 的檔處理掉")
            else:
                problems.append(f"{label} 的 {target}:沒有存檔;以 run_evidence.py --label {label} 執行")
            continue
        record = match[-1]
        picked[target] = record
        if not green(record):
            problems.append(f"{label} 的 {target}:不是全綠,{describe(record)}")
        elif expected is not None and record["counts"].get("passed") != expected:
            problems.append(f"{label} 的 {target}:通過 {record['counts'].get('passed')} 個 Scenario,預期 {expected} 個(pickle 數 − @人工),{record['log']}")
    return picked


def check_phase(args: argparse.Namespace) -> int:
    repo, plan = args.repo.resolve(), args.plan.resolve()
    scope = load_json(args.scope_file, "--scope-file 要給 plan_scope.py 的輸出存成的檔。")
    phase = next((p for p in scope.get("phases", []) if p["number"] == args.phase), None)
    if phase is None:
        fail(f"--scope-file 裡沒有 Phase {args.phase}。")
    records = [r for r in load_manifest(args.dir) if r.get("phase") == args.phase]
    steps = {t["step"] for t in phase["tasks"]}
    problems: list[str] = []
    notes: list[str] = []
    unverified: list[str] = []
    scope_part = phase.get("green_scope") or {}
    commands = scope_part.get("commands") or []
    files = scope_part.get("command_files") or [None] * len(commands)
    scope_targets = [(f"green_scope[{i}]", expected_of(f, repo, plan) if f else None) for i, f in enumerate(files)]
    affected = phase.get("affected") or []
    affected_targets = [(f"affected:{e['feature_file']}", expected_of([e["feature_file"]], repo, plan)) for e in affected]
    commits = [c for c in (args.remove_commit, args.green_commit, args.refactor_commit) if c]
    result: dict = {"phase": args.phase}

    if "remove" in steps:
        if not args.remove_commit:
            problems.append("這個 phase 有 🗑 移除任務,要給 --remove-commit")
        else:
            result["remove"] = {t: r["log"] for t, r in final_set(records, "remove", scope_targets, args.remove_commit, repo, problems).items()}
    if "green" in steps:
        if not args.green_commit:
            fail("這個 phase 有 🟢 任務,要給 --green-commit(🔴🟢 那一筆 commit)。")
        picked = final_set(records, "green", scope_targets + affected_targets, args.green_commit, repo, problems)
        result["green"] = {t: {"log": r["log"], "counts": r["counts"]} for t, r in picked.items()}
        green_tree = git(repo, "rev-parse", f"{args.green_commit}^{{tree}}")
        seen: dict[str, dict] = {}
        shared: list[dict] = []
        listed: set[int] = set()
        for source in dict.fromkeys(s for e in affected for s in e.get("mutate", e["sources"])):
            reds = 0
            for e in affected:
                if source not in e.get("mutate", e["sources"]):
                    continue
                target = f"affected:{e['feature_file']}"
                mine = [r for r in records if r["label"] == "mutation" and source in sources_of(r) and r["target"] == target]
                if not mine:
                    problems.append(f"突變 {source}:`{e['feature_file']}` 沒有存檔;以 run_evidence.py --label mutation --run affected --source 執行")
                    continue
                record = mine[-1]
                together = sources_of(record)
                if len(together) > 1 and record["seq"] not in listed:
                    listed.add(record["seq"])
                    shared.append({"sources": together, "site": record.get("site"), "log": record["log"]})
                first = seen.setdefault(record["tree"], record)
                if source not in sources_of(first):
                    reason = (record.get("shared_reason") or "").strip()
                    first_sources = "、".join(sources_of(first))
                    if reason:
                        shared.append({"source": source, "same_as": first_sources, "reason": reason, "site": record.get("site"), "log": record["log"]})
                    else:
                        problems.append(f"突變 {source}:{record['log']} 和來源 {first_sources} 的 {first['log']} 是同一個改法(執行時的程式碼相同),"
                                        "同一個突變不能當成兩個來源的證據;換一個只改回這個來源的改法,兩個來源的實作確實是同一處時,"
                                        "以一次執行重複給 --source 並加 --site,或以 --shared-reason 寫出理由重跑")
                if record["tree"] == green_tree:
                    problems.append(f"突變 {source}:{record['log']} 執行時的程式碼和全綠那次相同,實作沒有真的改回舊行為")
                elif (record.get("counts") or {}).get("failed", 0) > 0:
                    reds += 1
                else:
                    unverified.append(f"`{e['feature_file']}`:來源 {source} 的突變下沒有變紅,對齊新定義沒有被證明({describe(record)})")
            if reds == 0:
                problems.append(f"突變 {source}:以它為來源的被波及檔沒有一個變紅,照新定義改的 Step Definition 沒有一個抓得到舊行為")
        result["shared_mutations"] = shared
        skipped = [s for e in affected for s in e.get("compatible", [])]
        if skipped:
            notes.append("相容擴充、不做突變的來源:" + ";".join(dict.fromkeys(skipped)))
        if "refactor" in steps:
            if args.refactor_commit and git(repo, "rev-parse", f"{args.refactor_commit}^{{tree}}") != green_tree:
                after = final_set(records, "refactor", scope_targets, args.refactor_commit, repo, problems)
                result["refactor"] = {t: {"log": r["log"], "counts": r["counts"]} for t, r in after.items()}
                for target, record in after.items():
                    before = picked.get(target)
                    if before and green(record) and green(before) and record["counts"].get("passed") != before["counts"].get("passed"):
                        problems.append(f"refactor 的 {target}:重構後通過 {record['counts'].get('passed')} 個,重構前 {before['counts'].get('passed')} 個,要一樣多")
            else:
                notes.append("沒有重構(沒有 --refactor-commit,或它的 tree 和 🟢 的相同),🔵 沿用 🟢 最後一次全綠的結果")
    red = [{"target": r["target"], "command": r["command"], "counts": r["counts"], "exit_code": r["exit_code"], "log": str(args.dir / r["log"])}
           for r in records if r["label"] == "red"]
    if "red" in steps and not red:
        problems.append("這個 phase 有 🔴 任務,卻沒有 label 是 red 的存檔")
    result["red"] = red

    changed: list[str] = []
    plan_prefix = plan.relative_to(repo).as_posix() + "/" if repo in plan.parents else None
    for commit in commits:
        for name in git(repo, "diff", "--name-only", f"{commit}^", commit).splitlines():
            if name not in changed:
                changed.append(name)
            if name.startswith("specs/truth/") or (plan_prefix and name.startswith(plan_prefix)):
                problems.append(f"commit {commit[:8]} 改到規格檔 `{name}`;phase 的 commit 不能改 specs/truth/ 與 Plan 資料夾底下的檔")
    named = [f for t in phase["tasks"] if t["step"] == "red" for f in t["files"]]
    untouched = [f for f in dict.fromkeys(named) if f not in changed]
    control_only: list[str] = []
    changed_earlier: list[str] = []
    red_files: list[str] = []
    phase_commits = [c for c in (args.remove_commit, args.green_commit) if c]
    if untouched and phase_commits and not any(git(repo, "diff", "--name-only", f"{c}^", c) for c in phase_commits):
        control_only = untouched
    elif untouched and commits:
        base = branch_base(plan)
        if base is None:
            notes.append("Plan 的 spec.md 沒有 `**分支起點**`,沒辦法判斷點名的檔是不是本分支先前改過,沒改到的都列在 untouched_red_files")
            red_files = untouched
        else:
            earlier = set(git(repo, "log", "--format=", "--name-only", f"{base}..{commits[0]}^").splitlines())
            changed_earlier = [f for f in untouched if f in earlier]
            red_files = [f for f in untouched if f not in earlier]
    else:
        red_files = untouched
    named_files = {f for t in phase["tasks"] for f in t.get("files", [])}
    named_dirs = [d for t in phase["tasks"] for d in t.get("scopes", [])]
    unnamed = [f for f in changed if not f.startswith("specs/") and f not in named_files and not any(f.startswith(d) for d in named_dirs)]
    folders = support_folders(scope, phase)
    if unnamed and folders is None:
        notes.append(f"段檔的 endpoints 沒有寫明 Endpoint「{phase.get('endpoint')}」的 support_folders(tasks.md〈端點〉表的「測試支援資料夾」),"
                     "預設沒有測試支援資料夾:沒點名的檔一律當產品碼,都列在 unnamed_product_files")
    unnamed_test = [f for f in unnamed if folders and any(f.startswith(d) for d in folders)]
    unnamed_product = [f for f in unnamed if f not in unnamed_test]
    for name in unnamed_product:
        problems.append(f"改到沒點名的產品碼 `{name}`:這個 phase 沒有任務描述寫到它;還原它,停下要改它的任務,"
                        "登記待決問題(提出的步驟 implement T<編號>)")
    warnings = long_runs(records)
    result.update({"ok": not problems, "problems": problems, "unverified": unverified, "notes": notes, "warnings": warnings, "changed_files": changed,
                   "untouched_red_files": red_files, "untouched_changed_earlier": changed_earlier, "untouched_control_only": control_only,
                   "unnamed_test_files": unnamed_test, "unnamed_product_files": unnamed_product})
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not problems else 1


def spot(args: argparse.Namespace) -> int:
    records = [r for r in load_manifest(args.dir) if r.get("phase") == args.spot]
    targets = list(dict.fromkeys(r["target"] for r in records if r["label"] == "spot"))
    if not targets:
        fail(f"Phase {args.spot} 沒有 label 是 spot 的存檔;先以 run_evidence.py --phase {args.spot} --run green_scope --label spot 重跑。")
    problems, rows = [], []
    stored_targets = {r["target"] for r in records if r["label"] in ("refactor", "green", "remove") and r["target"].startswith("green_scope[")}
    for target in sorted(stored_targets | set(targets)):
        mine = [r for r in records if r["label"] == "spot" and r["target"] == target]
        stored = next((s[-1] for label in ("refactor", "green", "remove")
                       if (s := [r for r in records if r["label"] == label and r["target"] == target])), None)
        if not mine or stored is None:
            problems.append(f"{target}:{'抽查沒有跑這一條' if not mine else '存檔裡沒有可以比對的執行'}")
            continue
        again = mine[-1]
        rows.append({"target": target, "stored": {"log": stored["log"], "counts": stored["counts"], "seconds": stored["seconds"]},
                     "spot": {"log": again["log"], "counts": again["counts"], "seconds": again["seconds"]}})
        if again["counts"] != stored["counts"] or again["exit_code"] != stored["exit_code"]:
            problems.append(f"{target}:抽查的計數 {json.dumps(again['counts'], ensure_ascii=False)}(結束碼 {again['exit_code']})和存檔 {stored['log']} 的 "
                            f"{json.dumps(stored['counts'], ensure_ascii=False)}(結束碼 {stored['exit_code']})不一致")
        elif not args.rebased and again["tree"] != stored["tree"]:
            problems.append(f"{target}:抽查時的程式碼和存檔那次不同(沒有 rebase 時應該相同);確認在這一段最後一個 commit 的內容上重跑,rebase 過就加 --rebased")
    print(json.dumps({"phase": args.spot, "ok": not problems, "problems": problems, "compared": rows}, ensure_ascii=False, indent=2))
    return 0 if not problems else 1


def summary(args: argparse.Namespace) -> int:
    records = load_manifest(args.dir)
    segment = load_json(args.dir / "segment.json", "證據資料夾要先以 run_evidence.py --init 開好。")
    if segment.get("kind") == "round":
        return summary_round(records, segment)
    phases = []
    warnings: list[dict] = []
    for number in sorted({r["phase"] for r in records}):
        mine = [r for r in records if r["phase"] == number]
        by_label: dict[str, dict] = {}
        for r in mine:
            entry = by_label.setdefault(r["label"], {"runs": 0, "seconds": 0.0})
            entry["runs"] += 1
            entry["seconds"] = round(entry["seconds"] + r["seconds"], 1)
        own = [r for r in mine if r["label"] != "spot"]
        span = None
        if own:
            first, last = datetime.fromisoformat(own[0]["started"]), datetime.fromisoformat(own[-1]["started"])
            span = round((last - first).total_seconds() + own[-1]["seconds"], 1)
        phases.append({"phase": number, "runs": len(own), "test_seconds": round(sum(r["seconds"] for r in own), 1),
                       "span_seconds": span, "by_label": by_label})
        warnings.extend({"phase": number, **w} for w in long_runs(mine))
    result = {"lane": segment["lane"], "segment_phases": segment["phases"], "model": segment["model"], "started": segment["started"],
              "phases": phases, "warnings": warnings,
              "total": {"runs": sum(p["runs"] for p in phases), "test_seconds": round(sum(p["test_seconds"] for p in phases), 1),
                        "spot_seconds": round(sum(r["seconds"] for r in records if r["label"] == "spot"), 1)}}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def measure(mine: list[dict]) -> dict:
    """一組記錄的量測:runs(抽查不算)、test_seconds、span_seconds(第一次到最後一次執行的間隔)與 by_label。"""
    by_label: dict[str, dict] = {}
    for r in mine:
        entry = by_label.setdefault(r["label"], {"runs": 0, "seconds": 0.0})
        entry["runs"] += 1
        entry["seconds"] = round(entry["seconds"] + r["seconds"], 1)
    own = [r for r in mine if r["label"] != "spot"]
    span = None
    if own:
        first, last = datetime.fromisoformat(own[0]["started"]), datetime.fromisoformat(own[-1]["started"])
        span = round((last - first).total_seconds() + own[-1]["seconds"], 1)
    return {"runs": len(own), "test_seconds": round(sum(r["seconds"] for r in own), 1), "span_seconds": span, "by_label": by_label}


def summary_round(records: list[dict], segment: dict) -> int:
    """架構修正輪的量測:每一輪一列(round、model、測試次數、秒數)。"""
    rounds = []
    warnings: list[dict] = []
    numbers = sorted({r["round"] for r in records if r.get("round") is not None} | {segment["round"]})
    for number in numbers:
        mine = [r for r in records if r.get("round") == number]
        rounds.append({"round": number, "model": segment.get("model"), **measure(mine)})
        warnings.extend({"round": number, **w} for w in long_runs(mine))
    result = {"kind": "round", "round": segment["round"], "model": segment.get("model"), "started": segment["started"],
              "report": segment.get("report"), "rounds": rounds, "warnings": warnings,
              "total": {"runs": sum(r["runs"] for r in rounds), "test_seconds": round(sum(r["test_seconds"] for r in rounds), 1),
                        "spot_seconds": round(sum(r["seconds"] for r in records if r["label"] == "spot"), 1)}}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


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
    """Endpoint 欄開頭的 E<序號>;沒有時(跨端點)用整格原文(和 run_evidence.py 的 target 相同)。"""
    match = ENDPOINT_ID.match(endpoint.strip())
    return match.group(1) if match else endpoint.strip()


def count_pickles(folder: Path) -> tuple[int, int]:
    """資料夾底下全部 .feature 的 (pickle 數, 其中帶 @人工 的數);Scenario Outline 每個 Examples 列一個。"""
    total = manual = 0
    for path in sorted(folder.rglob("*.feature")):
        try:
            document = Parser().parse(path.read_text(encoding="utf-8"))
        except Exception as error:  # gherkin 的語法錯誤有好幾種類別,一律回報檔名與原因
            fail(f"{path} 不是合法的 Gherkin:{error}。")
        for pickle in Compiler().compile({**document, "uri": str(path)}):
            total += 1
            manual += any(t["name"] == MANUAL for t in pickle["tags"])
    return total, manual


def forbidden_reason(name: str) -> str | None:
    """架構修正輪不能改的檔:回傳原因;可以改時回傳 None。"""
    base = PurePosixPath(name).name
    if name.startswith("specs/truth/") or name.startswith("specs/plans/"):
        return "specs/truth/ 與 specs/plans/ 底下的規格檔"
    if base.endswith(".feature"):
        return "Feature File"
    if base == "dsl.md":
        return "dsl.md"
    if any(fnmatch(base, pattern) for pattern in RUNNER_CONFIGS):
        return "runner 設定"
    return None


def named_in(name: str, codes: list[str]) -> bool:
    """name 是否被報告的某段反引號點名:全文相同、`檔:行`/`檔:函式`/`檔#…` 指到它,或是以 / 結尾的目錄包含它。"""
    for code in codes:
        code = code.strip().removeprefix("./")
        if not code:
            continue
        if code == name or code.startswith(name + ":") or code.startswith(name + "#"):
            return True
        if code.endswith("/") and code.strip("/") and name.startswith(code):
            return True
    return False


def check_passed(label: str, target: str, record: dict, total: int, manual: int, problems: list[str], excluded: set[str]) -> None:
    passed = record["counts"].get("passed")
    if passed == total:
        return
    if manual and passed == total - manual:
        excluded.add(target)
        return
    problems.append(f"{label} 的 {target}:通過 {passed} 個 Scenario,那個端點資料夾有 {total} 個(其中 @人工 {manual} 個),{record['log']}")


def check_round(args: argparse.Namespace) -> int:
    repo = args.repo.resolve()
    segment = load_json(args.dir / "segment.json", "證據資料夾要先以 run_evidence.py --init --round 開好。")
    if segment.get("kind") != "round" or segment.get("round") != args.round:
        fail(f"{args.dir}/segment.json 不是 round {args.round} 的證據資料夾(kind {segment.get('kind', 'segment')}、round {segment.get('round')});"
             "--dir 要給 run_evidence.py --init --round 開的那一個。")
    if not args.tasks.is_file():
        fail(f"--tasks 收到 {args.tasks},找不到這個檔。")
    report = Path(segment.get("report") or "")
    if not report.is_file():
        fail(f"segment.json 記的驗收報告 {report} 找不到;它是 run_evidence.py --init --round --report 給的檔。")
    records = [r for r in load_manifest(args.dir) if r.get("round") == args.round]
    problems: list[str] = []
    notes: list[str] = []
    excluded: set[str] = set()
    truth = repo / "specs" / "truth" / "features"
    targets: list[tuple[str, int, int]] = []
    skipped: list[dict] = []
    for row in parse_endpoints(args.tasks.read_text(encoding="utf-8")):
        if row["command"] is None:
            skipped.append({"endpoint": row["endpoint"], "folder": row["folder"], "reason": "〈端點〉表的回歸欄寫「無」或沒有指令"})
            continue
        folder = truth / row["folder"]
        if not folder.is_dir():
            fail(f"〈端點〉表的 {row['endpoint']} 寫資料夾 `{row['folder']}/`,但 {folder} 不存在。--repo 要給專案根目錄或 worktree。")
        total, manual = count_pickles(folder)
        targets.append((f"regression[{endpoint_key(row['endpoint'])}]", total, manual))
    if not targets:
        fail(f"{args.tasks} 的 `## 端點` 表沒有任何一列寫了回歸指令;--tasks 要給 tasks skill 產出的 tasks.md。")
    base_full = git(repo, "rev-parse", f"{args.base_commit}^{{commit}}")
    if segment.get("base") and segment["base"] != base_full:
        problems.append(f"--base-commit {args.base_commit[:8]} 不是開輪時的 HEAD(segment.json 的 base {segment['base'][:8]});基準要在起點 commit 上跑")

    before = final_set(records, "green", [(t, None) for t, _, _ in targets], args.base_commit, repo, problems)
    for target, total, manual in targets:
        if target in before and green(before[target]):
            check_passed("green", target, before[target], total, manual, problems, excluded)
    result: dict = {"round": args.round, "base_commit": base_full, "refactor_commit": git(repo, "rev-parse", f"{args.refactor_commit}^{{commit}}"),
                    "green": {t: {"log": r["log"], "counts": r["counts"]} for t, r in before.items()}}
    base_tree = git(repo, "rev-parse", f"{args.base_commit}^{{tree}}")
    tree_changed = git(repo, "rev-parse", f"{args.refactor_commit}^{{tree}}") != base_tree
    if tree_changed:
        after = final_set(records, "refactor", [(t, None) for t, _, _ in targets], args.refactor_commit, repo, problems)
        result["refactor"] = {t: {"log": r["log"], "counts": r["counts"]} for t, r in after.items()}
        for target, total, manual in targets:
            record = after.get(target)
            if record is None or not green(record):
                continue
            check_passed("refactor", target, record, total, manual, problems, excluded)
            old = before.get(target)
            if old and green(old) and record["counts"].get("passed") != old["counts"].get("passed"):
                problems.append(f"refactor 的 {target}:重構後通過 {record['counts'].get('passed')} 個,基準 {old['counts'].get('passed')} 個,要一樣多")
    else:
        notes.append("refactor-commit 的 tree 和 base-commit 的相同,這一輪沒有任何變化;不要求 refactor 的記錄,沿用基準(green)的結果")

    steps = {t: sum(1 for r in records if r["label"] == "refactor-step" and r["target"] == t) for t, _, _ in targets}
    result["refactor_steps"] = steps
    if any(steps.values()) and len(set(steps.values())) > 1:
        counts = "、".join(f"{t} {n} 次" for t, n in steps.items())
        problems.append(f"refactor-step 只跑了部分端點的回歸:{counts};每一小步都要跑〈端點〉表的全部回歸,不加 --endpoint")

    changed = [n for n in git(repo, "diff", "--name-only", args.base_commit, args.refactor_commit).splitlines() if n]
    for name in changed:
        reason = forbidden_reason(name)
        if reason:
            problems.append(f"改到 `{name}`({reason});架構修正輪只在綠燈下改產品碼與 Step Definition,不能改規格、Feature File、dsl.md 與 runner 設定")
    codes = CODE.findall(report.read_text(encoding="utf-8"))
    unnamed = [n for n in changed if not forbidden_reason(n) and not named_in(n, codes)]
    if unnamed:
        notes.append("unnamed_product_files 是驗收報告沒有以反引號寫到、這一輪卻改到的檔;拆委派殼、改 import 會動到呼叫方,只列出、不算不過")
    result.update({"tree_changed": tree_changed, "ok": not problems, "problems": problems, "notes": notes, "warnings": long_runs(records),
                   "changed_files": changed, "unnamed_product_files": unnamed, "manual_excluded": sorted(excluded), "skipped": skipped})
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not problems else 1


def spot_round(args: argparse.Namespace) -> int:
    records = [r for r in load_manifest(args.dir) if r.get("round") == args.spot_round]
    regression = [r for r in records if r["target"].startswith("regression[")]
    targets = list(dict.fromkeys(r["target"] for r in regression if r["label"] == "spot"))
    if not targets:
        fail(f"round {args.spot_round} 沒有 label 是 spot 的 regression 存檔;先以 run_evidence.py --run regression --label spot 重跑。")
    problems, rows = [], []
    stored_targets = {r["target"] for r in regression if r["label"] in ("refactor", "green")}
    for target in sorted(stored_targets | set(targets)):
        mine = [r for r in regression if r["label"] == "spot" and r["target"] == target]
        stored = next((s[-1] for label in ("refactor", "green") if (s := [r for r in regression if r["label"] == label and r["target"] == target])), None)
        if not mine or stored is None:
            problems.append(f"{target}:{'抽查沒有跑這一條' if not mine else '存檔裡沒有可以比對的執行'}")
            continue
        again = mine[-1]
        rows.append({"target": target, "stored": {"log": stored["log"], "label": stored["label"], "counts": stored["counts"], "seconds": stored["seconds"]},
                     "spot": {"log": again["log"], "counts": again["counts"], "seconds": again["seconds"]}})
        if again["counts"] != stored["counts"] or again["exit_code"] != stored["exit_code"]:
            problems.append(f"{target}:抽查的計數 {json.dumps(again['counts'], ensure_ascii=False)}(結束碼 {again['exit_code']})和存檔 {stored['log']} 的 "
                            f"{json.dumps(stored['counts'], ensure_ascii=False)}(結束碼 {stored['exit_code']})不一致")
        elif not args.rebased and again["tree"] != stored["tree"]:
            problems.append(f"{target}:抽查時的程式碼和存檔那次不同;確認在這一輪的 commit 的內容上重跑,rebase 過就加 --rebased")
    print(json.dumps({"round": args.spot_round, "ok": not problems, "problems": problems, "compared": rows}, ensure_ascii=False, indent=2))
    return 0 if not problems else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dir", required=True, type=Path, help="這一段的證據資料夾(run_evidence.py 的 --dir)")
    parser.add_argument("--phase", type=int, help="要核對的 phase 序號")
    parser.add_argument("--spot", type=int, metavar="PHASE", help="比對這個 phase 的抽查(label 是 spot)與存檔的計數")
    parser.add_argument("--round", type=int, help="要核對的架構修正輪(run_evidence.py --init --round 開的那一輪)")
    parser.add_argument("--spot-round", type=int, metavar="ROUND", help="比對這一輪的抽查(label 是 spot 的 regression)與最後採用的那一次的計數與 tree")
    parser.add_argument("--rebased", action="store_true", help="--spot、--spot-round 用:抽查是在 rebase 之後跑的,不要求 tree 和存檔相同")
    parser.add_argument("--summary", action="store_true", help="印出這一段每個 phase 的測試次數、秒數與模型")
    parser.add_argument("--scope-file", type=Path, help="--phase 用:plan_scope.py 的輸出存成的檔(和 run_evidence.py 用的同一份)")
    parser.add_argument("--repo", type=Path, help="--phase、--round 用:有這些 commit 的 worktree 或專案根目錄")
    parser.add_argument("--plan", type=Path, help="--phase 用:Plan 資料夾的路徑(--repo 底下的那一個)")
    parser.add_argument("--green-commit", help="--phase 用:這個 phase 🔴🟢 那一筆 commit")
    parser.add_argument("--refactor-commit", help="--phase 用:這個 phase 🔵 那一筆 commit,沒有重構就不給;--round 用:這一輪的那一筆 commit(必給)")
    parser.add_argument("--base-commit", help="--round 用:開輪時的 HEAD(run_evidence.py --init --round 記在 segment.json 的 base)")
    parser.add_argument("--tasks", type=Path, help="--round 用:tasks.md 的路徑,從 `## 端點` 表取每個端點的回歸指令與資料夾")
    parser.add_argument("--remove-commit", help="--phase 用:這個 phase 🗑 那一筆 commit;phase 有 🗑 移除任務時要給")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    chosen = [args.phase is not None, args.spot is not None, args.summary, args.round is not None, args.spot_round is not None]
    if sum(chosen) != 1:
        fail("--phase、--spot、--summary、--round、--spot-round 要給剛好一個。")
    if args.summary:
        return summary(args)
    if args.spot is not None:
        return spot(args)
    if args.spot_round is not None:
        return spot_round(args)
    if args.round is not None:
        if not (args.base_commit and args.refactor_commit and args.tasks and args.repo):
            fail("--round 要一起給 --base-commit、--refactor-commit、--tasks 與 --repo。")
        return check_round(args)
    if not (args.scope_file and args.repo and args.plan):
        fail("--phase 要一起給 --scope-file、--repo 與 --plan。")
    return check_phase(args)


if __name__ == "__main__":
    sys.exit(main())
