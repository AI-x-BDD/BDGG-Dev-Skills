"""design-verify 的 variant_diff.py:在丟棄式 worktree 數出加新變體改到的既有檔與模組。

在暫存目錄 git init 一個小專案(模1 src/core/、模2 src/channels/,註冊點 src/channels/registry.ts):
  - 只新增檔(含未追蹤與已 commit 的)→ passed,exit 0
  - 改一個 --allowed 的檔 → passed
  - 改一個不在 --allowed 的檔 → exit 1,列進 modified_not_allowed
  - 改兩個 --allowed 的檔、--max-modified 1 → exit 1
  - 刪檔 → exit 1
  - module_mismatch 對照組:預期 模1、實際動到 模2 → module_mismatch true(passed 不受影響);
    測試檔不在任何模組路徑 → outside,不算進 mismatch
  - 不會改到使用者的 index:已 stage 的內容在執行前後一樣
VARIANT_DIFF 環境變數可以指到別的版本。
用法:python3 -m unittest ci.test_variant_diff
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(os.environ.get("SKILLS_ROOT", Path(__file__).resolve().parent.parent / ".agents" / "skills"))
SCRIPT = Path(os.environ.get("VARIANT_DIFF", ROOT / "design-verify" / "scripts" / "variant_diff.py"))

DESIGN = """# 設計文件 — notifier

## 5. Ⓓ 軟體架構

### 5.1 模組表

| # | 模組 | 程式位置 | Level | 改變原因 | 內含類別 |
|---|---|---|---|---|---|
| 模1 | core | `src/core/` | L0 | 核心競爭力 | Notifier |
| 模2 | channels | `src/channels/` | L1 | 豐富的選項 | EmailNotifier |
"""
FILES = {
    "src/core/notifier.ts": "export interface Notifier { notify(m: string): void }\n",
    "src/channels/email.ts": "export class EmailNotifier {}\n",
    "src/channels/registry.ts": "export const registry = [];\n",
    "src/channels/config.ts": "export const config = {};\n",
}


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=ci", "-c", "user.email=ci@example.invalid", *args],
                          check=True, capture_output=True, text=True, encoding="utf-8").stdout


class VariantDiff(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "wt"
        self.repo.mkdir()
        git(self.repo, "init", "-q")
        for path, content in FILES.items():
            (self.repo / path).parent.mkdir(parents=True, exist_ok=True)
            (self.repo / path).write_text(content, encoding="utf-8")
        self.design = Path(self.tmp.name) / "design.md"
        self.design.write_text(DESIGN, encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "base")
        self.base = git(self.repo, "rev-parse", "HEAD").strip()

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, path: str, content: str) -> None:
        (self.repo / path).parent.mkdir(parents=True, exist_ok=True)
        (self.repo / path).write_text(content, encoding="utf-8")

    def run_diff(self, expected: str = "模2", allowed=("src/channels/registry.ts",), max_modified=None):
        command = [sys.executable, str(SCRIPT), "--worktree", str(self.repo), "--base", self.base,
                   "--design", str(self.design), "--expected-modules", expected]
        for path in allowed:
            command += ["--allowed", path]
        if max_modified is not None:
            command += ["--max-modified", str(max_modified)]
        result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
        return result, json.loads(result.stdout) if result.stdout.strip() else None

    def test_only_added_files_pass(self):
        self.write("src/channels/line.ts", "export class LineNotifier {}\n")
        git(self.repo, "add", "src/channels/line.ts")
        git(self.repo, "commit", "-q", "-m", "line")
        self.write("src/channels/push.ts", "export class PushNotifier {}\n")
        self.write("tests/push.test.ts", "test('push', () => {});\n")
        result, data = self.run_diff()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(data["passed"])
        self.assertEqual(data["added"], ["src/channels/line.ts", "src/channels/push.ts", "tests/push.test.ts"])
        self.assertEqual(data["modified"], [])
        self.assertEqual(data["actual_modules"], ["模2", "outside"])
        self.assertFalse(data["module_mismatch"])

    def test_modifying_allowed_file_passes(self):
        self.write("src/channels/line.ts", "export class LineNotifier {}\n")
        self.write("src/channels/registry.ts", "export const registry = ['line'];\n")
        result, data = self.run_diff()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(data["modified"], ["src/channels/registry.ts"])
        self.assertEqual(data["modified_not_allowed"], [])

    def test_modifying_not_allowed_file_fails(self):
        self.write("src/channels/config.ts", "export const config = { line: true };\n")
        result, data = self.run_diff()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertFalse(data["passed"])
        self.assertEqual(data["modified_not_allowed"], ["src/channels/config.ts"])

    def test_too_many_modified_files_fail(self):
        self.write("src/channels/registry.ts", "export const registry = ['line'];\n")
        self.write("src/channels/config.ts", "export const config = { line: true };\n")
        result, data = self.run_diff(allowed=("src/channels/registry.ts", "src/channels/config.ts"), max_modified=1)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(data["modified_not_allowed"], [])
        self.assertTrue(any("max-modified" in r for r in data["reasons"]))
        result, data = self.run_diff(allowed=("src/channels/registry.ts", "src/channels/config.ts"), max_modified=2)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_deleted_file_fails(self):
        (self.repo / "src/channels/email.ts").unlink()
        result, data = self.run_diff()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(data["deleted"], ["src/channels/email.ts"])

    def test_module_mismatch(self):
        self.write("src/channels/line.ts", "export class LineNotifier {}\n")
        result, data = self.run_diff(expected="模1")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(data["passed"])
        self.assertTrue(data["module_mismatch"])
        self.assertEqual(data["unexpected_modules"], ["模2"])
        self.assertEqual(data["missing_modules"], ["模1"])

    def test_index_is_untouched(self):
        self.write("src/channels/registry.ts", "export const registry = ['staged'];\n")
        git(self.repo, "add", "src/channels/registry.ts")
        self.write("src/channels/registry.ts", "export const registry = ['unstaged'];\n")
        before = git(self.repo, "diff", "--cached", "--name-status")
        result, data = self.run_diff()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(git(self.repo, "diff", "--cached", "--name-status"), before)
        self.assertEqual(data["modified"], ["src/channels/registry.ts"])

    def test_unknown_base_exits_2(self):
        self.base = "0" * 40
        result, _ = self.run_diff()
        self.assertEqual(result.returncode, 2, result.stderr)


if __name__ == "__main__":
    unittest.main()
