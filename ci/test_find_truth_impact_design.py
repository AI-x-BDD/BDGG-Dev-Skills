"""shared/scripts/find_truth_impact.py:清單裡 `design/` 的列(design-plan 登記的設計文件元素)不追蹤,也不算追不到。

fixture 是暫存目錄裡的小 git repo:後端一份 dsl.md、一個 Feature File、一份 `specs/truth/design/album.md`;
truth-changes.md 有 design-plan 登記的 ADD、MODIFY、DELETE 各一列,另有一列不支援的 Truth 檔當對照組。
涵蓋:
  design 的 MODIFY、DELETE  unresolved 是 null、hits 是空的、notes 寫明不追蹤;summary.unresolved_items 沒有 design 的列
  design 的 ADD             照樣是「新增的元素沒有既有的使用者」
  --element 查 design      和 --from-changes 一樣不算追不到
  對照組                    `notes/設計筆記.md`(不支援的 Truth 檔)仍然進 unresolved_items,訊息列出支援 design/*.md
FIND_TRUTH_IMPACT 環境變數可以指到別的版本(例如改前的版本當對照組:design 的 MODIFY、DELETE 會進 unresolved_items)。
用法:python3 -m unittest ci.test_find_truth_impact_design(只用標準函式庫與 git)
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(os.environ.get("FIND_TRUTH_IMPACT", Path(__file__).resolve().parent.parent / "shared" / "scripts" / "find_truth_impact.py"))

DSL = """# 後端 DSL

## 介面來源

| 介面項目 | 來源 | 依據 |
|---|---|---|
| `upload` 操作 | 正式 | `specs/truth/contracts/album.openapi.yaml` 的 `upload` |

## 句型

| 句型 | 意思 |
|---|---|
| "{成員}" 上傳照片 "{檔名}" | 呼叫 `upload` |
| 相簿裡有 "{檔名}" | 查相簿內容 |
"""

FEATURE = """Feature: 上傳照片

  Rule: 上傳之後相簿裡看得到

    Example: 上傳一張
      When "Alice" 上傳照片 "a.jpg"
      Then 相簿裡有 "a.jpg"
"""

DESIGN = """# 設計文件 — 相簿

## 模式對照表

| 用了什麼模式 | 解決哪個 Force | 來自哪條需求 | 現在有幾種實作 | 哪個 Scenario 用到 |
|---|---|---|---|---|
| 策略模式(候1) | 力1 | 001-FR-001 | 待驗收 | 待驗收 |

## 1. Ⓐ 循序圖

| # | 流程 | 旅程 | 入口操作 | 種類 | 涵蓋的需求 |
|---|---|---|---|---|---|
| 流1 | 上傳照片 | @旅程1 | `upload` | 主流程 | 001-FR-001 |
"""

CHANGES = """# Truth 變更清單:002-縮圖

| Truth 檔 | 元素 | 動作 | 登記者 | 依據 |
|---|---|---|---|---|
| `design/album.md` | 類別 ThumbnailMaker | ADD | design-plan | FR-001 |
| `design/album.md` | 模式 候1 | MODIFY | design-plan | FR-001 |
| `design/album.md` | 流程 流2 | DELETE | design-plan | CH-001 |
| `notes/設計筆記.md` | 一段筆記 | MODIFY | design-plan | FR-001 |
"""


def git(cwd: Path, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(cwd), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                          capture_output=True, text=True, encoding="utf-8", check=True)
    return done.stdout.strip()


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class DesignRowsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        repo = cls.repo = Path(cls.tmp.name)
        truth = repo / "specs" / "truth"
        write(truth / "features" / "backend" / "dsl.md", DSL)
        write(truth / "features" / "backend" / "上傳照片.feature", FEATURE)
        write(truth / "design" / "album.md", DESIGN)
        git(repo, "init", "-q")
        git(repo, "add", ".")
        git(repo, "commit", "-q", "-m", "起點")
        base = git(repo, "rev-parse", "HEAD")
        cls.plan = repo / "specs" / "plans" / "002-縮圖"
        write(cls.plan / "spec.md", f"# 功能規格\n\n**分支起點**:`{base}`\n\n## 對既有行為的變更\n\n"
                                    "- **CH-001**(MODIFY)`backend/上傳照片.feature` Rule「上傳之後相簿裡看得到」:改成先產生縮圖\n\n"
                                    "- **FR-001** 上傳時產生縮圖\n")
        write(cls.plan / "truth-changes.md", CHANGES)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def run_script(self, *args: str) -> dict:
        done = subprocess.run([sys.executable, str(SCRIPT), "--plan", str(self.plan), "--repo", str(self.repo), *args],
                              capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def rows(self) -> dict:
        report = self.run_script("--from-changes")
        return report, {(r["truth_file"], r["element"]): r for r in report["elements"]}

    def test_design_modify_and_delete_not_unresolved(self) -> None:
        report, rows = self.rows()
        for element in ("模式 候1", "流程 流2"):
            with self.subTest(element=element):
                row = rows[("design/album.md", element)]
                self.assertIsNone(row["unresolved"])
                self.assertEqual(row["hits"], [])
                self.assertIn("設計文件不經 dsl.md", " ".join(row["notes"]))
        self.assertEqual([u for u in report["summary"]["unresolved_items"] if u["truth_file"].startswith("design/")], [])

    def test_design_add_is_not_traced(self) -> None:
        _, rows = self.rows()
        row = rows[("design/album.md", "類別 ThumbnailMaker")]
        self.assertIsNone(row["unresolved"])
        self.assertIn("新增的元素沒有既有的使用者", " ".join(row["notes"]))

    def test_element_query_same_as_from_changes(self) -> None:
        result = self.run_script("--element", "design/album.md|模式 候1|MODIFY")["elements"][0]
        self.assertIsNone(result["unresolved"])
        self.assertEqual(result["hits"], [])

    def test_control_unsupported_file_still_unresolved(self) -> None:
        report, rows = self.rows()
        self.assertIn("不支援的 Truth 檔 notes/設計筆記.md", rows[("notes/設計筆記.md", "一段筆記")]["unresolved"])
        self.assertIn("design/*.md", rows[("notes/設計筆記.md", "一段筆記")]["unresolved"])
        self.assertEqual([u["truth_file"] for u in report["summary"]["unresolved_items"]], ["notes/設計筆記.md"])


if __name__ == "__main__":
    unittest.main()
