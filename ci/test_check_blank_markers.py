"""gherkin-and-dsl/scripts/check_gherkin_dsl.py:空值與空白只能用約定的四個記號,用到的記號要寫進 dsl.md 共用定義(issue #17)。

fixture 是暫存目錄裡的一個端點資料夾:一份 dsl.md、一個 Feature File,句型 `"{玩家}" 傳出訊息:` 帶 Data Table(內容必填)。
涵蓋:
- 對照組:〔空〕、〔半形空白〕〔全形空白〕、〔半形空白〕×3,共用定義寫到它們 → 沒有 D2
- 自創〈未填〉→ D2(第 1 輪實跑 haiku 自創的寫法,修正前靜默放行)
- 自創〔不送〕→ D2
- 字串參數裡的記號也檢查:句子寫 "〔無〕" → D2
- 用到〔全形空白〕,共用定義沒寫到 → D2;寫在別的章節不算
- dsl-refine 的參考範例照舊 0 項必修
用法:python3 -m unittest ci.test_check_blank_markers(要 gherkin-official,CI 的 task-id-test 已安裝)
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = Path(os.environ.get("CHECK_GHERKIN_DSL", ROOT / ".agents" / "skills" / "gherkin-and-dsl" / "scripts" / "check_gherkin_dsl.py"))
EXAMPLE = ROOT / ".agents" / "skills" / "dsl-refine" / "examples" / "參考範例" / "specs" / "truth" / "features"

FULL_DEF = "送出前先展開:`〔空〕` 換成空字串、`〔半形空白〕` 換成 U+0020、`〔全形空白〕` 換成 U+3000、`〔Tab〕` 換成 U+0009;整串是「單一字元×正整數」時重複那個字元"
HALF_ONLY_DEF = "送出前先展開:`〔空〕` 換成空字串、`〔半形空白〕` 換成 U+0020;整串是「單一字元×正整數」時重複那個字元"

DSL = """# 後端 DSL

## 共用定義

| 詞 | 意思 |
|---|---|
| 內容寫法 | {shared} |

## 列舉值

| 參數 | 值 | 訊息 |
|---|---|---|
| 原因 | 沒有內容 | `EMPTY` |

## Given 句型

| 句型 | Gherkin 參數 | Data Table | 預設參數 | 測試撰寫語意 | 用到它的案例 |
|---|---|---|---|---|---|
| `"{{玩家}}" 已傳訊息 "{{內容}}"` | • `玩家`:字串,玩家代稱<br>• `內容`:字串,照「內容寫法」展開 | 不支援 | 無 | 送出訊息 | {given_cases} |

## When 句型

| 句型 | Gherkin 參數 | Data Table | 預設參數 | 測試撰寫語意 | 用到它的案例 |
|---|---|---|---|---|---|
| `"{{玩家}}" 傳出訊息:` | • `玩家`:字串,玩家代稱 | • `內容`(必填):字串,照「內容寫法」展開 | 無 | 送出訊息並記下回應 | {cases} |

## Then 句型

| 句型 | Gherkin 參數 | Data Table | 預設參數 | 測試撰寫語意 | 用到它的案例 |
|---|---|---|---|---|---|
| `前一個動作被拒絕,原因是 "{{原因}}"` | • `原因`:列舉(原因) | 不支援 | 無 | 回應是錯誤 | {cases} |

## 其他

{other}
"""

FEATURE = """Feature: 傳訊息
  Rule: 訊息內容去除前後空白後為空,必須被拒絕
    @001-US1-BE-01
    Scenario Outline: 內容是<情況>
      When "Alice" 傳出訊息:
        | 內容   |
        | <內容> |
      Then 前一個動作被拒絕,原因是 "沒有內容"

      Examples:
        | 情況     | 內容   |
{rows}
"""

GIVEN_FEATURE = """Feature: 先傳過
  Rule: 前置
    @001-US1-BE-02
    Example: 先傳過一則
      Given "Alice" 已傳訊息 "{content}"
      When "Alice" 傳出訊息:
        | 內容 |
        | 好   |
      Then 前一個動作被拒絕,原因是 "沒有內容"
"""

GOOD_ROWS = ["空的 | 〔空〕", "半形加全形 | 〔半形空白〕〔全形空白〕", "三個半形 | 〔半形空白〕×3"]


def rows(items: list[str]) -> str:
    return "\n".join(f"        | {r} |" for r in items)


def run(folder: Path) -> tuple[int, list[dict]]:
    result = subprocess.run([sys.executable, str(SCRIPT), "--features", str(folder), "--json"], capture_output=True, text=True, encoding="utf-8")
    if result.returncode == 2:
        raise AssertionError(result.stderr)
    return result.returncode, json.loads(result.stdout)["findings"]


def marker_findings(findings: list[dict]) -> list[str]:
    return [f["訊息"] for f in findings if f["標準"] == "D2" and "記號" in f["訊息"]]


class BlankMarkerTest(unittest.TestCase):
    def make(self, row_items, shared=FULL_DEF, other="", given=None) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name) / "backend"
        folder.mkdir()
        given_cases = "001-US1-BE-02" if given is not None else ""
        cases = "001-US1-BE-01、001-US1-BE-02" if given is not None else "001-US1-BE-01"
        dsl = DSL.format(shared=shared, other=other, given_cases=given_cases, cases=cases)
        if given is None:  # 沒用到 Given 句型就整列拿掉,免得 D1 報沒被用到
            dsl = "\n".join(l for l in dsl.splitlines() if "已傳訊息" not in l) + "\n"
        (folder / "dsl.md").write_text(dsl, encoding="utf-8")
        (folder / "傳訊息.feature").write_text(FEATURE.format(rows=rows(row_items)), encoding="utf-8")
        if given is not None:
            (folder / "先傳過.feature").write_text(GIVEN_FEATURE.format(content=given), encoding="utf-8")
        return folder

    def test_agreed_markers_pass(self):
        code, findings = run(self.make(GOOD_ROWS))
        self.assertEqual(marker_findings(findings), [])
        self.assertEqual(code, 0, findings)

    def test_invented_angle_marker_fails(self):
        _, findings = run(self.make(["沒填 | 〈未填〉"]))
        msgs = marker_findings(findings)
        self.assertTrue(any("〈未填〉" in m for m in msgs), msgs)

    def test_invented_bracket_marker_fails(self):
        _, findings = run(self.make(["沒送 | 〔不送〕"]))
        msgs = marker_findings(findings)
        self.assertTrue(any("〔不送〕" in m for m in msgs), msgs)

    def test_marker_in_string_param_is_checked(self):
        _, findings = run(self.make(GOOD_ROWS, given="〔無〕"))
        msgs = marker_findings(findings)
        self.assertTrue(any("〔無〕" in m for m in msgs), msgs)

    def test_agreed_marker_in_string_param_passes(self):
        code, findings = run(self.make(GOOD_ROWS, given="〔空〕"))
        self.assertEqual(marker_findings(findings), [])
        self.assertEqual(code, 0, findings)

    def test_marker_missing_from_shared_definition_fails(self):
        _, findings = run(self.make(GOOD_ROWS, shared=HALF_ONLY_DEF))
        msgs = marker_findings(findings)
        self.assertTrue(any("〔全形空白〕" in m and "共用定義" in m for m in msgs), msgs)

    def test_definition_outside_shared_section_does_not_count(self):
        _, findings = run(self.make(GOOD_ROWS, shared=HALF_ONLY_DEF, other="`〔全形空白〕` 換成 U+3000"))
        msgs = marker_findings(findings)
        self.assertTrue(any("〔全形空白〕" in m for m in msgs), msgs)

    def test_reference_example_still_clean(self):
        code, findings = run(EXAMPLE)
        self.assertEqual([f for f in findings if f["嚴重度"] == "必修"], [])
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
