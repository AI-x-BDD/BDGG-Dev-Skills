---
name: dsl-refine
description: spec-by-example 交出總驗收 Gherkin 之後、要把它展開成前端、後端或其他端點各自的 Feature File 與 dsl.md 時,用這支 Skill 嚴格照 acceptance 拆成原子的 Rule 與單一 When 的 Example,寫出各端點的 dsl.md 與介面來源表,檢查旅程追溯覆蓋,把展開不了的步驟列成退回清單;使用者提到 dsl-refine、展開 acceptance、拆前後端 Gherkin、寫 dsl.md、端點 Feature、從驗收標準產生前後端測試規格時使用。(未驗證)
---

# SOP

## Phase 1: 定出端點與介面依據
1. Read **acceptance Gherkin 與 spec.md**,以及已有的 plan.md、contracts/、原型與 techstack.md。
2. Think 依 `rules/端點與介面-規範.md` **列出要展開的端點與每個端點的介面依據**。
3. Ask **補問缺少的測試資訊**:測試工具與其他端點的測試接縫;若沒有缺 → 跳至 Phase 1 Step 4。
4. Write 依骨架 `templates/系統分析假設.md` 與範例 `templates/系統分析假設.example.md` **沒有正式產出的介面,寫成系統分析假設**;若每個介面都有正式產出 → 跳至 Phase 2 Step 1。

## Phase 2: 寫出各端點的 Feature File
1. Think 依 `rules/展開-規範.md` 把 acceptance 的每個旅程**拆成原子 Rule 與單一 When 的 Example**,分給各端點。
2. Write 依骨架 `templates/端點功能.feature` 與範例 `templates/端點功能.example.feature` **每個端點的 Feature File**,放進 `features/<端點>/`。

## Phase 3: 寫出各端點的 dsl.md
1. Think 依 `rules/dsl-規範.md` 為每個端點**定出 Given、When、Then 句型**與測試撰寫語意。
2. Write 依骨架 `templates/dsl.md` 與範例 `templates/dsl.example.md` **每個端點的 dsl.md**。
3. Delegate 依 `rules/腳本執行-規範.md` 執行 `uv run scripts/check_dsl.py --features <端點資料夾>` **取得 gherkin-and-dsl 腳本的必修項**;若有必修 → 跳至 Phase 3 Step 1。

## Phase 4: 交出追溯過關的展開結果
1. Delegate 執行 `uv run scripts/check_trace.py --acceptance <acceptance 的路徑> --endpoints <端點資料夾>` **取得旅程追溯與單一 When 的檢查結果**;若有不過 → 跳至 Phase 2 Step 1。
2. Report 依骨架 `templates/退回清單.md` 與範例 `templates/退回清單.example.md` **交出各端點的檔案與退回清單**;沒有退回的步驟時退回清單只寫「沒有」,並提醒下一步另外跑 gherkin-and-dsl 的完整評審。

<details open>
<summary>🗺️ 流程視覺圖 (點擊展開/收合)</summary>

```mermaid
flowchart TD
    subgraph P1["Phase 1: 定出端點與介面依據"]
        P1S1["1. Read：acceptance<br/>Gherkin 與 spec.md"]
        P1S2["2. Think：列出要展開的端<br/>點與每個端點的介面依據"]
        P1S3["3. Ask：補問缺少的測試資訊"]
        G_P1S3_1{"沒有缺？"}
        P1S4["4. Write：沒有正式產出<br/>的介面,寫成系統分析假設"]
        G_P1S4_1{"每個介面都有正式產出？"}
    end
    subgraph P2["Phase 2: 寫出各端點的 Feature File"]
        P2S1["1. Think：拆成原子 Rule<br/>與單一 When 的 Example"]
        P2S2["2. Write：每個端點的 Feature File"]
    end
    subgraph P3["Phase 3: 寫出各端點的 dsl.md"]
        P3S1["1. Think：定出 Given、<br/>When、Then 句型"]
        P3S2["2. Write：每個端點的 dsl.md"]
        P3S3["3. Delegate：取得<br/>gherkin-and-dsl 腳本的必修項"]
        G_P3S3_1{"有必修？"}
    end
    subgraph P4["Phase 4: 交出追溯過關的展開結果"]
        P4S1["1. Delegate：取得旅程追<br/>溯與單一 When 的檢查結果"]
        G_P4S1_1{"有不過？"}
        P4S2["2. Report：交出各端<br/>點的檔案與退回清單"]
    end
    End["結束"]
    P1S1 --> P1S2
    P1S2 --> P1S3
    P1S3 --> G_P1S3_1
    G_P1S3_1 -->|是| P1S4
    G_P1S3_1 -->|否| P1S4
    P1S4 --> G_P1S4_1
    G_P1S4_1 -->|是| P2S1
    G_P1S4_1 -->|否| P2S1
    P2S1 --> P2S2
    P2S2 --> P3S1
    P3S1 --> P3S2
    P3S2 --> P3S3
    P3S3 --> G_P3S3_1
    G_P3S3_1 -->|是| P3S1
    G_P3S3_1 -->|否| P4S1
    P4S1 --> G_P4S1_1
    G_P4S1_1 -->|是| P2S1
    G_P4S1_1 -->|否| P4S2
    P4S2 --> End
```
</details>
