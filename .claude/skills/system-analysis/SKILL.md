---
name: system-analysis
description: 要依功能規格與技術研究規劃並執行系統分析時,用這支 Skill 對照 Truth 盤點涉及的技術端點(前端、後端、資料庫、第三方、硬體、手機、雲端)與各自對外的介面、標出新增或修改既有,排成可以平行分析的 wave,標出業務邏輯複雜的端點,替每一步指派 ui-plan、data-plan、api-plan、deploy-plan 或 design-plan(業務邏輯複雜的端點),再一波一波交給 sub agent 執行,交出 plan.md、原型與就地改進 `specs/truth/` 的各介面規格檔;使用者提到系統分析、system analysis、分析規劃、端點盤點、介面分析、業務邏輯複雜、內部設計、wave、波段、平行分析、plan.md 時使用。(未驗證)
---

# SOP

## Phase 1: 盤點端點
1. Read **規劃的依據**:這次 Plan(使用者指定的 Plan 資料夾;沒指定時用 `specs/plans/` 底下狀態不是「已交付」、編號最大的那一個)的 spec.md(含「對既有行為的變更」的 CH)、research.md 與 truth-changes.md,以及 `specs/truth/techstack.md` 和 `specs/truth/contracts/`、`specs/truth/data/`、`specs/truth/design/`、`specs/truth/features/` 既有的檔;若 spec.md 所在的資料夾已有 plan.md,而且使用者帶來新的決定 → 跳至 Phase 3 Step 6;若已有 plan.md、沒有新的決定,而且每一步都是「無合適的 planner」 → 跳至 Phase 3 Step 10;若已有 plan.md、沒有新的決定 → 跳至 Phase 3 Step 1。
2. Delegate 依 `rules/腳本執行-規範.md` 執行 `uv run scripts/constitution_rules.py --constitution <專案根目錄>/constitution --artifact system-analysis/plan` **取得套用到 plan.md 的憲法條文**。
3. Think 依 `rules/端點-規範.md` **盤點這次需求涉及的端點**:每個端點視為一個獨立系統,寫出它對外的介面、這次是新增還是修改既有、業務邏輯是否複雜與需求出處。
4. Ask **提出端點盤點**,問使用者是否要增減;若使用者要修改 → 跳至 Phase 1 Step 3。

## Phase 2: 寫出 plan.md
1. Think 依 `rules/波段-規範.md` **排出分析波段並指派 planner**:每個介面至少占一個步驟,同一波的介面彼此不依賴。
2. Write 依 `rules/憲法-規範.md`、骨架 `templates/plan.md` 與範例 `templates/plan.example.md` 在 spec.md 所在的資料夾**寫出 plan.md**。
3. Delegate 執行 `uv run scripts/check_plan.py --plan <plan.md 的路徑> --spec <spec.md 的路徑>` **取得 plan.md 的結構檢查結果**;若有不過 → 跳至 Phase 2 Step 2。
4. Think **逐條對照憲法的條文**;若有不過 → 跳至 Phase 2 Step 2。
5. Ask **提出分析波段與指派的 planner**,附上憲法的對照結果、業務邏輯複雜的端點與「無合適的 planner」、沒有規格檔的端點,問使用者是否同意;若使用者要修改 → 跳至 Phase 2 Step 1;若每一步都是「無合適的 planner」 → 跳至 Phase 3 Step 10。

## Phase 3: 執行分析波段
1. Delegate 依骨架 `templates/委派指示.md` 與範例 `templates/委派指示.example.md` **把這一輪的步驟交給 sub agent**:還沒完成的最前面一波、使用者要重做的步驟、清單核對不過的步驟,或理由欄依賴上一輪重做的步驟、已經完成的步驟,一支 planner 一個 sub agent,同一波平行;「無合適的 planner」的步驟不交出去,算已經完成。
2. Read **這一輪交回的產出與待決問題**,加讀 truth-changes.md 這一輪新登記的列。
3. Write 依 `rules/待決問題-規範.md` 在 plan.md **登記待決問題**:每一題標出它擋住哪幾步。
4. Delegate 執行 `uv run scripts/check_plan.py --plan <plan.md 的路徑> --spec <spec.md 的路徑>` **取得規格檔引用與待決問題表的檢查結果**;若有不過 → 跳至 Phase 3 Step 3;若有問題擋住下一波 → 跳至 Phase 3 Step 5;若還有下一波,或有理由欄依賴這一輪重做的步驟、已經完成的步驟 → 跳至 Phase 3 Step 1。
5. Delegate 用 Skill 工具轉交 `clarify`,**提出還沒決定的待決問題**,問使用者每一題怎麼決定。
6. Write 依 `rules/決定-規範.md` **把使用者的決定寫回 plan.md**;若決定和 spec.md、規格檔或先前的決定矛盾 → 跳至 Phase 3 Step 5。
7. Delegate 用 Skill 工具轉交 `specify`,**替使用者同意的變更補上 CH**:使用者同意修改或刪除、spec.md 卻沒有對應 CH 的每一題,補上的 CH 編號寫回那一題的「決定」欄;若決定要改已經完成的產出,或還有下一波 → 跳至 Phase 3 Step 1;若總驗收和每一題的決定一致 → 跳至 Phase 3 Step 9。
8. Delegate 用 Skill 工具轉交 spec-by-example,**把決定改到的需求回寫進總驗收**:這次 Plan 的待決問題裡,決定改了 spec.md 的需求或驗收情境、總驗收卻還照舊寫的每一題。
9. Delegate 執行 `uv run scripts/check_truth_changes.py --plan <Plan 資料夾的路徑> --repo <專案根目錄>` **取得 Truth 變更清單的核對結果**;若有某一步的 planner 改的檔或登記的列不過 → 跳至 Phase 3 Step 1。
10. Report **交出所有產出**:每個檔的路徑、打開原型的方式、沒有規格檔的端點(介面只記在〈端點盤點〉,dsl-refine 標「假設」、tasks 寫 `⚙ 無`),以及清單核對仍不過、要回登記它的 Skill 修的項目,以及下一步:接著做 dsl-refine。

<details open>
<summary>🗺️ 流程視覺圖 (點擊展開/收合)</summary>

```mermaid
flowchart TD
    subgraph P1["Phase 1: 盤點端點"]
        P1S1["1. Read：規劃的依據"]
        G_P1S1_1{"spec.md 所在的資料夾<br/>已有 plan.md,而且使<br/>用者帶來新的決定？"}
        G_P1S1_2{"已有 plan.md、沒有新的<br/>決定,而且每一步都是「<br/>無合適的 planner」？"}
        G_P1S1_3{"已有 plan.md、<br/>沒有新的決定？"}
        P1S2["2. Delegate：取得套用<br/>到 plan.md 的憲法條文"]
        P1S3["3. Think：盤點這次需求涉及的端點"]
        P1S4["4. Ask：提出端點盤點"]
        G_P1S4_1{"使用者要修改？"}
    end
    subgraph P2["Phase 2: 寫出 plan.md"]
        P2S1["1. Think：排出分析波段並指派 planner"]
        P2S2["2. Write：寫出 plan.md"]
        P2S3["3. Delegate：取得<br/>plan.md 的結構檢查結果"]
        G_P2S3_1{"有不過？"}
        P2S4["4. Think：逐條對照憲法的條文"]
        G_P2S4_1{"有不過？"}
        P2S5["5. Ask：提出分析波段與指派的 planner"]
        G_P2S5_1{"使用者要修改？"}
        G_P2S5_2{"每一步都是「無合<br/>適的 planner」？"}
    end
    subgraph P3["Phase 3: 執行分析波段"]
        P3S1["1. Delegate：把這一輪<br/>的步驟交給 sub agent"]
        P3S2["2. Read：這一輪交回的產出與待決問題"]
        P3S3["3. Write：登記待決問題"]
        P3S4["4. Delegate：取得規格檔引<br/>用與待決問題表的檢查結果"]
        G_P3S4_1{"有不過？"}
        G_P3S4_2{"有問題擋住下一波？"}
        G_P3S4_3{"還有下一波,或有理由<br/>欄依賴這一輪重做的步<br/>驟、已經完成的步驟？"}
        P3S5["5. Delegate：提出還沒決定的待決問題"]
        P3S6["6. Write：把使用者的決定寫回 plan.md"]
        G_P3S6_1{"決定和 spec.md、規格<br/>檔或先前的決定矛盾？"}
        P3S7["7. Delegate：替使用<br/>者同意的變更補上 CH"]
        G_P3S7_1{"決定要改已經完成的<br/>產出,或還有下一波？"}
        G_P3S7_2{"總驗收和每一題<br/>的決定一致？"}
        P3S8["8. Delegate：把決定改<br/>到的需求回寫進總驗收"]
        P3S9["9. Delegate：取得 Truth<br/>變更清單的核對結果"]
        G_P3S9_1{"有某一步的 planner 改<br/>的檔或登記的列不過？"}
        P3S10["10. Report：交出所有產出"]
    end
    End["結束"]
    P1S1 --> G_P1S1_1
    G_P1S1_1 -->|是| P3S6
    G_P1S1_1 -->|否| G_P1S1_2
    G_P1S1_2 -->|是| P3S10
    G_P1S1_2 -->|否| G_P1S1_3
    G_P1S1_3 -->|是| P3S1
    G_P1S1_3 -->|否| P1S2
    P1S2 --> P1S3
    P1S3 --> P1S4
    P1S4 --> G_P1S4_1
    G_P1S4_1 -->|是| P1S3
    G_P1S4_1 -->|否| P2S1
    P2S1 --> P2S2
    P2S2 --> P2S3
    P2S3 --> G_P2S3_1
    G_P2S3_1 -->|是| P2S2
    G_P2S3_1 -->|否| P2S4
    P2S4 --> G_P2S4_1
    G_P2S4_1 -->|是| P2S2
    G_P2S4_1 -->|否| P2S5
    P2S5 --> G_P2S5_1
    G_P2S5_1 -->|是| P2S1
    G_P2S5_1 -->|否| G_P2S5_2
    G_P2S5_2 -->|是| P3S10
    G_P2S5_2 -->|否| P3S1
    P3S1 --> P3S2
    P3S2 --> P3S3
    P3S3 --> P3S4
    P3S4 --> G_P3S4_1
    G_P3S4_1 -->|是| P3S3
    G_P3S4_1 -->|否| G_P3S4_2
    G_P3S4_2 -->|是| P3S5
    G_P3S4_2 -->|否| G_P3S4_3
    G_P3S4_3 -->|是| P3S1
    G_P3S4_3 -->|否| P3S5
    P3S5 --> P3S6
    P3S6 --> G_P3S6_1
    G_P3S6_1 -->|是| P3S5
    G_P3S6_1 -->|否| P3S7
    P3S7 --> G_P3S7_1
    G_P3S7_1 -->|是| P3S1
    G_P3S7_1 -->|否| G_P3S7_2
    G_P3S7_2 -->|是| P3S9
    G_P3S7_2 -->|否| P3S8
    P3S8 --> P3S9
    P3S9 --> G_P3S9_1
    G_P3S9_1 -->|是| P3S1
    G_P3S9_1 -->|否| P3S10
    P3S10 --> End
```

```mermaid
sequenceDiagram
    actor User
    participant Main as system-analysis
    participant Sub_1 as `clarify`
    participant Sub_2 as `specify`
    participant Sub_3 as spec-by-example
    Note over User,Sub_3: Phase 1: 盤點端點
    Main->>User: 4. Ask：提出端點盤點
    User-->>Main: 回覆確認
    Note over User,Sub_3: Phase 2: 寫出 plan.md
    Main->>User: 5. Ask：提出分析波段與指派的 planner
    User-->>Main: 回覆確認
    Note over User,Sub_3: Phase 3: 執行分析波段
    Main->>Sub_1: 5. Delegate：提出還沒決定的待決問題
    Sub_1-->>Main: 完成並交回產出
    Main->>Sub_2: 7. Delegate：替使用者同意的變更補上 CH
    Sub_2-->>Main: 完成並交回產出
    Main->>Sub_3: 8. Delegate：把決定改到的需求回寫進總驗收
    Sub_3-->>Main: 完成並交回產出
    Main->>User: 10. Report：交出所有產出
```
</details>
