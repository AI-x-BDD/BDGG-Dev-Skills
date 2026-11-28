"""shared/scripts/check_tasks.py 的「影響」檢查:find_truth_impact 在變更清單外的命中都要在 tasks.md〈影響〉表有一列、去處對得上。

fixture 是暫存目錄裡的最小 Plan / Truth:tasks.md 直接用 tasks skill 的 templates/tasks.example.md(002-in-game-chat),
truth-changes.md 只登記 `features/backend/訊息內容限制.feature`;--impact 是手寫的 find_truth_impact --from-changes 輸出,
summary.by_file 和範例〈影響〉表的一列相同;possible_files 一個檔,對上範例的摘要行。
只看「影響」這一項的結果,其他項目不在這裡測。
涵蓋:範例原樣 → 過;拿掉一列(對照組)→ 不過;沒給 --impact → 未檢查;🟢 沒寫被波及的檔、多出 by_file 以外的列 → 不過;
不受影響沒理由 → 不過、有理由 → 過;意思會變沒寫 Rule 或 Q 在 plan.md 找不到 → 不過、都有 → 過;
摘要行缺少或檔數和 possible_files 不同 → 不過;by_file 是空的時寫「沒有」→ 過,有列卻寫「沒有」→ 不過;沒有 by_file 的舊輸出 → exit 2;
清單內的檔沒登記的 Rule 也要一列、去處是它自己的 phase;追不到的元素每項一行判讀;孤兒句型與 dsl.md 已刪掉的定義要有 🗑 寫出來;
跟著改實作沒寫理由 → 不過;被波及檔扣掉 @人工 之後沒有 Scenario → 要跟著改實作的改寫人工驗證、去處是完成報告,寫成跟著改實作排進 Phase N → 不過(不受影響照常寫),
還有 Scenario 的檔寫人工驗證 → 不過;
跟著改實作的理由要寫被波及檔裡 Example 的行號:指到 Example / Scenario Outline 關鍵字的行 → 過,指到 Then 步驟行、Rule 行或不存在的行 → 不過,
沒寫行號 → 不過,相容擴充不要求行號。被波及的 `進入房間.feature` 用 ch5-1a2b 4e0176b 的真實檔(ci/fixtures/005/進入房間.feature),
範例那一列寫的第 54 行是它的 Scenario Outline。
範例的〈影響〉表若還是不帶理由的 `跟著改實作`,setUp 先換成帶理由的寫法(ROW_ENTER),讓這裡測的仍是範例原本的意圖。
用法:uv run --with pyyaml --with 'pydbml>=1.1,<2' --with 'gherkin-official>=43.0.0,<44' python -m unittest ci.test_check_tasks_impact
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# CHECK_TASKS 環境變數可以指到別的版本,拿改壞的腳本當對照組
SCRIPT = Path(os.environ.get("CHECK_TASKS", ROOT / "shared" / "scripts" / "check_tasks.py"))
EXAMPLE = ROOT / ".agents" / "skills" / "tasks" / "templates" / "tasks.example.md"
ENTER_FEATURE = ROOT / "ci" / "fixtures" / "005" / "進入房間.feature"

SPEC = "# 規格\n\n### 使用者故事 1\n\n- **FR-002** 訊息內容限制\n- **NFR-003** 純文字顯示\n- **CH-001** 範例\n"
PLAN = "# Plan\n\n## 待決問題\n\n| 編號 | 提出的步驟 | 問題 | 擋住 | 決定 |\n|---|---|---|---|---|\n| Q1 | system-analysis | 範例 | — | 已決 |\n"
CHANGES = ("| Truth 檔 | 元素 | 動作 | 登記者 | 依據 |\n|---|---|---|---|---|\n"
           "| `features/backend/訊息內容限制.feature` | (整個檔) | ADD | dsl-refine | FR-002 |\n"
           "| `features/backend/dsl.md` | 列舉值「原因」 | MODIFY | dsl-refine | FR-002 |\n")
FEATURE = "# language: zh-TW\n功能: 訊息內容限制\n\n  @002-US1-BE-04\n  場景: 空白訊息\n    當 \"房主\" 傳訊息 \"\"\n"
ROW_BARE = "| `features/backend/進入房間.feature` | `features/backend/dsl.md` § 列舉值「原因」 | 跟著改實作 | — | Phase 3 |\n"
FOLLOW = "跟著改實作:第 54 行 Scenario Outline(Rule「房號不是 4 位數字時必須被拒絕」)斷言拒絕原因是 \"房號格式不符\",改掉的就是這個原因"
ROW_ENTER = ROW_BARE.replace("| 跟著改實作 |", f"| {FOLLOW} |")
CELLS_FOLLOW = f"| {FOLLOW} | — | Phase 3 |"
MANUAL_FEATURE = "# language: zh-TW\n功能: 對手離開\n\n  @001-US2-AJ-02 @人工\n  場景: 對手關掉分頁\n    當 \"挑戰者\" 關掉分頁\n"
SUMMARY = "可能波及:1 個檔(`features/backend/開始對局.feature`),不逐列判讀"
GREEN = "讓這個檔全綠,直到 phase 的 Runner 與被波及的 `specs/truth/features/backend/進入房間.feature` 全綠"
SOURCE = {"truth_file": "features/backend/dsl.md", "element": "列舉值「原因」"}


def by_file(feature: str, rules: list[str]) -> dict:
    return {"feature": feature, "source": SOURCE, "rules": rules, "scope": "超出"}


def impact(rows: list[dict], possible: list[str], orphans: list | None = None, removed: list | None = None, unresolved: list | None = None) -> dict:
    return {"plan": "specs/plans/002-in-game-chat", "repo": ".", "base": None, "mode": "from-changes", "notes": [], "elements": [],
            "summary": {"by_file": rows, "possible_files": possible, "orphan_sentences": orphans or [], "removed_definitions": removed or [],
                        "unresolved_items": unresolved or []}}


EXAMPLE_ROWS = [by_file("features/backend/進入房間.feature", ["房號不是 4 位數字時必須被拒絕"])]
POSSIBLE = ["features/backend/開始對局.feature"]


class ImpactCheckTest(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = tempfile.TemporaryDirectory()
        self.repo = Path(self.dir.name)
        self.plan = self.repo / "specs" / "plans" / "002-in-game-chat"
        self.plan.mkdir(parents=True)
        (self.plan / "spec.md").write_text(SPEC, encoding="utf-8")
        (self.plan / "plan.md").write_text(PLAN, encoding="utf-8")
        (self.plan / "truth-changes.md").write_text(CHANGES, encoding="utf-8")
        truth = self.repo / "specs" / "truth" / "features" / "backend"
        truth.mkdir(parents=True)
        (truth / "訊息內容限制.feature").write_text(FEATURE, encoding="utf-8")
        (truth / "進入房間.feature").write_text(ENTER_FEATURE.read_text(encoding="utf-8"), encoding="utf-8")
        self.tasks = self.plan / "tasks.md"
        self.example = EXAMPLE.read_text(encoding="utf-8").replace(ROW_BARE, ROW_ENTER)
        self.impact = self.repo / "impact.json"

    def tearDown(self) -> None:
        self.dir.cleanup()

    def run_check(self, tasks: str, rows: list[dict] | None = None, possible: list[str] | None = None, report: dict | None = None) -> tuple[int, dict]:
        self.tasks.write_text(tasks, encoding="utf-8")
        args = [sys.executable, str(SCRIPT), "--tasks", str(self.tasks), "--plan", str(self.plan), "--repo", str(self.repo)]
        if rows is not None or report is not None:
            data = report if report is not None else impact(rows, POSSIBLE if possible is None else possible)
            self.impact.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            args += ["--impact", str(self.impact)]
        done = subprocess.run(args, capture_output=True, text=True, encoding="utf-8")
        try:
            return done.returncode, json.loads(done.stdout)
        except json.JSONDecodeError:
            return done.returncode, {"stdout": done.stdout, "stderr": done.stderr}

    def impact_check(self, tasks: str, rows: list[dict] | None = None, possible: list[str] | None = None) -> dict:
        _, result = self.run_check(tasks, rows, possible)
        return next(c for c in result.get("checks", []) if c["check"].startswith("〈影響〉表"))

    def test_example_passes(self) -> None:
        for text in (ROW_ENTER, SUMMARY, GREEN):
            self.assertIn(text, self.example)
        check = self.impact_check(self.example, EXAMPLE_ROWS)
        self.assertEqual(check["result"], "過", check["evidence"])

    def test_missing_row_fails(self) -> None:
        check = self.impact_check(self.example.replace(ROW_ENTER, ""), EXAMPLE_ROWS)
        self.assertEqual(check["result"], "不過")
        self.assertIn("進入房間.feature", check["evidence"])

    def test_without_impact_is_unchecked(self) -> None:
        self.assertEqual(self.impact_check(self.example)["result"], "未檢查")

    def test_green_without_affected_file_fails(self) -> None:
        check = self.impact_check(self.example.replace(GREEN, "讓這個檔全綠"), EXAMPLE_ROWS)
        self.assertEqual(check["result"], "不過")
        self.assertIn("🟢", check["evidence"])

    def test_extra_row_fails(self) -> None:
        extra = "| `features/backend/開始對局.feature` | `features/backend/dsl.md` § 列舉值「原因」 | 不受影響:沒有用到「原因」 | — | — |\n"
        self.assertEqual(self.impact_check(self.example.replace(ROW_ENTER, ROW_ENTER + extra), EXAMPLE_ROWS)["result"], "不過")

    def test_unaffected_needs_reason(self) -> None:
        row = ROW_ENTER.replace(CELLS_FOLLOW, "| 不受影響 | — | — |")
        self.assertEqual(self.impact_check(self.example.replace(ROW_ENTER, row), EXAMPLE_ROWS)["result"], "不過")
        row = ROW_ENTER.replace(CELLS_FOLLOW, "| 不受影響:只斷言 `code`,這次只新增錯誤碼 | — | — |")
        check = self.impact_check(self.example.replace(ROW_ENTER, row), EXAMPLE_ROWS)
        self.assertEqual(check["result"], "過", check["evidence"])

    def test_compatible_needs_reason(self) -> None:
        """跟著改實作(相容擴充)要寫理由;有理由時和跟著改實作一樣過,括號裡寫別的不過。"""
        for category, expected in (("跟著改實作(相容擴充)", "不過"), ("跟著改實作(大概)", "不過"),
                                   ("跟著改實作(相容擴充):這個檔只斷言 `code`,新增的原因它沒有用到", "過")):
            row = ROW_ENTER.replace(CELLS_FOLLOW, f"| {category} | — | Phase 3 |")
            check = self.impact_check(self.example.replace(ROW_ENTER, row), EXAMPLE_ROWS)
            self.assertEqual(check["result"], expected, f"{category}:{check['evidence']}")

    def test_meaning_change_needs_rule_and_question(self) -> None:
        no_rule = ROW_ENTER.replace(CELLS_FOLLOW, "| 意思會變 | — | Q2 |")
        changed = ROW_ENTER.replace(CELLS_FOLLOW, "| 意思會變 | Rule「房號不是 4 位數字時必須被拒絕」 | Q2 |")
        (self.plan / "plan.md").write_text(PLAN + "| Q2 | tasks | `進入房間.feature` 意思會變,退回 specify 補 CH | Phase 3 | 待決 |\n", encoding="utf-8")
        self.assertEqual(self.impact_check(self.example.replace(ROW_ENTER, no_rule), EXAMPLE_ROWS)["result"], "不過")
        check = self.impact_check(self.example.replace(ROW_ENTER, changed), EXAMPLE_ROWS)
        self.assertEqual(check["result"], "過", check["evidence"])
        (self.plan / "plan.md").write_text(PLAN, encoding="utf-8")
        self.assertEqual(self.impact_check(self.example.replace(ROW_ENTER, changed), EXAMPLE_ROWS)["result"], "不過")

    def test_summary_line_counts_possible_files(self) -> None:
        self.assertEqual(self.impact_check(self.example.replace(SUMMARY + "\n", ""), EXAMPLE_ROWS)["result"], "不過")
        check = self.impact_check(self.example, EXAMPLE_ROWS, possible=POSSIBLE + ["features/backend/進入房間.feature"])
        self.assertEqual(check["result"], "不過")
        self.assertIn("possible_files", check["evidence"])

    def test_none_row(self) -> None:
        tasks = self.example.replace(ROW_ENTER, "| 沒有 | — | — | — | — |\n")
        check = self.impact_check(tasks, EXAMPLE_ROWS[1:])
        self.assertEqual(check["result"], "過", check["evidence"])
        self.assertEqual(self.impact_check(tasks, EXAMPLE_ROWS)["result"], "不過")

    def run_extra(self, tasks: str, rows: list[dict], **extra: list) -> dict:
        self.tasks.write_text(tasks, encoding="utf-8")
        _, result = self.run_check(tasks, report=impact(rows, POSSIBLE, **extra))
        return next(c for c in result.get("checks", []) if c["check"].startswith("〈影響〉表"))

    def test_listed_file_goes_to_its_own_phase(self) -> None:
        own = "features/backend/訊息內容限制.feature"
        rows = EXAMPLE_ROWS + [by_file(own, ["訊息必須有內容"])]
        row = f"| `{own}` | `features/backend/dsl.md` § 列舉值「原因」 | 跟著改實作:第 5 行空白訊息的拒絕原因就是改掉的列舉值 | — | Phase 3 |\n"
        check = self.impact_check(self.example.replace(ROW_ENTER, ROW_ENTER + row), rows)
        self.assertEqual(check["result"], "過", check["evidence"])
        check = self.impact_check(self.example.replace(ROW_ENTER, ROW_ENTER + row.replace("Phase 3", "Phase 2")), rows)
        self.assertEqual(check["result"], "不過")
        self.assertIn("自己的 phase", check["evidence"])
        self.assertEqual(self.impact_check(self.example, rows)["result"], "不過", "清單內的檔沒登記的 Rule 也要有一列")

    def test_unresolved_items_need_a_line_each(self) -> None:
        item = {"truth_file": "techstack.md", "element": "一覽列「`src/room.ts` 的房間狀態」", "action": "MODIFY", "reason": "介面來源沒登記"}
        self.assertEqual(self.run_extra(self.example, EXAMPLE_ROWS, unresolved=[item])["result"], "不過")
        counted = self.example.replace("追不到:0 項", "追不到:1 項")
        self.assertEqual(self.run_extra(counted, EXAMPLE_ROWS, unresolved=[item])["result"], "不過", "只改數字、沒有那一項的判讀")
        line = "追不到:1 項\n- `techstack.md` § 一覽列「`src/room.ts` 的房間狀態」:只改狀態欄的說明,T006 的 🟢 一併確認 `src/room.ts`"
        check = self.run_extra(self.example.replace("追不到:0 項", line), EXAMPLE_ROWS, unresolved=[item])
        self.assertEqual(check["result"], "過", check["evidence"])
        self.assertEqual(self.impact_check(self.example.replace("\n追不到:0 項\n", "\n"), EXAMPLE_ROWS)["result"], "不過")

    def test_orphan_and_removed_need_remove_task(self) -> None:
        orphan = {"feature": "features/backend/訊息內容限制.feature", "element": "Rule「訊息必須有內容」", "sentence": '"{玩家}" 已離開'}
        gone = {"truth_file": "features/backend/dsl.md", "element": "列舉值「原因/挑戰者還沒加入」",
                "base_users": [{"feature": "features/backend/傳送訊息.feature", "rule": "只有房主"}]}
        check = self.run_extra(self.example, EXAMPLE_ROWS, orphans=[orphan], removed=[gone])
        self.assertEqual(check["result"], "不過")
        self.assertIn("已離開", check["evidence"])
        self.assertIn("挑戰者還沒加入", check["evidence"])
        mark = "- [ ] T007 "
        self.assertIn(mark, self.example)
        task = ("- [ ] T099 🗑 移除:刪掉 `backend/features/steps/房間/離開房間.py` 裡句型「\"{玩家}\" 已離開」的 Step Definition,"
                "以及 `backend/features/steps/共用/被拒絕.py` 裡列舉值「原因/挑戰者還沒加入」的對照\n")
        check = self.run_extra(self.example.replace(mark, task + mark), EXAMPLE_ROWS, orphans=[orphan], removed=[gone])
        self.assertEqual(check["result"], "過", check["evidence"])

    def test_follow_needs_reason(self) -> None:
        """跟著改實作沒有理由(含只寫冒號)→ 不過;對照組:有理由 → 過。"""
        for category, expected in (("跟著改實作", "不過"), ("跟著改實作:", "不過"), (FOLLOW, "過")):
            row = ROW_ENTER.replace(CELLS_FOLLOW, f"| {category} | — | Phase 3 |")
            check = self.impact_check(self.example.replace(ROW_ENTER, row), EXAMPLE_ROWS)
            self.assertEqual(check["result"], expected, f"{category}:{check['evidence']}")
        self.assertIn("跟著改實作:<理由>", self.impact_check(self.example.replace(ROW_ENTER, ROW_BARE), EXAMPLE_ROWS)["evidence"])

    def test_follow_needs_example_line(self) -> None:
        """跟著改實作的理由寫的行號要是被波及檔裡 Example / Scenario Outline 關鍵字的行;相容擴充不要求行號。"""
        lines = ENTER_FEATURE.read_text(encoding="utf-8").splitlines()
        self.assertTrue(lines[53].strip().startswith("Scenario Outline:"), "第 54 行是 Scenario Outline")
        self.assertTrue(lines[23].strip().startswith("Example:"), "第 24 行是 Example")
        self.assertTrue(lines[56].strip().startswith("Then"), "第 57 行是 Then 步驟")
        self.assertTrue(lines[51].strip().startswith("Rule:"), "第 52 行是 Rule")
        for reason, expected in (("第 54 行 Scenario Outline 斷言拒絕原因", "過"),
                                 ("第 24 行與第 54 行的 Example 都斷言到改掉的原因", "過"),
                                 ("第 57 行的 Then 斷言拒絕原因", "不過"),
                                 ("第 52 行那條 Rule 斷言拒絕原因", "不過"),
                                 ("第 54 行與第 999 行", "不過"),
                                 ("房號格式那條 Rule 斷言拒絕原因", "不過")):
            row = ROW_ENTER.replace(CELLS_FOLLOW, f"| 跟著改實作:{reason} | — | Phase 3 |")
            check = self.impact_check(self.example.replace(ROW_ENTER, row), EXAMPLE_ROWS)
            self.assertEqual(check["result"], expected, f"{reason}:{check['evidence']}")
        row = ROW_ENTER.replace(CELLS_FOLLOW, "| 跟著改實作:第 57 行的 Then 斷言拒絕原因 | — | Phase 3 |")
        self.assertIn("不是 Example", self.impact_check(self.example.replace(ROW_ENTER, row), EXAMPLE_ROWS)["evidence"])
        row = ROW_ENTER.replace(CELLS_FOLLOW, "| 跟著改實作:房號格式那條 Rule 斷言拒絕原因 | — | Phase 3 |")
        self.assertIn("第 <N> 行", self.impact_check(self.example.replace(ROW_ENTER, row), EXAMPLE_ROWS)["evidence"])
        row = ROW_ENTER.replace(CELLS_FOLLOW, "| 跟著改實作(相容擴充):只斷言 `code`,沒有讀原因 | — | Phase 3 |")
        check = self.impact_check(self.example.replace(ROW_ENTER, row), EXAMPLE_ROWS)
        self.assertEqual(check["result"], "過", check["evidence"])

    def test_follow_line_needs_file_in_repo(self) -> None:
        """被波及的檔不在 --repo 時核對不了行號 → 不過。"""
        (self.repo / "specs" / "truth" / "features" / "backend" / "進入房間.feature").unlink()
        check = self.impact_check(self.example, EXAMPLE_ROWS)
        self.assertEqual(check["result"], "不過")
        self.assertIn("無法核對行號", check["evidence"])

    def test_manual_only_file_goes_to_report(self) -> None:
        """被波及檔扣掉 @人工 之後沒有 Scenario:人工驗證 + 完成報告 → 過;寫成跟著改實作排進 Phase N、人工驗證卻去處不是完成報告 → 不過;讀過確認不受影響的照常寫 → 過。"""
        manual = "features/frontend/對手離開.feature"
        folder = self.repo / "specs" / "truth" / "features" / "frontend"
        folder.mkdir(parents=True)
        (folder / "對手離開.feature").write_text(MANUAL_FEATURE, encoding="utf-8")
        rows = EXAMPLE_ROWS + [by_file(manual, ["對手離開時必須看到對手已離開"])]
        base = f"| `{manual}` | `features/backend/dsl.md` § 列舉值「原因」 | {{}} | — | {{}} |\n"
        for category, target, expected in (("人工驗證", "完成報告", "過"), (FOLLOW, "Phase 3", "不過"), ("人工驗證", "Phase 3", "不過"),
                                           ("不受影響:只斷言對手已離開", "—", "過")):
            tasks = self.example.replace(ROW_ENTER, ROW_ENTER + base.format(category, target))
            check = self.impact_check(tasks, rows)
            self.assertEqual(check["result"], expected, f"{category} / {target}:{check['evidence']}")
        self.assertIn("人工驗證", self.impact_check(self.example.replace(ROW_ENTER, ROW_ENTER + base.format(FOLLOW, "Phase 3")), rows)["evidence"])

    def test_manual_check_needs_manual_only_file(self) -> None:
        """扣掉 @人工 之後還有 Scenario 的檔寫人工驗證 → 不過。"""
        row = ROW_ENTER.replace(CELLS_FOLLOW, "| 人工驗證 | — | 完成報告 |")
        folder = self.repo / "specs" / "truth" / "features" / "backend"
        (folder / "進入房間.feature").write_text(FEATURE.replace("訊息內容限制", "進入房間"), encoding="utf-8")
        check = self.impact_check(self.example.replace(ROW_ENTER, row), EXAMPLE_ROWS)
        self.assertEqual(check["result"], "不過")
        self.assertIn("還有 1 個 Scenario", check["evidence"])

    def test_old_report_exits_2(self) -> None:
        code, _ = self.run_check(self.example, report={"mode": "from-changes", "elements": [], "summary": {"hits": 0}})
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
