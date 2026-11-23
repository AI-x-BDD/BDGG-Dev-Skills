---
name: bdd-gherkin-tdd
description: 要根據一段需求先寫 Gherkin(Cucumber 的 .feature)、review 通過後再逐情境測試驅動實作時,用這支 Skill 依需求寫出通過結構檢查的 Feature File 交給使用者 review,通過後備好 Cucumber runner,對每個 Scenario 寫 Step Definition 從紅燈走到綠燈、再在綠燈下重構,交出每個情境的紅綠證據;使用者提到 BDD、行為驅動、Cucumber、Gherkin、feature file、.feature、Scenario、情境、Given When Then、step definition、behave、根據需求寫情境、先寫 Gherkin 時使用。(未驗證)
---

# SOP

## Phase 1: 提出 review 用的 Feature File
1. Read **需求與專案現況**:需求原文、既有的 .feature、Step Definition、產品碼、語言與測試 runner 設定。
2. Write 依 `rules/Gherkin-規範.md`、骨架 `templates/feature.feature` 與範例 `templates/feature.example.feature` **依需求寫出 Feature File**,放進專案的 `features/` 底下。
3. Delegate 依 `rules/腳本執行-規範.md` 執行 `uv run scripts/check_feature.py <Feature File 的路徑>` **檢查 Feature File 的結構**;若有錯誤 → 跳至 Phase 1 Step 2。
4. Ask 依骨架 `templates/Gherkin審查.md` 與範例 `templates/Gherkin審查.example.md` **提出 Gherkin 審查**,問使用者 Feature File 與選定的 runner 是否通過 review;若使用者要修改 → 跳至 Phase 1 Step 2。

## Phase 2: 備好可以執行的 runner
1. Write 依 `rules/runner-規範.md` **安裝與設定 runner**。
2. Read 執行 dry-run,**列出 undefined 的 step 與 snippet**;若有 ambiguous → 跳至 Phase 1 Step 2。

## Phase 3: 逐情境紅綠實作
1. Write 依 `rules/glue-規範.md` 替下一個還沒做的 Scenario **寫 Step Definition**;若這個 Scenario 必須改 Feature File 才寫得出來 → 跳至 Phase 1 Step 2。
2. Read 依 `rules/紅燈-規範.md` 執行這個 Scenario,**確認紅燈是因為功能還沒做**;若原因是 undefined、pending、ambiguous、編譯或載入錯誤、產品碼不存在,或 glue 本身出錯 → 跳至 Phase 3 Step 1。
3. Write 依 `rules/實作-規範.md` 替這個 Scenario **只寫剛好讓它通過的產品碼**。
4. Read **執行做過的 Scenario 確認都通過**;若有 Scenario 失敗 → 跳至 Phase 3 Step 3;若還有 Scenario 沒做 → 跳至 Phase 3 Step 1。

## Phase 4: 重構並交出驗收紀錄
1. Write 在綠燈下**重構 Step Definition 與產品碼**。
2. Read 依 `rules/執行結果-規範.md` 以 strict 模式執行 dry-run 與全部 Scenario,**確認全部都通過**;若有失敗 → 跳至 Phase 4 Step 1。
3. Report 依骨架 `templates/驗收紀錄.md` 與範例 `templates/驗收紀錄.example.md` **列出驗收紀錄**。

<details open>
<summary>🗺️ 流程視覺圖 (點擊展開/收合)</summary>

```mermaid
flowchart TD
    subgraph P1["Phase 1: 提出 review 用的 Feature File"]
        P1S1["1. Read：需求與專案現況"]
        P1S2["2. Write：依需求寫出 Feature File"]
        P1S3["3. Delegate：檢查<br/>Feature File 的結構"]
        G_P1S3_1{"有錯誤？"}
        P1S4["4. Ask：提出 Gherkin 審查"]
        G_P1S4_1{"使用者要修改？"}
    end
    subgraph P2["Phase 2: 備好可以執行的 runner"]
        P2S1["1. Write：安裝與設定 runner"]
        P2S2["2. Read：列出 undefined<br/>的 step 與 snippet"]
        G_P2S2_1{"有 ambiguous？"}
    end
    subgraph P3["Phase 3: 逐情境紅綠實作"]
        P3S1["1. Write：寫 Step Definition"]
        G_P3S1_1{"這個 Scenario 必<br/>須改 Feature File<br/>才寫得出來？"}
        P3S2["2. Read：確認紅燈是因為功能還沒做"]
        G_P3S2_1{"原因是 undefined、<br/>pending、ambiguous、編<br/>譯或載入錯誤、產品碼不<br/>存在,或 glue 本身出錯？"}
        P3S3["3. Write：只寫剛好讓它通過的產品碼"]
        P3S4["4. Read：執行做過的<br/>Scenario 確認都通過"]
        G_P3S4_1{"有 Scenario 失敗？"}
        G_P3S4_2{"還有 Scenario 沒做？"}
    end
    subgraph P4["Phase 4: 重構並交出驗收紀錄"]
        P4S1["1. Write：重構 Step<br/>Definition 與產品碼"]
        P4S2["2. Read：確認全部都通過"]
        G_P4S2_1{"有失敗？"}
        P4S3["3. Report：列出驗收紀錄"]
    end
    End["結束"]
    P1S1 --> P1S2
    P1S2 --> P1S3
    P1S3 --> G_P1S3_1
    G_P1S3_1 -->|是| P1S2
    G_P1S3_1 -->|否| P1S4
    P1S4 --> G_P1S4_1
    G_P1S4_1 -->|是| P1S2
    G_P1S4_1 -->|否| P2S1
    P2S1 --> P2S2
    P2S2 --> G_P2S2_1
    G_P2S2_1 -->|是| P1S2
    G_P2S2_1 -->|否| P3S1
    P3S1 --> G_P3S1_1
    G_P3S1_1 -->|是| P1S2
    G_P3S1_1 -->|否| P3S2
    P3S2 --> G_P3S2_1
    G_P3S2_1 -->|是| P3S1
    G_P3S2_1 -->|否| P3S3
    P3S3 --> P3S4
    P3S4 --> G_P3S4_1
    G_P3S4_1 -->|是| P3S3
    G_P3S4_1 -->|否| G_P3S4_2
    G_P3S4_2 -->|是| P3S1
    G_P3S4_2 -->|否| P4S1
    P4S1 --> P4S2
    P4S2 --> G_P4S2_1
    G_P4S2_1 -->|是| P4S1
    G_P4S2_1 -->|否| P4S3
    P4S3 --> End
```
</details>
