# Tasks: {{功能名稱}}

**Input**: `{{spec package 相對於專案根目錄的路徑}}/` 的設計文件(本 spec package)

**Prerequisites**: plan.md、spec.md、research.md、techstack.md、`features/` 的 Feature Files 與各端點的 dsl.md、{{這次用到的規格檔與原型,用、分隔}}

**Tests**: 以 `features/` 的 Feature File 為單位。每個 Feature File 自成一個 phase,固定三個任務:🔴 Red、🟢 Green、🔵 Refactor,範圍都是整個檔;檔裡的 Scenario 一個一個走,交給 `/bdd`。

**Organization**: Setup 之後,每個 Feature File 一個 phase。同一個 Endpoint 裡的先後:沒有「依賴」的檔排最前;有依賴的,照它依賴的 Feature File 在各自車道裡最晚排第幾個,越早湊齊的排越前;湊齊的時間相同時,再照使用者故事的優先順序。phase 編號只代表位置:同一個 Endpoint 的編號先後就是執行順序,不同 Endpoint 之間的編號先後不代表誰先做,執行順序看「依賴」。`features/acceptance/` 的檔排在所有端點檔之後;橫跨幾個故事的檔,Story 欄寫出全部故事。所有 Feature File 之後是 NFR 重構 phase,最後是只放 📏 量測的全域測試區。

## Format

- **phase 標題**:Feature File 的路徑;底下寫這個 phase 共用的資訊,三個任務不再重複:
  - **Endpoint**:這個檔屬於哪個端點(〈端點〉表的第一欄);`features/acceptance/` 的檔寫「跨端點」
  - **依賴**:這個檔的 Scenario 用到的 Given、When、Then,需要另一個 Endpoint 在本功能新增的行為時,寫出定義那個行為的 Feature File 路徑;只看規格,不看目前的程式是否已經做到;同一個 Endpoint 的順序不寫;沒有就不寫這一行
  - **Story**:這個檔的案例所屬的使用者故事與優先順序,橫跨幾個故事寫 `US1、US2`
  - **Runner**:只執行這個檔的指令,照〈端點〉表「本功能」那一欄的寫法換成這個檔的路徑
  - ⚙:這個檔要做出來或測到的介面元素,至少照 dsl.md「介面來源」表正式欄的規格錨點寫
  - 📎:要對照的依據,取自 Feature File tag 行的 `@FR-`、`@NFR-`、`@SC-`,以及 `research.md` § R、`plan.md` § Q
- **此刻應綠範圍**:〈端點〉表這個 Endpoint 的「先前功能的回歸」,加上本功能同一個 Endpoint 三個任務都已勾選的 phase 的 Feature File,加上這個 phase 的 Feature File;清單由 `/implement` 依勾選狀態算出
- **Feature File phase 的完成條件**:🟢 做完時 Runner 全綠;🔵 的每一步與結束時,此刻應綠範圍全綠。和這不一樣的 phase 才另寫 Checkpoint
- **任務**:`[ID] [步驟] Description`,編號從 T001 起連號
  - 🔴 `/bdd Red`:寫出 Step Definition 檔;對檔裡每個還沒做的 Scenario 依序呼叫 `/bdd Red`,直到每個 Scenario 都有紅燈證據;已經被既有程式或同一個 Endpoint 前面的 phase 做到的 Scenario,列出 `@案例ID` 與做到它的位置,寫成對照組
  - 🟢 `/bdd Green`:寫出要改的實作檔;對檔裡每個 Scenario 依序呼叫 `/bdd Green`,只寫剛好讓它通過的程式碼,直到 Runner 全綠
  - 🔵 `/bdd Refactor`:呼叫一次 `/bdd Refactor`,在此刻應綠範圍全綠下整理重構清單,每改一小步執行此刻應綠範圍,變紅就撤回那一步;任務裡只寫重構的範圍
  - 🔵 NFR 重構:所有 Feature File 都綠之後,為了補上某條 NFR 的缺口重構既有程式;📎 指到那條 NFR,寫出要改的檔,以及重構完由哪個 Scenario 證明缺口補上了
  - 📏 量測:照 spec.md 的 SC、NFR 自動量測(腳本或瀏覽器自動化),記下數字與門檻比較;🧪 指到它量的 SC、NFR
  - 需要人工判定的事不排任務,免得開發流程卡在等人:`@人工` 案例由「本功能」的指令排除,和只能人工量的 SC、NFR 一起由 `/implement` 的完成報告列為待人工驗證
  - 不標步驟的只限 Setup 的三類:工具鏈設定、原樣複製 spec package 的規格檔、CI 設定
- **怎麼排**:
  - 同一個 Endpoint 的 phase 依編號串行,它們共用同一批實作檔
  - 不同 Endpoint 的 phase 可以平行;寫了「依賴」的,等那個 Feature File 的 phase 做完才開始
  - 跨端點的 phase 等所有 Endpoint 的 phase 都做完、驗收過才開始
  - phase 裡照編號一次做一個任務,後一個依賴前一個

## 端點

| Endpoint | `features/` 資料夾 | 本功能(排除 `@人工`) | 先前功能的回歸(不排除 `@人工`) |
|---|---|---|---|
| {{E 編號與端點名稱,照 plan.md 端點盤點}} | `{{features/ 底下的端點資料夾}}/` | `{{只跑本功能這個端點資料夾的指令,帶 --tags "not @人工",以 specs/功能/features/端點資料夾 結尾}}` | `{{跑先前功能同一個端點資料夾的指令,不排除 @人工}}`({{這個指令涵蓋的先前功能與端點}}) |
| 跨端點 | `acceptance/` | `{{只跑本功能 acceptance 資料夾的指令,帶 --tags "not @人工",以 specs/功能/features/acceptance 結尾}}` | 無({{沒有先前功能回歸的原因}}) |

---

## Phase 1: Setup (Shared Infrastructure)

- [ ] T{{三位數任務編號}} {{工具鏈設定、原樣複製規格檔或 CI 設定的內容與完成條件,路徑用反引號包住}}
  - ⚙ `{{規格檔的路徑}}` § {{介面元素的錨點,多個用、分隔;原樣複製整個檔時寫「全檔」}}
  - 📎 `{{依據文件的路徑}}` § {{FR、NFR、SC、R、Q 編號或段落名,多個用、分隔}}

---

## Phase {{phase 序號}}: `features/{{端點資料夾}}/{{Feature 檔名}}.feature`

- **Endpoint**:{{〈端點〉表第一欄的 Endpoint}}
- **依賴**:`features/{{另一個 Endpoint 的資料夾}}/{{它依賴的 Feature 檔名}}.feature`({{用到它新增的哪個行為,或共用哪個檔;多個依賴用、分隔,沒有依賴就刪掉這一行}})
- **Story**:{{這個檔的案例所屬的故事,橫跨幾個故事寫 US1、US2}}({{優先順序,例如 P1}}){{P1 的第一個 phase 寫「🎯 MVP」,其他留空}}
- **Runner**:`{{〈端點〉表「本功能」的指令,路徑換成這個檔}}`
- ⚙ `{{介面規格檔的路徑}}` § {{dsl.md 介面來源表正式欄的規格錨點與這個檔做出或測到的元素,多個用、分隔;另一個規格檔的引用用;接在後面}}
- 📎 `spec.md` § {{Feature File tag 行的 FR、NFR、SC 編號,多個用、分隔;另一份文件的引用用;接在後面}}

- [ ] T{{三位數任務編號}} 🔴 /bdd Red:在 `{{Step Definition 檔的路徑,多個用、分隔}}` 寫這個檔的 Step Definition,每個 Scenario 都有紅燈證據
- [ ] T{{下一個任務編號}} 🟢 /bdd Green:在 `{{實作檔的路徑,多個用、分隔}}` 讓這個檔全綠
- [ ] T{{下一個任務編號}} 🔵 /bdd Refactor:範圍限 `{{重構限定的程式碼目錄,多個用、分隔}}`

> {{帶 @人工 的案例 ID}} 帶 `@人工`,不排任務;Runner 已排除它,由 `/implement` 的完成報告列為待人工驗證

---

## Phase {{phase 序號}}: `features/{{端點資料夾}}/{{整個檔或部分 Scenario 會被前面做到的 Feature 檔名}}.feature`

- **Endpoint**:{{〈端點〉表第一欄的 Endpoint}}
- **Story**:{{這個檔的案例所屬的故事,橫跨幾個故事寫 US1、US2}}({{優先順序,例如 P1}}){{P1 的第一個 phase 寫「🎯 MVP」,其他留空}}
- **Runner**:`{{〈端點〉表「本功能」的指令,路徑換成這個檔}}`
- ⚙ `{{介面規格檔的路徑}}` § {{dsl.md 介面來源表正式欄的規格錨點與這個檔做出或測到的元素,多個用、分隔;另一個規格檔的引用用;接在後面}}
- 📎 `spec.md` § {{Feature File tag 行的 FR、NFR、SC 編號,多個用、分隔;另一份文件的引用用;接在後面}}

- [ ] T{{三位數任務編號}} 🔴 /bdd Red:在 `{{Step Definition 檔的路徑,多個用、分隔}}` 寫這個檔的 Step Definition;{{會被做到的案例 ID,用、分隔}} 都會被 T{{做到它們的任務編號}} 做到({{做到它們的檔案與程式路徑}}),{{整個檔或哪幾個 Scenario}}寫成對照組:每個 Scenario 先執行確認通過,再暫時放入第一種錯誤實作確認斷言失敗後撤回({{每個案例 ID 與它的第一種錯誤實作}})
- [ ] T{{下一個任務編號}} 🟢 /bdd Green:這個檔由 T{{做到它的任務編號}} 做到,確認 `{{實作檔的路徑}}` 不需要為它改程式碼;紅燈時若有 Scenario 其實沒有通過,才在 `{{實作檔的路徑}}` 只寫讓它通過的程式碼
- [ ] T{{下一個任務編號}} 🔵 /bdd Refactor:範圍限 `{{重構限定的程式碼目錄,多個用、分隔}}`

---

## Phase {{phase 序號}}: `features/acceptance/{{Feature 檔名}}.feature`

- **Endpoint**:跨端點({{跨端點怎麼跑,例如真的瀏覽器接真的後端}})
- **Story**:{{這個檔的旅程涵蓋的故事,用、分隔}}({{優先順序,例如 P1}})
- **Runner**:`{{〈端點〉表跨端點「本功能」的指令,路徑換成這個檔}}`
- ⚙ `{{介面規格檔的路徑}}` § {{這個檔的旅程用到的介面元素,多個用、分隔;另一個規格檔的引用用;接在後面}}
- 📎 `spec.md` § {{每個故事的獨立測試段落名,多個用、分隔}}

- [ ] T{{三位數任務編號}} 🔴 /bdd Red:在 `{{旅程 Step Definition 的資料夾}}` 照 `features/acceptance/dsl.md` 的句型寫這個檔的 Step Definition,每個 Scenario 都有紅燈證據
- [ ] T{{下一個任務編號}} 🟢 /bdd Green:在 `{{實作檔的路徑,多個用、分隔}}` 讓這個檔全綠
- [ ] T{{下一個任務編號}} 🔵 /bdd Refactor:範圍限 `{{重構限定的程式碼目錄,多個用、分隔}}`

**Checkpoint**: 〈端點〉表每一列的「本功能」與「先前功能的回歸」都全綠

---

## Phase {{phase 序號}}: NFR 重構

**Purpose**: 所有 Feature File 都綠之後,逐條看 `spec.md` 的 NFR,判斷既有程式有沒有 Feature File 與量測都擋不住的缺口;每條都寫出判斷與證據,有缺口的才排 🔵 NFR 重構任務

| NFR | 判斷 | 任務 |
|---|---|---|
| {{NFR 編號}}({{NFR 的摘要}}) | {{沒有缺口或有缺口}}:{{判斷的證據:程式的哪裡、哪個 Scenario 或量測擋得住,或為什麼都擋不住}} | {{補這個缺口的 🔵 NFR 重構任務編號,沒有缺口寫 —}} |

- [ ] T{{三位數任務編號}} 🔵 NFR 重構:在 `{{要改的檔}}` {{要怎麼重構才補上缺口}};每改一小步執行〈端點〉表每一列的「本功能」與「先前功能的回歸」,變紅就撤回那一步。重構完驗證:{{暫時放回缺口的做法}},執行 `{{只跑證明缺口補上的 Scenario 的指令}}` 確認失敗,撤回後再執行一次確認通過(依賴 T{{最後一個 Feature File phase 的 🔵 任務編號}})
  - 📎 `spec.md` § {{這個任務補的 NFR 編號}}

**Checkpoint**: 〈端點〉表每一列的「本功能」與「先前功能的回歸」都全綠;判斷表每一條 NFR 都寫了判斷與證據

---

## Phase {{phase 序號}}: 全域測試區

**Purpose**: 照 `spec.md` 的 SC 與 NFR 量測跨故事的成功標準;只放 📏 量測,量的是 NFR 重構之後的程式

- **不排量測的 SC、NFR**:{{不排量測的 SC、NFR 編號與由哪個 Feature File 的哪個案例驗證,沒有寫「無」}};只能人工量的:{{只能人工量的 SC、NFR 編號,沒有寫「無」}}

- [ ] T{{三位數任務編號}} 📏 量測:{{照 spec.md 與 plan.md 寫的樣本、環境與門檻自動量測,含要記下的數字與門檻比較、結果寫到哪個檔、照抄的護欄與判定者,路徑用反引號包住}}
  - 🧪 `spec.md` § {{這個任務量的 SC、NFR 編號,多個用、分隔}}
  - 📎 `plan.md` § {{量測護欄所在的段落名}}

**Checkpoint**: `{{量測紀錄的路徑}}` 每一項都寫了數字與是否過門檻,沒過的列為待決問題
