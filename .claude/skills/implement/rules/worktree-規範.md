# Rule 1 [must] - 交給 subagent 的每一段開一個自己的 worktree
- 委派前,替 `plan_scope.py` 的 `segments` 裡要開工的每一段從目前的分支開一個 worktree:`git worktree add ../<repo 名稱>-wt-E<端點序號>-p<這一段第一個 phase 的序號> -b impl/E<端點序號>-p<這一段第一個 phase 的序號>`;這一段的每個 phase 都在這一個 worktree 裡做,各自 commit
- 被 gitignore、又是執行測試需要的相依(例如 `backend/.venv`、`node_modules`、`frontend/node_modules`),用 symlink 從主工作區連進 worktree,不在 worktree 裡重新安裝;連好之後 `git status --short` 還看得到的 symlink,寫進 `git rev-parse --git-path info/exclude` 指到的檔,不讓它被 commit
- 端點指示的「你在…工作」寫這個 worktree 的路徑;subagent 在裡面跑測試與 commit,主 agent 的核對、抽查與 rebase 也在同一個 worktree,勾選等合併之後在主工作區做
- worktree 只帶得到已經 commit 的內容:Plan 資料夾與 `specs/truth/` 還有沒 commit 的變更時不開 worktree,先停下請使用者決定怎麼提交
- 為什麼:兩條車道同時在做時,共用一個工作區,一個的對照組突變會被另一個的測試跑到,撤回後還可能跑到舊的 `.pyc`;一段一個 worktree,這一段的 commit 也剛好是一組可以合併或丟掉的單位。一個 phase 開一個,同一條車道連著做的 phase 每個都要付一次開 worktree、連相依與合併。subagent 以 `git add -A` commit,沒被忽略的 symlink 會被一起 commit 進去,commit 的 tree 就和測試當時的對不上,`check_evidence.py` 會判不過

## good example
- E1 的 Phase 4 與 E2 的 Phase 2、3、6 一段同時開工;**一段開一個 worktree,相依用 symlink 連進去並排除**
```
git worktree add ../ch5-1a2b-wt-E1-p4 -b impl/E1-p4
git worktree add ../ch5-1a2b-wt-E2-p2 -b impl/E2-p2
ln -s /home/dev/projects/sdd_learn/ch5-1a2b/node_modules ../ch5-1a2b-wt-E1-p4/node_modules
ln -s /home/dev/projects/sdd_learn/ch5-1a2b/frontend/node_modules ../ch5-1a2b-wt-E1-p4/frontend/node_modules
ln -s /home/dev/projects/sdd_learn/ch5-1a2b/backend/.venv ../ch5-1a2b-wt-E2-p2/backend/.venv
git -C ../ch5-1a2b-wt-E1-p4 status --short   → (無輸出,symlink 都已被 .gitignore 忽略,不必加 exclude)
git -C ../ch5-1a2b-wt-E2-p2 status --short   → (無輸出)
```

## bad example
- 同一組,**兩段都在主工作區做**;E2 的 T014 暫時把 `src/room.ts` 改成「收到聊天就換輪」跑對照組時,E1 的前端 Scenario 剛好啟動伺服器跑到那個版本而變紅
```
subagent E1 Phase 4:/home/dev/projects/sdd_learn/ch5-1a2b
subagent E2 Phase 2–3–6:/home/dev/projects/sdd_learn/ch5-1a2b
```

## good example
- 邊界:E2 這一段有 Phase 2、3、6 三個 phase;**三個 phase 共用這一個 worktree,不替 Phase 3、6 另開**
```
git worktree add ../ch5-1a2b-wt-E2-p2 -b impl/E2-p2
(Phase 2、3、6 的 commit 都在 impl/E2-p2 上)
```

## bad example
- 邊界:同一段,**照舊一個 phase 開一個 worktree**;Phase 3 要等 Phase 2 合併回去才能開,連著做變回一個一個做
```
git worktree add ../ch5-1a2b-wt-p2-E2 -b impl/p2-E2
git worktree add ../ch5-1a2b-wt-p3-E2 -b impl/p3-E2
git worktree add ../ch5-1a2b-wt-p6-E2 -b impl/p6-E2
```

# Rule 2 [must] - 前置合併回目前的分支之後才開 worktree
- 一段的 `waits_for`(第一個 phase 的前置:同一個 Endpoint 前面的段、「依賴」的 phase)都驗收、合併回目前的分支之後,才從目前的分支開它的 worktree
- 不同車道、彼此不等的段可以從同一個起點開;一段開工之後,不等別條車道
- 為什麼:worktree 是從開的那一刻的分支複製出來的;前端的 Scenario 從 worktree 啟動 `bun run src/server.ts`,依賴的後端行為沒合併進來,前端的紅燈就是後端沒好造成的,不是畫面沒做

## good example
- E1 的 Phase 4 等 Phase 2、3;**E2 那一段合併之後才開 Phase 4 的 worktree**
```
git merge --ff-only impl/E2-p2   (Phase 2、3、6 這一段驗收過)
git worktree add ../ch5-1a2b-wt-E1-p4 -b impl/E1-p4
```

## bad example
- 同一組,**一開始就把 E1 的 worktree 一起開好**;worktree 裡的 `src/room.ts` 還沒有聊天廣播,T008 的紅燈全部是後端沒回應
```
git worktree add ../ch5-1a2b-wt-E2-p2 -b impl/E2-p2
git worktree add ../ch5-1a2b-wt-E1-p4 -b impl/E1-p4
```

## good example
- 邊界:E1 的 Phase 5 與 E2 的 Phase 7 前置都齊了;**兩段從同一個起點開,不必互等**
```
git worktree add ../ch5-1a2b-wt-E1-p5 -b impl/E1-p5
git worktree add ../ch5-1a2b-wt-E2-p7 -b impl/E2-p7
```

## bad example
- 邊界:同一個情況,覺得「後端先合併比較保險」就**讓 Phase 5 等 Phase 7 合併才開**;Phase 5 不依賴 Phase 7,平行白白少了一個
```
Phase 7 → 合併 → 才開 Phase 5 的 worktree
```

# Rule 3 [must] - editable 安裝的專案讓匯入指向 worktree 的原始碼
- 專案本身以 editable 方式裝在共用的環境裡時(例如 `backend/.venv` 的 `_editable_impl_*.pth` 指向主工作區的 `backend`),worktree 裡跑測試要讓匯入指向 worktree 自己的原始碼(例如 `PYTHONPATH=<worktree>/backend uv run --no-sync behave …`),不讓工具重新同步共用環境
- 第一次跑測試前,先印出模組的 `__file__` 確認載入的是 worktree 的版本;端點指示的 Runner 與此刻應綠範圍照這個寫法
- 為什麼:symlink 連進來的 `.venv` 指向主工作區;直接 `uv run`,worktree 裡改的程式沒有被載入,測試跑的是主工作區的舊版,綠燈不能當證據

## good example
- Phase 2 的 worktree 連了共用的 `backend/.venv`,`framework` 是 editable 安裝;**用 `PYTHONPATH` 指向 worktree,先確認載入的是 worktree 的版本**
```
cd ../ch5-1a2b-wt-E2-p2/backend
PYTHONPATH=$PWD uv run --no-sync python -c "import framework; print(framework.__file__)"
→ /home/dev/projects/sdd_learn/ch5-1a2b-wt-E2-p2/backend/framework/__init__.py
PYTHONPATH=$PWD uv run --no-sync behave --tags="not @人工" ../specs/truth/features/backend/傳送訊息.feature
```

## bad example
- 同一個 worktree,**直接 `uv run behave`**;`framework` 從主工作區載入,worktree 裡改的 Step Definition 輔助程式沒有被跑到
```
cd ../ch5-1a2b-wt-E2-p2/backend && uv run behave ../specs/truth/features/backend/傳送訊息.feature
uv run python -c "import framework; print(framework.__file__)"
→ /home/dev/projects/sdd_learn/ch5-1a2b/backend/framework/__init__.py
```

## good example
- 邊界:前端的 worktree 沒有 editable 安裝,Playwright 從 worktree 的 `frontend/` 讀 `.features-gen` 與 `src/steps/`;**照平常的指令跑,不必設 `PYTHONPATH`**
```
cd ../ch5-1a2b-wt-E1-p4/frontend && npx bddgen --tags "not @人工" && npx playwright test specs/truth/features/frontend/傳送與顯示訊息
```

## bad example
- 邊界:同一個前端 worktree,照抄後端的寫法**加上 `uv run --no-sync`**;指令跑不起來,subagent 改成到主工作區跑
```
cd ../ch5-1a2b-wt-E1-p4/frontend && PYTHONPATH=$PWD uv run --no-sync npx playwright test …
```

# Rule 4 [must] - 依完成順序合併回目前的分支,有衝突就停下
- 一段的每個 phase 都核對、驗收過之後,依交回的順序用 `git merge --ff-only` 合併回目前的分支;這一段開工之後目前的分支有新的 commit 時,先在它的 worktree 裡 `git rebase <目前的分支>`
- `check_evidence.py --phase` 的核對在 rebase 之前做:rebase 會改掉每一筆 commit 的 tree,之後就對不上存檔
- rebase 過的段是一份沒驗過的組合,驗收規範〈每一段交回時抽查重跑最後一個 phase 一次〉的那一次就在 rebase 之後跑,比對通過才 fast-forward 合併;這一次以外不另外重跑
- rebase 或合併有衝突時,不自己挑一邊解;`git rebase --abort` 退回,停下這一段,在 Checkpoint 報告列出衝突的檔
- 合併完成後,移除 worktree 與它的分支:`git worktree remove <路徑>`、`git branch -d impl/E<端點>-p<phase>`
- 為什麼:fast-forward 合併讓每一筆 commit 都保持驗收過的樣子;rebase 過的是一個沒驗收過的組合,重跑一次此刻應綠範圍才知道兩條車道的改動有沒有互相影響;衝突時自己挑一邊,等於沒驗收就改了別人的程式;不移除 worktree,下次開同名的分支會失敗

## good example
- E2 的一段先合併,E1 的 Phase 4 後交回;**先核對,再 rebase,抽查的那一次在 rebase 之後跑,通過才合併**
```
git merge --ff-only impl/E2-p2
check_evidence.py --phase 4 …   → ok(rebase 之前)
git -C ../ch5-1a2b-wt-E1-p4 rebase 002-in-game-chat
run_evidence.py --phase 4 --run green_scope --label spot;check_evidence.py --spot 4 --rebased   → ok
git merge --ff-only impl/E1-p4
git worktree remove ../ch5-1a2b-wt-E2-p2 && git branch -d impl/E2-p2
git worktree remove ../ch5-1a2b-wt-E1-p4 && git branch -d impl/E1-p4
```

## bad example
- 同一次合併,**直接 `git merge impl/E1-p4` 產生合併 commit**,也沒有在合併後的內容上跑過;E2 在 `src/room.ts` 加的檢查讓前端的一個 Scenario 變紅,要到 Phase 9 才發現
```
git merge impl/E2-p2
git merge impl/E1-p4
```

## good example
- 邊界:Phase 4 rebase 時衝突在 `public/index.html`;**照樣 abort 停下**,在 Checkpoint 報告列出,由使用者決定怎麼併
```
git -C ../ch5-1a2b-wt-E1-p4 rebase 002-in-game-chat   → CONFLICT: public/index.html
git -C ../ch5-1a2b-wt-E1-p4 rebase --abort
Checkpoint 報告:E1 Phase 4 這一段未合併,衝突檔 public/index.html
```

## bad example
- 邊界:同一個衝突,因為「只差幾行,兩邊都留就好」就**自己合併兩邊的改動**;合出來的畫面沒有任何一個 phase 驗收過
```
(手動把兩邊的區塊都留下,git rebase --continue)
```

## good example
- 邊界:E1 的段需要 rebase;**`check_evidence.py --phase` 在 rebase 之前跑**,那時 commit 的 tree 還對得上存檔
```
check_evidence.py --phase 4 --green-commit a1b2c3d   → ok
git -C ../ch5-1a2b-wt-E1-p4 rebase 002-in-game-chat
```

## bad example
- 邊界:同一段,**先 rebase 才核對**;每一筆 commit 的 tree 都變了,存檔全部對不上,核對一定不過
```
git -C ../ch5-1a2b-wt-E1-p4 rebase 002-in-game-chat
check_evidence.py --phase 4 --green-commit e4f5a6b   → 不過:最後一次執行不是在 commit 的那一份程式碼上跑的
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
- 邊界:E1 的 Phase 4 與 E2 的 Phase 6 同時在跑;**它們在不同的 worktree,`.features-gen` 各自一份,可以平行**
```
../ch5-1a2b-wt-E1-p4/frontend:npx bddgen --tags "not @人工" && npx playwright test …
../ch5-1a2b-wt-E2-p6/backend:uv run --no-sync behave …
```

## bad example
- 邊界:同一個情況,把這條 Rule 當成「前端一次只能跑一條」,**讓 Phase 6 的後端等 Phase 4 的前端跑完**;不同的 worktree 不共用 `.features-gen`,白白串行
```
Phase 4 前端 Runner → 才開始 Phase 6 後端 Runner
```

# Rule 6 [must] - 開不了 worktree 時一段一段在目前的工作區做
- `git worktree add` 被執行環境擋下(權限設定不允許、沙箱拒絕寫到 repo 外的路徑),或殘留的同名 worktree 與分支依〈依完成順序合併回目前的分支,有衝突就停下〉移除後仍然開不了時,改在目前的工作區、目前的分支上做,不另想辦法複製一份工作區
- 切換前先跑 `git status --porcelain --untracked-files=all`(一定要帶 `--untracked-files=all`:使用者若設了 `status.showUntrackedFiles=no`,不帶時未追蹤檔會被藏起來、誤判成乾淨,`git add -A` 照樣會把它們 commit;範圍是整個工作區,不只 Plan 與 Truth):有任何輸出(已追蹤的修改、已暫存、未追蹤、沒被忽略的檔)就不切換,停下請使用者先提交、stash 或移走再繼續;輸出為空才在目前的工作區做。端點指示的 `git add -A` 與突變還原的 `git checkout -- <實作檔>` 在這個做法下會碰到工作區裡所有沒 commit 的東西,所以一開始就要是乾淨的
- 一次只交出一段:前一段核對、驗收、勾選並 commit 之後,才把下一段交給 subagent;不平行
- 段檔、證據資料夾、端點指示與核對的 `--repo` 都寫專案根目錄,`plan_scope.py` 不帶 `--rewrite`;端點指示的 worktree 路徑寫專案根目錄、分支寫目前的分支,刪掉「不要動 <專案根目錄>」那一句;subagent 的 commit 直接落在目前的分支上,不 rebase、不合併、不移除 worktree,抽查重跑照做、不加 `--rebased`
- 第一次改用這個做法時,在下一份 Checkpoint 報告的〈未驗證〉列一行:開不了 worktree 的指令與錯誤訊息、這一輪改成依序在目前的工作區做
- 為什麼:worktree 是為了讓兩段平行時不互相跑到對方的改動;開不了時,唯一不會互相干擾的做法就是不平行,而不是停下整個實作。自己複製出一份工作區,`.git` 與相依的連結指向哪裡沒人驗過,證據的 commit 對不上;沒寫進報告,使用者不知道這一輪少了隔離

## good example
- `git worktree add ../ai-dev-env-wt-E1-p3 -b impl/E1-p3` 被執行環境拒絕;**E1 與 E2 兩段改成一段做完才交下一段,都在主工作區,並在報告註明**
```
git worktree add ../ai-dev-env-wt-E1-p3 -b impl/E1-p3   → 被拒:Permission to write outside the working directory denied
plan_scope.py --repo /home/dev/infra/ai-dev-env --scope "Phase 3, Phase 4"   (不帶 --rewrite)
subagent E1 Phase 3–4:/home/dev/infra/ai-dev-env(分支 005-quota-cli)
check_evidence.py --repo /home/dev/infra/ai-dev-env --phase 3 …   → ok;抽查 --spot 4 → ok;勾選並 commit
subagent E2 Phase 5:/home/dev/infra/ai-dev-env(分支 005-quota-cli)
Checkpoint 報告〈未驗證〉:git worktree add 被拒(Permission … denied),這一輪 E1、E2 依序在主工作區做
```

## bad example
- 同一個拒絕,**照舊讓兩段同時在主工作區做**,還用 `cp -r` 複製一份當 worktree;E2 的對照組突變被 E1 的測試跑到,複本的 commit 也沒有落在 `005-quota-cli` 上
```
cp -r /home/dev/infra/ai-dev-env /tmp/ai-dev-env-E2
subagent E1 Phase 3–4:/home/dev/infra/ai-dev-env
subagent E2 Phase 5:/tmp/ai-dev-env-E2
```

## good example
- 邊界:同一個拒絕,但工作區有使用者自己沒 commit 的檔;**不切換,停下請使用者先提交或 stash,`git status --porcelain --untracked-files=all` 沒有輸出才改用這條**(即使 `status.showUntrackedFiles=no`,帶了參數 `notes.md` 仍會列出)
```
git worktree add ../ai-dev-env-wt-E1-p3 -b impl/E1-p3   → 被拒
git status --porcelain --untracked-files=all   →  M src/cli.py / ?? notes.md
(停下:請先提交或 stash src/cli.py 與 notes.md,再繼續)
```

## bad example
- 邊界:同一個拒絕,但工作區有使用者自己沒 commit 的檔,**直接改在主工作區做**;subagent 的 `git add -A` 把 `notes.md` 一起 commit 進 phase,突變還原也可能蓋掉 `src/cli.py` 的手改
```
git worktree add ../ai-dev-env-wt-E1-p3 -b impl/E1-p3   → 被拒
git status --porcelain   →  M src/cli.py(設了 status.showUntrackedFiles=no,沒帶 --untracked-files=all,notes.md 被藏起來)
subagent E1 Phase 3–4:/home/dev/infra/ai-dev-env
```

## good example
- 邊界:`git worktree add` 失敗是因為上一輪的 `impl/E1-p3` 沒有刪;**先照〈依完成順序合併回目前的分支,有衝突就停下〉移除殘留,再開一次就開得了,不改用這條**
```
git worktree add ../ai-dev-env-wt-E1-p3 -b impl/E1-p3   → fatal: a branch named 'impl/E1-p3' already exists
git branch -d impl/E1-p3 && git worktree add ../ai-dev-env-wt-E1-p3 -b impl/E1-p3   → ok
```

## bad example
- 邊界:同一個殘留分支,**一失敗就改在主工作區依序做**;失去了平行,殘留的分支也還在
```
git worktree add ../ai-dev-env-wt-E1-p3 -b impl/E1-p3   → fatal: a branch named 'impl/E1-p3' already exists
(改在主工作區依序做)
```
