# Tasks: 房內即時聊天

**Input**: `specs/002-in-game-chat/` 的設計文件(本 spec package)

**Prerequisites**: plan.md、spec.md、research.md、techstack.md、`features/` 的 Feature Files 與各端點的 dsl.md、contracts/chat.asyncapi.yaml、prototype/room.html、prototype/game.html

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
| E1 前端畫面與互動 | `frontend/` | `cd frontend && npx bddgen --tags "not @人工" && npx playwright test specs/002-in-game-chat/features/frontend` | `cd frontend && npx bddgen && npx playwright test specs/001-online-guess-number-pvp/features/frontend`(001 前端) |
| E2 後端 WebSocket 訊息協定 | `backend/` | `cd backend && uv run behave --tags="not @人工" ../specs/002-in-game-chat/features/backend` | `cd backend && uv run behave ../specs/001-online-guess-number-pvp/features/backend`(001 後端) |
| 跨端點 | `acceptance/` | `cd frontend && npx bddgen --tags "not @人工" && npx playwright test specs/002-in-game-chat/features/acceptance` | 無(`frontend/playwright.config.ts` 沒有收 001 的 acceptance) |

---

## Phase 1: Setup (Shared Infrastructure)

- [ ] T001 把 spec package 的 `contracts/chat.asyncapi.yaml` 原樣複製到 repo 的 `docs/contracts/chat.asyncapi.yaml`,內容不改(打開確認過沒有相對路徑)
  - ⚙ `contracts/chat.asyncapi.yaml` § 全檔
  - 📎 `plan.md` § Project Structure

---

## Phase 2: `features/backend/傳送訊息.feature`

- **Endpoint**:E2 後端 WebSocket 訊息協定
- **Story**:US1(P1)🎯 MVP
- **Runner**:`cd backend && uv run behave --tags="not @人工" ../specs/002-in-game-chat/features/backend/傳送訊息.feature`
- ⚙ `contracts/chat.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`、`components.schemas.Chat`、`components.schemas.Chatted`
- 📎 `spec.md` § FR-001、FR-003

- [ ] T002 🔴 /bdd Red:在 `backend/features/steps/聊天/傳送訊息.py`、`backend/features/steps/聊天/收到訊息.py` 寫這個檔的 Step Definition,每個 Scenario 都有紅燈證據
- [ ] T003 🟢 /bdd Green:在 `src/room.ts` 讓這個檔全綠
- [ ] T004 🔵 /bdd Refactor:範圍限 `src/`、`backend/features/steps/`

---

## Phase 3: `features/backend/訊息內容限制.feature`

- **Endpoint**:E2 後端 WebSocket 訊息協定
- **Story**:US1(P1)
- **Runner**:`cd backend && uv run behave --tags="not @人工" ../specs/002-in-game-chat/features/backend/訊息內容限制.feature`
- ⚙ `contracts/chat.asyncapi.yaml` § `operations.receiveChat`、`operations.sendError`、`components.schemas.Error`
- 📎 `spec.md` § FR-002、NFR-003

- [ ] T005 🔴 /bdd Red:在 `backend/features/steps/聊天/傳送訊息.py`、`backend/features/steps/聊天/_聊天_內容寫法.py` 寫這個檔的 Step Definition,每個 Scenario 都有紅燈證據
- [ ] T006 🟢 /bdd Green:在 `src/room.ts`、`src/server.ts` 讓這個檔全綠
- [ ] T007 🔵 /bdd Refactor:範圍限 `src/`、`backend/features/steps/`

---

## Phase 4: `features/frontend/傳送與顯示訊息.feature`

- **Endpoint**:E1 前端畫面與互動
- **依賴**:`features/backend/傳送訊息.feature`(US1-AJ-03 的順序來自後端廣播)、`features/backend/訊息內容限制.feature`(US1-AJ-04、US1-AJ-05 的「訊息太長」等提示,是 acceptance dsl 的「前一個動作被拒絕」,由後端拒絕)
- **Story**:US1(P1)
- **Runner**:`cd frontend && npx bddgen --tags "not @人工" && npx playwright test specs/002-in-game-chat/features/frontend/傳送與顯示訊息`
- ⚙ `contracts/chat.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`;`prototype/room.html` § `#chat`、`#chat-log`、`#chat-form`、`#chat-input`、`#chat-send`、`#chat-status`、`[data-state="normal"]`、`[data-state="empty"]`、`[data-state="toolong"]`;`prototype/game.html` § `#chat`、`#chat-log`、`#chat-form`、`#chat-input`、`#chat-send`、`#chat-status`、`[data-state="normal"]`、`[data-state="empty"]`、`[data-state="toolong"]`
- 📎 `spec.md` § FR-002、FR-003、NFR-003

- [ ] T008 🔴 /bdd Red:在 `frontend/src/steps/聊天/傳送訊息.ts`、`frontend/src/steps/聊天/聊天紀錄.ts`、`frontend/src/steps/聊天/文字檢查.ts` 寫這個檔的 Step Definition,每個 Scenario 都有紅燈證據
- [ ] T009 🟢 /bdd Green:在 `public/index.html` 讓這個檔全綠
- [ ] T010 🔵 /bdd Refactor:範圍限 `public/`、`frontend/src/steps/`

---

## Phase 5: `features/frontend/對戰中聊天.feature`

- **Endpoint**:E1 前端畫面與互動
- **依賴**:`features/backend/對戰中聊天.feature`(對戰中送出的訊息要後端接受)
- **Story**:US2(P1)
- **Runner**:`cd frontend && npx bddgen --tags "not @人工" && npx playwright test specs/002-in-game-chat/features/frontend/對戰中聊天`
- ⚙ `contracts/chat.asyncapi.yaml` § `operations.receiveChat`;`prototype/game.html` § `#chat-form`、`#chat-log`(對戰中送出與顯示)
- 📎 `spec.md` § FR-004、NFR-001

- [ ] T011 🔴 /bdd Red:在 `frontend/src/steps/對局/猜測.ts`、`frontend/src/steps/聊天/傳送訊息.ts` 寫這個檔的 Step Definition,每個 Scenario 都有紅燈證據
- [ ] T012 🟢 /bdd Green:在 `public/index.html` 讓這個檔全綠
- [ ] T013 🔵 /bdd Refactor:範圍限 `public/`、`frontend/src/steps/`

---

## Phase 6: `features/backend/對戰中聊天.feature`

- **Endpoint**:E2 後端 WebSocket 訊息協定
- **Story**:US2(P1)
- **Runner**:`cd backend && uv run behave --tags="not @人工" ../specs/002-in-game-chat/features/backend/對戰中聊天.feature`
- ⚙ `contracts/chat.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`
- 📎 `spec.md` § FR-004、SC-003

- [ ] T014 🔴 /bdd Red:在 `backend/features/steps/聊天/傳送訊息.py`、`backend/features/steps/聊天/對局不受影響.py` 寫這個檔的 Step Definition;US2-BE-01、US2-BE-02、US2-BE-04 都會被 T003 做到(`src/room.ts` 的聊天廣播不看輪次、不碰猜測紀錄),整個檔寫成對照組:每個 Scenario 先執行確認通過,再暫時放入第一種錯誤實作確認斷言失敗後撤回(US2-BE-01:只在輪到自己時接受聊天;US2-BE-02:收到聊天就換輪;US2-BE-04:把聊天寫進猜測紀錄)
- [ ] T015 🟢 /bdd Green:這個檔由 T003 做到,確認 `src/room.ts` 不需要為它改程式碼;紅燈時若有 Scenario 其實沒有通過,才在 `src/room.ts` 只寫讓它通過的程式碼
- [ ] T016 🔵 /bdd Refactor:範圍限 `src/`、`backend/features/steps/`

---

## Phase 7: `features/backend/房間關閉與聊天.feature`

- **Endpoint**:E2 後端 WebSocket 訊息協定
- **Story**:US2(P1)
- **Runner**:`cd backend && uv run behave --tags="not @人工" ../specs/002-in-game-chat/features/backend/房間關閉與聊天.feature`
- ⚙ `contracts/chat.asyncapi.yaml` § `operations.receiveChat`、`operations.sendError`
- 📎 `spec.md` § FR-005、NFR-002

- [ ] T017 🔴 /bdd Red:在 `backend/features/steps/房間/離開房間.py`、`backend/features/steps/房間/進入房間.py`、`backend/features/steps/聊天/情境結束檢查.py` 寫這個檔的 Step Definition,每個 Scenario 都有紅燈證據
- [ ] T018 🟢 /bdd Green:在 `src/room.ts` 讓這個檔全綠
- [ ] T019 🔵 /bdd Refactor:範圍限 `src/`、`backend/features/steps/`

---

## Phase 8: `features/frontend/聊天區的開放與關閉.feature`

- **Endpoint**:E1 前端畫面與互動
- **依賴**:`features/backend/傳送訊息.feature`(US2-AJ-04 的前置「甲 已傳訊息」要後端轉送聊天)、`features/backend/房間關閉與聊天.feature`(US2-AJ-04 要同房號重開的新房聊天紀錄是空的,靠後端在房間關閉時刪除聊天紀錄,即 US2-BE-08)
- **Story**:US1、US2(P1)
- **Runner**:`cd frontend && npx bddgen --tags "not @人工" && npx playwright test specs/002-in-game-chat/features/frontend/聊天區的開放與關閉`
- ⚙ `contracts/chat.asyncapi.yaml` § `operations.sendChatted`;`prototype/room.html` § `[data-state="locked"]`(聊天區等待對手)
- 📎 `spec.md` § FR-001、FR-005、NFR-001、NFR-002

- [ ] T020 🔴 /bdd Red:在 `frontend/src/steps/聊天/聊天區.ts`、`frontend/src/steps/房間/離開房間.ts`、`frontend/src/steps/房間/進入房間.ts` 寫這個檔的 Step Definition,每個 Scenario 都有紅燈證據
- [ ] T021 🟢 /bdd Green:在 `public/index.html` 讓這個檔全綠
- [ ] T022 🔵 /bdd Refactor:範圍限 `public/`、`frontend/src/steps/`

> US2-AJ-03 帶 `@人工`,不排任務;Runner 已排除它,由 `/implement` 的完成報告列為待人工驗證

---

## Phase 9: `features/acceptance/房內聊天.feature`

- **Endpoint**:跨端點(真的瀏覽器接真的後端)
- **Story**:US1、US2(P1)
- **Runner**:`cd frontend && npx bddgen --tags "not @人工" && npx playwright test specs/002-in-game-chat/features/acceptance/房內聊天`
- ⚙ `contracts/chat.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`
- 📎 `spec.md` § 使用者故事 1 獨立測試、使用者故事 2 獨立測試

- [ ] T023 🔴 /bdd Red:在 `frontend/src/steps/旅程/` 照 `features/acceptance/dsl.md` 的句型寫這個檔的 Step Definition,每個 Scenario 都有紅燈證據
- [ ] T024 🟢 /bdd Green:在 `src/room.ts`、`public/index.html` 讓這個檔全綠
- [ ] T025 🔵 /bdd Refactor:範圍限 `frontend/src/steps/旅程/`

**Checkpoint**: 〈端點〉表每一列的「本功能」與「先前功能的回歸」都全綠

---

## Phase 10: NFR 重構

**Purpose**: 所有 Feature File 都綠之後,逐條看 `spec.md` 的 NFR,判斷既有程式有沒有 Feature File 與量測都擋不住的缺口;每條都寫出判斷與證據,有缺口的才排 🔵 NFR 重構任務

| NFR | 判斷 | 任務 |
|---|---|---|
| NFR-001(1 秒內出現在對方畫面) | 沒有缺口:廣播走同一條 WebSocket、沒有輪詢;T027 量測 | — |
| NFR-002(只存在記憶體,房間關閉即刪除) | 沒有缺口:`src/room.ts` 的 `Lobby.closeRoom` 關房時刪除,沒有寫檔或資料庫;US2-BE-08 已驗 | — |
| NFR-003(純文字顯示) | 有缺口:T021 為了 US2-AJ-04 寫的 `renderChat`,以 `innerHTML` 拼接訊息重建整份聊天紀錄;US1-AJ-07 只驗送出當下經過 `addChat` 的畫面,沒有任何 Scenario 在含 HTML 的訊息之後觸發重建,T028(SC-002)也只量送出當下,Feature File 與量測都擋不住 | T026 |

- [ ] T026 🔵 NFR 重構:在 `public/index.html` 讓 `renderChat` 逐則呼叫 `addChat`,訊息文字只經過 `addChat` 以 `textContent` 寫入,拿掉 `renderChat` 以 `innerHTML` 拼接訊息的寫法;每改一小步執行〈端點〉表每一列的「本功能」與「先前功能的回歸」,變紅就撤回那一步。重構完驗證:暫時把 `addChat` 的 `textContent` 改成 `innerHTML`,執行 `cd frontend && npx bddgen --tags "@US1-AJ-07" && npx playwright test specs/002-in-game-chat/features/frontend/傳送與顯示訊息` 確認失敗,撤回後再執行一次確認通過(依賴 T025)
  - 📎 `spec.md` § NFR-003

**Checkpoint**: 〈端點〉表每一列的「本功能」與「先前功能的回歸」都全綠;判斷表每一條 NFR 都寫了判斷與證據

---

## Phase 11: 全域測試區

**Purpose**: 照 `spec.md` 的 SC 與 NFR 量測跨故事的成功標準;只放 📏 量測,量的是 NFR 重構之後的程式

- **不排量測的 SC、NFR**:NFR-002(由 `features/backend/房間關閉與聊天.feature` 的 US2-BE-08 驗證)、NFR-003(由 `features/frontend/傳送與顯示訊息.feature` 的 US1-AJ-07 驗證,缺口由 T026 補上);只能人工量的:無

- [ ] T027 📏 量測:撰寫 `scripts/measure_chat.ts`(session 暫存區用,量完不進 repo),以 Playwright 開兩個獨立 context 進同一房號,在等待階段與對戰階段各互傳至少 1 則訊息,記下每則從送出到對方畫面出現的毫秒數與雙方畫面的內容、發話者、順序,和門檻(雙方一致 100%、每則 ≤ 1000 ms)比較,結果寫進 `specs/002-in-game-chat/measurements.md`;只啟動本機 `bun run src/server.ts` 子行程(`PORT=0`、`GUESS_DEBUG=1`),不連 `http://192.168.1.50:3000` 或外部服務;判定者:Claude(使用者尚未複核)
  - 🧪 `spec.md` § SC-001、NFR-001
  - 📎 `plan.md` § 量測護欄
- [ ] T028 📏 量測:撰寫 `scripts/chat_cases.ts`,以空白、全空白、200 字、201 字、含 HTML 標籤的測試集各送一次,記下被接受與被拒絕的判定是否都符合預期、含 HTML 標籤的訊息是否顯示為原文,正確率和門檻(100%)比較,結果寫進 `specs/002-in-game-chat/measurements.md`;只對本機 `bun run src/server.ts` 送;判定者:腳本比對預期值
  - 🧪 `spec.md` § SC-002
  - 📎 `plan.md` § 量測護欄
- [ ] T029 📏 量測:撰寫 `scripts/chat_isolation.ts`,同一組猜測序列穿插聊天與不聊天各跑一次,比對猜測紀錄與勝負結果,差異數和門檻(0)比較,結果寫進 `specs/002-in-game-chat/measurements.md`;只對本機 `bun run src/server.ts` 送;判定者:腳本比對兩次的紀錄
  - 🧪 `spec.md` § SC-003
  - 📎 `plan.md` § 量測護欄

**Checkpoint**: `specs/002-in-game-chat/measurements.md` 每一項都寫了數字與是否過門檻,沒過的列為待決問題
