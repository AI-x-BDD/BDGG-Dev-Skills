"""tasks.md 任務編號帶小寫字尾(T001a、T001b,homelab-rebuild R66)時,implement 與 tasks 的腳本要認得。

apps/service-template 的 spec-tasks CI 已接受 `T[0-9]{3}[[:lower:]]?`;這裡確認 check_phase.py、check_tasks.py、
plan_scope.py 和它一致;另外確認 plan_scope.py 從〈影響〉表帶出 phase 的被波及檔 affected 與只跑那個檔的指令。用法:python3 ci/test_task_ids.py(要裝 pyyaml);
SKILLS_ROOT 環境變數可以指到別的 .agents/skills 目錄,拿修改前的腳本當對照組。
check_tasks.py 要 gherkin-official;本機用 `uv run --with pyyaml --with 'pydbml>=1.1,<2' --with 'gherkin-official>=43.0.0,<44' python ci/test_task_ids.py`。
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(os.environ.get("SKILLS_ROOT", Path(__file__).resolve().parent.parent / ".agents" / "skills"))
CHECK_PHASE = ROOT / "implement" / "scripts" / "check_phase.py"
CHECK_TASKS = ROOT / "tasks" / "scripts" / "check_tasks.py"
PLAN_SCOPE = ROOT / "implement" / "scripts" / "plan_scope.py"

SPEC = "# 規格\n\n- **FR-001** 範例需求\n"
FEATURE = "# language: zh-TW\n功能: 範例\n\n  @001-US1-BE-01\n  場景: 範例\n    當 什麼都不做\n"
CHANGES = "| Truth 檔 | 元素 | 動作 | 登記者 | 依據 |\n|---|---|---|---|---|\n| `features/backend/範例.feature` | (整個檔) | ADD | dsl-refine | FR-001 |\n"
PLAN = "# Plan\n\n## 待決問題\n\n| 編號 | 步驟 | 問題 | 卡住 | 決定 |\n|---|---|---|---|---|\n"


def tasks_md(lines: list[str], coverage: str = "") -> str:
    body = "".join(f"- [{mark}] {task_id} 建立 `{task_id.lower()}/README.md`\n  - 📎 `spec.md` § FR-001\n" for mark, task_id in lines)
    return f"# Tasks\n\n## Phase 1: Setup\n\n{body}{coverage}\n**Checkpoint**: 完成\n\n## Phase 2: Polish\n\n- [ ] T009 收尾 `z/README.md`\n  - 📎 `spec.md` § FR-001\n"


def run(script: Path, *args: str) -> tuple[int, dict]:
    done = subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True, encoding="utf-8")
    try:
        return done.returncode, json.loads(done.stdout)
    except json.JSONDecodeError:
        return done.returncode, {"stdout": done.stdout, "stderr": done.stderr}


class TaskIdTest(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = tempfile.TemporaryDirectory()
        # Plan / Truth 兩區:Plan 在 specs/plans/<NNN>-…,Feature File 在 specs/truth,由 truth-changes.md 登記
        self.repo = Path(self.dir.name)
        self.package = self.repo / "specs" / "plans" / "001-example"
        self.package.mkdir(parents=True)
        (self.package / "spec.md").write_text(SPEC, encoding="utf-8")
        (self.package / "plan.md").write_text(PLAN, encoding="utf-8")
        (self.package / "truth-changes.md").write_text(CHANGES, encoding="utf-8")
        truth = self.repo / "specs" / "truth" / "features" / "backend"
        truth.mkdir(parents=True)
        (truth / "範例.feature").write_text(FEATURE, encoding="utf-8")
        self.tasks = self.package / "tasks.md"

    def tearDown(self) -> None:
        self.dir.cleanup()

    def write(self, lines: list[tuple[str, str]], coverage: str = "", tail: str = "T009") -> None:
        text = tasks_md(lines, coverage).replace("T009", tail)
        self.tasks.write_text(text, encoding="utf-8")

    def ids_check(self) -> dict:
        _, result = run(CHECK_TASKS, "--tasks", str(self.tasks), "--plan", str(self.package), "--repo", str(self.repo))
        return next(c for c in result.get("checks", []) if c["check"].startswith("任務編號"))

    # check_phase.py
    def test_phase_sees_unchecked_subtask(self) -> None:
        self.write([("X", "T001a"), (" ", "T001b"), ("X", "T002")], tail="T003")
        code, result = run(CHECK_PHASE, "--tasks", str(self.tasks), "--phase", "1")
        self.assertEqual(code, 1)
        self.assertEqual(result.get("unchecked_tasks"), ["T001b"])
        self.assertEqual(result.get("task_count"), 3)

    def test_phase_passes_when_subtasks_ticked(self) -> None:
        self.write([("X", "T001a"), ("X", "T001b"), ("X", "T002")], tail="T003")
        code, result = run(CHECK_PHASE, "--tasks", str(self.tasks), "--phase", "1")
        self.assertEqual(code, 0, result)
        self.assertEqual(result.get("task_count"), 3)

    # check_tasks.py
    def test_ids_accept_subtasks(self) -> None:
        self.write([(" ", "T001a"), (" ", "T001b"), (" ", "T002"), (" ", "T003a")], tail="T004")
        self.assertEqual(self.ids_check()["result"], "過")

    def test_ids_reject_plain_and_suffixed_same_number(self) -> None:
        self.write([(" ", "T001"), (" ", "T001a"), (" ", "T002")], tail="T003")
        self.assertEqual(self.ids_check()["result"], "不過")

    def test_ids_reject_suffix_gap(self) -> None:
        self.write([(" ", "T001a"), (" ", "T001c"), (" ", "T002")], tail="T003")
        self.assertEqual(self.ids_check()["result"], "不過")

    def test_ids_reject_number_gap(self) -> None:
        self.write([(" ", "T001"), (" ", "T003")], tail="T004")
        self.assertEqual(self.ids_check()["result"], "不過")

    def test_ids_reject_duplicate_subtask(self) -> None:
        self.write([(" ", "T001a"), (" ", "T001a"), (" ", "T002")], tail="T003")
        self.assertEqual(self.ids_check()["result"], "不過")

    # plan_scope.py
    def test_scope_accepts_subtask(self) -> None:
        self.write([(" ", "T001a"), (" ", "T001b"), (" ", "T002")], tail="T003")
        code, result = run(PLAN_SCOPE, "--tasks", str(self.tasks), "--plan", str(self.package / "plan.md"), "--scope", "T001a")
        self.assertEqual(code, 0, result)
        ids = [t["id"] for p in result["phases"] for t in p["tasks"]]
        self.assertEqual(ids, ["T001a", "T001b", "T002"])
        self.assertEqual(result["extended"], ["T001b", "T002"])

    def test_scope_lists_affected_files(self) -> None:
        text = (
            "# Tasks\n\n## 端點\n\n| Endpoint | `features/` 資料夾 | 資料夾 Runner(排除 `@人工`) | 回歸(不排除 `@人工`) |\n|---|---|---|---|\n"
            "| E1 前端畫面與互動 | `frontend/` | `cd frontend && npx bddgen --tags \"not @人工\" && npx playwright test specs/truth/features/frontend` | `cd frontend && npx playwright test` |\n"
            "| E2 後端 | `backend/` | `cd backend && uv run behave --tags=\"not @人工\" ../specs/truth/features/backend` | `cd backend && uv run behave` |\n\n"
            "## 影響\n\n| 被波及的 Feature File | 來自哪一列變更 | 類別 | 意思會變的 Rule | 去處 |\n|---|---|---|---|---|\n"
            "| `features/backend/進入房間.feature` | `contracts/x.yaml` § `E` | 跟著改實作 | — | Phase 1 |\n"
            "| `features/backend/進入房間.feature` | `features/backend/dsl.md` § 共用定義「甲」 | 跟著改實作 | — | Phase 1 |\n"
            "| `features/frontend/對手離開.feature` | `contracts/x.yaml` § `E` | 跟著改實作 | — | Phase 1 |\n"
            "| `features/backend/開始對局.feature` | `contracts/x.yaml` § `E` | 不受影響:沒用到 | — | — |\n"
            "| `features/backend/判定勝負.feature` | `contracts/x.yaml` § `E` | 意思會變 | Rule「丁」 | Q1 |\n"
            "| `features/frontend/聊天區.feature` | `contracts/x.yaml` § `E` | 跟著改實作 | — | Phase 2 |\n\n"
            "可能波及:0 個檔,不逐列判讀\n\n"
            "## Phase 1: `features/backend/範例.feature`\n\n- **Endpoint**:E2 後端\n"
            "- **Runner**:`cd backend && uv run behave --tags=\"not @人工\" ../specs/truth/features/backend/範例.feature`\n\n"
            "- [ ] T001 🔴 /bdd Red:在 `backend/features/steps/範例.py` 寫\n- [ ] T002 🟢 /bdd Green:在 `src/a.ts` 讓這個檔全綠\n"
            "- [ ] T003 🔵 /bdd Refactor:範圍限 `src/`\n\n"
            "## Phase 2: `features/frontend/範例.feature`\n\n- **Endpoint**:E1 前端畫面與互動\n"
            "- **Runner**:`cd frontend && npx bddgen --tags \"not @人工\" && npx playwright test specs/truth/features/frontend/範例`\n\n"
            "- [ ] T004 🔴 /bdd Red:在 `frontend/src/steps/範例.ts` 寫\n"
        )
        self.tasks.write_text(text, encoding="utf-8")
        code, result = run(PLAN_SCOPE, "--tasks", str(self.tasks), "--plan", str(self.package / "plan.md"), "--repo", str(self.repo))
        self.assertEqual(code, 0, result)
        affected = {p["number"]: p["affected"] for p in result["phases"]}
        self.assertEqual(affected[1], [
            {"feature_file": "features/backend/進入房間.feature", "sources": ["`contracts/x.yaml` § `E`", "`features/backend/dsl.md` § 共用定義「甲」"],
             "command": 'cd backend && uv run behave --tags="not @人工" ../specs/truth/features/backend/進入房間.feature'},
            {"feature_file": "features/frontend/對手離開.feature", "sources": ["`contracts/x.yaml` § `E`"],
             "command": 'cd frontend && npx bddgen --tags "not @人工" && npx playwright test specs/truth/features/frontend/對手離開'},
        ])
        self.assertEqual([a["feature_file"] for a in affected[2]], ["features/frontend/聊天區.feature"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
