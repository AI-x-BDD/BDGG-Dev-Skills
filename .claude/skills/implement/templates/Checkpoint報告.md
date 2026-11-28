# Checkpoint:{{停下的原因:「Phase 序號 phase 標題 的 Checkpoint」或「E<端點序號> 段 <第幾段> 交回:新登記的待決問題、停下的任務、未驗證的項目,或抽查不一致整段不收」}}

## 上次停下之後做完的 phase

| Phase | 任務 | commit | 完成條件 |
|---|---|---|---|
| {{phase 序號}} {{phase 標題}} | {{這個 phase 勾成 [X] 的任務數}} / {{扣掉 ⏸ 延後任務的任務數}},延後 {{check_phase.py 的 paused_tasks 數,沒有寫 0}} | `{{commit SHA 前 7 碼}}` {{commit 訊息的第一行}}(Refs: {{這個 commit 的任務編號,用、分隔}}) | {{Feature File phase 寫「Runner 通過數 / 預期數;此刻應綠範圍每一條的計數」;有 Checkpoint 的寫「見下一節」;沒做完寫停在哪裡}} |

停下的任務:{{停下的任務編號與原因,沒有寫「無」}}

## Checkpoint 指令

| 指令 | 結果 |
|---|---|
| {{Checkpoint 要的指令,用反引號包住;這次是一段交回時停下、沒有 Checkpoint 時寫「(這次沒有 Checkpoint)」}} | {{exit code 與 runner 印出的計數;沒有 Checkpoint 時寫「—」}} |

## 點名沒改到的檔

- {{check_evidence.py 的 untouched_changed_earlier 與 untouched_control_only 一個檔一行,寫成「`檔` ← 點名它的任務編號 點名;先前改過的寫「Phase 序號(任務編號)已改過」,對照組寫「Phase 序號 是對照組,🔴🟢 commit 只有證據」」;untouched_red_files 不列這裡,已登記成待決問題;都沒有時寫「無」}}

## 沒點名而改到的測試支援檔

- {{check_evidence.py 的 unnamed_test_files 一個檔一行,寫成「`檔` ← Phase 序號:原因(照 subagent 回報〈該改但不在範圍內的檔〉)」;都沒有時寫「無」}}

## 長指令警告

- {{check_evidence.py 每個 phase 的 warnings 照貼,一筆一行,寫成「Phase 序號 seq <seq>:<seconds> 秒,`<command>`,<reason>」;都沒有時寫「無」}}

## 這次改到的 Truth

- 變更清單:{{truth-changes.md 列到的 Truth 檔數}} 個檔、{{列數}} 列,ADD {{列數}}、MODIFY {{列數}}、DELETE {{列數}}(`check_features.py` 的 `truth_changes`);實作沒有改 `specs/truth/`:{{這次驗收過的 phase 改到的檔裡有沒有 specs/truth/ 底下的,沒有寫「是」,有就列出檔與處理方式}}

## 未驗證

- {{未驗證的項目}}:{{驗不了的原因}};怎麼驗:{{使用者要做的操作步驟與預期看到的結果}}

## 這次登記的待決問題

- {{一題一行,寫成「Q 編號(受影響的任務編號):問題:可選的做法」;沒有寫「無」}}

## 要你回答

1. 未驗證的項目照上面的步驟確認過了沒有
2. {{每一題待決問題怎麼決定;沒有題目時寫「沒有要決定的待決問題」}}
3. 可不可以往下做:{{接下來要做的段或主 agent 的 phase;範圍已經做完時寫「範圍已做完,交出完成報告」}}
