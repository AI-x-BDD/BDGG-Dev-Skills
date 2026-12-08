---
name: design-plan
description: 要替業務邏輯複雜的端點設計內部結構、手上已經有 spec.md、總驗收旅程與這個端點的 API 契約,或 plan.md 指派了這一步時,用這支 Skill 從契約操作拉循序圖、初步精煉、重新判斷關卡並一次一個 Problem 套設計模式,定下模組與依賴方向,就地修改 `specs/truth/design/<端點>.md`(Mermaid 類別圖與循序圖、模式紀錄、模式對照表前三欄)、登記進 Plan 的 truth-changes.md,交出通過檢查、模式清單經使用者確認的設計文件;使用者提到端點內部設計、設計模式、design pattern、OOD、Force、模式對照表、design-plan 時使用。(未驗證)
---

# SOP

## Phase 1: 判定這個端點要不要設計
1. Read **這次要設計的端點**:plan.md 的端點盤點與波段表裡指派給這次的那一步;若 plan.md 指派了這一步 → 跳至 Phase 1 Step 3。
2. Ask 問使用者**這次要設計的端點與需求出處**。
3. Read **設計的依據**:spec.md(FR、NFR 與「對既有行為的變更」的 CH)、Plan 的 `features/acceptance/` 底下的旅程、這個端點在 `specs/truth/contracts/` 的契約檔、Plan 的 truth-changes.md,以及這個端點既有的 `specs/truth/design/<端點>.md`。
4. Delegate 依 `rules/腳本執行-規範.md` 執行 `uv run scripts/constitution_rules.py --constitution <專案根目錄>/constitution --artifact design-plan/design` **取得套用到設計文件的憲法條文**。
5. Think 依 `rules/複雜度-規範.md` **判定這個端點的業務邏輯是否複雜**;若都不符合 → 跳至 Phase 5 Step 9。

## Phase 2: 列出變化點並初步精煉
1. Think 依 `rules/循序圖-規範.md` **從入口操作拉出每個流程的樸素循序圖**,列出流程清單、要開的操作與變化點。
2. Think 依 `rules/初步精煉-規範.md` **初步精煉**:封裝、解耦與萃取,被擋下的寫 [擋] 轉關卡。

## Phase 3: 一次一個 Problem 套設計模式
1. Think 依 `rules/關卡-規範.md` **重新判斷關卡**:每個候選 Problem 的判定、新浮現與掛著的 Force,排出處理順序;若每個候選 Problem 都已解或掛著 → 跳至 Phase 4 Step 1。
2. Think 依 `rules/填空-規範.md`、骨架 `templates/關鍵句型.md` 與範例 `templates/關鍵句型.example.md` **替排第一的 Problem 填空**。
3. Think 依 `rules/分類-規範.md` **替這個 Problem 分類**。
4. Think 依 `rules/Problem-規範.md` **寫出 Problem**。
5. Think 依 `rules/角色對照-規範.md`、骨架 `templates/模式卡.md` 與範例 `templates/模式卡.example.md` **對照模式卡的角色**。
6. Think 依 `rules/ResultingContext-規範.md` **寫出 Resulting Context**;若處理順序還有排在後面的 Problem,或有新浮現的 Force → 跳至 Phase 3 Step 1。

## Phase 4: 定下模組與依賴方向
1. Think 依 `rules/架構-規範.md` **定下模組與依賴方向**:改變原因、Level、程式位置、依賴方向與模擬需求變化;若依賴方向要改結構才修得好 → 跳至 Phase 3 Step 1。

## Phase 5: 寫出設計文件並確認模式清單
1. Write 依 `rules/設計文件-規範.md`、骨架 `templates/design.md` 與範例 `templates/design.example.md` 在 `specs/truth/design/<端點>.md` **寫出設計文件**:已有這份檔時就地修改,只留現況。
2. Write 依 `rules/類別圖-規範.md` 在設計文件的 §4 **畫出每個模組的類別圖**。
3. Think 依 `rules/變更清單-規範.md` **列出這次對設計文件的每一項變更**。
4. Write 依 `rules/變更清單-共通.md` 在 Plan 的 truth-changes.md **登記每一項變更**。
5. Delegate 執行 `uv run scripts/check_design.py --design <設計文件的路徑> --spec <spec.md 的路徑> --contract <契約檔的路徑>` **取得設計文件的結構檢查結果**;若有不過 → 跳至 Phase 5 Step 1。
6. Delegate 執行 `uv run scripts/check_truth_changes.py --plan <這次 Plan 資料夾的路徑> --repo <專案根目錄>` **取得變更清單的核對結果**;若有不過 → 跳至 Phase 5 Step 3。
7. Think **逐條對照憲法的條文**:只對照這次新增與修改的元素,既有的違反列成清單;若有不過 → 跳至 Phase 5 Step 1;若 plan.md 指派了這一步 → 跳至 Phase 5 Step 9。
8. Ask 依 `rules/確認-規範.md` **提出模式對照表的前三欄**,問使用者是不是就這幾個模式;若使用者要修改 → 跳至 Phase 3 Step 1。
9. Report **交出設計文件與待決問題**:不需要設計時寫出判定理由;plan.md 指派時把模式清單寫成一題待決問題,標出它擋住的步驟;附上憲法的對照結果、既有違反清單、登記的變更,與 spec.md 沒寫、要退回 specify 或 clarify 的需求細節。

<details open>
<summary>🗺️ 流程視覺圖 (點擊展開/收合)</summary>

```mermaid
flowchart TD
    subgraph P1["Phase 1: 判定這個端點要不要設計"]
        P1S1["1. Read：這次要設計的端點"]
        G_P1S1_1{"plan.md 指派了這一步？"}
        P1S2["2. Ask：這次要設計的端點與需求出處"]
        P1S3["3. Read：設計的依據"]
        P1S4["4. Delegate：取得套用<br/>到設計文件的憲法條文"]
        P1S5["5. Think：判定這個端<br/>點的業務邏輯是否複雜"]
        G_P1S5_1{"都不符合？"}
    end
    subgraph P2["Phase 2: 列出變化點並初步精煉"]
        P2S1["1. Think：從入口操作拉<br/>出每個流程的樸素循序圖"]
        P2S2["2. Think：初步精煉"]
    end
    subgraph P3["Phase 3: 一次一個 Problem 套設計模式"]
        P3S1["1. Think：重新判斷關卡"]
        G_P3S1_1{"每個候選 Problem<br/>都已解或掛著？"}
        P3S2["2. Think：替排第一的 Problem 填空"]
        P3S3["3. Think：替這個 Problem 分類"]
        P3S4["4. Think：寫出 Problem"]
        P3S5["5. Think：對照模式卡的角色"]
        P3S6["6. Think：寫出 Resulting Context"]
        G_P3S6_1{"處理順序還有排在後<br/>面的 Problem,或有<br/>新浮現的 Force？"}
    end
    subgraph P4["Phase 4: 定下模組與依賴方向"]
        P4S1["1. Think：定下模組與依賴方向"]
        G_P4S1_1{"依賴方向要改結<br/>構才修得好？"}
    end
    subgraph P5["Phase 5: 寫出設計文件並確認模式清單"]
        P5S1["1. Write：寫出設計文件"]
        P5S2["2. Write：畫出每個模組的類別圖"]
        P5S3["3. Think：列出這次對<br/>設計文件的每一項變更"]
        P5S4["4. Write：登記每一項變更"]
        P5S5["5. Delegate：取得設<br/>計文件的結構檢查結果"]
        G_P5S5_1{"有不過？"}
        P5S6["6. Delegate：取得變更清單的核對結果"]
        G_P5S6_1{"有不過？"}
        P5S7["7. Think：逐條對照憲法的條文"]
        G_P5S7_1{"有不過？"}
        G_P5S7_2{"plan.md 指派了這一步？"}
        P5S8["8. Ask：提出模式對照表的前三欄"]
        G_P5S8_1{"使用者要修改？"}
        P5S9["9. Report：交出設計文件與待決問題"]
    end
    End["結束"]
    P1S1 --> G_P1S1_1
    G_P1S1_1 -->|是| P1S3
    G_P1S1_1 -->|否| P1S2
    P1S2 --> P1S3
    P1S3 --> P1S4
    P1S4 --> P1S5
    P1S5 --> G_P1S5_1
    G_P1S5_1 -->|是| P5S9
    G_P1S5_1 -->|否| P2S1
    P2S1 --> P2S2
    P2S2 --> P3S1
    P3S1 --> G_P3S1_1
    G_P3S1_1 -->|是| P4S1
    G_P3S1_1 -->|否| P3S2
    P3S2 --> P3S3
    P3S3 --> P3S4
    P3S4 --> P3S5
    P3S5 --> P3S6
    P3S6 --> G_P3S6_1
    G_P3S6_1 -->|是| P3S1
    G_P3S6_1 -->|否| P4S1
    P4S1 --> G_P4S1_1
    G_P4S1_1 -->|是| P3S1
    G_P4S1_1 -->|否| P5S1
    P5S1 --> P5S2
    P5S2 --> P5S3
    P5S3 --> P5S4
    P5S4 --> P5S5
    P5S5 --> G_P5S5_1
    G_P5S5_1 -->|是| P5S1
    G_P5S5_1 -->|否| P5S6
    P5S6 --> G_P5S6_1
    G_P5S6_1 -->|是| P5S3
    G_P5S6_1 -->|否| P5S7
    P5S7 --> G_P5S7_1
    G_P5S7_1 -->|是| P5S1
    G_P5S7_1 -->|否| G_P5S7_2
    G_P5S7_2 -->|是| P5S9
    G_P5S7_2 -->|否| P5S8
    P5S8 --> G_P5S8_1
    G_P5S8_1 -->|是| P3S1
    G_P5S8_1 -->|否| P5S9
    P5S9 --> End
```
</details>
