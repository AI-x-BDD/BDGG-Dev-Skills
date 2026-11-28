# /// script
# requires-python = ">=3.10"
# dependencies = ["gherkin-official>=43.0.0,<44"]
# ///
"""列出一份 tasks.md 在指定範圍內要做的 phase、車道、時段、此刻應綠範圍與還沒決定的待決問題。

phase 種類:`## Phase N:` 標題是反引號包住的 `.feature` 路徑時是 feature(Feature File phase),`NFR 重構` 是 nfr-refactor,
           `Setup` 是 setup,`全域測試區` 是 global;舊格式的 Foundational、Polish 照舊認得,其餘是 other
phase 欄位:Feature File phase 底下的 `- **Endpoint**:`、`- **Story**:`、`- **Runner**:`,以及不縮排的 `- 📎`
依賴:〈端點〉表下方 `### 依賴矩陣` 裡這個 phase 那一列填「依賴」的每一欄(提供端的 Feature File);舊格式寫在 phase 底下的 `- **依賴**:` 照舊認得
車道 lane:Endpoint 是 `E<序號> …` 的寫 `subagent E<序號>`,`跨端點` 寫 `main-after-endpoints`,其他 phase 寫 `main`
前置:Setup 在所有 phase 之前;feature 要等同一個 Endpoint 編號較小的 phase 與「依賴」寫的 Feature File 的 phase;
      跨端點要等所有 Endpoint 的 phase;NFR 重構要等所有 Feature File phase;全域測試區要等以上全部;
      other、Foundational、Polish 照舊等編號較小的全部 phase;以上都遞迴展開
範圍對齊:範圍碰到的 phase 一律整個納入,因此多出來的任務列在 extended;範圍的前置裡還沒做完(任務沒有都勾)的 phase
          列在 extended_phases 並寫出原因,它們沒勾的任務照執行順序列在 pending_before
時段 waves:範圍與前置要做的 phase,從目前的勾選狀態起,前置都做完的同一批算一個時段;ready 是第一個時段
段 segments:subagent 車道上要做的 phase 照編號切成段,一段交給一個 subagent 連著做:滿 --max-phases 個就切;下一個 phase 要等的 phase
          不在這一段裡、也不是這一段開工前就會做完的(第一個 phase 的前置),也切。每段 {lane, phases, waits_for, ready}:
          waits_for 是第一個 phase 還沒做完的前置,ready 是 waits_for 為空、現在就能開工;phase 的 segment 是它所在段的序號(從 1 起)
此刻應綠範圍 green_scope:〈端點〉表這個 Endpoint 的回歸指令(標題含「回歸」的那一欄,沒有時取第四欄),加上同一個 Endpoint 編號較小、
          任務都勾的 phase(同一段裡排在它前面的 phase 當成已經做完)的 Feature File 與這個 phase 的 Feature File;commands 是依序執行、完整可貼上的指令;
          command_files 和 commands 一一對應,是那一條指令跑的 phase Feature File(回歸那一條是 null),check_evidence.py 用它算預期的通過數。
          回歸延到段尾:subagent 車道切出的一段裡,不是最後一個的 phase,commands 與 command_files 不含回歸那一條,
          regression_deferred 是 true、regression_deferred_to 是這一段最後一個 phase 的編號(回歸在那個 phase 跑);
          段裡最後一個 phase 與主 agent 做的 phase(不在任何段裡)照舊含回歸,regression_deferred 是 false、regression_deferred_to 是 null。
          Feature File 在 specs/truth/features/<端點>/ 時,回歸指令只跑資料夾裡「tasks.md 沒有排 phase 的檔」(regression_files):
          指令裡寫了那個資料夾就換成這些檔,沒寫(靠 runner 設定檔找檔)就照第三欄寫資料夾的寫法把這些檔接在指令最後;
          這次要新增或修改的檔在它的 phase 做完之前本來就是紅的,不算進回歸
被波及檔 affected:tasks.md `## 影響` 表(一列是一個被波及的 Feature File × 一列來源變更)裡去處是這個 phase(`Phase N`)、
          類別是「跟著改實作」的 Feature File,每個檔一筆 {feature_file, sources, mutate, compatible, command},sources 是「來自哪一列變更」欄的原文,
          mutate 是其中要做突變的來源(類別寫「跟著改實作:<理由>」,舊 tasks.md 沒寫理由的「跟著改實作」也算),
          compatible 是類別寫「跟著改實作(相容擴充):<理由>」、不做突變的來源;command 照 green_scope 的寫法,把〈端點〉表那個檔所在資料夾的「資料夾 Runner」裡的資料夾
          換成這個檔(同一個 Endpoint 的 Runner 不寫 .feature 時也不寫);🟢 要這個 phase 的 Runner 與每個 command 都全綠才算做完。
          找不到資料夾 Runner 時 command 是 null,stderr 提醒
只能人工驗證的被波及檔 manual_only_affected:每筆 {feature_file, sources};這種檔扣掉 @人工 沒有 Scenario 可跑,不放進 affected:
          類別是「人工驗證」的列(去處是 `Phase N` 時列在那個 phase,去處寫「完成報告」的不屬於任何 phase,只列在最上層);
          以及(舊 tasks.md)類別是「跟著改實作」、去處是這個 phase,但以官方 Gherkin parser 編譯後 pickle 數扣掉帶 @人工 的是 0 的檔
          (檔依序在 <--repo>/specs/truth、--repo、Plan 資料夾找,找不到時照舊留在 affected)。
          最上層的 manual_only_affected 是整份〈影響〉表這兩種檔的聯集,給完成報告列為待人工驗證
端點 endpoints:〈端點〉表每一列 {endpoint, folder, feature_command, regression_command, support_folders};
          support_folders 是「測試支援資料夾」那一欄以反引號寫出的資料夾(以 / 結尾),寫「無」或沒有這一欄(舊 tasks.md)時是空的 list,
          check_evidence.py 只把這些資料夾底下沒點名的檔當成測試支援檔
Feature File 的位置:phase 標題的路徑依序當成相對於 --repo、<--repo>/specs/truth、Plan 資料夾(--plan)來找,先找到的算;
          整個檔被刪掉的 phase(只有 🗑 移除任務、沒有 Runner)找不到檔是正常的,它的端點資料夾照標題的路徑推出來
任務步驟 step:🔴 red、🟢 green、🔵 refactor、🔵 NFR 重構 nfr-refactor、📏 measure、🗑 移除 remove,不標步驟的是 null
同檔任務:這次要做的任務還沒勾、描述裡寫了同一個檔案路徑的,列在 shared_files,寫出用到它的車道;以 / 結尾的是範圍,不算檔
待決問題:這次要做的 phase 與任務的 📎 引用 plan.md § Q,而 plan.md 待決問題表的「決定」欄是「待決」、— 或空白的,列在 open_questions
指令改寫 --rewrite:輸出裡的每一條指令(runner、green_scope 的 commands 與 regression、affected 的 command)照給的 `<原字串>=<新字串>` 依序取代,
          用來換成指向 worktree 的寫法(例如 `uv run behave=PYTHONPATH=$PWD uv run --no-sync behave`);run_evidence.py 照輸出的指令原文執行
結果以 JSON 寫到 stdout;範圍寫錯、檔案讀不到、依賴指到沒有 phase 的 Feature File 或依賴有循環時 exit code 是 2。
"""

import argparse
import json
import re
import sys
from pathlib import Path

from gherkin.parser import Parser
from gherkin.pickles.compiler import Compiler

PHASE = re.compile(r"^## Phase (\d+):\s*(.+?)\s*$")
FIELD = re.compile(r"^- \*\*(Endpoint|依賴|Story|Runner)\*\*\s*[::]\s*(.*)$")
TASK = re.compile(r"^- \[([ xX])\] T(\d{3}[a-z]?)\b\s*(?:\[P\]\s*)?(?:\[(?:US\d+|G)\]\s*)?(.*)$")
STEPS = [("🔵 NFR 重構", "nfr-refactor"), ("🔴", "red"), ("🟢", "green"), ("🔵", "refactor"), ("📏", "measure"), ("🗑", "remove")]
STEP_MARK = re.compile(r"^(?:🔴|🟢|🔵|📏|🗑\ufe0f?)[^::]*[::]\s*")
CLIP = re.compile(r"^(\s*)- 📎 (.*)$")
CHECKPOINT = re.compile(r"^\*\*Checkpoint\*\*:\s*(.*)$")
ENDPOINT_HEADING = re.compile(r"^## 端點\s*$")
IMPACT_HEADING = re.compile(r"^## 影響\s*$")
IMPACT_FEATURE = re.compile(r"^`(features/[^`]+\.feature)`$")
IMPACT_PHASE = re.compile(r"^Phase\s*(\d+)$")
MANUAL_CATEGORY = "人工驗證"
MANUAL = "@人工"
COMPATIBLE = re.compile(r"^跟著改實作\s*[((]\s*相容擴充\s*[))]")
ENDPOINT_ID = re.compile(r"^(E\d+)\b")
STORY_ID = re.compile(r"US\d+")
CODE = re.compile(r"`([^`]+)`")
PATH_LIKE = re.compile(r"^[\w.@{}*,\-]+(/[\w.@{}*,\-]+)*/?$")
FILE_SUFFIX = re.compile(
    r"\.(ts|tsx|js|jsx|mjs|cjs|json|jsonc|ya?ml|toml|md|html?|css|scss|conf|ini|env|sh|py|sql|dbml|lock|txt|svg|png|ico|xml|feature)$"
)
FILE_NAME = re.compile(r"(^|/)(Dockerfile[\w.-]*|Makefile|\.gitignore|\.dockerignore|\.env[\w.-]*|\.\w+rc(\.\w+)?)$")
PLAN_REF = re.compile(r"`(?:[^`]*/)?plan\.md`\s*§\s*([^;;]*)")
Q_RANGE = re.compile(r"Q(\d+)\s*[–-]\s*Q?(\d+)")
Q_ONE = re.compile(r"Q(\d+)")
OPEN_HEADING = re.compile(r"^## 待決問題\s*$")
QUESTION_ROW = re.compile(r"^\|\s*Q(\d+)\s*\|(.*)\|\s*$")
CELL_SPLIT = re.compile(r"(?<!\\)\|")  # Markdown 表格裡跳脫的 \| 是內容,不是欄分隔
UNDECIDED = {"", "—", "-", "–", "待決"}
CROSS = "跨端點"
SCOPE_HELP = ("可以寫 `Phase 2`、`US1`、`T030`、`T001a`、`Setup`、`NFR 重構`、`跨端點`、`全域測試區`、"
              "Feature File 路徑(例如 `features/backend/傳送訊息.feature`),多個用逗號分開;省略或寫 `全部` 代表全部。")


def fail(message: str) -> None:
    print(f"錯誤: {message}", file=sys.stderr)
    sys.exit(2)


def read_text(path: Path, what: str) -> str:
    if not path.is_file():
        fail(f"找不到 {path}。{what}")
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        fail(f"{path} 不是 UTF-8 編碼。請把它轉存成 UTF-8 再執行。")
    return ""


def phase_kind(title: str) -> tuple[str, str | None]:
    """回傳 phase 種類與 Feature File 路徑(只有 feature 有)。"""
    bare = title.strip().strip("`").strip()
    if bare.endswith(".feature"):
        return "feature", bare
    lowered = title.lower()
    if lowered.startswith("setup"):
        return "setup", None
    if lowered.startswith("foundational"):
        return "foundational", None
    if lowered.startswith("polish"):
        return "polish", None
    if title.startswith("NFR 重構"):
        return "nfr-refactor", None
    if title.startswith("全域測試區"):
        return "global", None
    return "other", None


def file_paths(description: str) -> tuple[list[str], list[str]]:
    """取出描述裡反引號包起來、長得像路徑的字串;以 / 結尾的是範圍(目錄),其餘是檔。`@scope/name` 是套件名稱,`match.start` 這類訊息名稱不算。"""
    files: list[str] = []
    scopes: list[str] = []
    for token in CODE.findall(description):
        token = token.strip()
        if token.startswith("@") or not PATH_LIKE.match(token):
            continue
        if token.endswith("/"):
            if token not in scopes:
                scopes.append(token)
        elif "/" in token or FILE_SUFFIX.search(token) or FILE_NAME.search(token):
            if token not in files:
                files.append(token)
    return files, scopes


def question_ids(clip: str) -> set[int]:
    ids: set[int] = set()
    for match in PLAN_REF.finditer(clip):
        text = match.group(1)
        for start, end in Q_RANGE.findall(text):
            ids.update(range(int(start), int(end) + 1))
        ids.update(int(q) for q in Q_ONE.findall(Q_RANGE.sub("", text)))
    return ids


def endpoint_key(text: str | None) -> str | None:
    if not text:
        return None
    match = ENDPOINT_ID.match(text.strip())
    if match:
        return match.group(1)
    return CROSS if text.strip().startswith(CROSS) else None


def support_folders(cell: str) -> list[str]:
    """〈端點〉表「測試支援資料夾」那一格裡反引號寫出的資料夾,去掉開頭的 ./、補上結尾的 /;寫「無」開頭或空的是空的 list。"""
    if cell.strip().startswith("無"):
        return []
    return [f.strip().removeprefix("./").rstrip("/") + "/" for f in CODE.findall(cell) if f.strip().removeprefix("./").strip("/") not in ("", ".")]


def parse_endpoints(text: str) -> dict[str, dict]:
    """讀 `## 端點` 表(到下一個 `#` 開頭的標題為止,`### 依賴矩陣` 不算進來;只收第一欄是 `E<數字>…` 或以「跨端點」開頭的列):第一欄是 Endpoint,第三欄是只跑這次的檔的指令,標題含「回歸」的那一欄(沒有時取第四欄)是回歸(寫「無」開頭或沒有反引號指令的當成沒有);
    標題含「測試支援」的那一欄是 support_folders(反引號寫出的資料夾,以 / 結尾;寫「無」開頭、沒有這一欄的舊 tasks.md 是空的 list)。"""
    table: dict[str, dict] = {}
    inside = False
    regression_at = 3
    support_at = None
    for line in text.splitlines():
        if ENDPOINT_HEADING.match(line):
            inside = True
            continue
        if inside and line.startswith("#"):  # 下一個標題(含 `### 依賴矩陣`)就是表的結尾
            break
        if not inside or not line.startswith("|"):
            continue
        cells = [c.strip() for c in CELL_SPLIT.split(line.strip().strip("|"))]
        if cells and cells[0].startswith("Endpoint"):
            regression_at = next((i for i, c in enumerate(cells) if i >= 2 and "回歸" in c), 3)
            support_at = next((i for i, c in enumerate(cells) if "測試支援" in c), None)
            continue
        key = endpoint_key(cells[0]) if cells else None
        if key is None or len(cells) <= max(2, regression_at):
            continue
        feature = CODE.findall(cells[2])
        regression = [] if cells[regression_at].startswith("無") else CODE.findall(cells[regression_at])
        table[key] = {"endpoint": cells[0], "folder": (CODE.findall(cells[1]) or [cells[1]])[0],
                      "feature_command": feature[0] if feature else None,
                      "regression_command": regression[0] if regression else None,
                      "support_folders": support_folders(cells[support_at] if support_at is not None and len(cells) > support_at else "")}
    return table


def parse_impact(text: str) -> tuple[dict[int, list[dict]], dict[int | None, list[dict]]]:
    """讀 `## 影響` 表:類別是「跟著改實作」(含「跟著改實作:<理由>」與相容擴充)、去處是 `Phase N` 的列,依 phase 編號整理成
    [{feature_file, sources, mutate, compatible}](同一個檔合併成一筆);類別是「人工驗證」的列另外依去處的 phase 編號
    (去處不是 `Phase N` 時是 None)整理成 [{feature_file, sources}]。"""
    result: dict[int, list[dict]] = {}
    manual: dict[int | None, list[dict]] = {}
    inside = False
    for line in text.splitlines():
        if IMPACT_HEADING.match(line):
            inside = True
            continue
        if inside and line.startswith("## "):
            break
        if not inside or not line.startswith("|"):
            continue
        cells = [c.strip() for c in CELL_SPLIT.split(line.strip().strip("|"))]
        if len(cells) != 5:
            continue
        hit, phase = IMPACT_FEATURE.match(cells[0]), IMPACT_PHASE.match(cells[4])
        if hit and cells[2].startswith(MANUAL_CATEGORY):
            entries = manual.setdefault(int(phase.group(1)) if phase else None, [])
            entry = next((e for e in entries if e["feature_file"] == hit.group(1)), None)
            if entry is None:
                entry = {"feature_file": hit.group(1), "sources": []}
                entries.append(entry)
            if cells[1] not in entry["sources"]:
                entry["sources"].append(cells[1])
            continue
        if not cells[2].startswith("跟著改實作") or not hit or not phase:
            continue
        entries = result.setdefault(int(phase.group(1)), [])
        entry = next((e for e in entries if e["feature_file"] == hit.group(1)), None)
        if entry is None:
            entry = {"feature_file": hit.group(1), "sources": [], "mutate": [], "compatible": []}
            entries.append(entry)
        if cells[1] not in entry["sources"]:
            entry["sources"].append(cells[1])
            entry["compatible" if COMPATIBLE.match(cells[2]) else "mutate"].append(cells[1])
    return result, manual


def runnable_pickles(feature_file: str, bases: list[Path]) -> int | None:
    """這個 Feature File 扣掉帶 @人工 的 pickle 數(官方 Gherkin parser,Scenario Outline 每個 Examples 列一個);找不到檔時回傳 None。"""
    path = next((base / feature_file for base in bases if (base / feature_file).is_file()), None)
    if path is None:
        return None
    try:
        document = Parser().parse(path.read_text(encoding="utf-8"))
    except Exception as error:  # gherkin 的語法錯誤有好幾種類別,一律回報檔名與原因
        fail(f"{path} 不是合法的 Gherkin:{error}。先修好 Feature File 再執行。")
    pickles = Compiler().compile({**document, "uri": feature_file})
    return sum(1 for pk in pickles if MANUAL not in {t["name"] for t in pk["tags"]})


def split_manual_only(impact: dict[int, list[dict]], manual: dict[int | None, list[dict]], bases: list[Path]) -> None:
    """舊 tasks.md 把扣掉 @人工 是 0 個 pickle 的檔排進 phase 時,從 affected 移到那個 phase 的 manual_only_affected(就地修改)。"""
    for number, entries in impact.items():
        keep = []
        for entry in entries:
            if runnable_pickles(entry["feature_file"], bases) == 0:
                target = manual.setdefault(number, [])
                existing = next((e for e in target if e["feature_file"] == entry["feature_file"]), None)
                if existing is None:
                    target.append({"feature_file": entry["feature_file"], "sources": list(entry["sources"])})
                else:
                    existing["sources"] += [s for s in entry["sources"] if s not in existing["sources"]]
                print(f"提醒: Phase {number} 的被波及檔 `{entry['feature_file']}` 扣掉 @人工 沒有 Scenario 可跑,列在 manual_only_affected,不放進 affected。",
                      file=sys.stderr)
            else:
                keep.append(entry)
        entries[:] = keep


def affected_files(index: int, phases: list[dict], endpoints: dict[str, dict], impact: dict[int, list[dict]], where: dict) -> list[dict]:
    """這個 phase 的被波及檔與只跑那個檔的指令:〈端點〉表裡資料夾和它相同的那一列「資料夾 Runner」,資料夾換成這個檔。"""
    p = phases[index]
    result = []
    for entry in impact.get(p["number"], []):
        relative = Path(entry["feature_file"]).relative_to("features")
        folder = relative.parts[0] if len(relative.parts) > 1 else ""
        row = next((r for r in endpoints.values() if r["folder"].strip("`").rstrip("/") == folder), None)
        command = None
        if row and row["feature_command"]:
            target = f"specs/truth/features/{folder}"
            tokens, hits = folder_tokens(row["feature_command"], target)
            if hits:
                runners = [q["runner"] for q in phases if q["kind"] == "feature" and q["runner"] and q["endpoint_key"] == endpoint_key(row["endpoint"])]
                name = Path(*relative.parts[1:]).as_posix()
                if runners and not any(r.rstrip().endswith(".feature") for r in runners):
                    name = name[:-len(".feature")]
                for i in hits:
                    quote = tokens[i][0] if tokens[i][0] in "\"'" else ""
                    base = tokens[i].strip("\"'").rstrip("/")
                    tokens[i] = f"{quote}{base}/{name}{quote}"
                command = " ".join(tokens)
        if command is None:
            print(f"提醒: Phase {p['number']} 的被波及檔 `{entry['feature_file']}` 在〈端點〉表找不到 features/{folder}/ 的資料夾 Runner,沒有可以只跑它的指令。", file=sys.stderr)
        result.append({**entry, "command": command})
    return result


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


def parse_tasks(text: str) -> list[dict]:
    phases: list[dict] = []
    current_task: dict | None = None
    for line in text.splitlines():
        heading = PHASE.match(line)
        if heading:
            title = heading.group(2)
            kind, feature = phase_kind(title)
            phases.append({"number": int(heading.group(1)), "title": title, "kind": kind, "feature_file": feature,
                           "endpoint": None, "depends_text": None, "stories": [], "runner": None,
                           "checkpoint": None, "questions": set(), "tasks": []})
            current_task = None
            continue
        if line.startswith("## "):
            phases.append({"number": None, "kind": "outside", "tasks": []})
            current_task = None
            continue
        if not phases or phases[-1]["kind"] == "outside":
            continue
        phase = phases[-1]
        field = FIELD.match(line)
        if field:
            name, value = field.groups()
            if name == "Endpoint":
                phase["endpoint"] = value.strip()
            elif name == "依賴":
                phase["depends_text"] = value
            elif name == "Story":
                phase["stories"] = list(dict.fromkeys(STORY_ID.findall(value)))
            elif name == "Runner":
                codes = CODE.findall(value)
                phase["runner"] = codes[0] if codes else value.strip()
            current_task = None
            continue
        checkpoint = CHECKPOINT.match(line)
        if checkpoint:
            phase["checkpoint"] = checkpoint.group(1)
            current_task = None
            continue
        task = TASK.match(line)
        if task:
            mark, number, description = task.groups()
            step = next((name for icon, name in STEPS if description.startswith(icon)), None)
            files, scopes = file_paths(description)
            checked = mark in "xX"
            current_task = {
                "id": f"T{number}",
                "step": step,
                "checked": checked,
                "paused": not checked and STEP_MARK.sub("", description).startswith("⏸"),
                "files": files,
                "scopes": scopes,
                "questions": [],
            }
            phase["tasks"].append(current_task)
            continue
        clip = CLIP.match(line)
        if clip:
            ids = question_ids(clip.group(2))
            if clip.group(1) and current_task:
                current_task["questions"] = sorted(set(current_task["questions"]) | ids)
            else:
                phase["questions"] |= ids
    result = [p for p in phases if p["kind"] != "outside"]
    matrix = read_matrix(text)
    for phase in result:
        phase["endpoint_key"] = endpoint_key(phase["endpoint"])
        phase["depends_files"] = list(dict.fromkeys(
            [c for c in CODE.findall(phase["depends_text"] or "") if c.endswith(".feature")] + matrix.get(phase.get("feature_file") or "", [])))
        key = phase["endpoint_key"]
        if phase["kind"] == "feature" and key and key.startswith("E"):
            phase["lane"] = f"subagent {key}"
        elif phase["kind"] == "feature" and key == CROSS:
            phase["lane"] = "main-after-endpoints"
        else:
            phase["lane"] = "main"
        phase["done"] = bool(phase["tasks"]) and all(t["checked"] for t in phase["tasks"])
    return result


def parse_questions(text: str) -> dict[int, dict]:
    questions: dict[int, dict] = {}
    inside = False
    for line in text.splitlines():
        if OPEN_HEADING.match(line):
            inside = True
            continue
        if inside and line.startswith("## "):
            break
        row = QUESTION_ROW.match(line) if inside else None
        if not row:
            continue
        cells = [cell.strip() for cell in CELL_SPLIT.split(row.group(2))]
        if len(cells) < 4:
            continue
        step, question, blocks, decision = cells[0], cells[1], cells[2], cells[-1]
        if int(row.group(1)) in questions:
            print(f"提醒: plan.md 的待決問題表有兩列都是 Q{row.group(1)},以後面那一列為準。", file=sys.stderr)
        questions[int(row.group(1))] = {"step": step, "question": question, "blocks": blocks, "decided": decision not in UNDECIDED}
    return questions


def direct_prerequisites(phases: list[dict]) -> dict[int, dict[int, str]]:
    """每個 phase 直接要等的 phase(索引)與原因。"""
    by_feature = {p["feature_file"]: i for i, p in enumerate(phases) if p["feature_file"]}
    result: dict[int, dict[int, str]] = {}
    for i, p in enumerate(phases):
        need: dict[int, str] = {}
        num = p["number"]
        for j, q in enumerate(phases):
            if j == i:
                continue
            if q["kind"] == "setup":
                if p["kind"] != "setup" or q["number"] < num:
                    need[j] = "Setup 在所有 phase 之前"
            elif p["kind"] == "feature" and p["endpoint_key"] != CROSS:
                if q["kind"] == "feature" and q["endpoint_key"] == p["endpoint_key"] and q["number"] < num:
                    need[j] = f"同一個 Endpoint({p['endpoint_key']})依編號串行,在 Phase {num} 之前"
            elif p["kind"] == "feature":
                if q["kind"] == "feature" and (q["endpoint_key"] != CROSS or q["number"] < num):
                    need[j] = f"跨端點的 Phase {num} 要等所有 Endpoint 的 phase 做完"
            elif p["kind"] == "nfr-refactor":
                if q["kind"] == "feature" or (q["kind"] == "nfr-refactor" and q["number"] < num):
                    need[j] = f"NFR 重構的 Phase {num} 要等所有 Feature File phase 做完"
            elif p["kind"] == "global":
                if q["kind"] in ("feature", "nfr-refactor") or (q["kind"] == "global" and q["number"] < num):
                    need[j] = f"全域測試區的 Phase {num} 要等所有 Feature File 與 NFR 重構 phase 做完"
            elif q["number"] < num:
                need[j] = f"Phase {num} 照編號排在 Phase {q['number']} 之後"
        for path in p["depends_files"]:
            j = by_feature.get(path)
            if j is None:
                fail(f"Phase {num} 的「依賴」寫了 `{path}`,但 tasks.md 沒有標題是這個路徑的 phase。"
                     "依賴要寫成另一個 Feature File phase 的標題路徑(例如 `features/backend/傳送訊息.feature`)。")
            need[j] = f"Phase {num} 依賴 `{path}`"
        result[i] = need
    return result


def closure(start: list[int], prereq: dict[int, dict[int, str]]) -> set[int]:
    seen: set[int] = set()
    stack = list(start)
    while stack:
        i = stack.pop()
        for j in prereq[i]:
            if j not in seen:
                seen.add(j)
                stack.append(j)
    return seen


def check_cycles(phases: list[dict], prereq: dict[int, dict[int, str]]) -> None:
    for i in range(len(phases)):
        if i in closure([i], prereq):
            fail(f"Phase {phases[i]['number']} 的前置繞回它自己;檢查「依賴」是否互相指到,或指到同一個 Endpoint 編號較大的 phase。")


def task_id_of(compact: str) -> str:
    """把 --scope 裡的 `t1`、`t030`、`t001a` 寫成 tasks.md 的任務編號 T001、T030、T001a。"""
    digits = compact[1:].rstrip("abcdefghijklmnopqrstuvwxyz")
    return f"T{int(digits):03d}{compact[1 + len(digits):]}"


def task_order(task_id: str) -> tuple[int, str]:
    """任務編號的排序鍵:先比編號,同號時不帶字尾的排在 a、b 之前。"""
    return int(task_id[1:4]), task_id[4:]


def select_phases(phases: list[dict], scope: str | None) -> list[int]:
    """回傳範圍碰到的 phase 在 phases 裡的索引;範圍寫錯時結束並說明可以用的寫法。"""
    if not scope:
        return list(range(len(phases)))
    chosen: set[int] = set()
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
            hit = [i for i, p in enumerate(phases) if f"US{int(compact[2:])}" in p["stories"]]
        elif compact in ("nfr重構", "nfr"):
            hit = [i for i, p in enumerate(phases) if p["kind"] == "nfr-refactor"]
        elif compact == CROSS:
            hit = [i for i, p in enumerate(phases) if p["endpoint_key"] == CROSS]
        elif compact in ("setup", "foundational", "polish", "global", "全域測試區", "全域"):
            kind = "global" if compact in ("全域測試區", "全域") else compact
            hit = [i for i, p in enumerate(phases) if p["kind"] == kind]
        elif re.fullmatch(r"t\d{1,3}[a-z]?", compact):
            wanted = task_id_of(compact)
            hit = [i for i, p in enumerate(phases) if any(t["id"] == wanted for t in p["tasks"])]
        else:
            fail(f"--scope 裡的「{token}」看不懂。{SCOPE_HELP}")
        if not hit:
            known = ", ".join(f"Phase {p['number']}" + (f"({'、'.join(p['stories'])})" if p["stories"] else "") for p in phases)
            last = ([t["id"] for p in phases for t in p["tasks"]] or ["T000"])[-1]
            fail(f"--scope 的「{token}」在 tasks.md 裡找不到。這份 tasks.md 有:{known};任務編號從 T001 到 {last}。")
        chosen.update(hit)
    return sorted(chosen)


def waves_of(todo: set[int], phases: list[dict], prereq: dict[int, dict[int, str]]) -> list[list[int]]:
    """從目前的勾選狀態起,把要做的 phase 分成時段:前置都做完的同一批算一個時段。"""
    finished = {i for i, p in enumerate(phases) if p["done"] and i not in todo}
    remaining = set(todo)
    waves: list[list[int]] = []
    while remaining:
        ready = sorted((i for i in remaining if all(j in finished for j in prereq[i])), key=lambda i: phases[i]["number"])
        if not ready:
            blocked = "、".join(f"Phase {phases[i]['number']}" for i in sorted(remaining))
            fail(f"{blocked} 的前置永遠湊不齊;檢查「依賴」與同一個 Endpoint 的順序。")
        waves.append(ready)
        finished.update(ready)
        remaining.difference_update(ready)
    return waves


def segments_of(todo: set[int], phases: list[dict], prereq: dict[int, dict[int, str]], max_phases: int) -> list[list[int]]:
    """把 subagent 車道上要做的 phase 照編號切成段:滿 max_phases 個,或下一個 phase 要等這一段開工時還湊不齊的 phase,就切。"""
    finished = {i for i, p in enumerate(phases) if p["done"] and i not in todo}
    lanes: dict[str, list[int]] = {}
    for i in sorted(todo, key=lambda k: phases[k]["number"]):
        if phases[i]["lane"].startswith("subagent"):
            lanes.setdefault(phases[i]["lane"], []).append(i)
    result: list[list[int]] = []
    for lane in sorted(lanes):
        current: list[int] = []
        allowed: set[int] = set()
        for i in lanes[lane]:
            outside = {j for j in prereq[i] if j not in finished and j not in current}
            if current and len(current) < max_phases and outside <= allowed:
                current.append(i)
                continue
            if current:
                result.append(current)
            current, allowed = [i], closure([i], prereq)
        if current:
            result.append(current)
    return result


def file_token(base: str, runner: str) -> tuple[int, int, str] | None:
    """runner 是把 base 裡的資料夾路徑接長成檔案路徑時,回傳 base 裡那個路徑的起訖位置與 runner 裡的檔案路徑;對不上回傳 None。"""
    prefix = 0
    while prefix < min(len(base), len(runner)) and base[prefix] == runner[prefix]:
        prefix += 1
    suffix = 0
    while suffix < min(len(base), len(runner)) - prefix and base[-1 - suffix] == runner[-1 - suffix]:
        suffix += 1
    if len(base) - suffix != prefix:  # base 不是只在一個位置被接長,不是同一種寫法
        return None
    start = max(base.rfind(" ", 0, prefix), base.rfind("\t", 0, prefix)) + 1
    token = runner[start:len(runner) - suffix]
    if not token or " " in token:
        return None
    return start, len(base) - suffix, token


def locate(feature_file: str, bases: list[Path]) -> Path | None:
    """phase 標題的 Feature File 路徑依序當成相對於專案根目錄、specs/truth、Plan 資料夾來找;都找不到回傳 None。"""
    for base in bases:
        if (base / feature_file).is_file():
            return (base / feature_file).resolve()
    return None


def folder_tokens(command: str, target: str) -> tuple[list[str], list[int]]:
    """把指令依空白切開,回傳切好的片段與其中指到 target 這個資料夾的片段位置(`../` 開頭、結尾的 `/` 與引號不算)。"""
    tokens = command.split(" ")
    hits = [i for i, t in enumerate(tokens)
            if "/" in t and (bare := re.sub(r"^(\.{1,2}/)+", "", t.strip("\"'").rstrip("/"))) and target.endswith(bare)]
    return tokens, hits


def narrow_regression(command: str, feature_command: str | None, p: dict, where: dict) -> tuple[str | None, list[str] | None]:
    """回歸指令只跑 Truth 端點資料夾裡沒有排 phase 的檔:指令裡有那個資料夾就換成這些檔,沒有(例如 `uv run behave` 靠設定檔找檔)
    就照「資料夾 Runner」寫那個資料夾的寫法把這些檔接在指令最後;這個 phase 的檔不在 specs/truth 底下時原樣回傳。"""
    folder = where["folders"].get(p["feature_file"])
    truth = where["truth"].resolve()
    if folder is None or truth not in folder.parents:
        return command, None
    planned = {q for q in where["located"].values() if q}
    files = [f.name for f in sorted(folder.glob("*.feature")) if f.resolve() not in planned]
    target = folder.relative_to(where["repo"].resolve()).as_posix() if where["repo"].resolve() in folder.parents else folder.as_posix()
    listed = [f"{target}/{name}" for name in files]
    tokens, hits = folder_tokens(command, target)
    if hits:
        if not files:
            return None, []
        for i in hits:
            quote = tokens[i][0] if tokens[i][0] in "\"'" else ""
            base = tokens[i].strip("\"'").rstrip("/")
            tokens[i] = " ".join(f"{quote}{base}/{name}{quote}" for name in files)
        return " ".join(tokens), listed
    style, style_hits = folder_tokens(feature_command or "", target)
    if not style_hits:
        print(f"提醒: Phase {p['number']} 的回歸指令與資料夾 Runner 裡都找不到 `{target}` 這個資料夾,沒辦法排除這次還沒做完的檔,"
              f"回歸指令照原文:`{command}`", file=sys.stderr)
        return command, None
    if not files:
        return None, []
    base = style[style_hits[0]].strip("\"'").rstrip("/")
    return command + " " + " ".join(f"{base}/{name}" for name in files), listed


def green_scope(index: int, phases: list[dict], endpoints: dict[str, dict], where: dict, assume: set[int]) -> dict | None:
    """此刻應綠範圍:回歸指令,加上同 Endpoint 編號較小、任務都勾(或同一段裡排在前面,編號在 assume)的 phase 與這個 phase 的檔,組成依序執行的指令。"""
    p = phases[index]
    if p["kind"] != "feature":
        return None
    row = endpoints.get(p["endpoint_key"] or "")
    if not row:
        print(f"提醒: Phase {p['number']} 的 Endpoint「{p['endpoint']}」在〈端點〉表裡找不到,此刻應綠範圍沒有回歸指令。", file=sys.stderr)
    members = [q for q in phases if q["kind"] == "feature" and q["endpoint_key"] == p["endpoint_key"]
               and q["number"] < p["number"] and (q["done"] or q["number"] in assume)] + [p]
    commands: list[str] = []
    command_files: list[list[str] | None] = []
    regression, regression_files = (narrow_regression(row["regression_command"], row["feature_command"], p, where)
                                    if row and row["regression_command"] else (None, None))
    if regression:
        commands.append(regression)
        command_files.append(None)
    base = row["feature_command"] if row else None
    pieces = [file_token(base, q["runner"]) if base and q["runner"] else None for q in members]
    if base and all(pieces):
        start, end = pieces[0][0], pieces[0][1]
        commands.append(base[:start] + " ".join(piece[2] for piece in pieces) + base[end:])
        command_files.append([q["feature_file"] for q in members])
        method = "本功能的指令換成這幾個檔"
    else:
        commands += [q["runner"] for q in members if q["runner"]]
        command_files += [[q["feature_file"]] for q in members if q["runner"]]
        method = "逐檔執行 Runner"
    return {"regression": regression, "regression_files": regression_files, "feature_files": [q["feature_file"] for q in members],
            "commands": commands, "command_files": command_files, "method": method}


def rewrite(command: str | None, rules: list[tuple[str, str]]) -> str | None:
    """照 --rewrite 給的取代規則依序改寫一條指令;None 原樣回傳。"""
    if command is None:
        return None
    for old, new in rules:
        command = command.replace(old, new)
    return command


def phase_view(i: int, phases: list[dict], prereq: dict[int, dict[int, str]], endpoints: dict[str, dict], chosen: set[int], where: dict,
               impact: dict[int, list[dict]], manual: dict[int | None, list[dict]], segments: list[list[int]], rules: list[tuple[str, str]]) -> dict:
    p = phases[i]
    segment = next((n for n, members in enumerate(segments) if i in members), None)
    assume = {phases[j]["number"] for j in segments[segment] if phases[j]["number"] < p["number"]} if segment is not None else set()
    scope = green_scope(i, phases, endpoints, where, assume)
    if scope:
        last = segments[segment][-1] if segment is not None else i
        scope["regression_deferred"] = last != i
        scope["regression_deferred_to"] = phases[last]["number"] if last != i else None
        if scope["regression_deferred"]:  # 段裡不是最後一個的 phase,回歸那一條(command_files 是 null)延到段尾才跑
            kept = [(c, f) for c, f in zip(scope["commands"], scope["command_files"]) if f is not None]
            scope["commands"], scope["command_files"] = [c for c, _ in kept], [f for _, f in kept]
        scope["commands"] = [rewrite(c, rules) for c in scope["commands"]]
        scope["regression"] = rewrite(scope["regression"], rules)
    affected = affected_files(i, phases, endpoints, impact, where) if p["kind"] == "feature" else []
    for entry in affected:
        entry["command"] = rewrite(entry["command"], rules)
    by_feature = {q["feature_file"]: q["number"] for q in phases if q["feature_file"]}
    return {
        "number": p["number"],
        "title": p["title"],
        "kind": p["kind"],
        "in_scope": i in chosen,
        "feature_file": p["feature_file"],
        "endpoint": p["endpoint"],
        "lane": p["lane"],
        "segment": segment + 1 if segment is not None else None,
        "depends_on": [{"feature_file": f, "phase": by_feature.get(f)} for f in p["depends_files"]],
        "waits_for": sorted(phases[j]["number"] for j in prereq[i]),
        "stories": p["stories"],
        "runner": rewrite(p["runner"], rules),
        "checkpoint": p["checkpoint"],
        "done": p["done"],
        "green_scope": scope,
        "affected": affected,
        "manual_only_affected": manual.get(p["number"], []) if p["kind"] == "feature" else [],
        "questions": [f"Q{q}" for q in sorted(p["questions"])],
        "tasks": [{k: t[k] for k in ("id", "step", "checked", "paused", "files", "scopes", "questions")} for t in p["tasks"]],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tasks", required=True, type=Path, help="tasks skill 產出的 tasks.md 的路徑")
    parser.add_argument("--plan", required=True, type=Path, help="Plan 資料夾的路徑(例如 specs/plans/004-chat-after-start),讀裡面 plan.md 的「## 待決問題」表;也可以直接給 plan.md 的路徑")
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="專案根目錄(底下有 specs/truth),用來找 phase 標題的 Feature File;預設為目前的工作目錄")
    parser.add_argument("--scope", help="這次要做的範圍:" + SCOPE_HELP)
    parser.add_argument("--max-phases", type=int, default=3, help="一段(一個 subagent 連著做)最多幾個 phase,預設 3")
    parser.add_argument("--rewrite", action="append", default=[], metavar="<原字串>=<新字串>",
                        help="輸出的每一條指令照這個規則取代,可以給多次,依序套用;用來換成指向 worktree 的寫法")
    args = parser.parse_args()
    if args.scope and args.scope.strip() == "全部":
        args.scope = None
    if args.max_phases < 1:
        fail(f"--max-phases 收到 {args.max_phases},要是 1 以上的整數。")
    rules: list[tuple[str, str]] = []
    for raw in args.rewrite:
        old, sep, new = raw.partition("=")
        if not sep or not old:
            fail(f"--rewrite 收到「{raw}」,要寫成 `<原字串>=<新字串>`,以第一個 = 分開,原字串不能是空的。")
        rules.append((old, new))

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    text = read_text(args.tasks, "--tasks 要給 tasks.md 的路徑。")
    phases = parse_tasks(text)
    if not phases:
        fail(f"{args.tasks} 裡沒有任何 `## Phase N:` 標題。--tasks 要給 tasks skill 產出的 tasks.md。")
    endpoints = parse_endpoints(text)
    impact, manual = parse_impact(text)
    plan_md = args.plan / "plan.md" if args.plan.is_dir() else args.plan
    questions = parse_questions(read_text(plan_md, "--plan 要給 Plan 資料夾(裡面有 plan.md)或 plan.md 的路徑。"))
    if not questions:
        print(f"提醒: {plan_md} 沒有「## 待決問題」表或表是空的,open_questions 會是空的。", file=sys.stderr)
    truth = args.repo / "specs" / "truth"
    where = {"repo": args.repo, "truth": truth,
             "located": {p["feature_file"]: locate(p["feature_file"], [args.repo, truth, plan_md.parent]) for p in phases if p["feature_file"]}}
    where["folders"] = {}
    for p in phases:
        if p["feature_file"]:
            found = where["located"][p["feature_file"]]
            parents = [found.parent] if found else [(base / p["feature_file"]).parent for base in (args.repo, truth, plan_md.parent)]
            where["folders"][p["feature_file"]] = next((d.resolve() for d in parents if d.is_dir()), None)
    lost = [f"Phase {p['number']} `{p['feature_file']}`" for p in phases
            if p["feature_file"] and where["located"][p["feature_file"]] is None and (p["runner"] or where["folders"][p["feature_file"]] is None)]
    if lost:
        print(f"提醒: {'、'.join(lost)} 在 {args.repo}、{truth}、{plan_md.parent} 底下都找不到;--repo 要給專案根目錄。"
              "找不到檔的 phase,回歸指令照〈端點〉表原文,不會排除這次還沒做完的檔。", file=sys.stderr)

    split_manual_only(impact, manual, [truth, args.repo, plan_md.parent])
    manual_all: list[dict] = []
    for entries in manual.values():
        for entry in entries:
            existing = next((e for e in manual_all if e["feature_file"] == entry["feature_file"]), None)
            if existing is None:
                manual_all.append({"feature_file": entry["feature_file"], "sources": list(entry["sources"])})
            else:
                existing["sources"] += [s for s in entry["sources"] if s not in existing["sources"]]

    prereq = direct_prerequisites(phases)
    check_cycles(phases, prereq)
    chosen = select_phases(phases, args.scope)
    chosen_set = set(chosen)

    explicit: set[str] = set()
    if args.scope:
        for raw in args.scope.split(","):
            compact = raw.strip().replace(" ", "").lower()
            if re.fullmatch(r"t\d{1,3}[a-z]?", compact):
                # 指定到任務時,同一個 phase 裡排在它前面的任務也算明講的範圍
                wanted = task_order(task_id_of(compact))
                explicit.update(t["id"] for i in chosen for t in phases[i]["tasks"] if task_order(t["id"]) <= wanted)
            else:
                for i in select_phases(phases, raw):
                    explicit.update(t["id"] for t in phases[i]["tasks"])
    scope_ids = [t["id"] for i in chosen for t in phases[i]["tasks"]]
    extended = [t for t in scope_ids if args.scope and t not in explicit]

    before = {j for j in closure(chosen, prereq) if j not in chosen_set and not phases[j]["done"]}
    todo = before | {i for i in chosen if not phases[i]["done"]}
    waves = waves_of(todo, phases, prereq)
    order = [i for wave in waves for i in wave]
    segments = segments_of(todo, phases, prereq, args.max_phases)
    finished = {i for i, p in enumerate(phases) if p["done"] and i not in todo}
    involved = sorted(chosen_set | before, key=lambda k: phases[k]["number"])

    extended_phases = []
    for j in sorted(before, key=order.index):
        reasons = [prereq[i][j] for i in involved if j in prereq[i]]
        extended_phases.append({"phase": phases[j]["number"], "title": phases[j]["title"], "stories": phases[j]["stories"],
                                "reasons": list(dict.fromkeys(reasons)),
                                "unchecked": [t["id"] for t in phases[j]["tasks"] if not t["checked"]]})
    pending_before = [t["id"] for j in sorted(before, key=order.index) for t in phases[j]["tasks"] if not t["checked"]]

    by_file: dict[str, dict] = {}
    for i in involved:
        for task in phases[i]["tasks"]:
            if not task["checked"]:
                for path in task["files"]:
                    entry = by_file.setdefault(path, {"tasks": [], "lanes": []})
                    entry["tasks"].append(task["id"])
                    if phases[i]["lane"] not in entry["lanes"]:
                        entry["lanes"].append(phases[i]["lane"])
    shared_files = [{"file": path, "tasks": e["tasks"], "lanes": e["lanes"], "cross_lane": len(e["lanes"]) > 1}
                    for path, e in by_file.items() if len(e["tasks"]) > 1]

    referenced: dict[int, list[str]] = {}
    for i in involved:
        for q in phases[i]["questions"]:
            referenced.setdefault(q, []).extend(t["id"] for t in phases[i]["tasks"])
        for task in phases[i]["tasks"]:
            for q in task["questions"]:
                referenced.setdefault(q, []).append(task["id"])
    open_questions = [
        {"id": f"Q{q}", "step": questions[q]["step"], "question": questions[q]["question"], "blocks": questions[q]["blocks"],
         "tasks": list(dict.fromkeys(ids))}
        for q, ids in sorted(referenced.items())
        if q in questions and not questions[q]["decided"]
    ]
    missing = [f"Q{q}" for q in sorted(referenced) if q not in questions]
    if missing:
        print(f"提醒: 這次要做的 phase 引用了 {'、'.join(missing)},但 plan.md 的待決問題表裡沒有這幾題。", file=sys.stderr)

    last = max(chosen, key=lambda i: (order.index(i) if i in order else -1, phases[i]["number"]))
    end = phases[last]
    lanes: dict[str, list[int]] = {}
    for p in phases:
        if p["lane"].startswith("subagent"):
            lanes.setdefault(p["lane"], []).append(p["number"])

    result = {
        "tasks": str(args.tasks),
        "plan": str(plan_md),
        "scope": args.scope or "全部",
        "endpoints": list(endpoints.values()),
        "lanes": lanes,
        "phases": [phase_view(i, phases, prereq, endpoints, chosen_set, where, impact, manual, segments, rules) for i in involved],
        "segments": [{"lane": phases[members[0]]["lane"], "phases": [phases[i]["number"] for i in members],
                      "waits_for": (waits := sorted(phases[j]["number"] for j in prereq[members[0]] if j not in finished)),
                      "ready": not waits} for members in segments],
        "waves": [[phases[i]["number"] for i in wave] for wave in waves],
        "ready": [phases[i]["number"] for i in waves[0]] if waves else [],
        "end": {"phase": end["number"], "kind": end["kind"], "checkpoint": end["checkpoint"],
                "completion": "checkpoint" if end["checkpoint"] else ("format" if end["kind"] == "feature" else "none")},
        "extended": extended,
        "extended_phases": extended_phases,
        "pending_before": pending_before,
        "shared_files": shared_files,
        "manual_only_affected": manual_all,
        "open_questions": open_questions,
        "summary": {
            "tasks": len(scope_ids),
            "unchecked": sum(1 for i in chosen for t in phases[i]["tasks"] if not t["checked"]),
            "extended": len(extended),
            "extended_phases": len(extended_phases),
            "pending_before": len(pending_before),
            "waves": len(waves),
            "segments": len(segments),
            "open_questions": len(open_questions),
        },
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    s = result["summary"]
    print(f"範圍內 {s['tasks']} 個任務({s['unchecked']} 個未勾),對齊延入 {s['extended']} 個,"
          f"前置延入 {s['extended_phases']} 個 phase({s['pending_before']} 個未勾任務),{s['waves']} 個時段,{s['segments']} 段,待決問題 {s['open_questions']} 題",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
