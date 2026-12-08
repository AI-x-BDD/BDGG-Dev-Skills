# Tasks: 同房再來一局

**Input**: `specs/plans/005-rematch-same-room/` 的設計文件(這次的 Plan),與 `specs/truth/` 裡 `truth-changes.md` 登記的檔

**Prerequisites**: plan.md、spec.md、research.md、truth-changes.md、`features/acceptance/` 的總驗收(這次沒有 acceptance 的 dsl.md,見 `plan.md` Q16)、`specs/truth/techstack.md`、清單登記的 Feature Files 與各端點的 dsl.md、specs/truth/contracts/game.asyncapi.yaml、ui/result.html、ui/room.html、ui/game.html、ui/style.css

**Tests**: 以 Feature File 為單位。`truth-changes.md` 登記的每個 Feature File(在 `specs/truth/features/<端點>/`)與這次 Plan 的每個總驗收檔(`features/acceptance/`)自成一個 phase,固定三個任務:🔴 Red、🟢 Green、🔵 Refactor;這次範圍的 Scenario 一個一個走,交給 `/bdd`。整個檔新增的,範圍是整個檔;既有的檔,🔴 只做這次新增或修改的 Example(帶這次 plan 編號的標籤),🟢 與 🔵 仍然要整個檔全綠。清單裡 DELETE 的 Rule 或整個檔排 🗑 移除。`features/frontend/輪流猜測到分出結果.feature` 這次範圍唯一的 Example(US2-AJ-17)帶 `@人工`、清單沒有 DELETE、也沒有孤兒句型,不排 phase,由 `/implement` 的完成報告列為待人工驗證。

**Organization**: Setup 之後,這次範圍的每個 Feature File 一個 phase。同一個 Endpoint 裡的先後:〈端點〉的依賴矩陣那一列沒有任何「依賴」的檔排最前;有依賴的,照它依賴的 Feature File 在各自車道裡最晚排第幾個,越早湊齊的排越前;湊齊的時間相同時,再照使用者故事的優先順序。phase 編號只代表位置:同一個 Endpoint 的編號先後就是執行順序,不同 Endpoint 之間的編號先後不代表誰先做,執行順序看依賴矩陣。只有 🗑 移除的 phase 排在同一個 Endpoint 的最後。`features/acceptance/` 的檔排在所有端點檔之後;橫跨幾個故事的檔,Story 欄寫出全部故事。所有 Feature File 之後是 NFR 重構 phase,最後是只放 📏 量測的全域測試區。

## Format

- **phase 標題**:Feature File 的路徑:端點的檔照 `truth-changes.md`「Truth 檔」欄寫成 `features/<端點>/<檔名>.feature`(檔在 `specs/truth/` 底下),總驗收寫成 `features/acceptance/<檔名>.feature`(檔在這個 Plan 底下);底下寫這個 phase 共用的資訊,三個任務不再重複:
  - **Endpoint**:這個檔屬於哪個端點(〈端點〉表的第一欄);`features/acceptance/` 的檔寫「跨端點」
  - **範圍**:照抄 `truth-changes.md` 在這個檔的每一列,寫成「動作 元素」,多列用;分隔;整個檔新增的寫 `ADD (整個檔)`;總驗收的 phase 不寫
  - **Story**:這個檔的案例所屬的使用者故事與優先順序,橫跨幾個故事寫 `US1、US2`
  - **Runner**:只執行這個檔(整個檔)的指令,照〈端點〉表「資料夾 Runner」那一欄的寫法換成這個檔的路徑;整個檔被刪掉的 phase 不寫
  - ⚙:這個檔要做出來或測到的介面元素,至少照 dsl.md「介面來源」表正式欄的規格錨點寫;Truth 的檔寫成從專案根目錄起的路徑(`specs/truth/contracts/…`),這次 Plan 的原型寫成相對於 Plan 的路徑(`ui/…`);`truth-changes.md` 在契約檔登記的每一列,都要出現在某個 phase 的 ⚙
  - 📎:要對照的依據,取自 Feature File 帶這次 plan 編號的 tag(`@005-FR-`、`-NFR-`、`-SC-`,寫的時候去掉前綴)、`truth-changes.md` 在這個檔每一列依據的 CH,以及 `research.md` § R、`plan.md` § Q;清單改到這個端點 dsl.md 的既有定義時,寫 `specs/truth/features/<端點>/dsl.md` § 清單的元素
- **此刻應綠範圍**:〈端點〉表這個 Endpoint 的「回歸」,扣掉這次同一個 Endpoint 還有任務沒勾的其他 phase 的 Feature File(Truth 在規劃時就改好了,那些檔這次的 Example 要等它的 phase 做完才會綠),加上這個 phase 的 Feature File;清單由 `/implement` 依勾選狀態算出
- **Feature File phase 的完成條件**:🟢 做完時 Runner 全綠(整個檔,既有的 Scenario 不能被改壞),〈影響〉表去處是這個 phase、類別是「跟著改實作」(含相容擴充)的被波及檔也全綠;🔵 與 🗑 的每一步與結束時,此刻應綠範圍全綠。和這不一樣的 phase 才另寫 Checkpoint
- **任務**:`[ID] [步驟] Description`,編號從 T001 起連號
  - 🔴 `/bdd Red`:寫出 Step Definition 檔,以及這個 phase 是同一條車道第一個用到的新句型(`new_sentences`)原文;對這次範圍裡每個還沒做的 Scenario 依序呼叫 `/bdd Red`,直到每個 Scenario 都有紅燈證據(Scenario 的 Given 要靠同一個檔前面的 Scenario 🟢 之後才成立時,`/implement` 會把 🔴 與 🟢 交錯著做,兩個任務照樣各勾各的);既有的檔寫出這次範圍的 `@案例ID`,dsl.md 改到既有定義時寫出要跟著改的既有 Step Definition 檔;已經被既有程式或同一個 Endpoint 前面的 phase 做到的 Scenario,列出 `@案例ID` 與做到它的位置,寫成對照組
  - 🟢 `/bdd Green`:寫出要改的實作檔;對這次範圍的每個 Scenario 依序呼叫 `/bdd Green`,只寫剛好讓它通過的程式碼,直到 Runner 與〈影響〉表指到這個 phase 的被波及檔全綠;有被波及檔時寫出它們的路徑
  - 🔵 `/bdd Refactor`:呼叫一次 `/bdd Refactor`,在此刻應綠範圍全綠下整理重構清單,每改一小步執行此刻應綠範圍,變紅就撤回那一步;任務裡只寫重構的範圍
  - 🗑 移除:清單在這個檔有 DELETE、這個檔 MODIFY 的 Rule 留下孤兒句型(`orphan_sentences`),或這個 phase 的 📎 寫到 dsl.md 刪掉的定義(`removed_definitions`)時排在這個 phase 的最後;寫出要刪的 Step Definition 檔與不再需要的實作檔,還有人用的句型取自 `find_truth_impact.py` 的 `shared_sentences`,寫出誰在用、留著不刪;每刪一步執行此刻應綠範圍,變紅就撤回那一步
  - 🔵 NFR 重構:所有 Feature File 都綠之後,為了補上某條 NFR 的缺口重構既有程式;📎 指到那條 NFR,寫出要改的檔,以及重構完由哪個 Scenario 證明缺口補上了
  - 📏 量測:照 spec.md 的 SC、NFR 自動量測(腳本或瀏覽器自動化),記下數字與門檻比較;護欄與判定者照抄 `specs/truth/techstack.md` § 量測護欄;🧪 指到它量的 SC、NFR
  - 需要人工判定的事不排任務,免得開發流程卡在等人:`@人工` 案例由「資料夾 Runner」的指令排除,和只能人工量的 SC、NFR 一起由 `/implement` 的完成報告列為待人工驗證
  - 不標步驟的只限 Setup 的四類:工具鏈設定、原樣複製 Plan 的規格檔、CI 設定、退役已交付 Plan 的 acceptance
- **怎麼排**:
  - 同一個 Endpoint 的 phase 依編號串行,它們共用同一批實作檔
  - 不同 Endpoint 的 phase 可以平行;依賴矩陣填「依賴」的,等那一欄的 Feature File 的 phase 做完才開始
  - 跨端點的 phase 等所有 Endpoint 的 phase 都做完、驗收過才開始
  - phase 裡照編號一次做一個任務,後一個依賴前一個
- **E2 車道的先後(`plan.md` Q18)**:E2 的檔都不是消費端,照故事的優先順序排;US1 的五個檔裡 `判定勝負.feature` 先做(對局結束不關房、`over` 與 `GAME_OVER`,其他檔都要靠它走到結束之後),`再來一局.feature` 第二(做出 `rematch` 與 `resetGame()`,後面三個檔的 Given「已要求再來一局」「已設定答案」由它的 🔴 寫好);US2 的 `HP與傷害.feature` 排在 US1 之後,前端依賴它的 5 個 phase 因此要等 E2 的第 6 個 phase
- **重複猜測的拆法**:`guessed` 拿掉 `repeat` 欄跟著契約與 `依序看到下列猜測結果` 的定義改在 T005、T006(E2 第一個用到它的 phase);重送照公式扣血是 `HP與傷害.feature` 的 T020、T021;最後由 T023 刪掉已經沒有作用的 `Room.guessed`;前端的「重複無傷害」顯示由 T033 刪

## 端點

| Endpoint | `features/` 資料夾 | 資料夾 Runner(排除 `@人工`) | 回歸(不排除 `@人工`) |
|---|---|---|---|
| E1 前端畫面與互動 | `frontend/` | `cd frontend && npx bddgen --tags "not @人工" && npx playwright test specs/truth/features/frontend` | `cd frontend && npx bddgen && npx playwright test`(Truth 前端的全部 Feature File) |
| E2 後端 WebSocket 訊息協定 | `backend/` | `cd backend && uv run behave --tags="not @人工" ../specs/truth/features/backend` | `cd backend && uv run behave`(Truth 後端的全部 Feature File) |
| 跨端點 | `acceptance/` | `cd frontend && npx bddgen -c playwright.acceptance.config.ts --tags "not @人工" && npx playwright test -c playwright.acceptance.config.ts specs/plans/005-rematch-same-room/features/acceptance` | 無(各次迭代的 acceptance 只在那次迭代的 Acceptance Gate 跑,不進回歸) |

- **呼叫關係**:E1 → E2

### 依賴矩陣

| 消費端 phase | `features/backend/判定勝負.feature` | `features/backend/再來一局.feature` | `features/backend/設定答案.feature` | `features/backend/房間關閉與聊天.feature` | `features/backend/離開與關房.feature` | `features/backend/HP與傷害.feature` | `features/backend/重複猜測.feature` |
|---|---|---|---|---|---|---|---|
| `features/frontend/聊天區的開放與關閉.feature` | 依賴:US1-AJ-02 以「乙 猜 7809」結束對局,Then ③ 要對局結束後房間還在(005-US1-BE-01 的不關房) | 不依賴:US1-AJ-02 停在結果畫面,沒有任何一方送出再來一局 | 不依賴:只有第一局開局前由 Given「房間裡有」設定答案,走不到新一局再設定 | 不依賴:US1-AJ-02 在結果畫面沒有傳訊息、也沒有人離開;前置的「乙 已傳訊息 "好險"」在對局中,不是這個檔改的對局結束後的訊息 | 不依賴:US1-AJ-02 沒有人離開 | 不依賴:甲猜 0132、0124,乙猜 4576、4567、7809,沒有任何一方重送自己猜過的數字,每一手的傷害和 004 的公式相同 | 不依賴:這個檔整個刪除,不再定義任何行為;US1-AJ-02 也沒有重送猜過的數字 |
| `features/frontend/再來一局.feature` | 依賴:每個 Example 的 Given「乙 已猜 4576」或 When「乙 猜 4576」結束第一局,之後的再來一局與結果畫面都要房間還在(005-US1-BE-01) | 依賴:US1-AJ-04~09、US1-AJ-11、US1-AJ-13~17 的按下再來一局要後端廣播 `rematchRequested`、`rematchStarted` 並重設對局(005-US1-BE-03~13) | 依賴:US1-AJ-11、US1-AJ-13、US1-AJ-14、US1-AJ-17 的新一局 Given「已設定答案」要後端允許每一局再設定一次(005-US1-BE-08) | 依賴:US1-AJ-03、US1-AJ-09 在結果畫面傳訊息要後端在對局結束後照常轉送(005-US1-BE-02),US1-AJ-16 新玩家以同一房號開房要房間連同聊天紀錄刪除(005-US1-BE-15) | 依賴:US1-AJ-15、US1-AJ-17 在已要求再來一局後與新一局準備中離開,要後端通知對手 `left`(005-US1-BE-14) | 依賴:Background 第三手甲重送 0132 要照常造成 28 傷害,第五手 0123 才會把乙打到 0,讓「乙 猜 4576」結束對局(005-US2-BE-01、005-US2-BE-02) | 不依賴:這個檔整個刪除,不再定義任何行為;重送照常扣血由 `HP與傷害.feature` 定義 |
| `features/frontend/HP與傷害紀錄.feature` | 依賴:US1-AJ-10 的前置「乙 已猜 4576」結束第一局後房間要還在,US2-AJ-03 的結果畫面也要(005-US1-BE-01) | 依賴:US1-AJ-10 的前置兩人「已按下「再來一局」」要後端開始新一局的準備(005-US1-BE-05) | 依賴:US1-AJ-10 的新一局「甲 已設定答案 "8901"」「乙 已設定答案 "2345"」(005-US1-BE-08) | 不依賴:這次範圍的 Scenario 都沒有傳訊息,也沒有人離開 | 不依賴:這次範圍的 Scenario 都沒有人離開 | 依賴:US2-AJ-01、US2-AJ-02、US2-AJ-03 與 US1-AJ-10 的前置都重送 0132,要照常造成 28 傷害(005-US2-BE-01、005-US2-BE-02) | 不依賴:這個檔整個刪除,不再定義任何行為 |
| `features/frontend/三連猜按鈕與技能狀態.feature` | 依賴:US1-AJ-12 的前置「乙 已猜 4576」結束第一局後房間要還在(005-US1-BE-01) | 依賴:US1-AJ-12 的前置兩人「已按下「再來一局」」要後端開始新一局的準備(005-US1-BE-05) | 依賴:US1-AJ-12 的新一局「已設定答案」(005-US1-BE-08) | 不依賴:這次範圍的 Scenario 都沒有傳訊息,也沒有人離開 | 不依賴:這次範圍的 Scenario 都沒有人離開 | 依賴:US1-AJ-12 的前置第三手甲重送 0132 要照常造成 28 傷害,第一局才會在「乙 已猜 4576」結束(005-US2-BE-01);US2-AJ-04~06 的 0132、4576、0123 沒有重送 | 不依賴:這個檔整個刪除,不再定義任何行為 |
| `features/frontend/三連猜與勝負.feature` | 依賴:US2-AJ-07 以「乙 猜 5401」結束對局,結果畫面的「結果畫面顯示兩人的答案」新定義要房間還在、`over` 為 true(005-US1-BE-01) | 不依賴:US2-AJ-07 停在結果畫面,沒有人要求再來一局 | 不依賴:只有第一局開局前的設定答案 | 不依賴:US2-AJ-07 沒有傳訊息,也沒有人離開 | 不依賴:US2-AJ-07 沒有人離開 | 依賴:US2-AJ-07 三連猜中乙重送 4576 要照常扣甲 28,序列才會照 Example 重算的 HP 走到 5401 結束(005-US2-BE-01、005-US2-BE-02) | 不依賴:這個檔整個刪除,不再定義任何行為 |
| `features/frontend/更換答案.feature` | 不依賴:這次範圍的 Scenario 都沒有結束對局,US2-AJ-16 的 9876 把乙打到 0 只輪到補猜,走不到對局結束之後 | 不依賴:這次範圍的 Scenario 都停在第一局的對戰中,沒有人要求再來一局 | 不依賴:只有第一局開局前的設定答案,換答案走的是 `swap` | 不依賴:這次範圍的 Scenario 都沒有傳訊息,也沒有人離開 | 不依賴:這次範圍的 Scenario 都沒有人離開 | 依賴:US2-AJ-15、US2-AJ-16 的前置三連猜中乙重送 4576,要照常扣甲 28,雙方的 HP 才和 Example 重算的值相同(005-US2-BE-01) | 不依賴:這個檔整個刪除,不再定義任何行為 |

## 影響

| 被波及的 Feature File | 來自哪一列變更 | 類別 | 意思會變的 Rule | 去處 |
|---|---|---|---|---|
| `features/backend/HP與傷害.feature` | `features/backend/dsl.md` § 共用定義「紀錄寫法」 | 不受影響:這個檔的紀錄都寫「,傷害 N」或不寫傷害,沒有用到被拿掉的「,重複無傷害」;`guessed` 不再帶 `repeat` 由 T005、T006 依契約改 | — | — |
| `features/backend/HP與傷害.feature` | `features/backend/dsl.md` § 共用定義「身分的代碼」 | 不受影響:只多列出 `rematchRequested` 的 `by` 與快照 `rematch` 的 key 也用身分代碼,`host`、`challenger` 的對應沒變,`IDENTITY` 不用改 | — | — |
| `features/backend/HP與傷害.feature` | `features/backend/dsl.md` § 列舉值「下一步/對局結束」 | 跟著改實作 | — | Phase 7 |
| `features/backend/HP與傷害.feature` | `features/backend/dsl.md` § 句型「"{玩家}" 已猜 "{猜測}"」 | 跟著改實作 | — | Phase 7 |
| `features/backend/HP與傷害.feature` | `features/backend/dsl.md` § 句型「"{玩家們}" 收到猜測結果 "{紀錄}"」 | 不受影響:只拿掉「,重複無傷害」的寫法與 `repeat` 的比對,這個檔的紀錄都寫「,傷害 N」或不寫傷害;`guessed` 欄位清單拿掉 `repeat` 由 T005 改 | — | — |
| `features/backend/HP與傷害.feature` | `features/backend/dsl.md` § 情境結束檢查「E4」 | 跟著改實作(相容擴充):新 E4 只拿掉「對局結束的房間已不在快照裡」一項,沒有新增斷言;實作改回舊行為(結束即關房)也不會讓剩下的兩項變紅,剩下的兩項(房裡都是開著的連線、離開的連線不在任何房間)照樣成立 | — | Phase 7 |
| `features/backend/HP與傷害.feature` | `features/backend/dsl.md` § 情境結束檢查「E6」 | 不受影響:這個檔的情境都只有一局,依局分段後第一段就是舊定義的「第一則 over 之前」,之後的快照 `over` 都是 true、不取答案,判定和舊定義相同 | — | — |
| `features/backend/三連猜中的猜測與換人.feature` | `features/backend/dsl.md` § 共用定義「動作紀錄」 | 不受影響:這個檔的 When 都是既有的動作種類,新增的「要求再來一局」與「等不到」只給語意寫明等不到不算失敗的新 When「要求再來一局」用,既有 When 的紀錄與 Then 的判定不變 | — | — |
| `features/backend/三連猜中的猜測與換人.feature` | `features/backend/dsl.md` § 共用定義「紀錄寫法」 | 不受影響:這個檔的紀錄都寫「,傷害 N」或不寫傷害,沒有用到被拿掉的「,重複無傷害」;`guessed` 不再帶 `repeat` 由 T005、T006 依契約改 | — | — |
| `features/backend/三連猜中的猜測與換人.feature` | `features/backend/dsl.md` § 共用定義「身分的代碼」 | 不受影響:只多列出 `rematchRequested` 的 `by` 與快照 `rematch` 的 key 也用身分代碼,`host`、`challenger` 的對應沒變,`IDENTITY` 不用改 | — | — |
| `features/backend/三連猜中的猜測與換人.feature` | `features/backend/dsl.md` § 列舉值「下一步/對局結束」 | 跟著改實作 | — | Phase 2 |
| `features/backend/三連猜中的猜測與換人.feature` | `features/backend/dsl.md` § 句型「"{玩家}" 已猜 "{猜測}"」 | 跟著改實作 | — | Phase 2 |
| `features/backend/三連猜中的猜測與換人.feature` | `features/backend/dsl.md` § 句型「"{玩家們}" 收到猜測結果 "{紀錄}"」 | 不受影響:只拿掉「,重複無傷害」的寫法與 `repeat` 的比對,這個檔的紀錄都寫「,傷害 N」或不寫傷害;`guessed` 欄位清單拿掉 `repeat` 由 T005 改 | — | — |
| `features/backend/三連猜中的猜測與換人.feature` | `features/backend/dsl.md` § 情境結束檢查「E4」 | 跟著改實作(相容擴充):新 E4 只拿掉「對局結束的房間已不在快照裡」一項,沒有新增斷言;實作改回舊行為(結束即關房)也不會讓剩下的兩項變紅,剩下的兩項(房裡都是開著的連線、離開的連線不在任何房間)照樣成立 | — | Phase 2 |
| `features/backend/三連猜中的猜測與換人.feature` | `features/backend/dsl.md` § 情境結束檢查「E6」 | 不受影響:這個檔的情境都只有一局,依局分段後第一段就是舊定義的「第一則 over 之前」,之後的快照 `over` 都是 true、不取答案,判定和舊定義相同 | — | — |
| `features/backend/傳送訊息.feature` | `features/backend/dsl.md` § 共用定義「動作紀錄」 | 不受影響:這個檔的 When 都是既有的動作種類,新增的「要求再來一局」與「等不到」只給語意寫明等不到不算失敗的新 When「要求再來一局」用,既有 When 的紀錄與 Then 的判定不變 | — | — |
| `features/backend/傳送訊息.feature` | `features/backend/dsl.md` § 共用定義「身分的代碼」 | 不受影響:只多列出 `rematchRequested` 的 `by` 與快照 `rematch` 的 key 也用身分代碼,`host`、`challenger` 的對應沒變,`IDENTITY` 不用改 | — | — |
| `features/backend/傳送訊息.feature` | `features/backend/dsl.md` § 情境結束檢查「E4」 | 跟著改實作(相容擴充):新 E4 只拿掉「對局結束的房間已不在快照裡」一項,沒有新增斷言;實作改回舊行為(結束即關房)也不會讓剩下的兩項變紅,剩下的兩項(房裡都是開著的連線、離開的連線不在任何房間)照樣成立 | — | Phase 2 |
| `features/backend/傳送訊息.feature` | `features/backend/dsl.md` § 情境結束檢查「E6」 | 不受影響:這個檔的情境都只有一局,依局分段後第一段就是舊定義的「第一則 over 之前」,之後的快照 `over` 都是 true、不取答案,判定和舊定義相同 | — | — |
| `features/backend/判定勝負.feature` | `features/backend/dsl.md` § 共用定義「動作紀錄」 | 不受影響:這個檔的 When 都是既有的動作種類,新增的「要求再來一局」與「等不到」只給語意寫明等不到不算失敗的新 When「要求再來一局」用,既有 When 的紀錄與 Then 的判定不變 | — | — |
| `features/backend/判定勝負.feature` | `features/backend/dsl.md` § 共用定義「對局結束訊息」 | 跟著改實作 | — | Phase 2 |
| `features/backend/判定勝負.feature` | `features/backend/dsl.md` § 共用定義「身分的代碼」 | 不受影響:只多列出 `rematchRequested` 的 `by` 與快照 `rematch` 的 key 也用身分代碼,`host`、`challenger` 的對應沒變,`IDENTITY` 不用改 | — | — |
| `features/backend/判定勝負.feature` | `features/backend/dsl.md` § 列舉值「下一步/對局結束」 | 跟著改實作 | — | Phase 2 |
| `features/backend/判定勝負.feature` | `features/backend/dsl.md` § 句型「"{玩家}" 已猜 "{猜測}"」 | 跟著改實作 | — | Phase 2 |
| `features/backend/判定勝負.feature` | `features/backend/dsl.md` § 句型「"{玩家們}" 依序看到下列猜測結果,沒有其他:」 | 跟著改實作 | — | Phase 2 |
| `features/backend/判定勝負.feature` | `features/backend/dsl.md` § 情境結束檢查「E4」 | 跟著改實作(相容擴充):新 E4 只拿掉「對局結束的房間已不在快照裡」一項,沒有新增斷言;實作改回舊行為(結束即關房)也不會讓剩下的兩項變紅,剩下的兩項(房裡都是開著的連線、離開的連線不在任何房間)照樣成立 | — | Phase 2 |
| `features/backend/判定勝負.feature` | `features/backend/dsl.md` § 情境結束檢查「E6」 | 不受影響:這個檔的情境都只有一局,依局分段後第一段就是舊定義的「第一則 over 之前」,之後的快照 `over` 都是 true、不取答案,判定和舊定義相同 | — | — |
| `features/backend/對戰中聊天.feature` | `features/backend/dsl.md` § 共用定義「動作紀錄」 | 不受影響:這個檔的 When 都是既有的動作種類,新增的「要求再來一局」與「等不到」只給語意寫明等不到不算失敗的新 When「要求再來一局」用,既有 When 的紀錄與 Then 的判定不變 | — | — |
| `features/backend/對戰中聊天.feature` | `features/backend/dsl.md` § 共用定義「對局結束訊息」 | 跟著改實作 | — | Phase 2 |
| `features/backend/對戰中聊天.feature` | `features/backend/dsl.md` § 共用定義「身分的代碼」 | 不受影響:只多列出 `rematchRequested` 的 `by` 與快照 `rematch` 的 key 也用身分代碼,`host`、`challenger` 的對應沒變,`IDENTITY` 不用改 | — | — |
| `features/backend/對戰中聊天.feature` | `features/backend/dsl.md` § 列舉值「下一步/對局結束」 | 跟著改實作 | — | Phase 2 |
| `features/backend/對戰中聊天.feature` | `features/backend/dsl.md` § 句型「"{玩家}" 已猜 "{猜測}"」 | 跟著改實作 | — | Phase 2 |
| `features/backend/對戰中聊天.feature` | `features/backend/dsl.md` § 情境結束檢查「E4」 | 跟著改實作(相容擴充):新 E4 只拿掉「對局結束的房間已不在快照裡」一項,沒有新增斷言;實作改回舊行為(結束即關房)也不會讓剩下的兩項變紅,剩下的兩項(房裡都是開著的連線、離開的連線不在任何房間)照樣成立 | — | Phase 2 |
| `features/backend/對戰中聊天.feature` | `features/backend/dsl.md` § 情境結束檢查「E6」 | 不受影響:這個檔的情境都只有一局,依局分段後第一段就是舊定義的「第一則 over 之前」,之後的快照 `over` 都是 true、不取答案,判定和舊定義相同 | — | — |
| `features/backend/房間關閉與聊天.feature` | `features/backend/dsl.md` § 共用定義「動作紀錄」 | 不受影響:這個檔的 When 都是既有的動作種類,新增的「要求再來一局」與「等不到」只給語意寫明等不到不算失敗的新 When「要求再來一局」用,既有 When 的紀錄與 Then 的判定不變 | — | — |
| `features/backend/房間關閉與聊天.feature` | `features/backend/dsl.md` § 共用定義「身分的代碼」 | 不受影響:只多列出 `rematchRequested` 的 `by` 與快照 `rematch` 的 key 也用身分代碼,`host`、`challenger` 的對應沒變,`IDENTITY` 不用改 | — | — |
| `features/backend/房間關閉與聊天.feature` | `features/backend/dsl.md` § 情境結束檢查「E4」 | 跟著改實作(相容擴充):新 E4 只拿掉「對局結束的房間已不在快照裡」一項,沒有新增斷言;實作改回舊行為(結束即關房)也不會讓剩下的兩項變紅,剩下的兩項(房裡都是開著的連線、離開的連線不在任何房間)照樣成立 | — | Phase 5 |
| `features/backend/房間關閉與聊天.feature` | `features/backend/dsl.md` § 情境結束檢查「E6」 | 不受影響:這個檔的情境都只有一局,依局分段後第一段就是舊定義的「第一則 over 之前」,之後的快照 `over` 都是 true、不取答案,判定和舊定義相同 | — | — |
| `features/backend/更換答案.feature` | `features/backend/dsl.md` § 共用定義「動作紀錄」 | 不受影響:這個檔的 When 都是既有的動作種類,新增的「要求再來一局」與「等不到」只給語意寫明等不到不算失敗的新 When「要求再來一局」用,既有 When 的紀錄與 Then 的判定不變 | — | — |
| `features/backend/更換答案.feature` | `features/backend/dsl.md` § 共用定義「紀錄寫法」 | 不受影響:這個檔的紀錄都寫「,傷害 N」或不寫傷害,沒有用到被拿掉的「,重複無傷害」;`guessed` 不再帶 `repeat` 由 T005、T006 依契約改 | — | — |
| `features/backend/更換答案.feature` | `features/backend/dsl.md` § 共用定義「身分的代碼」 | 不受影響:只多列出 `rematchRequested` 的 `by` 與快照 `rematch` 的 key 也用身分代碼,`host`、`challenger` 的對應沒變,`IDENTITY` 不用改 | — | — |
| `features/backend/更換答案.feature` | `features/backend/dsl.md` § 列舉值「下一步/對局結束」 | 跟著改實作 | — | Phase 2 |
| `features/backend/更換答案.feature` | `features/backend/dsl.md` § 句型「"{玩家}" 已猜 "{猜測}"」 | 跟著改實作 | — | Phase 2 |
| `features/backend/更換答案.feature` | `features/backend/dsl.md` § 句型「"{玩家們}" 收到猜測結果 "{紀錄}"」 | 不受影響:只拿掉「,重複無傷害」的寫法與 `repeat` 的比對,這個檔的紀錄都寫「,傷害 N」或不寫傷害;`guessed` 欄位清單拿掉 `repeat` 由 T005 改 | — | — |
| `features/backend/更換答案.feature` | `features/backend/dsl.md` § 情境結束檢查「E4」 | 跟著改實作(相容擴充):新 E4 只拿掉「對局結束的房間已不在快照裡」一項,沒有新增斷言;實作改回舊行為(結束即關房)也不會讓剩下的兩項變紅,剩下的兩項(房裡都是開著的連線、離開的連線不在任何房間)照樣成立 | — | Phase 2 |
| `features/backend/更換答案.feature` | `features/backend/dsl.md` § 情境結束檢查「E6」 | 不受影響:這個檔的情境都只有一局,依局分段後第一段就是舊定義的「第一則 over 之前」,之後的快照 `over` 都是 true、不取答案,判定和舊定義相同 | — | — |
| `features/backend/發動三連猜.feature` | `features/backend/dsl.md` § 共用定義「動作紀錄」 | 不受影響:這個檔的 When 都是既有的動作種類,新增的「要求再來一局」與「等不到」只給語意寫明等不到不算失敗的新 When「要求再來一局」用,既有 When 的紀錄與 Then 的判定不變 | — | — |
| `features/backend/發動三連猜.feature` | `features/backend/dsl.md` § 共用定義「身分的代碼」 | 不受影響:只多列出 `rematchRequested` 的 `by` 與快照 `rematch` 的 key 也用身分代碼,`host`、`challenger` 的對應沒變,`IDENTITY` 不用改 | — | — |
| `features/backend/發動三連猜.feature` | `features/backend/dsl.md` § 列舉值「下一步/對局結束」 | 跟著改實作 | — | Phase 2 |
| `features/backend/發動三連猜.feature` | `features/backend/dsl.md` § 句型「"{玩家}" 已猜 "{猜測}"」 | 跟著改實作 | — | Phase 2 |
| `features/backend/發動三連猜.feature` | `features/backend/dsl.md` § 情境結束檢查「E4」 | 跟著改實作(相容擴充):新 E4 只拿掉「對局結束的房間已不在快照裡」一項,沒有新增斷言;實作改回舊行為(結束即關房)也不會讓剩下的兩項變紅,剩下的兩項(房裡都是開著的連線、離開的連線不在任何房間)照樣成立 | — | Phase 2 |
| `features/backend/發動三連猜.feature` | `features/backend/dsl.md` § 情境結束檢查「E6」 | 不受影響:這個檔的情境都只有一局,依局分段後第一段就是舊定義的「第一則 over 之前」,之後的快照 `over` 都是 true、不取答案,判定和舊定義相同 | — | — |
| `features/backend/答案保密.feature` | `features/backend/dsl.md` § 共用定義「身分的代碼」 | 不受影響:只多列出 `rematchRequested` 的 `by` 與快照 `rematch` 的 key 也用身分代碼,`host`、`challenger` 的對應沒變,`IDENTITY` 不用改 | — | — |
| `features/backend/答案保密.feature` | `features/backend/dsl.md` § 列舉值「下一步/對局結束」 | 跟著改實作 | — | Phase 2 |
| `features/backend/答案保密.feature` | `features/backend/dsl.md` § 句型「"{玩家}" 已猜 "{猜測}"」 | 跟著改實作 | — | Phase 2 |
| `features/backend/答案保密.feature` | `features/backend/dsl.md` § 情境結束檢查「E4」 | 跟著改實作(相容擴充):新 E4 只拿掉「對局結束的房間已不在快照裡」一項,沒有新增斷言;實作改回舊行為(結束即關房)也不會讓剩下的兩項變紅,剩下的兩項(房裡都是開著的連線、離開的連線不在任何房間)照樣成立 | — | Phase 2 |
| `features/backend/答案保密.feature` | `features/backend/dsl.md` § 情境結束檢查「E6」 | 不受影響:這個檔的情境都只有一局,依局分段後第一段就是舊定義的「第一則 over 之前」,之後的快照 `over` 都是 true、不取答案,判定和舊定義相同 | — | — |
| `features/backend/訊息內容限制.feature` | `features/backend/dsl.md` § 共用定義「動作紀錄」 | 不受影響:這個檔的 When 都是既有的動作種類,新增的「要求再來一局」與「等不到」只給語意寫明等不到不算失敗的新 When「要求再來一局」用,既有 When 的紀錄與 Then 的判定不變 | — | — |
| `features/backend/訊息內容限制.feature` | `features/backend/dsl.md` § 共用定義「身分的代碼」 | 不受影響:只多列出 `rematchRequested` 的 `by` 與快照 `rematch` 的 key 也用身分代碼,`host`、`challenger` 的對應沒變,`IDENTITY` 不用改 | — | — |
| `features/backend/訊息內容限制.feature` | `features/backend/dsl.md` § 情境結束檢查「E4」 | 跟著改實作(相容擴充):新 E4 只拿掉「對局結束的房間已不在快照裡」一項,沒有新增斷言;實作改回舊行為(結束即關房)也不會讓剩下的兩項變紅,剩下的兩項(房裡都是開著的連線、離開的連線不在任何房間)照樣成立 | — | Phase 2 |
| `features/backend/訊息內容限制.feature` | `features/backend/dsl.md` § 情境結束檢查「E6」 | 不受影響:這個檔的情境都只有一局,依局分段後第一段就是舊定義的「第一則 over 之前」,之後的快照 `over` 都是 true、不取答案,判定和舊定義相同 | — | — |
| `features/backend/設定答案.feature` | `features/backend/dsl.md` § 共用定義「動作紀錄」 | 不受影響:這個檔的 When 都是既有的動作種類,新增的「要求再來一局」與「等不到」只給語意寫明等不到不算失敗的新 When「要求再來一局」用,既有 When 的紀錄與 Then 的判定不變 | — | — |
| `features/backend/設定答案.feature` | `features/backend/dsl.md` § 共用定義「身分的代碼」 | 不受影響:只多列出 `rematchRequested` 的 `by` 與快照 `rematch` 的 key 也用身分代碼,`host`、`challenger` 的對應沒變,`IDENTITY` 不用改 | — | — |
| `features/backend/設定答案.feature` | `features/backend/dsl.md` § 情境結束檢查「E4」 | 跟著改實作(相容擴充):新 E4 只拿掉「對局結束的房間已不在快照裡」一項,沒有新增斷言;實作改回舊行為(結束即關房)也不會讓剩下的兩項變紅,剩下的兩項(房裡都是開著的連線、離開的連線不在任何房間)照樣成立 | — | Phase 4 |
| `features/backend/設定答案.feature` | `features/backend/dsl.md` § 情境結束檢查「E6」 | 不受影響:這個檔的情境都只有一局,依局分段後第一段就是舊定義的「第一則 over 之前」,之後的快照 `over` 都是 true、不取答案,判定和舊定義相同 | — | — |
| `features/backend/輪流猜測.feature` | `features/backend/dsl.md` § 共用定義「動作紀錄」 | 不受影響:這個檔的 When 都是既有的動作種類,新增的「要求再來一局」與「等不到」只給語意寫明等不到不算失敗的新 When「要求再來一局」用,既有 When 的紀錄與 Then 的判定不變 | — | — |
| `features/backend/輪流猜測.feature` | `features/backend/dsl.md` § 共用定義「身分的代碼」 | 不受影響:只多列出 `rematchRequested` 的 `by` 與快照 `rematch` 的 key 也用身分代碼,`host`、`challenger` 的對應沒變,`IDENTITY` 不用改 | — | — |
| `features/backend/輪流猜測.feature` | `features/backend/dsl.md` § 列舉值「下一步/對局結束」 | 跟著改實作 | — | Phase 2 |
| `features/backend/輪流猜測.feature` | `features/backend/dsl.md` § 句型「"{玩家}" 已猜 "{猜測}"」 | 跟著改實作 | — | Phase 2 |
| `features/backend/輪流猜測.feature` | `features/backend/dsl.md` § 句型「"{玩家們}" 依序看到下列猜測結果,沒有其他:」 | 跟著改實作 | — | Phase 2 |
| `features/backend/輪流猜測.feature` | `features/backend/dsl.md` § 情境結束檢查「E4」 | 跟著改實作(相容擴充):新 E4 只拿掉「對局結束的房間已不在快照裡」一項,沒有新增斷言;實作改回舊行為(結束即關房)也不會讓剩下的兩項變紅,剩下的兩項(房裡都是開著的連線、離開的連線不在任何房間)照樣成立 | — | Phase 2 |
| `features/backend/輪流猜測.feature` | `features/backend/dsl.md` § 情境結束檢查「E6」 | 不受影響:這個檔的情境都只有一局,依局分段後第一段就是舊定義的「第一則 over 之前」,之後的快照 `over` 都是 true、不取答案,判定和舊定義相同 | — | — |
| `features/backend/進入房間.feature` | `features/backend/dsl.md` § 共用定義「動作紀錄」 | 不受影響:這個檔的 When 都是既有的動作種類,新增的「要求再來一局」與「等不到」只給語意寫明等不到不算失敗的新 When「要求再來一局」用,既有 When 的紀錄與 Then 的判定不變 | — | — |
| `features/backend/進入房間.feature` | `features/backend/dsl.md` § 共用定義「身分的代碼」 | 不受影響:只多列出 `rematchRequested` 的 `by` 與快照 `rematch` 的 key 也用身分代碼,`host`、`challenger` 的對應沒變,`IDENTITY` 不用改 | — | — |
| `features/backend/進入房間.feature` | `features/backend/dsl.md` § 情境結束檢查「E4」 | 跟著改實作(相容擴充):新 E4 只拿掉「對局結束的房間已不在快照裡」一項,沒有新增斷言;實作改回舊行為(結束即關房)也不會讓剩下的兩項變紅,剩下的兩項(房裡都是開著的連線、離開的連線不在任何房間)照樣成立 | — | Phase 2 |
| `features/backend/進入房間.feature` | `features/backend/dsl.md` § 情境結束檢查「E6」 | 不受影響:這個檔的情境都只有一局,依局分段後第一段就是舊定義的「第一則 over 之前」,之後的快照 `over` 都是 true、不取答案,判定和舊定義相同 | — | — |
| `features/backend/開始對局.feature` | `features/backend/dsl.md` § 共用定義「動作紀錄」 | 不受影響:這個檔的 When 都是既有的動作種類,新增的「要求再來一局」與「等不到」只給語意寫明等不到不算失敗的新 When「要求再來一局」用,既有 When 的紀錄與 Then 的判定不變 | — | — |
| `features/backend/開始對局.feature` | `features/backend/dsl.md` § 共用定義「身分的代碼」 | 不受影響:只多列出 `rematchRequested` 的 `by` 與快照 `rematch` 的 key 也用身分代碼,`host`、`challenger` 的對應沒變,`IDENTITY` 不用改 | — | — |
| `features/backend/開始對局.feature` | `features/backend/dsl.md` § 情境結束檢查「E4」 | 跟著改實作(相容擴充):新 E4 只拿掉「對局結束的房間已不在快照裡」一項,沒有新增斷言;實作改回舊行為(結束即關房)也不會讓剩下的兩項變紅,剩下的兩項(房裡都是開著的連線、離開的連線不在任何房間)照樣成立 | — | Phase 2 |
| `features/backend/開始對局.feature` | `features/backend/dsl.md` § 情境結束檢查「E6」 | 不受影響:這個檔的情境都只有一局,依局分段後第一段就是舊定義的「第一則 over 之前」,之後的快照 `over` 都是 true、不取答案,判定和舊定義相同 | — | — |
| `features/backend/離開與關房.feature` | `features/backend/dsl.md` § 共用定義「動作紀錄」 | 不受影響:這個檔的 When 都是既有的動作種類,新增的「要求再來一局」與「等不到」只給語意寫明等不到不算失敗的新 When「要求再來一局」用,既有 When 的紀錄與 Then 的判定不變 | — | — |
| `features/backend/離開與關房.feature` | `features/backend/dsl.md` § 共用定義「身分的代碼」 | 不受影響:只多列出 `rematchRequested` 的 `by` 與快照 `rematch` 的 key 也用身分代碼,`host`、`challenger` 的對應沒變,`IDENTITY` 不用改 | — | — |
| `features/backend/離開與關房.feature` | `features/backend/dsl.md` § 列舉值「下一步/對局結束」 | 跟著改實作 | — | Phase 6 |
| `features/backend/離開與關房.feature` | `features/backend/dsl.md` § 句型「"{玩家}" 已猜 "{猜測}"」 | 跟著改實作 | — | Phase 6 |
| `features/backend/離開與關房.feature` | `features/backend/dsl.md` § 情境結束檢查「E4」 | 跟著改實作(相容擴充):新 E4 只拿掉「對局結束的房間已不在快照裡」一項,沒有新增斷言;實作改回舊行為(結束即關房)也不會讓剩下的兩項變紅,剩下的兩項(房裡都是開著的連線、離開的連線不在任何房間)照樣成立 | — | Phase 6 |
| `features/backend/離開與關房.feature` | `features/backend/dsl.md` § 情境結束檢查「E6」 | 不受影響:這個檔的情境都只有一局,依局分段後第一段就是舊定義的「第一則 over 之前」,之後的快照 `over` 都是 true、不取答案,判定和舊定義相同 | — | — |
| `features/frontend/三連猜中的猜測紀錄與輪次.feature` | `features/frontend/dsl.md` § 共用定義「紀錄寫法」 | 不受影響:這個檔的紀錄都寫「,傷害 N」,沒有用到被拿掉的「,重複無傷害」 | — | — |
| `features/frontend/三連猜中的猜測紀錄與輪次.feature` | `features/frontend/dsl.md` § 列舉值「畫面/聊天區可以輸入」 | 不受影響:這個檔斷言「聊天區可以輸入」時都在房內或對戰畫面,新定義只多允許 `#view-result`,房內與對戰畫面的條件沒變 | — | — |
| `features/frontend/三連猜中的猜測紀錄與輪次.feature` | `features/frontend/dsl.md` § 句型「"{玩家}" 已猜 "{猜測}"」 | 跟著改實作 | — | Phase 9 |
| `features/frontend/三連猜中的猜測紀錄與輪次.feature` | `features/frontend/dsl.md` § 句型「"{玩家}" 已開始對局」 | 跟著改實作 | — | Phase 9 |
| `features/frontend/三連猜中的猜測紀錄與輪次.feature` | `features/frontend/dsl.md` § 句型「"{玩家們}" 在 {秒數} 秒內看到猜測紀錄多出 "{紀錄}"」 | 不受影響:只拿掉「,重複無傷害」的寫法,這個檔的紀錄都寫「,傷害 N」 | — | — |
| `features/frontend/三連猜中的猜測紀錄與輪次.feature` | `features/frontend/dsl.md` § 情境結束檢查「E7」 | 不受影響:這個檔的情境都只有一局,依局分段後第一段就是舊定義的「第一則 over 之前」,之後的快照 `over` 都是 true、不取答案,判定和舊定義相同 | — | — |
| `features/frontend/三連猜按鈕與技能狀態.feature` | `features/frontend/dsl.md` § 列舉值「畫面/聊天區可以輸入」 | 不受影響:這個檔斷言「聊天區可以輸入」時都在房內或對戰畫面,新定義只多允許 `#view-result`,房內與對戰畫面的條件沒變 | — | — |
| `features/frontend/三連猜按鈕與技能狀態.feature` | `features/frontend/dsl.md` § 句型「"{玩家}" 已猜 "{猜測}"」 | 跟著改實作 | — | Phase 12 |
| `features/frontend/三連猜按鈕與技能狀態.feature` | `features/frontend/dsl.md` § 句型「"{玩家}" 已開始對局」 | 跟著改實作 | — | Phase 12 |
| `features/frontend/三連猜按鈕與技能狀態.feature` | `features/frontend/dsl.md` § 情境結束檢查「E7」 | 不受影響:這個檔的情境都只有一局,依局分段後第一段就是舊定義的「第一則 over 之前」,之後的快照 `over` 都是 true、不取答案,判定和舊定義相同 | — | — |
| `features/frontend/三連猜與勝負.feature` | `features/frontend/dsl.md` § 共用定義「紀錄寫法」 | 不受影響:這個檔的紀錄都寫「,傷害 N」,沒有用到被拿掉的「,重複無傷害」 | — | — |
| `features/frontend/三連猜與勝負.feature` | `features/frontend/dsl.md` § 列舉值「畫面/結果畫面」 | 跟著改實作 | — | Phase 13 |
| `features/frontend/三連猜與勝負.feature` | `features/frontend/dsl.md` § 列舉值「畫面/聊天區可以輸入」 | 不受影響:這個檔斷言「聊天區可以輸入」時都在房內或對戰畫面,新定義只多允許 `#view-result`,房內與對戰畫面的條件沒變 | — | — |
| `features/frontend/三連猜與勝負.feature` | `features/frontend/dsl.md` § 句型「"{玩家}" 已猜 "{猜測}"」 | 跟著改實作 | — | Phase 13 |
| `features/frontend/三連猜與勝負.feature` | `features/frontend/dsl.md` § 句型「"{玩家}" 已開始對局」 | 跟著改實作 | — | Phase 13 |
| `features/frontend/三連猜與勝負.feature` | `features/frontend/dsl.md` § 句型「"{玩家們}" 在 {秒數} 秒內看到猜測紀錄多出 "{紀錄}"」 | 不受影響:只拿掉「,重複無傷害」的寫法,這個檔的紀錄都寫「,傷害 N」 | — | — |
| `features/frontend/三連猜與勝負.feature` | `features/frontend/dsl.md` § 句型「結果畫面顯示:」 | 跟著改實作 | — | Phase 13 |
| `features/frontend/三連猜與勝負.feature` | `features/frontend/dsl.md` § 情境結束檢查「E7」 | 不受影響:這個檔的情境都只有一局,依局分段後第一段就是舊定義的「第一則 over 之前」,之後的快照 `over` 都是 true、不取答案,判定和舊定義相同 | — | — |
| `features/frontend/傳送與顯示訊息.feature` | `features/frontend/dsl.md` § 列舉值「畫面/聊天區可以輸入」 | 不受影響:這個檔斷言「聊天區可以輸入」時都在房內或對戰畫面,新定義只多允許 `#view-result`,房內與對戰畫面的條件沒變 | — | — |
| `features/frontend/傳送與顯示訊息.feature` | `features/frontend/dsl.md` § 情境結束檢查「E7」 | 不受影響:這個檔的情境都只有一局,依局分段後第一段就是舊定義的「第一則 over 之前」,之後的快照 `over` 都是 true、不取答案,判定和舊定義相同 | — | — |
| `features/frontend/對戰中聊天.feature` | `features/frontend/dsl.md` § 列舉值「畫面/聊天區可以輸入」 | 不受影響:這個檔斷言「聊天區可以輸入」時都在房內或對戰畫面,新定義只多允許 `#view-result`,房內與對戰畫面的條件沒變 | — | — |
| `features/frontend/對戰中聊天.feature` | `features/frontend/dsl.md` § 句型「"{玩家}" 已猜 "{猜測}"」 | 跟著改實作 | — | Phase 9 |
| `features/frontend/對戰中聊天.feature` | `features/frontend/dsl.md` § 句型「"{玩家}" 已開始對局」 | 跟著改實作 | — | Phase 9 |
| `features/frontend/對戰中聊天.feature` | `features/frontend/dsl.md` § 情境結束檢查「E7」 | 不受影響:這個檔的情境都只有一局,依局分段後第一段就是舊定義的「第一則 over 之前」,之後的快照 `over` 都是 true、不取答案,判定和舊定義相同 | — | — |
| `features/frontend/對手離開.feature` | `features/frontend/dsl.md` § 列舉值「畫面/結果畫面」 | 不受影響:只斷言「沒有出現結果畫面」,新定義改的是結果畫面出現時房間還在的條件,對局中離開本來就不顯示 `#view-result` | — | — |
| `features/frontend/對手離開.feature` | `features/frontend/dsl.md` § 列舉值「畫面/聊天區可以輸入」 | 不受影響:這個檔斷言「聊天區可以輸入」時都在房內或對戰畫面,新定義只多允許 `#view-result`,房內與對戰畫面的條件沒變 | — | — |
| `features/frontend/對手離開.feature` | `features/frontend/dsl.md` § 句型「"{玩家}" 已開始對局」 | 跟著改實作 | — | Phase 9 |
| `features/frontend/對手離開.feature` | `features/frontend/dsl.md` § 情境結束檢查「E7」 | 不受影響:這個檔的情境都只有一局,依局分段後第一段就是舊定義的「第一則 over 之前」,之後的快照 `over` 都是 true、不取答案,判定和舊定義相同 | — | — |
| `features/frontend/更換答案.feature` | `features/frontend/dsl.md` § 列舉值「畫面/聊天區可以輸入」 | 不受影響:這個檔斷言「聊天區可以輸入」時都在房內或對戰畫面,新定義只多允許 `#view-result`,房內與對戰畫面的條件沒變 | — | — |
| `features/frontend/更換答案.feature` | `features/frontend/dsl.md` § 句型「"{玩家}" 已猜 "{猜測}"」 | 跟著改實作 | — | Phase 14 |
| `features/frontend/更換答案.feature` | `features/frontend/dsl.md` § 句型「"{玩家}" 已開始對局」 | 跟著改實作 | — | Phase 14 |
| `features/frontend/更換答案.feature` | `features/frontend/dsl.md` § 情境結束檢查「E7」 | 不受影響:這個檔的情境都只有一局,依局分段後第一段就是舊定義的「第一則 over 之前」,之後的快照 `over` 都是 true、不取答案,判定和舊定義相同 | — | — |
| `features/frontend/聊天區的開放與關閉.feature` | `features/frontend/dsl.md` § 列舉值「畫面/結果畫面」 | 跟著改實作 | — | Phase 9 |
| `features/frontend/聊天區的開放與關閉.feature` | `features/frontend/dsl.md` § 列舉值「畫面/聊天區可以輸入」 | 不受影響:這個檔斷言「聊天區可以輸入」時都在房內或對戰畫面,新定義只多允許 `#view-result`,房內與對戰畫面的條件沒變 | — | — |
| `features/frontend/聊天區的開放與關閉.feature` | `features/frontend/dsl.md` § 句型「"{玩家}" 已猜 "{猜測}"」 | 跟著改實作 | — | Phase 9 |
| `features/frontend/聊天區的開放與關閉.feature` | `features/frontend/dsl.md` § 句型「"{玩家}" 已開始對局」 | 跟著改實作 | — | Phase 9 |
| `features/frontend/聊天區的開放與關閉.feature` | `features/frontend/dsl.md` § 情境結束檢查「E7」 | 不受影響:這個檔的情境都只有一局,依局分段後第一段就是舊定義的「第一則 over 之前」,之後的快照 `over` 都是 true、不取答案,判定和舊定義相同 | — | — |
| `features/frontend/配對並開始對局.feature` | `features/frontend/dsl.md` § 列舉值「畫面/聊天區可以輸入」 | 不受影響:這個檔斷言「聊天區可以輸入」時都在房內或對戰畫面,新定義只多允許 `#view-result`,房內與對戰畫面的條件沒變 | — | — |
| `features/frontend/配對並開始對局.feature` | `features/frontend/dsl.md` § 情境結束檢查「E7」 | 不受影響:這個檔的情境都只有一局,依局分段後第一段就是舊定義的「第一則 over 之前」,之後的快照 `over` 都是 true、不取答案,判定和舊定義相同 | — | — |

可能波及:15 個檔(`features/backend/三連猜中的猜測與換人.feature`、`features/backend/傳送訊息.feature`、`features/backend/對戰中聊天.feature`、`features/backend/更換答案.feature`、`features/backend/發動三連猜.feature`、`features/backend/答案保密.feature`、`features/backend/訊息內容限制.feature`、`features/backend/輪流猜測.feature`、`features/backend/進入房間.feature`、`features/backend/開始對局.feature`、`features/frontend/三連猜中的猜測紀錄與輪次.feature`、`features/frontend/傳送與顯示訊息.feature`、`features/frontend/對戰中聊天.feature`、`features/frontend/對手離開.feature`、`features/frontend/配對並開始對局.feature`),不逐列判讀

追不到:11 項
- `techstack.md` § 一覽列「`Bun.serve`」:只多列出同一條 `/ws` 上的 `rematch`、`rematchRequested`、`rematchStarted`;產品碼在 `src/room.ts` 的 `Lobby.handleMessage` 白名單加 `rematch`,由 T009 改;`src/server.ts` 與測試端啟動伺服器的 `backend/framework/server.py`、`frontend/src/support/server.ts` 的啟動方式不變,既有 Step Definition 不受影響
- `techstack.md` § 一覽列「`src/room.ts` 的房間狀態」:產品碼 `src/room.ts` 由 T006(`over`、不關房、快照帶 `over` 與 `rematch`)、T009(`rematch`、`resetGame()`)、T021(傷害照公式)、T023(刪 `Room.guessed`)改;測試只經狀態快照看到它,後端快照是 dict 不必改,`frontend/src/support/server.ts` 的 `RoomSnap` 補 `over`、`rematch` 由 T024 改
- `techstack.md` § 一覽列「記憶體 `Map`」:只改說明(對局結束不關房、有人離開才關房);產品碼由 T006 改,沒有既有 Step Definition 讀這一列
- `techstack.md` § 一覽列「原生 HTML / CSS / JS」:`public/index.html`、`public/style.css` 由 T025、T028、T033 改;受影響的既有測試碼是 `frontend/src/support/enums.ts`、`frontend/src/steps/共用/畫面判斷.ts`(結果畫面與聊天區的畫面列舉,T024、T027 改)與 `frontend/src/steps/對局/_對局_讀猜測紀錄.ts`(紀錄不再有「,重複無傷害」,T027 改)
- `techstack.md` § 自寫取代套件「HP、傷害與更換答案的判定」:只拿掉重複猜測的說明;`src/room.ts` 的重複判定由 T021(傷害照公式)與 T023(刪 `Room.guessed`)拿掉;沒有既有 Step Definition 讀這一列
- `techstack.md` § 刻意不用「前端自己扣 HP」:只改理由的措辭(重複猜測已取消),沒有程式或測試受影響
- `contracts/game.asyncapi.yaml` § `components.messages.guessed`:`required` 拿掉 `repeat`;`backend/framework/contract.py`、`frontend/src/support/contract.ts` 執行時讀契約、不必改碼;`backend/features/steps/對局/_對局_猜測回應.py` 的 `GUESSED_KEYS` 拿掉 `repeat`(13 欄變 12 欄)由 T005 改,`backend/features/steps/對局/猜測結果.py` 不再比對 `repeat` 由 T008 改,產品碼的 `guessed` 拿掉 `repeat` 由 T006 改
- `features/backend/dsl.md` § 介面來源「`started` 的 `hp`、`guessed` 的 `damage`、`hp`、`mustSwap`、`over` 的 `hp`」(原「`started` 的 `hp`、`guessed` 的 `damage`、`repeat`、`hp`、`mustSwap`、`over` 的 `hp`」):同上一項,由 T005、T006 改
- `features/frontend/dsl.md` § 介面來源「聊天區 DOM 識別」:結果畫面也有 `#chat`;讀聊天區的 `frontend/src/support/recorder.js` 以 `#chat` 判斷顯示,不分畫面,不必改;斷言結果畫面聊天區的新 Then 由 T024 寫
- `features/frontend/dsl.md` § 介面來源「猜測紀錄每則依序是 .who、.tiles、.ab、.dmg、.triple」:`.dmg` 不再有「,重複無傷害」;`frontend/src/steps/對局/_對局_讀猜測紀錄.ts` 的 `LOG_RE` 由 T027 改,產品碼的 `repeat` 分支由 T033 刪
- `features/frontend/dsl.md` § 介面來源「started、guessed、over 的 HP 與傷害欄位」:`guessed` 不再有 `repeat`;前端只讀 `damage`、`hp`,`public/index.html` 讀 `m.repeat` 的地方由 T033 刪,既有 Step Definition 不讀 `repeat`

---

## Phase 1: Setup (Shared Infrastructure)

- [x] T001 退役 `002-in-game-chat` 的 acceptance:從 `frontend/playwright.acceptance.config.ts` 移除專案 `002-旅程`(`chatDir` 與它的註解),`frontend/playwright.config.ts` 專案 `main` 的 `steps` 拿掉 `'!src/steps/旅程/**'`,刪掉 `frontend/src/steps/旅程/`;Feature File 留在 Plan 不動;完成條件:`git grep -l "specs/plans/002-in-game-chat/features/acceptance" -- . ':(exclude)specs' ':(exclude)*.md'` 沒有結果,`cd frontend && npx bddgen && npx playwright test --list` 沒有未定義或重複定義的步驟
  - 📎 `spec.md` § 使用者故事 1
- [x] T002 退役 `003-triple-guess-skill` 的 acceptance:從 `frontend/playwright.acceptance.config.ts` 移除專案 `003-三連猜旅程`(`triplesDir` 與它的註解),`frontend/playwright.config.ts` 專案 `main` 的 `steps` 拿掉 `'!src/steps/三連猜旅程/**'`,刪掉 `frontend/src/steps/三連猜旅程/`;`src/steps/對局/猜測.ts` 與 `src/steps/*/情境結束檢查.ts` 是 Truth 回歸在用的步驟,留著;Feature File 留在 Plan 不動;完成條件:`git grep -l "specs/plans/003-triple-guess-skill/features/acceptance" -- . ':(exclude)specs' ':(exclude)*.md'` 沒有結果,`cd frontend && npx bddgen && npx playwright test --list` 沒有未定義或重複定義的步驟
  - 📎 `spec.md` § 使用者故事 1
- [x] T003 退役 `004-hp-damage-battle` 的 acceptance:從 `frontend/playwright.acceptance.config.ts` 移除專案 `004-HP旅程`(`hpDir` 與它的註解),`frontend/playwright.config.ts` 專案 `main` 的 `steps` 拿掉 `'!src/steps/HP旅程/**'`,刪掉 `frontend/src/steps/HP旅程/`;`src/steps/對局/猜測.ts` 與 `src/steps/*/情境結束檢查.ts` 是 Truth 回歸在用的步驟,留著;Feature File 留在 Plan 不動;完成條件:`git grep -l "specs/plans/004-hp-damage-battle/features/acceptance" -- . ':(exclude)specs' ':(exclude)*.md'` 沒有結果,`cd frontend && npx bddgen && npx playwright test --list` 沒有未定義或重複定義的步驟
  - 📎 `spec.md` § 使用者故事 1
- [x] T004a 在 `frontend/playwright.acceptance.config.ts` 加 `defineBddConfig`,成為 Playwright 專案 `005-再來一局旅程`:`features` 只有 `'../specs/plans/005-rematch-same-room/features/acceptance/*.feature'`,`outputDir` 是 `.features-gen-005-acceptance`,`steps` 列 `src/steps/再來一局旅程/**/*.ts`、`src/steps/對局/猜測.ts`、`src/steps/*/情境結束檢查.ts`、`src/support/fixtures.ts`,`missingSteps: 'fail-on-run'`;完成條件:`cd frontend && npx bddgen -c playwright.acceptance.config.ts` 沒有 `Multiple definitions`
  - 📎 `plan.md` § Q16
- [x] T004b 在 `frontend/playwright.config.ts` 專案 `main` 的 `steps` 加 `'!src/steps/再來一局旅程/**'`;完成條件:`cd frontend && npx bddgen --tags "not @人工" && npx playwright test --list specs/truth/features/frontend` 沒有 `Multiple definitions`
  - 📎 `plan.md` § Q16

---

## Phase 2: `features/backend/判定勝負.feature`

- **Endpoint**:E2 後端 WebSocket 訊息協定
- **範圍**:MODIFY Rule「對局結束後,猜測必須被拒絕」(原「對局結束後房間關閉,不能再猜」)
- **Story**:US1(P1)🎯 MVP
- **Runner**:`cd backend && uv run behave --tags="not @人工" ../specs/truth/features/backend/判定勝負.feature`
- ⚙ `specs/truth/contracts/game.asyncapi.yaml` § `operations.receiveGuess`(對局結束後回 `GAME_OVER`)、`operations.sendOver`(對局結束不關房)、`operations.sendError`(`GAME_OVER`)、`components.schemas.Error`(`GAME_OVER`)、`operations.sendGuessed`(拿掉 `repeat`)、`components.messages.guessed`(拿掉 `repeat`)、`components.schemas.Guessed`(拿掉 `repeat`)
- 📎 `spec.md` § CH-001、FR-005;`specs/truth/features/backend/dsl.md` § 共用定義「對局結束訊息」、情境結束檢查「E4」、情境結束檢查「E6」、列舉值「下一步/對局結束」、句型「"{玩家}" 已猜 "{猜測}"」、句型「"{玩家們}" 依序看到下列猜測結果,沒有其他:」、介面來源「`started` 的 `hp`、`guessed` 的 `damage`、`hp`、`mustSwap`、`over` 的 `hp`」(原「`started` 的 `hp`、`guessed` 的 `damage`、`repeat`、`hp`、`mustSwap`、`over` 的 `hp`」);`research.md` § R1、R3;`plan.md` § Q3

- [x] T005 🔴 /bdd Red:在 `backend/features/steps/共用/被拒絕.py`(`REASON` 加「對局已結束」`("GAME_OVER", "對局已結束")`)寫這個檔這次範圍的 Step Definition(`@005-US1-BE-01`),每個 Scenario 都有紅燈證據;共用定義「對局結束訊息」、E4、E6、列舉值「下一步/對局結束」與句型「已猜」「依序看到下列猜測結果,沒有其他:」改了,`backend/features/steps/對局/猜測.py`(Given「已猜」的 ② 對局結束時改成該房還在、`over` 為 true、`hp` 等於這則訊息的 `hp`)、`backend/features/steps/對局/對局結束.py`(`check_over` 的 ② 改成房間還在、`host`、`challenger` 和動作前相同、`over` 為 true、`rematch` 完整等於兩個 false)、`backend/features/steps/對局/_對局_列舉.py`(下一步「對局結束」的快照條件改成該房還在、`over` 為 true)、`backend/framework/endchecks.py`(E4 拿掉「對局結束的房間已不在快照裡」)、`backend/features/steps/答案/情境結束檢查.py`(E6 依收到的每一則 `over` 分段,第 k 段只取 `over` 為 false 的快照中對手的答案)、`backend/features/steps/對局/猜測紀錄.py`(紀錄的解析拿掉「,重複無傷害」)、`backend/features/steps/對局/_對局_猜測回應.py`(`GUESSED_KEYS` 拿掉 `repeat`,13 欄變 12 欄)裡照舊定義寫的步驟跟著改;新增步驟後執行 `python3 scripts/check_steps_layout.py` 確認目錄規範
- [x] T006 🟢 /bdd Green:在 `src/room.ts` 讓這個檔全綠(`Room` 加 `over`、`rematch: Record<Role, boolean>`;`Lobby.guess` 結束對局時不再 `closeRoom`,改設 `over = true`,最前面查 `room.over` 回 `GAME_OVER`「對局已結束」;`guessed` 拿掉 `repeat` 欄,重複的傷害 0 先留著給 T021;`Lobby.snapshot` 加 `over`、`rematch`),直到 phase 的 Runner 與被波及的 `specs/truth/features/backend/三連猜中的猜測與換人.feature`、`specs/truth/features/backend/傳送訊息.feature`、`specs/truth/features/backend/對戰中聊天.feature`、`specs/truth/features/backend/更換答案.feature`、`specs/truth/features/backend/發動三連猜.feature`、`specs/truth/features/backend/答案保密.feature`、`specs/truth/features/backend/訊息內容限制.feature`、`specs/truth/features/backend/輪流猜測.feature`、`specs/truth/features/backend/進入房間.feature`、`specs/truth/features/backend/開始對局.feature` 全綠;新的錯誤碼另一份清單 `public/index.html` 的 `onError` 由 T028 加
- [x] T007 🔵 /bdd Refactor:範圍限 `src/`、`backend/features/steps/`、`backend/framework/`

---

## Phase 3: `features/backend/再來一局.feature`

- **Endpoint**:E2 後端 WebSocket 訊息協定
- **範圍**:ADD (整個檔)
- **Story**:US1(P1)
- **Runner**:`cd backend && uv run behave --tags="not @人工" ../specs/truth/features/backend/再來一局.feature`
- ⚙ `specs/truth/contracts/game.asyncapi.yaml` § `operations.receiveRematch`、`operations.sendRematchRequested`、`operations.sendRematchStarted`、`components.messages.rematch`、`components.messages.rematchRequested`、`components.messages.rematchStarted`、`components.schemas.Rematch`、`components.schemas.RematchRequested`、`components.schemas.RematchStarted`、`operations.sendError`(`GAME_NOT_OVER`)、`components.schemas.Error`(`GAME_NOT_OVER`)、`operations.receiveTriple`(對局結束後回 `GAME_OVER`)、`operations.receiveSwap`(對局結束後回 `GAME_OVER`)、`operations.receiveSetSecret`(新一局再設定一次)、`operations.receiveStart`(新一局由房主開始)、`operations.sendStarted`(新一局 HP 100、三連猜可用)、`operations.receiveGuess`(新一局依新答案計算)、`operations.receiveChat`(對局結束後照常轉送)、`operations.sendChatted`(聊天紀錄跨局保留)
- 📎 `spec.md` § FR-002、FR-003、FR-004、FR-005、FR-006、FR-007、NFR-001、SC-001;`specs/truth/features/backend/dsl.md` § 共用定義「動作紀錄」、共用定義「身分的代碼」、共用定義「紀錄寫法」、句型「"{玩家們}" 收到猜測結果 "{紀錄}"」;`research.md` § R1、R2;`plan.md` § Q1、Q2、Q3

- [x] T008 🔴 /bdd Red:在 `backend/features/steps/房間/再來一局.py`(新檔,Given「"{玩家}" 已要求再來一局」、When「"{玩家}" 要求再來一局」)、`backend/features/steps/答案/設定答案.py`(Given「"{玩家}" 已設定答案 "{答案}"」)、`backend/features/steps/房間/進入房間.py`(Then「房號 "{房號}" 的房主仍是 "{房主}"、挑戰者仍是 "{挑戰者}"」)、`backend/features/steps/共用/被拒絕.py`(Then「前一個動作沒有收到任何回應,也沒有改變任何狀態」;`REASON` 加「對局還沒結束」`("GAME_NOT_OVER", "對局還沒結束")`)寫這個檔的 Step Definition,每個 Scenario 都有紅燈證據;共用定義「動作紀錄」「身分的代碼」「紀錄寫法」與句型「收到猜測結果」改了,`backend/framework/world.py`(動作 kind 加 `rematch`;When 語意寫明「等不到不算失敗」時記下「等不到:<條件>」,Then 讀到它一律失敗)、`backend/features/steps/共用/_共用_列舉.py`(NOTIFICATION 加「房主想再來一局」「挑戰者想再來一局」「新一局開始準備」)、`backend/features/steps/共用/_共用_通知判定.py`(`find_cause` 認 `rematch` 與 `rematchRequested.by`,`check_notification_state` 加比 `over`、`rematch`、`secrets`)、`backend/features/steps/對局/猜測結果.py`(`_RECORD` 拿掉「,重複無傷害」的分支,有「,傷害 N」才比 `damage`,不再比 `repeat`)裡照舊定義寫的步驟跟著改;新增步驟後執行 `python3 scripts/check_steps_layout.py` 確認目錄規範
- [x] T009 🟢 /bdd Green:在 `src/room.ts` 讓這個檔全綠(`Lobby.handleMessage` 的 `inRoom` 加 `rematch`;新的 `Lobby.rematch` 照 `research.md` R1:`over` 為假回 `GAME_NOT_OVER`、自己已要求過什麼都不做、記下要求並廣播 `rematchRequested`、雙方都要求時 `Room.resetGame()` 並廣播 `rematchStarted`;`Room.resetGame()` 把 `secrets`、`started`、`over`、`turn`、`lastChance`、`tripleUsed`、`tripleLeft`、`hp`、`mustSwap`、`cracked`、`rematch` 設回新房的初始值,`chat` 不動;`Lobby.triple`、`Lobby.swap` 最前面查 `room.over` 回 `GAME_OVER`)
- [x] T010 🔵 /bdd Refactor:範圍限 `src/`、`backend/features/steps/`、`backend/framework/`

---

## Phase 4: `features/backend/設定答案.feature`

- **Endpoint**:E2 後端 WebSocket 訊息協定
- **範圍**:MODIFY Rule「除了被猜中 4A 後輪到自己時的更換,每一局的答案只能設定一次」(原「除了被猜中 4A 後輪到自己時的更換,答案只能設定一次」)
- **Story**:US1(P1)
- **Runner**:`cd backend && uv run behave --tags="not @人工" ../specs/truth/features/backend/設定答案.feature`
- ⚙ `specs/truth/contracts/game.asyncapi.yaml` § `operations.receiveSetSecret`(新一局再設定一次)
- 📎 `spec.md` § CH-003、FR-004;`research.md` § R1;`plan.md` § Q3

- [x] T011 🔴 /bdd Red:在 `backend/features/steps/答案/設定答案.py`、`backend/features/steps/房間/再來一局.py`(Given「已要求再來一局」「已設定答案」已由 T008 寫好,沿用)寫這個檔這次範圍的 Step Definition(`@005-US1-BE-08`);這個檔的既有 Scenario 照 T005 改過的步驟跑;US1-BE-08 會被 T009 做到(`Room.resetGame()` 清空 `secrets`,`Lobby.setSecret` 的 `SECRET_ALREADY_SET` 不再觸發),整個檔寫成對照組:每個 Scenario 先執行確認通過,再暫時放入第一種錯誤實作確認斷言失敗後撤回(US1-BE-08:`resetGame()` 沒有清空 `secrets`)
- [x] T012 🟢 /bdd Green:這個檔由 T009 做到,確認 `src/room.ts` 不需要為它改程式碼;紅燈時若有 Scenario 其實沒有通過,才在 `src/room.ts` 只寫讓它通過的程式碼
- [x] T013 🔵 /bdd Refactor:範圍限 `src/`、`backend/features/steps/`

---

## Phase 5: `features/backend/房間關閉與聊天.feature`

- **Endpoint**:E2 後端 WebSocket 訊息協定
- **範圍**:MODIFY Rule「對局結束後,雙方傳的訊息都必須送給雙方」(原「對局結束後,雙方傳訊息都必須被拒絕」);MODIFY Rule「有人離開時,房間連同聊天紀錄必須一起刪除」
- **Story**:US1(P1)
- **Runner**:`cd backend && uv run behave --tags="not @人工" ../specs/truth/features/backend/房間關閉與聊天.feature`
- ⚙ `specs/truth/contracts/game.asyncapi.yaml` § `operations.receiveChat`(對局結束後照常轉送)、`operations.sendChatted`(對局結束後送給雙方)、`operations.sendLeft`(已要求再來一局後與新一局準備中離開)
- 📎 `spec.md` § CH-002、CH-031、FR-007、FR-008;`research.md` § R1

- [x] T014 🔴 /bdd Red:在 `backend/features/steps/聊天/傳送訊息.py`、`backend/features/steps/聊天/收到訊息.py`、`backend/features/steps/房間/離開房間.py`、`backend/features/steps/房間/再來一局.py`(Given「已要求再來一局」「已設定答案」已由 T008 寫好,沿用)寫這個檔這次範圍的 Step Definition(`@005-US1-BE-02`、`@005-US1-BE-15`);這個檔的既有 Scenario 照 T005 改過的步驟跑;US1-BE-02 會被 T006 做到(對局結束不關房,`Lobby.chat` 只查 `conn.room` 與 `room.challenger`),US1-BE-15 的兩例會被既有的 `src/room.ts` `Lobby.handleClose`、`Lobby.closeRoom` 與 T009 做到(離開就關房,`rematch` 隨房間刪除),整個檔寫成對照組:每個 Scenario 先執行確認通過,再暫時放入第一種錯誤實作確認斷言失敗後撤回(US1-BE-02:`over` 為 true 時 `Lobby.chat` 回 `NOT_IN_ROOM`;US1-BE-15:有人已要求再來一局時離開不刪房間)
- [x] T015 🟢 /bdd Green:這個檔由 T006、T009 做到,確認 `src/room.ts` 不需要為它改程式碼;紅燈時若有 Scenario 其實沒有通過,才在 `src/room.ts` 只寫讓它通過的程式碼
- [x] T016 🔵 /bdd Refactor:範圍限 `src/`、`backend/features/steps/`

---

## Phase 6: `features/backend/離開與關房.feature`

- **Endpoint**:E2 後端 WebSocket 訊息協定
- **範圍**:MODIFY Rule「有人離開時,另一方必須在 1 秒內收到對手已離開」
- **Story**:US1(P1)
- **Runner**:`cd backend && uv run behave --tags="not @人工" ../specs/truth/features/backend/離開與關房.feature`
- ⚙ `specs/truth/contracts/game.asyncapi.yaml` § `operations.sendLeft`(已要求再來一局後與新一局準備中離開)
- 📎 `spec.md` § CH-030、FR-008、NFR-001;`research.md` § R1

- [x] T017 🔴 /bdd Red:在 `backend/features/steps/房間/離開房間.py`、`backend/features/steps/共用/通知.py`、`backend/features/steps/房間/再來一局.py`(Given「已要求再來一局」「已設定答案」已由 T008 寫好,沿用)寫這個檔這次範圍的 Step Definition(`@005-US1-BE-14`);這個檔的既有 Scenario 照 T005 改過的步驟跑;US1-BE-14 的兩例會被既有的 `src/room.ts` `Lobby.handleClose`(離開就通知對手 `left`)與 T009 做到,整個檔寫成對照組:每個 Scenario 先執行確認通過,再暫時放入第一種錯誤實作確認斷言失敗後撤回(US1-BE-14:`over` 為 true 或新一局準備中離開時不送 `left`)
- [x] T018 🟢 /bdd Green:這個檔由 T009 做到,確認 `src/room.ts` 不需要為它改程式碼;紅燈時若有 Scenario 其實沒有通過,才在 `src/room.ts` 只寫讓它通過的程式碼
- [x] T019 🔵 /bdd Refactor:範圍限 `src/`、`backend/features/steps/`

---

## Phase 7: `features/backend/HP與傷害.feature`

- **Endpoint**:E2 後端 WebSocket 訊息協定
- **範圍**:MODIFY Rule「沒有猜中 4A 的一手,傷害必須是 10×A + 4×B」;MODIFY Rule「每一手的傷害必須扣在對手的 HP 上」
- **Story**:US2(P2)
- **Runner**:`cd backend && uv run behave --tags="not @人工" ../specs/truth/features/backend/HP與傷害.feature`
- ⚙ `specs/truth/contracts/game.asyncapi.yaml` § `operations.receiveGuess`(重送猜過的數字照公式扣血)、`operations.sendGuessed`(重送的那一手 `damage` 照公式)
- 📎 `spec.md` § CH-028、CH-029、FR-009、SC-004;`research.md` § R3

- [x] T020 🔴 /bdd Red:在 `backend/features/steps/對局/HP與傷害.py`、`backend/features/steps/對局/猜測結果.py` 寫這個檔這次範圍的 Step Definition(`@005-US2-BE-01`、`@005-US2-BE-02`),每個 Scenario 都有紅燈證據;這個檔的既有 Scenario 照 T005、T008 改過的步驟跑
- [x] T021 🟢 /bdd Green:在 `src/room.ts` 讓這個檔全綠(`Lobby.guess` 的傷害一律 `damage(a, b)`,拿掉 `repeat ? 0 :`)
- [x] T022 🔵 /bdd Refactor:範圍限 `src/`、`backend/features/steps/`

---

## Phase 8: `features/backend/重複猜測.feature`

- **Endpoint**:E2 後端 WebSocket 訊息協定
- **範圍**:DELETE (整個檔)
- 📎 `spec.md` § CH-004、CH-005、CH-006、CH-007、CH-008、FR-009;`research.md` § R3

- [x] T023 🗑 移除:刪掉 `src/room.ts` 裡已經沒有作用的重複判定:`Room.guessed` 欄位與它的初始值、`Lobby.guess` 的 `const repeat` 與 `room.guessed[…].add`、`Lobby.swap` 的 `room.guessed[opponent(role)].clear()` 與它的註解;被刪的檔用到的句型都還有其他 Feature File 在用(`shared_sentences`):「房號 "{房號}" 的房間裡有:」「"{玩家}" 已開始對局」「"{玩家}" 已猜 "{猜測}"」「"{玩家}" 猜 "{猜測}"」「"{玩家們}" 收到猜測結果 "{紀錄}"」「"{玩家}" 已發動三連猜」「"{玩家們}" 收到兩人的 HP 是房主 {房主HP}、挑戰者 {挑戰者HP}」(`features/backend/HP與傷害.feature`、`features/backend/再來一局.feature`、`features/backend/開始對局.feature` 等)、「"{玩家們}" 收到下一手是 "{下一步}"」(`features/backend/輪流猜測.feature`、`features/backend/判定勝負.feature`、`features/backend/三連猜中的猜測與換人.feature`)、「"{玩家們}" 收到 "{身分}" 的三連猜剩 {次數} 次」(`features/backend/發動三連猜.feature`、`features/backend/三連猜中的猜測與換人.feature`)、「"{玩家}" 已把答案換成 "{新答案}"」(`features/backend/更換答案.feature`、`features/backend/判定勝負.feature`、`features/backend/對戰中聊天.feature`、`features/backend/發動三連猜.feature`),所以 `backend/features/steps/對局/HP與傷害.py`、`backend/features/steps/答案/更換答案.py`、`backend/features/steps/三連猜/三連猜狀態.py`、`backend/features/steps/對局/下一手.py` 的 Step Definition 都留著

---

## Phase 9: `features/frontend/聊天區的開放與關閉.feature`

- **Endpoint**:E1 前端畫面與互動
- **範圍**:MODIFY Rule「對局結束進入結果畫面時,聊天區必須保持可以輸入」(原「對局結束進入結果畫面時,聊天區必須關閉」)
- **Story**:US1(P1)
- **Runner**:`cd frontend && npx bddgen --tags "not @人工" && npx playwright test specs/truth/features/frontend/聊天區的開放與關閉`
- ⚙ `ui/result.html` § `#chat`、`#chat-log`、`#chat-form`、`#chat-input`、`#chat-send`、`#chat-status`、`[data-state="normal"]`、`[data-state="empty"]`、`[data-state="toolong"]`(結果畫面沿用同一塊聊天區);`specs/truth/contracts/game.asyncapi.yaml` § `operations.sendOver`(收到後聊天區保持開放)
- 📎 `spec.md` § CH-027、FR-007;`specs/truth/features/frontend/dsl.md` § 句型「"{玩家}" 已猜 "{猜測}"」、句型「"{玩家}" 已開始對局」、列舉值「畫面/結果畫面」、列舉值「畫面/聊天區可以輸入」、介面來源「聊天區 DOM 識別」、共用定義「狀態快照」、情境結束檢查「E7」;`research.md` § R4;`plan.md` § Q7

- [x] T024 🔴 /bdd Red:在 `frontend/src/steps/聊天/聊天區.ts`(Then「"{玩家們}" 的聊天區在結果畫面保持可以輸入」)寫這個檔這次範圍的 Step Definition(`@005-US1-AJ-02`),每個 Scenario 都有紅燈證據;句型「已猜」「已開始對局」、列舉值「結果畫面」「聊天區可以輸入」、共用定義「狀態快照」與 E7 改了,`frontend/src/steps/對局/猜測.ts`(Given「已猜」的 ③ 對局結束時雙方都顯示 `#view-result`、該房還在而且 `over` 為 true)、`frontend/src/steps/對局/開始對局.ts`(Given「已開始對局」記下按下前雙方的聊天紀錄則數,改成則數和按下前相同,快照 `over` 為 false)、`frontend/src/support/enums.ts` 與 `frontend/src/steps/共用/畫面判斷.ts`(「結果畫面」的快照條件改成房還在、`over` 為 true;「聊天區可以輸入」的畫面多允許 `#view-result`)、`frontend/src/support/server.ts`(`RoomSnap` 加 `over`、`rematch`)、`frontend/src/steps/答案/情境結束檢查.ts`(E7 依每一則 `over` 分段,第 k 段只取 `over` 為 false 的快照中對手的答案)裡照舊定義寫的步驟跟著改;新增步驟後執行 `python3 scripts/check_steps_layout.py` 確認目錄規範
- [x] T025 🟢 /bdd Green:在 `public/index.html` 讓這個檔全綠(`onMessage` 的 `over` 不再設 `s.closed`;`renderChat()` 的開放條件只看 `!s.closed`;`#view-result` 顯示聊天區,版面照 `ui/result.html`(「再來一局」之下、頁面最下方,`plan.md` Q7);`ui/style.css` 和 `public/style.css` 相比沒有新增的聊天區樣式,只用既有的 `var(--…)`),直到 phase 的 Runner 與被波及的 `specs/truth/features/frontend/三連猜中的猜測紀錄與輪次.feature`、`specs/truth/features/frontend/對戰中聊天.feature`、`specs/truth/features/frontend/對手離開.feature` 全綠
- [x] T026 🔵 /bdd Refactor:範圍限 `public/`、`frontend/src/steps/`、`frontend/src/support/`

---

## Phase 10: `features/frontend/再來一局.feature`

- **Endpoint**:E1 前端畫面與互動
- **範圍**:ADD (整個檔)
- **Story**:US1(P1)
- **Runner**:`cd frontend && npx bddgen --tags "not @人工" && npx playwright test specs/truth/features/frontend/再來一局`
- ⚙ `ui/result.html` § `.panel-rematch`、`#rematch`、`#rematch-idle`、`#rematch-status`、`[data-state="waiting"]`、`[data-state="wanted"]`、`[data-state="left"]`;`ui/room.html` § `[data-state="rematch"]`、`[data-state="left"]`、`#leave`;`specs/truth/contracts/game.asyncapi.yaml` § `operations.receiveRematch`(前端送出)、`operations.sendRematchRequested`、`operations.sendRematchStarted`、`components.messages.rematch`、`components.messages.rematchRequested`、`components.messages.rematchStarted`、`operations.receiveChat`(結果畫面送出)、`operations.sendLeft`(結果畫面與新一局準備中收到)、`operations.receiveSetSecret`(新一局再設定)、`operations.sendStarted`(新一局開局)
- 📎 `spec.md` § FR-001、FR-002、FR-003、FR-004、FR-007、FR-008、NFR-001、SC-001、SC-003;`specs/truth/features/frontend/dsl.md` § 共用定義「紀錄寫法」、句型「"{玩家們}" 在 {秒數} 秒內看到猜測紀錄多出 "{紀錄}"」、介面來源「猜測紀錄每則依序是 .who、.tiles、.ab、.dmg、.triple」、介面來源「started、guessed、over 的 HP 與傷害欄位」;`research.md` § R4;`plan.md` § Q4、Q5、Q6、Q7、Q9

- [x] T027 🔴 /bdd Red:在 `frontend/src/steps/房間/再來一局.ts`(新檔,Given「"{玩家}" 已按下「再來一局」」、When「"{玩家}" 按下「再來一局」」、Then「"{玩家們}" 的房號仍是 "{房號}",身分不變」)、`frontend/src/steps/房間/離開房間.ts`(Given「"{玩家}" 已按下「回到輸入房號」」、When「"{玩家}" 按下「回到輸入房號」」)、`frontend/src/steps/答案/設定答案.ts`(Given「"{玩家}" 已設定答案 "{答案}"」)、`frontend/src/steps/房間/進入房間.ts`(Then「"{玩家}" 成為房號 "{房號}" 的房主」)、`frontend/src/steps/對局/猜測紀錄.ts`(Then「"{玩家們}" 在對戰畫面看到猜測紀錄是空的」)寫這個檔的 Step Definition;兩個 When「按下「再來一局」」「按下「回到輸入房號」」照 dsl.md 共用定義「等不到」實作:等不到條件時不失敗,記下「等不到:<條件>」交給 Then(analysis A3,前端 world 的動作紀錄跟著加);新的畫面列舉值「再來一局可以按」「等待對手再來一局」「對手想再來一局」「新一局準備中」「結果畫面上對手已離開」「房內畫面上對手已離開」加進 `frontend/src/support/enums.ts` 與 `frontend/src/steps/共用/畫面判斷.ts`;共用定義「紀錄寫法」與句型「看到猜測紀錄多出」改了,`frontend/src/steps/對局/_對局_讀猜測紀錄.ts` 的 `LOG_RE` 拿掉「,重複無傷害」的分支跟著改;US1-AJ-01、US1-AJ-04~09、US1-AJ-11、US1-AJ-13~15、US1-AJ-17、US1-AJ-18 照一般紅燈,每個都有紅燈證據;US1-AJ-03 會被 T025(結果畫面聊天區保持開放)與 T006(對局結束不關房)做到,US1-AJ-16 的 Then 會被既有的 `public/index.html` `home()` 與後端的關房做到(前置的按鈕由這個 phase 做出之後),寫成對照組:先執行確認通過,再暫時放入第一種錯誤實作確認斷言失敗後撤回(US1-AJ-03:結果畫面時 `renderChat()` 隱藏聊天區;US1-AJ-16:結果畫面按「回到輸入房號」時不關閉 WebSocket);新增步驟後執行 `python3 scripts/check_steps_layout.py` 確認目錄規範
- [x] T028 🟢 /bdd Green:在 `public/index.html` 讓這個檔全綠(結果畫面加 `.panel-rematch` 的 `#rematch`、`#rematch-idle`、`#rematch-status`,按下送 `{ t: "rematch" }`;`onMessage` 加 `rematchRequested`(`by` 是自己顯示 `waiting` 並停用 `#rematch`,不是自己顯示 `wanted`)與 `rematchStarted`(只清 `secret`、`started`、`turn`、`lastChance`、`guesses`、`over`、`hp`、`tripleUsed`、`triple`、`mustSwap` 與等待提示,保留 `room`、`role`、`opponent`、`chat`,`view("view-room")` 並顯示 `#room-status` 的 `rematch`);結果畫面時收到 `left` 顯示 `#rematch-status` 的 `left`、停用 `#rematch`、聊天區關閉,新一局準備中收到 `left` 顯示 `#room-status` 的 `left` 與 `#leave`;結果畫面拿掉固定的「房間已關閉」句(`plan.md` Q4);新的錯誤碼同時加進 `onError`:`GAME_OVER` 轉 `#game-status` 的 `over`(`plan.md` Q6),`GAME_NOT_OVER` 畫面沒有入口、不另顯示(`plan.md` Q5);樣式照 `ui/result.html`、`ui/room.html` 只用既有的 `var(--…)`)
- [x] T029 🔵 /bdd Refactor:範圍限 `public/`、`frontend/src/steps/`、`frontend/src/support/`

---

## Phase 11: `features/frontend/HP與傷害紀錄.feature`

- **Endpoint**:E1 前端畫面與互動
- **範圍**:MODIFY Rule「開局時,雙方都必須在 1 秒內看到兩人的 HP 都是 100」;MODIFY Rule「每一手合法的猜測,雙方都必須在 1 秒內在猜測紀錄看到這一手造成的傷害」;MODIFY Rule「猜測造成傷害後,雙方都必須在 1 秒內看到對手的 HP 扣掉這一手的傷害,最低到 0」;DELETE Rule「重複猜測時,雙方的猜測紀錄都必須在 1 秒內標出重複無傷害」;DELETE Rule「重複猜測時,對手的 HP 必須維持不變」;MODIFY Rule「對局結束時,雙方的結果畫面都必須顯示兩人剩下的 HP」
- **Story**:US1、US2(P1)
- **Runner**:`cd frontend && npx bddgen --tags "not @人工" && npx playwright test specs/truth/features/frontend/HP與傷害紀錄`
- ⚙ `specs/truth/contracts/game.asyncapi.yaml` § `operations.sendGuessed`(重送的那一手照常帶 `damage`)、`operations.sendStarted`(新一局 HP 100)
- 📎 `spec.md` § CH-009、CH-010、CH-011、CH-012、CH-032、CH-033、FR-003、FR-004、FR-009、SC-001、SC-004;`specs/truth/features/frontend/dsl.md` § 句型「"{玩家們}" 的結果畫面顯示兩人剩下的 HP 是房主 {房主HP}、挑戰者 {挑戰者HP}」;`research.md` § R3、R4

- [x] T030 🔴 /bdd Red:在 `frontend/src/steps/對局/HP狀態.ts`、`frontend/src/steps/對局/猜測紀錄.ts`、`frontend/src/steps/房間/再來一局.ts`、`frontend/src/steps/答案/設定答案.ts`(Given「已按下「再來一局」」「已設定答案」已由 T027 寫好,沿用)寫這個檔這次範圍的 Step Definition(`@005-US1-AJ-10`、`@005-US2-AJ-01`、`@005-US2-AJ-02`、`@005-US2-AJ-03`);句型「結果畫面顯示兩人剩下的 HP」改了(該房還在、`over` 為 true),`frontend/src/steps/對局/HP狀態.ts` 裡照舊定義寫的步驟跟著改;US1-AJ-10 會被 T028 做到(`rematchStarted` 後新一局的 `started` 照常帶 HP 100),US2-AJ-01、US2-AJ-02、US2-AJ-03 會被 T021(重送照公式扣血)與既有的 `public/index.html` 紀錄與 HP 顯示(照 `guessed.damage`、`guessed.hp`、`over.hp`)做到,整個檔寫成對照組:每個 Scenario 先執行確認通過,再暫時放入第一種錯誤實作確認斷言失敗後撤回(US1-AJ-10:`rematchStarted` 時沒有重設 HP 顯示,直到 `started` 前仍顯示上一局的 HP;US2-AJ-01:前端自己記猜過的數字,重送時顯示「,重複無傷害」;US2-AJ-02:前端在重送時不更新對手的 HP;US2-AJ-03:結果畫面的 HP 取自上一則 `started` 而不是 `over.hp`)
- [x] T031 🟢 /bdd Green:這個檔由 T021、T028 做到,確認 `public/index.html` 不需要為它改程式碼;紅燈時若有 Scenario 其實沒有通過,才在 `public/index.html` 只寫讓它通過的程式碼
- [x] T032 🔵 /bdd Refactor:範圍限 `public/`、`frontend/src/steps/`
- [x] T033 🗑 移除:刪掉 `public/index.html` 裡「重複無傷害」的顯示(`renderLog` 的 `g.repeat ? ",重複無傷害" : …` 與 `repeat` class、`onMessage` 的 `s.guesses.push` 裡的 `repeat: m.repeat`)與 `public/style.css` 的 `.log .dmg.repeat`;被刪的兩條 Rule 用到的句型都還有其他 Feature File 在用(`shared_sentences`):「平臺已啟動」「下列玩家已打開平臺:」「房號 "{房號}" 的房間裡有:」「"{玩家}" 已開始對局」「"{玩家}" 已猜 "{猜測}"」「"{玩家}" 猜 "{猜測}"」「"{玩家}" 已把答案換成 "{新答案}"」「"{玩家}" 已發動三連猜」(`features/frontend/再來一局.feature`、`features/frontend/更換答案.feature` 等)、「"{玩家們}" 在 {秒數} 秒內看到猜測紀錄多出 "{紀錄}"」(`features/frontend/三連猜與勝負.feature`、`features/frontend/更換答案.feature`)、「"{玩家們}" 看到 HP 仍是房主 {房主HP}、挑戰者 {挑戰者HP}」(`features/frontend/對戰中聊天.feature`),所以 `frontend/src/steps/對局/HP狀態.ts`、`frontend/src/steps/對局/猜測紀錄.ts`、`frontend/src/steps/對局/猜測.ts` 的 Step Definition 都留著

---

## Phase 12: `features/frontend/三連猜按鈕與技能狀態.feature`

- **Endpoint**:E1 前端畫面與互動
- **範圍**:MODIFY Rule「開局時,雙方都必須在 1 秒內看到兩人的三連猜都可用」;MODIFY Rule「必須更換答案、還沒換時,「發動三連猜」按鈕必須不可用」;MODIFY Rule「必須更換答案、還沒換時,按鈕旁必須說明請先更換答案」;MODIFY Rule「被猜中 4A 的一方換好答案後,這一輪的「發動三連猜」按鈕必須可用」
- **Story**:US1、US2(P1)
- **Runner**:`cd frontend && npx bddgen --tags "not @人工" && npx playwright test specs/truth/features/frontend/三連猜按鈕與技能狀態`
- ⚙ `specs/truth/contracts/game.asyncapi.yaml` § `operations.sendStarted`(新一局三連猜都可用)
- 📎 `spec.md` § CH-013、CH-014、CH-015、CH-034、FR-003、FR-004、FR-009、SC-001;`research.md` § R4;`plan.md` § Q14

- [x] T034 🔴 /bdd Red:在 `frontend/src/steps/三連猜/三連猜按鈕.ts`、`frontend/src/steps/三連猜/技能狀態.ts`、`frontend/src/steps/房間/再來一局.ts`、`frontend/src/steps/答案/設定答案.ts`(Given「已按下「再來一局」」「已設定答案」已由 T027 寫好,沿用)寫這個檔這次範圍的 Step Definition(`@005-US1-AJ-12`、`@005-US2-AJ-04`、`@005-US2-AJ-05`、`@005-US2-AJ-06`);這個檔的既有 Scenario 照 T024 改過的步驟跑;US1-AJ-12 會被 T028 做到(`rematchStarted` 清掉 `tripleUsed`,新一局 `started` 帶兩個 false),US2-AJ-04、US2-AJ-05、US2-AJ-06 會被既有的 `public/index.html` `renderGame`(004 的必須更換答案時停用三連猜與說明)做到,整個檔寫成對照組:每個 Scenario 先執行確認通過,再暫時放入第一種錯誤實作確認斷言失敗後撤回(US1-AJ-12:`rematchStarted` 時沒有清掉 `tripleUsed`;US2-AJ-04:必須更換答案時「發動三連猜」仍可用;US2-AJ-05:說明沒有顯示「請先更換答案」;US2-AJ-06:換好答案後按鈕仍停用)
- [x] T035 🟢 /bdd Green:這個檔由 T028 與既有程式做到,確認 `public/index.html` 不需要為它改程式碼;紅燈時若有 Scenario 其實沒有通過,才在 `public/index.html` 只寫讓它通過的程式碼
- [x] T036 🔵 /bdd Refactor:範圍限 `public/`、`frontend/src/steps/`

---

## Phase 13: `features/frontend/三連猜與勝負.feature`

- **Endpoint**:E1 前端畫面與互動
- **範圍**:MODIFY Rule「對局結束時,雙方的結果畫面都必須顯示兩人最後的答案」
- **Story**:US2(P2)
- **Runner**:`cd frontend && npx bddgen --tags "not @人工" && npx playwright test specs/truth/features/frontend/三連猜與勝負`
- ⚙ `specs/truth/contracts/game.asyncapi.yaml` § `operations.sendOver`(結果畫面的兩人最後答案)
- 📎 `spec.md` § CH-016、FR-009;`specs/truth/features/frontend/dsl.md` § 句型「結果畫面顯示:」、句型「"{玩家們}" 的結果畫面顯示兩人的答案是房主 "{房主答案}"、挑戰者 "{挑戰者答案}"」;`research.md` § R3

- [x] T037 🔴 /bdd Red:在 `frontend/src/steps/對局/對局結果.ts` 寫這個檔這次範圍的 Step Definition(`@005-US2-AJ-07`);句型「結果畫面顯示:」「結果畫面顯示兩人的答案」改了(該房還在、`over` 為 true),`frontend/src/steps/對局/對局結果.ts` 裡照舊定義寫的步驟跟著改;這個檔的既有 Scenario 照 T024 改過的步驟跑;US2-AJ-07 會被既有的 `public/index.html` `renderResult`(照 `over.secrets` 顯示)與 T006、T021 做到,整個檔寫成對照組:每個 Scenario 先執行確認通過,再暫時放入第一種錯誤實作確認斷言失敗後撤回(US2-AJ-07:結果畫面顯示挑戰者換答案之前的 `0123`)
- [x] T038 🟢 /bdd Green:這個檔由 T006、T021 與既有程式做到,確認 `public/index.html` 不需要為它改程式碼;紅燈時若有 Scenario 其實沒有通過,才在 `public/index.html` 只寫讓它通過的程式碼
- [x] T039 🔵 /bdd Refactor:範圍限 `public/`、`frontend/src/steps/`

---

## Phase 14: `features/frontend/更換答案.feature`

- **Endpoint**:E1 前端畫面與互動
- **範圍**:MODIFY Rule「答案被猜中 4A、HP 還大於 0 的一方輪到時,雙方都必須在 1 秒內看到他必須更換答案」;MODIFY Rule「必須更換答案、還沒換時,猜測輸入必須不可用」;MODIFY Rule「必須更換答案、還沒換時,猜測輸入框旁必須說明請先更換答案」;MODIFY Rule「新答案與被猜中的答案相同時,必須說明原因」;MODIFY Rule「換成合法的新答案後,雙方都必須在 1 秒內看到某某已更換答案」;MODIFY Rule「換好答案後,必須仍輪到換答案的人猜」;MODIFY Rule「更換後的新答案,對局結束前對手的瀏覽器收到的資料都不能含它」;MODIFY Rule「對手更換答案之後,猜測紀錄必須依新答案算出結果與傷害」(原「對手更換答案之後,猜測紀錄必須依新答案算出結果與傷害,先前猜過的數字不算重複」);MODIFY Rule「房主把挑戰者的 HP 打到 0 而輪到補猜時,雙方都不能看到挑戰者必須更換答案」
- **Story**:US2(P2)
- **Runner**:`cd frontend && npx bddgen --tags "not @人工" && npx playwright test specs/truth/features/frontend/更換答案`
- ⚙ `specs/truth/contracts/game.asyncapi.yaml` § `operations.receiveSwap`(前端送出換答案)、`operations.sendGuessed`(換答案後依新答案計算)
- 📎 `spec.md` § CH-017、CH-018、CH-019、CH-020、CH-021、CH-022、CH-023、CH-024、CH-025、FR-009;`research.md` § R3;`plan.md` § Q14

- [x] T040 🔴 /bdd Red:在 `frontend/src/steps/答案/更換答案.ts`、`frontend/src/steps/答案/答案保密.ts`、`frontend/src/steps/對局/猜測紀錄.ts` 寫這個檔這次範圍的 Step Definition(`@005-US2-AJ-08`、`@005-US2-AJ-09`、`@005-US2-AJ-10`、`@005-US2-AJ-11`、`@005-US2-AJ-12`、`@005-US2-AJ-13`、`@005-US2-AJ-14`、`@005-US2-AJ-15`、`@005-US2-AJ-16`);這個檔的既有 Scenario 照 T024 改過的步驟跑;這次範圍的 Example 都是 004 的行為換了一組序列,會被既有的 `public/index.html`(`renderGame` 的換答案表單、`#guess-locked`、`swapped` 的提示)與 T021(重送照公式扣血)做到,整個檔寫成對照組:每個 Scenario 先執行確認通過,再暫時放入第一種錯誤實作確認斷言失敗後撤回(US2-AJ-08:4A 後沒有顯示必須更換答案;US2-AJ-09:必須更換答案時猜測輸入仍可用;US2-AJ-10:說明沒有顯示「請先更換答案」;US2-AJ-11:`SAME_AS_CRACKED` 沒有顯示原因;US2-AJ-12:`swapped` 沒有顯示某某已更換答案;US2-AJ-13:換好答案後輸入仍停用;US2-AJ-14:`swapped` 夾帶新答案;US2-AJ-15:紀錄照舊答案顯示結果;US2-AJ-16:補猜時仍顯示必須更換答案)
- [x] T041 🟢 /bdd Green:這個檔由 T021 與既有程式做到,確認 `public/index.html` 不需要為它改程式碼;紅燈時若有 Scenario 其實沒有通過,才在 `public/index.html` 只寫讓它通過的程式碼
- [x] T042 🔵 /bdd Refactor:範圍限 `public/`、`frontend/src/steps/`

> `features/frontend/輪流猜測到分出結果.feature` 的 US2-AJ-17 帶 `@人工`,不排任務;Runner 已排除它,由 `/implement` 的完成報告列為待人工驗證

---

## Phase 15: `features/acceptance/同房再來一局.feature`

- **Endpoint**:跨端點(真的瀏覽器接真的後端)
- **Story**:US1、US2(P1)
- **Runner**:`cd frontend && npx bddgen -c playwright.acceptance.config.ts --tags "not @人工" && npx playwright test -c playwright.acceptance.config.ts specs/plans/005-rematch-same-room/features/acceptance/同房再來一局`
- ⚙ `specs/truth/contracts/game.asyncapi.yaml` § `operations.receiveRematch`、`operations.sendRematchRequested`、`operations.sendRematchStarted`、`operations.sendOver`、`operations.receiveGuess`、`operations.receiveChat`、`operations.sendLeft`
- 📎 `spec.md` § 使用者故事 1 獨立測試、使用者故事 2 獨立測試、CH-001、CH-002、CH-003、CH-011、CH-012、CH-013、CH-014、CH-015、CH-016、CH-017、CH-018、CH-019、CH-020、CH-021、CH-022、CH-023、CH-024、CH-025、CH-026、CH-027、CH-028、CH-029、CH-030、CH-031、CH-032、CH-033、CH-034;`plan.md` § Q16

- [x] T043 🔴 /bdd Red:先照 `specs/plans/004-hp-damage-battle/features/acceptance/dsl.md` 的格式寫出 `specs/plans/005-rematch-same-room/features/acceptance/dsl.md`(這份 acceptance 的句型、原因與畫面文字的列舉、介面來源指到 `specs/truth/features/frontend/dsl.md`;`plan.md` Q16),再在 `frontend/src/steps/再來一局旅程/` 照它寫這個檔的 Step Definition(`猜` 共用 `frontend/src/steps/對局/猜測.ts` 的 When,不 import、不複製 Truth 端點的其他步驟檔),寫完跑一次 `bddgen -c playwright.acceptance.config.ts` 與 `--list` 確認沒有 `Multiple definitions` 與未定義的步驟;新增步驟後執行 `python3 scripts/check_steps_layout.py` 確認目錄規範;旅程1、旅程2、旅程3 都會被 T006~T041 做到,整個檔寫成對照組:每個 Scenario 先執行確認通過,再暫時放入第一種錯誤實作確認斷言失敗後撤回(@旅程1:重送猜過的數字仍不造成傷害;@旅程2:結果畫面時對手離開沒有顯示對手已離開;@旅程3:同一方重按再來一局又通知對手一次)
- [x] T044 🟢 /bdd Green:這個檔由 T006~T041 做到,確認 `src/room.ts`、`public/index.html` 不需要為它改程式碼;紅燈時若有 Scenario 其實沒有通過,才在 `src/room.ts`、`public/index.html` 只寫讓它通過的程式碼
- [x] T045 🔵 /bdd Refactor:範圍限 `frontend/src/steps/再來一局旅程/`

**Checkpoint**: 〈端點〉表每一列的「資料夾 Runner」與「回歸」都全綠

---

## Phase 16: NFR 重構

**Purpose**: 所有 Feature File 都綠之後,逐條看 `spec.md` 的 NFR,判斷既有程式有沒有 Feature File 與量測都擋不住的缺口;每條都寫出判斷與證據,有缺口的才排 🔵 NFR 重構任務

| NFR | 判斷 | 任務 |
|---|---|---|
| NFR-001(等待提示與回到設定答案 1 秒內反映到另一方) | 沒有缺口:`rematchRequested`、`rematchStarted` 和其他事件走同一條 `Room.broadcast`,沒有輪詢;後端 `再來一局.feature` 的 US1-BE-03、US1-BE-05 以「在 1 秒內收到」驗,前端 `再來一局.feature` 的 US1-AJ-05、US1-AJ-07 以畫面紀錄器驗,T046、T047 再量毫秒數 | — |
| NFR-002(新一局的答案與第一局一樣保密) | 沒有缺口:`rematchStarted`、`ready`、`started` 都不帶答案,答案只存在 `Room.secrets`,`over` 才公開;後端 E6 與前端 E7 在每個情境依局分段檢查,`再來一局.feature` 的兩局情境都會跑到;T050 再量三局 | — |
| NFR-003(再來一局、等待提示與拒絕原因使用繁體中文) | 沒有缺口:等待提示與對手已離開的文字由前端 `再來一局.feature` 的畫面列舉(`#rematch-status` 的文字)驗,`GAME_OVER`、`GAME_NOT_OVER` 的 `message` 由後端「前一個動作被拒絕,原因是…」完全相等比對;T052 另量全部新文字 | — |
| NFR-004(再來一局的狀態、傷害、HP 與勝負由伺服器判定) | 沒有缺口:`Room.rematch` 只由 `Lobby.rematch` 依伺服器狀態改,`rematch` 訊息不帶任何參數,前端只在收到 `rematchStarted` 才回到設定答案畫面;後端 `再來一局.feature` 的 US1-BE-13、US1-BE-16 以黑箱 WebSocket 直接送出驗拒絕與不改狀態;T051 另從瀏覽器端繞過畫面直接送出 | — |

**Checkpoint**: 〈端點〉表每一列的「資料夾 Runner」與「回歸」都全綠;判斷表每一條 NFR 都寫了判斷與證據

---

## Phase 17: 全域測試區

**Purpose**: 照 `spec.md` 的 SC 與 NFR 量測跨故事的成功標準;只放 📏 量測,量的是 NFR 重構之後的程式

- **不排量測的 SC、NFR**:無;只能人工量的:無(區網裝置照 `specs/truth/techstack.md` § 量測護欄 P5 不測,列為殘留風險)

- [x] T046 📏 量測:撰寫 `measure_rematch_3games.ts`(放 session 暫存區,量完不進 repo),以 Playwright 開兩個獨立 context 扮演房主與挑戰者,在同一間房連打 3 局(第 1、2 局照 `features/acceptance/同房再來一局.feature` 旅程1 的答案 `4567`、`0123`→`8901`、`2345`,第 3 局的答案照 `plan.md` Q17),每局打到結束後兩人都按「再來一局」;記下第 2、3 局開局時兩人的 HP、猜測紀錄則數、兩人的三連猜狀態、輪到誰、房號與身分是否和預期相同(比例),以及每次「等待對手再來一局」「對手想再來一局」與回到設定答案畫面從按下到另一方畫面出現的毫秒數,和門檻(SC-001 比例 100%、NFR-001 每次 ≤ 1000 ms)比較,結果寫進 `specs/plans/005-rematch-same-room/measurements.md` 並註明「只代表本機 loopback」;只啟動本機的 `bun run src/server.ts` 子行程(`PORT=0`、`GUESS_DEBUG=1`),量完就結束;不連使用者手動開著的伺服器或區網位址,也不連外部服務;量測只寫這次 Plan 的 `measurements.md`,不修改 `src/`、`public/` 與任何 Feature File,不寫其他專案檔;瀏覽器用 Playwright 開新的獨立 context(本機 Google Chrome),不使用使用者的 Chrome 設定檔、登入狀態或分頁;房號只用測試房號,每次量測用新的子行程,記憶體不與其他行程共用;判定者:Claude(behave、Playwright 與腳本自動操作與比對),使用者尚未複核
  - 🧪 `spec.md` § SC-001、NFR-001
  - 📎 `specs/truth/techstack.md` § 量測護欄;`plan.md` § Q17
- [x] T047 📏 量測:撰寫 `measure_rematch_requests.ts`(放 session 暫存區,量完不進 repo),照 SC-002 的測試集跑「只有房主按」「只有挑戰者按」「同一方按兩次」「雙方幾乎同時按」四種情境(前三種以 Playwright 兩個獨立 context 按畫面上的「再來一局」,記下雙方看到對應等待提示的毫秒數;「雙方幾乎同時按」以兩條 WebSocket 在同一個事件迴圈內各送一次 `rematch`,重複次數照 `plan.md` Q17),每種情境記下雙方收到的 `rematchRequested`、`rematchStarted` 則數與快照的 `rematch`、`secrets`,判定「只有雙方都要求時才開始新一局、而且只開一次」是否成立,和門檻(比例 100%、等待提示 ≤ 1000 ms)比較,結果寫進 `specs/plans/005-rematch-same-room/measurements.md` 並註明「只代表本機 loopback」;只啟動本機的 `bun run src/server.ts` 子行程(`PORT=0`、`GUESS_DEBUG=1`),量完就結束;不連使用者手動開著的伺服器或區網位址,也不連外部服務;量測只寫這次 Plan 的 `measurements.md`,不修改 `src/`、`public/` 與任何 Feature File,不寫其他專案檔;瀏覽器用 Playwright 開新的獨立 context(本機 Google Chrome),不使用使用者的 Chrome 設定檔、登入狀態或分頁;房號只用測試房號,每次量測用新的子行程,記憶體不與其他行程共用;判定者:Claude(behave、Playwright 與腳本自動操作與比對),使用者尚未複核
  - 🧪 `spec.md` § SC-002
  - 📎 `specs/truth/techstack.md` § 量測護欄;`plan.md` § Q17
- [x] T048 📏 量測:撰寫 `measure_rematch_leave.ts`(放 session 暫存區,量完不進 repo),以 Playwright 開兩個獨立 context,照 SC-003 的測試集跑「結果畫面時離開」「一方已按再來一局後另一方離開」「新一局準備階段離開」三種情境,離開的一方各以「回到輸入房號」與關閉分頁各跑一次;記下留下的一方從離開到看到對手已離開的毫秒數、離開後快照裡是否還有這間房、第三個獨立 context 以同一房號進房是否成為房主,和門檻(比例 100%、≤ 1000 ms)比較,結果寫進 `specs/plans/005-rematch-same-room/measurements.md` 並註明「只代表本機 loopback」;只啟動本機的 `bun run src/server.ts` 子行程(`PORT=0`、`GUESS_DEBUG=1`),量完就結束;不連使用者手動開著的伺服器或區網位址,也不連外部服務;量測只寫這次 Plan 的 `measurements.md`,不修改 `src/`、`public/` 與任何 Feature File,不寫其他專案檔;瀏覽器用 Playwright 開新的獨立 context(本機 Google Chrome),不使用使用者的 Chrome 設定檔、登入狀態或分頁;房號只用測試房號,每次量測用新的子行程,記憶體不與其他行程共用;判定者:Claude(behave、Playwright 與腳本自動操作與比對),使用者尚未複核
  - 🧪 `spec.md` § SC-003
  - 📎 `specs/truth/techstack.md` § 量測護欄
- [x] T049 📏 量測:撰寫 `measure_repeat_damage.ts`(放 session 暫存區,量完不進 repo),以 WebSocket 直接連本機伺服器,答案固定 `4567`、`0123`,照 SC-004 跑涵蓋重送猜過的數字的對局腳本:一般猜測中重送一次(旅程1 的第三手 `0132`)、三連猜中重送一次(`features/frontend/三連猜與勝負.feature` US2-AJ-07 的 `4576`)、對手換答案前與換答案後各重送一次;記下每一手的 `damage` 與雙方 `hp` 和公式(10×A + 4×B、4A 固定 50、最低到 0)的預期是否一致,以及有沒有任何一則 `guessed` 帶 `repeat` 或紀錄標為重複,和門檻(一致 100%、標為重複 0 則)比較,結果寫進 `specs/plans/005-rematch-same-room/measurements.md` 並註明「只代表本機 loopback」;只啟動本機的 `bun run src/server.ts` 子行程(`PORT=0`、`GUESS_DEBUG=1`),量完就結束;不連使用者手動開著的伺服器或區網位址,也不連外部服務;量測只寫這次 Plan 的 `measurements.md`,不修改 `src/`、`public/` 與任何 Feature File,不寫其他專案檔;房號只用測試房號,每次量測用新的子行程,記憶體不與其他行程共用;判定者:Claude(behave、Playwright 與腳本自動操作與比對),使用者尚未複核
  - 🧪 `spec.md` § SC-004
  - 📎 `specs/truth/techstack.md` § 量測護欄
- [x] T050 📏 量測:撰寫 `measure_rematch_secrecy.ts`(放 session 暫存區,量完不進 repo),以 WebSocket 直接連本機伺服器,在同一間房連打 3 局(答案同 T046,含每局至少一次換答案),把每位玩家收到的訊息以每一則 `over` 切成各局,記下第 k 局 `over` 之前的訊息原文(刪掉 `guessed` 的 `guess` 欄位後)含對手第 k 局任何一個答案(更換前後)的則數,和門檻(0 則,比例 100%)比較,結果寫進 `specs/plans/005-rematch-same-room/measurements.md` 並註明「只代表本機 loopback」;只啟動本機的 `bun run src/server.ts` 子行程(`PORT=0`、`GUESS_DEBUG=1`),量完就結束;不連使用者手動開著的伺服器或區網位址,也不連外部服務;量測只寫這次 Plan 的 `measurements.md`,不修改 `src/`、`public/` 與任何 Feature File,不寫其他專案檔;房號只用測試房號,每次量測用新的子行程,記憶體不與其他行程共用;判定者:Claude(behave、Playwright 與腳本自動操作與比對),使用者尚未複核
  - 🧪 `spec.md` § SC-005、NFR-002
  - 📎 `specs/truth/techstack.md` § 量測護欄;`plan.md` § Q17
- [x] T051 📏 量測:撰寫 `measure_rematch_tamper.ts`(放 session 暫存區,量完不進 repo),以 Playwright 開兩個獨立 context,在分頁裡繞過畫面直接用頁面的 WebSocket 送出對局中的 `rematch`、帶 `by`、`start`、`hp` 等多餘欄位的 `rematch`、結束後的 `guess`、`triple`、`swap`,以及只有一方要求時送 `start`;記下每則是否被伺服器拒絕或忽略,以及送出前後快照的 `rematch`、`over`、`started`、`hp`、`turn` 差異數,和門檻(全部拒絕或忽略、狀態只依伺服器規則變化)比較;另起一個不帶 `GUESS_DEBUG` 的子行程,確認 `/__debug/` 回 404,`/__debug/` 的接縫只用來布置前置狀態,不當成正式行為的證據;結果寫進 `specs/plans/005-rematch-same-room/measurements.md` 並註明「只代表本機 loopback」;只啟動本機的 `bun run src/server.ts` 子行程(`PORT=0`、`GUESS_DEBUG=1`),量完就結束;不連使用者手動開著的伺服器或區網位址,也不連外部服務;量測只寫這次 Plan 的 `measurements.md`,不修改 `src/`、`public/` 與任何 Feature File,不寫其他專案檔;瀏覽器用 Playwright 開新的獨立 context(本機 Google Chrome),不使用使用者的 Chrome 設定檔、登入狀態或分頁;房號只用測試房號,每次量測用新的子行程,記憶體不與其他行程共用;判定者:Claude(behave、Playwright 與腳本自動操作與比對),使用者尚未複核
  - 🧪 `spec.md` § NFR-004
  - 📎 `specs/truth/techstack.md` § 量測護欄
- [x] T052 📏 量測:撰寫 `measure_rematch_text.ts`(放 session 暫存區,量完不進 repo),以 Playwright 開兩個獨立 context 走到結果畫面的「再來一局」、「等待對手再來一局」、「對手想再來一局」、結果畫面上對手已離開、新一局準備中、房內畫面上對手已離開與對戰畫面的「對局已結束」各狀態,檢查畫面文字與 `GAME_OVER`、`GAME_NOT_OVER` 的 `message` 是繁體中文、和原型 `ui/result.html`、`ui/room.html`、`ui/game.html` 的文案一致,記下不符合的項目數,和門檻(全部符合)比較,結果寫進 `specs/plans/005-rematch-same-room/measurements.md` 並註明「只代表本機 loopback」;只啟動本機的 `bun run src/server.ts` 子行程(`PORT=0`、`GUESS_DEBUG=1`),量完就結束;不連使用者手動開著的伺服器或區網位址,也不連外部服務;量測只寫這次 Plan 的 `measurements.md`,不修改 `src/`、`public/` 與任何 Feature File,不寫其他專案檔;瀏覽器用 Playwright 開新的獨立 context(本機 Google Chrome),不使用使用者的 Chrome 設定檔、登入狀態或分頁;房號只用測試房號,每次量測用新的子行程,記憶體不與其他行程共用;判定者:Claude(behave、Playwright 與腳本自動操作與比對),使用者尚未複核
  - 🧪 `spec.md` § NFR-003
  - 📎 `specs/truth/techstack.md` § 量測護欄

**Checkpoint**: `specs/plans/005-rematch-same-room/measurements.md` 每一項都寫了數字與是否過門檻,沒過的列為待決問題
