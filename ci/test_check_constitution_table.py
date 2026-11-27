"""check_constitution_table.py:憲法對照表每條條文都有一列,〈既有違反〉的表頭和 bdd 的樣板一致。"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / ".agents" / "skills" / "implement" / "scripts" / "check_constitution_table.py"
TEMPLATE = ROOT / ".agents" / "skills" / "bdd" / "templates" / "驗收紀錄.md"

ARTICLES = {"articles": [
    {"file": "bdd/step-definition.md", "name": "函式名稱以 step_ 開頭"},
    {"file": "bdd/product-code.md", "name": "數值上限寫成具名常數"},
]}
MATCH = """## 憲法對照

| 條文 | 結果 | 位置或原因 |
|---|---|---|
| step-definition〈函式名稱以 step_ 開頭〉 | 符合 | `backend/features/steps/對局/HP與傷害.py:65` |
| product-code〈數值上限寫成具名常數〉 | 不適用 | 這次沒有改產品碼 |
"""
EXISTING = """
## 既有違反

| {header} |
|---|---|---|
| step-definition〈函式名稱以 step_ 開頭〉 | `backend/features/steps/對局/HP與傷害.py` | 第 17 行 |
"""


class TableTest(unittest.TestCase):
    def run_script(self, table: str | None, articles: dict = ARTICLES) -> tuple[int, dict]:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "a.json").write_text(json.dumps(articles, ensure_ascii=False), encoding="utf-8")
            if table is not None:
                (base / "t.md").write_text(table, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--articles", str(base / "a.json"), "--table", str(base / "t.md")],
                capture_output=True, text=True, encoding="utf-8",
            )
            return result.returncode, json.loads(result.stdout) if result.stdout.strip() else {}

    def messages(self, report: dict) -> str:
        return "\n".join(v["message"] for v in report["violations"])

    def test_complete_table_with_template_header_passes(self) -> None:
        code, report = self.run_script(MATCH + EXISTING.format(header="條文 | 檔案 | 位置"))
        self.assertEqual(code, 0, report)

    def test_header_differs_from_template(self) -> None:
        code, report = self.run_script(MATCH + EXISTING.format(header="條文 | 位置 | 說明"))
        self.assertEqual(code, 1)
        self.assertIn("表頭是「條文、位置、說明」", self.messages(report))
        self.assertEqual(len(report["violations"]), 1)

    def test_missing_existing_section(self) -> None:
        code, report = self.run_script(MATCH)
        self.assertEqual(code, 1)
        self.assertIn("沒有 `## 既有違反` 這一段", self.messages(report))

    def test_section_without_table(self) -> None:
        code, report = self.run_script(MATCH + "\n## 既有違反\n\n無\n")
        self.assertEqual(code, 1)
        self.assertIn("(沒有表)", self.messages(report))

    def test_missing_article_row_and_bad_result(self) -> None:
        table = MATCH.replace("| product-code〈數值上限寫成具名常數〉 | 不適用 | 這次沒有改產品碼 |\n", "").replace("`backend/features/steps/對局/HP與傷害.py:65`", "有照做")
        code, report = self.run_script(table + EXISTING.format(header="條文 | 檔案 | 位置"))
        self.assertEqual(code, 1)
        text = self.messages(report)
        self.assertIn("對照表沒有這條條文的列", text)
        self.assertIn("沒有 `檔案:行號`", text)

    def test_no_articles_passes_without_table(self) -> None:
        code, report = self.run_script(None, {"articles": []})
        self.assertEqual(code, 0, report)

    def test_script_header_matches_bdd_template(self) -> None:
        """樣板改了欄名而腳本沒跟著改時,這裡先紅。"""
        lines = TEMPLATE.read_text(encoding="utf-8").splitlines()
        start = lines.index("## 既有違反")
        header = next(line for line in lines[start + 1 :] if line.startswith("|"))
        self.assertEqual([c.strip() for c in header.strip("|").split("|")], ["條文", "檔案", "位置"])


if __name__ == "__main__":
    unittest.main()
