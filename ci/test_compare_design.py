"""design-verify 的 compare_design.py:設計文件與 scan_code.py 的掃描結果比對。

素材沿用 ci/fixtures/design-verify/<語言>/;
  - 正常情況:三種語言各清單都是空的,模式對照表的候1 量到 2 種實作
  - 對照組(ts,複製素材後改動):
    - SmsNotifier 改成同名函式 smsNotifier → SmsNotifier 列進 missing_in_code,similar_declarations 有 smsNotifier;
      Notifier 只剩 1 種實作 → 列進 single_implementation
    - 設計多一個沒建的 AuditLog → 列進 missing_in_code,similar_declarations 是空的
    - 模1 反向 import 模3 → 列進 dependency_violations,並和其他邊形成循環
    - App 改從委派殼 src/channels/index.ts import → 列進 imports_to_shells
  - 對照組:§5.2「方向」寫「無」的列不給出允許的模組對
  - 對照組:不是模式角色的 interface 只有 0 或 1 個實作 → 不列進 single/zero_implementation;
    模式的抽象角色只有 1 個實作 → 列進 single_implementation,附它屬於哪個 候N
  - 對照組:角色欄寫 App.handle(event : Event),Event 是 §4 的 interface 且有一個實作 → Event 不算抽象角色,實作不算進 implementation_count
SCAN_CODE、COMPARE_DESIGN 環境變數可以指到別的版本。
用法:python3 -m unittest ci.test_compare_design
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
SCAN = Path(os.environ.get("SCAN_CODE", ROOT / "design-verify" / "scripts" / "scan_code.py"))
SCRIPT = Path(os.environ.get("COMPARE_DESIGN", ROOT / "design-verify" / "scripts" / "compare_design.py"))
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "design-verify"

LISTS = ["missing_in_code", "deleted_still_in_code", "wrong_module", "extra_in_code", "outside_declarations",
         "single_implementation", "zero_implementation", "dependency_violations", "cycles", "imports_to_shells"]


def compare(project: Path) -> dict:
    scan = subprocess.run(
        [sys.executable, str(SCAN), "--design", str(project / "design.md"), "--repo", str(project), "--src", "src"],
        capture_output=True, text=True, encoding="utf-8",
    )
    if scan.returncode != 0:
        raise AssertionError(scan.stderr)
    scan_file = project / "scan.json"
    scan_file.write_text(scan.stdout, encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--design", str(project / "design.md"), "--scan", str(scan_file)],
        capture_output=True, text=True, encoding="utf-8",
    )
    if result.returncode != 0:
        raise AssertionError(result.stdout + result.stderr)
    return json.loads(result.stdout)


def copy(tmp: str, language: str) -> Path:
    project = Path(tmp) / language
    shutil.copytree(FIXTURES / language, project)
    return project


class CompareDesign(unittest.TestCase):
    def test_clean_projects_have_empty_lists(self):
        for language in ("ts", "py", "cpp"):
            with self.subTest(language=language), tempfile.TemporaryDirectory() as tmp:
                result = compare(copy(tmp, language))
                for name in LISTS:
                    self.assertEqual(result[name], [], f"{language} {name}")
                self.assertEqual(result["allowed_dependencies"], ["模2 -> 模1", "模3 -> 模1", "模3 -> 模2"])
                self.assertTrue(result["outside_edges"])
                pattern = result["patterns"][0]
                self.assertEqual(pattern["candidate"], "候1")
                self.assertEqual(pattern["abstract_roles"], ["Notifier"])
                self.assertEqual(pattern["design_concrete"], ["EmailNotifier", "SmsNotifier"])
                self.assertEqual(pattern["implementation_count"], 2)

    def test_deviations_are_listed(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = copy(tmp, "ts")
            src = project / "src"
            (src / "channels" / "sms.ts").write_text(
                'export function smsNotifier(message: string): void {\n  console.log(message);\n}\n', encoding="utf-8")
            (src / "channels" / "index.ts").write_text(
                'export * from "./email";\nexport { smsNotifier } from "./sms";\n', encoding="utf-8")
            (src / "main.ts").write_text(
                'import { App } from "./app/app";\nimport { EmailNotifier } from "./channels/email";\n\n'
                'export function main(): void {}\n', encoding="utf-8")
            (src / "core" / "audit.ts").write_text(
                'import { App } from "../app/app";\n\nexport function audit(app: App): void {}\n', encoding="utf-8")
            app = (src / "app" / "app.ts").read_text(encoding="utf-8")
            (src / "app" / "app.ts").write_text('import { EmailNotifier } from "../channels";\n' + app, encoding="utf-8")
            design = (project / "design.md").read_text(encoding="utf-8")
            design = design.replace("    Order --> Priority\n", "    class AuditLog {\n        <<新增>>\n    }\n    Order --> Priority\n")
            (project / "design.md").write_text(design, encoding="utf-8")
            result = compare(project)

        missing = {m["name"]: m for m in result["missing_in_code"]}
        self.assertEqual(sorted(missing), ["AuditLog", "SmsNotifier"])
        self.assertEqual(missing["AuditLog"]["similar_declarations"], [])
        self.assertEqual([(s["name"], s["kind"], s["file"], s["line"]) for s in missing["SmsNotifier"]["similar_declarations"]],
                         [("smsNotifier", "function", "src/channels/sms.ts", 1)])
        self.assertIn("grep", result["note"])

        self.assertEqual([(s["name"], s["candidates"], len(s["implementations"])) for s in result["single_implementation"]],
                         [("Notifier", ["候1"], 1)])
        self.assertEqual(result["patterns"][0]["implementation_count"], 1)

        violations = [(v["from"], v["to"], v["file"], v["line"]) for v in result["dependency_violations"]]
        self.assertEqual(violations, [("模1", "模3", "src/core/audit.ts", 1)])
        # 模3 -> 模2(經委派殼)-> 模1 -> 模3,三個模組在同一個強連通分量
        self.assertEqual(result["cycles"], [["模1", "模2", "模3"]])

        self.assertEqual([(s["file"], s["line"], s["target"]) for s in result["imports_to_shells"]],
                         [("src/app/app.ts", 1, "src/channels/index.ts")])

    def test_parameter_types_are_not_roles(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = copy(tmp, "ts")
            (project / "src" / "core" / "event.ts").write_text(
                "export interface Event {}\n\nexport class CommunityEvent implements Event {}\n", encoding="utf-8")
            design = (project / "design.md").read_text(encoding="utf-8")
            design = design.replace(
                "    Order --> Priority\n",
                "    class Event {\n        <<新增 interface>>\n    }\n    class CommunityEvent {\n        <<新增>>\n    }\n"
                "    CommunityEvent ..|> Event\n    Order --> Priority\n")
            design = design.replace("| Context | `+ 操作() : void` | App.run(order) |",
                                    "| Context | `+ 操作() : void` | App.handle(event : Event),便利貼「`Event` 交給 Notifier」(見 Event) |")
            (project / "design.md").write_text(design, encoding="utf-8")
            result = compare(project)
        pattern = result["patterns"][0]
        self.assertNotIn("Event", pattern["role_classes"])
        self.assertEqual(pattern["abstract_roles"], ["Notifier"])
        self.assertEqual(pattern["design_concrete"], ["EmailNotifier", "SmsNotifier"])
        self.assertEqual(pattern["implementation_count"], 2)
        self.assertNotIn("CommunityEvent", [c["name"] for c in pattern["code_implementations"]])
        self.assertIn("App", pattern["role_classes"])

    def test_only_pattern_abstract_roles_are_judged(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = copy(tmp, "ts")
            src = project / "src"
            # 不是模式角色的介面:OrderDto 0 個實作、Money 1 個實作 → 兩個清單都不列
            (src / "core" / "dto.ts").write_text(
                "export interface OrderDto { id: string }\n\nexport interface Money { amount: number }\n\n"
                "export class Yen implements Money { amount = 0 }\n", encoding="utf-8")
            # 模式的抽象角色 Notifier 只剩 1 個實作 → 列進 single_implementation
            (src / "channels" / "sms.ts").write_text("export const unused = 1;\n", encoding="utf-8")
            (src / "channels" / "index.ts").write_text('export * from "./email";\n', encoding="utf-8")
            (src / "main.ts").write_text("export function main(): void {}\n", encoding="utf-8")
            result = compare(project)
        judged = {i["name"] for i in result["single_implementation"] + result["zero_implementation"]}
        self.assertNotIn("OrderDto", judged)
        self.assertNotIn("Money", judged)
        self.assertEqual([(i["name"], i["candidates"], len(i["implementations"])) for i in result["single_implementation"]],
                         [("Notifier", ["候1"], 1)])
        self.assertEqual(result["zero_implementation"], [])

    def test_direction_none_row_is_not_allowed(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = compare(copy(tmp, "py"))
        self.assertNotIn("模1 -> 模3", result["allowed_dependencies"])


if __name__ == "__main__":
    unittest.main()
