# Tasks: 房內即時聊天

**Input**: `specs/002-in-game-chat/` 的設計文件(本 spec package)

**Prerequisites**: plan.md、spec.md、research.md、techstack.md、`features/` 的 Feature Files 與各端點的 dsl.md、contracts/game.asyncapi.yaml

**Tests**: 依 `features/` 的 Feature Files 切分。每個 `@案例ID`(跨端點驗收是 acceptance 的 `@旅程N`)對應一組 `/bdd Red` 與 `/bdd Green` 任務,每個「使用者故事 × 端點」節最後一個 `/bdd Refactor` 任務;spec.md 的 SC、NFR 量測與帶 `@人工` 的案例對應 📏 任務。

**Organization**: 依 `spec.md` 的使用者故事分 phase;每個故事底下依 `features/` 的端點資料夾分節(E1 後端、E2 前端),外加一節跨端點驗收(`features/acceptance/`),最後是介面覆蓋表與案例覆蓋表。全域測試區自成一個 phase,放在所有故事之後,只放 📏 量測;`## SC 量測` 表放在最後。

## Format: `[ID] [Story] [步驟] Description`,底下接 🧪、⚙ 與 📎

- **[Story]**:所屬的使用者故事(US1);全域測試區寫 `[G]`
- **[步驟]**:這個任務是 `/implement` 交給誰做的哪一步
  - 🔴 `/bdd Red`:替一個 `@案例ID` 寫 Step Definition,執行確認它是紅燈
  - 🟢 `/bdd Green`:只寫讓同一個 `@案例ID` 通過的程式碼,執行同一個 Feature File 與標籤確認通過
  - 🔵 `/bdd Refactor`:在這一節端點 runner 的全部 Scenario 綠燈下,整理這一節綠燈任務記下的重構清單,每改一小步執行這一節 runner 的全部 Scenario;不改行為、不改 Feature File 與斷言
  - 📏 量測:照 spec.md 的 SC、NFR 與 plan.md 的條件量測或人工驗證,記下數字與門檻比較;是唯一不對應 `/bdd` 的開發任務
  - 不標步驟的只限三類:工具鏈設定、原樣複製 spec package 的規格檔、CI 設定
- **紅綠成對**:一個 `@案例ID` 對應同一個三位數的 `a`(🔴)與 `b`(🟢),`b` 依賴 `a`
- **誰做、怎麼排**:同一個 phase 的端點節各交給一個 subagent 平行做;跨端點驗收節在端點節都完成、驗收過後由主 agent 做。每一節裡照任務編號一次做一個任務,做完才做下一個,不跳號
- 每個任務都寫出確切的檔案路徑
- **🧪**:這個任務對應的 Feature File 與 `@案例ID`,寫成 `features/<端點>/<檔名>.feature` § @案例ID;🔵 寫這一節所有案例的範圍;📏 對應 SC 或 NFR 時寫成 `spec.md` § SC-編號;不標步驟的任務不寫這一行
- **⚙**:這個任務要做出來或測到的介面元素:至少照 dsl.md「介面來源」表正式欄的規格錨點寫,再加上這個任務實際做出或斷言的介面元素
- **📎**:做這個任務時要對照的依據:`spec.md` § FR / NFR / SC / 邊界情況(取自 Feature File tag 行的 `@FR-`、`@NFR-`、`@SC-`)、`research.md` § R、`plan.md` § Q 或段落名、`techstack.md` § 段落名

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: 本例沿用 001 建好的工具鏈;這裡只示範不標步驟的任務

- [ ] T001 把 spec package 的 `contracts/game.asyncapi.yaml` 原樣複製到 repo 的 `docs/contracts/game.asyncapi.yaml`,內容不改
  - ⚙ `contracts/game.asyncapi.yaml` § 全檔
  - 📎 `plan.md` § Project Structure

---

## Phase 2: User Story 1 - 兩人到齊後在房間內互傳文字訊息 (Priority: P1) 🎯 MVP

**Goal**: 房內兩位玩家到齊後,能互傳純文字訊息,雙方看到相同的順序與發話者

**Independent Test**: 照 `features/` 本故事的全部 Feature 案例:E1 後端以 `cd backend && uv run behave`、E2 前端以 `cd frontend && npx cucumber-js`、跨端點驗收以兩個真的瀏覽器接真的後端執行全綠

### E1 後端

- [ ] T002a [US1] 🔴 /bdd Red:在 `backend/features/steps/聊天/傳送訊息.py` 寫 US1-BE-01 的 Step Definition(Alice、Bob 都在房間,Alice 傳「你好」),執行 `cd backend && uv run behave --tags=@US1-BE-01 ../specs/002-in-game-chat/features/backend/傳送訊息.feature` 確認它是紅燈:因為「只回給對手、不回給送出者」這類實作而失敗
  - 🧪 `features/backend/傳送訊息.feature` § @US1-BE-01
  - ⚙ `contracts/game.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`、`components.schemas.Chat`、`components.schemas.Chatted`
  - 📎 `spec.md` § FR-003
- [ ] T002b [US1] 🟢 /bdd Green:在 `src/room.ts` 只寫讓 US1-BE-01 通過的程式碼,執行 `cd backend && uv run behave --tags=@US1-BE-01 ../specs/002-in-game-chat/features/backend/傳送訊息.feature` 確認通過;看到要整理的地方記進重構清單(依賴 T002a)
  - 🧪 `features/backend/傳送訊息.feature` § @US1-BE-01
  - ⚙ `contracts/game.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`、`components.schemas.Chat`、`components.schemas.Chatted`
  - 📎 `spec.md` § FR-003
- [ ] T003a [US1] 🔴 /bdd Red:在 `backend/features/steps/聊天/傳送訊息.py` 寫 US1-BE-02 的 Step Definition(兩人輪流各傳訊息),執行 `cd backend && uv run behave --tags=@US1-BE-02 ../specs/002-in-game-chat/features/backend/傳送訊息.feature` 確認它是紅燈:因為「每個連線各自維護一份聊天紀錄,雙方順序不同」這類實作而失敗
  - 🧪 `features/backend/傳送訊息.feature` § @US1-BE-02
  - ⚙ `contracts/game.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`、`components.schemas.Chat`、`components.schemas.Chatted`
  - 📎 `spec.md` § FR-003
- [ ] T003b [US1] 🟢 /bdd Green:在 `src/room.ts` 只寫讓 US1-BE-02 通過的程式碼,執行 `cd backend && uv run behave --tags=@US1-BE-02 ../specs/002-in-game-chat/features/backend/傳送訊息.feature` 確認通過;看到要整理的地方記進重構清單(依賴 T003a)
  - 🧪 `features/backend/傳送訊息.feature` § @US1-BE-02
  - ⚙ `contracts/game.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`、`components.schemas.Chat`、`components.schemas.Chatted`
  - 📎 `spec.md` § FR-003
- [ ] T004a [US1] 🔴 /bdd Red:在 `backend/features/steps/聊天/傳送訊息.py` 寫 US1-BE-03 的 Step Definition(房間只有房主一人,Alice 傳「有人嗎」),執行 `cd backend && uv run behave --tags=@US1-BE-03 ../specs/002-in-game-chat/features/backend/傳送訊息.feature` 確認它是紅燈:因為「房間沒有挑戰者時照樣接受並廣播」這類實作而失敗
  - 🧪 `features/backend/傳送訊息.feature` § @US1-BE-03
  - ⚙ `contracts/game.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`、`components.schemas.Chat`、`components.schemas.Chatted`
  - 📎 `spec.md` § FR-001
- [ ] T004b [US1] 🟢 /bdd Green:在 `src/room.ts` 只寫讓 US1-BE-03 通過的程式碼,執行 `cd backend && uv run behave --tags=@US1-BE-03 ../specs/002-in-game-chat/features/backend/傳送訊息.feature` 確認通過;看到要整理的地方記進重構清單(依賴 T004a)
  - 🧪 `features/backend/傳送訊息.feature` § @US1-BE-03
  - ⚙ `contracts/game.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`、`components.schemas.Chat`、`components.schemas.Chatted`
  - 📎 `spec.md` § FR-001
- [ ] T005 [US1] 🔵 /bdd Refactor:在後端 runner 的全部 Scenario 綠燈下整理 T002b~T004b 記下的重構清單(範圍限 `src/`、`backend/features/steps/`),每改一小步執行 `cd backend && uv run behave`,變紅就撤回那一步;不改 `specs/002-in-game-chat/features/backend/` 的 Feature File 與斷言(依賴 T004b)
  - 🧪 `features/backend/傳送訊息.feature` § @US1-BE-01~@US1-BE-03
  - 📎 `plan.md` § 端點盤點

### E2 前端

- [ ] T006a [US1] 🔴 /bdd Red:在 `frontend/features/step_definitions/chat.steps.js` 寫 US1-AJ-03 的 Step Definition(甲在桌機、乙在手機輪流說三句),執行 `cd frontend && npx cucumber-js --tags=@US1-AJ-03 ../specs/002-in-game-chat/features/frontend/傳送與顯示訊息.feature` 確認它是紅燈:因為「畫面依各自收到的時間排序,兩邊順序不同」這類實作而失敗
  - 🧪 `features/frontend/傳送與顯示訊息.feature` § @US1-AJ-03
  - ⚙ `contracts/game.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`、`components.schemas.Chat`、`components.schemas.Chatted`
  - 📎 `spec.md` § FR-003
- [ ] T006b [US1] 🟢 /bdd Green:在 `public/index.html` 只寫讓 US1-AJ-03 通過的程式碼,執行 `cd frontend && npx cucumber-js --tags=@US1-AJ-03 ../specs/002-in-game-chat/features/frontend/傳送與顯示訊息.feature` 確認通過;看到要整理的地方記進重構清單(依賴 T006a)
  - 🧪 `features/frontend/傳送與顯示訊息.feature` § @US1-AJ-03
  - ⚙ `contracts/game.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`、`components.schemas.Chat`、`components.schemas.Chatted`
  - 📎 `spec.md` § FR-003
- [ ] T007a [US1] 🔴 /bdd Red:在 `frontend/features/step_definitions/chat.steps.js` 寫 US1-AJ-04 的 Step Definition(送出只有空白的訊息),執行 `cd frontend && npx cucumber-js --tags=@US1-AJ-04 ../specs/002-in-game-chat/features/frontend/傳送與顯示訊息.feature` 確認它是紅燈:因為「只擋空字串、沒先去除前後空白」這類實作而失敗
  - 🧪 `features/frontend/傳送與顯示訊息.feature` § @US1-AJ-04
  - ⚙ `contracts/game.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`、`components.schemas.Chat`、`components.schemas.Chatted`
  - 📎 `spec.md` § FR-002
- [ ] T007b [US1] 🟢 /bdd Green:在 `public/index.html` 只寫讓 US1-AJ-04 通過的程式碼,執行 `cd frontend && npx cucumber-js --tags=@US1-AJ-04 ../specs/002-in-game-chat/features/frontend/傳送與顯示訊息.feature` 確認通過;看到要整理的地方記進重構清單(依賴 T007a)
  - 🧪 `features/frontend/傳送與顯示訊息.feature` § @US1-AJ-04
  - ⚙ `contracts/game.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`、`components.schemas.Chat`、`components.schemas.Chatted`
  - 📎 `spec.md` § FR-002
- [ ] T008a [US1] 🔴 /bdd Red:在 `frontend/features/step_definitions/chat.steps.js` 寫 US1-AJ-05 的 Step Definition(送出 201 個字的訊息),執行 `cd frontend && npx cucumber-js --tags=@US1-AJ-05 ../specs/002-in-game-chat/features/frontend/傳送與顯示訊息.feature` 確認它是紅燈:因為「只檢查位元組長度,中文與表情符號算錯」這類實作而失敗
  - 🧪 `features/frontend/傳送與顯示訊息.feature` § @US1-AJ-05
  - ⚙ `contracts/game.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`、`components.schemas.Chat`、`components.schemas.Chatted`
  - 📎 `spec.md` § FR-002
- [ ] T008b [US1] 🟢 /bdd Green:在 `public/index.html` 只寫讓 US1-AJ-05 通過的程式碼,執行 `cd frontend && npx cucumber-js --tags=@US1-AJ-05 ../specs/002-in-game-chat/features/frontend/傳送與顯示訊息.feature` 確認通過;看到要整理的地方記進重構清單(依賴 T008a)
  - 🧪 `features/frontend/傳送與顯示訊息.feature` § @US1-AJ-05
  - ⚙ `contracts/game.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`、`components.schemas.Chat`、`components.schemas.Chatted`
  - 📎 `spec.md` § FR-002
- [ ] T009a [US1] 🔴 /bdd Red:在 `frontend/features/step_definitions/chat.steps.js` 寫 US1-AJ-07 的 Step Definition(送出含粗體標籤與 script 標籤的訊息),執行 `cd frontend && npx cucumber-js --tags=@US1-AJ-07 ../specs/002-in-game-chat/features/frontend/傳送與顯示訊息.feature` 確認它是紅燈:因為「用 `innerHTML` 畫訊息內容」這類實作而失敗
  - 🧪 `features/frontend/傳送與顯示訊息.feature` § @US1-AJ-07
  - ⚙ `contracts/game.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`、`components.schemas.Chat`、`components.schemas.Chatted`
  - 📎 `spec.md` § NFR-003
- [ ] T009b [US1] 🟢 /bdd Green:在 `public/index.html` 只寫讓 US1-AJ-07 通過的程式碼,執行 `cd frontend && npx cucumber-js --tags=@US1-AJ-07 ../specs/002-in-game-chat/features/frontend/傳送與顯示訊息.feature` 確認通過;看到要整理的地方記進重構清單(依賴 T009a)
  - 🧪 `features/frontend/傳送與顯示訊息.feature` § @US1-AJ-07
  - ⚙ `contracts/game.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`、`components.schemas.Chat`、`components.schemas.Chatted`
  - 📎 `spec.md` § NFR-003
- [ ] T010a [US1] 🔴 /bdd Red:在 `frontend/features/step_definitions/chat.steps.js` 寫 US1-AJ-10 的 Step Definition(訊息被擋下後看輸入框),執行 `cd frontend && npx cucumber-js --tags=@US1-AJ-10 ../specs/002-in-game-chat/features/frontend/傳送與顯示訊息.feature` 確認它是紅燈:因為「擋下訊息時順手清空輸入框」這類實作而失敗
  - 🧪 `features/frontend/傳送與顯示訊息.feature` § @US1-AJ-10
  - ⚙ `contracts/game.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`、`components.schemas.Chat`、`components.schemas.Chatted`
  - 📎 `spec.md` § FR-002
- [ ] T010b [US1] 🟢 /bdd Green:在 `public/index.html` 只寫讓 US1-AJ-10 通過的程式碼,執行 `cd frontend && npx cucumber-js --tags=@US1-AJ-10 ../specs/002-in-game-chat/features/frontend/傳送與顯示訊息.feature` 確認通過;看到要整理的地方記進重構清單(依賴 T010a)
  - 🧪 `features/frontend/傳送與顯示訊息.feature` § @US1-AJ-10
  - ⚙ `contracts/game.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`、`components.schemas.Chat`、`components.schemas.Chatted`
  - 📎 `spec.md` § FR-002
- [ ] T011 [US1] 🔵 /bdd Refactor:在前端 runner 的全部 Scenario 綠燈下整理 T006b~T010b 記下的重構清單(範圍限 `public/`、`frontend/features/step_definitions/`),每改一小步執行 `cd frontend && npx cucumber-js`,變紅就撤回那一步;不改 `specs/002-in-game-chat/features/frontend/` 的 Feature File 與斷言(依賴 T010b)
  - 🧪 `features/frontend/傳送與顯示訊息.feature` § @US1-AJ-03~@US1-AJ-10
  - 📎 `plan.md` § 端點盤點

### 跨端點驗收(`features/acceptance/`)

> 端點節都完成、驗收過後由主 agent 開始;真的瀏覽器接真的後端;案例 ID 是 acceptance 的 `@旅程N`

- [ ] T012a [US1] 🔴 /bdd Red:在 `frontend/e2e/steps/room_chat.steps.js` 寫 旅程1 的 Step Definition(房主開房等對手,到齊後互傳訊息,對戰中邊猜邊聊直到平手),執行 `cd frontend && npx cucumber-js --tags=@旅程1 ../specs/002-in-game-chat/features/acceptance/房內聊天.feature` 確認它是紅燈:因為「結果畫面仍然開放聊天」這類實作而失敗
  - 🧪 `features/acceptance/房內聊天.feature` § @旅程1
  - ⚙ `contracts/game.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`、`components.schemas.Chat`、`components.schemas.Chatted`
  - 📎 `spec.md` § FR-001、FR-003、FR-004
- [ ] T012b [US1] 🟢 /bdd Green:在 `src/room.ts`、`public/index.html` 只寫讓 旅程1 通過的程式碼,執行 `cd frontend && npx cucumber-js --tags=@旅程1 ../specs/002-in-game-chat/features/acceptance/房內聊天.feature` 確認通過;看到要整理的地方記進重構清單(依賴 T012a)
  - 🧪 `features/acceptance/房內聊天.feature` § @旅程1
  - ⚙ `contracts/game.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`、`components.schemas.Chat`、`components.schemas.Chatted`
  - 📎 `spec.md` § FR-001、FR-003、FR-004
- [ ] T013a [US1] 🔴 /bdd Red:在 `frontend/e2e/steps/room_chat.steps.js` 寫 旅程2 的 Step Definition(對戰中挑戰者關閉頁面,房主看到聊天關閉,重開同一房號後紀錄是空的),執行 `cd frontend && npx cucumber-js --tags=@旅程2 ../specs/002-in-game-chat/features/acceptance/房內聊天.feature` 確認它是紅燈:因為「房間關閉後沒有刪除聊天紀錄」這類實作而失敗
  - 🧪 `features/acceptance/房內聊天.feature` § @旅程2
  - ⚙ `contracts/game.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`、`components.schemas.Chat`、`components.schemas.Chatted`
  - 📎 `spec.md` § FR-005
- [ ] T013b [US1] 🟢 /bdd Green:在 `src/room.ts`、`public/index.html` 只寫讓 旅程2 通過的程式碼,執行 `cd frontend && npx cucumber-js --tags=@旅程2 ../specs/002-in-game-chat/features/acceptance/房內聊天.feature` 確認通過;看到要整理的地方記進重構清單(依賴 T013a)
  - 🧪 `features/acceptance/房內聊天.feature` § @旅程2
  - ⚙ `contracts/game.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`、`components.schemas.Chat`、`components.schemas.Chatted`
  - 📎 `spec.md` § FR-005
- [ ] T014 [US1] 🔵 /bdd Refactor:在跨端點驗收 runner 的全部 Scenario 綠燈下整理 T012b~T013b 記下的重構清單(範圍限 `frontend/e2e/`),每改一小步執行 `cd frontend && npx cucumber-js`,變紅就撤回那一步;不改 `features/acceptance/` 的 Feature File 與斷言(依賴 T013b)
  - 🧪 `features/acceptance/房內聊天.feature` § @旅程1~@旅程2
  - 📎 `plan.md` § 端點盤點

### 介面覆蓋(US1)

| 介面元素 | 綠燈 | 紅燈 |
|---|---|---|
| `game.asyncapi.yaml` § `operations.receiveChat`、`operations.sendChatted`、`components.schemas.Chat`、`components.schemas.Chatted` | T002b~T004b、T006b~T010b、T012b~T013b | T002a~T004a、T006a~T010a、T012a~T013a |

### 案例覆蓋(US1)

> `features/` 本故事的每個 `@案例ID` 與每個 `@旅程N` 都要有一組紅綠任務;每個有案例的節都要有一個重構任務

| Feature 案例 | 紅燈 | 綠燈 | 重構 |
|---|---|---|---|
| US1-BE-01~US1-BE-03 | T002a~T004a | T002b~T004b | T005 |
| US1-AJ-03~US1-AJ-10 | T006a~T010a | T006b~T010b | T011 |
| 旅程1~旅程2 | T012a~T013a | T012b~T013b | T014 |

**Checkpoint**: `cd backend && uv run behave && cd ../frontend && npx cucumber-js` 全綠;重構任務前後的結果相同

---

## Phase 3: 全域測試區

**Purpose**: 照 `spec.md` 的 SC 與 NFR 量測跨故事的成功標準;只放 📏 量測

- [ ] T015 [G] 📏 量測(人工):照 SC-001 開兩個瀏覽器進同一個房號,等待階段與對戰階段各互傳至少 1 則訊息,記下每則在對方畫面出現的秒數與雙方畫面的內容、發話者、順序,和門檻(100% 一致、每則 ≤ 1 秒)比較,結果寫進 `specs/002-in-game-chat/measurements.md`;只連 `http://192.168.1.50:3000`、用自己開的房號、不碰別人的房間;判定者:使用者本人
  - 🧪 `spec.md` § SC-001
  - ⚙ `contracts/game.asyncapi.yaml` § `operations.sendChatted`
  - 📎 `plan.md` § 量測護欄
- [ ] T016 [G] 📏 量測:撰寫 `scripts/chat_cases.ts`,以空白、全空白、200 字、201 字、含 HTML 標籤的測試集各送一次,記下被接受與被拒絕的判定是否都符合預期、含 HTML 標籤的訊息是否顯示為原文,正確率和門檻(100%)比較,結果寫進 `specs/002-in-game-chat/measurements.md`;只對本機 `bun run src/server.ts` 送;判定者:腳本比對預期值
  - 🧪 `spec.md` § SC-002
  - ⚙ `contracts/game.asyncapi.yaml` § `operations.receiveChat`
  - 📎 `plan.md` § 量測護欄
- [ ] T017 [G] 📏 量測:撰寫 `scripts/chat_isolation.ts`,同一組猜測序列穿插聊天與不聊天各跑一次,比對猜測紀錄與勝負結果,差異數和門檻(0)比較,結果寫進 `specs/002-in-game-chat/measurements.md`;只對本機 `bun run src/server.ts` 送;判定者:腳本比對兩次的紀錄
  - 🧪 `spec.md` § SC-003
  - ⚙ `contracts/game.asyncapi.yaml` § `operations.receiveChat`
  - 📎 `plan.md` § 量測護欄

**Checkpoint**: 全部 Scenario 綠燈;`specs/002-in-game-chat/measurements.md` 每一項都寫了數字與是否過門檻,沒過的列為待決問題

---

## SC 量測

| SC | 量測任務 | 量測條件 |
|---|---|---|
| SC-001 | T015 | 兩個瀏覽器、同一組房號、等待與對戰階段各互傳至少 1 則;雙方內容、發話者與順序 100% 一致,每則 ≤ 1 秒 |
| SC-002 | T016 | 空白、全空白、200 字、201 字、含 HTML 標籤的測試集;判定正確率 100%,含 HTML 標籤的訊息顯示為原文 |
| SC-003 | T017 | 同一組猜測序列穿插聊天與不聊天各跑一次;猜測紀錄與勝負結果差異數為 0 |
