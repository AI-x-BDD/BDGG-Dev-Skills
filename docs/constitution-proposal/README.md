# 提案:以產出物為中心的模組化憲法

> 狀態:**提案範例(未實作、未驗證)**。本資料夾只示範檔案長什麼樣子;
> 文中提到的 `constitution` skill 還不存在。

## 澄清結果(2026-10-19)

| 題號 | 問題 | 回答 |
|---|---|---|
| Q1 | 憲法可以翻掉 Skill 內建的規範嗎? | 可以取代,但要點名是哪一條;主要是限制產出物 |
| Q2 | 憲法的檔案依什麼切開? | 依 Skill 分資料夾,資料夾內依產出物分檔 |
| Q3 | 憲法條文怎麼被檢查? | 條文可以附機器斷言,有就跑,沒有就由 AI 對照 |
| Q4 | 要不要分全域與專案兩層? | 只有專案層,從範本初始化 |
| Q5 | 跨多種產出物的約束放哪裡? | 放 `_shared/`,檔頭宣告 `applies_to` |

2026-10-20 改版:憲法是最高優先權,可以點名取代 Skill 的規範(流程契約與機密除外,見〈取代〉);Q3 的機器斷言仍留到之後。

## 和 Spec-Kit 的差別

| | Spec-Kit | 本提案 |
|---|---|---|
| 約束對象 | 原則(程式碼品質、效能…) | 一個產出物,例如 `api-plan/openapi` |
| 檔案 | 一個 `constitution.md` | 每個產出物一個檔,加上 `_shared/` |
| 什麼時候檢查 | `plan` 填一張 Constitution Check 表 | 每支 Skill 寫完自己的產出物就逐條對照 |
| 和 Skill 規範的關係 | 憲法優先,但看不出翻掉了哪條 | 憲法優先;翻掉 Skill 的 Rule 時以 `- 取代:` 點名,檢查腳本讓位 |
| 版本 | semver 加 Sync Impact Report | 用 git 歷史 |

## 檔案結構

```
<專案>/constitution/
├── _shared/時間格式.md          ← 跨產出物:檔頭 applies_to 宣告管誰
├── api-plan/openapi.md
├── data-plan/schema.md
└── specify/spec.md
```

- **路徑就是約束對象**:`<skill>/<產出物>.md`
- **合法的路徑由每支 Skill 自己宣告**(2026-11-28 改版;原本是從 `templates/` 的檔名推,寫不出沒有樣板的產出物):
  每支 Skill 的根目錄放一份 `constitution-artifacts.json`,`artifacts` 列出它擁有的產出物,`locked` 列出不可取代的範圍;
  `check_constitution.py` 掃同層所有 Skill 的宣告,新增 Skill 不用改腳本

  | Skill | 合法的產出物 |
  |---|---|
  | specify | `spec` |
  | technical-research | `research`、`techstack` |
  | system-analysis | `plan` |
  | api-plan | `openapi`、`asyncapi` |
  | data-plan | `schema` |
  | deploy-plan | `compose` |
  | ui-plan | `style`、`mock`、`page`、`states` |
  | tasks | `tasks` |
  | analyze | `analysis` |
  | spec-by-example | `acceptance`(總驗收 Feature File) |
  | dsl-refine | `feature`(端點 Feature File)、`dsl`(dsl.md) |
  | bdd | `step-definition`、`product-code` |

  gherkin-and-dsl 與 implement 不擁有產出物:前者取 `dsl-refine/feature`、`dsl-refine/dsl` 的條文來評審,後者取 `bdd/*` 的條文交給 subagent

- **沒有檔的產出物就照 Skill 預設**,不需要建空檔
- **約束跟著產出物走**:`clarify-over-specs` 會改寫 spec.md,所以也要遵守 `specify/spec.md`

## 條文格式

照 RuleFile 格式:`# Rule N [must|should] - 標題`、條列、`為什麼`、good/bad example。
`_shared/` 底下的檔另外在檔頭寫 `applies_to: [<skill>/<產出物>, ...]`。

條文和 Skill 的規範都要照做;要翻掉 Skill 的某一條 Rule 時,條文裡加一行
`- 取代:<skill>/rules/<規範檔>〈Rule 名稱〉`,那一條改照憲法,Skill 的檢查腳本以 `--waive` 讓位。

## 取代

不可取代的範圍寫在各支 Skill 的 `constitution-artifacts.json` 的 `locked`(跨 Skill 的寫在 constitution 那一份的 `global_locked`),寫條文時就擋下:

| 範圍 | 為什麼 |
|---|---|
| specify、technical-research、system-analysis、tasks 的全部規範 | 編號、段落與錨點被下游腳本讀取;這幾份文件的條文只能加嚴 |
| api-plan〈前幾步定下的照原文用,不另起〉、data-plan〈欄位對應前幾步規格檔的原文〉、deploy-plan〈port 與路徑照前幾步規格檔的原文〉 | 跨規格檔的一致性 |
| deploy-plan〈機密只寫成 ${變數},值不進任何檔〉 | 機密 |
| ui-plan〈每個驗收情境都看得到〉 | `data-state` 是 tasks 的錨點 |
| dsl-refine 的全部規範 | 單一 When、tag、引號、dsl.md 的章節與欄位被下游腳本讀取;「測試撰寫語意」是 bdd 寫 Step Definition 的唯一依據 |
| spec-by-example 的旅程規範與落點、不用 Rule、被拒絕的寫法 | 被 check_acceptance 與 dsl-refine 讀取 |
| bdd 的共用、紅燈、重構、實作規範,runner 的沿用、選用、strict、bytecode、報告清欄位,glue 的薄 glue、空殼、斷言 | 紅燈與綠燈能不能相信的前提;機密 |
| 樣板的固定內容、腳本的流程契約檢查 | 它們不是 Rule,點名不到 |

## Skill 怎麼接上(流程不變,加兩步)

以 api-plan 為例:

| 位置 | 加什麼 |
|---|---|
| 讀依據之後 | 執行 `scripts/constitution_rules.py`(轉交 constitution 的 `effective.py`)取得套用到產出物的條文與 `waive` |
| 依規範定細節時 | 依套用憲法的三條 Rule(已有產出物規範檔的併進那個檔,沒有的放 `rules/憲法-規範.md`):條文與 Skill 規範都照做,waive 列的改照條文,沒點名的衝突照 Skill 做並交給使用者 |
| 檢查腳本 | `check_api.py`、`check_prototype.py` 收 `--waive`,被取代的檢查標成略過 |
| 檢查之後 | Think 逐條對照憲法的條文;不過就跳回寫檔的那一步;報告每條結果並標明「AI 判定」 |

專案沒有 `constitution/` 時,`effective.py` 回空的,Skill 照自己的規範做。

### BDD 這一段(2026-11-28 加上)

| Skill | 怎麼套用 |
|---|---|
| spec-by-example、dsl-refine | 和上表一樣:取條文 → 照做 → 逐條對照 |
| gherkin-and-dsl | 取 `dsl-refine/*` 的條文;違反條文列成問題,不在這次變更清單裡的列為「既有違反」、不算必修 |
| implement | Phase 1 取一次 `bdd/*` 的條文存成 `constitution.json`,端點指示帶上路徑;subagent 交回對照表,主 agent 只用 `check_constitution_table.py` 檢查完整性,不重讀程式碼 |
| bdd | 呼叫方給了條文檔就用它,沒給才自己取;Red、Green 寫的時候照做,只在 Refactor 對這次改到的檔逐條對照一次 |

就地修改 Truth 的 Skill(api-plan、data-plan、technical-research、dsl-refine)與 bdd 都只對照這次新增與修改的;
這次沒改到的既有內容違反條文時不改,列成「既有違反」清單交給使用者。

引號、dsl.md 的段落與欄名、案例 tag 是流程契約,憲法不能改;`check_gherkin_dsl.py` 的 `--conventions` 只給不走 SDD 流程的專案用。

## `constitution` skill(新增)

- **init**:把範本複製進 `<專案>/constitution/`
- **amend**:新增或修改條文;缺口轉交 `clarify`;寫完確認路徑合法、`applies_to` 合法、每條都有 good/bad example、取代的對象存在且可取代

## 憲法不放什麼

- 流程:步驟、順序、要不要問使用者(Skill 的事)
- 測試策略與覆蓋率(之後另開 `test-plan`、`test-tdd`)
- 團隊流程:PR 審查、合併關卡

## 之後再加的(真的碰到再做)

| 什麼時候 | 加什麼 | 接口 |
|---|---|---|
| 某條條文 AI 常判錯 | 替那條補機器斷言:YAML 產出物(OpenAPI、AsyncAPI、compose)用 Spectral ruleset;DBML 要先轉 JSON(未驗證) | 條文多一段 `## 斷言`,good example 要通過、bad example 要不過 |

2026-10-19 已實測 Spectral(`@stoplight/spectral-cli@6.15.0`)對 OpenAPI 與 compose.yaml 的 good/bad 檔一綠一紅。

## 落地順序

1. `constitution` skill:init 與 amend
2. 拿 api-plan 試點:加兩步,用本範例的 `api-plan/openapi.md` 實跑
3. 推到其他 Skill
