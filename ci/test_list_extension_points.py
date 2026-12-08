"""design-verify 的 list_extension_points.py:從 §6 Resulting Context 列出可擴充的列,從 §5.3 抽出模擬需求變化。

  - 轉綠「是」且理由符合「擴充 X 時只要新增 Y,不必修改 Z」(全形或半形逗號、時與只要之間有逗號都算)→ extensible,附組裝
  - 轉綠「是」但不符句型 → not_applicable
  - 轉綠「否」→ 不列
  - §5.3 每列的 modules 抽出所有 模N(依序、不重複)
  - 對照組:沒有 §5.3 → exit 2
LIST_EXTENSION_POINTS 環境變數可以指到別的版本。
用法:python3 -m unittest ci.test_list_extension_points
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(os.environ.get("SKILLS_ROOT", Path(__file__).resolve().parent.parent / ".agents" / "skills"))
SCRIPT = Path(os.environ.get("LIST_EXTENSION_POINTS", ROOT / "design-verify" / "scripts" / "list_extension_points.py"))
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "design-verify" / "ts" / "design.md"

DESIGN = """# 設計文件 — backend

## 5. Ⓓ 軟體架構

### 5.3 模擬需求變化

| 改變原因 | 模擬的需求變化 | 動到的模組 | 結果 |
|---|---|---|---|
| 核心競爭力 | 新增定時觸發 | 模2(新增一個 Trigger 實作) | 過 |
| 豐富的選項 | 取消子狀態機 | 模3 拿掉;模4 跟著改,模5 改寫;模2 不改;模4 再確認 | 過 |

## 6. 模式紀錄

### 候1 狀態模式

#### Resulting Context

| Force | 轉綠? | 理由 |
|---|---|---|
| 力1 | 是 | 各狀態的回應封裝在各自的類別 |
| 力2 | 是 | 擴充新的狀態時只要新增一個 BotState 子類別,不必修改 Bot 與 Machine |
| 力3 | 否 | 擴充新的狀態時只要新增一個子類別,不必修改 Bot |

- 取捨:無
- 組裝:由 BotModule 建立 Machine

### 候2 指令模式

#### Resulting Context

| Force | 轉綠? | 理由 |
|---|---|---|
| 力4 | 是 | 先把行為物件化。擴充 新的指令 時, 只要新增 一個 Command 設定, 不必修改 CommandGuard。 |

- 組裝:BotDefinition 寫一行 command
"""


def run(design_text: str) -> subprocess.CompletedProcess:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "design.md"
        path.write_text(design_text, encoding="utf-8")
        return subprocess.run([sys.executable, str(SCRIPT), "--design", str(path)], capture_output=True, text=True, encoding="utf-8")


class ListExtensionPoints(unittest.TestCase):
    def setUp(self):
        result = run(DESIGN)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.result = json.loads(result.stdout)

    def test_extensible_rows(self):
        rows = [(e["candidate"], e["force"], e["x"], e["y"], e["z"], e["assembly"]) for e in self.result["extensible"]]
        self.assertEqual(rows, [
            ("候1", "力2", "新的狀態", "一個 BotState 子類別", "Bot 與 Machine", "由 BotModule 建立 Machine"),
            ("候2", "力4", "新的指令", "一個 Command 設定", "CommandGuard", "BotDefinition 寫一行 command"),
        ])

    def test_not_applicable_and_not_green(self):
        self.assertEqual([(n["candidate"], n["force"], n["reason"]) for n in self.result["not_applicable"]],
                         [("候1", "力1", "各狀態的回應封裝在各自的類別")])
        forces = {e["force"] for e in self.result["extensible"]} | {n["force"] for n in self.result["not_applicable"]}
        self.assertNotIn("力3", forces)

    def test_simulation_modules(self):
        self.assertEqual([s["modules"] for s in self.result["simulations"]], [["模2"], ["模3", "模4", "模5", "模2"]])
        self.assertEqual(self.result["simulations"][0]["modules_text"], "模2(新增一個 Trigger 實作)")
        self.assertEqual(self.result["simulations"][0]["change"], "新增定時觸發")

    def test_fixture_design(self):
        result = subprocess.run([sys.executable, str(SCRIPT), "--design", str(FIXTURE)], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual([(e["force"], e["y"], e["z"]) for e in data["extensible"]], [("力1", "一個 Notifier 實作", "App")])
        self.assertEqual([n["force"] for n in data["not_applicable"]], ["力2"])

    def test_missing_section_53_exits_2(self):
        without = DESIGN.split("### 5.3")[0] + "## 6." + DESIGN.split("## 6.")[1]
        result = run(without)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("5.3", result.stderr)


if __name__ == "__main__":
    unittest.main()
