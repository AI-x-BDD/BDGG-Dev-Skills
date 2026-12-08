"""design-verify 的 scan_code.py:從 ts、py、cpp 三個小專案抽出宣告、import 與委派殼。

素材在 ci/fixtures/design-verify/<語言>/(src/ 與一份最小的設計文件 design.md);
  - 三種語言都要認出 Notifier(介面或抽象)與它的兩個實作、Order、Priority(enum)
  - 模組間的 import 邊:模2 -> 模1、模3 -> 模1,main 在 outside
  - 委派殼(只有 import / re-export / include 的檔)reexport_only 是 true,其他檔是 false
  - 對照組:模1 反向 import 模3 → 這條邊要出現在 edges
  - 對照組:多一個 .rb 檔 → exit 2,stderr 有「不支援的副檔名」
  - 模組路徑底下的 .sql(DDL、migration)略過:exit 0、不列進 unsupported 與 files,files、edges、modules 和沒有 .sql 時相同(issue #15)
SCAN_CODE 環境變數可以指到別的版本。
用法:python3 -m unittest ci.test_scan_code
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(os.environ.get("SKILLS_ROOT", Path(__file__).resolve().parent.parent / ".agents" / "skills"))
SCRIPT = Path(os.environ.get("SCAN_CODE", ROOT / "design-verify" / "scripts" / "scan_code.py"))
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "design-verify"

SHELLS = {"ts": "src/channels/index.ts", "py": "src/channels/__init__.py", "cpp": "src/channels/channels.h"}
NOTIFIER_KIND = {"ts": "interface", "py": "abstract", "cpp": "abstract"}
# 讓模1 反向 import 模3 的檔與內容
REVERSE = {
    "ts": ("src/core/audit.ts", 'import { App } from "../app/app";\n\nexport function audit(app: App): void {}\n'),
    "py": ("src/core/audit.py", "from app.app import App\n\n\ndef audit(app: App) -> None:\n    pass\n"),
    "cpp": ("src/core/audit.h", '#pragma once\n#include "app/app.h"\n\nvoid audit(App& app) {}\n'),
}


def run_scan(project: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--design", str(project / "design.md"), "--repo", str(project), "--src", "src"],
        capture_output=True, text=True, encoding="utf-8",
    )


def declarations(result: dict) -> dict[str, dict]:
    return {d["name"]: dict(d, file=path) for path, info in result["files"].items() for d in info["declarations"]}


class ScanCode(unittest.TestCase):
    def scan(self, language: str) -> dict:
        result = run_scan(FIXTURES / language)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def test_declarations_and_implementations(self):
        for language in ("ts", "py", "cpp"):
            with self.subTest(language=language):
                result = self.scan(language)
                decls = declarations(result)
                self.assertEqual(decls["Notifier"]["kind"], NOTIFIER_KIND[language])
                self.assertEqual(decls["Order"]["kind"], "class")
                self.assertEqual(decls["Priority"]["kind"], "enum")
                implementations = sorted(n for n, d in decls.items() if "Notifier" in d["bases"])
                self.assertEqual(implementations, ["EmailNotifier", "SmsNotifier"])
                self.assertEqual(decls["main"]["kind"], "function")
                self.assertEqual(result["files"][decls["main"]["file"]]["module"], "outside")
                self.assertEqual(result["unsupported"], [])

    def test_ts_object_and_function_values(self):
        decls = declarations(self.scan("ts"))
        self.assertEqual(decls["defaults"]["kind"], "object")
        self.assertEqual(decls["formatTotal"]["kind"], "function")

    def test_ts_object_with_type_annotation_has_base(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "ts"
            shutil.copytree(FIXTURES / "ts", project)
            (project / "src" / "channels" / "pager.ts").write_text(
                'import { Notifier } from "../core/notifier";\n\nexport const pager: Notifier = {\n  notify(m) {},\n};\n',
                encoding="utf-8")
            result = run_scan(project)
        self.assertEqual(result.returncode, 0, result.stderr)
        pager = declarations(json.loads(result.stdout))["pager"]
        self.assertEqual((pager["kind"], pager["bases"], pager["line"]), ("object", ["Notifier"], 3))

    def test_module_edges(self):
        for language in ("ts", "py", "cpp"):
            with self.subTest(language=language):
                result = self.scan(language)
                pairs = {(e["from"], e["to"]) for e in result["edges"]}
                self.assertIn(("模2", "模1"), pairs)
                self.assertIn(("模3", "模1"), pairs)
                self.assertIn(("outside", "模3"), pairs)
                self.assertNotIn(("模1", "模3"), pairs)
                self.assertTrue(all(e["from"] != e["to"] for e in result["edges"]))
                self.assertTrue(all(e["line"] >= 1 and e["target"] for e in result["edges"]))

    def test_reexport_only(self):
        for language in ("ts", "py", "cpp"):
            with self.subTest(language=language):
                result = self.scan(language)
                shells = sorted(p for p, info in result["files"].items() if info["reexport_only"])
                self.assertEqual(shells, [SHELLS[language]])

    def test_reverse_import_appears_in_edges(self):
        for language in ("ts", "py", "cpp"):
            with self.subTest(language=language), tempfile.TemporaryDirectory() as tmp:
                project = Path(tmp) / language
                shutil.copytree(FIXTURES / language, project)
                path, content = REVERSE[language]
                (project / path).write_text(content, encoding="utf-8")
                result = run_scan(project)
                self.assertEqual(result.returncode, 0, result.stderr)
                edges = json.loads(result.stdout)["edges"]
                self.assertIn({"from": "模1", "to": "模3", "file": path, "line": 1 if language != "cpp" else 2,
                               "target": next(e["target"] for e in edges if e["file"] == path)}, edges)

    def test_unsupported_extension_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "ts"
            shutil.copytree(FIXTURES / "ts", project)
            (project / "src" / "core" / "legacy.rb").write_text("class Legacy; end\n", encoding="utf-8")
            result = run_scan(project)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("不支援的副檔名", result.stderr)
        self.assertIn("src/core/legacy.rb", result.stderr)
        self.assertEqual(json.loads(result.stdout)["unsupported"], ["src/core/legacy.rb"])

    def test_non_source_files_are_ignored(self):
        result = self.scan("ts")
        self.assertNotIn("src/README.md", result["files"])

    def test_sql_files_are_ignored(self):
        baseline = self.scan("py")
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "py"
            shutil.copytree(FIXTURES / "py", project)
            migrations = project / "src" / "core" / "migrations"   # 模1 的程式位置底下
            migrations.mkdir()
            sql = migrations / "0001_init.sql"
            sql.write_text("CREATE TABLE orders (\n  id TEXT PRIMARY KEY,\n  priority INTEGER NOT NULL\n);\n", encoding="utf-8")
            result = run_scan(project)
            relative = sql.relative_to(project).as_posix()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        scanned = json.loads(result.stdout)
        self.assertEqual(scanned["unsupported"], [])
        self.assertNotIn(relative, scanned["files"])
        for key in ("files", "edges", "modules"):
            self.assertEqual(scanned[key], baseline[key], key)


if __name__ == "__main__":
    unittest.main()
