"""gherkin-and-dsl/scripts/check_gherkin_dsl.py:「Gherkin 參數」欄寫了內容卻解析不出參數時要報(issue #5)。

fixture 是暫存目錄裡的一個端點資料夾:一份 dsl.md、一個 Feature File,句型 `"{玩家}" 傳訊息被拒絕,原因是 "{原因}"`,
Feature File 用了不在列舉值表裡的原因「房間已滿」。
涵蓋:參數欄不照 `• `名稱`:說明` 寫 → D2 報參數欄解析不出參數(修正前靜默放行,列舉值寫錯也沒被報);
對照組:參數欄照格式寫 → 照舊報列舉值不在表內、不報參數欄;參數欄寫「無」的句型不報;
dsl-refine 的參考範例照舊 0 項必修。
用法:python3 -m unittest ci.test_check_gherkin_dsl(要 gherkin-official,CI 的 task-id-test 已安裝)
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# CHECK_GHERKIN_DSL 環境變數可以指到別的版本,拿修正前的腳本當對照組
SCRIPT = Path(os.environ.get("CHECK_GHERKIN_DSL", ROOT / ".agents" / "skills" / "gherkin-and-dsl" / "scripts" / "check_gherkin_dsl.py"))
EXAMPLE = ROOT / ".agents" / "skills" / "dsl-refine" / "examples" / "參考範例" / "specs" / "truth" / "features"

GOOD_PARAMS = "• `玩家`:字串,玩家代稱<br>• `原因`:列舉(原因)"
BAD_PARAMS = "玩家:字串;原因:列舉(原因)"

DSL = """# CLI DSL

## 列舉值

| 參數 | 值 | 訊息 |
|---|---|---|
| 原因 | 不在房間裡 | `NOT_IN_ROOM` |

## Given 句型

| 句型 | Gherkin 參數 | Data Table | 預設參數 | 測試撰寫語意 | 用到它的案例 |
|---|---|---|---|---|---|
| `伺服器已啟動` | 無 | 不支援 | 無 | 啟動伺服器 | 001-US1-BE-01 |

## When 句型

| 句型 | Gherkin 參數 | Data Table | 預設參數 | 測試撰寫語意 | 用到它的案例 |
|---|---|---|---|---|---|
| `"{{玩家}}" 傳訊息被拒絕,原因是 "{{原因}}"` | {params} | 不支援 | 無 | 送出訊息並記下回應 | 001-US1-BE-01 |

## Then 句型

| 句型 | Gherkin 參數 | Data Table | 預設參數 | 測試撰寫語意 | 用到它的案例 |
|---|---|---|---|---|---|
| `連線仍然存活` | 無 | 不支援 | 無 | 連線的 readyState 是 OPEN | 001-US1-BE-01 |
"""

FEATURE = """Feature: 傳訊息
  Rule: 不在房間裡不能傳訊息
    @001-US1-BE-01
    Example: 不在房間裡
      Given 伺服器已啟動
      When "Alice" 傳訊息被拒絕,原因是 "房間已滿"
      Then 連線仍然存活
"""


def run(folder: Path) -> tuple[int, list[dict]]:
    result = subprocess.run([sys.executable, str(SCRIPT), "--features", str(folder), "--json"], capture_output=True, text=True, encoding="utf-8")
    if result.returncode == 2:
        raise AssertionError(result.stderr)
    return result.returncode, json.loads(result.stdout)["findings"]


class ParamsCellTest(unittest.TestCase):
    def make(self, params: str) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name) / "backend"
        folder.mkdir()
        (folder / "dsl.md").write_text(DSL.format(params=params), encoding="utf-8")
        (folder / "傳訊息.feature").write_text(FEATURE, encoding="utf-8")
        return folder

    def test_unparsable_params_cell_is_reported(self) -> None:
        code, findings = run(self.make(BAD_PARAMS))
        d2 = [f for f in findings if f["標準"] == "D2"]
        self.assertEqual(code, 1)
        self.assertEqual(len(d2), 1, findings)
        self.assertIn("解析不出任何參數", d2[0]["訊息"])
        self.assertTrue(d2[0]["位置"].endswith("dsl.md:19"), d2[0]["位置"])

    def test_formatted_params_cell_reports_enum_instead(self) -> None:
        # 對照組:照格式寫,參數欄不報;列舉值寫錯照舊由 D2 報出
        code, findings = run(self.make(GOOD_PARAMS))
        d2 = [f["訊息"] for f in findings if f["標準"] == "D2"]
        self.assertEqual(code, 1)
        self.assertEqual(len(d2), 1, findings)
        self.assertIn("不在列舉 原因 裡", d2[0])
        self.assertFalse(any("解析不出任何參數" in f["訊息"] for f in findings))

    def test_no_params_cell_written_as_none_is_fine(self) -> None:
        # 對照組:`伺服器已啟動`、`連線仍然存活` 的參數欄寫「無」,不報
        _, findings = run(self.make(GOOD_PARAMS))
        self.assertFalse(any(f["位置"].endswith((":13", ":25")) for f in findings), findings)

    def test_reference_example_still_clean(self) -> None:
        code, findings = run(EXAMPLE)
        self.assertEqual([f for f in findings if f["嚴重度"] == "必修"], [])
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
