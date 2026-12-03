---
name: analyze
description: /tasks 交出 tasks.md 之後、開始實作之前,要交叉檢查這次 Plan 的各產出物與它改到的 Truth 彼此是否一致時,用這支 Skill 先跑前置檢查(含 Truth 變更清單與 git、CH 的核對),再讀規格、技術研究、系統分析、原型、設計文件、tasks.md、變更清單列到的 Truth 檔與憲法,找出跨檔的矛盾、遺漏、無法實作、無法追溯、變更不符與疊加敘述(含設計文件與契約、需求、Feature File、tasks.md 是否對得上),標出嚴重度與要回哪一支 Skill 修,追加到 analysis.md 並判定能不能進 /implement;使用者提到 analyze、分析、交叉檢查、一致性檢查、實作前檢查、cross-artifact、speckit analyze 時使用。(未驗證)
---

# SOP

## Phase 1: 取得前置檢查結果
1. Read **要分析的 Plan**:使用者沒有指定時,用 `specs/plans/` 底下狀態不是「已交付」、編號最大的那一個。
2. Delegate 依 `rules/腳本執行-規範.md` 執行 `uv run scripts/preflight.py --plan <Plan 資料夾的路徑> --repo <專案根目錄>` **取得前置檢查的結果**(Truth 變更清單與 git、CH 的核對,spec.md、總驗收、plan.md、tasks.md 的結構檢查,以及清單列到設計文件時,設計文件的結構、入口操作與需求出處、這次登記的流程與模組有沒有 📎 引用、增刪改有沒有逐項登記);若有不過 → 跳至 Phase 3 Step 3。

## Phase 2: 列出跨檔問題
1. Read **全部產出物與憲法**:Plan 的 spec.md(含 CH)、research.md、plan.md、truth-changes.md、plan.md Documentation 樹列在 Plan 底下的原型與其他檔、`features/acceptance/` 的 Feature Files 與 dsl.md、tasks.md(舊流程留下 testplan.md 時一併讀);Truth 只讀 truth-changes.md 列到的檔,以及判斷一致性必須對照的鄰近內容(同一個檔沒改的部分、描述同一個行為的其他 Feature File、同一個端點的 dsl.md 與契約);`<專案根目錄>/constitution/` 底下的條文,以及既有的 analysis.md;清單列到設計文件時,再讀那個端點全部的 Feature File。
2. Think 依 `rules/問題-規範.md` **列出跨檔問題、要轉交的模糊與修正順序**:上一輪的問題逐一重判狀態,新問題寫出類別、嚴重度、位置與回哪一步。

## Phase 3: 交出 analysis.md
1. Write 依骨架 `templates/analysis.md` 與範例 `templates/analysis.example.md` 在 Plan 資料夾**追加這一輪並更新判定**:沒有 analysis.md 時建立,其他產出物(含 Truth)一律不改。
2. Delegate 執行 `uv run scripts/check_analysis.py --analysis <analysis.md 的路徑>` **取得 analysis.md 的檢查結果**;若有不過 → 跳至 Phase 3 Step 1。
3. Report **交出判定與下一步**:analysis.md 的路徑、這一輪的問題數、能不能進 `/implement`、要先回哪一支 Skill;前置檢查沒過時,改交出沒過的檢查與要退回的步驟(變更清單沒過時回登記那一列的 Skill,CH 還沒落實回 `/dsl-refine`,要改的既有行為沒有 CH 回 `/specify`,設計文件的結構、入口操作、需求出處或逐項登記沒過回 `/design-plan`,📎 指不到或這次登記的流程、模組沒有被引用回 `/tasks`);`check_analysis.py` 的 `trend` 判定不收斂時,下一步改成停下交給使用者決定,附上最近幾輪的新問題,不派回任何一支 Skill。

<details open>
<summary>🗺️ 流程視覺圖 (點擊展開/收合)</summary>

```mermaid
flowchart TD
    subgraph P1["Phase 1: 取得前置檢查結果"]
        P1S1["1. Read：要分析的 Plan"]
        P1S2["2. Delegate：取得前置檢查的結果"]
        G_P1S2_1{"有不過？"}
    end
    subgraph P2["Phase 2: 列出跨檔問題"]
        P2S1["1. Read：全部產出物與憲法"]
        P2S2["2. Think：列出跨檔問題、<br/>要轉交的模糊與修正順序"]
    end
    subgraph P3["Phase 3: 交出 analysis.md"]
        P3S1["1. Write：追加這一輪並更新判定"]
        P3S2["2. Delegate：取得<br/>analysis.md 的檢查結果"]
        G_P3S2_1{"有不過？"}
        P3S3["3. Report：交出判定與下一步"]
    end
    End["結束"]
    P1S1 --> P1S2
    P1S2 --> G_P1S2_1
    G_P1S2_1 -->|是| P3S3
    G_P1S2_1 -->|否| P2S1
    P2S1 --> P2S2
    P2S2 --> P3S1
    P3S1 --> P3S2
    P3S2 --> G_P3S2_1
    G_P3S2_1 -->|是| P3S1
    G_P3S2_1 -->|否| P3S3
    P3S3 --> End
```
</details>
