---
name: implement
description: 要依 tasks.md 開始寫程式、把拆好的任務實作出來時,用這支 Skill 確認範圍與待決問題,照 Endpoint 車道與依賴把 Feature File phase 排成時段,每個 phase 交給一個 subagent 在自己的 worktree 以 bdd 逐個 Scenario 走 Red、Green,再以此刻應綠範圍做 Refactor,逐一驗收、勾選、commit 並合併,只在寫了 Checkpoint 的 phase 或有待決問題、停下的任務、未驗證項目時停下交報告,交出完成報告前以 Acceptance Gate 重跑每個 Feature File 的 Runner、比對 Scenario 數並列出 @人工 案例,任務都做完時再核對 Truth 變更清單、跑這次的 acceptance 與比對 Scenario 數的 Truth 全部回歸,問使用者是否交付這次迭代,同意才把 spec.md 標成已交付並提交,不合併也不 push;使用者提到 implement、實作、開始寫程式、照 tasks 做、執行任務、交付、speckit implement、開發這個功能時使用。(未驗證)
---

# SOP

## Phase 1: 確認執行計畫
1. Read **開工的依據**:使用者指定的範圍,Plan 資料夾的 spec.md(含「對既有行為的變更」的 CH)、research.md、tasks.md、plan.md 的待決問題與 truth-changes.md,以及 `specs/truth/techstack.md` 和變更清單列到的 Truth Feature Files 與 dsl.md。
2. Delegate 依 `rules/腳本執行-規範.md` 執行 `uv run scripts/check_truth_changes.py --plan <Plan 資料夾的路徑> --repo <專案根目錄> --require-ch-coverage` **取得變更清單的核對結果**;若有不過 → 結束。
3. Delegate 執行 `uv run scripts/find_truth_impact.py --plan <Plan 資料夾的路徑> --repo <專案根目錄> --from-changes` **取得此刻被波及的 Feature File**:輸出存到 session 暫存區的 `impact.json`,不沿用 tasks 當時的那一份。
4. Delegate 執行 `uv run scripts/check_tasks.py --tasks <tasks.md 的路徑> --plan <Plan 資料夾的路徑> --repo <專案根目錄> --impact <session 暫存區的 impact.json>` **取得錨點、覆蓋、依賴與影響的檢查結果**;若有不過 → 結束。
5. Read Plan 資料夾裡 **analysis.md 最新一輪的判定**:沒有 analysis.md 就沒有判定;若判定是 ⛔ 不能進 `/implement` → 結束。
6. Delegate 執行 `uv run scripts/constitution_rules.py --constitution <專案根目錄>/constitution --artifact bdd/step-definition --artifact bdd/product-code` **取得套用到實作的憲法條文**:stdout 存到 session 暫存區的 `constitution.json`,整次實作只取這一次。
7. Delegate 執行 `uv run scripts/plan_scope.py --tasks <tasks.md 的路徑> --plan <Plan 資料夾的路徑> --repo <專案根目錄> --scope <範圍>` **取得範圍內的 phase、時段與待決問題**。
8. Think 依 `rules/執行計畫-規範.md` **排出執行計畫**:每個時段的 phase、由主 agent 還是哪個 Endpoint 的 subagent 做、在哪裡停下交報告。
9. Ask 依骨架 `templates/執行計畫.md` 與範例 `templates/執行計畫.example.md` **提出執行計畫與還沒決定的待決問題**,問使用者每一題怎麼決定、計畫要不要修改;若計畫要修改 → 跳至 Phase 1 Step 8。
10. Write 把使用者的決定**寫回 plan.md 的待決問題**。

## Phase 2: 做完一個時段
1. Delegate 執行 `uv run scripts/plan_scope.py --tasks <tasks.md 的路徑> --plan <Plan 資料夾的路徑> --repo <專案根目錄> --scope <範圍>` **取得這個時段的 phase 與此刻應綠範圍**:`ready` 是這個時段,`green_scope` 是每個 phase 的此刻應綠範圍,`affected` 是 🟢 要和 Runner 一起全綠的被波及檔。
2. Read **這個時段的任務依據**:每個 phase 標題的 Feature File、phase 層 ⚙ 指到的規格元素與 📎 指到的段落。
3. Delegate 執行 `uv run scripts/check_features.py --tasks <tasks.md 的路徑> --plan <Plan 資料夾的路徑> --repo <專案根目錄> --scope <這個時段的 phase,例如 Phase 4, Phase 6>` **取得要做的 Scenario 清單**:每個檔的 `scenarios`,只列這次迭代的;若這個時段只有主 agent 做的 phase → 跳至 Phase 2 Step 10。
4. Delegate 依 `rules/worktree-規範.md`、骨架 `templates/端點指示.md` 與範例 `templates/端點指示.example.md` 把這個時段 Endpoint 是 E<序號> 的每個 phase 交給一個 subagent **在各自的 worktree 平行實作**。
5. Delegate 執行 `uv run scripts/check_constitution_table.py --articles <session 暫存區的 constitution.json> --table <這個 phase 交回的對照表>` **取得憲法對照表的完整性檢查結果**:subagent 做的每個 phase 一次,只看每條條文有沒有位置或不適用的原因;若有不過 → 跳至 Phase 2 Step 4。
6. Think 依 `rules/驗收-規範.md` 在各自的 worktree **逐一驗收 phase 做完的任務**;若有任務不過 → 跳至 Phase 2 Step 4。
7. Write 在各自的 worktree **勾選驗收過的任務**。
8. Delegate 依 `rules/提交-規範.md` 轉交 git-conventional-commit 在各自的 worktree **commit 驗收過的任務**。
9. Write 把每個 worktree 的 commit **依完成順序合併回目前的分支**。
10. Write 依 `rules/實作-規範.md` 照編號一次一個**做完由主 agent 做的任務**:這個時段裡 Setup、跨端點、NFR 重構、全域測試區的任務。
11. Delegate 執行 `uv run scripts/check_constitution_table.py --articles <session 暫存區的 constitution.json> --table <主 agent 這個時段寫的對照表>` **取得主 agent 任務的對照表檢查結果**;若有不過 → 跳至 Phase 2 Step 10。
12. Think **逐一驗收主 agent 做完的任務**;若有任務不過 → 跳至 Phase 2 Step 10。
13. Write **勾選驗收過的主 agent 任務**。
14. Delegate 轉交 git-conventional-commit **commit 驗收過的主 agent 任務**。
15. Read 這個時段寫了 Checkpoint 的 phase 的 **Checkpoint 指令執行的結果**;若有和停下的任務無關的不過 → 跳至 Phase 2 Step 10。
16. Delegate 執行 `uv run scripts/check_phase.py --tasks <tasks.md 的路徑> --phase <這個時段每個 phase 的序號,一次一個> --plan <Plan 資料夾的路徑>` **取得勾選與待決問題表的檢查結果**,描述開頭標 ⏸ 的延後任務列在 `paused_tasks`、不算沒勾;若有沒勾、也沒停下的任務,或待決問題表有格式不符的列 → 跳至 Phase 2 Step 1。
17. Think 照執行計畫 **判斷要不要停下交 Checkpoint 報告**:這個時段有寫了 Checkpoint 的 phase,或有新登記的待決問題、停下的任務、未驗證的項目才停;若只要往下做而範圍內還有下一個時段 → 跳至 Phase 2 Step 1;若只要往下做而範圍已做完 → 跳至 Phase 3 Step 1。
18. Ask 依骨架 `templates/Checkpoint報告.md` 與範例 `templates/Checkpoint報告.example.md` **提出 Checkpoint 報告**,問使用者要手動確認的項目過了沒有、這次登記的待決問題怎麼決定、可不可以往下做。
19. Write 把使用者的決定**寫回 plan.md 的待決問題**。
20. Delegate 轉交 git-conventional-commit **commit 寫回決定的 plan.md**;若這次的決定要補新行為 → 結束;若有停下的任務、手動確認沒過或範圍內還有下一個時段 → 跳至 Phase 2 Step 1。

## Phase 3: 取得交付前的檢查結果
1. Delegate 執行 `uv run scripts/check_features.py --tasks <tasks.md 的路徑> --plan <Plan 資料夾的路徑> --repo <專案根目錄> --scope <範圍>` **重跑 Runner 比對每個檔的 Scenario 數**;若有沒對上的 Feature File → 跳至 Phase 2 Step 1。
2. Think **對過範圍內每條 SC 的量測結果**:有數字的寫出數字,量不到的與只能人工量的標未驗證。
3. Delegate 執行 `uv run scripts/deliver_plan.py --plan <Plan 資料夾的路徑> --check` **取得交付的前置條件**:spec.md 的狀態還不是已交付、tasks.md 沒有沒勾也沒延後的任務;若有前置條件不過 → 跳至 Phase 4 Step 4。
4. Delegate 執行 `uv run scripts/check_truth_changes.py --plan <Plan 資料夾的路徑> --repo <專案根目錄> --require-ch-coverage` **核對變更清單與實際改到的 Truth**;若有不過 → 跳至 Phase 2 Step 1。
5. Delegate 執行 `uv run scripts/check_features.py --tasks <tasks.md 的路徑> --plan <Plan 資料夾的路徑> --repo <專案根目錄> --scope 跨端點` **重跑這次 Plan 的 acceptance**;若有沒對上的 Feature File → 跳至 Phase 2 Step 1。
6. Delegate 執行 `uv run scripts/check_regression.py --tasks <tasks.md 的路徑> --repo <專案根目錄>` **取得 Truth 全部回歸的結果**:〈端點〉表每個 Endpoint 的回歸指令,通過數要等於那個端點資料夾的 Scenario 數;若有不過的端點 → 跳至 Phase 2 Step 1。

## Phase 4: 交付並交出完成報告
1. Ask 依 `rules/交付-規範.md`、骨架 `templates/交付確認.md` 與範例 `templates/交付確認.example.md` **問使用者是否交付這次迭代**;若使用者不交付 → 跳至 Phase 4 Step 4。
2. Delegate 執行 `uv run scripts/deliver_plan.py --plan <Plan 資料夾的路徑>` **把 spec.md 的狀態改成已交付**。
3. Delegate 轉交 git-conventional-commit **commit 交付這次迭代的變更**。
4. Report 依骨架 `templates/完成報告.md` 與範例 `templates/完成報告.example.md` **交出完成報告**,`## 未驗證` 照貼 `check_features.py` 的 `manual_lines`。

<details open>
<summary>🗺️ 流程視覺圖 (點擊展開/收合)</summary>

```mermaid
flowchart TD
    subgraph P1["Phase 1: 確認執行計畫"]
        P1S1["1. Read：開工的依據"]
        P1S2["2. Delegate：取得變更清單的核對結果"]
        G_P1S2_1{"有不過？"}
        P1S3["3. Delegate：取得此刻<br/>被波及的 Feature File"]
        P1S4["4. Delegate：取得錨點、覆<br/>蓋、依賴與影響的檢查結果"]
        G_P1S4_1{"有不過？"}
        P1S5["5. Read：analysis.md 最新一輪的判定"]
        G_P1S5_1{"判定是 ⛔ 不能進<br/>/implement？"}
        P1S6["6. Delegate：取得套<br/>用到實作的憲法條文"]
        P1S7["7. Delegate：取得範圍內<br/>的 phase、時段與待決問題"]
        P1S8["8. Think：排出執行計畫"]
        P1S9["9. Ask：提出執行計畫<br/>與還沒決定的待決問題"]
        G_P1S9_1{"計畫要修改？"}
        P1S10["10. Write：寫回 plan.md 的待決問題"]
    end
    subgraph P2["Phase 2: 做完一個時段"]
        P2S1["1. Delegate：取得這個時段<br/>的 phase 與此刻應綠範圍"]
        P2S2["2. Read：這個時段的任務依據"]
        P2S3["3. Delegate：取得要<br/>做的 Scenario 清單"]
        G_P2S3_1{"這個時段只有主<br/>agent 做的 phase？"}
        P2S4["4. Delegate：在各自<br/>的 worktree 平行實作"]
        P2S5["5. Delegate：取得憲法<br/>對照表的完整性檢查結果"]
        G_P2S5_1{"有不過？"}
        P2S6["6. Think：逐一驗收 phase 做完的任務"]
        G_P2S6_1{"有任務不過？"}
        P2S7["7. Write：勾選驗收過的任務"]
        P2S8["8. Delegate：commit 驗收過的任務"]
        P2S9["9. Write：依完成順序合併回目前的分支"]
        P2S10["10. Write：做完由主 agent 做的任務"]
        P2S11["11. Delegate：取得主 agent<br/>任務的對照表檢查結果"]
        G_P2S11_1{"有不過？"}
        P2S12["12. Think：逐一驗收<br/>主 agent 做完的任務"]
        G_P2S12_1{"有任務不過？"}
        P2S13["13. Write：勾選驗收過的主 agent 任務"]
        P2S14["14. Delegate：commit<br/>驗收過的主 agent 任務"]
        P2S15["15. Read：Checkpoint 指令執行的結果"]
        G_P2S15_1{"有和停下的任務<br/>無關的不過？"}
        P2S16["16. Delegate：取得勾選<br/>與待決問題表的檢查結果"]
        G_P2S16_1{"有沒勾、也沒停下的<br/>任務,或待決問題表<br/>有格式不符的列？"}
        P2S17["17. Think：判斷要不要<br/>停下交 Checkpoint 報告"]
        G_P2S17_1{"只要往下做而範圍內<br/>還有下一個時段？"}
        G_P2S17_2{"只要往下做而範圍已做完？"}
        P2S18["18. Ask：提出 Checkpoint 報告"]
        P2S19["19. Write：寫回 plan.md 的待決問題"]
        P2S20["20. Delegate：commit<br/>寫回決定的 plan.md"]
        G_P2S20_1{"這次的決定要補新行為？"}
        G_P2S20_2{"有停下的任務、手動<br/>確認沒過或範圍內還<br/>有下一個時段？"}
    end
    subgraph P3["Phase 3: 取得交付前的檢查結果"]
        P3S1["1. Delegate：重跑 Runner<br/>比對每個檔的 Scenario 數"]
        G_P3S1_1{"有沒對上的<br/>Feature File？"}
        P3S2["2. Think：對過範圍內<br/>每條 SC 的量測結果"]
        P3S3["3. Delegate：取得交付的前置條件"]
        G_P3S3_1{"有前置條件不過？"}
        P3S4["4. Delegate：核對變更<br/>清單與實際改到的 Truth"]
        G_P3S4_1{"有不過？"}
        P3S5["5. Delegate：重跑這次<br/>Plan 的 acceptance"]
        G_P3S5_1{"有沒對上的<br/>Feature File？"}
        P3S6["6. Delegate：取得<br/>Truth 全部回歸的結果"]
        G_P3S6_1{"有不過的端點？"}
    end
    subgraph P4["Phase 4: 交付並交出完成報告"]
        P4S1["1. Ask：問使用者是否交付這次迭代"]
        G_P4S1_1{"使用者不交付？"}
        P4S2["2. Delegate：把 spec.md<br/>的狀態改成已交付"]
        P4S3["3. Delegate：commit<br/>交付這次迭代的變更"]
        P4S4["4. Report：交出完成報告"]
    end
    End["結束"]
    P1S1 --> P1S2
    P1S2 --> G_P1S2_1
    G_P1S2_1 -->|是| End
    G_P1S2_1 -->|否| P1S3
    P1S3 --> P1S4
    P1S4 --> G_P1S4_1
    G_P1S4_1 -->|是| End
    G_P1S4_1 -->|否| P1S5
    P1S5 --> G_P1S5_1
    G_P1S5_1 -->|是| End
    G_P1S5_1 -->|否| P1S6
    P1S6 --> P1S7
    P1S7 --> P1S8
    P1S8 --> P1S9
    P1S9 --> G_P1S9_1
    G_P1S9_1 -->|是| P1S8
    G_P1S9_1 -->|否| P1S10
    P1S10 --> P2S1
    P2S1 --> P2S2
    P2S2 --> P2S3
    P2S3 --> G_P2S3_1
    G_P2S3_1 -->|是| P2S10
    G_P2S3_1 -->|否| P2S4
    P2S4 --> P2S5
    P2S5 --> G_P2S5_1
    G_P2S5_1 -->|是| P2S4
    G_P2S5_1 -->|否| P2S6
    P2S6 --> G_P2S6_1
    G_P2S6_1 -->|是| P2S4
    G_P2S6_1 -->|否| P2S7
    P2S7 --> P2S8
    P2S8 --> P2S9
    P2S9 --> P2S10
    P2S10 --> P2S11
    P2S11 --> G_P2S11_1
    G_P2S11_1 -->|是| P2S10
    G_P2S11_1 -->|否| P2S12
    P2S12 --> G_P2S12_1
    G_P2S12_1 -->|是| P2S10
    G_P2S12_1 -->|否| P2S13
    P2S13 --> P2S14
    P2S14 --> P2S15
    P2S15 --> G_P2S15_1
    G_P2S15_1 -->|是| P2S10
    G_P2S15_1 -->|否| P2S16
    P2S16 --> G_P2S16_1
    G_P2S16_1 -->|是| P2S1
    G_P2S16_1 -->|否| P2S17
    P2S17 --> G_P2S17_1
    G_P2S17_1 -->|是| P2S1
    G_P2S17_1 -->|否| G_P2S17_2
    G_P2S17_2 -->|是| P3S1
    G_P2S17_2 -->|否| P2S18
    P2S18 --> P2S19
    P2S19 --> P2S20
    P2S20 --> G_P2S20_1
    G_P2S20_1 -->|是| End
    G_P2S20_1 -->|否| G_P2S20_2
    G_P2S20_2 -->|是| P2S1
    G_P2S20_2 -->|否| P3S1
    P3S1 --> G_P3S1_1
    G_P3S1_1 -->|是| P2S1
    G_P3S1_1 -->|否| P3S2
    P3S2 --> P3S3
    P3S3 --> G_P3S3_1
    G_P3S3_1 -->|是| P4S4
    G_P3S3_1 -->|否| P3S4
    P3S4 --> G_P3S4_1
    G_P3S4_1 -->|是| P2S1
    G_P3S4_1 -->|否| P3S5
    P3S5 --> G_P3S5_1
    G_P3S5_1 -->|是| P2S1
    G_P3S5_1 -->|否| P3S6
    P3S6 --> G_P3S6_1
    G_P3S6_1 -->|是| P2S1
    G_P3S6_1 -->|否| P4S1
    P4S1 --> G_P4S1_1
    G_P4S1_1 -->|是| P4S4
    G_P4S1_1 -->|否| P4S2
    P4S2 --> P4S3
    P4S3 --> P4S4
    P4S4 --> End
```

```mermaid
sequenceDiagram
    actor User
    participant Main as implement
    participant Sub_1 as git-conventional-commit 在各自的 worktree commit 驗收過的任務
    participant Sub_2 as git-conventional-commit commit 驗收過的主 agent 任務
    participant Sub_3 as git-conventional-commit commit 寫回決定的 plan.md
    participant Sub_4 as git-conventional-commit commit 交付這次迭代的變更
    Note over User,Sub_4: Phase 1: 確認執行計畫
    Main->>User: 9. Ask：提出執行計畫與還沒決定的待決問題
    User-->>Main: 回覆確認
    Note over User,Sub_4: Phase 2: 做完一個時段
    Main->>Sub_1: 8. Delegate：commit 驗收過的任務
    Sub_1-->>Main: 完成並交回產出
    Main->>Sub_2: 14. Delegate：commit 驗收過的主 agent 任務
    Sub_2-->>Main: 完成並交回產出
    Main->>User: 18. Ask：提出 Checkpoint 報告
    User-->>Main: 回覆確認
    Main->>Sub_3: 20. Delegate：commit 寫回決定的 plan.md
    Sub_3-->>Main: 完成並交回產出
    Note over User,Sub_4: Phase 4: 交付並交出完成報告
    Main->>User: 1. Ask：問使用者是否交付這次迭代
    User-->>Main: 回覆確認
    Main->>Sub_4: 3. Delegate：commit 交付這次迭代的變更
    Sub_4-->>Main: 完成並交回產出
    Main->>User: 4. Report：交出完成報告
```
</details>
