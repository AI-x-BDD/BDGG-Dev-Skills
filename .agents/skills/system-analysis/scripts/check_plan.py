# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""檢查一份 plan.md 的分析流程規劃是否前後一致。

檢查項目:端點編號從 E1 連號且個數和敘述一致、「這次的變更」欄寫「新增」或「修改既有(先讀 …)」且先讀的 Truth 檔都存在、
「業務邏輯複雜」欄寫「是(<判準> <需求編號>;…)」、「否」或「—」(盤點表 6 欄,這一欄在需求出處之前)、
每個端點在 design-plan 以外的步驟恰好出現一次(只做內部設計的端點可以只有 design-plan 那一步)、步驟與 wave 的編號、
「Planner」欄只有五支 planner 或「無合適的 planner」、
標「是」的端點恰好有一步只寫 design-plan 的步驟,而且有契約(同端點有 api-plan 那一步且 design-plan 排在它之後,或先讀清單有 contracts/ 的檔),
每一步 data-plan 都排在每一步 design-plan 之後、「平行」欄和同一波的步驟一致、結尾的總數、
Documentation 樹分成 Plan 資料夾與 specs/truth/ 兩個根:每一支指派的 planner 都有產出且步驟、端點、所在的根與檔案種類對得上、同一波不共用產出路徑,
specs/truth/ 底下的檔標 ADD 或 MODIFY 且和分支起點當時的 Truth 對得上(MODIFY 的檔當時已經存在、ADD 的檔當時不存在;分支起點讀自 --spec 的 spec.md 檔頭)、
「待決問題」表的編號與步驟都存在;寫「取代 Q<n>:」的題目,Q<n> 在它前面且註明「已被 Q<新> 取代」(「提出的步驟」可以是 S<步驟>、dsl-refine、tasks、testplan 或 implement T<編號>(編號可帶小寫字尾,例如 T122b))、
Documentation 樹列出的產出檔裡引用的待決問題都登記在表裡,以及(給了 --spec 時)需求出處的編號都在 spec.md 裡。
專案根目錄預設從 plan.md 往上找第一個底下有 specs/truth 的資料夾,找不到時以 --repo 指定。
結果以 JSON 寫到 stdout;有任何一項不過時 exit code 是 1。
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ENDPOINT_ROW = re.compile(r"^\| E(\d+) \|(.*)\|$")
CELL_SPLIT = re.compile(r"(?<!\\)\|")  # Markdown 表格裡跳脫的 \| 是內容,不是欄分隔
ENDPOINT_COUNT = re.compile(r"這次需求涉及 (\d+) 個端點")
WAVE_ROW = re.compile(r"^\| (\d+) \| S(\d+) \| E(\d+) (?:\\.|[^|\\])+\| ((?:\\.|[^|\\])+) \| ((?:\\.|[^|\\])+) \|.*\|$")
PARALLEL = re.compile(r"^✅ 與 (S\d+(?:、S\d+)*) 平行$")
SUMMARY = re.compile(r"共 (\d+) 個 wave、(\d+) 個步驟")
DOC_ROOT = re.compile(r"^(\S+/)\s*(?:#.*)?$")
DOC_ENTRY = re.compile(r"^((?:[│ ] {3})*)[├└]── (\S+)(.*)$")
DOC_OUTPUT = re.compile(r"#\s*(S\d+(?:、S\d+)*) (產出|ADD|MODIFY)[((](.+?)[,,]\s*([a-z]+-plan)[))]")
DOC_STEP_COMMENT = re.compile(r"#\s*S\d+")
TRUTH_ROOT = "specs/truth/"
CHANGE_NEW = "新增"
CHANGE_MODIFY = re.compile(r"^修改既有[((]先讀 (`[^`]+`(?:、`[^`]+`)*)[))]$")
BASE = re.compile(r"^\*\*分支起點\*\*:`([0-9a-f]{7,40})`\s*$")
QUESTION_ROW = re.compile(r"^\| Q(\d+) \| (?:S(\d+)|dsl-refine|tasks|testplan|implement T\d+[a-z]?) \|(.*)\|((?:\\.|[^|\\])*)\|((?:\\.|[^|\\])*)\|$")
QUESTION_REF = re.compile(r"待決問題\s*(Q\d+(?:\s*(?:[–-]\s*Q?\d+|[、,,和與及]\s*Q\d+))*)?")
PLANNERS = {"ui-plan", "data-plan", "api-plan", "deploy-plan", "design-plan"}
DESIGN = "design-plan"
COMPLEX_YES = re.compile(r"^是[((](.+)[))]$")
COMPLEX_ITEM = re.compile(r"^[①②③④](?:、[①②③④])*\s*.*\b(?:FR|NFR|SC)-\d+")
NO_PLANNER = "無合適的 planner"
# planner → (產出所在的根, 產出的說明, 判斷路徑對不對);路徑相對於所在的根
PLANNER_PATHS = {
    "ui-plan": ("plan", "Plan 資料夾底下 ui 開頭的資料夾(ui/ 或 ui-<介面的英文短名>/)", lambda path: re.fullmatch(r"ui(-[\w-]+)?/", path) is not None),
    "deploy-plan": ("plan", "Plan 資料夾底下的 deploy/", lambda path: path == "deploy/"),
    "api-plan": ("truth", "specs/truth/contracts/ 底下的 .openapi.yaml 或 .asyncapi.yaml", lambda path: path.startswith("contracts/") and path.endswith((".openapi.yaml", ".asyncapi.yaml"))),
    "data-plan": ("truth", "specs/truth/data/ 底下的 .dbml", lambda path: path.startswith("data/") and path.endswith(".dbml")),
    "design-plan": ("truth", "specs/truth/design/ 底下的 .md", lambda path: path.startswith("design/") and path.endswith(".md")),
}
ROOT_LABEL = {"plan": "Plan 資料夾", "truth": "specs/truth/"}
REQUIREMENT_ID = re.compile(r"\b((?:FR|NFR|SC)-\d+)\b")

R_ENDPOINTS = "端點編號從 E1 連號,個數和敘述一致"
R_CHANGE = "「這次的變更」欄寫新增或修改既有,先讀的 Truth 檔都存在;「業務邏輯複雜」欄寫是、否或 —"
R_ONCE = "每個端點在 design-plan 以外的步驟恰好出現一次(只做內部設計的端點可以只有 design-plan 那一步)"
R_NUMBERING = "步驟從 S1 連號,wave 從 1 起不遞減不跳號"
R_PLANNER = "「Planner」欄只有五支 planner 或「無合適的 planner」"
R_DESIGN = "業務邏輯複雜的端點有一步 design-plan,排在契約之後、data-plan 之前"
R_PARALLEL = "「平行」欄和同一波的其他步驟一致"
R_SUMMARY = "結尾的 wave 數與步驟數和波段表一致"
R_OUTPUTS = "每支指派的 planner 在 Documentation 樹都有產出且對得上"
R_TRUTH = "Documentation 樹的 Truth 檔標了 ADD 或 MODIFY,且和 Truth 對得上"
R_QUESTIONS = "「待決問題」表的編號與步驟都存在"
R_REFERENCES = "規格檔引用的待決問題都登記在表裡"
R_SOURCES = "需求出處的編號都在 spec.md 裡"
RULES = [R_ENDPOINTS, R_CHANGE, R_ONCE, R_NUMBERING, R_PLANNER, R_DESIGN, R_PARALLEL, R_SUMMARY, R_OUTPUTS, R_TRUTH, R_QUESTIONS, R_REFERENCES, R_SOURCES]


def section(lines: list[tuple[int, str]], heading: str) -> list[tuple[int, str]]:
    """取出某個標題底下、到下一個同級或更高標題之前的行。"""
    level = len(heading) - len(heading.lstrip("#"))
    inside, picked = False, []
    for number, line in lines:
        if line.startswith("#") and not line.startswith("#" * (level + 1)):
            inside = line.strip() == heading
            continue
        if inside:
            picked.append((number, line))
    return picked


def endpoint_rows(lines: list[tuple[int, str]]) -> list[tuple[int, int, str]]:
    """取出 `### 端點盤點` 底下每一列的行號、端點編號與編號之後的欄位。"""
    return [(n, int(m.group(1)), m.group(2)) for n, l in section(lines, "### 端點盤點") if (m := ENDPOINT_ROW.match(l.strip()))]


def find_repo(plan: Path) -> Path | None:
    """從 plan.md 往上找第一個底下有 specs/truth 的資料夾。"""
    for folder in plan.resolve().parents:
        if (folder / "specs" / "truth").is_dir():
            return folder
    return None


def truth_at_base(repo: Path, base: str) -> set[str] | None:
    """分支起點當時 specs/truth 底下的每個檔(相對於 specs/truth);git 讀不到時回 None。"""
    done = subprocess.run(
        ["git", "-C", str(repo), "-c", "core.quotepath=false", "ls-tree", "-r", "--name-only", base, "--", "specs/truth"],
        capture_output=True, text=True, encoding="utf-8",
    )
    if done.returncode != 0:
        print(f"注意: 讀不到分支起點 {base} 的 specs/truth({done.stderr.strip()});ADD 與 MODIFY 改成只對照目前磁碟上的檔", file=sys.stderr)
        return None
    return {name.removeprefix(TRUTH_ROOT) for name in done.stdout.splitlines()}


def documentation_entries(lines: list[tuple[int, str]]) -> list[dict]:
    """把 Documentation 樹讀成一列一筆:行號、所在的根、相對於根的路徑、# 之後的註解。"""
    entries, root, stack = [], None, []
    for number, line in lines:
        if m := DOC_ROOT.match(line):
            root, stack = m.group(1), []
            continue
        m = DOC_ENTRY.match(line)
        if not m or root is None:
            continue
        depth = len(m.group(1)) // 4
        del stack[depth:]
        path = "".join(stack) + m.group(2)
        if m.group(2).endswith("/"):
            stack.append(m.group(2))
        entries.append({"line": number, "root": root, "path": path, "comment": m.group(3)})
    return entries


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--plan", required=True, type=Path, help="plan.md 的路徑")
    parser.add_argument("--spec", type=Path, help="spec.md 的路徑;給了才檢查需求出處的編號,並以檔頭的分支起點對照 ADD 與 MODIFY")
    parser.add_argument("--repo", type=Path, help="專案根目錄(底下有 specs/truth);沒給時從 plan.md 往上找第一個底下有 specs/truth 的資料夾")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    for path in [args.plan] + [p for p in (args.spec,) if p]:
        if not path.is_file():
            print(f"錯誤: 找不到 {path}。", file=sys.stderr)
            return 2
    if args.repo and not (args.repo / "specs" / "truth").is_dir():
        print(f"錯誤: {args.repo} 底下沒有 specs/truth;--repo 要給專案根目錄。", file=sys.stderr)
        return 2
    repo = args.repo or find_repo(args.plan)
    truth = repo / "specs" / "truth" if repo else None
    base = None
    if args.spec:
        base = next((m.group(1) for line in args.spec.read_text(encoding="utf-8").splitlines() if (m := BASE.match(line.strip()))), None)
    base_files = truth_at_base(repo, base) if repo and base else None

    lines = list(enumerate(args.plan.read_text(encoding="utf-8").splitlines(), start=1))
    violations: dict[str, list[dict]] = {rule: [] for rule in RULES}

    def bad(rule: str, reason: str, line: int = 0, text: str = "") -> None:
        violations[rule].append({"line": line, "text": text, "reason": reason})

    # 端點盤點
    inventory = section(lines, "### 端點盤點")
    endpoints = endpoint_rows(lines)
    if not endpoints:
        bad(R_ENDPOINTS, "`### 端點盤點` 底下找不到 `| E<序號> |` 開頭的列")
    for expected, (number, actual, _) in enumerate(endpoints, start=1):
        if actual != expected:
            bad(R_ENDPOINTS, f"第 {expected} 列的端點是 E{actual},要從 E1 連號;每個 Plan 的端點各自編號,不沿用別次迭代的編號", number)

    # 這次的變更:新增,或修改既有(先讀 `<相對於 specs/truth 的路徑>`、…)
    endpoint_change: dict[int, list[str] | None] = {}
    complex_endpoints: dict[int, int] = {}  # 標「是」的端點 → 行號
    for number, endpoint, row in endpoints:
        cells = [c.strip() for c in CELL_SPLIT.split(row)]
        if len(cells) != 5:
            hint = ";舊格式少了「業務邏輯複雜」欄,照 rules/端點-規範.md 補在需求出處之前" if len(cells) == 4 else ""
            bad(R_CHANGE, f"E{endpoint} 這一列有 {len(cells) + 1} 欄,要是 6 欄:#、端點、介面、這次的變更、業務邏輯複雜、需求出處{hint}", number)
            continue
        verdict = cells[3]
        if m := COMPLEX_YES.match(verdict):
            items = [x.strip() for x in re.split(r"[;;]", m.group(1)) if x.strip()]
            wrong = [x for x in items if not COMPLEX_ITEM.match(x)]
            if not items or wrong:
                bad(R_CHANGE, f"E{endpoint} 的「業務邏輯複雜」欄每一項要寫判準編號(①–④)與至少一個需求編號,例如「是(① FR-002;③ NFR-001)」;看不懂的是:{'、'.join(wrong) or '(空的)'}", number, verdict)
            else:
                complex_endpoints[endpoint] = number
        elif verdict not in ("否", "—"):
            bad(R_CHANGE, f"E{endpoint} 的「業務邏輯複雜」欄要寫「是(<判準> <需求編號>;…)」、「否」或「—」", number, verdict)
        change = cells[2]
        if change == CHANGE_NEW:
            endpoint_change[endpoint] = None
            continue
        m = CHANGE_MODIFY.match(change)
        if not m:
            bad(R_CHANGE, f"E{endpoint} 的「這次的變更」欄要寫「新增」,或「修改既有(先讀 `contracts/game.asyncapi.yaml`、`features/backend/`)」這樣列出 planner 要先讀的 Truth 檔", number, change)
            continue
        paths = re.findall(r"`([^`]+)`", m.group(1))
        endpoint_change[endpoint] = paths
        for path in paths:
            if path.startswith(("specs/", "/", "./", "../")):
                bad(R_CHANGE, f"E{endpoint} 先讀的 `{path}` 要寫成相對於 specs/truth 的路徑,例如 `contracts/game.asyncapi.yaml`", number, change)
            elif truth is None:
                bad(R_CHANGE, f"找不到 specs/truth,無法確認 E{endpoint} 先讀的 `{path}` 存在;以 --repo 指定專案根目錄", number, change)
            elif not (truth / path).exists():
                bad(R_CHANGE, f"E{endpoint} 先讀的 `{path}` 在 {truth} 底下不存在;Truth 裡沒有這個端點的規格時寫「新增」,有的話照實際的檔名寫", number, change)
    count = next(((n, int(m.group(1))) for n, l in inventory if (m := ENDPOINT_COUNT.search(l))), None)
    if count is None:
        bad(R_ENDPOINTS, "找不到「這次需求涉及 N 個端點」")
    elif count[1] != len(endpoints):
        bad(R_ENDPOINTS, f"敘述寫 {count[1]} 個端點,表裡有 {len(endpoints)} 列", count[0])
    endpoint_ids = {e for _, e, _ in endpoints}

    # 分析波段
    waves_section = section(lines, "### 分析波段")
    rows = [(n, int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(5).strip()) for n, l in waves_section if (m := WAVE_ROW.match(l.strip()))]
    planners: dict[int, list[str]] = {}
    for n, l in waves_section:
        if m := WAVE_ROW.match(l.strip()):
            names = [x.strip() for x in m.group(4).split("、")]
            planners[int(m.group(2))] = names
            if names != [NO_PLANNER] and not all(x in PLANNERS for x in names):
                bad(R_PLANNER, f"S{m.group(2)} 的 Planner 欄是「{m.group(4).strip()}」;要是 {'、'.join(sorted(PLANNERS))} 之一(多支用、分隔),或「{NO_PLANNER}」", n)
            elif DESIGN in names and names != [DESIGN]:
                bad(R_DESIGN, f"S{m.group(2)} 的 Planner 欄把 {DESIGN} 和別支並列;{DESIGN} 要另占一步,排在同端點的 api-plan 之後", n)
    if not rows:
        bad(R_NUMBERING, "`### 分析波段` 底下找不到 `| <wave> | S<序號> | E<序號> … |` 的列")

    seen: dict[int, int] = {}
    for number, _, step, endpoint, _ in rows:
        if endpoint not in endpoint_ids:
            bad(R_ONCE, f"S{step} 分析的 E{endpoint} 不在端點盤點裡", number)
        if planners.get(step) != [DESIGN]:
            seen[endpoint] = seen.get(endpoint, 0) + 1
    designed = {e for _, _, s, e, _ in rows if planners.get(s) == [DESIGN]}
    for endpoint in sorted(endpoint_ids):
        count = seen.get(endpoint, 0)
        if count > 1 or (count == 0 and endpoint not in designed):
            bad(R_ONCE, f"E{endpoint} 在 {DESIGN} 以外的步驟出現 {count} 次,要恰好 1 次(這次只做內部設計、契約已在 Truth 的端點,可以只有 {DESIGN} 那一步)")

    # design-plan:標「是」的端點恰好一步,有契約,排在 api-plan 之後、data-plan 之前
    design_steps = [(n, w, s, e) for n, w, s, e, _ in rows if planners.get(s) == [DESIGN]]
    for number, wave, step, endpoint in design_steps:
        if endpoint in endpoint_ids and endpoint not in complex_endpoints:
            bad(R_DESIGN, f"S{step} 指派 {DESIGN} 給 E{endpoint},但 E{endpoint} 的「業務邏輯複雜」欄不是「是(…)」;只有標「是」的端點才排 {DESIGN}", number)
    for endpoint, line in sorted(complex_endpoints.items()):
        mine = [d for d in design_steps if d[3] == endpoint]
        if len(mine) != 1:
            bad(R_DESIGN, f"E{endpoint} 標「業務邏輯複雜」為是,波段表有 {len(mine)} 步 {DESIGN},要恰好 1 步(Planner 欄只寫 {DESIGN})", line)
        api_waves = [w for _, w, s, e, _ in rows if e == endpoint and "api-plan" in planners.get(s, [])]
        own_planners = {p for _, _, s, e, _ in rows if e == endpoint and planners.get(s) != [DESIGN] for p in planners.get(s, [])}
        in_truth = [p for p in (endpoint_change.get(endpoint) or []) if p.startswith("contracts/")]
        if not api_waves and not in_truth:
            why = f"它的步驟是「{NO_PLANNER}」" if own_planners == {NO_PLANNER} else "這次沒有 api-plan 分析它"
            bad(R_DESIGN, f"E{endpoint} 標「業務邏輯複雜」為是,但沒有契約檔:{why},「這次的變更」欄的先讀清單也沒有 `contracts/` 的檔;{DESIGN} 要從契約的操作拉循序圖,目前不支援沒有契約的端點,改標「—」,或先替它補上契約", line)
        for number, wave, step, _ in mine:
            if api_waves and wave <= max(api_waves):
                bad(R_DESIGN, f"S{step} 的 {DESIGN} 在 wave {wave},E{endpoint} 的 api-plan 在 wave {max(api_waves)};{DESIGN} 要排在 api-plan 的下一波之後,才拿得到契約的操作", number)
    for number, wave, step, _, _ in rows:
        if "data-plan" in planners.get(step, []):
            before = [f"S{s}(wave {w})" for _, w, s, _ in design_steps if w >= wave]
            if before:
                bad(R_DESIGN, f"S{step} 的 data-plan 在 wave {wave},沒有排在 {'、'.join(before)} 的 {DESIGN} 之後;表與欄位要沿用設計文件的命名", number)

    previous_wave = 0
    for expected, (number, wave, step, _, _) in enumerate(rows, start=1):
        if step != expected:
            bad(R_NUMBERING, f"第 {expected} 列的步驟是 S{step},要從 S1 連號", number)
        if wave < previous_wave:
            bad(R_NUMBERING, f"S{step} 的 wave {wave} 比上一列的 {previous_wave} 小", number)
        elif wave > previous_wave + 1:
            bad(R_NUMBERING, f"S{step} 從 wave {previous_wave} 跳到 {wave}", number)
        previous_wave = max(previous_wave, wave)

    by_wave: dict[int, set[int]] = {}
    for _, wave, step, _, _ in rows:
        by_wave.setdefault(wave, set()).add(step)
    for number, wave, step, _, cell in rows:
        others = by_wave[wave] - {step}
        match = PARALLEL.match(cell)
        if cell == "—":
            if others:
                bad(R_PARALLEL, f"S{step} 寫「—」,但同一波還有 {'、'.join(f'S{s}' for s in sorted(others))}", number, cell)
        elif match:
            named = {int(s[1:]) for s in match.group(1).split("、")}
            if named != others:
                expect = "、".join(f"S{s}" for s in sorted(others)) or "沒有其他步驟,要寫「—」"
                bad(R_PARALLEL, f"S{step} 點名的平行步驟和同一波不一致;同一波的其他步驟是 {expect}", number, cell)
        else:
            bad(R_PARALLEL, "「平行」欄要寫成「✅ 與 S<序號>、S<序號> 平行」或「—」", number, cell)

    summary = next(((n, int(m.group(1)), int(m.group(2))) for n, l in waves_section if (m := SUMMARY.search(l))), None)
    if summary is None:
        bad(R_SUMMARY, "找不到「共 W 個 wave、M 個步驟」")
    else:
        if summary[1] != len(by_wave):
            bad(R_SUMMARY, f"結尾寫 {summary[1]} 個 wave,波段表有 {len(by_wave)} 個", summary[0])
        if summary[2] != len(rows):
            bad(R_SUMMARY, f"結尾寫 {summary[2]} 個步驟,波段表有 {len(rows)} 個", summary[0])

    # Documentation 樹:Plan 資料夾與 specs/truth/ 兩個根
    step_endpoint = {step: endpoint for _, _, step, endpoint, _ in rows}
    step_wave = {step: wave for _, wave, step, _, _ in rows}
    produced: set[tuple[int, str]] = set()
    path_steps: dict[tuple[str, str], set[int]] = {}
    outputs: list[dict] = []
    plan_root = args.plan.resolve().parent.relative_to(repo.resolve()).as_posix() + "/" if repo and args.plan.resolve().is_relative_to(repo.resolve()) else None
    entries = documentation_entries(section(lines, "### Documentation (this feature)"))
    for root, number in {e["root"]: e["line"] for e in reversed(entries)}.items():
        if root != TRUTH_ROOT and plan_root and root != plan_root:
            bad(R_OUTPUTS, f"Documentation 樹的根「{root}」不是 plan.md 所在的 Plan 資料夾 {plan_root},也不是 {TRUTH_ROOT};樹只有這兩個根", number)
    for entry in entries:
        number, path = entry["line"], entry["path"]
        kind = "truth" if entry["root"] == TRUTH_ROOT else "plan"
        shown = entry["root"] + path
        m = DOC_OUTPUT.search(entry["comment"])
        if not m:
            if DOC_STEP_COMMENT.search(entry["comment"]):
                expect = "# S<步驟> ADD(E<端點> <介面>,<planner>)或 # S<步驟> MODIFY(…)" if kind == "truth" else "# S<步驟> 產出(E<端點> <介面>,<planner>)"
                bad(R_OUTPUTS, f"{shown} 的註解看不懂;{ROOT_LABEL[kind]} 底下的產出要寫成 {expect}", number, entry["comment"].strip())
            continue
        steps_text, marker, endpoints_text, planner = m.groups()
        line_endpoints = {int(e) for e in re.findall(r"E(\d+)", endpoints_text)}
        where, expect, fits = PLANNER_PATHS.get(planner, ("", "五支 planner 之一", lambda _: False))
        if where != kind or not fits(path):
            bad(R_OUTPUTS, f"{shown} 標成 {planner} 的產出,但 {planner} 的產出要是 {expect}", number)
        if kind == "plan" and marker != "產出":
            bad(R_OUTPUTS, f"{shown} 在 Plan 資料夾底下,註解要寫「{steps_text} 產出(…)」;ADD 與 MODIFY 只用在 {TRUTH_ROOT} 底下的檔", number)
        if kind == "truth":
            if marker == "產出":
                bad(R_TRUTH, f"{shown} 是 Truth 的檔,註解要寫「{steps_text} ADD(…)」或「{steps_text} MODIFY(…)」,標出這個檔是新增還是修改既有的", number)
            else:
                existed = (path in base_files) if base_files is not None else None
                on_disk = (truth / path).is_file() if truth else None
                if truth is None:
                    bad(R_TRUTH, f"找不到 specs/truth,無法對照 {shown};以 --repo 指定專案根目錄", number)
                elif marker == "MODIFY" and existed is False and on_disk:
                    bad(R_TRUTH, f"{shown} 標 MODIFY,但分支起點 {base[:7]} 當時沒有這個檔,它是這次才新增的;改標 ADD", number)
                elif marker == "MODIFY" and not (existed or on_disk):
                    bad(R_TRUTH, f"{shown} 標 MODIFY,但 {truth} 底下沒有這個檔;同一個介面沿用既有的檔名(看 {truth / Path(path).parent} 底下有哪些檔),真的沒有就標 ADD", number)
                elif marker == "ADD" and existed:
                    bad(R_TRUTH, f"{shown} 標 ADD,但分支起點 {base[:7]} 當時已經有這個檔;改標 MODIFY,planner 才會先讀既有的內容再就地修改", number)
        for step in (int(x[1:]) for x in steps_text.split("、")):
            if step not in step_endpoint:
                bad(R_OUTPUTS, f"Documentation 樹有 S{step} 的產出,但波段表沒有 S{step}", number)
                continue
            if step_endpoint[step] not in line_endpoints:
                bad(R_OUTPUTS, f"{shown} 標了 S{step},但沒有標 S{step} 分析的 E{step_endpoint[step]}", number)
            if planner not in planners.get(step, []):
                bad(R_OUTPUTS, f"{shown} 標成 S{step} 的 {planner} 產出,但 S{step} 的 Planner 欄沒有 {planner}", number)
            if kind == "truth" and marker != "產出" and step_endpoint[step] in endpoint_change:
                first_read = endpoint_change[step_endpoint[step]]
                if first_read is None and marker == "MODIFY":
                    bad(R_TRUTH, f"{shown} 標 MODIFY,但 S{step} 分析的 E{step_endpoint[step]} 在端點盤點寫「新增」;端點改寫「修改既有(先讀 `{path}`)」,或這個檔改標 ADD", number)
                elif first_read is not None and marker == "MODIFY" and not any(path == p or (p.endswith("/") and path.startswith(p)) for p in first_read):
                    bad(R_TRUTH, f"{shown} 標 MODIFY,但 E{step_endpoint[step]} 的「這次的變更」欄沒有把 `{path}` 列進先讀的檔", number)
            produced.add((step, planner))
            path_steps.setdefault((kind, path), set()).add(step)
        outputs.append({"root": kind, "path": shown, "steps": [f"S{x[1:]}" for x in steps_text.split("、")], "planner": planner, "action": None if marker == "產出" else marker})
    for step, names in planners.items():
        for name in names:
            if name in PLANNERS and (step, name) not in produced:
                bad(R_OUTPUTS, f"S{step} 指派了 {name},但 Documentation 樹沒有它的產出")
        if names == [NO_PLANNER] and any(s == step for s, _ in produced):
            bad(R_OUTPUTS, f"S{step} 是「{NO_PLANNER}」,Documentation 樹卻列了它的產出")
    for (kind, path), steps in path_steps.items():
        path = (TRUTH_ROOT if kind == "truth" else "") + path
        waves: dict[int, list[int]] = {}
        for step in steps:
            waves.setdefault(step_wave.get(step, 0), []).append(step)
        for wave, same in waves.items():
            if len(same) > 1:
                bad(R_OUTPUTS, f"{path} 由同一波(wave {wave})的 {'、'.join(f'S{x}' for x in sorted(same))} 一起寫,平行的 sub agent 會互相覆蓋")

    # 待決問題
    question_rows = [(n, l.strip()) for n, l in section(lines, "## 待決問題") if re.match(r"\| Q\d", l.strip())]
    for expected, (number, line) in enumerate(question_rows, start=1):
        m = QUESTION_ROW.match(line)
        if not m:
            bad(R_QUESTIONS, "列要寫成「| Q<序號> | S<步驟>、dsl-refine、tasks、testplan 或 implement T<編號>(編號可帶小寫字尾,例如 T122b) | 問題 | 擋住 | 決定 |」", number, line)
            continue
        if int(m.group(1)) != expected:
            bad(R_QUESTIONS, f"第 {expected} 列是 Q{m.group(1)},要從 Q1 連號", number)
        if m.group(2) and int(m.group(2)) not in step_endpoint:
            bad(R_QUESTIONS, f"Q{m.group(1)} 的提出步驟 S{m.group(2)} 不在波段表", number)
        blocked = m.group(4).strip()
        if blocked != "—":
            for step in re.findall(r"S(\d+)", blocked) or ["?"]:
                if not step.isdigit() or int(step) not in step_endpoint:
                    bad(R_QUESTIONS, f"Q{m.group(1)} 的「擋住」欄是「{blocked}」,要是波段表裡的步驟或「—」", number)
        if not m.group(5).strip():
            bad(R_QUESTIONS, f"Q{m.group(1)} 的「決定」欄是空的,還沒決定要寫「待決」", number)

    # 取代先前決定的題目:引用的題目要存在、編號比自己小,而且被取代的那一題註明了「已被 Q<新> 取代」
    decided = {int(m.group(1)): m.group(5) for _, l in question_rows if (m := QUESTION_ROW.match(l))}
    for number, line in question_rows:
        m = QUESTION_ROW.match(line)
        if not m:
            continue
        replace = re.match(r"\s*(?:\*\*)?取代 Q(\d+)[::]", m.group(3))
        if not replace:
            continue
        new_q, old_q = int(m.group(1)), int(replace.group(1))
        if old_q not in decided or old_q >= new_q:
            bad(R_QUESTIONS, f"Q{new_q} 寫「取代 Q{old_q}」,但 Q{old_q} 不在它前面;取代的對象要是表裡更早的一題", number)
        elif f"已被 Q{new_q} 取代" not in decided[old_q]:
            bad(R_QUESTIONS, f"Q{new_q} 取代 Q{old_q},但 Q{old_q} 的「決定」欄沒有註明「(已被 Q{new_q} 取代)」;原文保留,在後面加上這句", number)

    # 規格檔引用的待決問題
    registered = {int(m.group(1)) for _, l in question_rows if (m := QUESTION_ROW.match(l))}
    raised = {int(m.group(2)) for _, l in question_rows if (m := QUESTION_ROW.match(l)) and m.group(2)}
    scanned = 0
    for (kind, output), steps in sorted(path_steps.items()):
        if kind == "truth" and truth is None:
            continue
        home = truth if kind == "truth" else args.plan.parent
        target = home / output
        files = sorted(f for f in target.rglob("*") if f.is_file()) if target.is_dir() else ([target] if target.is_file() else [])
        for file in files:
            try:
                text = file.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            scanned += 1
            name = (TRUTH_ROOT if kind == "truth" else "") + file.relative_to(home).as_posix()
            unnumbered = []
            for number, line in enumerate(text.splitlines(), start=1):
                for ref in QUESTION_REF.finditer(line):
                    if not ref.group(1):
                        unnumbered.append(number)
                        continue
                    for a, b in re.findall(r"Q(\d+)(?:\s*[–-]\s*Q?(\d+))?", ref.group(1)):
                        for q in range(int(a), int(b or a) + 1):
                            if q not in registered:
                                bad(R_REFERENCES, f"{name} 第 {number} 行引用待決問題 Q{q},表裡沒有這一題")
            if unnumbered and not steps & raised:
                owners = "、".join(f"S{s}" for s in sorted(steps))
                where = "、".join(str(n) for n in unnumbered)
                bad(R_REFERENCES, f"{name} 第 {where} 行寫了待決問題但沒有 Q 號,表裡沒有任何一列是 {owners} 提出的")

    # 需求出處
    skipped = args.spec is None
    if not skipped:
        defined = set(re.findall(r"\*\*((?:FR|NFR|SC)-\d+)\*\*", args.spec.read_text(encoding="utf-8")))
        for number, endpoint, row in endpoints:
            cells = CELL_SPLIT.split(row)
            source = cells[-1] + (cells[-2] if len(cells) == 5 else "")
            for rid in REQUIREMENT_ID.findall(source):
                if rid not in defined:
                    bad(R_SOURCES, f"E{endpoint} 的需求出處 {rid} 在 spec.md 裡沒有定義", number, rid)

    passed_evidence = {
        R_ENDPOINTS: f"E1–E{len(endpoints)} 連號,和「涉及 {len(endpoints)} 個端點」一致",
        R_CHANGE: f"{sum(1 for v in endpoint_change.values() if v is None)} 個端點新增、{sum(1 for v in endpoint_change.values() if v is not None)} 個修改既有,先讀的 Truth 檔都存在",
        R_ONCE: f"{len(endpoint_ids)} 個端點在 {DESIGN} 以外的步驟各出現至多 1 次,沒出現的都有 {DESIGN} 那一步",
        R_NUMBERING: f"S1–S{len(rows)} 連號,wave 1–{len(by_wave)} 不遞減不跳號",
        R_PLANNER: f"{len(rows)} 列的「Planner」欄都是五支 planner 或「{NO_PLANNER}」",
        R_DESIGN: (f"{len(complex_endpoints)} 個業務邏輯複雜的端點各有 1 步 {DESIGN},都有契約、排在 api-plan 之後與 data-plan 之前" if complex_endpoints else f"沒有標「是」的端點,也沒有 {DESIGN} 的步驟"),
        R_PARALLEL: f"{len(rows)} 列的「平行」欄都和同一波的步驟一致",
        R_SUMMARY: f"結尾的 {len(by_wave)} 個 wave、{len(rows)} 個步驟和波段表一致",
        R_OUTPUTS: f"{len(produced)} 個步驟與 planner 的組合在 Documentation 樹都有產出,步驟、端點與檔案種類對得上",
        R_TRUTH: (
            f"{sum(1 for o in outputs if o['root'] == 'truth')} 個 Truth 檔都標了 ADD 或 MODIFY,"
            + (f"和分支起點 {base[:7]} 當時的 Truth 對得上" if base_files is not None else "MODIFY 的檔都在磁碟上(沒有分支起點可以對照,ADD 沒有檢查)")
        ),
        R_QUESTIONS: f"「待決問題」表的 {len(question_rows)} 列編號與步驟都存在",
        R_REFERENCES: f"Documentation 樹列出的 {scanned} 個產出檔裡引用的待決問題都登記在表裡",
        R_SOURCES: "沒有給 --spec,沒有檢查" if skipped else "需求出處的編號都在 spec.md 裡有定義",
    }
    checks = []
    for rule in RULES:
        mine = violations[rule]
        checks.append(
            {
                "rule": rule,
                "result": "略過" if rule == R_SOURCES and skipped else ("不過" if mine else "過"),
                "evidence": ";".join((f"第 {v['line']} 行:" if v["line"] else "") + v["reason"] for v in mine) if mine else passed_evidence[rule],
                "violations": mine,
            }
        )
    passed = not any(violations.values())
    report = {"plan": str(args.plan), "spec": str(args.spec) if args.spec else None, "repo": str(repo) if repo else None, "base": base, "passed": passed, "outputs": outputs, "checks": checks}
    print(f"檢查了 {len(endpoints)} 個端點、{len(rows)} 個步驟,{sum(len(v) for v in violations.values())} 個不符項", file=sys.stderr)
    json.dump(report, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
