# Rule 1 [must] - 每個交給 subagent 的 Feature File phase 開一個自己的 worktree
- 委派前,替每個 Endpoint 是 `E<序號>` 的 Feature File phase 從目前的分支開一個 worktree:`git worktree add ../<repo 名稱>-wt-p<phase 序號>-E<端點序號> -b impl/p<phase 序號>-E<端點序號>`
- 被 gitignore、又是執行測試需要的相依(例如 `backend/.venv`、`node_modules`、`frontend/node_modules`),用 symlink 從主工作區連進 worktree,不在 worktree 裡重新安裝
- 端點指示的「你在…工作」寫這個 worktree 的路徑;主 agent 驗收這個 phase 時,在同一個 worktree 裡跑測試、勾選與 commit
- worktree 只帶得到已經 commit 的內容:Plan 資料夾與 `specs/truth/` 還有沒 commit 的變更時不開 worktree,先停下請使用者決定怎麼提交
- 為什麼:同一個時段有兩個 phase 平行時,共用一個工作區,一個的對照組突變會被另一個的測試跑到、被主 agent 一起 stage,撤回後還可能跑到舊的 `.pyc`;一個 phase 一個 worktree,三個任務的改動也剛好是一組可以合併或丟掉的單位

## good example
- 時段 4 的 Phase 4、Phase 6 平行;**各開一個 worktree,相依用 symlink 連進去**
```
git worktree add ../ch5-1a2b-wt-p4-E1 -b impl/p4-E1
git worktree add ../ch5-1a2b-wt-p6-E2 -b impl/p6-E2
ln -s /home/dev/projects/sdd_learn/ch5-1a2b/node_modules ../ch5-1a2b-wt-p4-E1/node_modules
ln -s /home/dev/projects/sdd_learn/ch5-1a2b/frontend/node_modules ../ch5-1a2b-wt-p4-E1/frontend/node_modules
ln -s /home/dev/projects/sdd_learn/ch5-1a2b/backend/.venv ../ch5-1a2b-wt-p6-E2/backend/.venv
```

## bad example
- 同一個時段,**兩個 phase 都在主工作區做**;Phase 6 的 T014 暫時把 `src/room.ts` 改成「收到聊天就換輪」跑對照組時,Phase 4 的前端 Scenario 剛好啟動伺服器跑到那個版本而變紅
```
subagent Phase 4 E1:/home/dev/projects/sdd_learn/ch5-1a2b
subagent Phase 6 E2:/home/dev/projects/sdd_learn/ch5-1a2b
```

## good example
- 邊界:時段 2 只有 Phase 2 一個 phase;**照樣開 worktree**,主 agent 同時在主工作區準備下一個時段時不會互相干擾
```
git worktree add ../ch5-1a2b-wt-p2-E2 -b impl/p2-E2
```

## bad example
- 邊界:同一個情況,因為「只有一個 subagent」就**讓它在主工作區做**;主 agent 在同一時間跑 Checkpoint 的指令,和它的對照組突變撞在一起
```
subagent Phase 2 E2:/home/dev/projects/sdd_learn/ch5-1a2b(主 agent 同時在這裡跑 uv run behave)
```

# Rule 2 [must] - 前置合併回目前的分支之後才開 worktree
- 一個 phase 的 `waits_for`(同一個 Endpoint 前面的 phase、「依賴」的 phase)都驗收、合併回目前的分支之後,才從目前的分支開它的 worktree
- 同一個時段的 phase 彼此不等,可以從同一個起點開
- 為什麼:worktree 是從開的那一刻的分支複製出來的;前端的 Scenario 從 worktree 啟動 `bun run src/server.ts`,依賴的後端行為沒合併進來,前端的紅燈就是後端沒好造成的,不是畫面沒做

## good example
- Phase 4 等 Phase 2、3;**兩個都合併之後才開 Phase 4 的 worktree**
```
git merge --ff-only impl/p3-E2   (Phase 3 驗收過)
git worktree add ../ch5-1a2b-wt-p4-E1 -b impl/p4-E1
```

## bad example
- 同一組 phase,**時段 2 就把 Phase 4 的 worktree 一起開好**;worktree 裡的 `src/room.ts` 還沒有聊天廣播,T008 的紅燈全部是後端沒回應
```
git worktree add ../ch5-1a2b-wt-p2-E2 -b impl/p2-E2
git worktree add ../ch5-1a2b-wt-p4-E1 -b impl/p4-E1
```

## good example
- 邊界:時段 5 的 Phase 5 與 Phase 7 都在時段 4 合併之後開;**兩個從同一個起點開,不必互等**
```
git worktree add ../ch5-1a2b-wt-p5-E1 -b impl/p5-E1
git worktree add ../ch5-1a2b-wt-p7-E2 -b impl/p7-E2
```

## bad example
- 邊界:同一個時段,覺得「後端先合併比較保險」就**讓 Phase 5 等 Phase 7 合併才開**;Phase 5 不依賴 Phase 7,平行白白少了一個
```
時段 5:Phase 7 → 合併 → 才開 Phase 5 的 worktree
```

# Rule 3 [must] - editable 安裝的專案讓匯入指向 worktree 的原始碼
- 專案本身以 editable 方式裝在共用的環境裡時(例如 `backend/.venv` 的 `_editable_impl_*.pth` 指向主工作區的 `backend`),worktree 裡跑測試要讓匯入指向 worktree 自己的原始碼(例如 `PYTHONPATH=<worktree>/backend uv run --no-sync behave …`),不讓工具重新同步共用環境
- 第一次跑測試前,先印出模組的 `__file__` 確認載入的是 worktree 的版本;端點指示的 Runner 與此刻應綠範圍照這個寫法
- 為什麼:symlink 連進來的 `.venv` 指向主工作區;直接 `uv run`,worktree 裡改的程式沒有被載入,測試跑的是主工作區的舊版,綠燈不能當證據

## good example
- Phase 2 的 worktree 連了共用的 `backend/.venv`,`framework` 是 editable 安裝;**用 `PYTHONPATH` 指向 worktree,先確認載入的是 worktree 的版本**
```
cd ../ch5-1a2b-wt-p2-E2/backend
PYTHONPATH=$PWD uv run --no-sync python -c "import framework; print(framework.__file__)"
→ /home/dev/projects/sdd_learn/ch5-1a2b-wt-p2-E2/backend/framework/__init__.py
PYTHONPATH=$PWD uv run --no-sync behave --tags="not @人工" ../specs/truth/features/backend/傳送訊息.feature
```

## bad example
- 同一個 worktree,**直接 `uv run behave`**;`framework` 從主工作區載入,worktree 裡改的 Step Definition 輔助程式沒有被跑到
```
cd ../ch5-1a2b-wt-p2-E2/backend && uv run behave ../specs/truth/features/backend/傳送訊息.feature
uv run python -c "import framework; print(framework.__file__)"
→ /home/dev/projects/sdd_learn/ch5-1a2b/backend/framework/__init__.py
```

## good example
- 邊界:前端的 worktree 沒有 editable 安裝,Playwright 從 worktree 的 `frontend/` 讀 `.features-gen` 與 `src/steps/`;**照平常的指令跑,不必設 `PYTHONPATH`**
```
cd ../ch5-1a2b-wt-p4-E1/frontend && npx bddgen --tags "not @人工" && npx playwright test specs/truth/features/frontend/傳送與顯示訊息
```

## bad example
- 邊界:同一個前端 worktree,照抄後端的寫法**加上 `uv run --no-sync`**;指令跑不起來,subagent 改成到主工作區跑
```
cd ../ch5-1a2b-wt-p4-E1/frontend && PYTHONPATH=$PWD uv run --no-sync npx playwright test …
```

# Rule 4 [must] - 依完成順序合併回目前的分支,有衝突就停下
- 每個 worktree 的 commit 驗收過之後,依驗收完成的順序(同時完成時依 phase 序號)用 `git merge --ff-only` 合併回目前的分支;前一個合併之後,後面的分支先在它的 worktree 裡 `git rebase <目前的分支>`
- 需要 rebase 的,rebase 之後在 worktree 裡重跑這個 phase 的此刻應綠範圍,全綠才 fast-forward 合併;不需要 rebase 的直接合併,不另外重跑
- rebase 或合併有衝突時,不自己挑一邊解;`git rebase --abort` 退回,停下這個 phase,在 Checkpoint 報告列出衝突的檔
- 合併完成後,移除 worktree 與它的分支:`git worktree remove <路徑>`、`git branch -d impl/p<phase>-E<端點>`
- 為什麼:fast-forward 合併讓每一筆 commit 都保持驗收過的樣子;rebase 過的是一個沒驗收過的組合,重跑一次此刻應綠範圍才知道兩條車道的改動有沒有互相影響;衝突時自己挑一邊,等於沒驗收就改了別人的程式;不移除 worktree,下次開同名的分支會失敗

## good example
- 時段 4 的 Phase 6 先完成;**Phase 4 在自己的 worktree rebase,重跑此刻應綠範圍之後才合併**
```
git merge --ff-only impl/p6-E2
git -C ../ch5-1a2b-wt-p4-E1 rebase 002-in-game-chat
(worktree)cd frontend && npx bddgen && npx playwright test specs/truth/features/frontend/配對並開始對局.feature …(這次沒排 phase 的檔)   → 4 passed
(worktree)cd frontend && npx bddgen --tags "not @人工" && npx playwright test specs/truth/features/frontend/傳送與顯示訊息   → 14 passed
git merge --ff-only impl/p4-E1
git worktree remove ../ch5-1a2b-wt-p6-E2 && git branch -d impl/p6-E2
git worktree remove ../ch5-1a2b-wt-p4-E1 && git branch -d impl/p4-E1
```

## bad example
- 同一次合併,**直接 `git merge impl/p4-E1` 產生合併 commit**,也沒有重跑;Phase 6 在 `src/room.ts` 加的檢查讓前端的一個 Scenario 變紅,要到 Phase 9 才發現
```
git merge impl/p6-E2
git merge impl/p4-E1
```

## good example
- 邊界:Phase 4 rebase 時衝突在 `tasks.md` 的勾選列;**照樣 abort 停下**,在 Checkpoint 報告列出,由使用者決定怎麼併
```
git -C ../ch5-1a2b-wt-p4-E1 rebase 002-in-game-chat   → CONFLICT: specs/plans/002-in-game-chat/tasks.md
git -C ../ch5-1a2b-wt-p4-E1 rebase --abort
Checkpoint 報告:Phase 4 未合併,衝突檔 tasks.md
```

## bad example
- 邊界:同一個衝突,因為「只是勾選列,兩邊都勾就好」就**自己合併兩邊的勾選**;其中一列在 Phase 6 是 ⏸ 延後的任務,被合成已勾
```
(手動把兩邊的 [X] 都留下,git rebase --continue)
```

# Rule 5 [must] - 同一個前端 worktree 裡的兩次 bddgen 依序跑
- 此刻應綠範圍、Checkpoint 與 Gate 在同一個前端工作區要跑回歸與這次的檔兩條指令時,一條跑完才跑下一條,不平行、不放背景
- 為什麼:兩條指令各自先跑 `npx bddgen`,一條不帶 tags、一條帶 `--tags "not @人工"`,產物都寫進同一個 `.features-gen`;同時跑,後產生的會蓋掉先產生的,整檔帶 `@人工` 的 Scenario 會在回歸裡消失,通過數看起來正常卻少跑了

## good example
- T010 的此刻應綠範圍有兩條;**一條跑完才跑下一條**
```
cd frontend && npx bddgen && npx playwright test specs/truth/features/frontend/配對並開始對局.feature …(這次沒排 phase 的檔)   → 4 passed
cd frontend && npx bddgen --tags "not @人工" && npx playwright test specs/truth/features/frontend/傳送與顯示訊息   → 14 passed
```

## bad example
- 同一組指令,**兩條放背景同時跑**;回歸那一條讀到的是帶 tags 產生的 `.features-gen`,回歸的檔顯示 `No tests found` 卻被當成沒有失敗
```
(cd frontend && npx bddgen && npx playwright test specs/truth/features/frontend/配對並開始對局.feature …) &
(cd frontend && npx bddgen --tags "not @人工" && npx playwright test specs/truth/features/frontend/傳送與顯示訊息) &
```

## good example
- 邊界:時段 4 的 Phase 4(E1)與 Phase 6(E2)同時在跑;**它們在不同的 worktree,`.features-gen` 各自一份,可以平行**
```
../ch5-1a2b-wt-p4-E1/frontend:npx bddgen --tags "not @人工" && npx playwright test …
../ch5-1a2b-wt-p6-E2/backend:uv run --no-sync behave …
```

## bad example
- 邊界:同一個時段,把這條 Rule 當成「前端一次只能跑一條」,**讓 Phase 6 的後端等 Phase 4 的前端跑完**;不同的 worktree 不共用 `.features-gen`,白白串行
```
時段 4:Phase 4 前端 Runner → 才開始 Phase 6 後端 Runner
```
