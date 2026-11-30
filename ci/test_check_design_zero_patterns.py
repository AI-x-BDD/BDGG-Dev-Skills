"""design-plan 的 check_design.py:一個模式都沒套的設計文件(零模式)。

候選 Problem 全被初步精煉化解或掛著時,流程允許不套任何模式;
  - 模式對照表只有表頭、§6 沒有 `### 候N`,要過
  - 對照組:模式對照表有資料列、§6 卻沒有對應的 `### 候N` → 不過
  - 對照組:找不到模式對照表的表頭 → exit 2(格式讀錯)
CHECK_DESIGN 環境變數可以指到別的版本。
用法:python3 -m unittest ci.test_check_design_zero_patterns
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(os.environ.get("SKILLS_ROOT", Path(__file__).resolve().parent.parent / ".agents" / "skills"))
SCRIPT = Path(os.environ.get("CHECK_DESIGN", ROOT / "design-plan" / "scripts" / "check_design.py"))

SPEC = """# 規格: 社群機器人

- **FR-001** 收到新訊息時回覆
"""
CONTRACT = """openapi: 3.0.0
paths:
  /messages:
    post:
      operationId: receiveNewMessage
"""
TABLE = """| 用了什麼模式 | 解決哪個 Force | 來自哪條需求 | 現在有幾種實作 | 哪個 Scenario 用到 |
|---|---|---|---|---|
"""
ROW = "| 狀態模式(候1) | 力1 | 001-FR-001 | 待驗收 | 待驗收 |\n"
RECORD = """### 候1 狀態模式

#### Force 填空

x

#### 分類

x

#### Problem

x

#### 角色對照表

x

#### Resulting Context

| Force | 轉綠? | 理由 |
|---|---|---|
| 力1 | 是 | x |

- 組裝:工廠建立
"""
DESIGN = """# 設計文件 — backend

## 模式對照表

{table}
## 1. Ⓐ 循序圖

### 1.1 流程清單

| # | 流程 | 旅程 | 入口操作 | 種類 | 涵蓋的需求 |
|---|---|---|---|---|---|
| 流1 | 收訊息 | @旅程1 | `receiveNewMessage` | 主流程 | 001-FR-001 |

### 1.2 關鍵情境循序圖

### 1.3 變化點

## 2. Ⓑ 初步精煉

## 3. 重新判斷關卡

### 3.1 候選 Problem 判定

| 候選 Problem | 組成 | 判定 | 證據 |
|---|---|---|---|
| 候1 | 力1 | 已解 | 由 §2 精1 化解,不另套模式 |

### 3.2 關卡浮現的 Force

### 3.3 掛著的 Force

## 4. 類別圖

## 5. Ⓓ 軟體架構

### 5.1 模組表

| # | 模組 | 程式位置 | Level | 改變原因 | 內含類別 |
|---|---|---|---|---|---|
| 模1 | bot | `src/bot` | L1 | 應用,001-FR-001 | Bot |

### 5.2 依賴方向檢查

### 5.3 模擬需求變化

## 6. 模式紀錄

{records}"""


class CheckDesignZeroPatterns(unittest.TestCase):
    def run_check(self, table: str, records: str):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = root / "specs" / "plans" / "001-community-bot"
            plan.mkdir(parents=True)
            (plan / "spec.md").write_text(SPEC, encoding="utf-8")
            (root / "backend.openapi.yaml").write_text(CONTRACT, encoding="utf-8")
            (root / "backend.md").write_text(DESIGN.format(table=table, records=records), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--design", str(root / "backend.md"), "--spec", str(plan / "spec.md"),
                 "--contract", str(root / "backend.openapi.yaml")],
                capture_output=True, text=True, encoding="utf-8",
            )
        return result

    def test_zero_patterns_passes(self):
        result = self.run_check(TABLE, "本次沒有套用模式:候1 由 §2 精1 化解。\n")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(json.loads(result.stdout)["passed"])

    def test_row_without_record_fails(self):
        result = self.run_check(TABLE + ROW, "本次沒有套用模式。\n")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)

    def test_row_with_record_passes(self):
        result = self.run_check(TABLE + ROW, RECORD)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_missing_table_header_is_format_error(self):
        result = self.run_check("沒有表\n", "本次沒有套用模式。\n")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
