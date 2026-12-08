"""implement 的 check_features.py(Acceptance Gate)遇到 tasks.md 有 phase、Feature File 卻不存在時,要算沒對上,不能默默通過。

全範圍與 --scope 指到缺檔 phase 兩種都要 exit 1,且 uncovered 列出缺的檔;範圍沒碰到缺檔的 phase 時不受影響。
Plan / Truth 分離之後(2026-11-25):--plan 給 Plan 資料夾、--repo 給專案根目錄;要有 phase 的檔是 Plan 的 features/acceptance 加上
truth-changes.md 裡 ADD / MODIFY 的 Truth Feature File,specs/truth 裡清單沒列到的檔不在範圍內;既有的檔預期通過數算整個檔,
scenarios 只列 tag 帶這次 plan 前綴的。
用法:python3 -m unittest ci.test_check_features(需要 gherkin-official;沒裝時整組跳過)
"""

import json
import os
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
CHECK_FEATURES = ROOT / "implement" / "scripts" / "check_features.py"

FEATURE = "Feature: 範例\n\n  Scenario: 第一個\n    Given 有一個東西\n"
CHANGES_HEAD = "# Truth 變更清單\n\n| Truth 檔 | 元素 | 動作 | 登記者 | 依據 |\n|---|---|---|---|---|\n"
TRUTH_FEATURE = ("Feature: 既有的檔\n\n  Rule: 沒動的\n\n    @001-US1-BE-01\n    Example: 舊的\n      Given 有一個東西\n\n"
                 "  Rule: 這次改的\n\n    @001-US1-BE-02 @002-US1-BE-01\n    Example: 改過的\n      Given 有一個東西\n\n"
                 "    @002-US1-BE-02\n    Example: 新的\n      Given 有一個東西\n")
RUNNER = "- **Runner**:`echo 1 scenario passed, 0 failed, 0 skipped`\n"
REMOVE_PHASE = ("## Phase {n}: `features/{name}`\n\n- **Endpoint**:E1 後端\n- **範圍**:DELETE Rule「被刪的」\n{runner}- 📎 `spec.md` § CH-002\n\n"
                "- [X] T{n}01 🗑 移除:刪掉 `a.py` 裡被刪的 Rule 的 Step Definition\n\n")
PHASE = ("## Phase {n}: `features/{name}`\n\n- **Endpoint**:E1 後端\n- **Story**:US1(P1)\n- **Runner**:`echo 1 scenario passed, 0 failed, 0 skipped`\n\n"
         "- [X] T{n}01 🔴 /bdd Red:寫 `a.py`\n- [X] T{n}02 🟢 /bdd Green:寫 `b.py`\n- [X] T{n}03 🔵 /bdd Refactor:範圍限 `src/`\n\n")


def run(tasks: Path, plan: Path, repo: Path, scope: str | None = None) -> tuple[int, dict]:
    cmd = [sys.executable, str(CHECK_FEATURES), "--tasks", str(tasks), "--plan", str(plan), "--repo", str(repo)]
    if scope:
        cmd += ["--scope", scope]
    done = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    try:
        return done.returncode, json.loads(done.stdout)
    except json.JSONDecodeError:
        return done.returncode, {"stdout": done.stdout, "stderr": done.stderr}


@unittest.skipUnless(HAS_GHERKIN, "沒裝 gherkin-official")
class MissingFeatureFileTest(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = tempfile.TemporaryDirectory()
        base = Path(self.dir.name)
        self.plan = base / "specs" / "plans" / "002-x"
        (self.plan / "features" / "acceptance").mkdir(parents=True)
        (self.plan / "features" / "acceptance" / "exists.feature").write_text(FEATURE, encoding="utf-8")
        (self.plan / "truth-changes.md").write_text(CHANGES_HEAD, encoding="utf-8")
        self.tasks = self.plan / "tasks.md"
        self.tasks.write_text("# Tasks\n\n" + PHASE.format(n=1, name="acceptance/exists.feature") + PHASE.format(n=2, name="acceptance/gone.feature"), encoding="utf-8")

    def tearDown(self) -> None:
        self.dir.cleanup()

    def test_full_scope_missing_file_is_uncovered(self) -> None:
        code, result = run(self.tasks, self.plan, Path(self.dir.name))
        self.assertEqual(code, 1, result)
        self.assertEqual([u["feature"] for u in result["uncovered"]], ["features/acceptance/gone.feature"])
        self.assertEqual(result["uncovered"][0]["phase"], 2)

    def test_scope_on_missing_phase_is_uncovered(self) -> None:
        code, result = run(self.tasks, self.plan, Path(self.dir.name), "Phase 2")
        self.assertEqual(code, 1, result)
        self.assertEqual([u["feature"] for u in result["uncovered"]], ["features/acceptance/gone.feature"])

    def test_scope_not_touching_missing_phase_passes(self) -> None:
        code, result = run(self.tasks, self.plan, Path(self.dir.name), "Phase 1")
        self.assertEqual(code, 0, result)
        self.assertEqual(result["uncovered"], [])


@unittest.skipUnless(HAS_GHERKIN, "沒裝 gherkin-official")
class TruthFeatureFileTest(unittest.TestCase):
    """Feature File 在 specs/truth:範圍由 truth-changes.md 決定,既有的檔算整個檔。"""

    def setUp(self) -> None:
        self.dir = tempfile.TemporaryDirectory()
        self.repo = Path(self.dir.name)
        self.plan = self.repo / "specs" / "plans" / "002-x"
        self.plan.mkdir(parents=True)
        backend = self.repo / "specs" / "truth" / "features" / "backend"
        backend.mkdir(parents=True)
        (backend / "改過.feature").write_text(TRUTH_FEATURE, encoding="utf-8")
        (backend / "沒動.feature").write_text(FEATURE, encoding="utf-8")
        (backend / "新增.feature").write_text(FEATURE, encoding="utf-8")
        self.tasks = self.plan / "tasks.md"

    def tearDown(self) -> None:
        self.dir.cleanup()

    def write(self, rows: list[str], phases: str) -> None:
        (self.plan / "truth-changes.md").write_text(CHANGES_HEAD + "".join(f"{row}\n" for row in rows), encoding="utf-8")
        self.tasks.write_text("# Tasks\n\n" + phases, encoding="utf-8")

    def test_existing_file_counts_whole_file_and_lists_only_this_plan(self) -> None:
        phase = PHASE.format(n=1, name="backend/改過.feature").replace("echo 1 scenario passed", "echo 3 scenarios passed")
        self.write(["| `features/backend/改過.feature` | Rule「這次改的」 | MODIFY | dsl-refine | CH-001 |"], phase)
        code, result = run(self.tasks, self.plan, self.repo)
        self.assertEqual(code, 0, result)
        entry = result["files"][0]
        self.assertEqual([entry["feature"], entry["expected"], entry["todo"], entry["untouched"]], ["features/backend/改過.feature", 3, 2, 1])
        self.assertEqual([s["case_id"] for s in entry["scenarios"]], ["002-US1-BE-01", "002-US1-BE-02"])
        self.assertEqual([f["feature"] for f in result["files"]], ["features/backend/改過.feature"], "沒動.feature 不在清單裡,不該被要求有 phase")

    def test_runner_passing_only_this_plan_scenarios_is_uncovered(self) -> None:
        phase = PHASE.format(n=1, name="backend/改過.feature").replace("echo 1 scenario passed", "echo 2 scenarios passed")
        self.write(["| `features/backend/改過.feature` | Rule「這次改的」 | MODIFY | dsl-refine | CH-001 |"], phase)
        code, result = run(self.tasks, self.plan, self.repo)
        self.assertEqual(code, 1, result)
        self.assertIn("預期 3 個", result["uncovered"][0]["problems"][0])

    def test_added_file_without_phase_is_uncovered(self) -> None:
        self.write(["| `features/backend/改過.feature` | Rule「這次改的」 | MODIFY | dsl-refine | CH-001 |",
                    "| `features/backend/新增.feature` | (整個檔) | ADD | dsl-refine | FR-001 |"],
                   PHASE.format(n=1, name="backend/改過.feature").replace("echo 1 scenario passed", "echo 3 scenarios passed"))
        code, result = run(self.tasks, self.plan, self.repo)
        self.assertEqual(code, 1, result)
        self.assertEqual([u["feature"] for u in result["uncovered"]], ["features/backend/新增.feature"])
        self.assertIn("沒有 phase", result["uncovered"][0]["problems"][0])

    def test_delete_only_file_needs_phase_with_remove_task(self) -> None:
        rows = ["| `features/backend/沒動.feature` | Rule「被刪的」 | DELETE | dsl-refine | CH-002 |",
                "| `features/backend/新增.feature` | (整個檔) | ADD | dsl-refine | FR-001 |"]
        self.write(rows, PHASE.format(n=1, name="backend/新增.feature"))
        code, result = run(self.tasks, self.plan, self.repo)
        self.assertEqual(code, 1, result)
        self.assertEqual([u["feature"] for u in result["uncovered"]], ["features/backend/沒動.feature"])
        self.write(rows, PHASE.format(n=1, name="backend/新增.feature") + REMOVE_PHASE.format(n=2, name="backend/沒動.feature", runner=RUNNER))
        code, result = run(self.tasks, self.plan, self.repo)
        self.assertEqual(code, 0, result)
        entry = next(f for f in result["files"] if f["feature"] == "features/backend/沒動.feature")
        self.assertEqual([entry["expected"], entry["todo"], entry["untouched"], entry["run"]["counts"]["passed"]], [1, 0, 1, 1])
        self.assertEqual(result["truth_changes"], {"files": 2, "ADD": 1, "MODIFY": 0, "DELETE": 1})

    def test_delete_phase_without_remove_task_is_uncovered(self) -> None:
        self.write(["| `features/backend/沒動.feature` | Rule「被刪的」 | DELETE | dsl-refine | CH-002 |"],
                   PHASE.format(n=1, name="backend/沒動.feature"))
        code, result = run(self.tasks, self.plan, self.repo)
        self.assertEqual(code, 1, result)
        self.assertIn("缺少步驟:🗑", result["uncovered"][0]["problems"])

    def test_whole_file_deleted_needs_checked_remove_task_and_no_runner(self) -> None:
        rows = ["| `features/backend/刪掉.feature` | (整個檔) | DELETE | dsl-refine | CH-003 |"]
        self.write(rows, REMOVE_PHASE.format(n=1, name="backend/刪掉.feature", runner=""))
        code, result = run(self.tasks, self.plan, self.repo)
        self.assertEqual(code, 0, result)
        self.assertEqual([result["files"][0]["deleted"], result["files"][0]["run"]], [True, None])
        self.write(rows, REMOVE_PHASE.format(n=1, name="backend/刪掉.feature", runner="").replace("[X]", "[ ]"))
        code, result = run(self.tasks, self.plan, self.repo)
        self.assertEqual(code, 1, result)
        self.assertEqual(result["uncovered"][0]["problems"], ["任務未勾選:T101"])

    def test_untouched_manual_scenarios_are_not_listed_again(self) -> None:
        text = TRUTH_FEATURE.replace("    @001-US1-BE-01\n", "    @001-US1-BE-01 @人工\n").replace("    @002-US1-BE-02\n", "    @002-US1-BE-02 @人工\n")
        (self.repo / "specs" / "truth" / "features" / "backend" / "改過.feature").write_text(text, encoding="utf-8")
        self.write(["| `features/backend/改過.feature` | Rule「這次改的」 | MODIFY | dsl-refine | CH-001 |"], PHASE.format(n=1, name="backend/改過.feature"))
        code, result = run(self.tasks, self.plan, self.repo)
        self.assertEqual(code, 0, result)
        self.assertEqual(len(result["manual_lines"]), 1)
        self.assertIn("@002-US1-BE-02", result["manual_lines"][0])
        self.assertEqual([result["summary"]["manual"], result["summary"]["manual_untouched"]], [1, 1])

    def test_phase_title_relative_to_repo_root_is_accepted(self) -> None:
        phase = PHASE.format(n=1, name="x").replace("`features/x`", "`specs/truth/features/backend/新增.feature`")
        self.write(["| `features/backend/新增.feature` | (整個檔) | ADD | dsl-refine | FR-001 |"], phase)
        code, result = run(self.tasks, self.plan, self.repo)
        self.assertEqual(code, 0, result)
        self.assertEqual(result["files"][0]["phase"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
