"""dsl-refine 的 check_trace.py〈依賴定義都判讀過〉:find_truth_impact --from-changes 的 depends_on 每一項都要在 Plan 的
features/依賴定義判讀.md 被涵蓋(一個定義一列,Rule 欄含那條 Rule),判成不成立的要有 dsl-refine 登記的 MODIFY 列。

fixture 是暫存目錄裡的最小 Plan(004)與一個端點資料夾,前四項檢查都會過;--impact 是手寫的 find_truth_impact 輸出,
DELETE 一條 Rule、MODIFY 一條改了標題的 Rule,各依賴兩項定義(其中 E4 在新行為下不成立)。
涵蓋:沒給 --impact → 未檢查、不算不過;判讀表不存在 → 不過(對照組);某條 Rule 沒寫進那個定義的 Rule 欄 → 不過;
不成立卻沒有 MODIFY 列 → 不過(同句搜出的列也一樣);同一個定義兩列 → 不過;Rule 欄寫法看不懂 → 不過;處置和判定對不上 → 不過;
全部對上 → 過(Rule 欄以 <br> 列多條、寫改之前的標題、清單的句型帶 Given 前綴、同句搜出的列都認);不是 --from-changes 的輸出 → exit 2。
整個檔 DELETE(元素是 `(整個檔)`、沒有 Rule 標題,005 的 重複猜測.feature):Rule 欄列了那個檔的任一條 Rule → 過(005 的寫法);
寫 `<端點>/<檔名>.feature (整個檔)` → 過;那個定義的列沒有提到這個檔 → 不過(對照組,改前的版本三種都不過)。
用法:uv run --with 'gherkin-official>=43.0.0,<44' python -m unittest ci.test_check_trace_dependencies(沒裝 gherkin-official 時整組跳過)
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

try:
    import gherkin  # noqa: F401
    HAS_GHERKIN = True
except ImportError:
    HAS_GHERKIN = False

ROOT = Path(os.environ.get("SKILLS_ROOT", Path(__file__).resolve().parent.parent / ".agents" / "skills"))
# CHECK_TRACE 環境變數可以指到別的版本,拿改壞的腳本當對照組
SCRIPT = Path(os.environ.get("CHECK_TRACE", ROOT / "dsl-refine" / "scripts" / "check_trace.py"))

ACCEPTANCE = "Feature: 再來一局\n\n  @旅程1\n  Scenario: 再來一局\n    Given 有一局結束了\n    When 雙方按下再來一局\n    Then 開新局\n"
FEATURE = ("Feature: 再來一局\n\n  Rule: 雙方都按下再來一局,必須在同一間房開新局\n\n"
           "    @004-旅程1 @004-US1-BE-01\n    Example: 兩人都按\n      Given 房號 \"1234\" 的房間裡有:\n        | 玩家 |\n        | Alice |\n"
           "      When \"Alice\" 按下再來一局\n      Then 房號 \"1234\" 的房間還開著\n")
DELETED = "Rule「對局結束後房間關閉,不能再猜」"
RENAMED = "Rule「每一局只能設定一次」(原「答案只能設定一次」)"
CHANGES_HEAD = ("| Truth 檔 | 元素 | 動作 | 登記者 | 依據 |\n|---|---|---|---|---|\n"
                "| `features/backend/再來一局.feature` | Rule「雙方都按下再來一局,必須在同一間房開新局」 | ADD | dsl-refine | FR-001 |\n")
E4_MODIFY = ("| `features/backend/dsl.md` | 情境結束檢查「E4」 | MODIFY | dsl-refine | CH-001 |\n"
             "| `features/backend/dsl.md` | 列舉值「下一步/對局結束」 | MODIFY | dsl-refine | CH-001 |\n")
ROW_HEAD = "# 依賴定義判讀:再來一局\n\n| CH | Rule | 依賴的定義 | 還成立嗎 | 理由 | 處置 |\n|---|---|---|---|---|---|\n"
RULE_DELETED = "`backend/判定勝負.feature` Rule「對局結束後房間關閉,不能再猜」"
RULE_RENAMED_OLD = "`backend/設定答案.feature` Rule「答案只能設定一次」"
ROW_E4 = f"| CH-001、CH-002 | {RULE_DELETED}<br>{RULE_RENAMED_OLD} | `features/backend/dsl.md` 情境結束檢查「E4」 | 不成立 | 和房間保留矛盾 | MODIFY `features/backend/dsl.md` 情境結束檢查「E4」 |\n"
ROWS = [
    ROW_E4,
    f"| CH-001 | {RULE_DELETED} | `features/backend/dsl.md` 列舉值「原因/不在房間裡」 | 成立 | 定義沒寫到對局結束 | 不改 |\n",
    f"| CH-002 | {RULE_RENAMED_OLD} | `features/backend/dsl.md` Given 句型「\"{{玩家}}\" 已設定答案 \"{{答案}}\"」 | 成立 | 送出並等到 ready | 不改 |\n",
    "| CH-001 | 同句搜出:情境結束檢查「E4」 | `features/backend/dsl.md` 列舉值「下一步/對局結束」 | 不成立 | 那間房已不在快照裡 | MODIFY `features/backend/dsl.md` 列舉值「下一步/對局結束」 |\n",
    "| CH-001 | 同句搜出:情境結束檢查「E4」 | `features/backend/dsl.md` 句型「\"{玩家}\" 已離開」 | 成立 | 離開仍關房 | 不改 |\n",
]

def dep(kind: str, name: str) -> dict:
    return {"kind": kind, "dsl": "features/backend/dsl.md", "name": name, "via": "測試"}


IMPACT = {"mode": "from-changes", "elements": [
    {"truth_file": "features/backend/判定勝負.feature", "element": DELETED, "action": "DELETE", "hits": [], "shared_sentences": [],
     "depends_on": [dep("情境結束檢查", "情境結束檢查「E4」"), dep("列舉值", "列舉值「原因/不在房間裡」")]},
    {"truth_file": "features/backend/設定答案.feature", "element": RENAMED, "action": "MODIFY", "hits": [], "shared_sentences": [],
     "depends_on": [dep("句型", '句型「"{玩家}" 已設定答案 "{答案}"」'), dep("情境結束檢查", "情境結束檢查「E4」")]},
    {"truth_file": "features/backend/dsl.md", "element": "情境結束檢查「E4」", "action": "MODIFY", "hits": [], "shared_sentences": [], "depends_on": []},
]}


@unittest.skipUnless(HAS_GHERKIN, "要 gherkin-official")
class DependencyJudgementTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.plan = root / "specs" / "plans" / "004-再來一局"
        self.endpoint = root / "specs" / "truth" / "features" / "backend"
        (self.plan / "features" / "acceptance").mkdir(parents=True)
        self.endpoint.mkdir(parents=True)
        (self.plan / "features" / "acceptance" / "再來一局.feature").write_text(ACCEPTANCE, encoding="utf-8")
        (self.endpoint / "再來一局.feature").write_text(FEATURE, encoding="utf-8")
        self.impact = root / "impact.json"
        self.impact.write_text(json.dumps(IMPACT, ensure_ascii=False), encoding="utf-8")
        self.write_changes(CHANGES_HEAD + E4_MODIFY)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write_changes(self, text: str) -> None:
        (self.plan / "truth-changes.md").write_text(text, encoding="utf-8")

    def write_table(self, rows: list[str]) -> None:
        (self.plan / "features" / "依賴定義判讀.md").write_text(ROW_HEAD + "".join(rows), encoding="utf-8")

    def run_check(self, *extra: str) -> tuple[int, dict | str]:
        done = subprocess.run([sys.executable, str(SCRIPT), "--plan", str(self.plan), "--endpoints", str(self.endpoint), *extra],
                              capture_output=True, text=True, encoding="utf-8")
        try:
            return done.returncode, json.loads(done.stdout)
        except json.JSONDecodeError:
            return done.returncode, done.stderr

    def dependency_check(self) -> tuple[int, dict]:
        code, result = self.run_check("--impact", str(self.impact))
        self.assertIsInstance(result, dict, result)
        return code, result["checks"][-1]

    def test_without_impact_is_unchecked(self) -> None:
        code, result = self.run_check()
        self.assertEqual(code, 0, result)
        self.assertEqual(result["checks"][-1]["result"], "未檢查")

    def test_missing_table_fails(self) -> None:
        code, check = self.dependency_check()
        self.assertEqual((code, check["result"]), (1, "不過"))
        self.assertIn("依賴定義判讀.md 不存在", check["violations"][0]["reason"])

    def test_all_rows_pass(self) -> None:
        self.write_table(ROWS)
        code, check = self.dependency_check()
        self.assertEqual((code, check["result"]), (0, "過"), check)

    def test_rule_missing_from_rule_cell_fails(self) -> None:
        self.write_table([ROW_E4.replace(f"<br>{RULE_RENAMED_OLD}", "")] + ROWS[1:])
        code, check = self.dependency_check()
        self.assertEqual(check["result"], "不過")
        self.assertEqual(len(check["violations"]), 1, check)
        self.assertIn("情境結束檢查「E4」", check["violations"][0]["reason"])
        self.assertIn("涵蓋", check["violations"][0]["reason"])

    def test_broken_without_modify_row_fails(self) -> None:
        self.write_table(ROWS)
        self.write_changes(CHANGES_HEAD)
        code, check = self.dependency_check()
        self.assertEqual((code, check["result"]), (1, "不過"))
        reasons = [v["reason"] for v in check["violations"]]
        self.assertEqual(len(reasons), 2, reasons)
        self.assertTrue(any("情境結束檢查「E4」" in r for r in reasons))
        self.assertTrue(any("列舉值「下一步/對局結束」" in r for r in reasons), "同句搜出的列不成立也要有 MODIFY 列")

    def test_one_row_per_definition(self) -> None:
        split = [ROW_E4.replace(f"<br>{RULE_RENAMED_OLD}", ""), ROW_E4.replace(f"{RULE_DELETED}<br>", "")]
        self.write_table(split + ROWS[1:])
        code, check = self.dependency_check()
        self.assertEqual(check["result"], "不過")
        self.assertIn("同一個定義", check["violations"][0]["reason"])

    def test_bad_rule_cell_fails(self) -> None:
        self.write_table(ROWS + ["| CH-001 | 判定勝負那條 | `features/backend/dsl.md` 共用定義「身分」 | 成立 | 無關 | 不改 |\n"])
        code, check = self.dependency_check()
        self.assertEqual(check["result"], "不過")
        self.assertIn("看不懂", check["violations"][0]["reason"])

    def test_action_must_match_judgement(self) -> None:
        self.write_table([ROW_E4.replace("| MODIFY `features/backend/dsl.md` 情境結束檢查「E4」 |", "| 不改 |")] + ROWS[1:])
        self.assertEqual(self.dependency_check()[1]["result"], "不過")
        self.write_table(ROWS[:1] + [ROWS[1].replace("| 成立 |", "| 大概成立 |")] + ROWS[2:])
        self.assertEqual(self.dependency_check()[1]["result"], "不過")

    def test_not_from_changes_exit_2(self) -> None:
        self.impact.write_text(json.dumps({**IMPACT, "mode": "element"}, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(self.run_check("--impact", str(self.impact))[0], 2)


WHOLE_DELETE = {"truth_file": "features/backend/重複猜測.feature", "element": "(整個檔)", "action": "DELETE", "hits": [], "shared_sentences": [],
                "depends_on": [dep("情境結束檢查", "情境結束檢查「E4」")]}
WHOLE_ROW = "| `features/backend/重複猜測.feature` | (整個檔) | DELETE | dsl-refine | CH-004 |\n"


@unittest.skipUnless(HAS_GHERKIN, "要 gherkin-official")
class WholeFileDeleteTest(DependencyJudgementTest):
    """整個檔 DELETE 的依賴:沿用上面的 fixture,清單多一列整個檔 DELETE,--impact 多一個 `(整個檔)` 元素。"""

    def setUp(self) -> None:
        super().setUp()
        self.impact.write_text(json.dumps({**IMPACT, "elements": IMPACT["elements"] + [WHOLE_DELETE]}, ensure_ascii=False), encoding="utf-8")
        self.write_changes(CHANGES_HEAD + WHOLE_ROW + E4_MODIFY)

    def test_all_rows_pass(self) -> None:
        self.write_table([ROW_E4.replace(RULE_RENAMED_OLD, RULE_RENAMED_OLD + "<br>`backend/重複猜測.feature` Rule「重複猜測不能扣對手的 HP」")] + ROWS[1:])
        code, check = self.dependency_check()
        self.assertEqual((code, check["result"]), (0, "過"), check)

    def test_whole_file_marker_passes(self) -> None:
        self.write_table([ROW_E4.replace(RULE_RENAMED_OLD, RULE_RENAMED_OLD + "<br>`backend/重複猜測.feature` (整個檔)")] + ROWS[1:])
        code, check = self.dependency_check()
        self.assertEqual((code, check["result"]), (0, "過"), check)

    def test_whole_file_not_listed_fails(self) -> None:
        self.write_table(ROWS)
        code, check = self.dependency_check()
        self.assertEqual((code, check["result"]), (1, "不過"))
        self.assertEqual(len(check["violations"]), 1, check)
        self.assertIn("重複猜測.feature (整個檔)", check["violations"][0]["reason"])

    def test_rule_missing_from_rule_cell_fails(self) -> None:
        self.write_table([ROW_E4.replace(f"<br>{RULE_RENAMED_OLD}", "<br>`backend/重複猜測.feature` (整個檔)")] + ROWS[1:])
        code, check = self.dependency_check()
        self.assertEqual(check["result"], "不過")
        self.assertEqual(len(check["violations"]), 1, check)
        self.assertIn("設定答案", check["violations"][0]["reason"])

    def test_broken_without_modify_row_fails(self) -> None:
        self.write_table(ROWS)
        self.write_changes(CHANGES_HEAD + WHOLE_ROW)
        self.assertEqual(self.dependency_check()[1]["result"], "不過")


if __name__ == "__main__":
    unittest.main()
