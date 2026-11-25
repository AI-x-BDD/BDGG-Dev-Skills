# Checkpoint:Phase 9 `features/acceptance/房內聊天.feature` 的 Checkpoint

## 上次停下之後做完的 phase

| Phase | 任務 | commit | 完成條件 |
|---|---|---|---|
| 8 `features/frontend/聊天區的開放與關閉.feature` | 3 / 3,延後 0 | `5d0c8e3` feat(frontend): 對局結束與對手離開時關閉聊天區(Refs: T020、T021) | Runner 5 / 5;此刻應綠範圍 001 前端 4 passed、002 前端 3 檔 25 passed |
| 8 `features/frontend/聊天區的開放與關閉.feature` | 3 / 3,延後 0 | `a27f6b9` refactor(frontend): 抽出聊天區的開關(Refs: T022) | 同上,重構前後相同 |
| 9 `features/acceptance/房內聊天.feature` | 3 / 3,延後 0 | `0e4b1c7` test(frontend): 補齊跨端點旅程 @旅程1、@旅程2 的紅綠證據(Refs: T023、T024) | 見下一節 |
| 9 `features/acceptance/房內聊天.feature` | 3 / 3,延後 0 | `c40d5a2` refactor(frontend): 整理旅程的 Step Definition(Refs: T025) | 見下一節 |

停下的任務:無

## Checkpoint 指令

| 指令 | 結果 |
|---|---|
| `cd frontend && npx bddgen --tags "not @人工" && npx playwright test specs/002-in-game-chat/features/frontend` | exit 0,25 passed |
| `cd frontend && npx bddgen && npx playwright test specs/001-online-guess-number-pvp/features/frontend` | exit 0,4 passed |
| `cd backend && uv run behave --tags="not @人工" ../specs/002-in-game-chat/features/backend` | exit 0,26 scenarios passed, 0 failed, 0 skipped |
| `cd backend && uv run behave ../specs/001-online-guess-number-pvp/features/backend` | exit 0,82 scenarios passed, 0 failed, 0 skipped |
| `cd frontend && npx bddgen --tags "not @人工" && npx playwright test specs/002-in-game-chat/features/acceptance` | exit 0,2 passed |

## 未驗證

- `@US2-AJ-03` 對局中挑戰者關閉分頁:帶 `@人工`,要用實體手機關閉分頁;怎麼驗:桌機與手機進同一房號開始對局,手機關閉分頁,桌機 1 秒內看到「對手已離開」,聊天區變成關閉

## 這次登記的待決問題

- 無

## 要你回答

1. 未驗證的項目照上面的步驟確認過了沒有
2. 沒有要決定的待決問題
3. 可不可以往下做:時段 8 的 Phase 10 NFR 重構
