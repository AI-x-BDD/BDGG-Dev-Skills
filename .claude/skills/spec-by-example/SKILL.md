---
name: spec-by-example
description: specify 交出 spec.md 之後、系統分析之前,要讓 PM 把驗收標準與 Demo 流程定下來時,用這支 Skill 從 spec.md 的使用者故事與對既有行為的變更規劃少數幾條 Journey 型旅程,寫出一份不分前後端、不含 dsl.md 的總驗收 Gherkin 放進 Plan 的 `features/acceptance/`,把 spec.md 沒寫的規則標成待確認,再轉交 clarify 逐題澄清並回寫;使用者提到 spec by example、驗收標準、驗收條件、acceptance、Gherkin、feature file、Cucumber、Demo 流程、Journey、舉例說明規格時使用。(未驗證)
---

# SOP

## Phase 1: 寫出帶待確認標籤的驗收 Gherkin
1. Read **spec.md 的使用者故事與假設**:這次 Plan(使用者指定的 Plan 資料夾;沒指定時用 `specs/plans/` 底下狀態不是「已交付」、編號最大的那一個)的 spec.md,含驗收情境、邊界情況與「對既有行為的變更」的 CH,以及每條 CH 指到的 `specs/truth/features/` 底下那條 Rule。
2. Delegate 依 `rules/腳本執行-規範.md` 執行 `uv run scripts/constitution_rules.py --constitution <專案根目錄>/constitution --artifact spec-by-example/acceptance` **取得套用到總驗收的憲法條文**;若 Plan 的 `features/acceptance/` 已有總驗收,而且呼叫方帶來改過的需求 → 跳至 Phase 2 Step 2。
3. Think 依 `rules/旅程-規範.md` **規劃旅程**:1 條主流程與少數變種,排出每條 CH 由哪一條旅程走到,並列出 spec.md 沒寫、需要自擬才走得通的規則。
4. Think 依 `rules/憲法-規範.md` **定出每條條文怎麼套用**:哪幾條 Rule 被 waive 改照條文、有沒有沒點名取代的衝突。
5. Write 依 `rules/Gherkin-規範.md`、骨架 `templates/acceptance.feature` 與範例 `templates/acceptance.example.feature` **寫出驗收 Gherkin**,放在 Plan 資料夾的 `features/acceptance/` 底下。
6. Delegate 執行 `uv run scripts/check_acceptance.py --feature <feature 的路徑> --spec <spec.md 的路徑>` **取得驗收 Gherkin 的結構檢查結果**;若旅程的步數、標題字數或被拒絕的次數超過上限 → 跳至 Phase 1 Step 3;若有其他不過 → 跳至 Phase 1 Step 5。
7. Think **照字面逐步走一遍每條旅程**:從 Background 起記下每一步做完之後的狀態,對照〈Then 只驗前面的步驟建立得到的狀態〉、〈同一條旅程前後的狀態不互相矛盾〉與〈中斷寫成旅程裡執行得到的動作〉,waive 列的那幾條改對照取代它的條文;若有不過 → 跳至 Phase 1 Step 3。
8. Think **逐條對照腳本沒有判的 Rule**與憲法的條文:waive 列的 Rule 改對照取代它的條文;若有不過 → 跳至 Phase 1 Step 3。

## Phase 2: 澄清待確認並定稿
1. Delegate 用 Skill 工具轉交 clarify,**逐題澄清檔頭的待確認項**。
2. Write **把拍板結果回寫進 feature**:改步驟與數字,拿掉已拍板那條的檔頭註解與 `@待確認-N` tag。
3. Delegate 執行 `uv run scripts/check_acceptance.py --feature <feature 的路徑> --spec <spec.md 的路徑>` **取得回寫後的結構檢查結果**;若有不過 → 跳至 Phase 2 Step 2。
4. Think **照字面再走一遍回寫過的旅程**:改過的步驟與數字仍要符合〈Then 只驗前面的步驟建立得到的狀態〉、〈同一條旅程前後的狀態不互相矛盾〉與〈中斷寫成旅程裡執行得到的動作〉,waive 列的那幾條改對照取代它的條文;若有不過 → 跳至 Phase 2 Step 2。
5. Think **逐條對照回寫後的憲法條文**;若有不過 → 跳至 Phase 2 Step 2。
6. Report **交出驗收 Gherkin 的定稿**:feature 的路徑、旅程清單、憲法的對照結果與需要回補 spec.md 的拍板項目,以及下一步:接著做 technical-research;由別支 Skill 轉交來回寫時,下一步是交回那支 Skill。

<details open>
<summary>🗺️ 流程視覺圖 (點擊展開/收合)</summary>

```mermaid
flowchart TD
    subgraph P1["Phase 1: 寫出帶待確認標籤的驗收 Gherkin"]
        P1S1["1. Read：spec.md 的使用者故事與假設"]
        P1S2["2. Delegate：取得套<br/>用到總驗收的憲法條文"]
        G_P1S2_1{"Plan 的<br/>features/acceptance/<br/>已有總驗收,而且呼叫<br/>方帶來改過的需求？"}
        P1S3["3. Think：規劃旅程"]
        P1S4["4. Think：定出每條條文怎麼套用"]
        P1S5["5. Write：寫出驗收 Gherkin"]
        P1S6["6. Delegate：取得驗收<br/>Gherkin 的結構檢查結果"]
        G_P1S6_1{"旅程的步數、標題字數或<br/>被拒絕的次數超過上限？"}
        G_P1S6_2{"有其他不過？"}
        P1S7["7. Think：照字面逐步走一遍每條旅程"]
        G_P1S7_1{"有不過？"}
        P1S8["8. Think：逐條對照腳本沒有判的 Rule"]
        G_P1S8_1{"有不過？"}
    end
    subgraph P2["Phase 2: 澄清待確認並定稿"]
        P2S1["1. Delegate：逐題澄清檔頭的待確認項"]
        P2S2["2. Write：把拍板結果回寫進 feature"]
        P2S3["3. Delegate：取得回<br/>寫後的結構檢查結果"]
        G_P2S3_1{"有不過？"}
        P2S4["4. Think：照字面再走一遍回寫過的旅程"]
        G_P2S4_1{"有不過？"}
        P2S5["5. Think：逐條對照回寫後的憲法條文"]
        G_P2S5_1{"有不過？"}
        P2S6["6. Report：交出驗收 Gherkin 的定稿"]
    end
    End["結束"]
    P1S1 --> P1S2
    P1S2 --> G_P1S2_1
    G_P1S2_1 -->|是| P2S2
    G_P1S2_1 -->|否| P1S3
    P1S3 --> P1S4
    P1S4 --> P1S5
    P1S5 --> P1S6
    P1S6 --> G_P1S6_1
    G_P1S6_1 -->|是| P1S3
    G_P1S6_1 -->|否| G_P1S6_2
    G_P1S6_2 -->|是| P1S5
    G_P1S6_2 -->|否| P1S7
    P1S7 --> G_P1S7_1
    G_P1S7_1 -->|是| P1S3
    G_P1S7_1 -->|否| P1S8
    P1S8 --> G_P1S8_1
    G_P1S8_1 -->|是| P1S3
    G_P1S8_1 -->|否| P2S1
    P2S1 --> P2S2
    P2S2 --> P2S3
    P2S3 --> G_P2S3_1
    G_P2S3_1 -->|是| P2S2
    G_P2S3_1 -->|否| P2S4
    P2S4 --> G_P2S4_1
    G_P2S4_1 -->|是| P2S2
    G_P2S4_1 -->|否| P2S5
    P2S5 --> G_P2S5_1
    G_P2S5_1 -->|是| P2S2
    G_P2S5_1 -->|否| P2S6
    P2S6 --> End
```

```mermaid
sequenceDiagram
    actor User
    participant Main as spec-by-example
    participant Sub_1 as clarify
    Note over User,Sub_1: Phase 2: 澄清待確認並定稿
    Main->>Sub_1: 1. Delegate：逐題澄清檔頭的待確認項
    Sub_1-->>Main: 完成並交回產出
    Main->>User: 6. Report：交出驗收 Gherkin 的定稿
```
</details>
