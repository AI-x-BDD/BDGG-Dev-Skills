"""analyze 認得設計文件:preflight 只在清單有 design/ 的列時加跑設計文件的檢查;check_analysis 接受「回哪一步」寫 /design-plan。

  - 清單有 design/ 的列 → checks_for 多出 design/<端點>.md(design-plan 的 check_design.py,--contract 是檔頭的入口契約)
    與「設計文件的引用與登記」(本 skill 的 check_design_links.py)
  - 對照組:清單沒有 design/ 的列 → checks_for 和沒有這次修改時一樣,不含任何設計文件的檢查
  - 「回哪一步」寫 /design-plan → 欄位值那一項不過的列裡沒有它;對照組:寫 /no-such-skill → 仍然不過
PREFLIGHT、CHECK_ANALYSIS 環境變數可以指到別的版本,拿修改前的腳本當對照組。
用法:python3 -m unittest ci.test_analyze_design(只用標準函式庫)
"""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ANALYZE = ROOT / ".claude" / "skills" / "analyze"
PREFLIGHT = Path(os.environ.get("PREFLIGHT", ANALYZE / "scripts" / "preflight.py"))
CHECK_ANALYSIS = Path(os.environ.get("CHECK_ANALYSIS", ANALYZE / "scripts" / "check_analysis.py"))
HEADER = "# Truth 變更清單\n\n| Truth 檔 | 元素 | 動作 | 登記者 | 依據 |\n|---|---|---|---|---|\n"
R_VALUES = "類別、嚴重度、狀態與回哪一步只用規定的值"


def load_preflight():
    sys.dont_write_bytecode = True  # 不在 skill 的 scripts/ 留下 __pycache__,否則 .agents 與 .claude 的鏡像比對會不過
    spec = importlib.util.spec_from_file_location("preflight_under_test", PREFLIGHT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PreflightDesignTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        truth = self.repo / "specs" / "truth"
        (truth / "contracts").mkdir(parents=True)
        (truth / "contracts" / "cli.openapi.yaml").write_text("openapi: 3.0.0\n", encoding="utf-8")
        (truth / "contracts" / "web.openapi.yaml").write_text("openapi: 3.0.0\n", encoding="utf-8")
        (truth / "design").mkdir()
        (truth / "design" / "cli.md").write_text("# 設計文件 — cli\n\n> 入口契約:`specs/truth/contracts/cli.openapi.yaml`(循序圖的入口是它的操作)\n", encoding="utf-8")
        self.plan = self.repo / "specs" / "plans" / "002-quota"
        self.plan.mkdir(parents=True)
        self.preflight = load_preflight()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def checks(self, rows: list[str]) -> list[tuple[str, Path, list[str]]]:
        (self.plan / "truth-changes.md").write_text(HEADER + "".join(r + "\n" for r in rows), encoding="utf-8")
        return self.preflight.checks_for(self.plan.resolve(), self.repo.resolve())

    def test_design_rows_add_design_checks(self) -> None:
        checks = self.checks(["| `design/cli.md` | 流程 流1 | MODIFY | design-plan | FR-001 |"])
        targets = [target for target, _, _ in checks]
        self.assertIn("design/cli.md", targets)
        self.assertIn("設計文件的引用與登記", targets)
        design = next(c for c in checks if c[0] == "design/cli.md")
        self.assertEqual(design[1].parent.parent.name, "design-plan")
        self.assertEqual(design[1].name, "check_design.py")
        contracts = [design[2][i + 1] for i, arg in enumerate(design[2]) if arg == "--contract"]
        self.assertEqual([Path(c).name for c in contracts], ["cli.openapi.yaml"])
        links = next(c for c in checks if c[0] == "設計文件的引用與登記")
        self.assertEqual(links[1].name, "check_design_links.py")

    def test_no_design_rows_no_design_checks(self) -> None:
        checks = self.checks(["| `techstack.md` | 一覽列「uv」 | MODIFY | technical-research | R1 |"])
        targets = [target for target, _, _ in checks]
        self.assertEqual(targets, ["truth-changes.md", "spec.md", "plan.md", "tasks.md"])


class CheckAnalysisSkillsTest(unittest.TestCase):
    def run_with(self, skill: str) -> list[str]:
        example = (ANALYZE / "templates" / "analysis.example.md").read_text(encoding="utf-8")
        line = next(l for l in example.splitlines() if l.startswith("| A3 |"))
        changed = line.rsplit("|", 2)[0] + f"| `{skill}` |"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "analysis.md"
            path.write_text(example.replace(line, changed), encoding="utf-8")
            result = subprocess.run([sys.executable, str(CHECK_ANALYSIS), "--analysis", str(path)], capture_output=True, text=True, encoding="utf-8")
        report = json.loads(result.stdout[result.stdout.index("{"):])
        check = next(c for c in report["checks"] if c["rule"] == R_VALUES)
        return [v["text"] for v in check["violations"] if v["text"].startswith("| A3 |")]

    def test_design_plan_is_accepted(self) -> None:
        self.assertEqual(self.run_with("/design-plan"), [])

    def test_unknown_skill_still_fails(self) -> None:
        self.assertEqual(len(self.run_with("/no-such-skill")), 1)


if __name__ == "__main__":
    unittest.main()
