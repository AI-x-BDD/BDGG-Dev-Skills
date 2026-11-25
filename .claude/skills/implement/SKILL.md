---
name: implement
description: 要依 tasks.md 開始寫程式、把拆好的任務實作出來時,用這支 Skill 確認範圍與待決問題,依 phase 由主 agent 與每個端點的 subagent 以 bdd 的 Red、Green、Refactor 逐個任務實作,逐一以 ⚙ 錨點與測試驗收、勾選並 commit,每個 Checkpoint 停下來交給使用者確認,交出完成報告前以 Acceptance Gate 檢查每個 Feature File 的案例都實作;使用者提到 implement、實作、開始寫程式、照 tasks 做、執行任務、speckit implement、開發這個功能時使用。(未驗證)
---

# SOP

## Phase 1: 確認執行計畫
1. Read **開工的依據**:使用者指定的範圍、tasks.md、`features/` 底下的 Feature Files 與 dsl.md、plan.md 的待決問題,以及 spec.md、research.md、techstack.md。
2. Delegate 依 `rules/腳本執行-規範.md` 執行 `uv run scripts/check_tasks.py --tasks <tasks.md 的路徑> --package <spec package 的路徑> --features <features 資料夾的路徑>` **取得錨點與覆蓋的檢查結果**;若有不過 → 結束。
3. Read spec package 裡 **analysis.md 最新一輪的判定**:沒有 analysis.md 就沒有判定;若判定是 ⛔ 不能進 `/implement` → 結束。
4. Delegate 執行 `uv run scripts/plan_scope.py --tasks <tasks.md 的路徑> --plan <plan.md 的路徑> --scope <範圍>` **取得範圍內的任務與待決問題**。
5. Think 依 `rules/執行計畫-規範.md` **排出執行計畫**:每個 phase 的任務順序、由主 agent 還是哪個端點的 subagent 做。
6. Ask 依骨架 `templates/執行計畫.md` 與範例 `templates/執行計畫.example.md` **提出執行計畫與還沒決定的待決問題**,問使用者每一題怎麼決定、計畫要不要修改;若計畫要修改 → 跳至 Phase 1 Step 5。
7. Write 把使用者的決定**寫回 plan.md 的待決問題**。

## Phase 2: 做完一個 phase
1. Read **這個 phase 的任務依據**:每個任務 🧪 指到的 Feature File 的 Rule 與 `@案例ID`、⚙ 指到的規格元素與 📎 指到的段落;若這個 phase 不是使用者故事 → 跳至 Phase 2 Step 7。
2. Delegate 依 `rules/worktree-規範.md`、骨架 `templates/端點指示.md` 與範例 `templates/端點指示.example.md` 把每個端點節交給 subagent **在各自的 worktree 平行實作**。
3. Think 依 `rules/驗收-規範.md` 在各自的 worktree **逐一驗收端點節做完的任務**;若有任務不過 → 跳至 Phase 2 Step 2。
4. Write 在各自的 worktree **勾選驗收過的端點節任務**。
5. Delegate 依 `rules/提交-規範.md` 轉交 git-conventional-commit 在各自的 worktree **commit 驗收過的端點節**。
6. Write 把每個 worktree 的 commit **依序合併回目前的分支**。
7. Write 依 `rules/實作-規範.md` 照編號一次一個**做完由主 agent 做的任務**:不是使用者故事的 phase 的每個任務,或使用者故事的跨端點驗收任務。
8. Think **逐一驗收主 agent 做完的任務**;若有任務不過 → 跳至 Phase 2 Step 7。
9. Write **勾選驗收過的主 agent 任務**。
10. Delegate 轉交 git-conventional-commit **commit 驗收過的主 agent 任務**。
11. Read 這個 phase 的 **Checkpoint 指令執行的結果**;若有和停下的任務無關的不過 → 跳至 Phase 2 Step 7。
12. Delegate 執行 `uv run scripts/check_phase.py --tasks <tasks.md 的路徑> --phase <phase 序號> --plan <plan.md 的路徑>` **取得勾選與待決問題表的檢查結果**,描述開頭標 ⏸ 的延後任務列在 `paused_tasks`、不算沒勾;若有沒勾、也沒停下的任務,或待決問題表有格式不符的列 → 跳至 Phase 2 Step 7。
13. Ask 依骨架 `templates/Checkpoint報告.md` 與範例 `templates/Checkpoint報告.example.md` **提出 Checkpoint 報告**,問使用者要手動確認的項目過了沒有、這個 phase 登記的待決問題怎麼決定、可不可以往下做。
14. Write 把使用者的決定**寫回 plan.md 的待決問題**。
15. Delegate 轉交 git-conventional-commit **commit 寫回決定的 plan.md**;若這次的決定要補新行為 → 結束;若有停下的任務、手動確認沒過或範圍內還有下一個 phase → 跳至 Phase 2 Step 1。

## Phase 3: 交出完成報告
1. Delegate 執行 `uv run scripts/check_features.py --tasks <tasks.md 的路徑> --features <features 資料夾的路徑> --scope <範圍>` 取得範圍內 **每個案例是否都有勾選的紅綠任務**。
2. Read 以各端點的 runner 執行範圍內全部 Feature Files,**確認每個 Scenario 都通過**;若有 @案例ID 沒有任務,或有 Scenario 失敗 → 跳至 Phase 2 Step 1。
3. Think **對過範圍內每條 SC 的量測結果**:有數字的寫出數字,量不到的標未驗證。
4. Report 依骨架 `templates/完成報告.md` 與範例 `templates/完成報告.example.md` **交出完成報告**。

<details open>
<summary>🗺️ 流程視覺圖 (點擊展開/收合)</summary>

```mermaid
flowchart TD
    subgraph P1["Phase 1: 確認執行計畫"]
        P1S1["1. Read：開工的依據"]
        P1S2["2. Delegate：取得錨<br/>點與覆蓋的檢查結果"]
        G_P1S2_1{"有不過？"}
        P1S3["3. Read：analysis.md 最新一輪的判定"]
        G_P1S3_1{"判定是 ⛔ 不能進<br/>/implement？"}
        P1S4["4. Delegate：取得範<br/>圍內的任務與待決問題"]
        P1S5["5. Think：排出執行計畫"]
        P1S6["6. Ask：提出執行計畫<br/>與還沒決定的待決問題"]
        G_P1S6_1{"計畫要修改？"}
        P1S7["7. Write：寫回 plan.md 的待決問題"]
    end
    subgraph P2["Phase 2: 做完一個 phase"]
        P2S1["1. Read：這個 phase 的任務依據"]
        G_P2S1_1{"這個 phase 不<br/>是使用者故事？"}
        P2S2["2. Delegate：在各自<br/>的 worktree 平行實作"]
        P2S3["3. Think：逐一驗收端點節做完的任務"]
        G_P2S3_1{"有任務不過？"}
        P2S4["4. Write：勾選驗收過的端點節任務"]
        P2S5["5. Delegate：commit 驗收過的端點節"]
        P2S6["6. Write：依序合併回目前的分支"]
        P2S7["7. Write：做完由主 agent 做的任務"]
        P2S8["8. Think：逐一驗收<br/>主 agent 做完的任務"]
        G_P2S8_1{"有任務不過？"}
        P2S9["9. Write：勾選驗收過的主 agent 任務"]
        P2S10["10. Delegate：commit<br/>驗收過的主 agent 任務"]
        P2S11["11. Read：Checkpoint 指令執行的結果"]
        G_P2S11_1{"有和停下的任務<br/>無關的不過？"}
        P2S12["12. Delegate：取得勾選<br/>與待決問題表的檢查結果"]
        G_P2S12_1{"有沒勾、也沒停下的<br/>任務,或待決問題表<br/>有格式不符的列？"}
        P2S13["13. Ask：提出 Checkpoint 報告"]
        P2S14["14. Write：寫回 plan.md 的待決問題"]
        P2S15["15. Delegate：commit<br/>寫回決定的 plan.md"]
        G_P2S15_1{"這次的決定要補新行為？"}
        G_P2S15_2{"有停下的任務、手動<br/>確認沒過或範圍內還<br/>有下一個 phase？"}
    end
    subgraph P3["Phase 3: 交出完成報告"]
        P3S1["1. Delegate：每個案例<br/>是否都有勾選的紅綠任務"]
        P3S2["2. Read：確認每個 Scenario 都通過"]
        G_P3S2_1{"有 @案例ID 沒有任務,<br/>或有 Scenario 失敗？"}
        P3S3["3. Think：對過範圍內<br/>每條 SC 的量測結果"]
        P3S4["4. Report：交出完成報告"]
    end
    End["結束"]
    P1S1 --> P1S2
    P1S2 --> G_P1S2_1
    G_P1S2_1 -->|是| End
    G_P1S2_1 -->|否| P1S3
    P1S3 --> G_P1S3_1
    G_P1S3_1 -->|是| End
    G_P1S3_1 -->|否| P1S4
    P1S4 --> P1S5
    P1S5 --> P1S6
    P1S6 --> G_P1S6_1
    G_P1S6_1 -->|是| P1S5
    G_P1S6_1 -->|否| P1S7
    P1S7 --> P2S1
    P2S1 --> G_P2S1_1
    G_P2S1_1 -->|是| P2S7
    G_P2S1_1 -->|否| P2S2
    P2S2 --> P2S3
    P2S3 --> G_P2S3_1
    G_P2S3_1 -->|是| P2S2
    G_P2S3_1 -->|否| P2S4
    P2S4 --> P2S5
    P2S5 --> P2S6
    P2S6 --> P2S7
    P2S7 --> P2S8
    P2S8 --> G_P2S8_1
    G_P2S8_1 -->|是| P2S7
    G_P2S8_1 -->|否| P2S9
    P2S9 --> P2S10
    P2S10 --> P2S11
    P2S11 --> G_P2S11_1
    G_P2S11_1 -->|是| P2S7
    G_P2S11_1 -->|否| P2S12
    P2S12 --> G_P2S12_1
    G_P2S12_1 -->|是| P2S7
    G_P2S12_1 -->|否| P2S13
    P2S13 --> P2S14
    P2S14 --> P2S15
    P2S15 --> G_P2S15_1
    G_P2S15_1 -->|是| End
    G_P2S15_1 -->|否| G_P2S15_2
    G_P2S15_2 -->|是| P2S1
    G_P2S15_2 -->|否| P3S1
    P3S1 --> P3S2
    P3S2 --> G_P3S2_1
    G_P3S2_1 -->|是| P2S1
    G_P3S2_1 -->|否| P3S3
    P3S3 --> P3S4
    P3S4 --> End
```

```mermaid
sequenceDiagram
    actor User
    participant Main as implement
    participant Sub_1 as git-conventional-commit 在各自的 worktree commit 驗收過的端點節
    participant Sub_2 as git-conventional-commit commit 驗收過的主 agent 任務
    participant Sub_3 as git-conventional-commit commit 寫回決定的 plan.md
    Note over User,Sub_3: Phase 1: 確認執行計畫
    Main->>User: 6. Ask：提出執行計畫與還沒決定的待決問題
    User-->>Main: 回覆確認
    Note over User,Sub_3: Phase 2: 做完一個 phase
    Main->>Sub_1: 5. Delegate：commit 驗收過的端點節
    Sub_1-->>Main: 完成並交回產出
    Main->>Sub_2: 10. Delegate：commit 驗收過的主 agent 任務
    Sub_2-->>Main: 完成並交回產出
    Main->>User: 13. Ask：提出 Checkpoint 報告
    User-->>Main: 回覆確認
    Main->>Sub_3: 15. Delegate：commit 寫回決定的 plan.md
    Sub_3-->>Main: 完成並交回產出
    Note over User,Sub_3: Phase 3: 交出完成報告
    Main->>User: 4. Report：交出完成報告
```
</details>
