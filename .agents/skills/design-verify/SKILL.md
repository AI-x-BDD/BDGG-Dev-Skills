---
name: design-verify
description: implement 的 Feature File phase 都做完、問交付之前,要檢查程式有沒有照端點的設計文件做、有沒有過度設計,或帶著對上一份驗收報告的決定要回寫設計文件時,用這支 Skill 從產品碼與 Feature File 實際量出模式對照表後兩欄,抓出只有一種實作的介面、設計有而沒建與建了而設計沒有的類別、委派殼與舊 import、反向依賴,在用完即丟的 worktree 對每個宣稱可擴充的變化點加一個新變體並數出改到的既有檔,完整跑時把偏離與量測結果回寫 `specs/truth/design/<端點>.md`、登記進 truth-changes.md,交出每項附證據與去處的驗收報告,不改產品碼;使用者提到架構驗收、設計驗收、過度設計、有沒有照設計做、模式對照表、加新種類測試、依賴方向、design-verify 時使用。(未驗證)
---

# SOP

## Phase 1: 確認驗收的依據
1. Read **驗收的依據**:呼叫方指定的跑法(中間輪、完整或回寫決定)、Plan 資料夾、端點與它的設計文件、契約檔、tasks.md〈端點〉表這個端點的回歸指令與產品碼根目錄、implement 完成報告的〈與設計文件的偏離〉,跑法是回寫決定時還有上一份完整跑的驗收報告與使用者對〈交你判斷〉每一項的決定;若呼叫方都給了 → 跳至 Phase 1 Step 3。
2. Ask 問使用者**要驗收的 Plan、端點與跑法**。
3. Delegate 依 `rules/腳本執行-規範.md` 執行 `uv run scripts/constitution_rules.py --constitution <專案根目錄>/constitution --artifact design-verify/verify` **取得套用到架構驗收的憲法條文**;若跑法是回寫決定 → 跳至 Phase 6 Step 1。
4. Delegate 執行 `uv run scripts/check_design.py --design <設計文件的路徑> --spec <spec.md 的路徑> --contract <契約檔的路徑>` **取得設計文件的結構檢查結果**;若有不過 → 跳至 Phase 6 Step 6。
5. Delegate 執行 `uv run scripts/run_scenarios.py --repo <專案根目錄> --cmd "<這個端點的回歸指令,加上輸出 junit 的參數>" --junit <junit 輸出的位置>` **取得基準的回歸結果**:輸出存到 session 暫存區的 `baseline.json`;若不是全綠 → 跳至 Phase 6 Step 6。

## Phase 2: 比對設計與產品碼
1. Delegate 執行 `uv run scripts/scan_code.py --design <設計文件的路徑> --repo <專案根目錄> --src <產品碼根目錄>` **取得產品碼的類別與 import**:輸出存到 session 暫存區的 `scan.json`;若有不支援的副檔名 → 跳至 Phase 6 Step 6。
2. Delegate 執行 `uv run scripts/compare_design.py --design <設計文件的路徑> --scan <session 暫存區的 scan.json>` **取得設計與程式的差異**:含依賴方向、循環依賴與指向委派殼的 import:輸出存到 session 暫存區的 `compare.json`。

## Phase 3: 加新種類測試
1. Delegate 執行 `uv run scripts/list_extension_points.py --design <設計文件的路徑>` **取得宣稱可擴充的列與不適用的列**。
2. Think 依 `rules/擴充-規範.md` **替每個可擴充的列找出註冊點**,以及它在 §5.3 對應的模擬需求變化;若沒有可擴充的列 → 跳至 Phase 4 Step 1。
3. Write 在用完即丟的 worktree **替一個可擴充的列加一個新變體**。
4. Delegate 執行 `uv run scripts/variant_diff.py --worktree <這個 worktree> --base <開 worktree 時的 commit> --design <設計文件的路徑> --allowed <註冊點> --expected-modules <§5.3 寫的模組>` **取得改到的既有檔與實際動到的模組**。
5. Delegate 執行 `uv run scripts/run_scenarios.py --repo <這個 worktree> --cmd "<回歸指令>" --junit <junit 輸出的位置> --baseline <session 暫存區的 baseline.json>` **取得加了新變體之後的回歸結果**。
6. Write **移除這個 worktree**,確認專案根目錄的產品碼沒有任何差異;若還有沒做的可擴充列 → 跳至 Phase 3 Step 3。

## Phase 4: 量出模式對照表的後兩欄
1. Think 依 `rules/突變-規範.md` **列出要突變的具體角色**;若跑法是中間輪 → 跳至 Phase 5 Step 1。
2. Write 在用完即丟的 worktree 還原上一個突變後**讓下一個具體角色失效**。
3. Delegate 執行 `uv run scripts/run_scenarios.py --repo <這個 worktree> --cmd "<回歸指令>" --junit <junit 輸出的位置> --baseline <session 暫存區的 baseline.json>` **取得這個具體角色被哪些 Scenario 用到**;若還有沒突變的具體角色 → 跳至 Phase 4 Step 2。
4. Write **移除這個 worktree**,確認專案根目錄的產品碼沒有任何差異。

## Phase 5: 判定每一項發現
1. Think 依 `rules/判定-規範.md` **判定每一項發現的去處**:先用 grep 確認設計有而程式沒有的候選,再分派到交修正輪、回寫設計文件、交使用者判斷或新變化點;若跑法是中間輪 → 跳至 Phase 6 Step 6。

## Phase 6: 回寫設計文件並交出驗收報告
1. Write 依 `rules/回寫-規範.md` **把量測結果寫回設計文件**:完整跑寫後兩欄與程式有而設計沒有的類別,回寫決定只寫使用者決定要寫的項目,不重跑量測。
2. Write 依 `rules/變更清單-共通.md` 在 Plan 的 truth-changes.md **登記每一項回寫**。
3. Delegate 執行 `uv run scripts/check_design.py --design <設計文件的路徑> --spec <spec.md 的路徑> --contract <契約檔的路徑> --verified` **取得回寫後的結構檢查結果**;若有不過 → 跳至 Phase 6 Step 1。
4. Delegate 執行 `uv run scripts/check_truth_changes.py --plan <Plan 資料夾的路徑> --repo <專案根目錄>` **取得變更清單的核對結果**:登記者不是 design-verify 的列不過時照貼進報告,不處理;若登記者是 design-verify 的列有不過 → 跳至 Phase 6 Step 2。
5. Think **逐條對照憲法的條文**:每條條文寫出套用在驗收報告或回寫的哪裡,或不適用的原因。
6. Report 依骨架 `templates/驗收報告.md` 與範例 `templates/驗收報告.example.md` **交出驗收報告**:中止時寫出停在哪一步與原因。

<details open>
<summary>🗺️ 流程視覺圖 (點擊展開/收合)</summary>

```mermaid
flowchart TD
    subgraph P1["Phase 1: 確認驗收的依據"]
        P1S1["1. Read：驗收的依據"]
        G_P1S1_1{"呼叫方都給了？"}
        P1S2["2. Ask：要驗收的 Plan、端點與跑法"]
        P1S3["3. Delegate：取得套用<br/>到架構驗收的憲法條文"]
        G_P1S3_1{"跑法是回寫決定？"}
        P1S4["4. Delegate：取得設<br/>計文件的結構檢查結果"]
        G_P1S4_1{"有不過？"}
        P1S5["5. Delegate：取得基準的回歸結果"]
        G_P1S5_1{"不是全綠？"}
    end
    subgraph P2["Phase 2: 比對設計與產品碼"]
        P2S1["1. Delegate：取得產<br/>品碼的類別與 import"]
        G_P2S1_1{"有不支援的副檔名？"}
        P2S2["2. Delegate：取得設計與程式的差異"]
    end
    subgraph P3["Phase 3: 加新種類測試"]
        P3S1["1. Delegate：取得宣稱<br/>可擴充的列與不適用的列"]
        P3S2["2. Think：替每個可擴充的列找出註冊點"]
        G_P3S2_1{"沒有可擴充的列？"}
        P3S3["3. Write：替一個可擴<br/>充的列加一個新變體"]
        P3S4["4. Delegate：取得改到的<br/>既有檔與實際動到的模組"]
        P3S5["5. Delegate：取得加了<br/>新變體之後的回歸結果"]
        P3S6["6. Write：移除這個 worktree"]
        G_P3S6_1{"還有沒做的可擴充列？"}
    end
    subgraph P4["Phase 4: 量出模式對照表的後兩欄"]
        P4S1["1. Think：列出要突變的具體角色"]
        G_P4S1_1{"跑法是中間輪？"}
        P4S2["2. Write：讓下一個具體角色失效"]
        P4S3["3. Delegate：取得這個具體<br/>角色被哪些 Scenario 用到"]
        G_P4S3_1{"還有沒突變的具體角色？"}
        P4S4["4. Write：移除這個 worktree"]
    end
    subgraph P5["Phase 5: 判定每一項發現"]
        P5S1["1. Think：判定每一項發現的去處"]
        G_P5S1_1{"跑法是中間輪？"}
    end
    subgraph P6["Phase 6: 回寫設計文件並交出驗收報告"]
        P6S1["1. Write：把量測結果寫回設計文件"]
        P6S2["2. Write：登記每一項回寫"]
        P6S3["3. Delegate：取得回<br/>寫後的結構檢查結果"]
        G_P6S3_1{"有不過？"}
        P6S4["4. Delegate：取得變更清單的核對結果"]
        G_P6S4_1{"登記者是 design-verify<br/>的列有不過？"}
        P6S5["5. Think：逐條對照憲法的條文"]
        P6S6["6. Report：交出驗收報告"]
    end
    End["結束"]
    P1S1 --> G_P1S1_1
    G_P1S1_1 -->|是| P1S3
    G_P1S1_1 -->|否| P1S2
    P1S2 --> P1S3
    P1S3 --> G_P1S3_1
    G_P1S3_1 -->|是| P6S1
    G_P1S3_1 -->|否| P1S4
    P1S4 --> G_P1S4_1
    G_P1S4_1 -->|是| P6S6
    G_P1S4_1 -->|否| P1S5
    P1S5 --> G_P1S5_1
    G_P1S5_1 -->|是| P6S6
    G_P1S5_1 -->|否| P2S1
    P2S1 --> G_P2S1_1
    G_P2S1_1 -->|是| P6S6
    G_P2S1_1 -->|否| P2S2
    P2S2 --> P3S1
    P3S1 --> P3S2
    P3S2 --> G_P3S2_1
    G_P3S2_1 -->|是| P4S1
    G_P3S2_1 -->|否| P3S3
    P3S3 --> P3S4
    P3S4 --> P3S5
    P3S5 --> P3S6
    P3S6 --> G_P3S6_1
    G_P3S6_1 -->|是| P3S3
    G_P3S6_1 -->|否| P4S1
    P4S1 --> G_P4S1_1
    G_P4S1_1 -->|是| P5S1
    G_P4S1_1 -->|否| P4S2
    P4S2 --> P4S3
    P4S3 --> G_P4S3_1
    G_P4S3_1 -->|是| P4S2
    G_P4S3_1 -->|否| P4S4
    P4S4 --> P5S1
    P5S1 --> G_P5S1_1
    G_P5S1_1 -->|是| P6S6
    G_P5S1_1 -->|否| P6S1
    P6S1 --> P6S2
    P6S2 --> P6S3
    P6S3 --> G_P6S3_1
    G_P6S3_1 -->|是| P6S1
    G_P6S3_1 -->|否| P6S4
    P6S4 --> G_P6S4_1
    G_P6S4_1 -->|是| P6S2
    G_P6S4_1 -->|否| P6S5
    P6S5 --> P6S6
    P6S6 --> End
```
</details>
