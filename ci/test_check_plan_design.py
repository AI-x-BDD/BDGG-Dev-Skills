"""system-analysis 的 check_plan.py:業務邏輯複雜的端點指派 design-plan。

情境是社群機器人:後端 E1 有狀態機(FR-002)、NFR-001 明講要能新增狀態,〈端點盤點〉「業務邏輯複雜」欄標「是(① FR-002;③ NFR-001)」。
  - 正例:S1 api-plan → S3 design-plan(下一波)→ S4 data-plan(再下一波),Documentation 樹有 specs/truth/design/backend.md → 過
  - 正例(契約已在 Truth):這次 API 不變,E1 只有 design-plan 那一步,先讀清單有 contracts/bot.asyncapi.yaml → 過
  - 對照組 A:拿掉 design-plan 那一步 → R_DESIGN 不過
  - 對照組 B:design-plan 和 api-plan 同一波 → R_DESIGN 不過
  - 對照組 C:data-plan 排在 design-plan 之前 → R_DESIGN 不過
  - 對照組 D:舊的 5 欄盤點表 → R_CHANGE 不過,訊息點出少了「業務邏輯複雜」欄
  - 對照組 E:「是」沒附判準與需求編號 → R_CHANGE 不過
  - 沒有契約的端點(無合適的 planner)標「是」→ R_DESIGN 不過,訊息講明是因為沒有契約檔
  - 回歸:system-analysis 的 templates/plan.example.md(沒有複雜端點)照樣全過
CHECK_PLAN 環境變數可以指到別的版本(例如改前的版本當對照組)。
用法:python3 -m unittest ci.test_check_plan_design
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(os.environ.get("SKILLS_ROOT", Path(__file__).resolve().parent.parent / ".agents" / "skills"))
SCRIPT = Path(os.environ.get("CHECK_PLAN", ROOT / "system-analysis" / "scripts" / "check_plan.py"))
EXAMPLE = ROOT / "system-analysis" / "templates" / "plan.example.md"
PLAN_DIR = "specs/plans/001-chat-bot"
R_CHANGE = "「這次的變更」欄寫新增或修改既有"
R_SOURCES = "需求出處的編號都在 spec.md 裡"
R_DESIGN = "業務邏輯複雜的端點有一步 design-plan"

SPEC = """# 規格: 社群機器人

**分支起點**:`{base}`

### 使用者故事 1 - 和機器人互動(Priority: P1)

- **FR-001** 成員在聊天室發訊息,機器人回應
- **FR-002** 機器人有正常、錄音、知識王三個狀態,同一則訊息在不同狀態下的處理不同
- **FR-003** 成員可以下 king、record、stop-recording 指令
- **FR-004** 機器人記住每位成員的指令額度
- **NFR-001** 未來會新增狀態與轉移,不必修改既有的機器人
"""

HEAD = """# 系統分析規劃: 社群機器人

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md) | **Techstack**: [techstack.md](../../truth/techstack.md) | **Date**: 2026-11-30

## Project Structure

### Documentation (this feature)

```text
specs/plans/001-chat-bot/
├── spec.md              # 輸入(specify 產出)
├── truth-changes.md     # 輸入(specify 建立;改 Truth 的 Skill 各自登記)
├── features/acceptance/ # 輸入(spec-by-example 產出)
├── research.md          # 輸入(technical-research 產出)
├── plan.md              # 本文件
└── ui/                  # S2 產出(E3 前端,ui-plan)

specs/truth/
├── techstack.md         # 輸入(technical-research 維護)
{truth_tree}
```

### Source Code (repository root)

```text
backend/                 # E1 後端
frontend/                # E3 前端
```

**Structure Decision**: 前後端各一個 workspace

## 分析流程規劃

### 端點盤點

這次需求涉及 3 個端點。每個端點視為一個獨立系統,分析的對象是它對外的介面:

{inventory}

### 分析波段

| Wave | 步驟 | 介面 | Planner | 平行 | 排在這一波的理由 |
|---|---|---|---|---|---|
{waves}

共 {wave_count} 個 wave、4 個步驟:依波段表。

## 待決問題

| Q | 提出的步驟 | 問題與可選的做法 | 擋住 | 決定 |
|---|---|---|---|---|
| Q1 | S3 | 模式清單:狀態模式(FR-002、NFR-001)、命令模式(FR-003);就是這兩個嗎 | S4 | 待決 |
"""

BACKEND_NEW = "| E1 | 後端 WebSocket 訊息協定(Node) | WebSocket 訊息:聊天、指令、狀態切換的事件 | 新增 | {complex} | FR-001–FR-003、NFR-001 |"
BACKEND_TRUTH = "| E1 | 後端 WebSocket 訊息協定(Node) | WebSocket 訊息:聊天、指令、狀態切換的事件 | 修改既有(先讀 `contracts/bot.asyncapi.yaml`) | {complex} | FR-002、NFR-001 |"
OTHERS = """| E2 | 資料庫(SQLite) | 資料表、關聯、唯一性與狀態約束 | 新增 | — | FR-004 |
| E3 | 前端畫面與互動(瀏覽器) | 畫面與互動:聊天室、指令的回應 | 新增 | — | FR-001 |"""
TABLE_HEAD = "| # | 端點 | 介面 | 這次的變更 | 業務邏輯複雜 | 需求出處 |\n|---|---|---|---|---|---|"
COMPLEX = "是(① FR-002;③ NFR-001)"

TREE_NEW = """├── contracts/
│   └── bot.asyncapi.yaml      # S1 ADD(E1 後端 WebSocket 訊息協定,api-plan)
├── design/
│   └── backend.md             # S3 ADD(E1 後端 WebSocket 訊息協定,design-plan)
└── data/
    └── bot.dbml               # S4 ADD(E2 資料庫,data-plan)"""

WAVES_GOOD = """| 1 | S1 | E1 後端 WebSocket 訊息協定 | api-plan | ✅ 與 S2 平行 | 直接由 FR 推出,不依賴其他介面 |
| 1 | S2 | E3 前端畫面與互動 | ui-plan | ✅ 與 S1 平行 | 直接由使用者故事推出,不依賴其他介面 |
| 2 | S3 | E1 後端 WebSocket 訊息協定 | design-plan | — | 從 S1 定下的契約操作拉循序圖 |
| 3 | S4 | E2 資料庫 | data-plan | — | 要存什麼由 S1 的操作決定,命名沿用 S3 的設計文件 |"""


def plan(inventory: str, waves: str, tree: str = TREE_NEW, wave_count: int = 3) -> str:
    return HEAD.format(truth_tree=tree, inventory=inventory, waves=waves, wave_count=wave_count)


def good_inventory(backend: str = BACKEND_NEW, complex_cell: str = COMPLEX) -> str:
    return TABLE_HEAD + "\n" + backend.format(complex=complex_cell) + "\n" + OTHERS


class DesignPlanTest(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = tempfile.TemporaryDirectory()
        self.repo = Path(self.dir.name)

    def tearDown(self) -> None:
        self.dir.cleanup()

    def build(self, contract_in_truth: bool = False) -> Path:
        truth = self.repo / "specs" / "truth"
        truth.mkdir(parents=True)
        (truth / "techstack.md").write_text("# 技術堆疊\n\n- 語言:TypeScript\n", encoding="utf-8")
        if contract_in_truth:
            (truth / "contracts").mkdir()
            (truth / "contracts" / "bot.asyncapi.yaml").write_text("asyncapi: 3.0.0\n", encoding="utf-8")
        git = ["git", "-C", str(self.repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
        subprocess.run(git[:3] + ["init", "-q"], check=True)
        subprocess.run(git + ["add", "-A"], check=True)
        subprocess.run(git + ["commit", "-qm", "base"], check=True)
        base = subprocess.run(git + ["rev-parse", "--short", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
        folder = self.repo / PLAN_DIR
        (folder / "features" / "acceptance").mkdir(parents=True)
        (folder / "spec.md").write_text(SPEC.format(base=base), encoding="utf-8")
        return folder

    def check(self, folder: Path, text: str) -> tuple[int, dict]:
        (folder / "plan.md").write_text(text, encoding="utf-8")
        done = subprocess.run([sys.executable, str(SCRIPT), "--plan", str(folder / "plan.md"), "--spec", str(folder / "spec.md")],
                              capture_output=True, text=True, encoding="utf-8")
        self.assertIn(done.returncode, (0, 1), done.stderr)
        return done.returncode, json.loads(done.stdout)

    def failed(self, report: dict) -> dict[str, str]:
        return {c["rule"]: c["evidence"] for c in report["checks"] if c["result"] == "不過"}

    def assert_only(self, report: dict, prefix: str, phrase: str) -> None:
        failed = self.failed(report)
        hits = [rule for rule in failed if rule.startswith(prefix)]
        self.assertEqual(len(hits), 1, json.dumps(failed, ensure_ascii=False))
        self.assertIn(phrase, failed[hits[0]])

    def test_api_design_data_passes(self) -> None:
        code, report = self.check(self.build(), plan(good_inventory(), WAVES_GOOD))
        self.assertEqual(self.failed(report), {})
        self.assertEqual(code, 0)
        design = [o for o in report["outputs"] if o["planner"] == "design-plan"]
        self.assertEqual(design, [{"root": "truth", "path": "specs/truth/design/backend.md", "steps": ["S3"], "planner": "design-plan", "action": "ADD"}])

    def test_contract_already_in_truth_passes(self) -> None:
        tree = """├── design/
│   └── backend.md             # S1 ADD(E1 後端 WebSocket 訊息協定,design-plan)
└── data/
    └── bot.dbml               # S3 ADD(E2 資料庫,data-plan)"""
        waves = """| 1 | S1 | E1 後端 WebSocket 訊息協定 | design-plan | ✅ 與 S2 平行 | 讀既有的 `contracts/bot.asyncapi.yaml`,不依賴這次的其他介面 |
| 1 | S2 | E3 前端畫面與互動 | ui-plan | ✅ 與 S1 平行 | 直接由使用者故事推出,不依賴其他介面 |
| 2 | S3 | E2 資料庫 | data-plan | — | 命名沿用 S1 的設計文件 |"""
        text = plan(good_inventory(BACKEND_TRUTH), waves, tree, wave_count=2).replace("4 個步驟", "3 個步驟").replace("| S3 | 模式清單", "| S1 | 模式清單").replace("| S4 | 待決 |", "| S3 | 待決 |")
        code, report = self.check(self.build(contract_in_truth=True), text)
        self.assertEqual(self.failed(report), {})
        self.assertEqual(code, 0)

    def test_a_missing_design_step_fails(self) -> None:
        waves = WAVES_GOOD.replace("| 2 | S3 | E1 後端 WebSocket 訊息協定 | design-plan | — | 從 S1 定下的契約操作拉循序圖 |\n", "").replace("| 3 | S4 |", "| 2 | S3 |")
        tree = TREE_NEW.replace("├── design/\n│   └── backend.md             # S3 ADD(E1 後端 WebSocket 訊息協定,design-plan)\n", "").replace("S4 ADD", "S3 ADD")
        text = plan(good_inventory(), waves, tree, wave_count=2).replace("4 個步驟", "3 個步驟").replace("| S3 | 模式清單", "| S1 | 模式清單").replace("| S4 | 待決 |", "| S3 | 待決 |")
        code, report = self.check(self.build(), text)
        self.assertEqual(code, 1)
        self.assert_only(report, R_DESIGN, "波段表有 0 步 design-plan")

    def test_b_design_same_wave_as_api_fails(self) -> None:
        waves = """| 1 | S1 | E1 後端 WebSocket 訊息協定 | api-plan | ✅ 與 S2、S3 平行 | 直接由 FR 推出 |
| 1 | S2 | E3 前端畫面與互動 | ui-plan | ✅ 與 S1、S3 平行 | 直接由使用者故事推出 |
| 1 | S3 | E1 後端 WebSocket 訊息協定 | design-plan | ✅ 與 S1、S2 平行 | 由 FR 推出 |
| 2 | S4 | E2 資料庫 | data-plan | — | 命名沿用 S3 的設計文件 |"""
        code, report = self.check(self.build(), plan(good_inventory(), waves, wave_count=2))
        self.assertEqual(code, 1)
        self.assert_only(report, R_DESIGN, "要排在 api-plan 的下一波之後")

    def test_c_data_before_design_fails(self) -> None:
        waves = """| 1 | S1 | E1 後端 WebSocket 訊息協定 | api-plan | ✅ 與 S2 平行 | 直接由 FR 推出 |
| 1 | S2 | E3 前端畫面與互動 | ui-plan | ✅ 與 S1 平行 | 直接由使用者故事推出 |
| 2 | S3 | E1 後端 WebSocket 訊息協定 | design-plan | ✅ 與 S4 平行 | 從 S1 定下的契約操作拉循序圖 |
| 2 | S4 | E2 資料庫 | data-plan | ✅ 與 S3 平行 | 要存什麼由 S1 的操作決定 |"""
        code, report = self.check(self.build(), plan(good_inventory(), waves, wave_count=2))
        self.assertEqual(code, 1)
        self.assert_only(report, R_DESIGN, "沒有排在 S3(wave 2) 的 design-plan 之後")

    def test_d_old_five_columns_fails(self) -> None:
        old = "| # | 端點 | 介面 | 這次的變更 | 需求出處 |\n|---|---|---|---|---|\n" + "\n".join(
            row.replace(" | — |", " |", 1) for row in (BACKEND_NEW.replace(" | {complex} |", " |") + "\n" + OTHERS).splitlines())
        code, report = self.check(self.build(), plan(old, WAVES_GOOD))
        self.assertEqual(code, 1)
        failed = self.failed(report)
        hits = [rule for rule in failed if rule.startswith(R_CHANGE)]
        self.assertEqual(len(hits), 1, json.dumps(failed, ensure_ascii=False))
        self.assertIn("舊格式少了「業務邏輯複雜」欄", failed[hits[0]])

    def test_e_yes_without_evidence_fails(self) -> None:
        code, report = self.check(self.build(), plan(good_inventory(complex_cell="是(狀態很多)"), WAVES_GOOD))
        self.assertEqual(code, 1)
        failed = self.failed(report)
        self.assertIn("判準編號(①–④)與至少一個需求編號", failed[next(r for r in failed if r.startswith(R_CHANGE))])

    def test_f_undefined_requirement_in_complex_cell_fails(self) -> None:
        code, report = self.check(self.build(), plan(good_inventory(complex_cell="是(① FR-999)"), WAVES_GOOD))
        self.assertEqual(code, 1)
        self.assert_only(report, R_SOURCES, "FR-999")

    def test_no_contract_endpoint_fails_with_reason(self) -> None:
        inventory = TABLE_HEAD + "\n" + BACKEND_NEW.format(complex=COMPLEX) + "\n" + OTHERS
        waves = WAVES_GOOD.replace("| 1 | S1 | E1 後端 WebSocket 訊息協定 | api-plan |", "| 1 | S1 | E1 後端 WebSocket 訊息協定 | 無合適的 planner |")
        tree = TREE_NEW.replace("├── contracts/\n│   └── bot.asyncapi.yaml      # S1 ADD(E1 後端 WebSocket 訊息協定,api-plan)\n", "")
        code, report = self.check(self.build(), plan(inventory, waves, tree))
        self.assertEqual(code, 1)
        evidence = self.failed(report)[next(r for r in self.failed(report) if r.startswith(R_DESIGN))]
        self.assertIn("沒有契約檔", evidence)
        self.assertIn("它的步驟是「無合適的 planner」", evidence)
        self.assertIn("目前不支援沒有契約的端點", evidence)

    def test_regression_plan_example_passes(self) -> None:
        folder = self.repo / "specs" / "plans" / "001-photo-album-organizer"
        (self.repo / "specs" / "truth").mkdir(parents=True)
        folder.mkdir(parents=True)
        shutil.copy(EXAMPLE, folder / "plan.md")
        done = subprocess.run([sys.executable, str(SCRIPT), "--plan", str(folder / "plan.md")], capture_output=True, text=True, encoding="utf-8")
        report = json.loads(done.stdout)
        self.assertEqual(self.failed(report), {})
        self.assertEqual(done.returncode, 0)


if __name__ == "__main__":
    unittest.main()
