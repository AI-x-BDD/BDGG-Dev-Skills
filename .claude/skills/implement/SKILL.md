---
name: implement
description: 要依 tasks.md 開始寫程式、把拆好的任務實作出來時,用這支 Skill 確認範圍與待決問題,照 Endpoint 車道與依賴把 Feature File phase 切成段,一段交給一個 sonnet subagent 在一個 worktree 連著做,每個 phase 以 bdd 走 Red、Green、Refactor 並各自 commit,測試一律存成證據,主 agent 以腳本核對存檔、每段抽查重跑一次,通過才合併與勾選,只在寫了 Checkpoint 的 phase 或有待決問題、停下的任務、未驗證項目時停下交報告,交出完成報告前以 Acceptance Gate 重跑每個 Feature File 的 Runner、比對 Scenario 數並列出 @人工 案例,任務都做完時,有設計文件的端點先轉交 design-verify 驗收架構、架構修正項交給最多 3 輪的修正輪,再核對 Truth 變更清單、跑這次的 acceptance 與比對 Scenario 數的 Truth 全部回歸,問使用者是否交付這次迭代,同意才把 spec.md 標成已交付並提交,不合併也不 push;使用者提到 implement、實作、開始寫程式、照 tasks 做、執行任務、交付、speckit implement、開發這個功能時使用。(未驗證)
---

# SOP

## Phase 1: 確認執行計畫
1. Read **開工的依據**:使用者指定的範圍,Plan 資料夾的 spec.md(含「對既有行為的變更」的 CH)、research.md、tasks.md、plan.md 的待決問題與 truth-changes.md,以及 `specs/truth/techstack.md` 和變更清單列到的 Truth Feature Files 與 dsl.md。
2. Delegate 依 `rules/腳本執行-規範.md` 執行 `uv run scripts/check_truth_changes.py --plan <Plan 資料夾的路徑> --repo <專案根目錄> --require-ch-coverage` **取得變更清單的核對結果**;若有不過 → 結束。
3. Delegate 執行 `uv run scripts/find_truth_impact.py --plan <Plan 資料夾的路徑> --repo <專案根目錄> --from-changes` **取得此刻被波及的 Feature File**:輸出存到 session 暫存區的 `impact.json`,不沿用 tasks 當時的那一份。
4. Delegate 執行 `uv run scripts/check_tasks.py --tasks <tasks.md 的路徑> --plan <Plan 資料夾的路徑> --repo <專案根目錄> --impact <session 暫存區的 impact.json>` **取得錨點、覆蓋、依賴與影響的檢查結果**;若有不過 → 結束。
5. Read Plan 資料夾裡 **analysis.md 最新一輪的判定**:沒有 analysis.md 就沒有判定;若判定是 ⛔ 不能進 `/implement` → 結束。
6. Delegate 執行 `uv run scripts/constitution_rules.py --constitution <專案根目錄>/constitution --artifact bdd/step-definition --artifact bdd/product-code` **取得套用到實作的憲法條文**:stdout 存到 session 暫存區的 `constitution.json`,整次實作只取這一次。
7. Delegate 執行 `uv run scripts/plan_scope.py --tasks <tasks.md 的路徑> --plan <Plan 資料夾的路徑> --repo <專案根目錄> --scope <範圍>` **取得範圍內的 phase、段與待決問題**:`segments` 是每條車道切成的段,一段最多 3 個 phase(`--max-phases`)。
8. Think 依 `rules/執行計畫-規範.md` **排出執行計畫**:每一段的 phase、由主 agent 還是哪個 Endpoint 的 subagent 做、在哪裡停下交報告。
9. Ask 依骨架 `templates/執行計畫.md` 與範例 `templates/執行計畫.example.md` **提出執行計畫與還沒決定的待決問題**,問使用者每一題怎麼決定、計畫要不要修改;若計畫要修改 → 跳至 Phase 1 Step 8。
10. Write 把使用者的決定**寫回 plan.md 的待決問題**。

## Phase 2: 做完一段
1. Delegate 執行 `uv run scripts/plan_scope.py --tasks <tasks.md 的路徑> --plan <Plan 資料夾的路徑> --repo <專案根目錄> --scope <範圍>` **取得此刻可以開工的段與 phase**:`segments` 裡 `ready` 的是可以開工的段,`ready` 裡不屬於任何一段的是主 agent 做的 phase。
2. Read **這一輪的任務依據**:可以開工、還沒有 subagent 在做的每個 phase 標題的 Feature File、phase 層 ⚙ 指到的規格元素與 📎 指到的段落。
3. Delegate 執行 `uv run scripts/check_features.py --tasks <tasks.md 的路徑> --plan <Plan 資料夾的路徑> --repo <專案根目錄> --scope <這一輪的 phase,例如 Phase 4, Phase 6>` **取得要做的 Scenario 清單**:每個檔的 `scenarios`,只列這次迭代的;若這一輪只有主 agent 做的 phase → 跳至 Phase 2 Step 17。
4. Write 依 `rules/worktree-規範.md` 替可以開工、還沒有 subagent 在做的每一段**各開一個 worktree**。
5. Delegate 執行 `uv run scripts/plan_scope.py --tasks <tasks.md 的路徑> --plan <Plan 資料夾的路徑> --repo <這一段的 worktree> --scope <這一段的 phase> --rewrite <換成 worktree 寫法的規則>` **取得每一段的段檔**:stdout 存到 session 暫存區的 `segment-<車道>-p<第一個 phase>.json`,裡面的指令已經是在 worktree 執行的寫法。
6. Delegate 執行 `uv run scripts/run_evidence.py --dir <session 暫存區的 evidence-<車道>-p<第一個 phase>> --repo <這一段的 worktree> --init --lane <車道> --phases <這一段的 phase 序號> --model sonnet` **開好每一段的證據資料夾**。
7. Delegate 依骨架 `templates/端點指示.md` 與範例 `templates/端點指示.example.md` 把每一段交給一個 subagent(委派時 `model` 參數帶 `sonnet`,在背景執行)**在它的 worktree 連著做完這一段**:每個 phase 的測試經 `run_evidence.py` 執行,各自 commit 並自查通過。
8. Delegate 執行 `uv run scripts/check_evidence.py --dir <這一段的證據資料夾> --scope-file <這一段的段檔> --repo <這一段的 worktree> --plan <worktree 裡的 Plan 資料夾> --phase <phase 序號> --green-commit <🔴🟢 的 commit> [--refactor-commit <🔵 的 commit>] [--remove-commit <🗑 的 commit>]` **取得交回的每個 phase 的核對結果**:哪一段先交回就先處理哪一段,一個 phase 一次,不重跑測試;若有不過 → 跳至 Phase 2 Step 7。
9. Delegate 執行 `uv run scripts/check_constitution_table.py --articles <session 暫存區的 constitution.json> --table <這個 phase 交回的對照表>` **取得憲法對照表的完整性檢查結果**:交回的每個 phase 一次,只看每條條文有沒有位置或不適用的原因;若有不過 → 跳至 Phase 2 Step 7。
10. Think 依 `rules/驗收-規範.md` 以核對結果與存下的輸出**逐一驗收這一段做完的任務**;若有任務不過 → 跳至 Phase 2 Step 7。
11. Write 目前的分支在這一段開工後有新的 commit 時,在 worktree **把這一段 rebase 到目前的分支**;若有衝突 → 跳至 Phase 2 Step 25。
12. Delegate 執行 `uv run scripts/run_evidence.py --dir <這一段的證據資料夾> --repo <這一段的 worktree> --scope-file <這一段的段檔> --phase <這一段最後一個 phase> --run green_scope --label spot` **抽查重跑最後一個 phase 一次**:只跑它的此刻應綠範圍。
13. Delegate 執行 `uv run scripts/check_evidence.py --dir <這一段的證據資料夾> --spot <這一段最後一個 phase> [--rebased]` **取得抽查與存檔的比對結果**:rebase 過才加 `--rebased`;若計數不一致 → 跳至 Phase 2 Step 25。
14. Write 把這一段的 commit **合併回目前的分支**並移除它的 worktree。
15. Write 在目前的分支**勾選這一段驗收過的任務**。
16. Delegate 依 `rules/提交-規範.md` 用 Skill 工具轉交 git-conventional-commit,**commit 這一段的勾選**。
17. Write 依 `rules/實作-規範.md` 照編號一次一個**做完由主 agent 做的任務**:這一輪裡 Setup、跨端點、NFR 重構、全域測試區的任務。
18. Delegate 執行 `uv run scripts/check_constitution_table.py --articles <session 暫存區的 constitution.json> --table <主 agent 這一輪寫的對照表>` **取得主 agent 任務的對照表檢查結果**;若有不過 → 跳至 Phase 2 Step 17。
19. Think **逐一驗收主 agent 做完的任務**;若有任務不過 → 跳至 Phase 2 Step 17。
20. Write **勾選驗收過的主 agent 任務**。
21. Delegate 用 Skill 工具轉交 git-conventional-commit,**commit 驗收過的主 agent 任務**。
22. Read 這一輪寫了 Checkpoint 的 phase 的 **Checkpoint 指令執行的結果**;若有和停下的任務無關的不過 → 跳至 Phase 2 Step 17。
23. Delegate 執行 `uv run scripts/check_phase.py --tasks <tasks.md 的路徑> --phase <這一輪合併或做完的每個 phase 的序號,一次一個> --plan <Plan 資料夾的路徑>` **取得勾選與待決問題表的檢查結果**,描述開頭標 ⏸ 的延後任務列在 `paused_tasks`、不算沒勾;若有沒勾、也沒停下的任務,或待決問題表有格式不符的列 → 跳至 Phase 2 Step 1。
24. Think 照執行計畫 **判斷要不要停下交 Checkpoint 報告**:這一輪有寫了 Checkpoint 的 phase,或有新登記的待決問題、停下的任務、未驗證的項目才停;若只要往下做而範圍內還有沒做完的 phase → 跳至 Phase 2 Step 1;若只要往下做而範圍已做完 → 跳至 Phase 3 Step 1。
25. Ask 依骨架 `templates/Checkpoint報告.md` 與範例 `templates/Checkpoint報告.example.md` **提出 Checkpoint 報告**,問使用者要手動確認的項目過了沒有、這次登記的待決問題怎麼決定、可不可以往下做。
26. Write 把使用者的決定**寫回 plan.md 的待決問題**。
27. Delegate 用 Skill 工具轉交 git-conventional-commit,**commit 寫回決定的 plan.md**;若這次的決定要補新行為 → 結束;若有停下的任務、手動確認沒過或範圍內還有沒做完的 phase → 跳至 Phase 2 Step 1。

## Phase 3: 取得交付前的檢查結果
1. Read tasks.md〈端點〉表與 plan.md 的端點盤點,**列出有設計文件的 Endpoint**;若沒有 → 跳至 Phase 3 Step 13。
2. Delegate 依 `rules/修正輪-規範.md` 用 Skill 工具轉交 design-verify 以中間輪跑,交給不帶這場對話脈絡的 subagent,**取得中間輪的驗收報告**:有設計文件的 Endpoint 一個一份;若沒有架構修正項 → 跳至 Phase 3 Step 12。
3. Think **判斷要不要再修一輪**;若已經開過 3 輪,或上一輪的 `tree_changed` 是 false → 跳至 Phase 3 Step 12。
4. Write 照開段的做法**開這一輪的 worktree**。
5. Delegate 執行 `uv run scripts/run_evidence.py --dir <session 暫存區的 evidence-round<N>> --repo <這一輪的 worktree> --init --round <N> --tasks <worktree 裡的 tasks.md> --report <這一輪依據的驗收報告> --model sonnet` **開好這一輪的證據資料夾**。
6. Delegate 依骨架 `templates/修正輪指示.md` 與範例 `templates/修正輪指示.example.md` 把架構修正項交給一個 subagent(委派時 `model` 參數帶 `sonnet`)**以 bdd Refactor 做完這一輪**:在 worktree 裡先存基準,每一小步存證據,結束時存一次全綠並 commit。
7. Delegate 執行 `uv run scripts/check_evidence.py --dir <這一輪的證據資料夾> --round <N> --base-commit <開輪時的 HEAD> --refactor-commit <這一輪的 commit> --tasks <worktree 裡的 tasks.md> --repo <這一輪的 worktree>` **取得這一輪的核對結果**;若有不過 → 跳至 Phase 3 Step 11。
8. Delegate 執行 `uv run scripts/run_evidence.py --dir <這一輪的證據資料夾> --repo <這一輪的 worktree> --run regression --tasks <worktree 裡的 tasks.md> --label spot` **抽查重跑這一輪一次**。
9. Delegate 執行 `uv run scripts/check_evidence.py --dir <這一輪的證據資料夾> --spot-round <N>` **取得抽查與存檔的比對結果**;若計數不一致 → 跳至 Phase 3 Step 11。
10. Write 把這一輪的 commit **合併回目前的分支**並移除它的 worktree;若合併完成 → 跳至 Phase 3 Step 2。
11. Write **丟棄這一輪的 worktree**:不合併,移除 worktree 與它的分支,這一輪算用掉一輪的額度;若丟棄完成 → 跳至 Phase 3 Step 3。
12. Delegate 用 Skill 工具轉交 design-verify 以完整跑,交給不帶這場對話脈絡的 subagent,**取得完整的驗收報告與回寫的設計文件**:有設計文件的 Endpoint 一個一份,附上修正輪沒解掉的架構修正項。
13. Delegate 執行 `uv run scripts/check_features.py --tasks <tasks.md 的路徑> --plan <Plan 資料夾的路徑> --repo <專案根目錄> --scope <範圍>` **重跑 Runner 比對每個檔的 Scenario 數**;若有沒對上的 Feature File → 跳至 Phase 2 Step 1。
14. Think **對過範圍內每條 SC 的量測結果**:有數字的寫出數字,量不到的與只能人工量的標未驗證。
15. Delegate 執行 `uv run scripts/deliver_plan.py --plan <Plan 資料夾的路徑> --check` **取得交付的前置條件**:spec.md 的狀態還不是已交付、tasks.md 沒有沒勾也沒延後的任務;若有前置條件不過 → 跳至 Phase 4 Step 4。
16. Delegate 執行 `uv run scripts/check_truth_changes.py --plan <Plan 資料夾的路徑> --repo <專案根目錄> --require-ch-coverage` **核對變更清單與實際改到的 Truth**;若有不過 → 跳至 Phase 2 Step 1。
17. Delegate 執行 `uv run scripts/check_features.py --tasks <tasks.md 的路徑> --plan <Plan 資料夾的路徑> --repo <專案根目錄> --scope 跨端點` **重跑這次 Plan 的 acceptance**;若有沒對上的 Feature File → 跳至 Phase 2 Step 1。
18. Delegate 執行 `uv run scripts/check_regression.py --tasks <tasks.md 的路徑> --repo <專案根目錄>` **取得 Truth 全部回歸的結果**:〈端點〉表每個 Endpoint 的回歸指令,通過數要等於那個端點資料夾的 Scenario 數;若有不過的端點 → 跳至 Phase 2 Step 1。
19. Delegate 執行 `uv run scripts/smoke_deploy.py --repo <專案根目錄> [--env <避開正在跑的服務的 KEY=VAL>]… [--url <入口網址>]…` **取得正式部署的煙霧結果**:有部署產出時以正式方式建置並啟動,等健康檢查、打入口,結束後拆掉;沒有部署產出時腳本回報跳過;若有不過 → 跳至 Phase 2 Step 1。
20. Delegate 執行 `uv run scripts/check_workflows.py --path <專案根目錄>/.github/workflows` **取得 CI workflow 的驗證結果**:每個 `uses:` 引用的 action 是否存在與 workflow 的結構,沒有 workflow 時腳本回報跳過;若有不過 → 跳至 Phase 2 Step 1。
21. Delegate 執行 `uv run scripts/check_deploy_install.py --repo <專案根目錄>` **取得部署流程的乾淨安裝結果**:照 workflow 與 Dockerfile 的 `uv sync` 在沒有憑證的乾淨環境安裝,並查部署會跑的測試直接 import 的套件,沒有 `uv sync` 時腳本回報跳過;若有不過 → 跳至 Phase 2 Step 1。

## Phase 4: 交付並交出完成報告
1. Ask 依 `rules/交付-規範.md`、骨架 `templates/交付確認.md` 與範例 `templates/交付確認.example.md` **問使用者是否交付這次迭代**;若使用者不交付 → 跳至 Phase 4 Step 4。
2. Delegate 執行 `uv run scripts/deliver_plan.py --plan <Plan 資料夾的路徑>` **把 spec.md 的狀態改成已交付**。
3. Delegate 用 Skill 工具轉交 git-conventional-commit,**commit 交付這次迭代的變更**。
4. Delegate 執行 `uv run scripts/check_evidence.py --dir <每一段的證據資料夾,一次一個> --summary` **取得每一段的執行量測**:每個 phase 的測試次數與秒數、這一段用的模型。
5. Report 依骨架 `templates/完成報告.md` 與範例 `templates/完成報告.example.md` **交出完成報告**,`## 未驗證` 照貼 `check_features.py` 的 `manual_lines`,`## 執行量測` 照貼上一步的結果。

<details open>
<summary>🗺️ 流程視覺圖 (點擊展開/收合)</summary>

```mermaid
flowchart TD
    subgraph P1["Phase 1: 確認執行計畫"]
        P1S1["1. Read：開工的依據"]
        P1S2["2. Delegate：取得變更清單的核對結果"]
        G_P1S2_1{"有不過？"}
        P1S3["3. Delegate：取得此刻<br/>被波及的 Feature File"]
        P1S4["4. Delegate：取得錨點、覆<br/>蓋、依賴與影響的檢查結果"]
        G_P1S4_1{"有不過？"}
        P1S5["5. Read：analysis.md 最新一輪的判定"]
        G_P1S5_1{"判定是 ⛔ 不能進<br/>/implement？"}
        P1S6["6. Delegate：取得套<br/>用到實作的憲法條文"]
        P1S7["7. Delegate：取得範圍內<br/>的 phase、段與待決問題"]
        P1S8["8. Think：排出執行計畫"]
        P1S9["9. Ask：提出執行計畫<br/>與還沒決定的待決問題"]
        G_P1S9_1{"計畫要修改？"}
        P1S10["10. Write：寫回 plan.md 的待決問題"]
    end
    subgraph P2["Phase 2: 做完一段"]
        P2S1["1. Delegate：取得此刻<br/>可以開工的段與 phase"]
        P2S2["2. Read：這一輪的任務依據"]
        P2S3["3. Delegate：取得要<br/>做的 Scenario 清單"]
        G_P2S3_1{"這一輪只有主 agent<br/>做的 phase？"}
        P2S4["4. Write：各開一個 worktree"]
        P2S5["5. Delegate：取得每一段的段檔"]
        P2S6["6. Delegate：開好每一段的證據資料夾"]
        P2S7["7. Delegate：在它的<br/>worktree 連著做完這一段"]
        P2S8["8. Delegate：取得交回的<br/>每個 phase 的核對結果"]
        G_P2S8_1{"有不過？"}
        P2S9["9. Delegate：取得憲法<br/>對照表的完整性檢查結果"]
        G_P2S9_1{"有不過？"}
        P2S10["10. Think：逐一驗收這一段做完的任務"]
        G_P2S10_1{"有任務不過？"}
        P2S11["11. Write：把這一段<br/>rebase 到目前的分支"]
        G_P2S11_1{"有衝突？"}
        P2S12["12. Delegate：抽查重<br/>跑最後一個 phase 一次"]
        P2S13["13. Delegate：取得抽<br/>查與存檔的比對結果"]
        G_P2S13_1{"計數不一致？"}
        P2S14["14. Write：合併回目前的分支"]
        P2S15["15. Write：勾選這一段驗收過的任務"]
        P2S16["16. Delegate：commit 這一段的勾選"]
        P2S17["17. Write：做完由主 agent 做的任務"]
        P2S18["18. Delegate：取得主 agent<br/>任務的對照表檢查結果"]
        G_P2S18_1{"有不過？"}
        P2S19["19. Think：逐一驗收<br/>主 agent 做完的任務"]
        G_P2S19_1{"有任務不過？"}
        P2S20["20. Write：勾選驗收過的主 agent 任務"]
        P2S21["21. Delegate：commit<br/>驗收過的主 agent 任務"]
        P2S22["22. Read：Checkpoint 指令執行的結果"]
        G_P2S22_1{"有和停下的任務<br/>無關的不過？"}
        P2S23["23. Delegate：取得勾選<br/>與待決問題表的檢查結果"]
        G_P2S23_1{"有沒勾、也沒停下的<br/>任務,或待決問題表<br/>有格式不符的列？"}
        P2S24["24. Think：判斷要不要<br/>停下交 Checkpoint 報告"]
        G_P2S24_1{"只要往下做而範圍內還<br/>有沒做完的 phase？"}
        G_P2S24_2{"只要往下做而範圍已做完？"}
        P2S25["25. Ask：提出 Checkpoint 報告"]
        P2S26["26. Write：寫回 plan.md 的待決問題"]
        P2S27["27. Delegate：commit<br/>寫回決定的 plan.md"]
        G_P2S27_1{"這次的決定要補新行為？"}
        G_P2S27_2{"有停下的任務、手動<br/>確認沒過或範圍內還<br/>有沒做完的 phase？"}
    end
    subgraph P3["Phase 3: 取得交付前的檢查結果"]
        P3S1["1. Read：列出有設計文件的 Endpoint"]
        G_P3S1_1{"沒有？"}
        P3S2["2. Delegate：取得中間輪的驗收報告"]
        G_P3S2_1{"沒有架構修正項？"}
        P3S3["3. Think：判斷要不要再修一輪"]
        G_P3S3_1{"已經開過 3 輪,或上一輪的<br/>tree_changed 是 false？"}
        P3S4["4. Write：開這一輪的 worktree"]
        P3S5["5. Delegate：開好這一輪的證據資料夾"]
        P3S6["6. Delegate：以 bdd<br/>Refactor 做完這一輪"]
        P3S7["7. Delegate：取得這一輪的核對結果"]
        G_P3S7_1{"有不過？"}
        P3S8["8. Delegate：抽查重跑這一輪一次"]
        P3S9["9. Delegate：取得抽<br/>查與存檔的比對結果"]
        G_P3S9_1{"計數不一致？"}
        P3S10["10. Write：合併回目前的分支"]
        G_P3S10_1{"合併完成？"}
        P3S11["11. Write：丟棄這一輪的 worktree"]
        G_P3S11_1{"丟棄完成？"}
        P3S12["12. Delegate：取得完整的<br/>驗收報告與回寫的設計文件"]
        P3S13["13. Delegate：重跑 Runner<br/>比對每個檔的 Scenario 數"]
        G_P3S13_1{"有沒對上的<br/>Feature File？"}
        P3S14["14. Think：對過範圍<br/>內每條 SC 的量測結果"]
        P3S15["15. Delegate：取得交付的前置條件"]
        G_P3S15_1{"有前置條件不過？"}
        P3S16["16. Delegate：核對變更<br/>清單與實際改到的 Truth"]
        G_P3S16_1{"有不過？"}
        P3S17["17. Delegate：重跑這<br/>次 Plan 的 acceptance"]
        G_P3S17_1{"有沒對上的<br/>Feature File？"}
        P3S18["18. Delegate：取得<br/>Truth 全部回歸的結果"]
        G_P3S18_1{"有不過的端點？"}
        P3S19["19. Delegate：取得正式部署的煙霧結果"]
        G_P3S19_1{"有不過？"}
        P3S20["20. Delegate：取得 CI<br/>workflow 的驗證結果"]
        G_P3S20_1{"有不過？"}
        P3S21["21. Delegate：取得部<br/>署流程的乾淨安裝結果"]
        G_P3S21_1{"有不過？"}
    end
    subgraph P4["Phase 4: 交付並交出完成報告"]
        P4S1["1. Ask：問使用者是否交付這次迭代"]
        G_P4S1_1{"使用者不交付？"}
        P4S2["2. Delegate：把 spec.md<br/>的狀態改成已交付"]
        P4S3["3. Delegate：commit<br/>交付這次迭代的變更"]
        P4S4["4. Delegate：取得每一段的執行量測"]
        P4S5["5. Report：交出完成報告"]
    end
    End["結束"]
    P1S1 --> P1S2
    P1S2 --> G_P1S2_1
    G_P1S2_1 -->|是| End
    G_P1S2_1 -->|否| P1S3
    P1S3 --> P1S4
    P1S4 --> G_P1S4_1
    G_P1S4_1 -->|是| End
    G_P1S4_1 -->|否| P1S5
    P1S5 --> G_P1S5_1
    G_P1S5_1 -->|是| End
    G_P1S5_1 -->|否| P1S6
    P1S6 --> P1S7
    P1S7 --> P1S8
    P1S8 --> P1S9
    P1S9 --> G_P1S9_1
    G_P1S9_1 -->|是| P1S8
    G_P1S9_1 -->|否| P1S10
    P1S10 --> P2S1
    P2S1 --> P2S2
    P2S2 --> P2S3
    P2S3 --> G_P2S3_1
    G_P2S3_1 -->|是| P2S17
    G_P2S3_1 -->|否| P2S4
    P2S4 --> P2S5
    P2S5 --> P2S6
    P2S6 --> P2S7
    P2S7 --> P2S8
    P2S8 --> G_P2S8_1
    G_P2S8_1 -->|是| P2S7
    G_P2S8_1 -->|否| P2S9
    P2S9 --> G_P2S9_1
    G_P2S9_1 -->|是| P2S7
    G_P2S9_1 -->|否| P2S10
    P2S10 --> G_P2S10_1
    G_P2S10_1 -->|是| P2S7
    G_P2S10_1 -->|否| P2S11
    P2S11 --> G_P2S11_1
    G_P2S11_1 -->|是| P2S25
    G_P2S11_1 -->|否| P2S12
    P2S12 --> P2S13
    P2S13 --> G_P2S13_1
    G_P2S13_1 -->|是| P2S25
    G_P2S13_1 -->|否| P2S14
    P2S14 --> P2S15
    P2S15 --> P2S16
    P2S16 --> P2S17
    P2S17 --> P2S18
    P2S18 --> G_P2S18_1
    G_P2S18_1 -->|是| P2S17
    G_P2S18_1 -->|否| P2S19
    P2S19 --> G_P2S19_1
    G_P2S19_1 -->|是| P2S17
    G_P2S19_1 -->|否| P2S20
    P2S20 --> P2S21
    P2S21 --> P2S22
    P2S22 --> G_P2S22_1
    G_P2S22_1 -->|是| P2S17
    G_P2S22_1 -->|否| P2S23
    P2S23 --> G_P2S23_1
    G_P2S23_1 -->|是| P2S1
    G_P2S23_1 -->|否| P2S24
    P2S24 --> G_P2S24_1
    G_P2S24_1 -->|是| P2S1
    G_P2S24_1 -->|否| G_P2S24_2
    G_P2S24_2 -->|是| P3S1
    G_P2S24_2 -->|否| P2S25
    P2S25 --> P2S26
    P2S26 --> P2S27
    P2S27 --> G_P2S27_1
    G_P2S27_1 -->|是| End
    G_P2S27_1 -->|否| G_P2S27_2
    G_P2S27_2 -->|是| P2S1
    G_P2S27_2 -->|否| P3S1
    P3S1 --> G_P3S1_1
    G_P3S1_1 -->|是| P3S13
    G_P3S1_1 -->|否| P3S2
    P3S2 --> G_P3S2_1
    G_P3S2_1 -->|是| P3S12
    G_P3S2_1 -->|否| P3S3
    P3S3 --> G_P3S3_1
    G_P3S3_1 -->|是| P3S12
    G_P3S3_1 -->|否| P3S4
    P3S4 --> P3S5
    P3S5 --> P3S6
    P3S6 --> P3S7
    P3S7 --> G_P3S7_1
    G_P3S7_1 -->|是| P3S11
    G_P3S7_1 -->|否| P3S8
    P3S8 --> P3S9
    P3S9 --> G_P3S9_1
    G_P3S9_1 -->|是| P3S11
    G_P3S9_1 -->|否| P3S10
    P3S10 --> G_P3S10_1
    G_P3S10_1 -->|是| P3S2
    G_P3S10_1 -->|否| P3S11
    P3S11 --> G_P3S11_1
    G_P3S11_1 -->|是| P3S3
    G_P3S11_1 -->|否| P3S12
    P3S12 --> P3S13
    P3S13 --> G_P3S13_1
    G_P3S13_1 -->|是| P2S1
    G_P3S13_1 -->|否| P3S14
    P3S14 --> P3S15
    P3S15 --> G_P3S15_1
    G_P3S15_1 -->|是| P4S4
    G_P3S15_1 -->|否| P3S16
    P3S16 --> G_P3S16_1
    G_P3S16_1 -->|是| P2S1
    G_P3S16_1 -->|否| P3S17
    P3S17 --> G_P3S17_1
    G_P3S17_1 -->|是| P2S1
    G_P3S17_1 -->|否| P3S18
    P3S18 --> G_P3S18_1
    G_P3S18_1 -->|是| P2S1
    G_P3S18_1 -->|否| P3S19
    P3S19 --> G_P3S19_1
    G_P3S19_1 -->|是| P2S1
    G_P3S19_1 -->|否| P3S20
    P3S20 --> G_P3S20_1
    G_P3S20_1 -->|是| P2S1
    G_P3S20_1 -->|否| P3S21
    P3S21 --> G_P3S21_1
    G_P3S21_1 -->|是| P2S1
    G_P3S21_1 -->|否| P4S1
    P4S1 --> G_P4S1_1
    G_P4S1_1 -->|是| P4S4
    G_P4S1_1 -->|否| P4S2
    P4S2 --> P4S3
    P4S3 --> P4S4
    P4S4 --> P4S5
    P4S5 --> End
```

```mermaid
sequenceDiagram
    actor User
    participant Main as implement
    participant Sub_1 as git-conventional-commit
    participant Sub_2 as design-verify 以中間輪跑
    participant Sub_3 as design-verify 以完整跑
    Note over User,Sub_3: Phase 1: 確認執行計畫
    Main->>User: 9. Ask：提出執行計畫與還沒決定的待決問題
    User-->>Main: 回覆確認
    Note over User,Sub_3: Phase 2: 做完一段
    Main->>Sub_1: 16. Delegate：commit 這一段的勾選
    Sub_1-->>Main: 完成並交回產出
    Main->>Sub_1: 21. Delegate：commit 驗收過的主 agent 任務
    Sub_1-->>Main: 完成並交回產出
    Main->>User: 25. Ask：提出 Checkpoint 報告
    User-->>Main: 回覆確認
    Main->>Sub_1: 27. Delegate：commit 寫回決定的 plan.md
    Sub_1-->>Main: 完成並交回產出
    Note over User,Sub_3: Phase 3: 取得交付前的檢查結果
    Main->>Sub_2: 2. Delegate：取得中間輪的驗收報告
    Sub_2-->>Main: 完成並交回產出
    Main->>Sub_3: 12. Delegate：取得完整的驗收報告與回寫的設計文件
    Sub_3-->>Main: 完成並交回產出
    Note over User,Sub_3: Phase 4: 交付並交出完成報告
    Main->>User: 1. Ask：問使用者是否交付這次迭代
    User-->>Main: 回覆確認
    Main->>Sub_1: 3. Delegate：commit 交付這次迭代的變更
    Sub_1-->>Main: 完成並交回產出
    Main->>User: 5. Report：交出完成報告
```
</details>
