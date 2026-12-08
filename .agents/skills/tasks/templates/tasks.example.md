# Tasks: 房內即時聊天

**Input**: `specs/plans/002-in-game-chat/` 的設計文件(這次的 Plan),與 `specs/truth/` 裡 `truth-changes.md` 登記的檔

**Prerequisites**: plan.md、spec.md、research.md、truth-changes.md、`features/acceptance/` 的總驗收、`specs/truth/techstack.md`、清單登記的 Feature Files 與各端點的 dsl.md、specs/truth/contracts/game.asyncapi.yaml、ui/room.html、ui/game.html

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
| E1 前端畫面與互動 | `frontend/` | `cd frontend && npx bddgen --tags "not @人工" && npx playwright test specs/truth/features/frontend` | `cd frontend && npx bddgen && npx playwright test`(Truth 前端的全部 Feature File) | `frontend/` |
| E2 後端 WebSocket 訊息協定 | `backend/` | `cd backend && uv run behave --tags="not @人工" ../specs/truth/features/backend` | `cd backend && uv run behave`(Truth 後端的全部 Feature File) | `backend/` |
| 跨端點 | `acceptance/` | `cd frontend && npx bddgen -c playwright.acceptance.config.ts --tags "not @人工" && npx playwright test -c playwright.acceptance.config.ts specs/plans/002-in-game-chat/features/acceptance` | 無(各次迭代的 acceptance 只在那次迭代的 Acceptance Gate 跑,不進回歸) | `frontend/` |

- **呼叫關係**:E1 → E2

### 依賴矩陣

| 消費端 phase | `features/backend/傳送訊息.feature` | `features/backend/訊息內容限制.feature` | `features/backend/對戰中聊天.feature` | `features/backend/房間關閉與聊天.feature` | `features/backend/離開與關房.feature` |
|---|---|---|---|---|---|
| `features/frontend/傳送與顯示訊息.feature` | 依賴:US1-AJ-03 的順序來自後端廣播 | 依賴:US1-AJ-04、US1-AJ-05 的「訊息太長」等提示由後端拒絕 | 不依賴:這個檔的 Scenario 都停在等待階段,沒有一例開始對局 | 不依賴:沒有一例有人離開或關房 | 不依賴:沒有一例有人離開 |
| `features/frontend/對戰中聊天.feature` | 依賴:前置「已傳訊息」要後端轉送聊天 | 不依賴:送出的訊息都在長度與內容限制內,走不到拒絕 | 依賴:對戰中送出的訊息要後端接受 | 不依賴:沒有一例有人離開或關房 | 不依賴:沒有一例有人離開 |
| `features/frontend/聊天區的開放與關閉.feature` | 依賴:US2-AJ-04 的前置「甲 已傳訊息」要後端轉送聊天 | 不依賴:送出的訊息都在長度與內容限制內,走不到拒絕 | 依賴:US2-AJ-01 在對局開始後傳訊息 | 依賴:US2-AJ-04 要同房號重開的新房聊天紀錄是空的,即 US2-BE-08 | 依賴:US2-AJ-02 對手離開後聊天區關閉,要後端通知房間關閉 |


## 影響

| 被波及的 Feature File | 來自哪一列變更 | 類別 | 意思會變的 Rule | 去處 |
|---|---|---|---|---|
| `features/backend/進入房間.feature` | `features/backend/dsl.md` § 列舉值「原因」 | 跟著改實作:第 54 行 Scenario Outline(Rule「房號不是 4 位數字時必須被拒絕」)斷言拒絕原因是 "房號格式不符",改掉的就是這個原因 | — | Phase 3 |

可能波及:1 個檔(`features/backend/開始對局.feature`),不逐列判讀

追不到:0 項

---

## Phase 1: Setup (Shared Infrastructure)

- [ ] T001 在 `frontend/playwright.acceptance.config.ts` 加上這次迭代的專案 `002-旅程`:features 指到 `../specs/plans/002-in-game-chat/features/acceptance/*.feature`,steps 指到 `src/steps/旅程/`;`npx bddgen -c playwright.acceptance.config.ts` 不報錯
  - 📎 `plan.md` § Project Structure

---

## Phase 2: `features/backend/傳送訊息.feature`

- **Endpoint**:E2 後端 WebSocket 訊息協定
- **範圍**:ADD (整個檔)
- **Story**:US1(P1)🎯 MVP
- **Runner**:`cd backend && uv run behave --tags="not @人工" ../specs/truth/features/backend/傳送訊息.feature`
- ⚙ `specs/truth/contracts/game.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`、`components.schemas.Chat`、`components.schemas.Chatted`
- 📎 `spec.md` § FR-001、FR-003

- [ ] T002 🔴 /bdd Red:在 `backend/features/steps/聊天/傳送訊息.py`(新檔)、`backend/features/steps/聊天/收到訊息.py`(新檔) 寫這個檔的 Step Definition(When「"{玩家}" 傳訊息 "{內容}"」、Then「"{玩家們}" 收到 "{身分}" 的聊天訊息 "{內容}"」),每個 Scenario 都有紅燈證據
- [ ] T003 🟢 /bdd Green:在 `src/room.ts` 讓這個檔全綠
- [ ] T004 🔵 /bdd Refactor:範圍限 `src/`、`backend/features/steps/`

---

## Phase 3: `features/backend/訊息內容限制.feature`

- **Endpoint**:E2 後端 WebSocket 訊息協定
- **範圍**:ADD (整個檔)
- **Story**:US1(P1)
- **Runner**:`cd backend && uv run behave --tags="not @人工" ../specs/truth/features/backend/訊息內容限制.feature`
- ⚙ `specs/truth/contracts/game.asyncapi.yaml` § `operations.receiveChat`、`operations.sendError`、`components.schemas.Error`
- 📎 `spec.md` § FR-002、NFR-003;`specs/truth/features/backend/dsl.md` § 列舉值「原因」

- [ ] T005 🔴 /bdd Red:在 `backend/features/steps/聊天/傳送訊息.py`(新檔,T002 建立)、`backend/features/steps/聊天/_聊天_內容寫法.py`(新檔) 寫這個檔的 Step Definition,每個 Scenario 都有紅燈證據;列舉值「原因」多了「訊息不可空白」「訊息太長」,`backend/features/steps/共用/_共用_列舉.py` 的原因對照跟著加
- [ ] T006 🟢 /bdd Green:在 `src/room.ts`、`src/server.ts` 讓這個檔全綠,直到 phase 的 Runner 與被波及的 `specs/truth/features/backend/進入房間.feature` 全綠
- [ ] T007 🔵 /bdd Refactor:範圍限 `src/`、`backend/features/steps/`

---

## Phase 4: `features/frontend/傳送與顯示訊息.feature`

- **Endpoint**:E1 前端畫面與互動
- **範圍**:ADD (整個檔)
- **Story**:US1(P1)
- **Runner**:`cd frontend && npx bddgen --tags "not @人工" && npx playwright test specs/truth/features/frontend/傳送與顯示訊息`
- ⚙ `specs/truth/contracts/game.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`;`ui/room.html` § `#chat`、`#chat-log`、`#chat-form`、`#chat-input`、`#chat-send`、`#chat-status`、`[data-state="normal"]`、`[data-state="empty"]`、`[data-state="toolong"]`;`ui/game.html` § `#chat`、`#chat-log`、`#chat-form`、`#chat-input`、`#chat-send`、`#chat-status`、`[data-state="normal"]`、`[data-state="empty"]`、`[data-state="toolong"]`
- 📎 `spec.md` § FR-002、FR-003、NFR-003

- [ ] T008 🔴 /bdd Red:在 `frontend/src/steps/聊天/傳送訊息.ts`(新檔)、`frontend/src/steps/聊天/聊天紀錄.ts`(新檔)、`frontend/src/steps/聊天/文字檢查.ts`(新檔) 寫這個檔的 Step Definition,每個 Scenario 都有紅燈證據
- [ ] T009 🟢 /bdd Green:在 `public/index.html` 讓這個檔全綠
- [ ] T010 🔵 /bdd Refactor:範圍限 `public/`、`frontend/src/steps/`

---

## Phase 5: `features/frontend/對戰中聊天.feature`

- **Endpoint**:E1 前端畫面與互動
- **範圍**:ADD (整個檔)
- **Story**:US2(P1)
- **Runner**:`cd frontend && npx bddgen --tags "not @人工" && npx playwright test specs/truth/features/frontend/對戰中聊天`
- ⚙ `specs/truth/contracts/game.asyncapi.yaml` § `operations.receiveChat`;`ui/game.html` § `#chat-form`、`#chat-log`(對戰中送出與顯示)
- 📎 `spec.md` § FR-004、NFR-001

- [ ] T011 🔴 /bdd Red:在 `frontend/src/steps/對局/猜測.ts`、`frontend/src/steps/聊天/傳送訊息.ts`(新檔,T008 建立) 寫這個檔的 Step Definition,每個 Scenario 都有紅燈證據
- [ ] T012 🟢 /bdd Green:在 `public/index.html` 讓這個檔全綠
- [ ] T013 🔵 /bdd Refactor:範圍限 `public/`、`frontend/src/steps/`

---

## Phase 6: `features/backend/對戰中聊天.feature`

- **Endpoint**:E2 後端 WebSocket 訊息協定
- **範圍**:ADD (整個檔)
- **Story**:US2(P1)
- **Runner**:`cd backend && uv run behave --tags="not @人工" ../specs/truth/features/backend/對戰中聊天.feature`
- ⚙ `specs/truth/contracts/game.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`
- 📎 `spec.md` § FR-004、SC-003

- [ ] T014 🔴 /bdd Red:在 `backend/features/steps/聊天/傳送訊息.py`(新檔,T002 建立)、`backend/features/steps/聊天/對局不受影響.py`(新檔) 寫這個檔的 Step Definition;US2-BE-01、US2-BE-02、US2-BE-04 都會被 T003 做到(room.ts 的聊天廣播不看輪次、不碰猜測紀錄),整個檔寫成對照組:每個 Scenario 先執行確認通過,再暫時放入第一種錯誤實作確認斷言失敗後撤回(US2-BE-01:只在輪到自己時接受聊天;US2-BE-02:收到聊天就換輪;US2-BE-04:把聊天寫進猜測紀錄)
- [ ] T015 🟢 /bdd Green:這個檔由 T003 做到,確認 `src/room.ts` 不需要為它改程式碼;紅燈時若有 Scenario 其實沒有通過,才在 `src/room.ts` 只寫讓它通過的程式碼
- [ ] T016 🔵 /bdd Refactor:範圍限 `src/`、`backend/features/steps/`

---

## Phase 7: `features/backend/房間關閉與聊天.feature`

- **Endpoint**:E2 後端 WebSocket 訊息協定
- **範圍**:ADD (整個檔)
- **Story**:US2(P1)
- **Runner**:`cd backend && uv run behave --tags="not @人工" ../specs/truth/features/backend/房間關閉與聊天.feature`
- ⚙ `specs/truth/contracts/game.asyncapi.yaml` § `operations.receiveChat`、`operations.sendError`
- 📎 `spec.md` § FR-005、NFR-002

- [ ] T017 🔴 /bdd Red:在 `backend/features/steps/房間/離開房間.py`、`backend/features/steps/房間/進入房間.py`、`backend/features/steps/聊天/情境結束檢查.py`(新檔) 寫這個檔的 Step Definition,每個 Scenario 都有紅燈證據
- [ ] T018 🟢 /bdd Green:在 `src/room.ts` 讓這個檔全綠
- [ ] T019 🔵 /bdd Refactor:範圍限 `src/`、`backend/features/steps/`

---

## Phase 8: `features/backend/離開與關房.feature`

- **Endpoint**:E2 後端 WebSocket 訊息協定
- **範圍**:MODIFY Rule「有人離開後房間關閉,留下的人不能繼續猜測與聊天」(原「有人離開後房間關閉,留下的人不能繼續」)
- **Story**:US2(P1)
- **Runner**:`cd backend && uv run behave --tags="not @人工" ../specs/truth/features/backend/離開與關房.feature`
- ⚙ `specs/truth/contracts/game.asyncapi.yaml` § `operations.receiveChat`、`operations.sendError`(房間關閉後的 `NOT_IN_ROOM`)
- 📎 `spec.md` § FR-005、CH-001;`specs/truth/features/backend/dsl.md` § 句型「"{玩家}" 已離開」

- [ ] T020 🔴 /bdd Red:在 `backend/features/steps/房間/離開房間.py`、`backend/features/steps/聊天/傳送訊息.py`(新檔,T002 建立) 寫這個檔這次範圍的 Step Definition(`@002-US2-BE-09`),每個 Scenario 都有紅燈證據;句型「"{玩家}" 已離開」改了,`backend/features/steps/房間/離開房間.py` 裡照舊定義等待 `left` 通知的步驟跟著改
- [ ] T021 🟢 /bdd Green:在 `src/room.ts` 讓這個檔全綠
- [ ] T022 🔵 /bdd Refactor:範圍限 `src/`、`backend/features/steps/`

---

## Phase 9: `features/frontend/聊天區的開放與關閉.feature`

- **Endpoint**:E1 前端畫面與互動
- **範圍**:ADD (整個檔)
- **Story**:US1、US2(P1)
- **Runner**:`cd frontend && npx bddgen --tags "not @人工" && npx playwright test specs/truth/features/frontend/聊天區的開放與關閉`
- ⚙ `specs/truth/contracts/game.asyncapi.yaml` § `operations.sendChatted`;`ui/room.html` § `[data-state="locked"]`(聊天區等待對手)
- 📎 `spec.md` § FR-001、FR-005、NFR-001、NFR-002

- [ ] T023 🔴 /bdd Red:在 `frontend/src/steps/聊天/聊天區.ts`(新檔)、`frontend/src/steps/房間/離開房間.ts`、`frontend/src/steps/房間/進入房間.ts` 寫這個檔的 Step Definition,每個 Scenario 都有紅燈證據
- [ ] T024 🟢 /bdd Green:在 `public/index.html` 讓這個檔全綠
- [ ] T025 🔵 /bdd Refactor:範圍限 `public/`、`frontend/src/steps/`

> US2-AJ-03 帶 `@人工`,不排任務;Runner 已排除它,由 `/implement` 的完成報告列為待人工驗證

---

## Phase 10: `features/frontend/配對並開始對局.feature`

- **Endpoint**:E1 前端畫面與互動
- **範圍**:DELETE Rule「等待對手時,房間畫面只顯示房號與玩家」
- **Runner**:`cd frontend && npx bddgen --tags "not @人工" && npx playwright test specs/truth/features/frontend/配對並開始對局`
- 📎 `spec.md` § CH-002

- [ ] T026 🗑 移除:刪掉 `frontend/src/steps/房間/進入房間.ts` 裡斷言房間畫面沒有聊天區的 Step Definition;句型「房間畫面只顯示房號與玩家」`shared_sentences` 沒有其他 Rule 在用,`public/index.html` 沒有只為它存在的程式

---

## Phase 11: `features/acceptance/房內聊天.feature`

- **Endpoint**:跨端點(真的瀏覽器接真的後端)
- **Story**:US1、US2(P1)
- **Runner**:`cd frontend && npx bddgen -c playwright.acceptance.config.ts --tags "not @人工" && npx playwright test -c playwright.acceptance.config.ts specs/plans/002-in-game-chat/features/acceptance/房內聊天`
- ⚙ `specs/truth/contracts/game.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`
- 📎 `spec.md` § 使用者故事 1 獨立測試、使用者故事 2 獨立測試

- [ ] T027 🔴 /bdd Red:在 `frontend/src/steps/旅程/` 照 specs/truth/features/frontend/dsl.md(只讀的規格檔,不加反引號)的句型與「展開說明」002 那一節的換法寫這個檔的 Step Definition,每個 Scenario 都有紅燈證據
- [ ] T028 🟢 /bdd Green:在 `src/room.ts`、`public/index.html` 讓這個檔全綠
- [ ] T029 🔵 /bdd Refactor:範圍限 `frontend/src/steps/旅程/`

**Checkpoint**: 〈端點〉表每一列的「資料夾 Runner」與「回歸」都全綠

---

## Phase 12: NFR 重構

**Purpose**: 所有 Feature File 都綠之後,逐條看 `spec.md` 的 NFR,判斷既有程式有沒有 Feature File 與量測都擋不住的缺口;每條都寫出判斷與證據,有缺口的才排 🔵 NFR 重構任務

| NFR | 判斷 | 任務 |
|---|---|---|
| NFR-001(1 秒內出現在對方畫面) | 沒有缺口:廣播走同一條 WebSocket、沒有輪詢;T031 量測 | — |
| NFR-002(只存在記憶體,房間關閉即刪除) | 沒有缺口:`src/room.ts` 的 `Lobby.closeRoom` 關房時刪除,沒有寫檔或資料庫;US2-BE-08 已驗 | — |
| NFR-003(純文字顯示) | 有缺口:T024 為了 US2-AJ-04 寫的 `renderChat`,以 `innerHTML` 拼接訊息重建整份聊天紀錄;US1-AJ-07 只驗送出當下經過 `addChat` 的畫面,沒有任何 Scenario 在含 HTML 的訊息之後觸發重建,T032(SC-002)也只量送出當下,Feature File 與量測都擋不住 | T030 |

- [ ] T030 🔵 NFR 重構:在 `public/index.html` 讓 `renderChat` 逐則呼叫 `addChat`,訊息文字只經過 `addChat` 以 `textContent` 寫入,拿掉 `renderChat` 以 `innerHTML` 拼接訊息的寫法;每改一小步執行〈端點〉表每一列的「資料夾 Runner」與「回歸」,變紅就撤回那一步。重構完驗證:暫時把 `addChat` 的 `textContent` 改成 `innerHTML`,執行 `cd frontend && npx bddgen --tags "@US1-AJ-07" && npx playwright test specs/truth/features/frontend/傳送與顯示訊息` 確認失敗,撤回後再執行一次確認通過(依賴 T029)
  - 📎 `spec.md` § NFR-003

**Checkpoint**: 〈端點〉表每一列的「資料夾 Runner」與「回歸」都全綠;判斷表每一條 NFR 都寫了判斷與證據

---

## Phase 13: 全域測試區

**Purpose**: 照 `spec.md` 的 SC 與 NFR 量測跨故事的成功標準;只放 📏 量測,量的是 NFR 重構之後的程式

- **不排量測的 SC、NFR**:NFR-002(由 `features/backend/房間關閉與聊天.feature` 的 US2-BE-08 驗證)、NFR-003(由 `features/frontend/傳送與顯示訊息.feature` 的 US1-AJ-07 驗證,缺口由 T030 補上);只能人工量的:無

- [ ] T031 📏 量測:撰寫 `scripts/measure_chat.ts`(session 暫存區用,量完不進 repo),以 Playwright 開兩個獨立 context 進同一房號,在等待階段與對戰階段各互傳至少 1 則訊息,記下每則從送出到對方畫面出現的毫秒數與雙方畫面的內容、發話者、順序,和門檻(雙方一致 100%、每則 ≤ 1000 ms)比較,結果寫進 `specs/plans/002-in-game-chat/measurements.md`;只啟動本機 `bun run src/server.ts` 子行程(`PORT=0`、`GUESS_DEBUG=1`),不連 `http://192.168.1.50:3000` 或外部服務;判定者:Claude(使用者尚未複核)
  - 🧪 `spec.md` § SC-001、NFR-001
  - 📎 `specs/truth/techstack.md` § 量測護欄
- [ ] T032 📏 量測:撰寫 `scripts/chat_cases.ts`,以空白、全空白、200 字、201 字、含 HTML 標籤的測試集各送一次,記下被接受與被拒絕的判定是否都符合預期、含 HTML 標籤的訊息是否顯示為原文,正確率和門檻(100%)比較,結果寫進 `specs/plans/002-in-game-chat/measurements.md`;只對本機 `bun run src/server.ts` 送;判定者:腳本比對預期值
  - 🧪 `spec.md` § SC-002
  - 📎 `specs/truth/techstack.md` § 量測護欄
- [ ] T033 📏 量測:撰寫 `scripts/chat_isolation.ts`,同一組猜測序列穿插聊天與不聊天各跑一次,比對猜測紀錄與勝負結果,差異數和門檻(0)比較,結果寫進 `specs/plans/002-in-game-chat/measurements.md`;只對本機 `bun run src/server.ts` 送;判定者:腳本比對兩次的紀錄
  - 🧪 `spec.md` § SC-003
  - 📎 `specs/truth/techstack.md` § 量測護欄

**Checkpoint**: `specs/plans/002-in-game-chat/measurements.md` 每一項都寫了數字與是否過門檻,沒過的列為待決問題
