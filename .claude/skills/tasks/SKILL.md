---
name: tasks
description: 跑完 dsl-refine、要依這次 Plan 對 Truth 的變更清單、各端點的 Feature Files 與 dsl.md 和系統分析的產出拆實作任務時,用這支 Skill 先核對 truth-changes.md,把清單裡每個新增或修改的 Feature File 與 Plan 的總驗收排成一個 phase,寫出 Endpoint、範圍、Story、Runner、⚙ 與 📎,固定 /bdd Red、Green、Refactor 三個任務,清單裡刪除的 Rule 排 🗑 移除任務,照 Endpoint 分車道與依賴排序,並寫出〈端點〉表與依賴矩陣、NFR 重構的判斷與 SC、NFR 的 📏 量測任務,交出通過錨點、介面覆蓋、Feature File 與 phase、影響、依賴與 NFR 檢查的 tasks.md;使用者提到 tasks、tasks.md、任務清單、拆任務、實作任務、task breakdown、speckit tasks、工作分解時使用。(未驗證)
---

# SOP

## Phase 1: 列出介面元素
1. Delegate 依 `rules/腳本執行-規範.md` 執行 `uv run scripts/check_truth_changes.py --plan <Plan 資料夾的路徑> --repo <專案根目錄> --require-ch-coverage` **取得這次對 Truth 的變更清單**(`changes`):使用者沒有指定 Plan 時,用 `specs/plans/` 底下狀態不是「已交付」、編號最大的那一個;若有不過 → 跳至 Phase 3 Step 4。
2. Read **任務的依據**:spec.md(含「對既有行為的變更」的 CH)、research.md、plan.md、`specs/truth/techstack.md`,`changes` 列到的每一個 Truth 檔(契約、資料、Feature File 與所屬端點的 dsl.md),以及 Plan 的 `ui/` 原型、`features/acceptance/` 的 Feature Files、這次範圍的 Endpoint 在 `specs/truth/design/` 的設計文件;若 `changes` 沒有任何 Feature File、Plan 也沒有 acceptance → 結束。
3. Delegate 執行 `uv run scripts/list_elements.py --plan <Plan 資料夾的路徑> --repo <專案根目錄>` **取得必須覆蓋的介面元素**與這次範圍的 Feature File。
4. Delegate 執行 `uv run scripts/constitution_rules.py --constitution <專案根目錄>/constitution --artifact tasks/tasks` **取得套用到 tasks.md 的憲法條文**。

## Phase 2: 寫出 tasks.md
1. Read **各端點 runner 的設定**:回歸指向 Truth 的 `backend/behave.ini` 的 paths 與 `frontend/playwright.config.ts` 的 features、acceptance 專用的設定(例如 `frontend/playwright.acceptance.config.ts`),以及 techstack.md 或 `uv run behave --version` 的 behave 版本。
2. Read **這次會改到的既有程式與測試**:plan.md Source Code 樹列出要改或移除的既有檔,`changes` 裡 MODIFY、DELETE 的 Rule 與 dsl.md 被改的定義用到的句型在既有 Step Definition 裡的每一處,被改掉或移除的符號在既有程式裡的每一個呼叫端,以及新增的列舉值、狀態或類型的既有同類值在既有程式裡的每一處。
3. Delegate 執行 `uv run scripts/find_truth_impact.py --plan <Plan 資料夾的路徑> --repo <專案根目錄> --from-changes` **取得被波及的 Feature File**:輸出存到 session 暫存區的 `impact.json`,`summary` 另有這次新增的句型(`new_sentences`)、孤兒句型(`orphan_sentences`)、dsl.md 已經刪掉的定義(`removed_definitions`)與追不到的元素(`unresolved_items`)。
4. Think 依 `rules/任務-規範.md` **把變更清單排成 phase 與任務**:清單裡每個 Feature File 與 Plan 的每個 acceptance 檔一個 phase、已交付 Plan 還留在 runner 設定裡的 acceptance 在 Setup 退役、消費端 phase 對提供端的每個檔在依賴矩陣填依賴或不依賴、照 Endpoint 與依賴排序、固定 🔴🟢🔵 三個任務,`new_sentences` 的每個新句型寫進車道裡第一個用到它的 phase 的 🔴,DELETE、孤兒句型與 dsl.md 已經刪掉的定義排 🗑 移除,`impact.json` 的 `by_file` 逐檔分類(跟著改實作排進 phase、其中實作改回舊行為也不會紅的標成相容擴充、意思會變登記待決問題、不受影響寫出理由、扣掉 @人工 沒有 Scenario 可跑的寫人工驗證,可能波及只寫摘要,追不到的元素逐項寫出判讀),NFR 逐條判斷有沒有缺口,能自動量的 SC、NFR 各一個 📏。
5. Write 依 `rules/憲法-規範.md`、骨架 `templates/tasks.md` 與範例 `templates/tasks.example.md` 在 Plan 資料夾**寫出 tasks.md**。
6. Write 在 plan.md 的待決問題**登記排任務時先採用的做法**:「提出的步驟」欄寫 `tasks`、「擋住」欄寫「—」、「決定」欄寫「待決」,每一題附上可選的做法並標出先採用的那一種;被波及而意思會變的檔另外各登記一題,「擋住」欄寫那個 phase。
7. Delegate 執行 `uv run scripts/check_tasks.py --tasks <tasks.md 的路徑> --plan <Plan 資料夾的路徑> --repo <專案根目錄> --impact <session 暫存區的 impact.json>` **取得檢查結果**(錨點、介面覆蓋、Feature File 與 phase、範圍與移除任務、〈端點〉表、依賴矩陣、新句型、NFR 判斷表與量測、量測護欄、已交付的 acceptance、影響);若 `specs/truth/techstack.md` 沒有量測護欄 → 跳至 Phase 3 Step 4;若有不過 → 跳至 Phase 2 Step 5。
8. Read 以 dry-run 執行每個 Runner(behave 加 `--dry-run`、playwright 加 `--list`)**取得每個 Runner 跑得到的 Scenario 數**:Runner 跑的是整個檔,和 `check_tasks.py` 輸出 `feature_files` 的 pickles 扣掉 manual 比;若數目不同 → 跳至 Phase 2 Step 5。
9. Think **逐條對照憲法的條文**;若有不過 → 跳至 Phase 2 Step 5。

## Phase 3: 確認任務清單
1. Delegate 執行 `uv run scripts/estimate_tasks.py --tasks <tasks.md 的路徑> --plan <Plan 資料夾的路徑> --repo <專案根目錄> [--previous-report <前一次迭代的完成報告路徑> | --unit-minutes <每個 Scenario 的分鐘數>] [--endpoint-test-minutes <Endpoint>=<分鐘>]… [--full-test-minutes <〈端點〉表全部跑一次的分鐘數>] [--elapsed-minutes <這次迭代已用的規劃分鐘數>]` **取得估計工時與關鍵路徑**(每個 phase 只算這次範圍的 Scenario,依故事與 Endpoint 加總;第一次迭代沒有前一次的完成報告時改給 `--unit-minutes`,提出估時時註明單價是假設的;spec.md 的時間預算是含規劃的整次迭代,腳本以「已用 + 關鍵路徑」比較預算)。
2. Ask **提出任務清單、估計工時與待決問題**(待決問題只列新登記的),問使用者每一題怎麼決定、任務要不要修改;已用規劃加關鍵路徑超過 spec.md 的時間預算時,問要砍或延後哪些故事。
3. Write 依 `rules/決定-規範.md` 把使用者的決定**寫回 plan.md 與 tasks.md**(延後的故事,只在 Story 全部是延後故事的 phase 的任務標 ⏸ 延後,跨故事的 phase 照做並註明);若決定和 spec.md、規格檔或先前的決定矛盾 → 跳至 Phase 3 Step 2;若改動了任務 → 跳至 Phase 2 Step 7。
4. Report **交出 tasks.md**,附上憲法的對照結果:路徑、每個 Endpoint 的 phase 數與任務數、可平行的車道與依賴,以及下一步跑 `/analyze`;變更清單的檢查沒過時,改交出沒過的項目與要退回的 Skill(登記那一列的 Truth owner,缺 CH 時是 `/specify`);techstack.md 沒有量測護欄時,改交出要回 `/technical-research` 補這一段。

<details open>
<summary>🗺️ 流程視覺圖 (點擊展開/收合)</summary>

```mermaid
flowchart TD
    subgraph P1["Phase 1: 列出介面元素"]
        P1S1["1. Delegate：取得這次<br/>對 Truth 的變更清單"]
        G_P1S1_1{"有不過？"}
        P1S2["2. Read：任務的依據"]
        G_P1S2_1{"changes 沒有任何<br/>Feature File、Plan<br/>也沒有 acceptance？"}
        P1S3["3. Delegate：取得必須覆蓋的介面元素"]
        P1S4["4. Delegate：取得套用<br/>到 tasks.md 的憲法條文"]
    end
    subgraph P2["Phase 2: 寫出 tasks.md"]
        P2S1["1. Read：各端點 runner 的設定"]
        P2S2["2. Read：這次會改到的既有程式與測試"]
        P2S3["3. Delegate：取得被<br/>波及的 Feature File"]
        P2S4["4. Think：把變更清<br/>單排成 phase 與任務"]
        P2S5["5. Write：寫出 tasks.md"]
        P2S6["6. Write：登記排任務時先採用的做法"]
        P2S7["7. Delegate：取得檢查結果"]
        G_P2S7_1{"specs/truth/techstack.md<br/>沒有量測護欄？"}
        G_P2S7_2{"有不過？"}
        P2S8["8. Read：取得每個 Runner<br/>跑得到的 Scenario 數"]
        G_P2S8_1{"數目不同？"}
        P2S9["9. Think：逐條對照憲法的條文"]
        G_P2S9_1{"有不過？"}
    end
    subgraph P3["Phase 3: 確認任務清單"]
        P3S1["1. Delegate：取得估計工時與關鍵路徑"]
        P3S2["2. Ask：提出任務清單、<br/>估計工時與待決問題"]
        P3S3["3. Write：寫回 plan.md 與 tasks.md"]
        G_P3S3_1{"決定和 spec.md、規格<br/>檔或先前的決定矛盾？"}
        G_P3S3_2{"改動了任務？"}
        P3S4["4. Report：交出 tasks.md"]
    end
    End["結束"]
    P1S1 --> G_P1S1_1
    G_P1S1_1 -->|是| P3S4
    G_P1S1_1 -->|否| P1S2
    P1S2 --> G_P1S2_1
    G_P1S2_1 -->|是| End
    G_P1S2_1 -->|否| P1S3
    P1S3 --> P1S4
    P1S4 --> P2S1
    P2S1 --> P2S2
    P2S2 --> P2S3
    P2S3 --> P2S4
    P2S4 --> P2S5
    P2S5 --> P2S6
    P2S6 --> P2S7
    P2S7 --> G_P2S7_1
    G_P2S7_1 -->|是| P3S4
    G_P2S7_1 -->|否| G_P2S7_2
    G_P2S7_2 -->|是| P2S5
    G_P2S7_2 -->|否| P2S8
    P2S8 --> G_P2S8_1
    G_P2S8_1 -->|是| P2S5
    G_P2S8_1 -->|否| P2S9
    P2S9 --> G_P2S9_1
    G_P2S9_1 -->|是| P2S5
    G_P2S9_1 -->|否| P3S1
    P3S1 --> P3S2
    P3S2 --> P3S3
    P3S3 --> G_P3S3_1
    G_P3S3_1 -->|是| P3S2
    G_P3S3_1 -->|否| G_P3S3_2
    G_P3S3_2 -->|是| P2S7
    G_P3S3_2 -->|否| P3S4
    P3S4 --> End
```
</details>
