---
name: bdd
description: dsl-refine 交出 Feature File 與 dsl.md 之後、要逐個 Scenario 走紅燈、綠燈與重構時,用這支 Skill 以 Red、Green、Refactor 三個 Subcommand 之一備好 Cucumber runner、寫 Step Definition 與產品碼,交出每個情境的紅綠證據與驗收紀錄,不產生也不修改 Feature File;使用者提到 bdd、Red、Green、Refactor、紅燈、綠燈、重構、step definition、Cucumber、behave、跑 BDD 時使用。(未驗證)
---

# SOP

## Phase 1: 確認 Feature Files 並分派入口
1. Read **呼叫方的指示**:呼叫的是 Red、Green 或 Refactor,有沒有給憲法條文檔的路徑、一批 Scenario 的清單、全綠範圍、重構每一小步的範圍、可以沿用的全綠結果,與設計文件的路徑和它的 📎 範圍;若呼叫方給了條文檔 → 跳至 Phase 1 Step 3。
2. Delegate 依 `rules/腳本執行-規範.md` 執行 `uv run scripts/constitution_rules.py --constitution <專案根目錄>/constitution --artifact bdd/step-definition --artifact bdd/product-code` **取得套用的憲法條文**。
3. Think 依 `rules/憲法-規範.md` **定出每條條文怎麼套用**:哪幾條管 Step Definition、哪幾條管產品碼、哪幾條 Rule 被 waive 改照條文。
4. Read 依 `rules/共用-規範.md` dsl-refine 交出的 **Feature Files 與 dsl.md、專案現況**;若 Feature Files 不存在 → 跳至 Phase 5 Step 1;若呼叫的是 Red → 跳至 Phase 2 Step 1;若呼叫的是 Green 且對話裡沒有這個 Scenario 的紅燈證據 → 跳至 Phase 5 Step 1;若呼叫的是 Green → 跳至 Phase 3 Step 1;若呼叫的是 Refactor → 跳至 Phase 4 Step 1。

## Phase 2: Red:交出紅燈證據
1. Write 依 `rules/runner-規範.md`、骨架 `templates/environment.py` 與範例 `templates/environment.example.py` **備好 runner**。
2. Read 執行 dry-run,**列出 undefined 的 step 與 snippet**;若有 ambiguous,或 undefined 的句型對不上 dsl.md → 跳至 Phase 5 Step 1。
3. Write 依 `rules/glue-規範.md` 替下一個還沒做的 Scenario(呼叫方給了一批清單時,是清單裡還沒做的每一個)**寫 Step Definition**,照管 Step Definition 的憲法條文;若這個 Scenario 必須改 Feature File 才寫得出來 → 跳至 Phase 5 Step 1。
4. Read 依 `rules/紅燈-規範.md` 執行這個 Scenario(一批時執行一次、逐個判讀),**確認紅燈是因為功能還沒做**;若原因是 undefined、pending、ambiguous、編譯或載入錯誤、產品碼不存在,或 glue 本身出錯 → 跳至 Phase 2 Step 3;若失敗發生在 When,而 dsl.md 那個 When 寫了等不到不失敗 → 跳至 Phase 2 Step 3;若失敗發生在 Given 前置或 When → 跳至 Phase 5 Step 1。
5. Report **列出這個 Scenario 的紅燈證據**,一批時每個 Scenario 一份;若呼叫的是 Red → 結束。

## Phase 3: Green:交出綠燈結果
1. Write 依 `rules/實作-規範.md` 替這個 Scenario **只寫剛好讓它通過的產品碼**,照管產品碼的憲法條文。
2. Read **執行做過的 Scenario 確認都通過**:呼叫方指定了全綠範圍時,每一輪只執行這一個 Scenario,清單都做完的那一輪才執行一次全綠範圍;若失敗的原因不在產品碼 → 跳至 Phase 5 Step 1;若有 Scenario 失敗 → 跳至 Phase 3 Step 1。
3. Report **列出綠燈結果與還沒做的 Scenario**;若呼叫的是 Green → 結束。

## Phase 4: Refactor:交出驗收紀錄
1. Read 以 strict 模式**執行全部 Scenario 確認都通過**:呼叫方給了同一份程式碼上的全綠結果時沿用它,不再執行;若有失敗 → 跳至 Phase 5 Step 1。
2. Write 依 `rules/重構-規範.md` 在綠燈下**重構 Step Definition 與產品碼**;若這次不重構 → 跳至 Phase 4 Step 4。
3. Read 以 strict 模式**執行全部 Scenario 確認都通過**;若有失敗 → 跳至 Phase 4 Step 2。
4. Think **逐條對照憲法的條文**:只對照這次改到的 Step Definition 與產品碼,每條條文寫出位置或不適用的原因,既有的違反列成清單;若有不符合 → 跳至 Phase 4 Step 2。
5. Report 依骨架 `templates/驗收紀錄.md` 與範例 `templates/驗收紀錄.example.md` **列出驗收紀錄**;若呼叫的是 Refactor → 結束。

## Phase 5: 回報無法繼續的原因
1. Report **列出無法繼續的原因與涉及的 Scenario**,請使用者回 dsl-refine 或先呼叫 Red。

<details open>
<summary>🗺️ 流程視覺圖 (點擊展開/收合)</summary>

```mermaid
flowchart TD
    subgraph P1["Phase 1: 確認 Feature Files 並分派入口"]
        P1S1["1. Read：呼叫方的指示"]
        G_P1S1_1{"呼叫方給了條文檔？"}
        P1S2["2. Delegate：取得套用的憲法條文"]
        P1S3["3. Think：定出每條條文怎麼套用"]
        P1S4["4. Read：Feature Files<br/>與 dsl.md、專案現況"]
        G_P1S4_1{"Feature Files 不存在？"}
        G_P1S4_2{"呼叫的是 Red？"}
        G_P1S4_3{"呼叫的是 Green 且對話<br/>裡沒有這個 Scenario<br/>的紅燈證據？"}
        G_P1S4_4{"呼叫的是 Green？"}
        G_P1S4_5{"呼叫的是 Refactor？"}
    end
    subgraph P2["Phase 2: Red:交出紅燈證據"]
        P2S1["1. Write：備好 runner"]
        P2S2["2. Read：列出 undefined<br/>的 step 與 snippet"]
        G_P2S2_1{"有 ambiguous,或<br/>undefined 的句型<br/>對不上 dsl.md？"}
        P2S3["3. Write：寫 Step Definition"]
        G_P2S3_1{"這個 Scenario 必<br/>須改 Feature File<br/>才寫得出來？"}
        P2S4["4. Read：確認紅燈是因為功能還沒做"]
        G_P2S4_1{"原因是 undefined、<br/>pending、ambiguous、編<br/>譯或載入錯誤、產品碼不<br/>存在,或 glue 本身出錯？"}
        G_P2S4_2{"失敗發生在 When,而<br/>dsl.md 那個 When<br/>寫了等不到不失敗？"}
        G_P2S4_3{"失敗發生在 Given<br/>前置或 When？"}
        P2S5["5. Report：列出這個<br/>Scenario 的紅燈證據"]
        G_P2S5_1{"呼叫的是 Red？"}
    end
    subgraph P3["Phase 3: Green:交出綠燈結果"]
        P3S1["1. Write：只寫剛好讓它通過的產品碼"]
        P3S2["2. Read：執行做過的<br/>Scenario 確認都通過"]
        G_P3S2_1{"失敗的原因不在產品碼？"}
        G_P3S2_2{"有 Scenario 失敗？"}
        P3S3["3. Report：列出綠燈結<br/>果與還沒做的 Scenario"]
        G_P3S3_1{"呼叫的是 Green？"}
    end
    subgraph P4["Phase 4: Refactor:交出驗收紀錄"]
        P4S1["1. Read：執行全部<br/>Scenario 確認都通過"]
        G_P4S1_1{"有失敗？"}
        P4S2["2. Write：重構 Step<br/>Definition 與產品碼"]
        G_P4S2_1{"這次不重構？"}
        P4S3["3. Read：執行全部<br/>Scenario 確認都通過"]
        G_P4S3_1{"有失敗？"}
        P4S4["4. Think：逐條對照憲法的條文"]
        G_P4S4_1{"有不符合？"}
        P4S5["5. Report：列出驗收紀錄"]
        G_P4S5_1{"呼叫的是 Refactor？"}
    end
    subgraph P5["Phase 5: 回報無法繼續的原因"]
        P5S1["1. Report：列出無法繼續<br/>的原因與涉及的 Scenario"]
    end
    End["結束"]
    P1S1 --> G_P1S1_1
    G_P1S1_1 -->|是| P1S3
    G_P1S1_1 -->|否| P1S2
    P1S2 --> P1S3
    P1S3 --> P1S4
    P1S4 --> G_P1S4_1
    G_P1S4_1 -->|是| P5S1
    G_P1S4_1 -->|否| G_P1S4_2
    G_P1S4_2 -->|是| P2S1
    G_P1S4_2 -->|否| G_P1S4_3
    G_P1S4_3 -->|是| P5S1
    G_P1S4_3 -->|否| G_P1S4_4
    G_P1S4_4 -->|是| P3S1
    G_P1S4_4 -->|否| G_P1S4_5
    G_P1S4_5 -->|是| P4S1
    G_P1S4_5 -->|否| P2S1
    P2S1 --> P2S2
    P2S2 --> G_P2S2_1
    G_P2S2_1 -->|是| P5S1
    G_P2S2_1 -->|否| P2S3
    P2S3 --> G_P2S3_1
    G_P2S3_1 -->|是| P5S1
    G_P2S3_1 -->|否| P2S4
    P2S4 --> G_P2S4_1
    G_P2S4_1 -->|是| P2S3
    G_P2S4_1 -->|否| G_P2S4_2
    G_P2S4_2 -->|是| P2S3
    G_P2S4_2 -->|否| G_P2S4_3
    G_P2S4_3 -->|是| P5S1
    G_P2S4_3 -->|否| P2S5
    P2S5 --> G_P2S5_1
    G_P2S5_1 -->|是| End
    G_P2S5_1 -->|否| P3S1
    P3S1 --> P3S2
    P3S2 --> G_P3S2_1
    G_P3S2_1 -->|是| P5S1
    G_P3S2_1 -->|否| G_P3S2_2
    G_P3S2_2 -->|是| P3S1
    G_P3S2_2 -->|否| P3S3
    P3S3 --> G_P3S3_1
    G_P3S3_1 -->|是| End
    G_P3S3_1 -->|否| P4S1
    P4S1 --> G_P4S1_1
    G_P4S1_1 -->|是| P5S1
    G_P4S1_1 -->|否| P4S2
    P4S2 --> G_P4S2_1
    G_P4S2_1 -->|是| P4S4
    G_P4S2_1 -->|否| P4S3
    P4S3 --> G_P4S3_1
    G_P4S3_1 -->|是| P4S2
    G_P4S3_1 -->|否| P4S4
    P4S4 --> G_P4S4_1
    G_P4S4_1 -->|是| P4S2
    G_P4S4_1 -->|否| P4S5
    P4S5 --> G_P4S5_1
    G_P4S5_1 -->|是| End
    G_P4S5_1 -->|否| P5S1
    P5S1 --> End
```
</details>
