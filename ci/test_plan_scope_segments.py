"""implement 的 plan_scope.py:回歸延到段尾(regression_deferred)與只能人工驗證的被波及檔(manual_only_affected)。

回歸延到段尾:三個 phase 同一條 subagent 車道、切成同一段時,前兩個的 green_scope 不含回歸那一條(command_files 是 null 的),
  regression_deferred 是 true、regression_deferred_to 是第三個;第三個照舊含回歸。--max-phases 1 時每段只有一個 phase,都不延。
manual_only_affected:〈影響〉表類別是「人工驗證」的檔不進 affected;舊 tasks.md(ch5-1a2b 005,ci/fixtures/005/tasks.md)
  把扣掉 @人工 是 0 個 pickle 的 `features/frontend/對手離開.feature` 排進 Phase 9,要從 affected 移到 manual_only_affected。
  另外「跟著改實作:<理由>」與沒寫理由的「跟著改實作」都當成要突變的來源。
用法:python3 -m unittest ci.test_plan_scope_segments(需要 gherkin-official;沒有時整組跳過)
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

try:
    import gherkin  # noqa: F401
    HAS_GHERKIN = True
except ImportError:
    HAS_GHERKIN = False

ROOT = Path(os.environ.get("SKILLS_ROOT", Path(__file__).resolve().parent.parent / ".agents" / "skills"))
PLAN_SCOPE = ROOT / "implement" / "scripts" / "plan_scope.py"
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "005"
FEATURE = "Feature: {name}\n\n  Scenario: 第一個\n    Given 有一個東西\n"
MANUAL_FEATURE = "Feature: 全是人工\n\n  @人工\n  Scenario: 只能人工看\n    Given 有一個東西\n"
RUNNER = "cd backend && uv run behave --tags=\"not @人工\" ../specs/truth/features/backend"
HEADER = ("# Tasks\n\n## 端點\n\n| Endpoint | `features/` 資料夾 | 資料夾 Runner(排除 `@人工`) | 回歸(不排除 `@人工`) |\n|---|---|---|---|\n"
          f"| E1 後端 | `backend/` | `{RUNNER}` | `cd backend && uv run behave` |\n\n")


def phase(number: int, name: str, first: int) -> str:
    return (f"## Phase {number}: `features/backend/{name}.feature`\n\n- **Endpoint**:E1 後端\n"
            f"- **Runner**:`{RUNNER}/{name}.feature`\n\n"
            f"- [ ] T{first:03d} 🔴 /bdd Red:寫 Step Definition\n- [ ] T{first + 1:03d} 🟢 /bdd Green:讓這個檔全綠\n"
            f"- [ ] T{first + 2:03d} 🔵 /bdd Refactor:整理\n\n")


def run(*args: str) -> tuple[int, dict, str]:
    done = subprocess.run([sys.executable, str(PLAN_SCOPE), *args], capture_output=True, text=True, encoding="utf-8")
    try:
        return done.returncode, json.loads(done.stdout), done.stderr
    except json.JSONDecodeError:
        return done.returncode, {"stdout": done.stdout}, done.stderr


@unittest.skipUnless(HAS_GHERKIN, "沒裝 gherkin-official")
class PlanScopeSegmentsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        self.plan = self.repo / "specs" / "plans" / "001-x"
        self.plan.mkdir(parents=True)
        (self.plan / "plan.md").write_text("# Plan\n\n## 待決問題\n\n| # | 提出的步驟 | 問題 | 擋住 | 決定 |\n|---|---|---|---|---|\n"
                                           "| Q1 | tasks | 甲 | — | 已決定 |\n", encoding="utf-8")
        self.backend = self.repo / "specs" / "truth" / "features" / "backend"
        self.backend.mkdir(parents=True)
        for name in ("甲", "乙", "丙", "既有"):
            (self.backend / f"{name}.feature").write_text(FEATURE.format(name=name), encoding="utf-8")
        (self.backend / "全是人工.feature").write_text(MANUAL_FEATURE, encoding="utf-8")
        self.tasks = self.plan / "tasks.md"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def scope(self, text: str, *extra: str) -> dict:
        self.tasks.write_text(text, encoding="utf-8")
        code, result, err = run("--tasks", str(self.tasks), "--plan", str(self.plan), "--repo", str(self.repo), *extra)
        self.assertEqual(code, 0, err)
        return {p["number"]: p for p in result["phases"]} | {"_result": result}

    def test_regression_deferred_to_segment_end(self) -> None:
        phases = self.scope(HEADER + phase(1, "甲", 1) + phase(2, "乙", 4) + phase(3, "丙", 7))
        self.assertEqual(phases["_result"]["segments"][0]["phases"], [1, 2, 3])
        for number in (1, 2):
            scope = phases[number]["green_scope"]
            self.assertTrue(scope["regression_deferred"], number)
            self.assertEqual(scope["regression_deferred_to"], 3)
            self.assertNotIn(None, scope["command_files"])
            self.assertEqual(len(scope["commands"]), len(scope["command_files"]))
            self.assertFalse(any(c == "cd backend && uv run behave ../specs/truth/features/backend/既有.feature" for c in scope["commands"]))
        last = phases[3]["green_scope"]
        self.assertFalse(last["regression_deferred"])
        self.assertIsNone(last["regression_deferred_to"])
        self.assertEqual(last["command_files"][0], None)
        self.assertEqual(last["commands"][0], last["regression"])
        self.assertIn("既有.feature", last["commands"][0])

    def test_single_phase_segments_keep_regression(self) -> None:
        phases = self.scope(HEADER + phase(1, "甲", 1) + phase(2, "乙", 4) + phase(3, "丙", 7), "--max-phases", "1")
        for number in (1, 2, 3):
            scope = phases[number]["green_scope"]
            self.assertFalse(scope["regression_deferred"])
            self.assertIn(None, scope["command_files"])

    def test_manual_category_and_reason_mutate(self) -> None:
        impact = ("## 影響\n\n| 被波及的 Feature File | 來自哪一列變更 | 類別 | 意思會變的 Rule | 去處 |\n|---|---|---|---|---|\n"
                  "| `features/backend/既有.feature` | 來源甲 | 跟著改實作:Example「第一個」斷言到被改掉的欄位 | — | Phase 1 |\n"
                  "| `features/backend/既有.feature` | 來源乙 | 跟著改實作 | — | Phase 1 |\n"
                  "| `features/backend/既有.feature` | 來源丙 | 跟著改實作(相容擴充):沒有斷言到 | — | Phase 1 |\n"
                  "| `features/backend/全是人工.feature` | 來源甲 | 人工驗證 | — | 完成報告 |\n\n")
        phases = self.scope(HEADER + impact + phase(1, "甲", 1))
        affected = phases[1]["affected"]
        self.assertEqual([a["feature_file"] for a in affected], ["features/backend/既有.feature"])
        self.assertEqual(affected[0]["mutate"], ["來源甲", "來源乙"])
        self.assertEqual(affected[0]["compatible"], ["來源丙"])
        self.assertEqual(phases[1]["manual_only_affected"], [])
        self.assertEqual(phases["_result"]["manual_only_affected"], [{"feature_file": "features/backend/全是人工.feature", "sources": ["來源甲"]}])

    def test_005_zero_pickle_file_moves_to_manual(self) -> None:
        frontend = self.repo / "specs" / "truth" / "features" / "frontend"
        frontend.mkdir(parents=True)
        shutil.copy(FIXTURES / "對手離開.feature", frontend / "對手離開.feature")
        self.tasks.write_text((FIXTURES / "tasks.md").read_text(encoding="utf-8"), encoding="utf-8")
        code, result, err = run("--tasks", str(self.tasks), "--plan", str(self.plan), "--repo", str(self.repo), "--scope", "Phase 9")
        self.assertEqual(code, 0, err)
        nine = next(p for p in result["phases"] if p["number"] == 9)
        files = [a["feature_file"] for a in nine["affected"]]
        self.assertNotIn("features/frontend/對手離開.feature", files)
        self.assertIn("features/frontend/對戰中聊天.feature", files)  # 找不到檔(夾具沒放)的照舊留在 affected
        self.assertEqual([m["feature_file"] for m in nine["manual_only_affected"]], ["features/frontend/對手離開.feature"])
        self.assertIn("manual_only_affected", err)


if __name__ == "__main__":
    unittest.main()
