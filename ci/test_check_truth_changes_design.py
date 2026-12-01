"""shared/scripts/check_truth_changes.py:design/ 底下設計文件的列不要求 CH。

設計文件是端點的內部結構(類別、模式、模組),不是對外行為;spec.md 的 CH 只指到 Feature File 的 Rule,
design-plan 刪掉舊的類別或模式、design-verify 經使用者決定刪掉沒建的類別時,寫不出 CH。
  - design/ 的 DELETE 沒有 CH → 過
  - 對照組:features/ 的 Rule DELETE 沒有 CH → 仍然不過;contracts/ 的 DELETE 沒有 CH → 仍然不過;
    features/ 的既有 Rule MODIFY 沒有 CH → 仍然不過;techstack.md 的 DELETE 沒有研究項 → 仍然不過
fixture 是暫存目錄裡的小 git repo,分支起點有 Feature File、契約、techstack.md 與設計文件,之後各自改一點。
CHECK_TRUTH_CHANGES 環境變數可以指到別的版本,拿修正前的腳本當對照組。
用法:python3 -m unittest ci.test_check_truth_changes_design(只用標準函式庫與 git)
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(os.environ.get("CHECK_TRUTH_CHANGES", Path(__file__).resolve().parent.parent / "shared" / "scripts" / "check_truth_changes.py"))
HEADER = "# Truth 變更清單\n\n| Truth 檔 | 元素 | 動作 | 登記者 | 依據 |\n|---|---|---|---|---|\n"
FEATURE = "Feature: 查額度\n  Rule: 顯示剩餘額度\n    Example: 有額度\n      When 使用者執行 quota\n      Then 印出剩餘額度\n"
R_CH = "刪除與修改既有 Rule 的列有 CH 當依據"


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True, encoding="utf-8").stdout.strip()


class DesignRowsNeedNoChTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        git(self.repo, "init", "-q")
        git(self.repo, "config", "user.email", "ci@example.invalid")
        git(self.repo, "config", "user.name", "ci")
        truth = self.repo / "specs" / "truth"
        self.files = {
            "features/cli/查額度.feature": FEATURE,
            "contracts/cli.openapi.yaml": "openapi: 3.0.0\npaths: {}\n",
            "techstack.md": "# 技術堆疊\n\n- Python\n- uv\n",
            "design/cli.md": "# 設計文件 — cli\n\nclass QuotaClient\nclass OldFormatter\n",
        }
        for name, text in self.files.items():
            (truth / name).parent.mkdir(parents=True, exist_ok=True)
            (truth / name).write_text(text, encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "base")
        base = git(self.repo, "rev-parse", "HEAD")
        self.plan = self.repo / "specs" / "plans" / "002-quota"
        self.plan.mkdir(parents=True)
        (self.plan / "spec.md").write_text(f"# 規格\n\n**分支起點**:`{base}`\n\n- **FR-001** 顯示剩餘額度\n", encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def touch(self, name: str) -> None:
        path = self.repo / "specs" / "truth" / name
        path.write_text(path.read_text(encoding="utf-8") + "\n改了一點\n", encoding="utf-8")

    def run_with(self, changed: str, row: str) -> list[str]:
        self.touch(changed)
        (self.plan / "truth-changes.md").write_text(HEADER + row + "\n", encoding="utf-8")
        result = subprocess.run([sys.executable, str(SCRIPT), "--plan", str(self.plan), "--repo", str(self.repo)],
                                capture_output=True, text=True, encoding="utf-8")
        report = json.loads(result.stdout)
        check = next(c for c in report["checks"] if c["rule"] == R_CH)
        return [v["text"] for v in check["violations"]]

    def test_design_delete_without_ch_passes(self) -> None:
        self.assertEqual(self.run_with("design/cli.md", "| `design/cli.md` | 類別 OldFormatter | DELETE | design-plan | FR-001 |"), [])

    def test_feature_rule_delete_without_ch_still_fails(self) -> None:
        self.assertEqual(len(self.run_with("features/cli/查額度.feature", "| `features/cli/查額度.feature` | Rule「顯示剩餘額度」 | DELETE | dsl-refine | FR-001 |")), 1)

    def test_feature_rule_modify_without_ch_still_fails(self) -> None:
        self.assertEqual(len(self.run_with("features/cli/查額度.feature", "| `features/cli/查額度.feature` | Rule「顯示剩餘額度」 | MODIFY | dsl-refine | FR-001 |")), 1)

    def test_contract_delete_without_ch_still_fails(self) -> None:
        self.assertEqual(len(self.run_with("contracts/cli.openapi.yaml", "| `contracts/cli.openapi.yaml` | `paths./quota` | DELETE | api-plan | FR-001 |")), 1)

    def test_techstack_delete_without_research_still_fails(self) -> None:
        self.assertEqual(len(self.run_with("techstack.md", "| `techstack.md` | 一覽列「uv」 | DELETE | technical-research | FR-001 |")), 1)


if __name__ == "__main__":
    unittest.main()
