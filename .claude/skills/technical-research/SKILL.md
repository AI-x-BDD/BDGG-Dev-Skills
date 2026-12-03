---
name: technical-research
description: 要依功能規格開始規劃實作、需要先研究技術選型與未知數時,用這支 Skill 依 spec.md、使用者指定的技術方向與專案既有的技術堆疊列出研究項,逐項以實測、估算、查證或判斷取得證據並做出決策,交出通過結構檢查的 research.md,就地修改 `specs/truth/techstack.md`(含量測護欄)只留現況,並把變更登記進 Plan 的 truth-changes.md;使用者提到技術研究、技術選型、技術堆疊、tech stack、research.md、Phase 0、spike、可行性評估、先研究再規劃時使用。(未驗證)
---

# SOP

## Phase 1: 列出研究項
1. Read **研究的依據**:這次 Plan 的 spec.md(含「對既有行為的變更」)、使用者指定的技術方向,與專案現在的技術堆疊 `specs/truth/techstack.md`(沒有這個檔就是第一次迭代);使用者沒有指定 Plan 時,用 `specs/plans/` 底下狀態不是「已交付」、編號最大的那一個。
2. Delegate 依 `rules/腳本執行-規範.md` 執行 `uv run scripts/constitution_rules.py --constitution <專案根目錄>/constitution --artifact technical-research/research --artifact technical-research/techstack` **取得套用到研究產出的憲法條文**。
3. Write 依 `rules/樣本-規範.md` 在 session 暫存區**寫出樣本分配表**:只憑檔名與筆數,標出每份真實樣本是調整用或驗收用。
4. Think 依 `rules/研究項-規範.md` **列出研究項**:每個會影響實作的技術未知數或選型,標出它對應的 FR、NFR、SC、憲法條文或使用者指定;既有的技術堆疊已經決定、這次沒有理由推翻的不列,這次要推翻的列成研究項;techstack.md 沒有量測護欄,或這次 SC、NFR 的量法它蓋不到時,列一個量測護欄的研究項並寫出草案。
5. Ask **提出研究項清單**,問使用者是否要增減;若使用者要修改 → 跳至 Phase 1 Step 4。

## Phase 2: 寫出 research.md 並修改 techstack.md
1. Read 依 `rules/證據-規範.md` **逐項取得證據**:照樣本分配表使用樣本,能實測的在 session 暫存區寫探針實測,不能實測的估算或查證來源,記下環境、依據或來源;若使用者沒有改需求,證據沒有推翻 spec.md 的需求,也沒有讓 spec.md 沒列成 CH 的既有行為不再成立 → 跳至 Phase 2 Step 4。
2. Ask 依 `rules/既有行為-規範.md` **提出要改進 spec.md 的地方**:改變的需求,與這次會不再成立、spec.md 卻沒有對應 CH 的既有行為,問使用者是否同意;若使用者不同意 → 跳至 Phase 2 Step 1。
3. Delegate 轉交 specify **把改變的需求與 CH 改進 spec.md**。
4. Think 依 `rules/憲法-規範.md` **決定每個研究項的方案**,以及考慮過但否決的替代方案與原因;若方案依賴 Phase 2 Step 1 沒有取得證據的技術事實(SDK 或函式庫呼叫的行為、既有程式碼做了什麼) → 跳至 Phase 2 Step 1。
5. Write 依骨架 `templates/research.template.md` 與範例 `templates/research.template.example.md` 在 spec.md 所在的資料夾**寫出 research.md**。
6. Think 依 `rules/變更清單-共通.md` **列出要查影響範圍的元素**:這次 techstack.md 不相容的 MODIFY 與 DELETE 的每一列與每一項。
7. Delegate 執行 `uv run scripts/find_truth_impact.py --plan <Plan 資料夾的路徑> --repo <專案根目錄> --element "<Truth 檔>|<元素>|<動作>"` **取得每項變更的影響表**:每個元素一個 `--element`,命中不擋,影響表附在研究摘要。
8. Write 依 `rules/技術堆疊-規範.md`、骨架 `templates/techstack.template.md` 與範例 `templates/techstack.template.example.md` **就地修改 `specs/truth/techstack.md`**:新增列、改既有列的用途或版本、刪掉被這次推翻的列與項目,只留現況,「量測護欄」只在這次有它的研究項時才改;檔案不存在就建立它。
9. Write 依 `rules/變更清單-規範.md` **把每一項變更登記進 truth-changes.md**:Plan 資料夾裡的那一份,登記者寫 `technical-research`,依據寫研究項。

## Phase 3: 驗收 research.md、techstack.md 與變更清單
1. Delegate 執行 `uv run scripts/check_research.py --research <research.md 的路徑>` **取得 research.md 的結構檢查結果**;若有不過 → 跳至 Phase 2 Step 5。
2. Delegate 執行 `uv run scripts/check_techstack.py --techstack <specs/truth/techstack.md 的路徑> --plan <Plan 資料夾的路徑>` **取得 techstack.md 的結構檢查結果**;若有不過 → 跳至 Phase 2 Step 8。
3. Delegate 執行 `uv run scripts/check_truth_changes.py --plan <Plan 資料夾的路徑> --repo <專案根目錄>` **取得變更清單的核對結果**;若有不過 → 跳至 Phase 2 Step 9。
4. Think **逐條對照憲法的條文**:techstack.md 只對照這次新增與修改的列,既有的違反列成清單;若有不過 → 跳至 Phase 2 Step 5。
5. Ask **提出研究摘要**,附上憲法的對照結果、既有違反清單與影響範圍的影響表,問使用者是否同意;若使用者要修改 → 跳至 Phase 2 Step 4。
6. Report **交出研究產出的路徑與下一步**:research.md 與 techstack.md 的路徑,下一步接著做 system-analysis。

<details open>
<summary>🗺️ 流程視覺圖 (點擊展開/收合)</summary>

```mermaid
flowchart TD
    subgraph P1["Phase 1: 列出研究項"]
        P1S1["1. Read：研究的依據"]
        P1S2["2. Delegate：取得套用<br/>到研究產出的憲法條文"]
        P1S3["3. Write：寫出樣本分配表"]
        P1S4["4. Think：列出研究項"]
        P1S5["5. Ask：提出研究項清單"]
        G_P1S5_1{"使用者要修改？"}
    end
    subgraph P2["Phase 2: 寫出 research.md 並修改 techstack.md"]
        P2S1["1. Read：逐項取得證據"]
        G_P2S1_1{"使用者沒有改需求,證據沒<br/>有推翻 spec.md 的需求,也<br/>沒有讓 spec.md 沒列成 CH<br/>的既有行為不再成立？"}
        P2S2["2. Ask：提出要改進 spec.md 的地方"]
        G_P2S2_1{"使用者不同意？"}
        P2S3["3. Delegate：把改變的<br/>需求與 CH 改進 spec.md"]
        P2S4["4. Think：決定每個研究項的方案"]
        G_P2S4_1{"方案依賴 Phase 2 Step 1<br/>沒有取得證據的技術事實<br/>(SDK 或函式庫呼叫的行為、<br/>既有程式碼做了什麼)？"}
        P2S5["5. Write：寫出 research.md"]
        P2S6["6. Think：列出要查影響範圍的元素"]
        P2S7["7. Delegate：取得每項變更的影響表"]
        P2S8["8. Write：就地修改<br/>specs/truth/techstack.md"]
        P2S9["9. Write：把每一項變更<br/>登記進 truth-changes.md"]
    end
    subgraph P3["Phase 3: 驗收 research.md、techstack.md 與變更清單"]
        P3S1["1. Delegate：取得<br/>research.md 的結構檢查結果"]
        G_P3S1_1{"有不過？"}
        P3S2["2. Delegate：取得<br/>techstack.md 的結構檢查結果"]
        G_P3S2_1{"有不過？"}
        P3S3["3. Delegate：取得變更清單的核對結果"]
        G_P3S3_1{"有不過？"}
        P3S4["4. Think：逐條對照憲法的條文"]
        G_P3S4_1{"有不過？"}
        P3S5["5. Ask：提出研究摘要"]
        G_P3S5_1{"使用者要修改？"}
        P3S6["6. Report：交出研究<br/>產出的路徑與下一步"]
    end
    End["結束"]
    P1S1 --> P1S2
    P1S2 --> P1S3
    P1S3 --> P1S4
    P1S4 --> P1S5
    P1S5 --> G_P1S5_1
    G_P1S5_1 -->|是| P1S4
    G_P1S5_1 -->|否| P2S1
    P2S1 --> G_P2S1_1
    G_P2S1_1 -->|是| P2S4
    G_P2S1_1 -->|否| P2S2
    P2S2 --> G_P2S2_1
    G_P2S2_1 -->|是| P2S1
    G_P2S2_1 -->|否| P2S3
    P2S3 --> P2S4
    P2S4 --> G_P2S4_1
    G_P2S4_1 -->|是| P2S1
    G_P2S4_1 -->|否| P2S5
    P2S5 --> P2S6
    P2S6 --> P2S7
    P2S7 --> P2S8
    P2S8 --> P2S9
    P2S9 --> P3S1
    P3S1 --> G_P3S1_1
    G_P3S1_1 -->|是| P2S5
    G_P3S1_1 -->|否| P3S2
    P3S2 --> G_P3S2_1
    G_P3S2_1 -->|是| P2S8
    G_P3S2_1 -->|否| P3S3
    P3S3 --> G_P3S3_1
    G_P3S3_1 -->|是| P2S9
    G_P3S3_1 -->|否| P3S4
    P3S4 --> G_P3S4_1
    G_P3S4_1 -->|是| P2S5
    G_P3S4_1 -->|否| P3S5
    P3S5 --> G_P3S5_1
    G_P3S5_1 -->|是| P2S4
    G_P3S5_1 -->|否| P3S6
    P3S6 --> End
```

```mermaid
sequenceDiagram
    actor User
    participant Main as technical-research
    participant Sub_1 as specify 把改變的需求與 CH 改進 spec.md
    Note over User,Sub_1: Phase 1: 列出研究項
    Main->>User: 5. Ask：提出研究項清單
    User-->>Main: 回覆確認
    Note over User,Sub_1: Phase 2: 寫出 research.md 並修改 techstack.md
    Main->>User: 2. Ask：提出要改進 spec.md 的地方
    User-->>Main: 回覆確認
    Main->>Sub_1: 3. Delegate：把改變的需求與 CH 改進 spec.md
    Sub_1-->>Main: 完成並交回產出
    Note over User,Sub_1: Phase 3: 驗收 research.md、techstack.md 與變更清單
    Main->>User: 5. Ask：提出研究摘要
    User-->>Main: 回覆確認
    Main->>User: 6. Report：交出研究產出的路徑與下一步
```
</details>
