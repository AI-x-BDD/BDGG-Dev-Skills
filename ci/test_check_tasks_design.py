"""shared/scripts/check_tasks.py 的〈設計文件〉:Endpoint 的設計文件從 plan.md 查,Feature File phase 的 📎 引用它或寫 設計:無(理由)。

fixture 是暫存目錄裡的相簿專案(git repo):E1 後端相簿 API,〈分析波段〉S1 api-plan、S2 design-plan,
Documentation 樹寫 S2 的產出是 `specs/truth/design/album.md`(設計文件用端點短名,和 `features/backend/` 不同名);
truth-changes.md 有 Feature File 一列與 design-plan 登記的一列。
涵蓋:
  正例      📎 `specs/truth/design/album.md` § 流程 流1、模組 模1 → 整份過;改寫 `- **設計**:無(<理由>)` → 整份過
  對照組    路徑不存在、編號不存在(流9)、段落名不是標題、漏引用、設計:無 沒寫理由、設計:無 與 📎 同時寫、
            沒有設計文件的 Endpoint 寫 設計:無 → 〈設計文件〉不過
  對應      Documentation 樹少了 design-plan 的產出、產出檔不在 repo、清單登記了 design/ 卻沒有 design-plan 的步驟 → 不過
  其他檢查  每個正例與對照組裡,〈設計文件〉以外的檢查都過(新檢查不連帶弄壞別項)
CHECK_TASKS 環境變數可以指到別的版本(例如改前的版本當對照組:對照組都會過,因為改前沒有這一項)。
用法:uv run --with pyyaml --with 'pydbml>=1.1,<2' --with 'gherkin-official>=43.0.0,<44' python -m unittest ci.test_check_tasks_design
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECK = Path(os.environ.get("CHECK_TASKS", ROOT / "shared" / "scripts" / "check_tasks.py"))
PLAN_DIR = "specs/plans/001-album"
C_DESIGN = "有設計文件的 Endpoint"

SPEC = "# 規格: 相簿\n\n**狀態**:已核准\n\n### 使用者故事 1 - 上傳照片(Priority: P1)\n\n- **FR-001** 成員上傳照片之後,相簿裡看得到\n"
TREE_DESIGN = "├── design/\n│   └── album.md               # S2 ADD(E1 後端相簿 API,design-plan)\n"
PLAN = """# 系統分析規劃: 相簿

## Project Structure

### Documentation (this feature)

```text
specs/truth/
├── contracts/
│   └── album.openapi.yaml     # S1 ADD(E1 後端相簿 API,api-plan)
{tree_design}└── techstack.md
```

## 分析流程規劃

### 端點盤點

這次需求涉及 1 個端點。每個端點視為一個獨立系統,分析的對象是它對外的介面:

| # | 端點 | 介面 | 這次的變更 | 業務邏輯複雜 | 需求出處 |
|---|---|---|---|---|---|
| E1 | 後端相簿 API(Python) | HTTP API:上傳與查詢 | 新增 | 是(③ FR-001) | FR-001 |

### 分析波段

| Wave | 步驟 | 介面 | Planner | 平行 | 排在這一波的理由 |
|---|---|---|---|---|---|
| 1 | S1 | E1 後端相簿 API | api-plan | — | 直接由 FR 推出 |
{design_wave}
## 待決問題

| Q | 提出的步驟 | 問題與可選的做法 | 擋住 | 決定 |
|---|---|---|---|---|
"""
DESIGN_WAVE = "| 2 | S2 | E1 後端相簿 API | design-plan | — | 從 S1 的契約操作拉循序圖 |\n"
FEATURE_ROW = "| `features/backend/上傳照片.feature` | (整個檔) | ADD | dsl-refine | FR-001 |\n"
DESIGN_ROW = "| `design/album.md` | 流程 流1 | ADD | design-plan | FR-001 |\n"
CHANGES_HEAD = "| Truth 檔 | 元素 | 動作 | 登記者 | 依據 |\n|---|---|---|---|---|\n"
FEATURE = ("# language: zh-TW\n功能: 上傳照片\n\n  規則: 上傳之後相簿裡看得到\n\n    @001-US1-BE-01 @001-FR-001\n    場景: 上傳一張\n"
           "      當 \"Alice\" 上傳照片 \"a.jpg\"\n      那麼 相簿裡有 \"a.jpg\"\n")
DSL = ("# DSL: backend\n\n## 介面來源\n\n| 介面 | 來源 | 依據 |\n|---|---|---|\n"
       "| 上傳照片 | 正式 | `specs/truth/contracts/album.openapi.yaml` 的 `POST /photos` |\n")
OPENAPI = "openapi: 3.1.0\ninfo: {title: album, version: \"1\"}\npaths:\n  /photos:\n    post:\n      responses: {\"201\": {description: ok}}\n"
DESIGN = """# 設計文件 — 相簿

## 模式對照表

| 用了什麼模式 | 解決哪個 Force | 來自哪條需求 | 現在有幾種實作 | 哪個 Scenario 用到 |
|---|---|---|---|---|
| 策略模式(候1) | 力1 | 001-FR-001 | 待驗收 | 待驗收 |

## 1. Ⓐ 循序圖

| # | 流程 | 旅程 | 入口操作 | 種類 | 涵蓋的需求 |
|---|---|---|---|---|---|
| 流1 | 上傳照片 | @旅程1 | `upload` | 主流程 | 001-FR-001 |

## 5. 模組

| # | 模組 | 內含類別 |
|---|---|---|
| 模1 | 相簿 | Album、PhotoStore |
"""
CLIP_DESIGN = "- 📎 `spec.md` § FR-001;`specs/truth/design/album.md` § 流程 流1、模組 模1"
CLIP_PLAIN = "- 📎 `spec.md` § FR-001"
DESIGN_NONE = "- **設計**:無(只驗上傳的回應格式,不走設計裡任何流程)"
TASKS = """# Tasks: 相簿

## 端點

| Endpoint | `features/` 資料夾 | 資料夾 Runner(排除 `@人工`) | 回歸(不排除 `@人工`) | 測試支援資料夾 |
|---|---|---|---|---|
| E1 後端相簿 API | `backend/` | `cd backend && uv run behave --tags="not @人工" ../specs/truth/features/backend` | `cd backend && uv run behave`(Truth 後端的全部 Feature File) | `backend/features/` |

- **呼叫關係**:無

## 影響

| 被波及的 Feature File | 來自哪一列變更 | 類別 | 意思會變的 Rule | 去處 |
|---|---|---|---|---|
| 沒有 | | | | |

可能波及:0 個檔,不逐列判讀

追不到:0 項

---

## Phase 1: `features/backend/上傳照片.feature`

- **Endpoint**:E1 後端相簿 API
- **範圍**:ADD (整個檔)
- **Story**:US1(P1)🎯 MVP
- **Runner**:`cd backend && uv run behave --tags="not @人工" ../specs/truth/features/backend/上傳照片.feature`
- ⚙ `specs/truth/contracts/album.openapi.yaml` § `paths./photos.post`
{clip}

- [ ] T001 🔴 /bdd Red:在 `backend/features/steps/album_steps.py`(新檔)寫這個檔的 Step Definition,每個 Scenario 都有紅燈證據
- [ ] T002 🟢 /bdd Green:在 `backend/album.py`(新檔)讓這個檔全綠
- [ ] T003 🔵 /bdd Refactor:範圍限 `backend/`

---

## Phase 2: 全域測試區

**Purpose**: 照 `spec.md` 的 SC 與 NFR 量測跨故事的成功標準

- **不排量測的 SC、NFR**:無;只能人工量的:無

**Checkpoint**: 沒有量測項目
"""


class CheckTasksDesignTest(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = tempfile.TemporaryDirectory()

    def tearDown(self) -> None:
        self.dir.cleanup()

    def build(self, design_step: bool = True, tree: bool = True, design_file: bool = True, design_row: bool = True) -> Path:
        repo = Path(self.dir.name) / "repo"
        plan = repo / PLAN_DIR
        truth = repo / "specs" / "truth"
        for folder in (plan, truth / "features" / "backend", truth / "contracts", truth / "design", repo / "backend" / "features"):
            folder.mkdir(parents=True, exist_ok=True)
        (plan / "spec.md").write_text(SPEC, encoding="utf-8")
        (plan / "plan.md").write_text(PLAN.format(tree_design=TREE_DESIGN if tree else "", design_wave=DESIGN_WAVE if design_step else ""), encoding="utf-8")
        (plan / "truth-changes.md").write_text(CHANGES_HEAD + FEATURE_ROW + (DESIGN_ROW if design_row else ""), encoding="utf-8")
        (truth / "features" / "backend" / "上傳照片.feature").write_text(FEATURE, encoding="utf-8")
        (truth / "features" / "backend" / "dsl.md").write_text(DSL, encoding="utf-8")
        (truth / "contracts" / "album.openapi.yaml").write_text(OPENAPI, encoding="utf-8")
        (truth / "techstack.md").write_text("# 技術堆疊\n\n- 語言:Python\n", encoding="utf-8")
        if design_file:
            (truth / "design" / "album.md").write_text(DESIGN, encoding="utf-8")
        (repo / "backend" / "features" / ".keep").write_text("", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "init"], check=True)
        return repo

    def check(self, repo: Path, clip: str) -> dict[str, str]:
        path = repo / PLAN_DIR / "tasks.md"
        path.write_text(TASKS.format(clip=clip), encoding="utf-8")
        done = subprocess.run([sys.executable, str(CHECK), "--tasks", str(path), "--plan", str(repo / PLAN_DIR), "--repo", str(repo)],
                              capture_output=True, text=True, encoding="utf-8")
        self.assertIn(done.returncode, (0, 1), done.stderr)
        report = json.loads(done.stdout)
        failed = {c["check"]: " ".join(v["reason"] for v in c["violations"]) for c in report["checks"] if c["result"] == "不過"}
        self.assertEqual(done.returncode, 1 if failed else 0)
        return failed

    def design_failure(self, failed: dict[str, str]) -> str:
        others = {k: v for k, v in failed.items() if not k.startswith(C_DESIGN)}
        self.assertEqual(others, {}, "〈設計文件〉以外的檢查不該不過")
        hits = [v for k, v in failed.items() if k.startswith(C_DESIGN)]
        self.assertEqual(len(hits), 1, failed)
        return hits[0]

    def test_clip_cites_design_passes(self) -> None:
        self.assertEqual(self.check(self.build(), CLIP_DESIGN), {})

    def test_design_none_with_reason_passes(self) -> None:
        self.assertEqual(self.check(self.build(), CLIP_PLAIN + "\n" + DESIGN_NONE), {})

    def test_missing_path_fails(self) -> None:
        reason = self.design_failure(self.check(self.build(), CLIP_DESIGN.replace("design/album.md", "design/nosuch.md")))
        self.assertIn("`specs/truth/design/nosuch.md`", reason)
        self.assertIn("沒有這個檔", reason)
        self.assertIn("卻沒有引用它", reason)

    def test_unknown_number_fails(self) -> None:
        reason = self.design_failure(self.check(self.build(), CLIP_DESIGN.replace("流程 流1", "流程 流9")))
        self.assertIn("流程「流9」在設計文件裡找不到", reason)

    def test_section_name_not_heading_fails(self) -> None:
        reason = self.design_failure(self.check(self.build(), CLIP_DESIGN.replace("流程 流1、模組 模1", "整個設計")))
        self.assertIn("「整個設計」不是設計文件裡任何標題的文字", reason)
        self.assertEqual(self.check(self.build(), CLIP_DESIGN.replace("流程 流1、模組 模1", "模式對照表")), {})

    def test_missing_citation_fails(self) -> None:
        reason = self.design_failure(self.check(self.build(), CLIP_PLAIN))
        self.assertIn("`specs/truth/design/album.md`", reason)
        self.assertIn("卻沒有引用它", reason)

    def test_design_none_without_reason_fails(self) -> None:
        reason = self.design_failure(self.check(self.build(), CLIP_PLAIN + "\n- **設計**:無"))
        self.assertIn("無(<理由>)", reason)

    def test_design_none_with_clip_fails(self) -> None:
        reason = self.design_failure(self.check(self.build(), CLIP_DESIGN + "\n" + DESIGN_NONE))
        self.assertIn("二選一", reason)

    def test_design_none_without_design_doc_fails(self) -> None:
        repo = self.build(design_step=False, tree=False, design_row=False)
        reason = self.design_failure(self.check(repo, CLIP_PLAIN + "\n" + DESIGN_NONE))
        self.assertIn("沒有設計文件", reason)
        self.assertEqual(self.check(repo, CLIP_PLAIN), {})

    def test_tree_missing_output_fails(self) -> None:
        reason = self.design_failure(self.check(self.build(tree=False), CLIP_PLAIN))
        self.assertIn("Documentation 樹卻沒有註解寫 S2", reason)

    def test_design_file_missing_fails(self) -> None:
        reason = self.design_failure(self.check(self.build(design_file=False), CLIP_DESIGN))
        self.assertIn("--repo 裡沒有這個檔", reason)

    def test_change_row_without_design_step_fails(self) -> None:
        reason = self.design_failure(self.check(self.build(design_step=False, tree=False), CLIP_PLAIN))
        self.assertIn("對不到 Endpoint", reason)


if __name__ == "__main__":
    unittest.main()
