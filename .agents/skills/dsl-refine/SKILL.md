---
name: dsl-refine
description: spec-by-example 交出總驗收 Gherkin 之後、要把它展開成前端、後端或其他端點各自的 Feature File 與 dsl.md 時,用這支 Skill 先讀 Truth 裡各端點既有的 Feature File 與 dsl.md,照 acceptance 的旅程與 spec.md 寫明、旅程沒走到的需求拆成原子的 Rule 與單一 When 的 Example,依 spec.md 的 CH 在 `specs/truth/features/<端點>/` 就地新增、修改、刪除 Rule,把各端點的 dsl.md 與介面來源表合併成現況,登記進 Plan 的 truth-changes.md,檢查旅程追溯與需求覆蓋,把展開不了的步驟與不寫成 Example 的需求列成退回清單;使用者提到 dsl-refine、展開 acceptance、拆前後端 Gherkin、寫 dsl.md、端點 Feature、從驗收標準產生前後端測試規格時使用。(未驗證)
---

# SOP

## Phase 1: 定出端點與介面依據
1. Read **這次 Plan 的規格、變更清單與介面產出**:Plan 是使用者指定的資料夾,沒指定時用 `specs/plans/` 底下狀態不是「已交付」、編號最大的那一個;讀它的 spec.md(含「對既有行為的變更」的 CH)、truth-changes.md、`features/acceptance/`、plan.md 與 `ui/`,以及 `specs/truth/` 的 `contracts/`、`data/` 與 techstack.md。
2. Think 依 `rules/端點與介面-規範.md` **列出要展開的端點與每個端點的介面依據**。
3. Read **端點在 Truth 既有的 Rule 與 dsl.md**:每個要展開的端點在 `specs/truth/features/<端點>/` 底下的每一個 Feature File 與 dsl.md;還沒有這個資料夾的端點沒有既有的 Rule。
4. Delegate 依 `rules/腳本執行-規範.md` 執行 `uv run scripts/constitution_rules.py --constitution <專案根目錄>/constitution --artifact dsl-refine/feature --artifact dsl-refine/dsl` **取得套用的憲法條文**:端點 Feature File 與 dsl.md 各自的條文。
5. Ask **補問缺少的測試資訊**:測試工具與其他端點的測試接縫;若沒有缺 → 跳至 Phase 1 Step 6。
6. Write 依骨架 `templates/系統分析假設.md` 與範例 `templates/系統分析假設.example.md` **沒有正式產出的介面,寫成系統分析假設**,放進 Plan 的 `features/系統分析假設.md`;若每個介面都有正式產出 → 跳至 Phase 2 Step 1。

## Phase 2: 寫出各端點的 Feature File
1. Think 依 `rules/展開-規範.md` 把 acceptance 的每個旅程,以及 spec.md 寫明、旅程沒走到的需求(含旅程只走到一部分的 FR 剩下的上限與類別),**拆成原子 Rule 與單一 When 的 Example**,分給各端點。
2. Think 依 `rules/既有Rule-規範.md` 對照每個端點既有的 Rule,**判定每條 Rule 是新增、修改或刪除**:新增的寫明放進哪個既有的 Feature File 或開新檔,修改與刪除的寫明依哪一條 CH。
3. Delegate 執行 `uv run scripts/find_truth_impact.py --plan <Plan 資料夾的路徑> --repo <專案根目錄> --element "<Truth 檔>|<元素>|<動作>"` **取得每項 Rule 變更波及的既有 Rule**:每條要 MODIFY 或 DELETE 的 Rule 一個 `--element`;輸出的 depends_on 是那條 Rule 改之前依賴的 dsl.md 定義,留給 Phase 3。
4. Think 依 `rules/變更清單-共通.md` **判讀命中的意思變不變**:「定義改變 + 超出」的命中以 Feature File × 來源元素逐列分成跟著改實作或意思會變。
5. Delegate 用 Skill 工具轉交 `clarify`,**問要不要改沒有 CH 的既有 Rule**:列出這次需求會讓它不再成立、spec.md 卻沒有對應 CH 的每一條,以及判成意思會變的命中和影響表;若沒有這種 Rule → 跳至 Phase 2 Step 7。
6. Delegate 用 Skill 工具轉交 specify,替使用者同意修改或刪除的既有 Rule **補上對應的 CH**,補完重讀 spec.md 的「對既有行為的變更」;使用者不同意的維持原樣,留到交付時回報;若補上了 CH → 跳至 Phase 2 Step 2。
7. Write 依 `rules/憲法-規範.md`、骨架 `templates/端點功能.feature` 與範例 `templates/端點功能.example.feature` 在 `specs/truth/features/<端點>/` **就地新增、修改、刪除 Rule**。
8. Write 依骨架 `templates/介面欄位盤點.md` 與範例 `templates/介面欄位盤點.example.md` **把每種 When 跟著變的欄位寫成盤點表**:照〈展開 Then 時對照介面依據列出跟著變的欄位〉逐一打開每個端點的介面依據,放進 Plan 的 `features/介面欄位盤點.md`。
9. Delegate 執行 `uv run scripts/check_field_inventory.py --features <Truth 的端點資料夾> --plan <Plan 編號> --inventory <盤點表的路徑>` **取得盤點表的核對結果**;若有不過 → 跳至 Phase 2 Step 8。
10. Delegate 執行 `uv run scripts/list_shared_steps.py --features <Truth 的端點資料夾> --plan <Plan 編號>` **取得各端點一字不差的句子**:這次 Plan 的 Example 裡,同一句出現在兩個以上端點的每一句與它的行號;若有句子在不同端點驗的面向不同卻一字不差 → 跳至 Phase 2 Step 7。

## Phase 3: 寫出各端點的 dsl.md
1. Think 依 `rules/dsl-規範.md` 逐項**判讀依賴的定義還成立嗎**:Phase 2 Step 3 輸出的每一項 depends_on,加上用不成立的那句話在同一份 dsl.md 搜出的定義;不成立的列為這次要 MODIFY 的定義。
2. Write 依骨架 `templates/依賴定義判讀.md` 與範例 `templates/依賴定義判讀.example.md` **把判讀結果寫成依賴定義判讀表**,一個定義一列,放進 Plan 的 `features/依賴定義判讀.md`;沒有 CH 改到既有 Rule 時不寫這份檔。
3. Think 為每個端點**定出 Given、When、Then 句型**與測試撰寫語意,含 Phase 3 Step 1 判成不成立、要 MODIFY 的定義。
4. Delegate 執行 `uv run scripts/find_truth_impact.py --plan <Plan 資料夾的路徑> --repo <專案根目錄> --element "<Truth 檔>|<元素>|<動作>"` **取得 dsl.md 變更波及的既有 Rule**:每個要 MODIFY 或 DELETE 的句型、列舉值、共用定義與情境結束檢查一個 `--element`。
5. Think 照 Phase 2 Step 4 的準則**判讀 dsl.md 命中的意思變不變**;若有意思會變的命中 → 跳至 Phase 2 Step 5。
6. Write 依骨架 `templates/dsl.md` 與範例 `templates/dsl.example.md` 就地合併**每個端點的 dsl.md**:每個端點只有 `specs/truth/features/<端點>/dsl.md` 一份,這次的句型、列舉值與定義併進去,沒有步驟用到的刪掉,改掉的值在同一份 dsl.md 與這次改到的 Feature File 的每個出現處一起改。
7. Delegate 執行 `uv run scripts/check_dsl.py --features <Truth 的端點資料夾>` **取得 gherkin-and-dsl 腳本的必修項**;若有必修 → 跳至 Phase 3 Step 3。
8. Think **逐條對照憲法的條文**:只對照這次新增與修改的 Rule、Example 與 dsl.md 定義,既有的違反列成清單;若 Feature File 有不過 → 跳至 Phase 2 Step 7;若 dsl.md 有不過 → 跳至 Phase 3 Step 6。

## Phase 4: 交出追溯過關的展開結果
1. Write 依 `rules/變更清單-規範.md` **把每一項變更登記進 truth-changes.md**:Plan 資料夾底下的那一份,只追加或更新 dsl-refine 自己的列。
2. Delegate 執行 `uv run scripts/check_truth_changes.py --plan <Plan 資料夾的路徑> --repo <專案根目錄> --require-ch-coverage` **取得變更清單與實際改動的核對結果**;若有不過 → 跳至 Phase 2 Step 2。
3. Delegate 執行 `uv run scripts/find_truth_impact.py --plan <Plan 資料夾的路徑> --repo <專案根目錄> --from-changes` **取得清單的影響與依賴定義**:stdout 存成一個 JSON 檔,給下一步的 `--impact`。
4. Delegate 執行 `uv run scripts/check_trace.py --plan <Plan 資料夾的路徑> --endpoints <Truth 的端點資料夾> --impact <上一步存的 JSON 檔>` **取得追溯與依賴定義判讀的檢查結果**;若〈依賴定義都判讀過〉不過 → 跳至 Phase 3 Step 1;若其他項有不過 → 跳至 Phase 2 Step 1。
5. Write 依骨架 `templates/退回清單.md` 與範例 `templates/退回清單.example.md` 把展不開的步驟與不寫成 Example 的需求**寫成退回清單**,放進 Plan 的 `features/退回清單.md`;兩者都沒有時退回清單只寫「沒有」。
6. Delegate 執行 `uv run scripts/check_spec_coverage.py --plan <Plan 資料夾的路徑> --endpoints <Truth 的端點資料夾> --write <Plan 資料夾>/features/需求覆蓋.md` **取得需求覆蓋表與檢查結果**;若有不過 → 跳至 Phase 2 Step 1。
7. Report **交出各端點的檔案與退回清單**,附上需求覆蓋表:憲法的對照結果與既有違反清單、需求覆蓋表的路徑與每個端點驗到的 FR 數、這次新增、修改、刪除的 Rule 與 dsl.md 的變更、依賴定義判讀判成不成立而改掉的定義、使用者沒有同意修改的既有 Rule,並提醒下一步另外跑 gherkin-and-dsl 的完整評審;影響範圍的命中附影響表,含類別欄(跟著改實作或意思會變)。

<details open>
<summary>🗺️ 流程視覺圖 (點擊展開/收合)</summary>

```mermaid
flowchart TD
    subgraph P1["Phase 1: 定出端點與介面依據"]
        P1S1["1. Read：這次 Plan 的規<br/>格、變更清單與介面產出"]
        P1S2["2. Think：列出要展開的端<br/>點與每個端點的介面依據"]
        P1S3["3. Read：端點在 Truth<br/>既有的 Rule 與 dsl.md"]
        P1S4["4. Delegate：取得套用的憲法條文"]
        P1S5["5. Ask：補問缺少的測試資訊"]
        G_P1S5_1{"沒有缺？"}
        P1S6["6. Write：沒有正式產出<br/>的介面,寫成系統分析假設"]
        G_P1S6_1{"每個介面都有正式產出？"}
    end
    subgraph P2["Phase 2: 寫出各端點的 Feature File"]
        P2S1["1. Think：拆成原子 Rule<br/>與單一 When 的 Example"]
        P2S2["2. Think：判定每條 Rule<br/>是新增、修改或刪除"]
        P2S3["3. Delegate：取得每項<br/>Rule 變更波及的既有 Rule"]
        P2S4["4. Think：判讀命中的意思變不變"]
        P2S5["5. Delegate：問要不要<br/>改沒有 CH 的既有 Rule"]
        G_P2S5_1{"沒有這種 Rule？"}
        P2S6["6. Delegate：補上對應的 CH"]
        G_P2S6_1{"補上了 CH？"}
        P2S7["7. Write：就地新增、修改、刪除 Rule"]
        P2S8["8. Write：把每種 When<br/>跟著變的欄位寫成盤點表"]
        P2S9["9. Delegate：取得盤點表的核對結果"]
        G_P2S9_1{"有不過？"}
        P2S10["10. Delegate：取得各<br/>端點一字不差的句子"]
        G_P2S10_1{"有句子在不同端點驗的<br/>面向不同卻一字不差？"}
    end
    subgraph P3["Phase 3: 寫出各端點的 dsl.md"]
        P3S1["1. Think：判讀依賴的定義還成立嗎"]
        P3S2["2. Write：把判讀結果<br/>寫成依賴定義判讀表"]
        P3S3["3. Think：定出 Given、<br/>When、Then 句型"]
        P3S4["4. Delegate：取得 dsl.md<br/>變更波及的既有 Rule"]
        P3S5["5. Think：判讀 dsl.md<br/>命中的意思變不變"]
        G_P3S5_1{"有意思會變的命中？"}
        P3S6["6. Write：每個端點的 dsl.md"]
        P3S7["7. Delegate：取得<br/>gherkin-and-dsl 腳本的必修項"]
        G_P3S7_1{"有必修？"}
        P3S8["8. Think：逐條對照憲法的條文"]
        G_P3S8_1{"Feature File 有不過？"}
        G_P3S8_2{"dsl.md 有不過？"}
    end
    subgraph P4["Phase 4: 交出追溯過關的展開結果"]
        P4S1["1. Write：把每一項變更<br/>登記進 truth-changes.md"]
        P4S2["2. Delegate：取得變更清<br/>單與實際改動的核對結果"]
        G_P4S2_1{"有不過？"}
        P4S3["3. Delegate：取得清<br/>單的影響與依賴定義"]
        P4S4["4. Delegate：取得追溯與<br/>依賴定義判讀的檢查結果"]
        G_P4S4_1{"〈依賴定義都判<br/>讀過〉不過？"}
        G_P4S4_2{"其他項有不過？"}
        P4S5["5. Write：寫成退回清單"]
        P4S6["6. Delegate：取得需<br/>求覆蓋表與檢查結果"]
        G_P4S6_1{"有不過？"}
        P4S7["7. Report：交出各端<br/>點的檔案與退回清單"]
    end
    End["結束"]
    P1S1 --> P1S2
    P1S2 --> P1S3
    P1S3 --> P1S4
    P1S4 --> P1S5
    P1S5 --> G_P1S5_1
    G_P1S5_1 -->|是| P1S6
    G_P1S5_1 -->|否| P1S6
    P1S6 --> G_P1S6_1
    G_P1S6_1 -->|是| P2S1
    G_P1S6_1 -->|否| P2S1
    P2S1 --> P2S2
    P2S2 --> P2S3
    P2S3 --> P2S4
    P2S4 --> P2S5
    P2S5 --> G_P2S5_1
    G_P2S5_1 -->|是| P2S7
    G_P2S5_1 -->|否| P2S6
    P2S6 --> G_P2S6_1
    G_P2S6_1 -->|是| P2S2
    G_P2S6_1 -->|否| P2S7
    P2S7 --> P2S8
    P2S8 --> P2S9
    P2S9 --> G_P2S9_1
    G_P2S9_1 -->|是| P2S8
    G_P2S9_1 -->|否| P2S10
    P2S10 --> G_P2S10_1
    G_P2S10_1 -->|是| P2S7
    G_P2S10_1 -->|否| P3S1
    P3S1 --> P3S2
    P3S2 --> P3S3
    P3S3 --> P3S4
    P3S4 --> P3S5
    P3S5 --> G_P3S5_1
    G_P3S5_1 -->|是| P2S5
    G_P3S5_1 -->|否| P3S6
    P3S6 --> P3S7
    P3S7 --> G_P3S7_1
    G_P3S7_1 -->|是| P3S3
    G_P3S7_1 -->|否| P3S8
    P3S8 --> G_P3S8_1
    G_P3S8_1 -->|是| P2S7
    G_P3S8_1 -->|否| G_P3S8_2
    G_P3S8_2 -->|是| P3S6
    G_P3S8_2 -->|否| P4S1
    P4S1 --> P4S2
    P4S2 --> G_P4S2_1
    G_P4S2_1 -->|是| P2S2
    G_P4S2_1 -->|否| P4S3
    P4S3 --> P4S4
    P4S4 --> G_P4S4_1
    G_P4S4_1 -->|是| P3S1
    G_P4S4_1 -->|否| G_P4S4_2
    G_P4S4_2 -->|是| P2S1
    G_P4S4_2 -->|否| P4S5
    P4S5 --> P4S6
    P4S6 --> G_P4S6_1
    G_P4S6_1 -->|是| P2S1
    G_P4S6_1 -->|否| P4S7
    P4S7 --> End
```

```mermaid
sequenceDiagram
    actor User
    participant Main as dsl-refine
    participant Sub_1 as `clarify`
    participant Sub_2 as specify
    Note over User,Sub_2: Phase 1: 定出端點與介面依據
    Main->>User: 5. Ask：補問缺少的測試資訊
    User-->>Main: 回覆確認
    Note over User,Sub_2: Phase 2: 寫出各端點的 Feature File
    Main->>Sub_1: 5. Delegate：問要不要改沒有 CH 的既有 Rule
    Sub_1-->>Main: 完成並交回產出
    Main->>Sub_2: 6. Delegate：補上對應的 CH
    Sub_2-->>Main: 完成並交回產出
    Note over User,Sub_2: Phase 4: 交出追溯過關的展開結果
    Main->>User: 7. Report：交出各端點的檔案與退回清單
```
</details>
