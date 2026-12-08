---
name: api-plan
description: 要分析後端對外的 API(REST、WebSocket 訊息協定,或從 API 角度看第三方服務的介面)、手上已經有功能規格或 plan.md 指派了這一步時,用這支 Skill 從需求與這個介面既有的契約盤點操作與事件,就地修改 `specs/truth/contracts/` 底下的 OpenAPI 與 AsyncAPI 規格檔、登記進 Plan 的 truth-changes.md,交出通過驗證、可以直接交付的規格檔;使用者提到 API 設計、API 規劃、API contract、OpenAPI、Swagger、AsyncAPI、WebSocket 協定、訊息協定、REST API、endpoint 時使用。(未驗證)
---

# SOP

## Phase 1: 盤點操作
1. Read **這次要分析的介面**:plan.md 的端點盤點與波段表裡指派給這次的那一步;若 plan.md 指派了這一步 → 跳至 Phase 1 Step 3。
2. Ask 問使用者**這次要分析的端點、介面與需求出處**。
3. Read **分析的依據**:spec.md(含「對既有行為的變更」的 CH)、research.md、`specs/truth/techstack.md`、Plan 的 truth-changes.md,以及這一步的理由欄點名的前幾步產出。
4. Read **這個介面既有的契約檔**:plan.md 的 Documentation 樹在 `specs/truth/contracts/` 底下替這一步列的路徑(沒有 plan.md 時是 `specs/truth/contracts/openapi.yaml` 與 `specs/truth/contracts/asyncapi.yaml`);檔案不存在就是新介面。
5. Delegate 依 `rules/腳本執行-規範.md` 執行 `uv run scripts/constitution_rules.py --constitution <專案根目錄>/constitution --artifact api-plan/openapi --artifact api-plan/asyncapi` **取得套用到規格檔的憲法條文**。
6. Think 依 `rules/既有契約-規範.md` **盤點這個介面的操作與事件**:每個需求出處都要對到至少一個操作或事件;逐條 CH 看它牽連到哪些既有的操作、訊息、schema 與錯誤碼,既有的元素要不要因為這次的需求擴充。

## Phase 2: 寫出規格檔
1. Think 依 `rules/契約-規範.md` **定下每個操作的細節**:請求、回應、錯誤與推送對象。
2. Think 依 `rules/變更清單-共通.md` **列出要查影響範圍的元素**:這次不相容的 MODIFY 與 DELETE 的每個操作、訊息與 schema。
3. Delegate 執行 `uv run scripts/find_truth_impact.py --plan <這次 Plan 資料夾的路徑> --repo <專案根目錄> --element "<Truth 檔>|<元素>|<動作>"` **取得每項變更的影響表**:每個元素一個 `--element`,命中不擋,影響表附在 Report;若這個介面沒有 request/response 的操作 → 跳至 Phase 2 Step 5。
4. Write 依骨架 `templates/openapi.yaml` 與範例 `templates/openapi.example.yaml` 在 plan.md 的 Documentation 樹替這一步列的 `.openapi.yaml` 路徑(沒有 plan.md 時是 `specs/truth/contracts/openapi.yaml`)**寫出 OpenAPI 檔**:已經有這份檔時就地修改,只留現況;若這個介面沒有推送的操作 → 跳至 Phase 2 Step 6。
5. Write 依骨架 `templates/asyncapi.yaml` 與範例 `templates/asyncapi.example.yaml` 在 plan.md 的 Documentation 樹替這一步列的 `.asyncapi.yaml` 路徑(沒有 plan.md 時是 `specs/truth/contracts/asyncapi.yaml`)**寫出 AsyncAPI 檔**:已經有這份檔時就地修改,只留現況。
6. Write 依 `rules/變更清單-規範.md` 在 Plan 的 truth-changes.md **登記這次對契約的每一項變更**。
7. Delegate 執行 `uv run scripts/check_api.py --openapi <openapi.yaml 的路徑> --asyncapi <asyncapi.yaml 的路徑> --plan <plan.md 的路徑> --spec <spec.md 的路徑> --step <S 編號> --waive <waive 的每一項>` **取得規格檔的驗證結果**:沒寫的那一份省略它的參數,waive 是空的就不給 `--waive`,這次 Plan 的前綴由 `--spec` 所在資料夾名稱的前三碼取得;若有不過 → 跳至 Phase 2 Step 1。
8. Delegate 執行 `uv run scripts/check_truth_changes.py --plan <這次 Plan 資料夾的路徑> --repo <專案根目錄>` **取得變更清單的核對結果**;若有不過 → 跳至 Phase 2 Step 1。
9. Think **逐條對照憲法的條文**:只對照這次新增與修改的元素,既有的違反列成清單;若有不過 → 跳至 Phase 2 Step 1。
10. Report **交出規格檔與待決問題**,附上憲法的對照結果、既有違反清單與登記的變更:拿不準、要使用者決定的事不在中途詢問,一起列在這裡;沒有 CH 而沒做的刪除與不相容修改,寫明各自擋住哪一項變更;影響範圍的命中附影響表。

<details open>
<summary>🗺️ 流程視覺圖 (點擊展開/收合)</summary>

```mermaid
flowchart TD
    subgraph P1["Phase 1: 盤點操作"]
        P1S1["1. Read：這次要分析的介面"]
        G_P1S1_1{"plan.md 指派了這一步？"}
        P1S2["2. Ask：這次要分析的<br/>端點、介面與需求出處"]
        P1S3["3. Read：分析的依據"]
        P1S4["4. Read：這個介面既有的契約檔"]
        P1S5["5. Delegate：取得套<br/>用到規格檔的憲法條文"]
        P1S6["6. Think：盤點這個介面的操作與事件"]
    end
    subgraph P2["Phase 2: 寫出規格檔"]
        P2S1["1. Think：定下每個操作的細節"]
        P2S2["2. Think：列出要查影響範圍的元素"]
        P2S3["3. Delegate：取得每項變更的影響表"]
        G_P2S3_1{"這個介面沒有<br/>request/response<br/>的操作？"}
        P2S4["4. Write：寫出 OpenAPI 檔"]
        G_P2S4_1{"這個介面沒有推送的操作？"}
        P2S5["5. Write：寫出 AsyncAPI 檔"]
        P2S6["6. Write：登記這次對契約的每一項變更"]
        P2S7["7. Delegate：取得規格檔的驗證結果"]
        G_P2S7_1{"有不過？"}
        P2S8["8. Delegate：取得變更清單的核對結果"]
        G_P2S8_1{"有不過？"}
        P2S9["9. Think：逐條對照憲法的條文"]
        G_P2S9_1{"有不過？"}
        P2S10["10. Report：交出規格檔與待決問題"]
    end
    End["結束"]
    P1S1 --> G_P1S1_1
    G_P1S1_1 -->|是| P1S3
    G_P1S1_1 -->|否| P1S2
    P1S2 --> P1S3
    P1S3 --> P1S4
    P1S4 --> P1S5
    P1S5 --> P1S6
    P1S6 --> P2S1
    P2S1 --> P2S2
    P2S2 --> P2S3
    P2S3 --> G_P2S3_1
    G_P2S3_1 -->|是| P2S5
    G_P2S3_1 -->|否| P2S4
    P2S4 --> G_P2S4_1
    G_P2S4_1 -->|是| P2S6
    G_P2S4_1 -->|否| P2S5
    P2S5 --> P2S6
    P2S6 --> P2S7
    P2S7 --> G_P2S7_1
    G_P2S7_1 -->|是| P2S1
    G_P2S7_1 -->|否| P2S8
    P2S8 --> G_P2S8_1
    G_P2S8_1 -->|是| P2S1
    G_P2S8_1 -->|否| P2S9
    P2S9 --> G_P2S9_1
    G_P2S9_1 -->|是| P2S1
    G_P2S9_1 -->|否| P2S10
    P2S10 --> End
```
</details>
