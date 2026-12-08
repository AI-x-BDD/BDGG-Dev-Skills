---
name: gherkin-and-dsl
description: Feature File 與 dsl.md 寫好、要開始寫 Step Definition 之前,要確認 Gherkin 與 DSL 能不靠腦補落地成測試程式碼時,用這支 Skill 以官方 Gherkin parser 與 dsl.md 的句型做腳本檢查、依評審規準判斷,再派不帶脈絡的 subagent 試寫 Step Definition 找出被迫的假設,交出附標準編號、嚴重度與修法的評審報告並判定能不能進實作;只評審、不修改評審對象;使用者提到評審 Gherkin、審查 feature file、檢查 dsl.md、DSL 能不能落地、step definition 會不會腦補、review gherkin、BDD 規格審查時使用。(未驗證)
---

# SOP

## Phase 1: 取得腳本檢查結果
1. Read **要評審的對象與追溯來源**:使用者沒有指定時,用專案裡每一個同時有 `*.feature` 與 `dsl.md` 的資料夾(分成 Plan 與 Truth 的專案是 `specs/truth/features/` 底下的端點資料夾);有測試計畫(例如 testplan.md)時一起讀;評審對象在 `specs/truth/` 底下時,也讀這次 Plan 的 truth-changes.md。
2. Delegate 依 `rules/腳本執行-規範.md` 執行 `uv run scripts/constitution_rules.py --constitution <專案根目錄>/constitution --artifact dsl-refine/feature --artifact dsl-refine/dsl` **取得套用的憲法條文**:Feature File 與 dsl.md 各自的條文。
3. Delegate 執行 `uv run scripts/check_gherkin_dsl.py --features <資料夾>`(共用同一份測試計畫的資料夾一次全部給;有測試計畫時加 `--plan <測試計畫的路徑>`)**取得腳本檢查結果**;若有 Feature File 解析失敗 → 跳至 Phase 4 Step 1。

## Phase 2: 列出規準判斷的問題
1. Read **每一個 Feature File 與 dsl.md 的全文**。
2. Think 依 `rules/Gherkin-評審-規範.md` **列出 Feature File 的問題**:每一項寫出標準編號、位置、嚴重度、摘要與修法;違反憲法條文的也列進來,落在這次變更清單沒有登記的 Rule 上的改列既有違反。
3. Think 依 `rules/DSL-評審-規範.md` **列出 dsl.md 的問題**:每一項寫出標準編號、位置、嚴重度、摘要與修法;違反憲法條文的也列進來,落在這次變更清單沒有登記的定義上的改列既有違反。

## Phase 3: 取得落地試寫結果
1. Think 依 `rules/試寫抽樣-規範.md` **選出要試寫的句型與 Example**。
2. Delegate 依骨架 `templates/試寫指示.md` 與範例 `templates/試寫指示.example.md` 把選出的句型、它們所在的 Feature File 與 dsl.md 交給不帶這場對話脈絡的 subagent 試寫 Step Definition,只給這三樣、不給被測程式碼,**取得試寫的骨架與被迫的假設**。
3. Think 依 `rules/假設問題-規範.md` **把每一個被迫的假設判成問題**;落在這次變更清單沒有登記的句型上的改列既有違反。

## Phase 4: 交出評審報告
1. Write 依骨架 `templates/評審報告.md` 與範例 `templates/評審報告.example.md` 在評審的資料夾**寫出評審報告**:只新增 `gherkin-and-dsl-評審.md`,Feature File 與 dsl.md 一律不改;評審對象在 `specs/truth/` 底下時,報告改放這次 Plan 的 `features/`(`specs/plans/<NNN>-<簡稱>/features/`),不放進 Truth。
2. Report **交出判定與下一步**:報告的路徑、必修與建議各幾項、既有違反幾項、能不能開始寫 Step Definition;解析失敗時,改交出失敗的檔與錯誤訊息。

<details open>
<summary>🗺️ 流程視覺圖 (點擊展開/收合)</summary>

```mermaid
flowchart TD
    subgraph P1["Phase 1: 取得腳本檢查結果"]
        P1S1["1. Read：要評審的對象與追溯來源"]
        P1S2["2. Delegate：取得套用的憲法條文"]
        P1S3["3. Delegate：取得腳本檢查結果"]
        G_P1S3_1{"有 Feature File<br/>解析失敗？"}
    end
    subgraph P2["Phase 2: 列出規準判斷的問題"]
        P2S1["1. Read：每一個 Feature<br/>File 與 dsl.md 的全文"]
        P2S2["2. Think：列出 Feature File 的問題"]
        P2S3["3. Think：列出 dsl.md 的問題"]
    end
    subgraph P3["Phase 3: 取得落地試寫結果"]
        P3S1["1. Think：選出要試寫的句型與 Example"]
        P3S2["2. Delegate：取得試<br/>寫的骨架與被迫的假設"]
        P3S3["3. Think：把每一個被迫的假設判成問題"]
    end
    subgraph P4["Phase 4: 交出評審報告"]
        P4S1["1. Write：寫出評審報告"]
        P4S2["2. Report：交出判定與下一步"]
    end
    End["結束"]
    P1S1 --> P1S2
    P1S2 --> P1S3
    P1S3 --> G_P1S3_1
    G_P1S3_1 -->|是| P4S1
    G_P1S3_1 -->|否| P2S1
    P2S1 --> P2S2
    P2S2 --> P2S3
    P2S3 --> P3S1
    P3S1 --> P3S2
    P3S2 --> P3S3
    P3S3 --> P4S1
    P4S1 --> P4S2
    P4S2 --> End
```
</details>
