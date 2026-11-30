---
name: specify
description: 要把一段功能描述寫成功能規格、開始做一個新功能之前,用這支 Skill 開出新的 Plan Package 與分支,釐清需求並對照 Truth 列出要修改或刪除的既有行為,切出使用者故事並把 FR 與 NFR 歸到故事底下,交出通過結構檢查的 spec.md;使用者提到 specify、speckit、spec-kit、寫規格、功能規格、需求規格、spec.md、user story、使用者故事、新的迭代、開 plan 時使用。(未驗證)
---

# SOP

## Phase 1: 開出 Plan Package
1. Read **功能描述、Plan 的狀態與目前的分支**:使用者的功能描述、他指定要修改的 Plan 的 spec.md 檔頭的狀態、`git branch --show-current`(名稱是 `<NNN>-<功能簡稱>` 就是 Plan 分支),以及 `git rev-parse --path-format=absolute --git-dir --git-common-dir`(印出的兩行不同就是在 worktree 裡);若使用者指定要改的 Plan 狀態不是「已交付」 → 跳至 Phase 2 Step 1。
2. Think **決定功能簡稱**:2 到 4 個英文單字的 kebab-case;若目前在主幹 → 跳至 Phase 1 Step 4;若目前在 Plan 分支,或在 worktree 裡且 `git branch --show-current` 印得出分支名稱(detached HEAD 沒有分支可沿用,不算) → 跳至 Phase 1 Step 4。
3. Ask 問使用者**新 Plan 要沿用目前的分支或另開分支**。
4. Delegate 依 `rules/腳本執行-規範.md` 執行 `uv run scripts/create_feature.py --short-name <功能簡稱> [--reuse-branch]` **開出 Plan Package**:新編號的資料夾、分支、分支起點與空的 truth-changes.md;使用者選沿用目前的分支,或目前在 Plan 分支或有分支的 worktree 裡(不在主幹)時才加 `--reuse-branch`;detached HEAD 一律不加,讓腳本另開分支。

## Phase 2: 釐清需求
1. Delegate 執行 `uv run scripts/list_truth_rules.py --truth <specs/truth 的路徑> [--base <分支起點>]` **取得 Truth 的 Feature 與 Rule 清單**:修改進行中的 Plan 時才加 `--base`,給它 spec.md 檔頭的分支起點。
2. Think 依 `rules/既有行為-規範.md` **列出這次需求會修改或刪除的既有行為**。
3. Think 依 `rules/釐清-規範.md` **列出功能描述裡會影響範圍的不確定處**。
4. Ask **一次問 1 到 4 題不確定處**,請使用者依題號回答選項,並記下回答;若還有影響範圍的不確定處 → 跳至 Phase 2 Step 4。

## Phase 3: 寫出規格
1. Delegate 執行 `uv run scripts/constitution_rules.py --constitution <專案根目錄>/constitution --artifact specify/spec` **取得套用到 spec.md 的憲法條文**。
2. Think **切出使用者故事**:每個故事可獨立測試,並排出優先順序。
3. Think 依 `rules/需求歸屬-規範.md` **歸屬每條 FR 與 NFR**:放進所屬的使用者故事或全域需求。
4. Write 依 `rules/憲法-規範.md`、骨架 `templates/spec.template.md` 與範例 `templates/spec.template.example.md` **寫出 spec.md**。

## Phase 4: 驗收規格
1. Delegate 執行 `uv run scripts/check_spec.py --spec <spec.md 的路徑> --truth <specs/truth 的路徑>` **取得 spec.md 的結構檢查結果**;若有不過 → 跳至 Phase 3 Step 4。
2. Think **逐條對照腳本沒有判的 Rule**;若有不過 → 跳至 Phase 3 Step 3。
3. Think **逐條對照憲法的條文**;若有不過 → 跳至 Phase 3 Step 4。
4. Ask **提出規格摘要**,附上對既有行為的變更與憲法的對照結果,問使用者是否同意;若出現新的不確定處 → 跳至 Phase 2 Step 4;若使用者要修改 → 跳至 Phase 3 Step 2。
5. Report **交出 spec.md 的路徑與可選的下一步**:要先把規格裡的缺口問清楚就用 clarify-over-specs,否則接著做 technical-research。

<details open>
<summary>🗺️ 流程視覺圖 (點擊展開/收合)</summary>

```mermaid
flowchart TD
    subgraph P1["Phase 1: 開出 Plan Package"]
        P1S1["1. Read：功能描述、Plan<br/>的狀態與目前的分支"]
        G_P1S1_1{"使用者指定要改的 Plan<br/>狀態不是「已交付」？"}
        P1S2["2. Think：決定功能簡稱"]
        G_P1S2_1{"目前在主幹？"}
        G_P1S2_2{"目前在 Plan 分支,或在<br/>worktree 裡且 git branch<br/>--show-current 印得出分<br/>支名稱(detached HEAD 沒<br/>有分支可沿用,不算)？"}
        P1S3["3. Ask：新 Plan 要沿用<br/>目前的分支或另開分支"]
        P1S4["4. Delegate：開出 Plan Package"]
    end
    subgraph P2["Phase 2: 釐清需求"]
        P2S1["1. Delegate：取得 Truth<br/>的 Feature 與 Rule 清單"]
        P2S2["2. Think：列出這次需求<br/>會修改或刪除的既有行為"]
        P2S3["3. Think：列出功能描述<br/>裡會影響範圍的不確定處"]
        P2S4["4. Ask：一次問 1 到 4 題不確定處"]
        G_P2S4_1{"還有影響範圍的不確定處？"}
    end
    subgraph P3["Phase 3: 寫出規格"]
        P3S1["1. Delegate：取得套用<br/>到 spec.md 的憲法條文"]
        P3S2["2. Think：切出使用者故事"]
        P3S3["3. Think：歸屬每條 FR 與 NFR"]
        P3S4["4. Write：寫出 spec.md"]
    end
    subgraph P4["Phase 4: 驗收規格"]
        P4S1["1. Delegate：取得<br/>spec.md 的結構檢查結果"]
        G_P4S1_1{"有不過？"}
        P4S2["2. Think：逐條對照腳本沒有判的 Rule"]
        G_P4S2_1{"有不過？"}
        P4S3["3. Think：逐條對照憲法的條文"]
        G_P4S3_1{"有不過？"}
        P4S4["4. Ask：提出規格摘要"]
        G_P4S4_1{"出現新的不確定處？"}
        G_P4S4_2{"使用者要修改？"}
        P4S5["5. Report：交出 spec.md<br/>的路徑與可選的下一步"]
    end
    End["結束"]
    P1S1 --> G_P1S1_1
    G_P1S1_1 -->|是| P2S1
    G_P1S1_1 -->|否| P1S2
    P1S2 --> G_P1S2_1
    G_P1S2_1 -->|是| P1S4
    G_P1S2_1 -->|否| G_P1S2_2
    G_P1S2_2 -->|是| P1S4
    G_P1S2_2 -->|否| P1S3
    P1S3 --> P1S4
    P1S4 --> P2S1
    P2S1 --> P2S2
    P2S2 --> P2S3
    P2S3 --> P2S4
    P2S4 --> G_P2S4_1
    G_P2S4_1 -->|是| P2S4
    G_P2S4_1 -->|否| P3S1
    P3S1 --> P3S2
    P3S2 --> P3S3
    P3S3 --> P3S4
    P3S4 --> P4S1
    P4S1 --> G_P4S1_1
    G_P4S1_1 -->|是| P3S4
    G_P4S1_1 -->|否| P4S2
    P4S2 --> G_P4S2_1
    G_P4S2_1 -->|是| P3S3
    G_P4S2_1 -->|否| P4S3
    P4S3 --> G_P4S3_1
    G_P4S3_1 -->|是| P3S4
    G_P4S3_1 -->|否| P4S4
    P4S4 --> G_P4S4_1
    G_P4S4_1 -->|是| P2S4
    G_P4S4_1 -->|否| G_P4S4_2
    G_P4S4_2 -->|是| P3S2
    G_P4S4_2 -->|否| P4S5
    P4S5 --> End
```
</details>
