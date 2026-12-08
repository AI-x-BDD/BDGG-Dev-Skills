"""system-analysis 的 check_plan.py:沒有 HTTP、DB、UI、compose 的專案(issue #4)。

bash 工具專案只有一個端點 E1 安裝指令,專案自己對外的命令列介面沒有合適的 planner;
plan.md〈分析波段〉S1 寫「無合適的 planner」,Documentation 樹只有輸入,specs/truth/ 只有 techstack.md。
  - 這份 plan.md 要過 check_plan(全部步驟都無合適的 planner 是合法的規劃,SOP 從 Phase 2 Step 5 直接跳到交出產出)
  - 對照組:同一份把 S1 改指派 api-plan → 不過(api-plan 沒有產出)
CHECK_PLAN 環境變數可以指到別的版本。
用法:python3 -m unittest ci.test_check_plan_no_planner
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(os.environ.get("SKILLS_ROOT", Path(__file__).resolve().parent.parent / ".agents" / "skills"))
SCRIPT = Path(os.environ.get("CHECK_PLAN", ROOT / "system-analysis" / "scripts" / "check_plan.py"))
PLAN_DIR = "specs/plans/001-install-cli"

SPEC = """# 規格: 安裝指令

**分支起點**:`{base}`

### 使用者故事 1 - 一鍵安裝(Priority: P1)

- **FR-001** 執行 `bin/setup.sh` 時把設定連結到家目錄,成功回 0
- **FR-002** 重複執行不覆蓋使用者改過的檔,結束碼 3 並在 stderr 說明
"""
PLAN = """# 系統分析規劃: 安裝指令

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md) | **Techstack**: [techstack.md](../../truth/techstack.md) | **Date**: 2026-11-30

## Project Structure

### Documentation (this feature)

```text
specs/plans/001-install-cli/
├── spec.md              # 輸入(specify 產出)
├── truth-changes.md     # 輸入(specify 建立;改 Truth 的 Skill 各自登記)
├── features/acceptance/ # 輸入(spec-by-example 產出)
├── research.md          # 輸入(technical-research 產出)
└── plan.md              # 本文件

specs/truth/
└── techstack.md         # 輸入(technical-research 維護)
```

### Source Code (repository root)

```text
bin/setup.sh             # E1 安裝指令
tests/                   # E1 的 Step Definition
```

**Structure Decision**: 單一 bash 腳本,不打包 image

## 分析流程規劃

### 端點盤點

這次需求涉及 1 個端點。每個端點視為一個獨立系統,分析的對象是它對外的介面:

| # | 端點 | 介面 | 這次的變更 | 業務邏輯複雜 | 需求出處 |
|---|---|---|---|---|---|
| E1 | 安裝指令(bash) | 命令列參數、結束碼、stdout 與 stderr 的格式 | 新增 | — | FR-001、FR-002 |

### 分析波段

| Wave | 步驟 | 介面 | Planner | 平行 | 排在這一波的理由 |
|---|---|---|---|---|---|
| 1 | S1 | E1 安裝指令 | {planner} | — | 只有這一個介面,不依賴任何介面 |

共 1 個 wave、1 個步驟:Wave 1 一個介面。

## 待決問題

| Q | 提出的步驟 | 問題與可選的做法 | 擋住 | 決定 |
|---|---|---|---|---|
"""


class NoPlannerPlanTest(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = tempfile.TemporaryDirectory()
        self.repo = Path(self.dir.name)
        (self.repo / "specs" / "truth").mkdir(parents=True)
        (self.repo / "specs" / "truth" / "techstack.md").write_text("# 技術堆疊\n\n- 語言:bash\n", encoding="utf-8")
        git = ["git", "-C", str(self.repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
        subprocess.run(git[:3] + ["init", "-q"], check=True)
        subprocess.run(git + ["add", "-A"], check=True)
        subprocess.run(git + ["commit", "-qm", "base"], check=True)
        base = subprocess.run(git + ["rev-parse", "--short", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
        self.plan = self.repo / PLAN_DIR
        (self.plan / "features" / "acceptance").mkdir(parents=True)
        (self.plan / "spec.md").write_text(SPEC.format(base=base), encoding="utf-8")

    def tearDown(self) -> None:
        self.dir.cleanup()

    def check(self, planner: str) -> tuple[int, dict]:
        (self.plan / "plan.md").write_text(PLAN.format(planner=planner), encoding="utf-8")
        done = subprocess.run([sys.executable, str(SCRIPT), "--plan", str(self.plan / "plan.md"), "--spec", str(self.plan / "spec.md")],
                              capture_output=True, text=True, encoding="utf-8")
        self.assertIn(done.returncode, (0, 1), done.stderr)
        return done.returncode, json.loads(done.stdout)

    def test_all_no_planner_passes(self) -> None:
        code, report = self.check("無合適的 planner")
        self.assertTrue(report["passed"], json.dumps(report, ensure_ascii=False)[:800])
        self.assertEqual(code, 0)

    def test_cli_assigned_api_plan_fails(self) -> None:
        code, report = self.check("api-plan")
        self.assertEqual(code, 1)
        self.assertIn("S1 指派了 api-plan,但 Documentation 樹沒有它的產出", json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    unittest.main()
