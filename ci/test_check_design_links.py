"""analyze/scripts/check_design_links.py:這次登記的流程、模組有 📎 引用;設計文件的增刪改逐項登記。

  - 這次沒登記的流程沒被引用 → 過(前幾個 Plan 留下的不擋)
  - 對照組:這次登記 ADD 的流程沒被引用 → 不過;被引用 → 過
  - 設計文件新增一個模式、一個類別卻沒登記 → 不過;補上 ADD 列 → 過
  - 模式對照表只改後兩欄(待驗收 → 架構驗收回寫的值)→ 不算修改,過
  - 流程那一列改了內容卻沒登記 → 不過
  - 既有類別新增成員卻沒登記 `類別 X` → 不過;登記 MODIFY → 過;只改 <<既有>> 標記不算修改
  - 清單沒有 design/ 的列 → 兩項都過,不讀 tasks.md
  - 分支起點的正則和 shared/scripts/check_truth_changes.py 的 BASE 逐字相同
fixture 是暫存目錄裡的小 git repo,分支起點有一份設計文件,之後各自改一點。
CHECK_DESIGN_LINKS 環境變數可以指到別的版本,拿修改前(不存在)的腳本當對照組。
用法:python3 -m unittest ci.test_check_design_links(只用標準函式庫與 git)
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
SCRIPT = Path(os.environ.get("CHECK_DESIGN_LINKS", ROOT / ".claude" / "skills" / "analyze" / "scripts" / "check_design_links.py"))
ANCHOR = "| `design/cli.md` | 類別 QuotaClient | MODIFY | design-plan | FR-001 |"  # 讓腳本知道這份設計文件這次有改
HEADER = "# Truth 變更清單\n\n| Truth 檔 | 元素 | 動作 | 登記者 | 依據 |\n|---|---|---|---|---|\n"
R_CITED = "這次登記的流程與模組有 📎 引用"
R_REGISTERED = "設計文件的增刪改都逐項登記"

DESIGN = """# 設計文件 — cli

> 入口契約:`specs/truth/contracts/cli.openapi.yaml`

## 模式對照表

| 用了什麼模式 | 解決哪個 Force | 來自哪條需求 | 現在有幾種實作 | 哪個 Scenario 用到 |
|---|---|---|---|---|
| 策略模式(候1) | 力1 | 001-NFR-001 | 待驗收 | 待驗收 |
{extra_pattern}
## 1. Ⓐ 循序圖

### 1.1 流程清單

| # | 流程 | 旅程 | 入口操作 | 種類 | 涵蓋的需求 |
|---|---|---|---|---|---|
| 流1 | 查額度 | @旅程1 | `getQuota` | 主流程 | 001-FR-001 |
| 流2 | 重設額度 | @旅程1 | `resetQuota` | 補充流程:重設 | {flow2_req} |
{extra_flow}
### 1.2 關鍵情境循序圖

#### 流1:查額度(@旅程1)

```mermaid
sequenceDiagram
    participant In as getQuota
```

#### 流2:重設額度(@旅程1)

```mermaid
sequenceDiagram
    participant In as resetQuota
```

## 4. 類別圖

```mermaid
classDiagram
    class QuotaClient {{
        <<既有>>
    }}
{extra_class}```

## 5. Ⓓ 軟體架構

### 5.1 模組表

| 模組 | 名稱 | 檔 | Level | 改變原因 | 類別 |
|---|---|---|---|---|---|
| 模1 | 額度 | `src/quota.py` | L0 | 額度計算 | QuotaClient |

## 6. 模式紀錄

### 候1 策略模式

- 需求出處:001-NFR-001
{extra_record}"""


def design(**parts: str) -> str:
    values = {"extra_pattern": "", "flow2_req": "001-FR-002", "extra_flow": "", "extra_class": "", "extra_record": ""}
    values.update(parts)
    return DESIGN.format(**values)


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True, encoding="utf-8").stdout.strip()


class CheckDesignLinksTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        git(self.repo, "init", "-q")
        git(self.repo, "config", "user.email", "ci@example.invalid")
        git(self.repo, "config", "user.name", "ci")
        self.doc = self.repo / "specs" / "truth" / "design" / "cli.md"
        self.doc.parent.mkdir(parents=True)
        self.doc.write_text(design(), encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "base")
        base = git(self.repo, "rev-parse", "HEAD")
        self.plan = self.repo / "specs" / "plans" / "002-quota"
        self.plan.mkdir(parents=True)
        (self.plan / "spec.md").write_text(f"# 規格\n\n**分支起點**:`{base}`\n\n- **FR-001** 顯示額度\n", encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def run_with(self, doc: str, rows: list[str], clips: list[str], tasks: bool = True) -> dict[str, list[str]]:
        self.doc.write_text(doc, encoding="utf-8")
        (self.plan / "truth-changes.md").write_text(HEADER + "".join(r + "\n" for r in rows), encoding="utf-8")
        if tasks:
            body = "".join(f"## Phase {n}: x\n\n- 📎 {clip}\n\n" for n, clip in enumerate(clips, 2))
            (self.plan / "tasks.md").write_text("# Tasks\n\n" + body, encoding="utf-8")
        result = subprocess.run([sys.executable, str(SCRIPT), "--plan", str(self.plan), "--repo", str(self.repo)],
                                capture_output=True, text=True, encoding="utf-8")
        self.assertIn(result.returncode, (0, 1), result.stderr)
        report = json.loads(result.stdout)
        return {c["rule"]: [v["text"] for v in c["violations"]] for c in report["checks"]}

    # 1. 這次登記的流程與模組有 📎 引用
    def test_unregistered_flow_not_cited_passes(self) -> None:
        doc = design(flow2_req="001-FR-002、002-FR-001")
        found = self.run_with(doc, ["| `design/cli.md` | 流程 流1 | MODIFY | design-plan | FR-001 |"],
                              ["`specs/truth/design/cli.md` § 流程 流1"])
        # 流2 改了內容卻沒登記會被第 2 項抓到;這裡只看第 1 項:流2 這次沒登記,沒被引用不擋
        self.assertEqual(found[R_CITED], [])

    def test_added_flow_not_cited_fails(self) -> None:
        doc = design(extra_flow="| 流3 | 歸零 | @旅程1 | `clearQuota` | 補充流程:歸零 | 002-FR-001 |\n")
        found = self.run_with(doc, ["| `design/cli.md` | 流程 流3 | ADD | design-plan | FR-001 |"],
                              ["`specs/truth/design/cli.md` § 流程 流1"])
        self.assertEqual(found[R_CITED], ["design/cli.md § 流程 流3"])

    def test_added_flow_cited_passes(self) -> None:
        doc = design(extra_flow="| 流3 | 歸零 | @旅程1 | `clearQuota` | 補充流程:歸零 | 002-FR-001 |\n")
        found = self.run_with(doc, ["| `design/cli.md` | 流程 流3 | ADD | design-plan | FR-001 |"],
                              ["`specs/truth/design/cli.md` § 流程 流3、模組 模1"])
        self.assertEqual(found[R_CITED], [])
        self.assertEqual(found[R_REGISTERED], [])

    def test_modified_module_not_cited_fails(self) -> None:
        found = self.run_with(design(), ["| `design/cli.md` | 模組 模1 | MODIFY | design-plan | FR-001 |"],
                              ["`specs/truth/design/cli.md` § 流程 流1"])
        self.assertEqual(found[R_CITED], ["design/cli.md § 模組 模1"])

    # 2. 增刪改逐項登記
    def test_new_pattern_and_class_unregistered_fails(self) -> None:
        doc = design(extra_pattern="| 狀態模式(候2) | 力2 | 002-FR-001 | 待驗收 | 待驗收 |\n",
                     extra_class="    class Limiter {\n        <<新增>>\n    }\n",
                     extra_record="\n### 候2 狀態模式\n\n- 需求出處:002-FR-001\n")
        found = self.run_with(doc, [ANCHOR], [])
        self.assertEqual(sorted(found[R_REGISTERED]), ["design/cli.md § 模式 候2", "design/cli.md § 類別 Limiter"])

    def test_new_pattern_and_class_registered_passes(self) -> None:
        doc = design(extra_pattern="| 狀態模式(候2) | 力2 | 002-FR-001 | 待驗收 | 待驗收 |\n",
                     extra_class="    class Limiter {\n        <<新增>>\n    }\n",
                     extra_record="\n### 候2 狀態模式\n\n- 需求出處:002-FR-001\n")
        found = self.run_with(doc, [ANCHOR, "| `design/cli.md` | 模式 候2 | ADD | design-plan | FR-001 |",
                                    "| `design/cli.md` | 類別 Limiter | ADD | design-plan | FR-001 |"], [])
        self.assertEqual(found[R_REGISTERED], [])

    def test_deleted_class_marked_unregistered_fails(self) -> None:
        doc = design().replace("<<既有>>", "<<刪除>>")
        found = self.run_with(doc, [ANCHOR], [])
        self.assertEqual(found[R_REGISTERED], ["design/cli.md § 類別 QuotaClient"])

    def test_existing_class_gains_member_unregistered_fails(self) -> None:
        doc = design().replace("<<既有>>", "<<修改>>\n        +reset()")
        found = self.run_with(doc, ["| `design/cli.md` | 模式 候1 | MODIFY | design-plan | FR-001 |"], [])
        self.assertEqual(found[R_REGISTERED], ["design/cli.md § 類別 QuotaClient"])

    def test_existing_class_gains_member_registered_passes(self) -> None:
        doc = design().replace("<<既有>>", "<<修改>>\n        +reset()")
        found = self.run_with(doc, [ANCHOR], [])
        self.assertEqual(found[R_REGISTERED], [])

    def test_class_stereotype_only_change_is_not_a_modify(self) -> None:
        doc = design().replace("<<既有>>", "<<修改>>")
        found = self.run_with(doc, ["| `design/cli.md` | 模式 候1 | MODIFY | design-plan | FR-001 |"], [])
        self.assertEqual(found[R_REGISTERED], [])

    def test_verified_columns_change_is_not_a_modify(self) -> None:
        doc = design().replace("| 001-NFR-001 | 待驗收 | 待驗收 |", "| 001-NFR-001 | 2 | FileQuota 3 個、HttpQuota 1 個 |")
        found = self.run_with(doc, [ANCHOR], [])
        self.assertEqual(found[R_REGISTERED], [])

    def test_flow_row_changed_unregistered_fails(self) -> None:
        found = self.run_with(design(flow2_req="001-FR-002、002-FR-001"), [ANCHOR], [])
        self.assertEqual(found[R_REGISTERED], ["design/cli.md § 流程 流2"])

    def test_no_design_rows_passes_without_tasks(self) -> None:
        found = self.run_with(design(flow2_req="001-FR-002、002-FR-001"),
                              ["| `techstack.md` | 一覽列「uv」 | MODIFY | technical-research | R1 |"], [], tasks=False)
        self.assertEqual(found, {R_CITED: [], R_REGISTERED: []})


class BaseRegexTest(unittest.TestCase):
    def test_same_as_check_truth_changes(self) -> None:
        pattern = re.compile(r'^BASE = re\.compile\((r".*")\)$', re.M)
        shared = pattern.search((ROOT / "shared" / "scripts" / "check_truth_changes.py").read_text(encoding="utf-8"))
        ours = pattern.search(SCRIPT.read_text(encoding="utf-8"))
        self.assertIsNotNone(shared)
        self.assertIsNotNone(ours)
        self.assertEqual(ours.group(1), shared.group(1))


if __name__ == "__main__":
    unittest.main()
