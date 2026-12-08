"""沒有規格檔的端點(issue #6):check_tasks.py 的 `⚙ 無(<理由>)`、estimate_tasks.py 的 --unit-minutes,以及骨架不再引用 acceptance 的 dsl.md。

fixture 是暫存目錄裡的 bash 工具專案(git repo):一個端點 E1 安裝指令、沒有 contracts/、data/、ui/、deploy/,
plan.md〈分析波段〉S1 是「無合適的 planner」,另有一份 Plan 的 acceptance。對照組把 S1 改成 api-plan、放一份 OpenAPI。
涵蓋:
  ⚙ 無      沒有規格檔 + phase 寫 ⚙ 無(理由)→ 整份過;有規格檔(api-plan)卻寫無 → 不過;沒寫理由 → 不過;
            寫在任務層 → 不過;和另一行 ⚙ 一起寫 → 不過;拿掉 ⚙ → 不過(⚙ 仍然必填)
  單價      --unit-minutes 5 → 估得出時間;0 → exit 2;和 --previous-report 一起給 → exit 2;都不給 → 無法估時
  引用      tasks 的骨架、範例、規範與 SKILL.md 不再出現 `features/acceptance/dsl.md`(spec-by-example 不產這個檔)
CHECK_TASKS、ESTIMATE_TASKS 環境變數可以指到別的版本(例如改前的版本當對照組)。
用法:uv run --with pyyaml --with 'pydbml>=1.1,<2' --with 'gherkin-official>=43.0.0,<44' python -m unittest ci.test_tasks_no_spec_endpoint
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / ".agents" / "skills" / "tasks"
CHECK = Path(os.environ.get("CHECK_TASKS", ROOT / "shared" / "scripts" / "check_tasks.py"))
ESTIMATE = Path(os.environ.get("ESTIMATE_TASKS", SKILL / "scripts" / "estimate_tasks.py"))
PLAN_DIR = "specs/plans/001-install-cli"
C_FIELDS = "Feature File phase 都寫了"

SPEC = "# 規格: 安裝指令\n\n**狀態**:已核准\n\n### 使用者故事 1 - 一鍵安裝(Priority: P1)\n\n- **FR-001** 執行 `bin/setup.sh` 時把設定連結到家目錄,成功回 0\n"
PLAN = """# 系統分析規劃: 安裝指令

## 分析流程規劃

### 端點盤點

這次需求涉及 1 個端點。每個端點視為一個獨立系統,分析的對象是它對外的介面:

| # | 端點 | 介面 | 這次的變更 | 業務邏輯複雜 | 需求出處 |
|---|---|---|---|---|---|
| E1 | 安裝指令(bash) | {interface} | 新增 | — | FR-001 |

### 分析波段

| Wave | 步驟 | 介面 | Planner | 平行 | 排在這一波的理由 |
|---|---|---|---|---|---|
| 1 | S1 | E1 安裝指令 | {planner} | — | 只有這一個介面 |

共 1 個 wave、1 個步驟:Wave 1 一個介面。

## 待決問題

| Q | 提出的步驟 | 問題與可選的做法 | 擋住 | 決定 |
|---|---|---|---|---|
"""
CHANGES = "| Truth 檔 | 元素 | 動作 | 登記者 | 依據 |\n|---|---|---|---|---|\n| `features/cli/安裝.feature` | (整個檔) | ADD | dsl-refine | FR-001 |\n"
FEATURE = ("# language: zh-TW\n功能: 安裝\n\n  規則: 安裝成功回 0\n\n    @001-US1-CLI-01 @001-FR-001\n    場景: 第一次安裝\n"
           "      當 執行 \"bin/setup.sh\"\n      那麼 結束碼是 0\n")
DSL = ("# DSL: cli\n\n## 介面來源\n\n| 介面 | 來源 | 依據 |\n|---|---|---|\n"
       "| `bin/setup.sh` 的參數與結束碼 | 假設 | `specs/plans/001-install-cli/plan.md`〈端點盤點〉E1 只列出要分析的項目,沒有規格檔 |\n")
ACCEPTANCE = "# language: zh-TW\n功能: 安裝旅程\n\n  @US1 @FR-001\n  場景: 新機器第一次安裝\n    當 執行 \"bin/setup.sh\"\n    那麼 結束碼是 0\n"
OPENAPI = "openapi: 3.1.0\ninfo: {title: status, version: \"1\"}\npaths:\n  /status:\n    get:\n      responses: {\"200\": {description: ok}}\n"
GEAR_E1 = "- ⚙ 無(E1 在 plan.md〈分析波段〉是「無合適的 planner」,沒有規格檔;介面見 plan.md〈端點盤點〉E1)"
GEAR_ALL = "- ⚙ 無(每個端點在 plan.md〈分析波段〉都是「無合適的 planner」,沒有規格檔)"
TASKS = f"""# Tasks: 安裝指令

## 端點

| Endpoint | `features/` 資料夾 | 資料夾 Runner(排除 `@人工`) | 回歸(不排除 `@人工`) | 測試支援資料夾 |
|---|---|---|---|---|
| E1 安裝指令 | `cli/` | `bats-gherkin --tags "not @人工" specs/truth/features/cli` | `bats-gherkin specs/truth/features/cli`(cli 全部) | `tests/steps/` |
| 跨端點 | `acceptance/` | `bats-gherkin --tags "not @人工" {PLAN_DIR}/features/acceptance` | 無(acceptance 只在這次迭代跑) | `tests/steps/` |

- **呼叫關係**:無

## 影響

| 被波及的 Feature File | 來自哪一列變更 | 類別 | 意思會變的 Rule | 去處 |
|---|---|---|---|---|
| 沒有 | | | | |

可能波及:0 個檔,不逐列判讀

追不到:0 項

---

## Phase 1: `features/cli/安裝.feature`

- **Endpoint**:E1 安裝指令
- **範圍**:ADD (整個檔)
- **Story**:US1(P1)🎯 MVP
- **Runner**:`bats-gherkin --tags "not @人工" specs/truth/features/cli/安裝.feature`
{GEAR_E1}
- 📎 `spec.md` § FR-001

- [ ] T001 🔴 /bdd Red:在 `tests/steps/cli_steps.sh`(新檔)寫這個檔的 Step Definition,每個 Scenario 都有紅燈證據
- [ ] T002 🟢 /bdd Green:在 `bin/setup.sh`(新檔)讓這個檔全綠
- [ ] T003 🔵 /bdd Refactor:範圍限 `bin/`

---

## Phase 2: `features/acceptance/安裝旅程.feature`

- **Endpoint**:跨端點(真的 bash 跑真的指令)
- **Story**:US1(P1)
- **Runner**:`bats-gherkin --tags "not @人工" {PLAN_DIR}/features/acceptance/安裝旅程.feature`
{GEAR_ALL}
- 📎 `spec.md` § FR-001

- [ ] T004 🔴 /bdd Red:在 `tests/steps/journey_steps.sh`(新檔)照 `specs/truth/features/cli/dsl.md` 的句型寫這個檔的 Step Definition,每個 Scenario 都有紅燈證據
- [ ] T005 🟢 /bdd Green:在 `bin/setup.sh`(新檔)讓這個檔全綠
- [ ] T006 🔵 /bdd Refactor:範圍限 `bin/`

**Checkpoint**: 〈端點〉表每一列的「資料夾 Runner」與「回歸」都全綠

---

## Phase 3: 全域測試區

**Purpose**: 照 `spec.md` 的 SC 與 NFR 量測跨故事的成功標準

- **不排量測的 SC、NFR**:無;只能人工量的:無

**Checkpoint**: 沒有量測項目
"""


class NoSpecEndpointTest(unittest.TestCase):
    def build(self, with_spec: bool) -> Path:
        repo = Path(self.dir.name) / ("with-spec" if with_spec else "no-spec")
        plan = repo / PLAN_DIR
        (plan / "features" / "acceptance").mkdir(parents=True)
        (repo / "specs" / "truth" / "features" / "cli").mkdir(parents=True)
        (repo / "tests" / "steps").mkdir(parents=True)
        (repo / "bin").mkdir()
        (plan / "spec.md").write_text(SPEC, encoding="utf-8")
        planner, interface = ("api-plan", "HTTP API:狀態查詢") if with_spec else ("無合適的 planner", "命令列參數、結束碼、stdout 與 stderr 的格式")
        (plan / "plan.md").write_text(PLAN.format(planner=planner, interface=interface), encoding="utf-8")
        (plan / "truth-changes.md").write_text(CHANGES, encoding="utf-8")
        (plan / "features" / "acceptance" / "安裝旅程.feature").write_text(ACCEPTANCE, encoding="utf-8")
        (repo / "specs" / "truth" / "features" / "cli" / "安裝.feature").write_text(FEATURE, encoding="utf-8")
        (repo / "specs" / "truth" / "features" / "cli" / "dsl.md").write_text(DSL, encoding="utf-8")
        (repo / "specs" / "truth" / "techstack.md").write_text("# 技術堆疊\n\n- 語言:bash\n", encoding="utf-8")
        if with_spec:
            (repo / "specs" / "truth" / "contracts").mkdir()
            (repo / "specs" / "truth" / "contracts" / "status.openapi.yaml").write_text(OPENAPI, encoding="utf-8")
        for keep in ("tests/steps/.keep", "bin/.keep"):
            (repo / keep).write_text("", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "init"], check=True)
        return repo

    def setUp(self) -> None:
        self.dir = tempfile.TemporaryDirectory()

    def tearDown(self) -> None:
        self.dir.cleanup()

    def check(self, repo: Path, tasks: str) -> tuple[int, dict]:
        path = repo / PLAN_DIR / "tasks.md"
        path.write_text(tasks, encoding="utf-8")
        done = subprocess.run([sys.executable, str(CHECK), "--tasks", str(path), "--plan", str(repo / PLAN_DIR), "--repo", str(repo)],
                              capture_output=True, text=True, encoding="utf-8")
        self.assertIn(done.returncode, (0, 1), done.stderr)
        return done.returncode, json.loads(done.stdout)

    def failed(self, report: dict) -> dict[str, str]:
        return {c["check"]: " ".join(v["reason"] for v in c["violations"]) for c in report["checks"] if c["result"] == "不過"}

    def test_no_spec_gear_none_passes(self) -> None:
        code, report = self.check(self.build(False), TASKS)
        self.assertEqual(self.failed(report), {})
        self.assertEqual(code, 0)

    def test_with_spec_gear_none_fails(self) -> None:
        _, report = self.check(self.build(True), TASKS)
        reasons = next(v for k, v in self.failed(report).items() if k.startswith(C_FIELDS))
        self.assertIn("指派了 api-plan", reasons)
        self.assertIn("跨端點", reasons)

    def test_no_reason_fails(self) -> None:
        _, report = self.check(self.build(False), TASKS.replace(GEAR_E1, "- ⚙ 無"))
        self.assertIn("要寫成 `⚙ 無(<理由>)`", next(v for k, v in self.failed(report).items() if k.startswith(C_FIELDS)))

    def test_task_level_fails(self) -> None:
        tasks = TASKS.replace("每個 Scenario 都有紅燈證據\n- [ ] T002", "每個 Scenario 都有紅燈證據\n  - ⚙ 無(任務層)\n- [ ] T002")
        _, report = self.check(self.build(False), tasks)
        self.assertIn("任務層寫了 ⚙ 無", next(v for k, v in self.failed(report).items() if k.startswith(C_FIELDS)))

    def test_mixed_with_other_gear_fails(self) -> None:
        tasks = TASKS.replace(GEAR_E1, GEAR_E1 + "\n- ⚙ `specs/truth/contracts/status.openapi.yaml` § `paths./status.get`")
        _, report = self.check(self.build(True), tasks)
        self.assertIn("又寫了其他 ⚙", next(v for k, v in self.failed(report).items() if k.startswith(C_FIELDS)))

    def test_missing_gear_still_fails(self) -> None:
        _, report = self.check(self.build(False), TASKS.replace(GEAR_E1 + "\n", "").replace(GEAR_ALL + "\n", ""))
        self.assertIn("沒有 phase 層的 ⚙", next(v for k, v in self.failed(report).items() if k.startswith(C_FIELDS)))

    def estimate(self, repo: Path, *extra: str) -> subprocess.CompletedProcess:
        path = repo / PLAN_DIR / "tasks.md"
        path.write_text(TASKS, encoding="utf-8")
        return subprocess.run([sys.executable, str(ESTIMATE), "--tasks", str(path), "--plan", str(repo / PLAN_DIR), "--repo", str(repo),
                               "--endpoint-test-minutes", "E1=1", "--endpoint-test-minutes", "跨端點=1", *extra],
                              capture_output=True, text=True, encoding="utf-8")

    def test_unit_minutes(self) -> None:
        repo = self.build(False)
        done = self.estimate(repo, "--unit-minutes", "5")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("2 個 Scenario × 5 分", done.stdout)
        self.assertIn("--unit-minutes 直接給的", done.stdout)
        self.assertIn("無法估時", self.estimate(repo).stdout)
        self.assertEqual(self.estimate(repo, "--unit-minutes", "0").returncode, 2)
        report = Path(self.dir.name) / "report.md"
        report.write_text("每 Scenario 7 分\n", encoding="utf-8")
        self.assertEqual(self.estimate(repo, "--unit-minutes", "5", "--previous-report", str(report)).returncode, 2)

    def test_no_acceptance_dsl_reference(self) -> None:
        for path in [SKILL / "SKILL.md", *sorted((SKILL / "templates").glob("*.md")), *sorted((SKILL / "rules").glob("*.md"))]:
            with self.subTest(path=path.name):
                self.assertNotIn("acceptance/dsl.md", path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
