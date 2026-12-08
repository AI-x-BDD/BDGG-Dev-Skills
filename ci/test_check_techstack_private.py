"""technical-research/scripts/check_techstack.py:〈依賴〉的「私有開發」一類。

以樣板範例 templates/techstack.template.example.md 當 techstack.md,配一份最小的 research.md 與 truth-changes.md。
對照組:範例原樣要過;拿掉「私有開發」那一行(加這一類之前的舊格式)也要過;
把它移到「系統套件」之後、個數寫錯、寫成不認得的類別名稱(例如「後端 BDD」)都要判不過。
用法:python3 -m unittest ci.test_check_techstack_private(只用標準函式庫)
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "technical-research"
SCRIPT = SKILL / "scripts" / "check_techstack.py"
EXAMPLE = SKILL / "templates" / "techstack.template.example.md"
PRIVATE = "- 私有開發("


class CheckTechstackPrivateTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.plan = root / "specs" / "plans" / "001-demo"
        self.plan.mkdir(parents=True)
        research = "# 研究\n\n" + "".join(f"## R{i}. 項目{i}\n\n內容\n\n" for i in range(1, 14))
        research += "## 對技術堆疊的變更\n\n- 新引入:" + "、".join(f"R{i}" for i in range(1, 14) if i != 8)
        research += "\n- 推翻既有決定:無\n- 不改變技術堆疊:R8\n"
        (self.plan / "research.md").write_text(research, encoding="utf-8")
        (self.plan / "truth-changes.md").write_text(
            "# Truth 變更清單:001-demo\n\n| Truth 檔 | 元素 | 動作 | 登記者 | 依據 |\n|---|---|---|---|---|\n"
            "| `techstack.md` | (整個檔) | ADD | technical-research | R1 |\n", encoding="utf-8")
        self.techstack = root / "specs" / "truth" / "techstack.md"
        self.techstack.parent.mkdir(parents=True)
        self.lines = EXAMPLE.read_text(encoding="utf-8").split("\n")
        self.assertTrue(any(line.startswith(PRIVATE) for line in self.lines), "樣板範例要示範「私有開發」那一行")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def check(self, lines: list[str]) -> tuple[int, list[str]]:
        self.techstack.write_text("\n".join(lines), encoding="utf-8")
        done = subprocess.run([sys.executable, str(SCRIPT), "--techstack", str(self.techstack), "--plan", str(self.plan)],
                              capture_output=True, text=True, encoding="utf-8")
        data = json.loads(done.stdout)
        return done.returncode, [v["reason"] for c in data["checks"] for v in c["violations"]]

    def private_index(self, lines: list[str]) -> int:
        return next(i for i, line in enumerate(lines) if line.startswith(PRIVATE))

    def test_example_passes(self) -> None:
        code, reasons = self.check(self.lines)
        self.assertEqual((code, reasons), (0, []))

    def test_legacy_without_private_line_passes(self) -> None:
        lines = list(self.lines)
        del lines[self.private_index(lines)]
        code, reasons = self.check(lines)
        self.assertEqual((code, reasons), (0, []))

    def test_private_after_system_packages_fails(self) -> None:
        lines = list(self.lines)
        line = lines.pop(self.private_index(lines))
        system = next(i for i, text in enumerate(lines) if text.startswith("- 系統套件"))
        lines.insert(system + 1, line)
        code, reasons = self.check(lines)
        self.assertEqual(code, 1)
        self.assertTrue(any("依序列出" in reason for reason in reasons), reasons)

    def test_wrong_count_fails(self) -> None:
        lines = list(self.lines)
        i = self.private_index(lines)
        lines[i] = lines[i].replace("(1 個)", "(2 個)")
        code, reasons = self.check(lines)
        self.assertEqual(code, 1)
        self.assertTrue(any("標的個數是 2" in reason for reason in reasons), reasons)

    def test_unknown_kind_fails(self) -> None:
        lines = list(self.lines)
        i = self.private_index(lines)
        lines[i] = lines[i].replace("私有開發", "後端 BDD")
        code, reasons = self.check(lines)
        self.assertEqual(code, 1)
        self.assertTrue(any("類別是" in reason for reason in reasons), reasons)


if __name__ == "__main__":
    unittest.main()
