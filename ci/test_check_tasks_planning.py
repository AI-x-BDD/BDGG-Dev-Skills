"""shared/scripts/check_tasks.py 在 004 實跑之後加的五項:依賴矩陣、新句型、量測護欄、已交付的 acceptance、整個 @人工 的檔只排 🗑。

fixture 是暫存目錄裡的最小 Plan / Truth(git repo):tasks.md 直接用 tasks skill 的 templates/tasks.example.md(002-in-game-chat),
每個測試只看自己那一項的結果,其他項目不在這裡測。
涵蓋:
  依賴矩陣  範例原樣 → 過;清空一格、不依賴沒寫理由、少一列、少一欄、沒有呼叫關係、phase 底下寫 **依賴** → 不過
  新句型    第一個用到它的 phase 的 🔴 寫了句型 → 過;寫在後面的 phase → 不過;沒給 --impact → 未檢查
  量測護欄  techstack.md 有這一節而且 📏 指到它 → 過;techstack.md 沒有這一節、📎 指到 plan.md、沒寫判定者 → 不過
  退役      已交付 Plan 的 acceptance 路徑還在 runner 設定裡:Setup 沒有任務 → 不過,有任務 → 過;那個 Plan 還沒交付、路徑只出現在 .md → 過
  人工檔    這次範圍整個 @人工 的檔:排 🔴🟢🔵 → 不過,只排 🗑 → 這一條不再被判
  點名      🔴、🟢 只引用不改的檔不加反引號:範例原樣(兩個 phase 的 🟢 都寫 `src/room.ts`)→ 過;「沿用 `…`」、
            路徑後面括號寫「已由 T<編號> 寫好,沿用」、「會被 `…` 做到」→ 不過;005 真實的 tasks.md(ci/fixtures/005/tasks.md)擋下 8 行
  完整路徑  🔴、🟢 的反引號路徑從專案根目錄寫起:範例原樣(既有的檔放進暫存 repo,新檔標了 (新檔))→ 過;拿掉一個既有的檔 → 不過;
            完整路徑存在 → 過、不存在但標 (新檔) / (新檔,…) → 過、不存在又沒標 → 不過、只寫 `dsl.md` → 不過(列出同檔名的候選)、
            相對於 Plan 的 `features/acceptance/dsl.md` → 不過、走出 repo 的 `../…` → 不過
另外兩項是這幾條檢查的上下游:
  find_truth_impact.py 的 summary.new_sentences:分支起點之後加進 dsl.md 的句型與用到它的 Feature File;既有的句型不列
  implement 的 plan_scope.py 與 tasks 的 estimate_tasks.py:從依賴矩陣讀出每個 phase 的依賴,「不依賴」的格不算
用法:uv run --with pyyaml --with 'pydbml>=1.1,<2' --with 'gherkin-official>=43.0.0,<44' python -m unittest ci.test_check_tasks_planning
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# CHECK_TASKS 環境變數可以指到別的版本,拿改壞的腳本當對照組
SCRIPT = Path(os.environ.get("CHECK_TASKS", ROOT / "shared" / "scripts" / "check_tasks.py"))
EXAMPLE = ROOT / ".agents" / "skills" / "tasks" / "templates" / "tasks.example.md"

SPEC = "# 規格\n\n**狀態**:已核准\n\n### 使用者故事 1\n\n- **FR-002** 訊息內容限制\n- **NFR-003** 純文字顯示\n- **CH-001** 範例\n"
PLAN = "# Plan\n\n## 待決問題\n\n| 編號 | 提出的步驟 | 問題 | 擋住 | 決定 |\n|---|---|---|---|---|\n| Q1 | system-analysis | 範例 | — | 已決 |\n"
CHANGES = ("| Truth 檔 | 元素 | 動作 | 登記者 | 依據 |\n|---|---|---|---|---|\n"
           "| `features/backend/訊息內容限制.feature` | (整個檔) | ADD | dsl-refine | FR-002 |\n")
FEATURE = "# language: zh-TW\n功能: 訊息內容限制\n\n  @002-US1-BE-04\n  場景: 空白訊息\n    當 \"房主\" 傳訊息 \"\"\n"
TECHSTACK = "# 技術堆疊\n\n## 量測護欄\n\n- 判定者:Claude,使用者尚未複核(002-R6)\n- P1:只啟動本機子行程(002-R6)\n"
C_DEPEND = "依賴矩陣"
C_SENTENCE = "新句型"
C_GUARD = "📏 量測照 techstack.md"
C_RETIRE = "已交付 Plan 的 acceptance"
C_CITE = "🔴、🟢 只引用"
C_PATH = "🔴、🟢 反引號的路徑"
C_ENDPOINT = "〈端點〉表每個資料夾一列"
BACKEND_SUPPORT = "(Truth 後端的全部 Feature File) | `backend/` |"
# 範例 tasks.example.md 裡沒標 (新檔) 的反引號路徑:002 開始時就在的檔
EXISTING = ["src/room.ts", "src/server.ts", "public/index.html", "backend/features/steps/共用/_共用_列舉.py",
            "backend/features/steps/房間/離開房間.py", "backend/features/steps/房間/進入房間.py", "frontend/src/steps/對局/猜測.ts",
            "frontend/src/steps/房間/離開房間.ts", "frontend/src/steps/房間/進入房間.ts",
            "specs/truth/features/backend/進入房間.feature", "specs/plans/002-in-game-chat/features/acceptance/dsl.md"]
FIXTURE_005 = ROOT / "ci" / "fixtures" / "005" / "tasks.md"
ROW_CHAT = "| `features/frontend/對戰中聊天.feature` |"
CELL = "不依賴:送出的訊息都在長度與內容限制內,走不到拒絕"
SENTENCE = '"{玩家}" 傳訊息 "{內容}"'
OLD_PLAN = "001-online-guess-number-pvp"
NEEDLE = f"specs/plans/{OLD_PLAN}/features/acceptance"
RETIRE_TASK = (f"- [ ] T001 退役 `{OLD_PLAN}` 的 acceptance:從 `frontend/playwright.acceptance.config.ts` 移除它的專案,刪掉 `frontend/src/steps/舊旅程/`\n"
               "  - 📎 `plan.md` § Project Structure\n")


def impact(new: list[dict]) -> dict:
    return {"plan": "specs/plans/002-in-game-chat", "repo": ".", "base": None, "mode": "from-changes", "notes": [], "elements": [],
            "summary": {"by_file": [], "possible_files": [], "orphan_sentences": [], "removed_definitions": [], "unresolved_items": [],
                        "new_sentences": new}}


def fresh(users: list[str]) -> dict:
    return {"endpoint": "features/backend", "type": "When", "sentence": SENTENCE, "users": [f"features/backend/{name}.feature" for name in users]}


class PlanningCheckTest(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = tempfile.TemporaryDirectory()
        self.repo = Path(self.dir.name)
        self.plan = self.repo / "specs" / "plans" / "002-in-game-chat"
        self.plan.mkdir(parents=True)
        (self.plan / "spec.md").write_text(SPEC, encoding="utf-8")
        (self.plan / "plan.md").write_text(PLAN, encoding="utf-8")
        (self.plan / "truth-changes.md").write_text(CHANGES, encoding="utf-8")
        self.truth = self.repo / "specs" / "truth"
        (self.truth / "features" / "backend").mkdir(parents=True)
        (self.truth / "features" / "backend" / "訊息內容限制.feature").write_text(FEATURE, encoding="utf-8")
        (self.truth / "techstack.md").write_text(TECHSTACK, encoding="utf-8")
        self.tasks = self.plan / "tasks.md"
        self.example = EXAMPLE.read_text(encoding="utf-8")
        self.impact = self.repo / "impact.json"
        self.git("init", "-q")

    def tearDown(self) -> None:
        self.dir.cleanup()

    def git(self, *args: str) -> None:
        subprocess.run(["git", "-C", str(self.repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], check=True, capture_output=True)

    def check(self, name: str, tasks: str, report: dict | None = None) -> dict:
        self.tasks.write_text(tasks, encoding="utf-8")
        args = [sys.executable, str(SCRIPT), "--tasks", str(self.tasks), "--plan", str(self.plan), "--repo", str(self.repo)]
        if report is not None:
            self.impact.write_text(json.dumps(report, ensure_ascii=False), encoding="utf-8")
            args += ["--impact", str(self.impact)]
        done = subprocess.run(args, capture_output=True, text=True, encoding="utf-8")
        self.assertIn(done.returncode, (0, 1), done.stderr)
        return next(c for c in json.loads(done.stdout)["checks"] if c["check"].startswith(name))

    def reasons(self, check: dict) -> str:
        return " ".join(v["reason"] for v in check["violations"])

    # ---- 依賴矩陣
    def test_matrix_example_passes(self) -> None:
        check = self.check(C_DEPEND, self.example)
        self.assertEqual(check["result"], "過", self.reasons(check))

    def test_matrix_empty_cell_fails(self) -> None:
        self.assertIn(CELL, self.example)
        check = self.check(C_DEPEND, self.example.replace(CELL, " ", 1))
        self.assertEqual(check["result"], "不過")
        self.assertIn("不能留空", self.reasons(check))

    def test_matrix_no_reason_fails(self) -> None:
        check = self.check(C_DEPEND, self.example.replace(CELL, "不依賴", 1))
        self.assertEqual(check["result"], "不過")
        self.assertIn("後面要寫理由", self.reasons(check))

    def test_matrix_missing_row_fails(self) -> None:
        row = next(line for line in self.example.splitlines() if line.startswith(ROW_CHAT))
        check = self.check(C_DEPEND, self.example.replace(row + "\n", ""))
        self.assertEqual(check["result"], "不過")
        self.assertIn("少了消費端", self.reasons(check))

    def test_matrix_missing_column_fails(self) -> None:
        lines = self.example.splitlines()
        start = lines.index("### 依賴矩陣")
        for index in range(start + 2, start + 7):
            cells = lines[index].strip().strip("|").split("|")
            lines[index] = "|" + "|".join(cells[:-1]) + "|"
        check = self.check(C_DEPEND, "\n".join(lines) + "\n")
        self.assertEqual(check["result"], "不過")
        self.assertIn("少了提供端", self.reasons(check))

    def test_matrix_without_calls_fails(self) -> None:
        check = self.check(C_DEPEND, self.example.replace("- **呼叫關係**:E1 → E2\n", ""))
        self.assertEqual(check["result"], "不過")
        self.assertIn("呼叫關係", self.reasons(check))

    def test_depends_field_in_phase_fails(self) -> None:
        text = self.example.replace("- **Story**:US1(P1)\n", "- **依賴**:`features/backend/傳送訊息.feature`(順序)\n- **Story**:US1(P1)\n", 1)
        self.assertNotEqual(text, self.example)
        check = self.check(C_DEPEND, text)
        self.assertEqual(check["result"], "不過")
        self.assertIn("phase 底下不寫", self.reasons(check))

    # ---- 新句型
    def test_sentence_in_first_user_passes(self) -> None:
        check = self.check(C_SENTENCE, self.example, impact([fresh(["傳送訊息", "訊息內容限制"])]))
        self.assertEqual(check["result"], "過", self.reasons(check))

    def test_sentence_in_later_phase_fails(self) -> None:
        text = self.example.replace(f"When「{SENTENCE}」、", "", 1)
        text = text.replace("- [ ] T005 🔴 /bdd Red:", f"- [ ] T005 🔴 /bdd Red:(When「{SENTENCE}」)", 1)
        self.assertEqual(text.count(SENTENCE), 1)
        check = self.check(C_SENTENCE, text, impact([fresh(["傳送訊息", "訊息內容限制"])]))
        self.assertEqual(check["result"], "不過")
        self.assertIn("Phase 2", self.reasons(check))

    def test_sentence_without_impact_is_unchecked(self) -> None:
        self.assertEqual(self.check(C_SENTENCE, self.example)["result"], "未檢查")

    # ---- 量測護欄
    def test_guard_example_passes(self) -> None:
        check = self.check(C_GUARD, self.example)
        self.assertEqual(check["result"], "過", self.reasons(check))

    def test_guard_missing_section_fails(self) -> None:
        (self.truth / "techstack.md").write_text("# 技術堆疊\n\n## 一覽\n", encoding="utf-8")
        check = self.check(C_GUARD, self.example)
        self.assertEqual(check["result"], "不過")
        self.assertIn("回 technical-research", self.reasons(check))

    def test_guard_pointing_to_plan_fails(self) -> None:
        check = self.check(C_GUARD, self.example.replace("  - 📎 `specs/truth/techstack.md` § 量測護欄", "  - 📎 `plan.md` § Q1", 1))
        self.assertEqual(check["result"], "不過")
        self.assertIn("T031", self.reasons(check))

    def test_guard_without_judge_fails(self) -> None:
        text = re.sub(r"(- \[ \] T032 📏[^\n]*?);判定者:[^\n]*", r"\1", self.example)
        self.assertNotEqual(text, self.example)
        check = self.check(C_GUARD, text)
        self.assertEqual(check["result"], "不過")
        self.assertIn("判定者", self.reasons(check))

    # ---- 已交付 Plan 的 acceptance
    def old_plan(self, status: str = "已交付", config: str = "frontend/playwright.acceptance.config.ts") -> None:
        old = self.repo / "specs" / "plans" / OLD_PLAN
        (old / "features" / "acceptance").mkdir(parents=True)
        (old / "spec.md").write_text(f"# 規格\n\n**狀態**:{status}\n\n## 需求\n", encoding="utf-8")
        (old / "features" / "acceptance" / "對局.feature").write_text("Feature: 對局\n", encoding="utf-8")
        path = self.repo / config
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"features: ['../{NEEDLE}/*.feature']\n", encoding="utf-8")
        self.git("add", "-A")

    def test_retire_missing_task_fails(self) -> None:
        self.old_plan()
        check = self.check(C_RETIRE, self.example)
        self.assertEqual(check["result"], "不過")
        self.assertIn(OLD_PLAN, self.reasons(check))

    def test_retire_task_passes(self) -> None:
        self.old_plan()
        text = self.example.replace("  - 📎 `plan.md` § Project Structure\n", "  - 📎 `plan.md` § Project Structure\n" + RETIRE_TASK.replace("T001 ", "T034 "), 1)
        self.assertIn("T034 退役", text)
        check = self.check(C_RETIRE, text)
        self.assertEqual(check["result"], "過", self.reasons(check))

    def test_retire_not_delivered_passes(self) -> None:
        self.old_plan(status="已核准")
        self.assertEqual(self.check(C_RETIRE, self.example)["result"], "過")

    def test_retire_ignores_markdown(self) -> None:
        self.old_plan(config="docs/說明.md")
        self.assertEqual(self.check(C_RETIRE, self.example)["result"], "過")

    # ---- 整個 @人工 的檔
    def manual_only(self) -> None:
        (self.plan / "truth-changes.md").write_text(
            "| Truth 檔 | 元素 | 動作 | 登記者 | 依據 |\n|---|---|---|---|---|\n"
            "| `features/backend/訊息內容限制.feature` | Rule「空白訊息必須被拒絕」 | MODIFY | dsl-refine | CH-001 |\n", encoding="utf-8")
        (self.truth / "features" / "backend" / "訊息內容限制.feature").write_text(
            "# language: zh-TW\n功能: 訊息內容限制\n\n  規則: 空白訊息必須被拒絕\n\n    @002-US1-BE-04 @人工\n    場景: 空白訊息\n      當 \"房主\" 傳訊息 \"\"\n", encoding="utf-8")

    def test_manual_only_with_bdd_tasks_fails(self) -> None:
        self.manual_only()
        check = self.check("變更清單與 acceptance", self.example)
        self.assertIn("都帶 @人工", self.reasons(check))

    def test_manual_only_with_remove_only_is_allowed(self) -> None:
        self.manual_only()
        lines = self.example.splitlines()
        start = next(i for i, line in enumerate(lines) if line.startswith("- [ ] T005 🔴"))
        lines[start:start + 3] = ["- [ ] T005 🗑 移除:刪掉 `backend/features/steps/聊天/傳送訊息.py` 裡句型「已傳空白訊息」的 Step Definition"]
        check = self.check("變更清單與 acceptance", "\n".join(lines) + "\n")
        self.assertNotIn("都帶 @人工", self.reasons(check))

    # ---- 點名
    def test_cite_example_passes(self) -> None:
        greens = [line for line in self.example.splitlines() if "🟢" in line and line.startswith("- [ ] T") and "在 `src/room.ts`" in line]
        self.assertGreaterEqual(len(greens), 2, "對照組要有兩個 phase 的 🟢 都改 `src/room.ts`")
        check = self.check(C_CITE, self.example)
        self.assertEqual(check["result"], "過", self.reasons(check))

    def test_cite_reference_with_backticks_fails(self) -> None:
        red = "- [ ] T005 🔴 /bdd Red:在 `backend/features/steps/聊天/傳送訊息.py`"
        self.assertIn(red, self.example)
        for text, path in (
                (red + "(Given「房間裡有」已由 T002 寫好,沿用)", "backend/features/steps/聊天/傳送訊息.py"),
                (red + "、沿用 `backend/features/steps/聊天/收到訊息.py` 的 Then", "backend/features/steps/聊天/收到訊息.py"),
                (red + ";US1-BE-04 會被既有的 `src/server.ts` 做到(`src/room.ts` 的長度檢查)", "src/room.ts")):
            check = self.check(C_CITE, self.example.replace(red, text, 1))
            self.assertEqual(check["result"], "不過", text)
            self.assertIn(f"`{path}`", self.reasons(check))
        check = self.check(C_CITE, self.example.replace(red, red + ",Given「房間裡有」沿用 T002", 1))
        self.assertEqual(check["result"], "過", "沿用寫任務編號、不寫路徑")

    def test_cite_005_tasks(self) -> None:
        check = self.check(C_CITE, FIXTURE_005.read_text(encoding="utf-8"))
        lines = FIXTURE_005.read_text(encoding="utf-8").splitlines()
        blocked = [lines[v["line"] - 1].split(" ")[2] for v in check["violations"]]
        self.assertEqual(blocked, ["T011", "T014", "T017", "T027", "T030", "T034", "T037", "T040"])
        self.assertIn("`backend/features/steps/房間/再來一局.py`", check["violations"][0]["reason"])
        self.assertIn("`src/room.ts`", check["violations"][1]["reason"])


    # ---- 完整路徑
    def existing(self) -> None:
        for name in EXISTING:
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("", encoding="utf-8")

    # ---- 〈端點〉表的測試支援資料夾
    def endpoint_check(self, tasks: str) -> dict:
        for folder in ("frontend", "backend", "backend/tests"):
            (self.repo / folder).mkdir(parents=True, exist_ok=True)
        return self.check(C_ENDPOINT, tasks)

    def test_support_folder_example_passes(self) -> None:
        check = self.endpoint_check(self.example)
        self.assertEqual(check["result"], "過", self.reasons(check))

    def test_support_folder_written_or_none(self) -> None:
        """寫明存在的資料夾、或寫「無」都過;沒有這一欄(舊的 4 欄)、沒有反引號、不存在、在 specs/ 底下、專案根目錄都不過。"""
        self.assertIn(BACKEND_SUPPORT, self.example)
        cases = {"`backend/tests/`": None, "無(測試和產品碼在同一個資料夾)": None,
                 "backend": "以反引號寫出", "`backend/nope/`": "找不到這個資料夾", "`specs/truth/features/backend/`": "specs/ 底下",
                 "`./`": "不能是專案根目錄", "`backend`": "以 / 結尾"}
        for cell, reason in cases.items():
            with self.subTest(cell):
                check = self.endpoint_check(self.example.replace(BACKEND_SUPPORT, f"(Truth 後端的全部 Feature File) | {cell} |"))
                if reason is None:
                    self.assertEqual(check["result"], "過", self.reasons(check))
                else:
                    self.assertEqual(check["result"], "不過")
                    self.assertIn(reason, self.reasons(check))
        old = self.endpoint_check(self.example.replace(BACKEND_SUPPORT, "(Truth 後端的全部 Feature File) |"))
        self.assertEqual(old["result"], "不過")
        self.assertIn("要有 5 欄", self.reasons(old))

    def test_path_example_passes(self) -> None:
        self.existing()
        check = self.check(C_PATH, self.example)
        self.assertEqual(check["result"], "過", self.reasons(check))
        (self.repo / "src" / "server.ts").unlink()
        check = self.check(C_PATH, self.example)
        self.assertEqual(check["result"], "不過", "拿掉既有的 src/server.ts(對照組)")
        self.assertIn("`src/server.ts`", self.reasons(check))

    def test_path_full_new_or_bare(self) -> None:
        self.existing()
        (self.truth / "features" / "backend" / "dsl.md").write_text("# dsl\n", encoding="utf-8")
        red = "- [ ] T002 🔴 /bdd Red:在 `backend/features/steps/聊天/傳送訊息.py`(新檔)"
        self.assertIn(red, self.example)
        for tail, expected in ((";`specs/truth/features/backend/dsl.md` 的列舉值改了", "過"),
                               (";`backend/features/steps/共用/_共用_列舉.py` 跟著改", "過"),
                               (";另建 `backend/features/steps/聊天/_聊天_共用.py`(新檔)", "過"),
                               (";另建 `backend/features/steps/聊天/_聊天_共用.py` (新檔,When「傳訊息」)", "過"),
                               (";另建 `backend/features/steps/聊天/_聊天_共用.py`", "不過"),
                               (";`dsl.md` 的列舉值改了", "不過"),
                               (";照 `features/acceptance/dsl.md` 的句型", "不過"),
                               (";`../outside.py` 跟著改", "不過")):
            check = self.check(C_PATH, self.example.replace(red, red + tail, 1))
            self.assertEqual(check["result"], expected, f"{tail}:{self.reasons(check)}")
        check = self.check(C_PATH, self.example.replace(red, red + ";`dsl.md` 的列舉值改了", 1))
        self.assertIn("T002", self.reasons(check))
        self.assertIn("`dsl.md`", self.reasons(check))
        self.assertIn("`specs/truth/features/backend/dsl.md`", self.reasons(check), "列出同檔名的候選")


DSL_BASE = ("# dsl\n\n## When 句型\n\n| 句型 | Gherkin 參數 | Data Table | 預設參數 | 測試撰寫語意 | 用到它的案例 |\n|---|---|---|---|---|---|\n"
            "| `\"{玩家}\" 猜 \"{猜測}\"` | 無 | 不支援 | 無 | 送出猜測 | 001-US1-BE-01 |\n")
DSL_NEW_ROW = "| `\"{玩家}\" 把答案換成 \"{新答案}\"` | 無 | 不支援 | 無 | 送出新答案 | 004-US2-BE-01 |\n"
GUESS = "Feature: 猜測\n\n  Rule: 輪流猜\n\n    @001-US1-BE-01\n    Example: 猜一次\n      When \"甲\" 猜 \"0123\"\n"
SWAP = "Feature: 更換答案\n\n  Rule: 可以換\n\n    @004-US2-BE-01\n    Example: 換一次\n      When \"乙\" 把答案換成 \"9876\"\n"


class NewSentencesTest(unittest.TestCase):
    def test_new_sentence_lists_users(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            repo = Path(folder)

            def git(*args: str) -> str:
                return subprocess.run(["git", "-C", folder, "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                                      check=True, capture_output=True, text=True).stdout.strip()

            backend = repo / "specs" / "truth" / "features" / "backend"
            backend.mkdir(parents=True)
            (backend / "dsl.md").write_text(DSL_BASE, encoding="utf-8")
            (backend / "猜測.feature").write_text(GUESS, encoding="utf-8")
            git("init", "-q")
            git("add", ".")
            git("commit", "-q", "-m", "起點")
            base = git("rev-parse", "HEAD")
            (backend / "dsl.md").write_text(DSL_BASE + DSL_NEW_ROW, encoding="utf-8")
            (backend / "更換答案.feature").write_text(SWAP, encoding="utf-8")
            plan = repo / "specs" / "plans" / "004-換答案"
            plan.mkdir(parents=True)
            (plan / "spec.md").write_text(f"# 規格\n\n**分支起點**:`{base}`\n\n- **FR-001** 範例\n", encoding="utf-8")
            (plan / "truth-changes.md").write_text("| Truth 檔 | 元素 | 動作 | 登記者 | 依據 |\n|---|---|---|---|---|\n"
                                                    "| `features/backend/更換答案.feature` | (整個檔) | ADD | dsl-refine | FR-001 |\n", encoding="utf-8")
            done = subprocess.run([sys.executable, str(ROOT / "shared" / "scripts" / "find_truth_impact.py"), "--plan", str(plan), "--repo", folder, "--from-changes"],
                                  capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(done.returncode, 0, done.stderr)
            new = json.loads(done.stdout)["summary"]["new_sentences"]
            self.assertEqual(new, [{"endpoint": "features/backend", "type": "When", "sentence": '"{玩家}" 把答案換成 "{新答案}"',
                                    "users": ["features/backend/更換答案.feature"]}])


class MatrixReaderTest(unittest.TestCase):
    def read(self, script: Path) -> dict:
        # 兩支腳本各自帶一份 read_matrix(不是共用檔),只取出這個函式來執行,不載入整支腳本的相依套件
        code = ("import json, sys\n"
                "source = open(sys.argv[1], encoding='utf-8').read()\n"
                "start = source.index('def read_matrix'); end = source.index('\\n\\n\\ndef ', start)\n"
                "scope = {'re': __import__('re')}\n"
                "exec(source[start:end], scope)\n"
                "print(json.dumps(scope['read_matrix'](sys.stdin.read()), ensure_ascii=False))\n")
        done = subprocess.run([sys.executable, "-c", code, str(script)], input=EXAMPLE.read_text(encoding="utf-8"), capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def test_readers_take_only_depend_cells(self) -> None:
        for script in (ROOT / ".agents" / "skills" / "implement" / "scripts" / "plan_scope.py", ROOT / ".agents" / "skills" / "tasks" / "scripts" / "estimate_tasks.py"):
            matrix = self.read(script)
            self.assertEqual(matrix["features/frontend/對戰中聊天.feature"], ["features/backend/傳送訊息.feature", "features/backend/對戰中聊天.feature"], script.name)
            self.assertEqual(len(matrix["features/frontend/聊天區的開放與關閉.feature"]), 4, script.name)


if __name__ == "__main__":
    unittest.main()
