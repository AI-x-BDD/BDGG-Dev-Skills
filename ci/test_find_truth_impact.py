"""shared/scripts/find_truth_impact.py:改一個 Truth 元素會影響到哪些既有 Rule,並標出 CH 範圍內或超出。

fixture 是暫存目錄裡的小 git repo,dsl.md 與 Feature File 擷取、縮短自 ch5-1a2b 的 specs/truth/features/backend/。
分支起點之後在工作目錄刪掉一條 Rule(CH-002 DELETE)、新增一條 Rule(ADD,沒有 CH)。
涵蓋:共用定義 MODIFY 命中不在 CH 的既有 Rule → 超出;命中 CH 的目標 → CH 範圍內;新的 Rule → CH 範圍內;
多走一層定義 → 可能波及(不算進 out_of_scope);來源是契約、techstack 的命中一律可能波及;ADD 的元素不追蹤;
句型元素可帶 Given/When/Then 前綴、契約元素可帶反引號;summary 的 by_file 與 possible_files;
反方向 depends_on:MODIFY、DELETE 的 Rule 依賴的句型、列舉值、共用定義、情境結束檢查(DELETE 與改名的 MODIFY 從分支起點讀回);
DELETE Rule → shared_sentences 以句型列出其他使用的 Rule(被刪的 Rule 從分支起點讀回,不放進 hits);列舉值直接搜步驟;契約元素走介面來源;
情境結束檢查略過單元情境;--from-changes;找不到的元素回 unresolved;參數與檔案錯誤 exit 2;
清單內的檔裡沒登記的 Rule 進 by_file(listed);dsl.md 已經刪掉的定義從分支起點讀回(removed_definitions);
MODIFY 的 Rule 留下的孤兒句型(orphan_sentences);追不到的元素列在 unresolved_items;
列舉值只經由句型語意命中的 Example 是可能波及(照樣在 hits),步驟或表格裡真的有這個值的才是定義改變。
用法:python3 -m unittest ci.test_find_truth_impact(只用標準函式庫與 git)
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

# FIND_TRUTH_IMPACT 環境變數可以指到別的版本,拿改壞的腳本當對照組
SCRIPT = Path(os.environ.get("FIND_TRUTH_IMPACT", Path(__file__).resolve().parent.parent / "shared" / "scripts" / "find_truth_impact.py"))

DSL = """# 後端 DSL

## 介面來源

| 介面項目 | 來源 | 依據 |
|---|---|---|
| `chat` 訊息(`{ t: "chat", text }`)、`chatted` 訊息(`{ t: "chatted", by, text }`) | 正式 | `specs/truth/contracts/game.asyncapi.yaml` 的 `receiveChat`、`sendChatted` |
| 子行程黑箱測試(`PORT=0`、`GUESS_DEBUG=1`)與 behave | 正式 | `specs/truth/techstack.md` 的測試列(behave) |
| 錯誤碼與拒絕時的 `message` 文字 | 正式 | `specs/truth/contracts/game.asyncapi.yaml` 各 `receive*` 的 `x-error-codes` 與 `Error` schema |

## 共用定義

| 詞 | 意思 |
|---|---|
| 伺服器 | 每個情境開始前以子行程啟動一個新的伺服器(`PORT=0`、`GUESS_DEBUG=1`) |
| 聊天訊息 | 玩家送出 `{ t: "chat", text: 展開後的內容 }`;伺服器廣播 `{ t: "chatted", by, text }` 給房內每一位玩家 |
| 前一個動作 | 一句 Then 的前一個動作,是排在它前面、離它最近的那個 When 的動作紀錄 |
| 引起的動作 | 一則訊息是哪個動作造成的;聊天訊息是最後一個回應為 chatted 的傳訊息 |

## 情境結束檢查

每個情境(單元情境除外)最後一律執行,任一項不過即情境失敗。

| # | 檢查 | 做法 |
|---|---|---|
| E3 | 連線存活 | 所有連線的 `readyState` 仍是 `OPEN` |

## 列舉值

| 參數 | 值 | 完整訊息(① 用) | 狀態檢查(② 用,對「引起的動作」的動作後快照) |
|---|---|---|---|
| 原因 | 不在房間裡 | `code` 為 `NOT_IN_ROOM` | — |
| 原因 | 挑戰者還沒加入 | `code` 為 `CHALLENGER_NOT_JOINED` | — |

## Given 句型

| 句型 | Gherkin 參數 | Data Table | 預設參數 | 測試撰寫語意 | 用到它的案例 |
|---|---|---|---|---|---|
| `房號 "{房號}" 的房間裡有:` | • `房號`:字串 | • `玩家`(必填) | 無 | 依序建立連線並進房 | 002-US1-BE-01、002-US1-BE-02、002-US1-BE-03 |
| `"{玩家}" 已傳訊息 "{內容}"` | • `內容`:字串,聊天訊息的文字 | 不支援 | 無 | 送出並等到 `chatted` | 002-US1-BE-02 |
| `"{玩家}" 已離開` | • `玩家`:字串 | 不支援 | 無 | 關閉連線 | 002-US2-BE-07 |

## When 句型

| 句型 | Gherkin 參數 | Data Table | 預設參數 | 測試撰寫語意 | 用到它的案例 |
|---|---|---|---|---|---|
| `"{玩家}" 傳訊息 "{內容}"` | • `內容`:字串,聊天訊息的文字 | 不支援 | 無 | 送 `{ t: "chat", text: 展開後的內容 }` | 002-US1-BE-01、002-US1-BE-02、002-US1-BE-03、002-US2-BE-07 |
| `系統檢查 "{答案}" 是不是合法的答案` | • `答案`:字串 | 不支援 | 無 | 不用伺服器與連線,直接呼叫 `isValidDigits(答案)` | 001-US1-BE-01 |

## Then 句型

| 句型 | Gherkin 參數 | Data Table | 預設參數 | 測試撰寫語意 | 用到它的案例 |
|---|---|---|---|---|---|
| `"{玩家們}" 收到 "{身分}" 的聊天訊息 "{內容}"` | • `玩家們`:字串 | 不支援 | 無 | ① 收到 `chatted` | 002-US1-BE-01 |
| `"{玩家們}" 依序看到下列聊天訊息,沒有其他:` | • `玩家們`:字串 | • `發話者`、`內容` | 無 | ① 依序比對 `chatted` | 002-US1-BE-02 |
| `前一個動作被拒絕,原因是 "{原因}"` | • `原因`:列舉(原因) | 不支援 | 無 | ① 回應是 `error`,`message` 是非空字串 | 002-US1-BE-03、002-US2-BE-07 |
| `結果是合法的答案` | 無 | 不支援 | 無 | ① 回傳值嚴格等於 `true`(不看引起的動作) | 001-US1-BE-01 |
"""

RULE_SEND = """  Rule: 兩位玩家都在房間時,送出的訊息必須同時送給雙方並標明發話者

    @002-US1-BE-01 @002-FR-003
    Example: 房主說你好
      Given 房號 "1234" 的房間裡有:
        | 玩家  | 身分   |
        | Alice | 房主   |
        | Bob   | 挑戰者 |
      When "Alice" 傳訊息 "你好"
      Then "Alice、Bob" 收到 "房主" 的聊天訊息 "你好"
"""
RULE_ORDER = """  Rule: 訊息必須依伺服器收到的順序排列,雙方看到的順序相同

    @002-US1-BE-02 @002-FR-003
    Example: 兩人輪流說三句
      Given 房號 "1234" 的房間裡有:
        | 玩家  | 身分   |
        | Alice | 房主   |
        | Bob   | 挑戰者 |
      And "Alice" 已傳訊息 "你好"
      When "Bob" 傳訊息 "嗨"
      Then "Alice、Bob" 依序看到下列聊天訊息,沒有其他:
        | 發話者 | 內容 |
        | 房主   | 你好 |
        | 挑戰者 | 嗨   |
"""
RULE_ALONE = """  Rule: 房間裡只有房主一人時,訊息必須被拒絕

    @002-US1-BE-03 @002-FR-001
    Example: 房主開房後還沒有人加入
      Given 房號 "1234" 的房間裡有:
        | 玩家  | 身分 |
        | Alice | 房主 |
      When "Alice" 傳訊息 "有人嗎"
      Then 前一個動作被拒絕,原因是 "挑戰者還沒加入"
"""
SEND_FEATURE = "Feature: 傳送訊息\n\n" + RULE_SEND + "\n" + RULE_ORDER + "\n" + RULE_ALONE
CLOSED_FEATURE = """Feature: 房間關閉與聊天

  Rule: 有人離開後房間關閉,留下的人傳訊息必須被拒絕

    @002-US2-BE-07 @002-FR-005
    Example: 挑戰者離開後房主還想說話
      Given 房號 "1234" 的房間裡有:
        | 玩家  | 身分   |
        | Alice | 房主   |
        | Bob   | 挑戰者 |
      And "Bob" 已離開
      When "Alice" 傳訊息 "還在嗎"
      Then 前一個動作被拒絕,原因是 "不在房間裡"
"""
NEW_RULE = """
  Rule: 對局結束後,雙方傳訊息都必須被拒絕

    @004-US1-BE-01 @004-FR-001
    Example: 結束後房主傳訊息
      Given 房號 "1234" 的房間裡有:
        | 玩家  | 身分   |
        | Alice | 房主   |
        | Bob   | 挑戰者 |
      When "Alice" 傳訊息 "再一局"
      Then 前一個動作被拒絕,原因是 "不在房間裡"
"""
UNIT_FEATURE = """# language: zh-TW
功能: 答案格式

  規則: 答案必須是 4 位不重複的數字

    @001-US1-BE-01
    場景: 合法的答案
      當 系統檢查 "0123" 是不是合法的答案
      那麼 結果是合法的答案
"""

SEND = "features/backend/傳送訊息.feature"
CLOSED = "features/backend/房間關閉與聊天.feature"
UNIT = "features/backend/答案格式.feature"
RULE_ORDER_TITLE = "訊息必須依伺服器收到的順序排列,雙方看到的順序相同"
RULE_ALONE_TITLE = "房間裡只有房主一人時,訊息必須被拒絕"
RULE_SEND_TITLE = "兩位玩家都在房間時,送出的訊息必須同時送給雙方並標明發話者"
RULE_CLOSED_TITLE = "有人離開後房間關閉,留下的人傳訊息必須被拒絕"
NEW_RULE_TITLE = "對局結束後,雙方傳訊息都必須被拒絕"

CHANGES = f"""# Truth 變更清單

| Truth 檔 | 元素 | 動作 | 登記者 | 依據 |
|---|---|---|---|---|
| `{SEND}` | Rule「{RULE_ORDER_TITLE}」 | DELETE | dsl-refine | CH-002 |
| `{SEND}` | Rule「{RULE_ALONE_TITLE}」 | MODIFY | dsl-refine | CH-001 |
| `{CLOSED}` | Rule「{NEW_RULE_TITLE}」 | ADD | dsl-refine | FR-001 |
| `features/backend/dsl.md` | 共用定義「聊天訊息」 | MODIFY | dsl-refine | FR-001 |
| `features/backend/dsl.md` | When 句型「系統檢查 "{{答案}}" 是不是合法的答案」 | MODIFY | dsl-refine | FR-001 |
| `contracts/game.asyncapi.yaml` | `operations.receiveChat` | ADD | api-plan | FR-001 |
"""


def git(cwd: Path, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(cwd), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                          capture_output=True, text=True, encoding="utf-8", check=True)
    return done.stdout.strip()


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class FindTruthImpactTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        repo = cls.repo = Path(cls.tmp.name)
        truth = repo / "specs" / "truth"
        write(truth / "features" / "backend" / "dsl.md", DSL)
        write(truth / SEND, SEND_FEATURE)
        write(truth / CLOSED, CLOSED_FEATURE)
        write(truth / UNIT, UNIT_FEATURE)
        git(repo, "init", "-q")
        git(repo, "add", ".")
        git(repo, "commit", "-q", "-m", "起點")
        base = git(repo, "rev-parse", "HEAD")
        # 分支起點之後:刪掉「順序」那條 Rule、在房間關閉的檔新增一條 Rule
        # CH-001 MODIFY 的 Rule 在工作目錄已經改了拒絕原因;depends_on 要讀改之前(分支起點)的版本
        write(truth / SEND, "Feature: 傳送訊息\n\n" + RULE_SEND + "\n" + RULE_ALONE.replace('"挑戰者還沒加入"', '"不在房間裡"'))
        write(truth / CLOSED, CLOSED_FEATURE + NEW_RULE)
        cls.plan = repo / "specs" / "plans" / "004-聊天規則"
        write(cls.plan / "spec.md", f"# 功能規格\n\n**分支起點**:`{base}`\n\n## 對既有行為的變更\n\n"
                                    f"- **CH-001**(MODIFY)`backend/傳送訊息.feature` Rule「{RULE_ALONE_TITLE}」:改成對局開始前都拒絕\n"
                                    f"- **CH-002**(DELETE)`backend/傳送訊息.feature` Rule「{RULE_ORDER_TITLE}」:不再保證順序\n\n"
                                    "- **FR-001** 範例需求\n")
        write(cls.plan / "truth-changes.md", CHANGES)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def run_script(self, *args: str, plan: Path | None = None) -> tuple[int, dict | str]:
        done = subprocess.run([sys.executable, str(SCRIPT), "--plan", str(plan or self.plan), "--repo", str(self.repo), *args],
                              capture_output=True, text=True, encoding="utf-8")
        try:
            return done.returncode, json.loads(done.stdout)
        except json.JSONDecodeError:
            return done.returncode, done.stderr

    def element(self, raw: str) -> dict:
        code, report = self.run_script("--element", raw)
        self.assertEqual(code, 0, report)
        return report["elements"][0]

    @staticmethod
    def by_rule(result: dict) -> dict:
        return {(h["feature"], h["rule"]): h for h in result["hits"]}

    def test_shared_definition_hits_rule_outside_ch(self) -> None:
        hits = self.by_rule(self.element("features/backend/dsl.md|共用定義「聊天訊息」"))
        closed = hits[(CLOSED, RULE_CLOSED_TITLE)]
        self.assertEqual(closed["scope"], "超出")
        self.assertEqual(closed["kind"], "定義改變")
        self.assertIn("002-US2-BE-07", closed["example_tags"])
        self.assertIn("聊天訊息", closed["via"])
        self.assertEqual(hits[(SEND, RULE_SEND_TITLE)]["scope"], "超出")

    def test_ch_target_is_in_scope(self) -> None:
        hit = self.by_rule(self.element("features/backend/dsl.md|共用定義「聊天訊息」"))[(SEND, RULE_ALONE_TITLE)]
        self.assertEqual(hit["scope"], "CH 範圍內")
        self.assertEqual(hit["ch"], "CH-001")

    def test_new_rule_is_in_scope(self) -> None:
        hit = self.by_rule(self.element("features/backend/dsl.md|共用定義「聊天訊息」"))[(CLOSED, NEW_RULE_TITLE)]
        self.assertEqual(hit["scope"], "CH 範圍內")
        self.assertIn("已登記", hit["scope_reason"])

    def test_unregistered_new_rule_is_in_scope_by_base(self) -> None:
        plan = self.repo / "specs" / "plans" / "005-沒有清單"
        write(plan / "spec.md", (self.plan / "spec.md").read_text(encoding="utf-8"))
        code, report = self.run_script("--element", "features/backend/dsl.md|共用定義「聊天訊息」", plan=plan)
        self.assertEqual(code, 0, report)
        hit = self.by_rule(report["elements"][0])[(CLOSED, NEW_RULE_TITLE)]
        self.assertEqual(hit["scope"], "CH 範圍內")
        self.assertIn("分支起點還不存在", hit["scope_reason"])
        self.assertTrue(report["notes"], "沒有 truth-changes.md 要在 notes 說明")

    def test_delete_rule_reports_shared_sentences(self) -> None:
        result = self.element(f"{SEND}|Rule「{RULE_ORDER_TITLE}」|DELETE")
        self.assertEqual(result["hits"], [], "共用句型不放進 hits")
        shared = {s["sentence"]: [(u["feature"], u["rule"]) for u in s["used_by"]] for s in result["shared_sentences"]}
        self.assertIn('"{玩家}" 傳訊息 "{內容}"', shared)
        self.assertIn((CLOSED, RULE_CLOSED_TITLE), shared['"{玩家}" 傳訊息 "{內容}"'])
        self.assertTrue(all((SEND, RULE_ORDER_TITLE) not in users for users in shared.values()), "被刪的 Rule 自己不算")
        self.assertEqual(shared['"{玩家們}" 依序看到下列聊天訊息,沒有其他:'], [], "只有被刪的 Rule 在用的句型,used_by 是空的")
        self.assertIn("分支起點", " ".join(result["notes"]))

    def test_delete_rule_still_in_tree_excludes_itself(self) -> None:
        # owner 寫 Truth 之前查:Rule 還在工作目錄,自己不能算成「其他 Rule 也用」
        result = self.element(f"{SEND}|Rule「{RULE_SEND_TITLE}」|DELETE")
        users = {(u["feature"], u["rule"]) for s in result["shared_sentences"] for u in s["used_by"]}
        self.assertNotIn((SEND, RULE_SEND_TITLE), users)
        self.assertIn((SEND, RULE_ALONE_TITLE), users)

    def test_hop_through_definition_is_possible(self) -> None:
        code, report = self.run_script("--element", "features/backend/dsl.md|共用定義「聊天訊息」")
        self.assertEqual(code, 0, report)
        hits = self.by_rule(report["elements"][0])
        unit = hits[(UNIT, "答案必須是 4 位不重複的數字")]
        self.assertEqual(unit["kind"], "可能波及")
        self.assertIn("〔可能波及〕共用定義「引起的動作」", unit["via"])
        self.assertEqual(unit["scope"], "超出")
        self.assertEqual(hits[(CLOSED, RULE_CLOSED_TITLE)]["kind"], "定義改變", "有直接的路就是定義改變")
        summary = report["summary"]
        self.assertEqual(summary["possible"], 1)
        self.assertEqual(summary["out_of_scope"], sum(1 for h in hits.values() if h["kind"] == "定義改變" and h["scope"] == "超出"))
        self.assertEqual(summary["definition_changed"] + summary["possible"], summary["hits"])

    def test_wildcard_basis_is_possible(self) -> None:
        code, report = self.run_script("--element", "contracts/game.asyncapi.yaml|operations.receiveJoin")
        self.assertEqual(code, 0, report)
        result = report["elements"][0]
        self.assertTrue(result["hits"])
        self.assertTrue(all(h["kind"] == "可能波及" for h in result["hits"]))
        self.assertIn("萬用字元", result["hits"][0]["via"])
        self.assertEqual(report["summary"]["out_of_scope"], 0)
        self.assertEqual(report["summary"]["possible"], len(result["hits"]))

    def test_interface_sources_are_always_possible(self) -> None:
        # 依據欄直接寫出 Error 也一樣:契約只經由 dsl.md 句型被 Feature File 看到,精準的觸發點是句型的 MODIFY
        for raw in ("contracts/game.asyncapi.yaml|components.schemas.Error", "contracts/game.asyncapi.yaml|operations.receiveChat",
                    "techstack.md|一覽列「behave」"):
            result = self.element(raw)
            self.assertTrue(result["hits"], raw)
            self.assertEqual({h["kind"] for h in result["hits"]}, {"可能波及"}, raw)

    def test_add_is_not_traced(self) -> None:
        for raw in ("features/backend/dsl.md|共用定義「聊天訊息」|ADD", "contracts/game.asyncapi.yaml|operations.receiveChat|ADD"):
            result = self.element(raw)
            self.assertEqual(result["hits"], [], raw)
            self.assertIn("新增的元素沒有既有的使用者", " ".join(result["notes"]))
        code, report = self.run_script("--from-changes")
        rows = {(r["truth_file"], r["element"]): r for r in report["elements"]}
        self.assertEqual(rows[("contracts/game.asyncapi.yaml", "`operations.receiveChat`")]["hits"], [])

    def test_sentence_prefix_and_backticks(self) -> None:
        plain = self.by_rule(self.element('features/backend/dsl.md|句型「"{玩家}" 傳訊息 "{內容}"」'))
        prefixed = self.by_rule(self.element('features/backend/dsl.md|When 句型「"{玩家}" 傳訊息 "{內容}"」'))
        self.assertTrue(plain)
        self.assertEqual(plain.keys(), prefixed.keys())
        quoted = self.element("contracts/game.asyncapi.yaml|`operations.receiveChat`")
        self.assertIsNone(quoted["unresolved"])
        self.assertEqual(self.by_rule(quoted).keys(), self.by_rule(self.element("contracts/game.asyncapi.yaml|operations.receiveChat")).keys())

    def test_summary_by_file_and_possible_files(self) -> None:
        code, report = self.run_script("--from-changes")
        self.assertEqual(code, 0, report)
        summary = report["summary"]
        # 傳送訊息、房間關閉與聊天都在清單裡:清單登記的 Rule 不進 by_file,同一個檔裡沒登記、被共用定義直接命中的既有 Rule 要進(listed 為 true);
        # 答案格式不在清單、被 When 句型 MODIFY 直接命中(listed 為 false)
        chat = {"truth_file": "features/backend/dsl.md", "element": "共用定義「聊天訊息」"}
        self.assertEqual(summary["by_file"], [
            {"feature": SEND, "source": chat, "rules": [RULE_SEND_TITLE], "scope": "超出", "listed": True},
            {"feature": CLOSED, "source": chat, "rules": [RULE_CLOSED_TITLE], "scope": "超出", "listed": True},
            {"feature": UNIT,
             "source": {"truth_file": "features/backend/dsl.md", "element": 'When 句型「系統檢查 "{答案}" 是不是合法的答案」'},
             "rules": ["答案必須是 4 位不重複的數字"], "scope": "超出", "listed": False}])
        self.assertEqual(summary["unresolved_items"], [])
        # 答案格式也經由共用定義「聊天訊息」多走一層被可能波及
        self.assertEqual(summary["possible_files"], [UNIT])


    def depends(self, raw: str) -> dict:
        return {d["name"]: d for d in self.element(raw)["depends_on"]}

    def test_depends_on_of_deleted_rule(self) -> None:
        deps = self.depends(f"{SEND}|Rule「{RULE_ORDER_TITLE}」|DELETE")
        self.assertIn('句型「"{玩家}" 傳訊息 "{內容}"」', deps)
        self.assertIn('句型「"{玩家}" 已傳訊息 "{內容}"」', deps)
        self.assertEqual(deps["共用定義「聊天訊息」"]["kind"], "共用定義")
        self.assertIn("情境結束檢查「E3」", deps)
        self.assertEqual({d["dsl"] for d in deps.values()}, {"features/backend/dsl.md"})
        self.assertNotIn("共用定義「伺服器」", deps, "句型沒提到的共用定義不算")

    def test_depends_on_enum_from_step_parameter(self) -> None:
        deps = self.depends(f"{SEND}|Rule「{RULE_ALONE_TITLE}」|MODIFY")
        self.assertEqual(deps["列舉值「原因/挑戰者還沒加入」"]["kind"], "列舉值")
        self.assertIn("參數 原因", deps["列舉值「原因/挑戰者還沒加入」"]["via"])
        self.assertNotIn("列舉值「原因/不在房間裡」", deps, "工作目錄改過的版本不算,要讀改之前的")

    def test_depends_on_renamed_rule_reads_base_by_old_title(self) -> None:
        deps = self.depends(f"{SEND}|Rule「改過的標題」(原「{RULE_ALONE_TITLE}」)|MODIFY")
        self.assertIn("列舉值「原因/挑戰者還沒加入」", deps)

    def test_depends_on_skips_unit_and_add(self) -> None:
        deps = self.depends(f"{UNIT}|Rule「答案必須是 4 位不重複的數字」|MODIFY")
        self.assertIn('句型「系統檢查 "{答案}" 是不是合法的答案」', deps)
        self.assertNotIn("情境結束檢查「E3」", deps, "單元情境不跑情境結束檢查")
        self.assertEqual(self.element(f"{CLOSED}|Rule「{NEW_RULE_TITLE}」|ADD")["depends_on"], [])
        code, report = self.run_script("--from-changes")
        self.assertEqual(report["summary"]["depends_on"], sum(len(r["depends_on"]) for r in report["elements"]))
        self.assertGreater(report["summary"]["depends_on"], 0)

    def test_modify_rule_has_no_hits(self) -> None:
        code, report = self.run_script("--from-changes")
        self.assertEqual(code, 0, report)
        rows = {(r["truth_file"], r["element"]): r for r in report["elements"]}
        self.assertEqual(rows[(SEND, f"Rule「{RULE_ALONE_TITLE}」")]["hits"], [])
        self.assertEqual(rows[(CLOSED, f"Rule「{NEW_RULE_TITLE}」")]["hits"], [])
        self.assertTrue(rows[(SEND, f"Rule「{RULE_ORDER_TITLE}」")]["shared_sentences"])
        self.assertEqual(report["summary"]["elements"], 6)
        self.assertEqual(report["summary"]["shared_sentences"], len(rows[(SEND, f"Rule「{RULE_ORDER_TITLE}」")]["shared_sentences"]))

    def test_enum_value_searches_steps(self) -> None:
        hits = self.by_rule(self.element("features/backend/dsl.md|列舉值「原因/不在房間裡」"))
        self.assertIn((CLOSED, RULE_CLOSED_TITLE), hits)
        self.assertIn('"不在房間裡"', hits[(CLOSED, RULE_CLOSED_TITLE)]["via"])
        self.assertNotIn((SEND, RULE_SEND_TITLE), hits)

    def test_contract_element_through_interface_sources(self) -> None:
        hits = self.by_rule(self.element("contracts/game.asyncapi.yaml|operations.receiveChat"))
        self.assertIn((CLOSED, RULE_CLOSED_TITLE), hits)
        self.assertIn("receiveChat", hits[(CLOSED, RULE_CLOSED_TITLE)]["via"])
        self.assertNotIn((UNIT, "答案必須是 4 位不重複的數字"), hits)

    def test_scenario_end_check_skips_unit_scenarios(self) -> None:
        hits = self.by_rule(self.element("features/backend/dsl.md|情境結束檢查「E3」"))
        self.assertIn((SEND, RULE_SEND_TITLE), hits)
        self.assertNotIn((UNIT, "答案必須是 4 位不重複的數字"), hits)

    def test_unknown_element_is_unresolved(self) -> None:
        result = self.element("features/backend/dsl.md|共用定義「不存在的詞」")
        self.assertEqual(result["hits"], [])
        self.assertIn("不存在的詞", result["unresolved"])
        result = self.element("data/schema.dbml|Table rooms.rematch_count")
        self.assertIn("rooms", result["unresolved"])

    def test_argument_and_file_errors_exit_2(self) -> None:
        self.assertEqual(self.run_script("--element", "沒有直線")[0], 2)
        self.assertEqual(self.run_script("--element", "features/backend/dsl.md|共用定義「聊天訊息」", plan=self.repo / "沒有這個 Plan")[0], 2)
        done = subprocess.run([sys.executable, str(SCRIPT), "--plan", str(self.plan), "--repo", str(self.repo)], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(done.returncode, 2, "--element 與 --from-changes 要擇一")


class RemovedAndOrphanTest(unittest.TestCase):
    """dsl.md 已經刪掉的定義改讀分支起點;MODIFY 的 Rule 留下的孤兒句型。
    分支起點之後:房間關閉的 Rule 不再用「已離開」(改成直接傳訊息),dsl.md 刪掉句型「已離開」與列舉值「原因/挑戰者還沒加入」,
    只有房主一人的 Rule 改用「不在房間裡」。"""

    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        repo = cls.repo = Path(cls.tmp.name)
        truth = repo / "specs" / "truth"
        write(truth / "features" / "backend" / "dsl.md", DSL)
        write(truth / SEND, SEND_FEATURE)
        write(truth / CLOSED, CLOSED_FEATURE)
        git(repo, "init", "-q")
        git(repo, "add", ".")
        git(repo, "commit", "-q", "-m", "起點")
        base = git(repo, "rev-parse", "HEAD")
        gone = [line for line in DSL.splitlines() if "已離開`" not in line and "| 原因 | 挑戰者還沒加入 |" not in line]
        write(truth / "features" / "backend" / "dsl.md", "\n".join(gone) + "\n")
        write(truth / SEND, SEND_FEATURE.replace('"挑戰者還沒加入"', '"不在房間裡"'))
        write(truth / CLOSED, CLOSED_FEATURE.replace('      And "Bob" 已離開\n', ""))
        cls.plan = repo / "specs" / "plans" / "005-清掉沒人用的定義"
        write(cls.plan / "spec.md", f"# 功能規格\n\n**分支起點**:`{base}`\n\n## 對既有行為的變更\n\n"
                                    f"- **CH-001**(MODIFY)`backend/房間關閉與聊天.feature` Rule「{RULE_CLOSED_TITLE}」:不必先離開\n"
                                    f"- **CH-002**(MODIFY)`backend/傳送訊息.feature` Rule「{RULE_ALONE_TITLE}」:原因改掉\n")
        write(cls.plan / "truth-changes.md", f"""# Truth 變更清單

| Truth 檔 | 元素 | 動作 | 登記者 | 依據 |
|---|---|---|---|---|
| `{CLOSED}` | Rule「{RULE_CLOSED_TITLE}」 | MODIFY | dsl-refine | CH-001 |
| `{SEND}` | Rule「{RULE_ALONE_TITLE}」 | MODIFY | dsl-refine | CH-002 |
| `features/backend/dsl.md` | Given 句型「"{{玩家}}" 已離開」 | DELETE | dsl-refine | CH-001 |
| `features/backend/dsl.md` | 列舉值「原因/挑戰者還沒加入」 | DELETE | dsl-refine | CH-002 |
| `features/backend/dsl.md` | 介面來源「錯誤碼與拒絕時的 `message` 文字」 | MODIFY | dsl-refine | CH-002 |
""")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def report(self) -> dict:
        done = subprocess.run([sys.executable, str(SCRIPT), "--plan", str(self.plan), "--repo", str(self.repo), "--from-changes"],
                              capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def test_deleted_definitions_are_read_from_base(self) -> None:
        report = self.report()
        removed = {r["element"]: r["base_users"] for r in report["summary"]["removed_definitions"]}
        self.assertEqual(removed['Given 句型「"{玩家}" 已離開」'], [{"feature": CLOSED, "rule": RULE_CLOSED_TITLE}])
        self.assertEqual(removed["列舉值「原因/挑戰者還沒加入」"], [{"feature": SEND, "rule": RULE_ALONE_TITLE}])
        by_element = {e["element"]: e for e in report["elements"]}
        self.assertIsNone(by_element['Given 句型「"{玩家}" 已離開」']["unresolved"])
        self.assertEqual(by_element["列舉值「原因/挑戰者還沒加入」"]["hits"], [], "工作目錄已經沒有步驟用到被刪掉的值")

    def test_modified_rule_leaves_orphan_sentence(self) -> None:
        summary = self.report()["summary"]
        self.assertEqual(summary["orphan_sentences"], [
            {"feature": CLOSED, "element": f"Rule「{RULE_CLOSED_TITLE}」", "sentence": '"{玩家}" 已離開'}])

    def test_untraceable_element_is_listed(self) -> None:
        summary = self.report()["summary"]
        self.assertEqual([(u["truth_file"], u["element"], u["action"]) for u in summary["unresolved_items"]],
                         [("features/backend/dsl.md", "介面來源「錯誤碼與拒絕時的 `message` 文字」", "MODIFY")])
        self.assertEqual(summary["unresolved"], 1)


class EnumThroughSemanticsTest(unittest.TestCase):
    """列舉值:句型的語意提到值,不代表用到那個句型的 Example 都用到這個值。
    「傳訊息」的語意改成提到「不在房間裡」;傳送訊息.feature 用到「傳訊息」但沒有這個值 → 可能波及(照樣在 hits);
    房間關閉與聊天.feature 的步驟有 "不在房間裡"、拒絕原因.feature 的 Examples 表格子是不在房間裡 → 定義改變。"""

    OUTLINE = "features/backend/拒絕原因.feature"
    OUTLINE_RULE = "傳訊息被拒絕時必須回報原因"

    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        repo = cls.repo = Path(cls.tmp.name)
        truth = repo / "specs" / "truth"
        dsl = DSL.replace("| 送 `{ t: \"chat\", text: 展開後的內容 }` |", "| 送 `{ t: \"chat\", text: 展開後的內容 }`;房間關閉後送出時以不在房間裡拒絕 |")
        assert dsl != DSL
        write(truth / "features" / "backend" / "dsl.md", dsl)
        write(truth / SEND, SEND_FEATURE)
        write(truth / CLOSED, CLOSED_FEATURE)
        write(truth / cls.OUTLINE, f"""Feature: 拒絕原因

  Rule: {cls.OUTLINE_RULE}

    @002-US2-BE-08
    Scenario Outline: 離開後傳訊息
      Given 房號 "1234" 的房間裡有:
        | 玩家  | 身分 |
        | Alice | 房主 |
      When "Alice" 傳訊息 "<內容>"
      Then 前一個動作被拒絕,原因是 "<原因>"

      Examples:
        | 內容 | 原因       |
        | 嗨   | 不在房間裡 |
""")
        git(repo, "init", "-q")
        git(repo, "add", ".")
        git(repo, "commit", "-q", "-m", "起點")
        base = git(repo, "rev-parse", "HEAD")
        cls.plan = repo / "specs" / "plans" / "006-改拒絕原因"
        write(cls.plan / "spec.md", f"# 功能規格\n\n**分支起點**:`{base}`\n\n- **FR-001** 範例需求\n")
        write(cls.plan / "truth-changes.md", """# Truth 變更清單

| Truth 檔 | 元素 | 動作 | 登記者 | 依據 |
|---|---|---|---|---|
| `features/backend/dsl.md` | 列舉值「原因/不在房間裡」 | MODIFY | dsl-refine | FR-001 |
""")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def report(self) -> dict:
        done = subprocess.run([sys.executable, str(SCRIPT), "--plan", str(self.plan), "--repo", str(self.repo), "--from-changes"],
                              capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def test_semantics_only_is_possible_but_kept_in_hits(self) -> None:
        report = self.report()
        hits = {(h["feature"], h["rule"]): h for h in report["elements"][0]["hits"]}
        for title in (RULE_SEND_TITLE, RULE_ORDER_TITLE, RULE_ALONE_TITLE):
            self.assertIn((SEND, title), hits, "只經由句型語意命中的照樣留在 hits")
            self.assertEqual(hits[(SEND, title)]["kind"], "可能波及", title)
        self.assertEqual(hits[(CLOSED, RULE_CLOSED_TITLE)]["kind"], "定義改變", "步驟裡有 \"不在房間裡\"")
        self.assertEqual(hits[(self.OUTLINE, self.OUTLINE_RULE)]["kind"], "定義改變", "Examples 表的格子是不在房間裡")

    def test_summary_counts_only_value_users_as_definition_changed(self) -> None:
        summary = self.report()["summary"]
        self.assertEqual(sorted(b["feature"] for b in summary["by_file"]), sorted([CLOSED, self.OUTLINE]))
        self.assertEqual(summary["possible_files"], [SEND])
        self.assertEqual(summary["definition_changed"], 2)


if __name__ == "__main__":
    unittest.main()
