# 系統分析規劃: {{功能名稱}}

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md) | **Techstack**: [techstack.md](../../truth/techstack.md) | **Date**: {{產出日期 YYYY-MM-DD}}

## Project Structure

### Documentation (this feature)

```text
{{spec.md 所在的 Plan 資料夾相對於專案根目錄的路徑,例如 specs/plans/004-chat-after-start}}/
├── spec.md              # 輸入(specify 產出)
├── truth-changes.md     # 輸入(specify 建立;改 Truth 的 Skill 各自登記)
├── features/acceptance/ # 輸入(spec-by-example 產出)
├── research.md          # 輸入(technical-research 產出)
├── plan.md              # 本文件
{{├── 或 └──}} {{ui/、ui-<介面的英文短名>/ 或 deploy/,後面補空白對齊註解}}# {{產出這個檔的步驟,多步接著寫時用、分隔,例如 S5、S8}} 產出({{對應的端點,例如 E1 前端}},{{planner 名稱}})

specs/truth/
├── techstack.md         # 輸入(technical-research 維護)
├── contracts/
│   {{├── 或 └──}} {{<介面的英文短名>.openapi.yaml 或 .asyncapi.yaml,例如 game.asyncapi.yaml;Truth 已經有這個介面的檔就沿用它的檔名,後面補空白對齊註解}}# {{產出這個檔的步驟}} {{ADD(分支起點當時 Truth 沒有這個檔)或 MODIFY(已經有,就地修改)}}({{對應的端點}},api-plan)
├── data/
│   {{├── 或 └──}} {{<名稱>.dbml,例如 schema.dbml;Truth 已經有就沿用它的檔名,後面補空白對齊註解}}# {{產出這個檔的步驟}} {{ADD 或 MODIFY}}({{對應的端點}},data-plan)
└── design/
    {{├── 或 └──}} {{<端點短名>.md,例如 backend.md;只有〈端點盤點〉標「是」的端點才有,Truth 已經有就沿用它的檔名,後面補空白對齊註解}}# {{產出這個檔的步驟}} {{ADD 或 MODIFY}}({{對應的端點}},design-plan)
```

### Source Code (repository root)

```text
{{目錄樹前綴與路徑,後面補空白對齊註解}}# {{這個路徑對應的端點編號與用途}}
{{目錄樹前綴與資料夾名稱}}/
{{根目錄的設定檔名稱}}.{{副檔名}}
```

**Structure Decision**: {{專案怎麼分 workspace、打包成幾個 image、資料庫怎麼部署,以及這樣選的好處}}

後端分層是 {{後端各層的呼叫順序}}:{{各層的職責,以及每個外部端點由哪個資料夾轉接}}

前端{{前端怎麼分資料夾,可重用的互動放在哪裡}}

## 分析流程規劃

> 本段排定分析的順序與每一步指派的 planner;分析由 Phase 3 照波段交給 sub agent 執行,產出寫在 Documentation 樹列的路徑:這次迭代才有的產出在 Plan 資料夾,系統現況的規格檔在 `specs/truth/` 就地新增或修改。

### 端點盤點

這次需求涉及 {{端點數}} 個端點。每個端點視為一個獨立系統,分析的對象是它對外的介面:

| # | 端點 | 介面 | 這次的變更 | 業務邏輯複雜 | 需求出處 |
|---|---|---|---|---|---|
| E{{端點序號,從 1 連號}} | {{端點名稱(使用的技術)}} | {{介面:要分析的項目}} | {{「新增」,或「修改既有(先讀 `<相對於 specs/truth 的路徑>`、…)」:Truth 裡這個端點已有的規格檔或資料夾,planner 要先讀}} | {{「是(<判準> <需求編號>;…)」、「否」,或不判的端點寫「—」;只判我們實作、有契約的後端}} | {{需求出處:FR、SC 或 Assumptions 的編號}} |

### 分析波段

排序原則:**一個介面排在它所依賴的介面都分析完之後**;同一波裡的介面彼此不依賴,可以各開一個 sub agent 平行分析。

第三方端點的介面是對方定好的,我們只能照著接、不能改,所以它不依賴我們任何一個介面;
反過來,我們這邊碰到它的介面都要遷就它。因此**第三方端點排在最前面**,依賴它的介面往後推一波。

| Wave | 步驟 | 介面 | Planner | 平行 | 排在這一波的理由 |
|---|---|---|---|---|---|
| {{wave 序號}} | S{{步驟序號}} | E{{端點序號}} {{介面名稱}} | {{ui-plan、data-plan、api-plan、deploy-plan,多支用、分隔;design-plan 單獨一步;或「無合適的 planner」}} | {{✅ 與哪幾步平行,或 —}} | {{排在這一波的理由:依賴哪幾步定下的什麼}} |

共 {{wave 數}} 個 wave、{{步驟數}} 個步驟:{{每個 wave 有幾個介面、是否平行}}。

## 待決問題

> Phase 3 每一波交回的待決問題都登記在這裡;有問題擋住下一波時,在下一波開始之前把所有還沒決定的一次問完,沒有擋住就等最後一波之後一起問。

| Q | 提出的步驟 | 問題與可選的做法 | 擋住 | 決定 |
|---|---|---|---|---|
| Q{{序號}} | S{{步驟序號}} | {{問題,附上可選的做法並標出 planner 先採用的那一種}} | {{擋住的步驟,用、分隔;沒有寫「—」}} | {{使用者的決定;還沒決定寫「待決」}} |
