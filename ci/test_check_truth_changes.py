"""shared/scripts/check_truth_changes.py:符號連結不算 Truth 檔(issue #8)。

fixture 是暫存目錄裡的小 git repo:分支起點只有 specs/truth/features/cli/ 的一個 Feature File 與它的 dsl.md,
之後在 features/cli/ 放 behave 要的 steps、environment.py 符號連結(指到專案根目錄的 behave/ 底下)。
涵蓋:未追蹤的符號連結不必登記;已 commit 的符號連結(mode 120000)不必登記;
對照組:一般的新檔(新的 Feature File)沒登記仍然不過;一般檔被換成符號連結(或反過來)仍要登記。
CheckTruthChangesNewFileTest(issue #13):這次新增的檔清單只能有一列 (整個檔) ADD;design-verify 回寫後多登記的元素列(ADD 或 MODIFY)都不過。
用法:python3 -m unittest ci.test_check_truth_changes(只用標準函式庫與 git)
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

# CHECK_TRUTH_CHANGES 環境變數可以指到別的版本,拿修正前的腳本當對照組
SCRIPT = Path(os.environ.get("CHECK_TRUTH_CHANGES", Path(__file__).resolve().parent.parent / "shared" / "scripts" / "check_truth_changes.py"))

FEATURE = "Feature: 查額度\n  Rule: 顯示剩餘額度\n    Example: 有額度\n      When 使用者執行 quota\n      Then 印出剩餘額度\n"
HEADER = "# Truth 變更清單\n\n| Truth 檔 | 元素 | 動作 | 登記者 | 依據 |\n|---|---|---|---|---|\n"


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True, encoding="utf-8").stdout.strip()


class CheckTruthChangesSymlinkTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        git(self.repo, "init", "-q")
        git(self.repo, "config", "user.email", "ci@example.invalid")
        git(self.repo, "config", "user.name", "ci")
        cli = self.repo / "specs" / "truth" / "features" / "cli"
        cli.mkdir(parents=True)
        (cli / "查額度.feature").write_text(FEATURE, encoding="utf-8")
        (cli / "dsl.md").write_text("# CLI DSL\n", encoding="utf-8")
        steps = self.repo / "behave" / "steps"
        steps.mkdir(parents=True)
        (steps / "cli_steps.py").write_text("", encoding="utf-8")
        (self.repo / "behave" / "environment.py").write_text("import sys\nsys.dont_write_bytecode = True\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "base")
        self.base = git(self.repo, "rev-parse", "HEAD")
        self.cli = cli
        self.plan = self.repo / "specs" / "plans" / "001-quota"
        self.plan.mkdir(parents=True)
        (self.plan / "spec.md").write_text(f"# 規格\n\n**分支起點**:`{self.base}`\n\n- **FR-001** 顯示剩餘額度\n", encoding="utf-8")
        self.write_list([])

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write_list(self, rows: list[str]) -> None:
        (self.plan / "truth-changes.md").write_text(HEADER + "".join(row + "\n" for row in rows), encoding="utf-8")

    def link_steps(self) -> None:
        os.symlink("../../../../behave/steps", self.cli / "steps")
        os.symlink("../../../../behave/environment.py", self.cli / "environment.py")

    def run_check(self) -> tuple[int, dict]:
        result = subprocess.run([sys.executable, str(SCRIPT), "--plan", str(self.plan), "--repo", str(self.repo)], capture_output=True, text=True, encoding="utf-8")
        return result.returncode, json.loads(result.stdout)

    def diff_violations(self, report: dict) -> list[str]:
        check = next(c for c in report["checks"] if c["rule"] == "清單和實際改到的 Truth 檔一致")
        return [v["text"] for v in check["violations"]]

    def test_untracked_symlinks_need_no_row(self) -> None:
        self.link_steps()
        code, report = self.run_check()
        self.assertEqual(self.diff_violations(report), [])
        self.assertEqual(code, 0)

    def test_committed_symlinks_need_no_row(self) -> None:
        self.link_steps()
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "steps 連結")
        self.assertIn("120000", git(self.repo, "ls-files", "-s", "specs/truth/features/cli/steps"))
        code, report = self.run_check()
        self.assertEqual(self.diff_violations(report), [])
        self.assertEqual(code, 0)

    def test_regular_new_file_still_needs_row(self) -> None:
        # 對照組:同一個資料夾裡的一般新檔沒登記,照樣不過;符號連結不會出現在不符項裡
        self.link_steps()
        (self.cli / "查歷史.feature").write_text(FEATURE.replace("查額度", "查歷史"), encoding="utf-8")
        code, report = self.run_check()
        self.assertEqual(code, 1)
        self.assertEqual(self.diff_violations(report), ["features/cli/查歷史.feature"])

    def test_regular_new_file_with_row_passes(self) -> None:
        self.link_steps()
        (self.cli / "查歷史.feature").write_text(FEATURE.replace("查額度", "查歷史"), encoding="utf-8")
        self.write_list(["| `features/cli/查歷史.feature` | (整個檔) | ADD | dsl-refine | FR-001 |"])
        code, report = self.run_check()
        self.assertEqual(self.diff_violations(report), [])
        self.assertEqual(code, 0)

    def test_regular_file_replaced_by_symlink_still_needs_row(self) -> None:
        # 對照組:原本是 Truth 內容的一般檔被換成符號連結,內容變了,要登記
        (self.cli / "dsl.md").unlink()
        os.symlink("../../../../behave/environment.py", self.cli / "dsl.md")
        code, report = self.run_check()
        self.assertEqual(code, 1)
        self.assertEqual(self.diff_violations(report), ["features/cli/dsl.md"])



DESIGN = "# 後端設計\n\n## §5.1 模組\n\n| 模組 | 內含類別 |\n|---|---|\n| 模4 | CardService |\n"
WHOLE = "| `design/backend.md` | (整個檔) | ADD | design-plan | FR-001 |"


class CheckTruthChangesNewFileTest(unittest.TestCase):
    """這次新增的設計文件:回寫之後清單仍只有 design-plan 那一列 (整個檔) ADD。"""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        git(self.repo, "init", "-q")
        git(self.repo, "config", "user.email", "ci@example.invalid")
        git(self.repo, "config", "user.name", "ci")
        (self.repo / "specs" / "truth").mkdir(parents=True)
        (self.repo / "specs" / "truth" / "techstack.md").write_text("# 技術堆疊\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "base")
        base = git(self.repo, "rev-parse", "HEAD")
        design = self.repo / "specs" / "truth" / "design"
        design.mkdir()
        # 回寫之後的樣子:§5.1 模4 多了 Settings
        (design / "backend.md").write_text(DESIGN.replace("CardService", "CardService、Settings"), encoding="utf-8")
        self.plan = self.repo / "specs" / "plans" / "001-card"
        self.plan.mkdir(parents=True)
        (self.plan / "spec.md").write_text(f"# 規格\n\n**分支起點**:`{base}`\n\n- **FR-001** 做卡\n", encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def run_with(self, rows: list[str]) -> tuple[int, list[dict]]:
        (self.plan / "truth-changes.md").write_text(HEADER + "".join(row + "\n" for row in rows), encoding="utf-8")
        result = subprocess.run([sys.executable, str(SCRIPT), "--plan", str(self.plan), "--repo", str(self.repo)], capture_output=True, text=True, encoding="utf-8")
        report = json.loads(result.stdout)
        check = next(c for c in report["checks"] if c["rule"] == "清單和實際改到的 Truth 檔一致")
        return result.returncode, check["violations"]

    def test_whole_file_row_only_passes(self) -> None:
        code, violations = self.run_with([WHOLE])
        self.assertEqual(violations, [])
        self.assertEqual(code, 0)

    def test_extra_element_add_fails(self) -> None:
        # 修正前這一份會過:每一列都是 ADD
        code, violations = self.run_with([WHOLE, "| `design/backend.md` | 類別 Settings | ADD | design-verify | FR-001 |"])
        self.assertEqual(code, 1)
        self.assertEqual([v["text"] for v in violations], ["design/backend.md"])
        self.assertIn("只登記一列", violations[0]["reason"])

    def test_extra_element_modify_fails(self) -> None:
        code, violations = self.run_with([WHOLE, "| `design/backend.md` | 模組 模4 | MODIFY | design-verify | FR-001 |"])
        self.assertEqual(code, 1)
        self.assertEqual([v["text"] for v in violations], ["design/backend.md"])

    def test_element_add_without_whole_file_fails(self) -> None:
        code, violations = self.run_with(["| `design/backend.md` | 模組 模4 | ADD | design-plan | FR-001 |"])
        self.assertEqual(code, 1)
        self.assertEqual([v["text"] for v in violations], ["design/backend.md"])


if __name__ == "__main__":
    unittest.main()
