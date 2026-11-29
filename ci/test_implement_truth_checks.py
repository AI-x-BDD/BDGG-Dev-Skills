"""implement 的 check_deleted_rules.py 與 check_regression.py。

fixture 是暫存目錄裡的小 git repo:一個 Feature File 兩條 Rule,分支起點之後刪掉一條;runner 是假的 `backend/behave.sh`,
依 `backend/mode` 的內容印出 behave 格式的計數(old:舊 Example 通過;new:失敗;undef:步驟 undefined;short:少跑一個)。
涵蓋:舊行為還在 → still_green、exit 1;已改掉 → red、exit 0;步驟 undefined → not_runnable、exit 1;暫時的檔執行完一定刪掉;
只取被刪的那條 Rule(暫時的檔不含另一條);沒有分支起點 → exit 2;
回歸通過數等於資料夾的 Scenario 數 → 過;少一個 → 不過;回歸欄寫「無」的列不跑。
用法:uv run --with 'gherkin-official>=43.0.0,<44' python -m unittest ci.test_implement_truth_checks
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "implement" / "scripts"
FEATURE = """Feature: 判定勝負

  Rule: 猜中就贏

    @001-US1-BE-01
    Example: 猜中
      When 甲 猜中
      Then 甲 贏

  Rule: 對局結束後房間關閉

    @001-US1-BE-02
    Example: 結束後再猜
      When 甲 再猜
      Then 被拒絕
"""
RUNNER = """#!/bin/sh
cp "$1" seen.feature 2>/dev/null
case "$(cat mode)" in
  old) echo "1 scenario passed, 0 failed, 0 skipped" ;;
  new) echo "0 scenarios passed, 1 failed, 0 skipped"; exit 1 ;;
  undef) echo "0 scenarios passed, 0 failed, 0 skipped"; echo "0 steps passed, 0 failed, 0 skipped, 1 undefined"; exit 1 ;;
  partial) echo "0 scenarios passed, 1 failed, 1 skipped"; exit 1 ;;
  short) echo "0 scenarios passed, 0 failed, 0 skipped" ;;
esac
"""
TASKS = """# Tasks

## 端點

| Endpoint | `features/` 資料夾 | 資料夾 Runner | 回歸 |
|---|---|---|---|
| E2 後端 | `backend/` | `cd backend && sh behave.sh ../specs/truth/features/backend` | `cd backend && sh behave.sh ../specs/truth/features/backend`(全部) |
| 跨端點 | `acceptance/` | `cd frontend && npx playwright test` | 無(不進回歸) |

## Phase 1: `features/backend/判定勝負.feature`
"""


def git(cwd: Path, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(cwd), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                          capture_output=True, text=True, encoding="utf-8", check=True)
    return done.stdout.strip()


class TruthChecksTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        repo = self.repo = Path(self.tmp.name)
        self.feature = repo / "specs" / "truth" / "features" / "backend" / "判定勝負.feature"
        self.feature.parent.mkdir(parents=True)
        self.feature.write_text(FEATURE, encoding="utf-8")
        (repo / "backend").mkdir()
        (repo / "backend" / "behave.sh").write_text(RUNNER, encoding="utf-8")
        git(repo, "init", "-q")
        git(repo, "add", ".")
        git(repo, "commit", "-q", "-m", "起點")
        base = git(repo, "rev-parse", "HEAD")
        self.feature.write_text(FEATURE.split("  Rule: 對局結束後房間關閉")[0], encoding="utf-8")
        self.plan = repo / "specs" / "plans" / "004-再來一局"
        self.plan.mkdir(parents=True)
        (self.plan / "spec.md").write_text(f"# 規格\n\n**分支起點**:`{base}`\n", encoding="utf-8")
        (self.plan / "truth-changes.md").write_text(
            "| Truth 檔 | 元素 | 動作 | 登記者 | 依據 |\n|---|---|---|---|---|\n"
            "| `features/backend/判定勝負.feature` | Rule「對局結束後房間關閉」 | DELETE | dsl-refine | CH-001 |\n", encoding="utf-8")
        (self.plan / "tasks.md").write_text(TASKS, encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def run_script(self, name: str, mode: str, *extra: str) -> tuple[int, dict | str]:
        (self.repo / "backend" / "mode").write_text(mode, encoding="utf-8")
        args = [sys.executable, str(SCRIPTS / name), "--tasks", str(self.plan / "tasks.md"), "--repo", str(self.repo), *extra]
        done = subprocess.run(args, capture_output=True, text=True, encoding="utf-8")
        try:
            return done.returncode, json.loads(done.stdout)
        except json.JSONDecodeError:
            return done.returncode, done.stderr

    def deleted(self, mode: str, *extra: str) -> tuple[int, dict | str]:
        return self.run_script("check_deleted_rules.py", mode, "--plan", str(self.plan), *extra)

    def test_old_behaviour_still_there(self) -> None:
        code, report = self.deleted("old")
        self.assertEqual(code, 1, report)
        self.assertEqual(report["rules"][0]["verdict"], "still_green")
        self.assertIn("CH-001", report["lines"][0])

    def test_old_example_fails_is_red(self) -> None:
        code, report = self.deleted("new", "--phase", "1")
        self.assertEqual(code, 0, report)
        self.assertEqual(report["summary"], {"rules": 1, "red": 1, "still_green": 0, "not_runnable": 0})
        seen = (self.repo / "backend" / "seen.feature").read_text(encoding="utf-8")
        self.assertIn("對局結束後房間關閉", seen)
        self.assertNotIn("猜中就贏", seen, "暫時的檔只放被刪的那條 Rule")
        self.assertEqual(sorted(p.name for p in self.feature.parent.iterdir()), ["判定勝負.feature"], "暫時的檔要刪掉")

    def test_undefined_steps_are_not_runnable(self) -> None:
        code, report = self.deleted("undef")
        self.assertEqual(code, 1, report)
        self.assertEqual(report["rules"][0]["verdict"], "not_runnable")
        self.assertIn("undefined", report["rules"][0]["reason"])

    def test_failed_with_skipped_is_not_runnable(self) -> None:
        code, report = self.deleted("partial")
        self.assertEqual(code, 1, report)
        self.assertEqual(report["rules"][0]["verdict"], "not_runnable")
        self.assertIn("skipped", report["rules"][0]["reason"])

    def test_cucumber_js_keeps_feature_suffix(self) -> None:
        sys.path.insert(0, str(SCRIPTS))
        try:
            import check_deleted_rules
        finally:
            sys.path.remove(str(SCRIPTS))
        name = "已刪除的Rule_1_判定勝負.feature"
        command = check_deleted_rules.command_for("cd frontend && npx cucumber-js ../specs/truth/features/frontend", "frontend", name)
        self.assertTrue(command.endswith(f"../specs/truth/features/frontend/{name}"), command)
        command = check_deleted_rules.command_for("cd frontend && npx playwright test ../specs/truth/features/frontend", "frontend", name)
        self.assertTrue(command.endswith("frontend/已刪除的Rule_1_判定勝負"), command)

    def test_missing_base_exits_2(self) -> None:
        (self.plan / "spec.md").write_text("# 規格\n", encoding="utf-8")
        self.assertEqual(self.deleted("new")[0], 2)

    def test_regression_counts_scenarios(self) -> None:
        code, report = self.run_script("check_regression.py", "old")
        self.assertEqual(code, 0, report)
        self.assertEqual(report["endpoints"][0]["total"], 1)
        self.assertEqual([s["endpoint"] for s in report["skipped"]], ["跨端點"])
        code, report = self.run_script("check_regression.py", "short")
        self.assertEqual(code, 1, report)
        self.assertIn("差 1 個", report["endpoints"][0]["problems"][0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
