# 道館五:AI x BDD Workflow

[題目原文](題目.md)。作品是**羊年賀卡**(羊.tw):10 秒、免登入、為 LINE 分享設計的 2027 羊年電子賀卡,已上線。公開版原始碼在 [YongRui0402/yang-card-public](https://github.com/YongRui0402/yang-card-public)。

## 完成條件

| 題目要的 | 位置 |
|---|---|
| 第一題 AI x BDD Workflow 的完整 Skill packages 與使用順序 | [第一題](#第一題workflow);Skill 在 `.agents/skills/` |
| 第二題前後端原始碼、作品與測試的執行方式 | [第二題](#第二題羊年賀卡) |
| 第二題的業務 Gherkin、介面 Gherkin／DSL、對應任務與實際測試結果 | [第二題](#第二題羊年賀卡)的對照表 |
| 第三題新增或改寫的 Skill、改寫部位與實際使用結果 | [第三題客製化說明](第三題-客製化說明.md)〈改了什麼〉〈用在作品上〉 |
| 第三題客製化說明 | [第三題客製化說明](第三題-客製化說明.md) |
| 一分鐘介紹影片 | 另行提供 |

## 第一題:Workflow

```text
specify → clarify-over-specs → spec-by-example → technical-research → system-analysis → dsl-refine → gherkin-and-dsl → tasks → analyze → implement
                                    └ clarify                            ├ ui-plan                                                              ├ bdd(Red/Green/Refactor)
                                                                         ├ data-plan                                                            └ design-verify
                                                                         ├ api-plan
                                                                         ├ deploy-plan
                                                                         └ design-plan(業務邏輯複雜的端點)
```

| 階段 | Skill | 交出什麼 |
|---|---|---|
| 規格 | [specify](../../.agents/skills/specify/SKILL.md)、[clarify-over-specs](../../.agents/skills/clarify-over-specs/SKILL.md) | `spec.md`:使用者故事、FR、NFR、SC,以及對既有行為的變更(CH) |
| 業務 Gherkin | [spec-by-example](../../.agents/skills/spec-by-example/SKILL.md) | 不分前後端的總驗收(少數幾條 Journey),PM 看得懂、可以 Demo |
| 技術與介面 | [technical-research](../../.agents/skills/technical-research/SKILL.md)、[system-analysis](../../.agents/skills/system-analysis/SKILL.md) 與五支 `*-plan` | `research.md`、`plan.md`、原型、契約、DBML、部署檔、端點設計文件 |
| 介面 Gherkin／DSL | [dsl-refine](../../.agents/skills/dsl-refine/SKILL.md)、[gherkin-and-dsl](../../.agents/skills/gherkin-and-dsl/SKILL.md) | 各端點的 Feature File 與 `dsl.md`、需求覆蓋表、評審報告 |
| 任務 | [tasks](../../.agents/skills/tasks/SKILL.md)、[analyze](../../.agents/skills/analyze/SKILL.md) | 每個 Feature File 一個 phase,固定 🔴 Red、🟢 Green、🔵 Refactor;跨檔一致性檢查 |
| 實作 | [implement](../../.agents/skills/implement/SKILL.md) → [bdd](../../.agents/skills/bdd/SKILL.md)、[design-verify](../../.agents/skills/design-verify/SKILL.md) | 每個 Scenario 的紅燈、綠燈證據,Acceptance Gate,架構驗收 |

規格與測試分成兩區:`specs/plans/<NNN>/` 是這一次迭代的規劃,`specs/truth/` 是系統現況(契約、資料、各端點的 Feature File 與 dsl.md)。每個改 Truth 的 Skill 都把改動登記進那次 Plan 的 `truth-changes.md`,下一次迭代從 Truth 的現況接著改。

## 第二題:羊年賀卡

- **技術**:FastAPI、SQLite、Jinja2 頁面與原生 JS;部署在 Fly.io,只透過 Cloudflare Tunnel 對外。
- **防釣魚**:擋網址、網域、LINE ID、電話,另有速率限制、Turnstile 人機驗證、非官方提示與站長下架。
- **迭代 001**:3 個使用者故事(做卡並傳給對方打開、一鍵回一張、站長下架惡意卡)。

| 證據 | 位置(公開版,固定在 `fad8d38`) |
|---|---|
| 規格 | [spec.md](https://github.com/YongRui0402/yang-card-public/blob/fad8d38/specs/plans/001-greeting-card/spec.md) |
| 業務 Gherkin(總驗收,5 條旅程) | [features/acceptance/](https://github.com/YongRui0402/yang-card-public/tree/fad8d38/specs/plans/001-greeting-card/features/acceptance) |
| 介面 Gherkin 與 DSL | [後端](https://github.com/YongRui0402/yang-card-public/tree/fad8d38/specs/truth/features/backend)(建卡、卡片預覽、瀏覽數、下架)、[前端](https://github.com/YongRui0402/yang-card-public/tree/fad8d38/specs/truth/features/frontend)(做卡、回一張、看卡),各自有 `dsl.md` |
| 需求覆蓋與評審 | [需求覆蓋.md](https://github.com/YongRui0402/yang-card-public/blob/fad8d38/specs/plans/001-greeting-card/features/需求覆蓋.md)、[gherkin-and-dsl 評審](https://github.com/YongRui0402/yang-card-public/blob/fad8d38/specs/plans/001-greeting-card/features/gherkin-and-dsl-評審-補展開.md) |
| 對應任務 | [tasks.md](https://github.com/YongRui0402/yang-card-public/blob/fad8d38/specs/plans/001-greeting-card/tasks.md)(每個 Feature File 一個 phase)、[analysis.md](https://github.com/YongRui0402/yang-card-public/blob/fad8d38/specs/plans/001-greeting-card/analysis.md) |
| 實際測試結果 | [docs/第三題證據/](https://github.com/YongRui0402/yang-card-public/tree/fad8d38/docs/第三題證據):後端 78、前端 73、總驗收 5 個 Scenario 全綠,另有兩層紅燈與 7 組對照組 |

### 執行方式

後端 BDD 用的 SpecFormula 是私有套件,公開版的讀者裝不到。以下指令不裝這一組,可以跑前端 BDD 與總驗收;後端 BDD 的執行紀錄在上表「實際測試結果」。

```bash
git clone https://github.com/YongRui0402/yang-card-public.git && cd yang-card-public
uv sync --no-group backend-bdd                      # Python 3.12
uv run --no-group backend-bdd playwright install chromium

# 前端 BDD(Behave + Playwright,自己起一個測試用的 uvicorn)
uv run --no-group backend-bdd python -m behave -r tests.frontend.runner:FrontendRunner --tags="not @人工" specs/truth/features/frontend
# 總驗收(跨端點的業務 Gherkin)
uv run --no-group backend-bdd python -m behave -r tests.acceptance.runner:AcceptanceRunner --tags="not @人工" specs/plans/001-greeting-card/features/acceptance
```

`@人工` 的案例要人判斷(例如手機上看排版),不在自動化範圍。部署方式在 `fly.toml`、`deploy/` 與 `.github/workflows/deploy.yml`:部署前先跑前端 BDD,密鑰以 `fly secrets` 注入,不在 repo 裡。

## 第三題:改進

001 交付後,回頭拿 spec.md 逐條對照,找到五個缺口。最大的一個是:spec.md 寫明的 FR 有 4 條沒有任何測試(必填、字數上限、列出模板、找不到這張卡)。原因是 spec-by-example 和 dsl-refine 都把邊界推給對方。

- **改了什麼**:改寫 dsl-refine(主要)、gherkin-and-dsl、spec-by-example、system-analysis。展開時要對照 spec.md 逐條 FR,交出一張每條 FR 一列的需求覆蓋表;空值與空白固定用 `〔空〕〔半形空白〕〔全形空白〕〔Tab〕` 四個記號。
- **實際結果**:補展開 001 後,沒有測試的 FR 從 5 條降到 0 條;Scenario 從 56 個變成 151 個。新規則抓到一個產品漏洞(「中獎請撥 2345 6789」沒被擋下),修好後已上線。

完整的問題、改寫部位、理由、測試選擇、強項與 8 項未解決的弱項,以及如何減少人的認知負擔,寫在[第三題客製化說明](第三題-客製化說明.md)。
