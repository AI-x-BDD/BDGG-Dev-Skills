# Tasks: {{功能名稱}}

**Input**: `{{Plan 資料夾相對於專案根目錄的路徑}}/` 的設計文件(這次的 Plan),與 `specs/truth/` 裡 `truth-changes.md` 登記的檔

**Prerequisites**: plan.md、spec.md、research.md、truth-changes.md、`features/acceptance/` 的總驗收、`specs/truth/techstack.md`、清單登記的 Feature Files 與各端點的 dsl.md、{{這次用到的規格檔與原型,Truth 的寫 specs/truth/ 起的路徑、Plan 的寫相對於 Plan 的路徑,用、分隔}}

**Tests**: 以 Feature File 為單位。`truth-changes.md` 登記的每個 Feature File(在 `specs/truth/features/<端點>/`)與這次 Plan 的每個總驗收檔(`features/acceptance/`)自成一個 phase,固定三個任務:🔴 Red、🟢 Green、🔵 Refactor;這次範圍的 Scenario 一個一個走,交給 `/bdd`。整個檔新增的,範圍是整個檔;既有的檔,🔴 只做這次新增或修改的 Example(帶這次 plan 編號的標籤),🟢 與 🔵 仍然要整個檔全綠。清單裡 DELETE 的 Rule 或整個檔排 🗑 移除。

**Organization**: Setup 之後,這次範圍的每個 Feature File 一個 phase。同一個 Endpoint 裡的先後:〈端點〉的依賴矩陣那一列沒有任何「依賴」的檔排最前;有依賴的,照它依賴的 Feature File 在各自車道裡最晚排第幾個,越早湊齊的排越前;湊齊的時間相同時,再照使用者故事的優先順序。phase 編號只代表位置:同一個 Endpoint 的編號先後就是執行順序,不同 Endpoint 之間的編號先後不代表誰先做,執行順序看依賴矩陣。只有 🗑 移除的 phase 排在同一個 Endpoint 的最後。`features/acceptance/` 的檔排在所有端點檔之後;橫跨幾個故事的檔,Story 欄寫出全部故事。所有 Feature File 之後是 NFR 重構 phase,最後是只放 📏 量測的全域測試區。

## Format

- **phase 標題**:Feature File 的路徑:端點的檔照 `truth-changes.md`「Truth 檔」欄寫成 `features/<端點>/<檔名>.feature`(檔在 `specs/truth/` 底下),總驗收寫成 `features/acceptance/<檔名>.feature`(檔在這個 Plan 底下);底下寫這個 phase 共用的資訊,三個任務不再重複:
  - **Endpoint**:這個檔屬於哪個端點(〈端點〉表的第一欄);`features/acceptance/` 的檔寫「跨端點」
  - **範圍**:照抄 `truth-changes.md` 在這個檔的每一列,寫成「動作 元素」,多列用;分隔;整個檔新增的寫 `ADD (整個檔)`;總驗收的 phase 不寫
  - **Story**:這個檔的案例所屬的使用者故事與優先順序,橫跨幾個故事寫 `US1、US2`
  - **Runner**:只執行這個檔(整個檔)的指令,照〈端點〉表「資料夾 Runner」那一欄的寫法換成這個檔的路徑;整個檔被刪掉的 phase 不寫
  - ⚙:這個檔要做出來或測到的介面元素,至少照 dsl.md「介面來源」表正式欄的規格錨點寫;Truth 的檔寫成從專案根目錄起的路徑(`specs/truth/contracts/…`、`specs/truth/data/…`),這次 Plan 的原型寫成相對於 Plan 的路徑(`ui/…`);`truth-changes.md` 在契約與資料檔登記的每一列,都要出現在某個 phase 的 ⚙;沒有規格檔的端點(plan.md〈分析波段〉這個端點的每一步都是「無合適的 planner」,acceptance 則是每個端點都是)只寫一行 `⚙ 無(<理由>)`
  - 📎:要對照的依據,取自 Feature File 帶這次 plan 編號的 tag(`@<plan 編號>-FR-`、`-NFR-`、`-SC-`,寫的時候去掉前綴)、`truth-changes.md` 在這個檔每一列依據的 CH,以及 `research.md` § R、`plan.md` § Q;清單改到這個端點 dsl.md 的既有定義時,寫 `specs/truth/features/<端點>/dsl.md` § 清單的元素;Endpoint 在 plan.md 有設計文件(〈分析波段〉design-plan 那一步在 Documentation 樹的產出)時,有 🔴🟢🔵 的 phase 再寫 `specs/truth/design/<端點短名>.md` § 這個檔走到的流程與模組(`流程 流N`、`模組 模N`),這個檔不走設計裡任何流程時改在 phase 層寫一行 `- **設計**:無(<理由>)`
- **此刻應綠範圍**:〈端點〉表這個 Endpoint 的「回歸」,扣掉這次同一個 Endpoint 還有任務沒勾的其他 phase 的 Feature File(Truth 在規劃時就改好了,那些檔這次的 Example 要等它的 phase 做完才會綠),加上這個 phase 的 Feature File;清單由 `/implement` 依勾選狀態算出
- **Feature File phase 的完成條件**:🟢 做完時 Runner 全綠(整個檔,既有的 Scenario 不能被改壞),〈影響〉表去處是這個 phase、類別是「跟著改實作」(含相容擴充)的被波及檔也全綠;🔵 與 🗑 的每一步與結束時,此刻應綠範圍全綠。和這不一樣的 phase 才另寫 Checkpoint
- **任務**:`[ID] [步驟] Description`,編號從 T001 起連號
  - 🔴 `/bdd Red`:寫出 Step Definition 檔,以及這個 phase 是同一條車道第一個用到的新句型(`new_sentences`)原文;對這次範圍裡每個還沒做的 Scenario 依序呼叫 `/bdd Red`,直到每個 Scenario 都有紅燈證據(Scenario 的 Given 要靠同一個檔前面的 Scenario 🟢 之後才成立時,`/implement` 會把 🔴 與 🟢 交錯著做,兩個任務照樣各勾各的);既有的檔寫出這次範圍的 `@案例ID`,dsl.md 改到既有定義時寫出要跟著改的既有 Step Definition 檔;已經被既有程式或同一個 Endpoint 前面的 phase 做到的 Scenario,列出 `@案例ID` 與做到它的位置(任務編號,或不加反引號的檔名與函式),寫成對照組;反引號包起來的程式與 Step Definition 路徑只寫這個 phase 要改的檔,沿用前面任務寫好的寫 `沿用 T<編號>`,不寫路徑;反引號的路徑一律從專案根目錄寫起(規格檔也是,例如 `specs/truth/features/backend/dsl.md`),此刻還不存在、這個 phase 才新增的檔在路徑後面緊接寫 `(新檔)`
  - 🟢 `/bdd Green`:寫出要改的實作檔;對這次範圍的每個 Scenario 依序呼叫 `/bdd Green`,只寫剛好讓它通過的程式碼,直到 Runner 與〈影響〉表指到這個 phase 的被波及檔全綠;有被波及檔時寫出它們的路徑;反引號路徑的寫法同 🔴
  - 🔵 `/bdd Refactor`:呼叫一次 `/bdd Refactor`,在此刻應綠範圍全綠下整理重構清單,每改一小步執行此刻應綠範圍,變紅就撤回那一步;任務裡只寫重構的範圍
  - 🗑 移除:清單在這個檔有 DELETE、這個檔 MODIFY 的 Rule 留下孤兒句型(`orphan_sentences`),或這個 phase 的 📎 寫到 dsl.md 刪掉的定義(`removed_definitions`)時排在這個 phase 的最後(這次範圍的 Scenario 都帶 `@人工` 的檔留下孤兒句型時,phase 只有這個 🗑);寫出要刪的 Step Definition 檔與不再需要的實作檔,還有人用的句型取自 `find_truth_impact.py` 的 `shared_sentences`,寫出誰在用、留著不刪;每刪一步執行此刻應綠範圍,變紅就撤回那一步
  - 🔵 NFR 重構:所有 Feature File 都綠之後,為了補上某條 NFR 的缺口重構既有程式;📎 指到那條 NFR,寫出要改的檔,以及重構完由哪個 Scenario 證明缺口補上了
  - 📏 量測:照 spec.md 的 SC、NFR 自動量測(腳本或瀏覽器自動化),記下數字與門檻比較;護欄與判定者照抄 `specs/truth/techstack.md` § 量測護欄;🧪 指到它量的 SC、NFR
  - 需要人工判定的事不排任務,免得開發流程卡在等人:`@人工` 案例由「資料夾 Runner」的指令排除,和只能人工量的 SC、NFR 一起由 `/implement` 的完成報告列為待人工驗證
  - 不標步驟的只限 Setup 的四類:工具鏈設定、原樣複製 Plan 的規格檔、CI 設定、退役已交付 Plan 的 acceptance
- **怎麼排**:
  - 同一個 Endpoint 的 phase 依編號串行,它們共用同一批實作檔
  - 不同 Endpoint 的 phase 可以平行;依賴矩陣填「依賴」的,等那一欄的 Feature File 的 phase 做完才開始
  - 跨端點的 phase 等所有 Endpoint 的 phase 都做完、驗收過才開始
  - phase 裡照編號一次做一個任務,後一個依賴前一個

## 端點

| Endpoint | `features/` 資料夾 | 資料夾 Runner(排除 `@人工`) | 回歸(不排除 `@人工`) | 測試支援資料夾 |
|---|---|---|---|---|
| {{E 編號與端點名稱,照 plan.md 端點盤點}} | `{{specs/truth/features/ 底下的端點資料夾}}/` | `{{只跑這個端點資料夾的指令,帶 --tags "not @人工",以 specs/truth/features/端點資料夾 結尾}}` | `{{這個端點回歸測試的指令,跑 specs/truth/features/端點資料夾 的全部 Feature File,不排除 @人工}}`({{這個指令涵蓋的範圍}}) | `{{這個 Endpoint 的 Step Definition 與測試支援檔所在的資料夾,從專案根目錄寫起、以 / 結尾,照專案現有的檔寫、不從 Runner 的 cd 推;多個以、分隔;測試和產品碼分不出來時改寫「無」}}` |
| 跨端點 | `acceptance/` | `{{以 acceptance 專用的設定只跑這次 Plan 的 acceptance 資料夾的指令,帶 --tags "not @人工",以 Plan 資料夾/features/acceptance 結尾}}` | 無({{acceptance 不進回歸的說明}}) | `{{acceptance 的 Step Definition 與測試支援檔所在的資料夾,寫法同上}}` |

- **呼叫關係**:{{消費端 → 提供端的 E 編號,例如 E1 → E2:消費端的測試要靠提供端的行為才走得到;多組用、分隔,沒有就寫「無」並刪掉下面的依賴矩陣}}

### 依賴矩陣

| 消費端 phase | `features/{{提供端的資料夾}}/{{提供端這次有 phase 的 Feature 檔名,一個檔一欄}}.feature` |
|---|{{提供端每一欄各一個 ---,用 | 分隔}}|
| `features/{{消費端的資料夾}}/{{消費端有 🔴🟢🔵 的 phase 的 Feature 檔名,一個 phase 一列}}.feature` | {{依賴:用到它的哪個行為與案例 ID,或共用哪個檔;或 不依賴:這個 phase 這次範圍的每個 Scenario 為什麼都走不到它定義的行為}} |


## 影響

| 被波及的 Feature File | 來自哪一列變更 | 類別 | 意思會變的 Rule | 去處 |
|---|---|---|---|---|
| `features/{{端點資料夾}}/{{find_truth_impact 的 by_file 列出的 Feature 檔名}}.feature` | `{{造成它的那一列變更的 Truth 檔,相對於 specs/truth}}` § {{那一列變更的元素原文}} | {{跟著改實作:第 <N> 行 這個檔哪個 Example 斷言到改掉的部分(N 是那個 Example 關鍵字所在的行)、跟著改實作(相容擴充):這個檔的 Example 為什麼碰不到改掉的部分、意思會變、不受影響:理由,或 人工驗證(扣掉 @人工 沒有 Scenario 可跑)}} | {{意思會變時寫出期望結果不再成立的 Rule「標題」,用、分隔;其他類別寫 —}} | {{跟著改實作寫 Phase 序號(這個檔自己有 🟢 的 phase 時寫它自己的)、意思會變寫 plan.md 的 Q 題號、不受影響寫 —、人工驗證寫 完成報告}} |

可能波及:{{possible_files 的個數}} 個檔({{possible_files 的每個 Feature File 路徑,用反引號包住、用、分隔}}),不逐列判讀

追不到:{{unresolved_items 的個數}} 項
- `{{unresolved_items 那一項的 Truth 檔,相對於 specs/truth}}` § {{那一項的元素原文}}:{{讀過那個元素改了什麼之後的判讀:哪個任務負責跟著改既有的 Step Definition 或程式,或為什麼沒有既有測試受影響}}

---

## Phase 1: Setup (Shared Infrastructure)

- [ ] T{{三位數任務編號}} {{工具鏈設定、原樣複製 Plan 的規格檔或 CI 設定的內容與完成條件,路徑用反引號包住}}
  - 📎 `{{依據文件的路徑}}` § {{FR、NFR、SC、R、Q 編號或段落名,多個用、分隔}}
- [ ] T{{下一個任務編號}} 退役 `{{已交付 Plan 的資料夾名稱}}` 的 acceptance:從 `{{還寫著它的 acceptance 路徑的 runner 設定檔}}` 移除它的專案,刪掉只給它用的 `{{步驟資料夾}}`,Feature File 留在 Plan 不動;完成條件:`{{在 specs/ 以外搜尋它的 acceptance 路徑的指令}}` 沒有結果,而且 `{{各端點回歸的 dry-run 指令}}` 沒有未定義或重複定義的步驟({{沒有已交付 Plan 的 acceptance 還留在設定裡時刪掉這個任務}})
  - 📎 `spec.md` § {{這次 Plan 的任一使用者故事段落名}}

---

## Phase {{phase 序號}}: `features/{{端點資料夾}}/{{Feature 檔名}}.feature`

- **Endpoint**:{{〈端點〉表第一欄的 Endpoint}}
- **範圍**:{{照抄 truth-changes.md 在這個檔的每一列,寫成「動作 元素」,多列用;分隔;整個檔新增的寫 ADD (整個檔)}}
- **Story**:{{這個檔的案例所屬的故事,橫跨幾個故事寫 US1、US2}}({{優先順序,例如 P1}}){{P1 的第一個 phase 寫「🎯 MVP」,其他留空}}
- **Runner**:`{{〈端點〉表「資料夾 Runner」的指令,路徑換成這個檔}}`
- ⚙ `{{介面規格檔的路徑,Truth 的寫 specs/truth/ 起的路徑、Plan 的原型寫 ui/ 起的路徑}}` § {{dsl.md 介面來源表正式欄的規格錨點與這個檔做出或測到的元素,多個用、分隔;另一個規格檔的引用用;接在後面}}
- 📎 `spec.md` § {{Feature File 帶這次 plan 編號的 tag 的 FR、NFR、SC 編號(去掉前綴)與清單在這個檔依據的 CH,多個用、分隔;另一份文件的引用用;接在後面,Endpoint 有設計文件時接 `specs/truth/design/<端點短名>.md` § 這個檔走到的流程與模組}}

- [ ] T{{三位數任務編號}} 🔴 /bdd Red:在 `{{Step Definition 檔從專案根目錄起的路徑,多個用、分隔;還不存在的檔在反引號後面緊接寫 (新檔)}}` 寫這個檔的 Step Definition({{這個 phase 是車道裡第一個用到的新句型,寫成 Given、When 或 Then「句型原文」,多個用、分隔;沒有就刪掉這個括號}}),每個 Scenario 都有紅燈證據
- [ ] T{{下一個任務編號}} 🟢 /bdd Green:在 `{{實作檔從專案根目錄起的路徑,多個用、分隔;還不存在的檔在反引號後面緊接寫 (新檔)}}` 讓這個檔全綠
- [ ] T{{下一個任務編號}} 🔵 /bdd Refactor:範圍限 `{{重構限定的程式碼目錄,多個用、分隔}}`

> {{帶 @人工 的案例 ID}} 帶 `@人工`,不排任務;Runner 已排除它,由 `/implement` 的完成報告列為待人工驗證

---

## Phase {{phase 序號}}: `features/{{端點資料夾}}/{{整個檔或部分 Scenario 會被前面做到的 Feature 檔名}}.feature`

- **Endpoint**:{{〈端點〉表第一欄的 Endpoint}}
- **範圍**:{{照抄 truth-changes.md 在這個檔的每一列,寫成「動作 元素」,多列用;分隔;整個檔新增的寫 ADD (整個檔)}}
- **Story**:{{這個檔的案例所屬的故事,橫跨幾個故事寫 US1、US2}}({{優先順序,例如 P1}}){{P1 的第一個 phase 寫「🎯 MVP」,其他留空}}
- **Runner**:`{{〈端點〉表「資料夾 Runner」的指令,路徑換成這個檔}}`
- ⚙ `{{介面規格檔的路徑,Truth 的寫 specs/truth/ 起的路徑、Plan 的原型寫 ui/ 起的路徑}}` § {{dsl.md 介面來源表正式欄的規格錨點與這個檔做出或測到的元素,多個用、分隔;另一個規格檔的引用用;接在後面}}
- 📎 `spec.md` § {{Feature File 帶這次 plan 編號的 tag 的 FR、NFR、SC 編號(去掉前綴)與清單在這個檔依據的 CH,多個用、分隔;另一份文件的引用用;接在後面,Endpoint 有設計文件時接 `specs/truth/design/<端點短名>.md` § 這個檔走到的流程與模組}}

- [ ] T{{三位數任務編號}} 🔴 /bdd Red:在 `{{Step Definition 檔從專案根目錄起的路徑,多個用、分隔;還不存在的檔在反引號後面緊接寫 (新檔)}}` 寫這個檔的 Step Definition;{{會被做到的案例 ID,用、分隔}} 都會被 T{{做到它們的任務編號}} 做到({{做到它們的檔名與函式,不加反引號}}),{{整個檔或哪幾個 Scenario}}寫成對照組:每個 Scenario 先執行確認通過,再暫時放入第一種錯誤實作確認斷言失敗後撤回({{每個案例 ID 與它的第一種錯誤實作}})
- [ ] T{{下一個任務編號}} 🟢 /bdd Green:這個檔由 T{{做到它的任務編號}} 做到,確認 `{{實作檔的路徑}}` 不需要為它改程式碼;紅燈時若有 Scenario 其實沒有通過,才在 `{{實作檔的路徑}}` 只寫讓它通過的程式碼
- [ ] T{{下一個任務編號}} 🔵 /bdd Refactor:範圍限 `{{重構限定的程式碼目錄,多個用、分隔}}`

---

## Phase {{phase 序號}}: `features/{{端點資料夾}}/{{既有、這次只改到幾條 Rule 的 Feature 檔名}}.feature`

- **Endpoint**:{{〈端點〉表第一欄的 Endpoint}}
- **範圍**:{{照抄 truth-changes.md 在這個檔的每一列,寫成「動作 元素」,多列用;分隔}}
- **Story**:{{這次範圍的案例所屬的故事,橫跨幾個故事寫 US1、US2}}({{優先順序,例如 P1}})
- **Runner**:`{{〈端點〉表「資料夾 Runner」的指令,路徑換成這個檔}}`
- ⚙ `{{介面規格檔的路徑,Truth 的寫 specs/truth/ 起的路徑、Plan 的原型寫 ui/ 起的路徑}}` § {{這次範圍的 Scenario 做出或測到的元素,多個用、分隔;另一個規格檔的引用用;接在後面}}
- 📎 `spec.md` § {{這次範圍的 tag 的 FR、NFR、SC 編號(去掉前綴)與清單在這個檔依據的 CH,多個用、分隔}};`specs/truth/features/{{端點資料夾}}/dsl.md` § {{清單在這個端點 dsl.md 登記的 MODIFY、DELETE 元素原文,這個 phase 第一個用到它才寫,沒有就刪掉這個引用;Endpoint 有設計文件時再接 `specs/truth/design/<端點短名>.md` § 這個檔走到的流程與模組}}

- [ ] T{{三位數任務編號}} 🔴 /bdd Red:在 `{{Step Definition 檔從專案根目錄起的路徑,多個用、分隔;還不存在的檔在反引號後面緊接寫 (新檔)}}` 寫這個檔這次範圍的 Step Definition(`{{這次範圍的案例 ID,帶 plan 編號的前綴,多個用、分隔}}`),每個 Scenario 都有紅燈證據;{{dsl.md 改到的定義}}改了,`{{照舊定義寫、這個 phase 要跟著改的既有 Step Definition 檔,多個用、分隔}}` 裡{{哪些步驟}}跟著改{{另有同一條車道前面的 phase 已經改好的定義時,接著寫「;那個定義改了,照舊定義寫的步驟沿用 T 加任務編號」,不寫路徑;沒有就刪掉}}
- [ ] T{{下一個任務編號}} 🟢 /bdd Green:在 `{{實作檔從專案根目錄起的路徑,多個用、分隔;還不存在的檔在反引號後面緊接寫 (新檔)}}` 讓這個檔全綠,直到 phase 的 Runner 與被波及的 `specs/truth/features/{{端點資料夾}}/{{〈影響〉表去處是這個 phase、類別是跟著改實作的 Feature 檔名,多個用、分隔}}.feature` 全綠
- [ ] T{{下一個任務編號}} 🔵 /bdd Refactor:範圍限 `{{重構限定的程式碼目錄,多個用、分隔}}`

---

## Phase {{phase 序號}}: `features/{{端點資料夾}}/{{清單只登記了 DELETE 的 Feature 檔名}}.feature`

- **Endpoint**:{{〈端點〉表第一欄的 Endpoint}}
- **範圍**:{{照抄 truth-changes.md 在這個檔的每一列,寫成「動作 元素」,多列用;分隔}}
- **Runner**:`{{〈端點〉表「資料夾 Runner」的指令,路徑換成這個檔;整個檔被刪掉時刪掉這一行}}`
- 📎 `spec.md` § {{清單在這個檔依據的 CH,多個用、分隔}}

- [ ] T{{三位數任務編號}} 🗑 移除:刪掉 `{{要刪的 Step Definition 檔或實作檔的路徑,多個用、分隔}}` 裡{{只有被刪的 Rule 用到的 Step Definition 與不再需要的實作}};{{shared_sentences 列出的句型還有哪個 Feature File 在用、哪個 Step Definition 因此留著,shared_sentences 是空的就寫沒有其他 Rule 在用}}

---

## Phase {{phase 序號}}: `features/{{端點資料夾}}/{{這次範圍的 Scenario 都帶 @人工、留下孤兒句型的 Feature 檔名}}.feature`

- **Endpoint**:{{〈端點〉表第一欄的 Endpoint}}
- **範圍**:{{照抄 truth-changes.md 在這個檔的每一列,寫成「動作 元素」,多列用;分隔}}
- **Runner**:`{{〈端點〉表「資料夾 Runner」的指令,路徑換成這個檔}}`
- 📎 `spec.md` § {{清單在這個檔依據的 CH 與這次範圍的 tag 的 FR、NFR、SC 編號,多個用、分隔}}

- [ ] T{{三位數任務編號}} 🗑 移除:刪掉 `{{實作孤兒句型的 Step Definition 檔}}` 裡句型「{{orphan_sentences 的句型原文}}」的 Step Definition;`orphan_sentences` 列出它在這個端點已經沒有任何步驟用到

> {{帶 @人工 的案例 ID}} 帶 `@人工`,不排 🔴🟢🔵;Runner 已排除它,由 `/implement` 的完成報告列為待人工驗證

---

## Phase {{phase 序號}}: `features/acceptance/{{Feature 檔名}}.feature`

- **Endpoint**:跨端點({{跨端點怎麼跑,例如真的瀏覽器接真的後端}})
- **Story**:{{這個檔的旅程涵蓋的故事,用、分隔}}({{優先順序,例如 P1}})
- **Runner**:`{{〈端點〉表跨端點「資料夾 Runner」的指令,路徑換成這個檔}}`
- ⚙ `{{介面規格檔的路徑,Truth 的寫 specs/truth/ 起的路徑、Plan 的原型寫 ui/ 起的路徑}}` § {{這個檔的旅程用到的介面元素,多個用、分隔;另一個規格檔的引用用;接在後面}}
- 📎 `spec.md` § {{每個故事的獨立測試段落名,多個用、分隔}}

- [ ] T{{三位數任務編號}} 🔴 /bdd Red:在 `{{旅程 Step Definition 的資料夾}}` 照 specs/truth/features/{{旅程跑的那個端點資料夾}}/dsl.md(只讀的規格檔,不加反引號)的句型與「展開說明」這次迭代那一節的換法寫這個檔的 Step Definition,每個 Scenario 都有紅燈證據
- [ ] T{{下一個任務編號}} 🟢 /bdd Green:在 `{{實作檔從專案根目錄起的路徑,多個用、分隔;還不存在的檔在反引號後面緊接寫 (新檔)}}` 讓這個檔全綠
- [ ] T{{下一個任務編號}} 🔵 /bdd Refactor:範圍限 `{{重構限定的程式碼目錄,多個用、分隔}}`

**Checkpoint**: 〈端點〉表每一列的「資料夾 Runner」與「回歸」都全綠

---

## Phase {{phase 序號}}: NFR 重構

**Purpose**: 所有 Feature File 都綠之後,逐條看 `spec.md` 的 NFR,判斷既有程式有沒有 Feature File 與量測都擋不住的缺口;每條都寫出判斷與證據,有缺口的才排 🔵 NFR 重構任務

| NFR | 判斷 | 任務 |
|---|---|---|
| {{NFR 編號}}({{NFR 的摘要}}) | {{沒有缺口或有缺口}}:{{判斷的證據:程式的哪裡、哪個 Scenario 或量測擋得住,或為什麼都擋不住}} | {{補這個缺口的 🔵 NFR 重構任務編號,沒有缺口寫 —}} |

- [ ] T{{三位數任務編號}} 🔵 NFR 重構:在 `{{要改的檔}}` {{要怎麼重構才補上缺口}};每改一小步執行〈端點〉表每一列的「資料夾 Runner」與「回歸」,變紅就撤回那一步。重構完驗證:{{暫時放回缺口的做法}},執行 `{{只跑證明缺口補上的 Scenario 的指令}}` 確認失敗,撤回後再執行一次確認通過(依賴 T{{最後一個 Feature File phase 的 🔵 任務編號}})
  - 📎 `spec.md` § {{這個任務補的 NFR 編號}}

**Checkpoint**: 〈端點〉表每一列的「資料夾 Runner」與「回歸」都全綠;判斷表每一條 NFR 都寫了判斷與證據

---

## Phase {{phase 序號}}: 全域測試區

**Purpose**: 照 `spec.md` 的 SC 與 NFR 量測跨故事的成功標準;只放 📏 量測,量的是 NFR 重構之後的程式

- **不排量測的 SC、NFR**:{{不排量測的 SC、NFR 編號與由哪個 Feature File 的哪個案例驗證,沒有寫「無」}};只能人工量的:{{只能人工量的 SC、NFR 編號,沒有寫「無」}}

- [ ] T{{三位數任務編號}} 📏 量測:{{照 spec.md 寫的樣本、環境與門檻自動量測,含要記下的數字與門檻比較、結果寫到哪個檔,以及照抄 specs/truth/techstack.md § 量測護欄的護欄與「判定者:…」,路徑用反引號包住}}
  - 🧪 `spec.md` § {{這個任務量的 SC、NFR 編號,多個用、分隔}}
  - 📎 `specs/truth/techstack.md` § 量測護欄

**Checkpoint**: `{{量測紀錄的路徑}}` 每一項都寫了數字與是否過門檻,沒過的列為待決問題
