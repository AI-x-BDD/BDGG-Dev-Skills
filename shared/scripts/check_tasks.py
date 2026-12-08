# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml>=6,<7", "pydbml>=1.1,<2", "gherkin-official>=43.0.0,<44"]
# ///
"""檢查一份以 Feature File 為單位的 tasks.md:錨點、介面覆蓋、Feature File 與 phase、〈端點〉表、依賴矩陣、NFR 判斷表、量測與已交付的 acceptance。

這次迭代要排哪些 Feature File,以 Plan 的 truth-changes.md(這次對 specs/truth 的變更清單)為準,加上 Plan 的 features/acceptance/;
Truth 裡沒有登記在清單上的 Feature File、契約元素與資料表是別次迭代的,不檢查。清單本身對不對得上 git 由 check_truth_changes.py 檢查。

檢查項目:
  任務編號        T 編號依數字排序後從 T001 起不跳號、不重複,檔案裡的先後不限;一般任務可以拆成帶小寫字尾的子任務
                  (T003a、T003b),字尾從 a 起連續,拆了就不再同時寫不帶字尾的同號任務
  錨點            phase 層與任務層的每個 ⚙ 與 📎 都寫成 `檔案` § 錨點
  ⚙ 錨點存在      ⚙ 指到的規格檔找得到:Truth 的檔寫成從專案根目錄起的路徑(`specs/truth/contracts/…`、`specs/truth/data/…`),
                  Plan 的檔寫成相對於 Plan 資料夾的路徑(`ui/…`、`deploy/…`);錨點在那個檔裡找得到,
                  或是清單在那個檔登記的元素(被刪掉的元素已經不在檔裡);`§ 全檔` 代表整個檔
  ⚙ 無            沒有規格檔的端點,phase 層寫一行 `⚙ 無(<理由>)`,不另寫其他 ⚙;只在那個 phase 的 Endpoint(〈端點〉表的 E 編號)
                  在 plan.md〈分析波段〉的每一步都是「無合適的 planner」時才過,acceptance 的 phase 要 plan.md〈端點盤點〉每個端點都是;
                  有指派 planner(有規格檔)、plan.md 找不到那個端點的步驟、沒寫理由、或寫在任務層都不過
  📎 編號存在     📎 引用 spec.md 的 FR / NFR / SC / CH、research.md 的 R、plan.md 的 Q 時,這些編號找得到
  介面覆蓋        必須覆蓋的元素都出現在某個 phase 或任務的 ⚙(`§ 全檔` 不算);必須覆蓋的元素與 list_elements.py 同一套規則:
                  清單裡 Truth 檔在 contracts/ 或 data/ 的每一列(ADD、MODIFY、DELETE),Plan 的 compose services、反向代理 location,
                  加上各 dsl.md「介面來源」表來源是「正式」的列點名、在這次 Plan 的原型(ui/)裡找得到的元素
  SC、NFR 量測    spec.md 每一條 SC、NFR,要嘛有 📏 任務的 🧪 指到它,要嘛寫在全域測試區的「**不排量測的 SC、NFR**」那一行
  步驟標記        任務列不寫 [US1]、[G]、[P] 這類標籤;Feature File phase 只放 🔴 /bdd Red、🟢 /bdd Green、🔵 /bdd Refactor、🗑 移除,
                  🔵 NFR 重構只在 NFR 重構 phase,📏 量測只在全域測試區,不標步驟的只在 Setup
  🧪 引用         只有 📏 任務有 🧪,寫成 `spec.md` § SC-編號 / NFR-編號,而且找得到;其他任務不寫 🧪
  紅綠寫出檔案    🔴 以反引號寫出 Step Definition 檔(路徑含 step),🟢 以反引號寫出實作檔,🗑 以反引號寫出要刪的檔
  點名            🔴、🟢 描述裡反引號包起來的路徑(和 implement 的 plan_scope.py 同一套規則:長得像路徑,含 / 或有副檔名)是這個 phase 要改的檔;
                  出現在引用的字句裡就不過:「沿用」後面緊接的路徑、路徑後面緊接寫「沿用」或「已由 T<編號> 寫好」的括號、「… 已由 T<編號> 寫好」、
                  「會被 … 做到」與緊接在「做到」後面的括號。只引用、不改的檔寫「沿用 T<編號>」、任務編號或不加反引號的檔名;
                  兩個 phase 都真的要改同一個檔時,兩個 phase 都照常加反引號
  完整路徑        🔴、🟢 描述裡反引號包起來、長得像路徑的字串(和點名同一套規則,含 specs/ 底下的規格檔與引用字句裡的路徑)
                  都要寫成相對於專案根目錄(--repo)的完整路徑,而且:檔案在 --repo 的工作區存在,或路徑後面緊接一個以「新檔」開頭的括號
                  (`(新檔)`、`(新檔,Given「…」)`,中間可以有空白)。tasks 在 dsl-refine 之後、implement 之前執行,產品碼與
                  Step Definition 還沒改,所以「存在」以 --repo 此刻的工作區為準,這個 phase 才新增的檔一律標新檔。
                  只寫檔名(`dsl.md`、`猜測結果.py`)、寫成相對於 Plan 或端點資料夾的路徑、或寫了不存在的路徑都不過;
                  路徑走出 --repo(含 ..)也不過;含 * 或 {a,b} 的路徑要在 --repo 至少對到一個檔。
                  不過時列出 --repo 裡同檔名的候選路徑(git 追蹤或未忽略的檔;路徑結尾對得上的優先、別次 Plan 的檔排後面,最多 3 個)
  Feature File 與 phase
                  清單裡有列的每個 Feature File(寫成清單「Truth 檔」欄的 `features/<端點>/<檔名>.feature`)與
                  Plan 的 `features/acceptance/<檔名>.feature` 恰好一個 phase;清單沒有登記的 Truth Feature File 不排 phase;
                  這次範圍的 Scenario 都帶 @人工、又沒有 DELETE 的檔不排 🔴🟢🔵;它的 Rule 留下孤兒句型時排一個只有 🗑 移除的 phase,
                  沒有就不排 phase;phase 編號照位置從 1 起連號;
                  先後是 Setup、端點的 Feature File、acceptance 的 Feature File、NFR 重構、全域測試區
  三個任務        有這次範圍 Scenario 的 Feature File phase 是一組以上的 🔴、🟢、🔵,同一組的編號連續、不帶字尾;
                  只有 DELETE 的 phase 不排 🔴🟢🔵
  移除任務        清單在這個檔有 DELETE(Rule 或整個檔)的 phase 至少一個 🗑 移除;清單在這個檔沒有 DELETE 也沒有 MODIFY,
                  phase 的 📎 也沒有寫到 dsl.md 的 DELETE 時不寫 🗑(MODIFY 的 Rule 留下的孤兒句型、dsl.md 刪掉的定義才另外排 🗑)
  範圍            端點的 Feature File phase 寫 **範圍**,照抄清單在這個檔的每一列「動作 元素」,不多不少;acceptance 的 phase 不寫
  phase 欄位      Feature File phase 都有 Endpoint、Story、Runner、⚙、📎(只有 DELETE 的 phase 可以不寫 Story 與 ⚙,整個檔被刪的不寫 Runner;
                  沒有規格檔的端點,⚙ 寫成 `⚙ 無(<理由>)`,見上面的〈⚙ 無〉);
                  Endpoint 是〈端點〉表的一列,而且那一列的 `features/` 資料夾就是這個檔的資料夾;Story 的故事在 spec.md 裡,
                  涵蓋檔裡帶這次 plan 前綴的 @<前綴>-US<n>- 的故事;Runner 是〈端點〉表「資料夾 Runner」的指令接上這個檔的路徑(可以不寫 .feature)
  〈端點〉表      `## 端點` 在第一個 phase 之前,每個要排 phase 的資料夾一列;名稱對得上 plan.md〈端點盤點〉的 E 編號與名稱,
                  acceptance 寫「跨端點」;「資料夾 Runner」帶 `--tags "not @人工"`,端點以 `specs/truth/features/<資料夾>` 結尾、
                  acceptance 以 `<Plan 資料夾>/features/acceptance` 結尾;「回歸」不排除 @人工,端點都要寫,acceptance 寫「無」;
                  「測試支援資料夾」以反引號寫出這個 Endpoint 的 Step Definition 與測試支援檔所在的資料夾(以 / 結尾、--repo 裡存在、
                  不在 specs/ 底下、不是專案根目錄,多個以、分隔),沒有獨立的測試資料夾時寫「無」開頭
  依賴            〈端點〉表下方有一行「- **呼叫關係**:E1 → E2」(消費端 → 提供端,多組用、分隔,沒有就寫「無」),編號都在〈端點〉表;
                  有呼叫關係時接著一張 `### 依賴矩陣`:第一欄是消費端有 🔴🟢🔵 的 phase 的 Feature File 路徑,其餘每一欄是提供端有 phase 的
                  Feature File 路徑,每一格以「依賴」或「不依賴:<理由>」開頭,不多不少;phase 底下不再寫 **依賴**;
                  「依賴」的格加上同一個 Endpoint 依編號串行的先後,沒有循環
  新句型          要給 --impact。summary.new_sentences 每一個新句型(分支起點的 dsl.md 沒有的),同一條車道第一個用到它、
                  有 🔴 的 phase,🔴 任務文字要寫出這個句型的原文
  量測護欄        有 📏 量測任務時,specs/truth/techstack.md 有 `## 量測護欄`;每個 📏 的 📎 寫 `specs/truth/techstack.md` § 量測護欄,
                  任務文字寫出判定者
  已交付的 acceptance
                  specs/plans/ 底下其他狀態是「已交付」、有 features/acceptance/*.feature 的 Plan,它的 acceptance 路徑
                  (`specs/plans/<Plan>/features/acceptance`)還出現在 specs/ 以外受 git 追蹤、不是 .md 的檔時,Setup 要有任務寫出那個 Plan 的資料夾名稱,並以反引號寫出那個檔或它上層的資料夾
  NFR 判斷表      spec.md 有 NFR 時有 `## Phase N: NFR 重構`,判斷表每條 NFR 一列、判斷有寫;任務欄的任務都是 🔵 NFR 重構,
                  每個 🔵 NFR 重構任務都在表上,它的 📎 指到那一列的 NFR
  Checkpoint      端點的 Feature File phase 不寫 **Checkpoint**;跨端點、NFR 重構與全域測試區的 phase 都寫
  📎 涵蓋         Feature File phase 的 📎 涵蓋那個檔帶這次 plan 前綴的 tag(@<前綴>-FR-、@<前綴>-NFR-、@<前綴>-SC-;acceptance 不帶前綴,另有 @CH-)
                  與清單在這個檔每一列依據的 CH、FR、NFR、SC
  dsl.md 的變更   清單裡 `features/<端點>/dsl.md` 的 MODIFY 與 DELETE,都寫在同一個端點某個 phase 的 📎
                  (`specs/truth/features/<端點>/dsl.md` § 清單的元素原文)
  設計文件        Endpoint 的設計文件從 plan.md 查:〈分析波段〉Planner 是 design-plan 的步驟(S 編號 → E 編號),
                  Documentation 樹裡註解寫那個 S 編號、design-plan 的檔就是那個 E 的設計文件(`specs/truth/design/<檔名>.md`);
                  design-plan 的步驟在樹裡找不到產出、樹裡的產出對不到 design-plan 的步驟、產出檔不在 --repo、
                  清單登記了 `design/` 的檔卻沒有任何 E 對得到它,都不過。
                  有設計文件的 Endpoint,它每個有 🔴🟢🔵 的 Feature File phase,phase 層或任務層的 📎 至少引用一次它的設計文件,
                  或在 phase 層寫 `- **設計**:無(<理由>)`(這個檔不走設計裡任何流程);兩者都寫、沒寫理由,
                  或沒有設計文件的 Endpoint 寫了 **設計**,都不過。
                  📎 引用 `specs/truth/design/…` 時:檔在 --repo 存在、是這個 phase 的 Endpoint 的設計文件;
                  § 後以「、」分隔的每一項,寫成「流程 流N」「模組 模N」「模式 候N」時那個編號在檔裡找得到,
                  寫成「類別 <名稱>」時那個名稱在檔裡找得到,其餘當段落名,要是檔裡某個標題的文字
  影響            要給 --impact(find_truth_impact.py --from-changes 輸出的 JSON);沒給時這一項是「未檢查」,不算過也不算不過。
                  summary.by_file 每一列(kind 為定義改變的 Feature File × 造成它的那一列變更;清單外的檔,加上清單內的檔裡沒登記的 Rule)
                  在 `## 影響` 表恰好有一列(被波及的 Feature File、來自哪一列變更對得上);表上沒有多出 by_file 以外的列,by_file 是空的時只寫一列「沒有」;
                  類別「跟著改實作:<理由>」要寫出理由(這個檔哪個 Example 斷言到被改掉的部分;沒有理由的 `跟著改實作` 不過),
                  理由裡至少有一個「第 <N> 行」,每一個 N 都是 --repo 裡那個被波及 Feature File(specs/truth/<feature>)某個
                  Scenario / Example / Scenario Outline 關鍵字所在的行(官方 gherkin parser 的 location;Rule、Examples 表、步驟行都不算);
                  沒寫行號、行號指到別的行、或那個檔不在 --repo 都不過,
                  去處是 Phase N,那個 phase 的 🟢 任務文字寫出這個 Feature File 的路徑;被波及的檔自己有 🟢 的 phase 時,
                  去處必須是它自己的 phase(那個 phase 的 Runner 本來就跑整個檔,🟢 不必再寫路徑);
                  類別寫「跟著改實作(相容擴充):<理由>」時要有理由(implement 對這一列的來源變更不做突變;不要求行號),其餘和跟著改實作相同;
                  被波及的檔扣掉 @人工 之後沒有 Scenario(Runner 跑不到)時,要跟著改實作的寫成「人工驗證」、去處寫「完成報告」,寫成跟著改實作排進 Phase N 不過
                  (不受影響、意思會變照常寫);
                  扣掉 @人工 之後還有 Scenario 的檔不能寫人工驗證;
                  「意思會變」寫出那幾條 Rule,去處是 Q<n>,plan.md 待決問題表有這一題;「不受影響」寫出理由(`不受影響:<理由>`),去處寫 —;
                  可能波及不逐列核對,表下要有「可能波及:<N> 個檔…」這一行,N 等於 summary.possible_files 的個數;
                  再下面要有「追不到:<N> 項」這一行,N 等於 summary.unresolved_items 的個數,每一項接一行
                  「- `<Truth 檔>` § <元素>:<判讀與去處>」;
                  summary.orphan_sentences 每一個孤兒句型,在那個 Feature File 的 phase 有一個 🗑 移除任務寫出這個句型;
                  summary.removed_definitions 每一個 dsl.md 已經刪掉的定義,在同一個端點某個 phase 有一個 🗑 移除任務寫出它的名稱
結果以 JSON 寫到 stdout(含 element_phases:元素 → 列了它的 phase;lanes:Endpoint → phase;depends:phase → 依賴矩陣填「依賴」的檔;calls:呼叫關係;
manual_only_files:這次範圍整個 @人工、不排 phase 的檔;impact_rows:〈影響〉表要有的列數(by_file)、表上的列數與 possible_files 的檔數;feature_files:每個檔的 scope(whole 整個檔、partial 只有這次改的 Rule、
deleted 整個檔被刪)、pickles 與 manual(整個檔,Runner 跑得到的是 pickles - manual)、scope_pickles 與 scope_manual(這次範圍)、
deletes(DELETE 的列數));有任何一項不過時 exit code 是 1,輸入有錯時是 2。
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml
from gherkin.parser import Parser
from gherkin.pickles.compiler import Compiler
from pydbml import PyDBML

HTTP_METHODS = {"get", "put", "post", "delete", "patch", "head", "options", "trace"}
DATA_STATE = re.compile(r'data-state="([^"]+)"')
HTML_ID = re.compile(r'\bid="([^"]+)"')
HTML_CLASS = re.compile(r'\bclass="([^"]+)"')
HTML_TAG = re.compile(r"<([a-z][a-z0-9]*)\b")
CSS_AT_MEDIA = re.compile(r"(@media[^{]+?)\s*\{")
NGINX_LOCATION = re.compile(r"^\s*location\s+([^{]+?)\s*\{", re.MULTILINE)
DOCKER_INSTRUCTION = re.compile(r"^\s*([A-Z]+)\s", re.MULTILINE)

TASK_LINE = re.compile(r"^- \[[ xX]\] T(\d{3}[a-z]?)\b(.*)$")
LEADING_TAGS = re.compile(r"^\s*((?:\[[^\]]*\]\s*)+)")
STEP = re.compile(r"^\s*(🔴 /bdd Red|🟢 /bdd Green|🔵 /bdd Refactor|🗑 移除|🔵 NFR 重構|📏 量測)")
STEP_NAMES = {"🔴 /bdd Red": "red", "🟢 /bdd Green": "green", "🔵 /bdd Refactor": "refactor", "🗑 移除": "remove", "🔵 NFR 重構": "nfr", "📏 量測": "measure"}
TASK_SUB = re.compile(r"^\s+- (⚙|📎|🧪) (.*)$")
PHASE_SUB = re.compile(r"^- (⚙|📎) (.*)$")
# 沒有規格檔的端點:phase 層寫 `⚙ 無(<理由>)`,理由不能空
GEAR_NONE = re.compile(r"^無\s*[((]\s*(\S.*?)\s*[))]\s*$")
NO_PLANNER = "無合適的 planner"
PHASE_FIELD = re.compile(r"^- \*\*(Endpoint|範圍|依賴|Story|Runner|設計|不排量測的 SC、NFR)\*\*\s*[::]\s*(.*)$")
PHASE_HEADING = re.compile(r"^## Phase (\d+):\s*(.*)$")
FEATURE_TITLE = re.compile(r"^`(features/[^`]+\.feature)`$")
CHECKPOINT = re.compile(r"^\*\*Checkpoint\*\*")
TABLE_ROW = re.compile(r"^\|(.*)\|\s*$")
REFERENCE = re.compile(r"^`([^`]+)`\s*§\s*(.+)$")
TASK_ID = re.compile(r"T(\d{3}[a-z]?)(?![A-Za-z0-9])")
SPEC_ID = re.compile(r"\b((?:FR|NFR|SC|CH)-\d{3})\b")
MEASURE_ID = re.compile(r"\b((?:SC|NFR)-\d{3})\b")
RESEARCH_ID = re.compile(r"\bR(\d+)\b")
PLAN_ID = re.compile(r"\bQ(\d+)\b")
STORY_ID = re.compile(r"US(\d+)")
TAG_TOKEN = re.compile(r"@(\S+)")
BACKTICK = re.compile(r"`([^`]+)`")
MANUAL = "@人工"
TRUTH = "specs/truth"
ACCEPTANCE = "features/acceptance/"
WHOLE_FILE = "(整個檔)"
ACTIONS = ["ADD", "MODIFY", "DELETE"]
CHANGE_COLUMNS = ["Truth 檔", "元素", "動作", "登記者", "依據"]
SCOPE_ITEM = re.compile(r"(?:^|[;;]\s*)(ADD|MODIFY|DELETE) ")
DSL_PATH = re.compile(r"^features/([^/]+)/dsl\.md$")
OPEN = "(("
CLOSE = "))"

C_IDS = "任務編號從 T001 起不跳號、不重複"
C_ANCHOR = "每個 ⚙ 與 📎 的引用都寫到錨點"
C_GEAR = "⚙ 的錨點在規格檔裡找得到"
C_CLIP = "📎 的編號在依據文件裡找得到"
C_COVER = "必須覆蓋的介面元素都出現在某個 phase 或任務的 ⚙"
C_SC = "每條 SC、NFR 都有 📏 量測,或寫在「不排量測的 SC、NFR」"
C_STEP = "任務列不寫標籤,每種步驟只在它所屬的 phase"
C_FLASK = "只有 📏 有 🧪,引用的 SC、NFR 都在 spec.md 裡"
C_GREEN_FILE = "🔴 寫出 Step Definition 檔,🟢 寫出實作檔,🗑 寫出要刪的檔"
C_CITE = "🔴、🟢 只引用、不改的檔不加反引號"
C_PATH = "🔴、🟢 反引號的路徑從專案根目錄寫起,檔案存在或標 (新檔)"
C_FEATURE_PHASE = "變更清單與 acceptance 的每個 Feature File 恰好一個 phase,phase 的先後對"
C_TRIPLE = "有這次範圍 Scenario 的 Feature File phase 是一組以上連號的 🔴、🟢、🔵"
C_REMOVE = "清單裡 DELETE 的 Rule 與整個檔都有 🗑 移除任務"
C_SCOPE = "端點的 Feature File phase 的範圍照抄變更清單"
C_FIELDS = "Feature File phase 都寫了 Endpoint、Story、Runner、⚙、📎,而且對得上"
C_ENDPOINT_TABLE = "〈端點〉表每個資料夾一列,名稱與指令對得上"
C_DEPEND = "依賴矩陣對提供端的每個 Feature File 都有交代,沒有循環"
C_SENTENCE = "新句型寫在同一條車道第一個用到它的 phase 的 🔴"
C_GUARD = "📏 量測照 techstack.md 的量測護欄,寫出判定者"
C_RETIRE = "已交付 Plan 的 acceptance 由 Setup 退役"
C_NFR = "NFR 判斷表涵蓋每條 NFR,任務都是 🔵 NFR 重構"
C_CHECKPOINT = "只有跨端點、NFR 重構與全域測試區寫 Checkpoint"
C_CLIP_TAGS = "Feature File phase 的 📎 涵蓋這次的 tag 與清單依據的 CH、FR、NFR、SC"
C_DSL = "dsl.md 的 MODIFY 與 DELETE 都寫在同一個端點某個 phase 的 📎"
C_IMPACT = "〈影響〉表列出清單外每個被波及的檔,去處的 phase 或待決問題對得上"
C_DESIGN = "有設計文件的 Endpoint,Feature File phase 的 📎 引用它或寫 設計:無,引用找得到"
CHECKS = [C_IDS, C_ANCHOR, C_GEAR, C_CLIP, C_COVER, C_SC, C_STEP, C_FLASK, C_GREEN_FILE, C_CITE, C_PATH, C_FEATURE_PHASE,
          C_TRIPLE, C_REMOVE, C_SCOPE, C_FIELDS, C_ENDPOINT_TABLE, C_DEPEND, C_NFR, C_CHECKPOINT, C_CLIP_TAGS, C_DSL, C_IMPACT,
          C_SENTENCE, C_GUARD, C_RETIRE, C_DESIGN]
DESIGN_PREFIX = TRUTH + "/design/"
DESIGN_PLANNER = "design-plan"
DOC_ROOT = re.compile(r"^(\S+/)\s*(?:#.*)?$")
DOC_ENTRY = re.compile(r"^((?:[│ ] {3})*)[├└]── (\S+)(.*)$")
DOC_OUTPUT = re.compile(r"#\s*(S\d+(?:、S\d+)*) (?:產出|ADD|MODIFY)[((].+?[,,]\s*([a-z]+-plan)[))]")
DESIGN_ITEM = re.compile(r"^(流程|模組|模式|類別)\s+(\S+)$")
CALLS = re.compile(r"^- \*\*呼叫關係\*\*\s*[::]\s*(.*)$")
CALL_PAIR = re.compile(r"(E\d+)\s*(?:→|->)\s*(E\d+)")
MATRIX_HEADING = "### 依賴矩陣"
CELL_NO = re.compile(r"^不依賴\s*[::]\s*\S")
CELL_YES = re.compile(r"^依賴(?:\s*[::(( ]|$)")
DELIVERED = re.compile(r"^\*\*狀態\*\*\s*[::]\s*已交付\s*$", re.MULTILINE)
GUARD_HEADING = re.compile(r"^## 量測護欄\s*$", re.MULTILINE)
IMPACT_FEATURE = re.compile(r"^`(features/[^`]+\.feature)`$")
IMPACT_SUMMARY = re.compile(r"^可能波及\s*[::]\s*(\d+)\s*個檔")
IMPACT_UNRESOLVED = re.compile(r"^追不到\s*[::]\s*(\d+)\s*項")
IMPACT_UNRESOLVED_ITEM = re.compile(r"^- `([^`]+)`\s*§\s*(.+?)\s*[::]\s*(\S.*)$")
IMPACT_FROM = re.compile(r"^`([^`]+)`\s*§\s*(.+)$")
IMPACT_PHASE = re.compile(r"^Phase\s*(\d+)$")
IMPACT_QUESTION = re.compile(r"^Q-?(\d+)$")
IMPACT_REPORT = "完成報告"
MANUAL_CHECK = "人工驗證"
# 點名:反引號裡長得像路徑的字串(和 implement/scripts/plan_scope.py 的 file_paths 同一套規則)
PATH_LIKE = re.compile(r"^[\w.@{}*,\-]+(/[\w.@{}*,\-]+)*/?$")
FILE_SUFFIX = re.compile(
    r"\.(ts|tsx|js|jsx|mjs|cjs|json|jsonc|ya?ml|toml|md|html?|css|scss|conf|ini|env|sh|py|sql|dbml|lock|txt|svg|png|ico|xml|feature)$"
)
FILE_NAME = re.compile(r"(^|/)(Dockerfile[\w.-]*|Makefile|\.gitignore|\.dockerignore|\.env[\w.-]*|\.\w+rc(\.\w+)?)$")
CITE_REUSE = re.compile(r"沿用")
CITE_WRITTEN = re.compile(r"已由\s*T\d{3}[a-z]?(?:\s*[~~、與和]\s*T?\d{3}[a-z]?)*\s*寫好")
CITE_DONE = re.compile(r"會被(.*?)做到")
CITE_LIST = re.compile(r"\s*`[^`]+`(?:\s*[、與和]\s*`[^`]+`)*")
CLAUSE_END = ",,;;。))"
NEW_FILE = re.compile(r"\s*[((]\s*新檔")
LINE_REF = re.compile(r"第\s*(\d+)\s*行")
BRACES = re.compile(r"\{([^{}]*)\}")
NOT_CHECKED = "未檢查"


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        print(f"錯誤: {path} 不是 UTF-8 編碼。請把它轉存成 UTF-8 再執行。", file=sys.stderr)
        sys.exit(2)


def read_yaml(path: Path) -> dict:
    try:
        data = yaml.safe_load(read_text(path))
    except yaml.YAMLError as error:
        print(f"錯誤: {path} 不是合法的 YAML:{error}。請先修好這個檔再執行。", file=sys.stderr)
        sys.exit(2)
    return data if isinstance(data, dict) else {}


def read_dbml(path: Path) -> list:
    """回傳 pydbml 解析出的表;引號裡的 `{}` 與 note_id 這類欄位名稱交給解析器判斷,不自己切字串。"""
    try:
        return PyDBML(read_text(path)).tables
    except Exception as error:  # pydbml 的語法與參照錯誤種類很多,一律當成解析不了
        print(f"錯誤: {path} 不是 pydbml 解析得了的 DBML:{error}。請先回 data-plan 修好這個檔再執行。", file=sys.stderr)
        sys.exit(2)


def table_name(table) -> str:
    """和 DBML 原文的寫法一致:預設的 public schema 不寫出來。"""
    return table.name if table.schema == "public" else f"{table.schema}.{table.name}"


def read_changes(plan: Path) -> list[dict]:
    """回傳 Plan 的 truth-changes.md 每一列:path(相對於 specs/truth)、element、action、owner、basis(依據的編號)。
    列的格式與 git 的比對由 check_truth_changes.py 負責;這裡遇到看不懂的列就停下來。"""
    path = plan / "truth-changes.md"
    if not path.is_file():
        print(f"錯誤: 找不到 {path}。--plan 要給 Plan 資料夾(裡面有 spec.md 與 truth-changes.md);truth-changes.md 由 specify 建立。", file=sys.stderr)
        sys.exit(2)
    rows: list[dict] = []
    for number, line in enumerate(read_text(path).splitlines(), start=1):
        if not line.strip().startswith("|"):
            continue
        cells = table_cells(line)
        if not cells or cells == CHANGE_COLUMNS:
            continue
        if len(cells) != len(CHANGE_COLUMNS) or cells[2] not in ACTIONS:
            print(f"錯誤: {path} 第 {number} 行不是「{'、'.join(CHANGE_COLUMNS)}」五欄、動作是 {'、'.join(ACTIONS)} 之一的列:{line.strip()}。"
                  "請先跑 check_truth_changes.py,照它的結果回上游修好清單再執行。", file=sys.stderr)
            sys.exit(2)
        rows.append({"line": number, "path": cells[0].strip("`"), "element": cells[1], "action": cells[2], "owner": cells[3],
                     "basis": [part.strip() for part in cells[4].split("、")]})
    return rows


def bare(text: str) -> str:
    """去掉前後空白與反引號,讓 `components.schemas.Error` 和 components.schemas.Error 視為同一個元素。"""
    return text.strip().strip("`").strip()


def read_impact(path: Path) -> tuple[dict[tuple, list[str]], int, dict]:
    """讀 find_truth_impact.py --from-changes 的 JSON,回傳 summary.by_file 的每一列:
    (Feature File, 變更的 Truth 檔, 變更的元素) → 命中的 Rule 標題;summary.possible_files 的檔數;
    以及 {orphans: 孤兒句型, removed: dsl.md 已經刪掉的定義, unresolved: 追不到的元素}。"""
    if not path.is_file():
        print(f"錯誤: 找不到 {path}。--impact 要給 find_truth_impact.py --from-changes 輸出的 JSON 檔。", file=sys.stderr)
        sys.exit(2)
    try:
        report = json.loads(read_text(path))
    except json.JSONDecodeError as error:
        print(f"錯誤: {path} 不是合法的 JSON:{error}。--impact 要給 find_truth_impact.py 寫到 stdout 的 JSON(不含 stderr)。", file=sys.stderr)
        sys.exit(2)
    summary = report.get("summary") if isinstance(report, dict) else None
    keys = ("by_file", "possible_files", "orphan_sentences", "removed_definitions", "unresolved_items")
    if not isinstance(summary, dict) or report.get("mode") != "from-changes" or not all(isinstance(summary.get(k), list) for k in keys):
        print(f"錯誤: {path} 不是 find_truth_impact.py --from-changes 的輸出,或腳本版本太舊(要有 mode 為 from-changes 與 summary 的 {'、'.join(keys)})。"
              "請以 --from-changes 重跑一次再把輸出存成檔。", file=sys.stderr)
        sys.exit(2)
    needed: dict[tuple, list[str]] = {}
    for row in summary["by_file"]:
        feature, source = row.get("feature"), row.get("source") or {}
        if not feature:
            continue
        key = (feature, bare(source.get("truth_file", "")), bare(source.get("element", "")))
        needed.setdefault(key, []).extend(r for r in row.get("rules", []) if r)
    extra = {"orphans": summary["orphan_sentences"], "removed": summary["removed_definitions"], "unresolved": summary["unresolved_items"],
             "new": summary.get("new_sentences", [])}
    return needed, len(summary["possible_files"]), extra


def read_feature(path: Path, prefix: str, whole: bool) -> dict:
    """回傳一個 .feature 的資料:pickles 是官方 parser 編譯出的 Scenario 數,manual 是其中繼承後帶 @人工 的數目(Runner 跑整個檔,跑得到的是兩者相減);
    scope_pickles、scope_manual 是這次範圍的:whole 為真時是整個檔,否則只算帶 @<prefix>- 標籤的 Scenario;
    tag_ids 是 tag 行這次迭代的 FR、NFR、SC、CH 編號(去掉 plan 前綴),stories 是 @<prefix>-US<n>- 的故事編號(acceptance 的標籤不帶前綴,也認)。"""
    text = read_text(path)
    try:
        document = Parser().parse(text)
        document["uri"] = str(path)
        pickles = Compiler().compile(document)
    except Exception as error:  # gherkin 的語法錯誤種類很多,一律當成解析不了
        print(f"錯誤: {path} 無法用官方 Gherkin parser 解析:{error}。請先回 dsl-refine 修好這個檔再執行。", file=sys.stderr)
        sys.exit(2)
    marker = f"@{prefix}-"
    names = [[tag["name"] for tag in pickle.get("tags", [])] for pickle in pickles]
    scoped = [tags for tags in names if whole or any(tag.startswith(marker) for tag in tags)]
    tag_ids: set[str] = set()
    stories: set[str] = set()
    for line in text.splitlines():
        if line.strip().startswith("@"):
            for tag in TAG_TOKEN.findall(line):
                item = re.fullmatch(rf"(?:{prefix}-)?((?:FR|NFR|SC|CH)-\d{{3}})", tag)
                if item:
                    tag_ids.add(item.group(1))
                story = re.fullmatch(rf"(?:{prefix}-)?US(\d+)-.+", tag)
                if story:
                    stories.add(story.group(1))
    return {
        "pickles": len(pickles), "manual": sum(1 for tags in names if MANUAL in tags),
        "scope_pickles": len(scoped), "scope_manual": sum(1 for tags in scoped if MANUAL in tags),
        "tag_ids": tag_ids, "stories": stories,
    }


def read_features(plan: Path, truth: Path, prefix: str, changes: list[dict]) -> dict[str, dict]:
    """回傳這次迭代範圍內的 Feature File:清單「Truth 檔」欄是 features/<端點>/<檔名>.feature 的(在 specs/truth 底下),
    加上 Plan 的 features/acceptance/ 底下的每個 .feature。每個檔多帶 folder、inner、rows(清單在這個檔的列)、
    scope(whole、partial 或 deleted)與 deletes(DELETE 的列)。"""
    result: dict[str, dict] = {}
    grouped: dict[str, list[dict]] = {}
    for row in changes:
        if row["path"].startswith("features/") and row["path"].endswith(".feature"):
            grouped.setdefault(row["path"], []).append(row)
    for name, rows in sorted(grouped.items()):
        relative = Path(name).relative_to("features")
        deleted = any(r["action"] == "DELETE" and r["element"] == WHOLE_FILE for r in rows)
        whole = any(r["action"] == "ADD" and r["element"] == WHOLE_FILE for r in rows)
        path = truth / name
        if deleted:
            data = {"pickles": 0, "manual": 0, "scope_pickles": 0, "scope_manual": 0, "tag_ids": set(), "stories": set()}
        elif not path.is_file():
            print(f"錯誤: 清單登記了 `{name}`,但 {path} 不存在,清單也沒有它「{WHOLE_FILE}」的 DELETE。"
                  "請先跑 check_truth_changes.py,照它的結果回 dsl-refine 修好清單或 Truth 再執行。", file=sys.stderr)
            sys.exit(2)
        else:
            data = read_feature(path, prefix, whole)
        data.update({
            "folder": relative.parts[0] if len(relative.parts) > 1 else "",
            "inner": Path(*relative.parts[1:]).as_posix() if len(relative.parts) > 1 else relative.as_posix(),
            "rows": rows, "scope": "deleted" if deleted else "whole" if whole else "partial",
            "deletes": [r for r in rows if r["action"] == "DELETE"],
        })
        result[name] = data
    acceptance = plan / "features" / "acceptance"
    for path in sorted(acceptance.rglob("*.feature")) if acceptance.is_dir() else []:
        data = read_feature(path, prefix, True)
        data.update({"folder": "acceptance", "inner": path.relative_to(acceptance).as_posix(), "rows": [], "scope": "whole", "deletes": []})
        result[ACCEPTANCE + path.relative_to(acceptance).as_posix()] = data
    return result


def payload_schemas(node: object, document: dict, seen: set[str]) -> set[str]:
    """沿著 $ref 一路追下去,收集 operation 的訊息最後指到的 components.schemas 名稱。"""
    found: set[str] = set()
    if isinstance(node, dict):
        ref = node.get("$ref")
        if isinstance(ref, str) and ref.startswith("#/") and ref not in seen:
            seen.add(ref)
            parts = ref[2:].split("/")
            if parts[:2] == ["components", "schemas"] and len(parts) == 3:
                found.add(f"components.schemas.{parts[2]}")
            else:
                target: object = document
                for part in parts:
                    target = target.get(part, {}) if isinstance(target, dict) else {}
                found |= payload_schemas(target, document, seen)
        for key, value in node.items():
            if key != "$ref":
                found |= payload_schemas(value, document, seen)
    elif isinstance(node, list):
        for value in node:
            found |= payload_schemas(value, document, seen)
    return found


def collect(plan: Path, truth: Path) -> tuple[set[tuple[str, str]], dict[str, set[str]], dict[tuple[str, str], set[str]]]:
    """回傳一定要覆蓋的 (檔案, 錨點)(清單與 dsl.md 點名的另外算)、每個規格檔可以當錨點的字串,以及每個 operation 的訊息 schema。
    檔案的寫法:specs/truth 底下的是 `specs/truth/<路徑>`,Plan 底下的是相對於 Plan 資料夾的路徑。"""
    required: set[tuple[str, str]] = set()
    anchors: dict[str, set[str]] = {}
    message_schemas: dict[tuple[str, str], set[str]] = {}

    def display(path: Path) -> str:
        if path.is_relative_to(truth):
            return f"{TRUTH}/{path.relative_to(truth).as_posix()}"
        return path.relative_to(plan).as_posix()

    def add(path: Path, anchor: str, must_cover: bool = False) -> None:
        name = display(path)
        anchors.setdefault(name, set()).add(anchor)
        if must_cover:
            required.add((name, anchor))

    contracts = truth / "contracts"
    for path in sorted(contracts.rglob("*.asyncapi.yaml")) + sorted(contracts.rglob("*.asyncapi.yml")):
        data = read_yaml(path)
        anchors.setdefault(display(path), set())
        for name, operation in (data.get("operations") or {}).items():
            add(path, f"operations.{name}")
            schemas = payload_schemas((operation or {}).get("messages"), data, set())
            message_schemas[(display(path), f"operations.{name}")] = schemas
        for kind in ("schemas", "messages"):
            for name in (data.get("components") or {}).get(kind) or {}:
                add(path, f"components.{kind}.{name}")
        for name, channel in (data.get("channels") or {}).items():
            add(path, f"channels.{name}")
            if isinstance(channel, dict) and "address" in channel:
                add(path, f"channels.{name}.address")
        if "servers" in data:
            add(path, "servers")
        if isinstance(data.get("info"), dict) and "description" in data["info"]:
            add(path, "info.description")

    for path in sorted(contracts.rglob("*.openapi.yaml")) + sorted(contracts.rglob("*.openapi.yml")):
        data = read_yaml(path)
        anchors.setdefault(display(path), set())
        for route, item in (data.get("paths") or {}).items():
            for method in item or {}:
                if method.lower() in HTTP_METHODS:
                    add(path, f"paths.{route}.{method.lower()}")
        for name in (data.get("components") or {}).get("schemas") or {}:
            add(path, f"components.schemas.{name}")
        if "servers" in data:
            add(path, "servers")

    for path in sorted((truth / "data").rglob("*.dbml")):
        anchors.setdefault(display(path), set())
        for table in read_dbml(path):
            add(path, f"Table {table_name(table)}")
            for column in table.columns:
                add(path, f"Table {table_name(table)}.{column.name}")

    for folder in sorted(p for p in plan.glob("ui*") if p.is_dir()):
        for path in sorted(folder.glob("*.html")):
            text = read_text(path)
            anchors.setdefault(display(path), set())
            for state in DATA_STATE.findall(text):
                add(path, f'[data-state="{state}"]')
            if DATA_STATE.search(text):
                add(path, "[data-state]")
            for element_id in HTML_ID.findall(text):
                add(path, f"#{element_id}")
            for classes in HTML_CLASS.findall(text):
                for name in classes.split():
                    add(path, f".{name}")
            for tag in HTML_TAG.findall(text):
                add(path, tag)
        for path in sorted(folder.glob("*.css")):
            text = read_text(path)
            anchors.setdefault(display(path), set())
            if re.search(r":root\s*\{", text):
                add(path, ":root")
            for media in CSS_AT_MEDIA.findall(text):
                add(path, " ".join(media.split()))

    deploy = plan / "deploy"
    compose_names = {"compose.yaml", "compose.yml", "docker-compose.yaml", "docker-compose.yml"}
    for path in sorted(p for p in deploy.rglob("*") if p.name in compose_names and p.is_file()):
        anchors.setdefault(display(path), set())
        for service, body in (read_yaml(path).get("services") or {}).items():
            add(path, f"services.{service}", True)
            for key in body or {}:
                add(path, f"services.{service}.{key}")
    for path in sorted(deploy.rglob("*.conf")):
        anchors.setdefault(display(path), set())
        for location in NGINX_LOCATION.findall(read_text(path)):
            add(path, f"location {' '.join(location.split())}", True)
    for path in sorted(deploy.rglob("Dockerfile*")):
        anchors.setdefault(display(path), set())
        for instruction in DOCKER_INSTRUCTION.findall(read_text(path)):
            add(path, instruction)
    for path in sorted(deploy.rglob(".env*")):
        anchors.setdefault(display(path), set())
    return required, anchors, message_schemas


def table_cells(line: str) -> list[str] | None:
    """把一列 Markdown 表格切成儲存格;反引號裡的 `|` 不切。分隔列與非表格列回傳 None。"""
    match = TABLE_ROW.match(line.strip())
    if not match:
        return None
    cells, current, in_code = [], "", False
    for char in match.group(1):
        if char == "`":
            in_code = not in_code
        if char == "|" and not in_code:
            cells.append(current.strip())
            current = ""
        else:
            current += char
    cells.append(current.strip())
    if all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
        return None
    return cells


def named_anchor(anchor: str) -> bool:
    """dsl.md 點名時能比對的錨點:有 #、.、[、空白、: 或 @ 的才算,單純的 HTML 標籤名與 Dockerfile 指令不算。"""
    return any(mark in anchor for mark in "#.[ :@")


def resolve_spec_path(token: str, anchors: dict[str, set[str]], package_name: str, previous: str | None) -> str | None:
    """把 dsl.md 依據欄的路徑(`specs/plans/<這次的 Plan>/ui/room.html`,或接在後面只寫檔名的 `game.html`)對到這次 Plan 裡的原型與部署檔;
    指到 specs/truth 或別次 Plan 的檔回傳 None(Truth 的元素要不要覆蓋,看變更清單)。"""
    token = token.strip()
    marker = f"{package_name}/"
    if marker in token:
        token = token.split(marker, 1)[1]
    elif token.startswith("specs/"):
        return None
    if token in anchors and not token.startswith(TRUTH + "/"):
        return token
    if previous and "/" in previous and "/" not in token:
        sibling = previous.rsplit("/", 1)[0] + "/" + token
        if sibling in anchors:
            return sibling
    return None


def dsl_required(dsl_files: list[Path], package_name: str, anchors: dict[str, set[str]]) -> set[tuple[str, str]]:
    """回傳各 dsl.md「介面來源」表裡,來源是「正式」的列點名、在這次 Plan 的原型與部署檔裡找得到的元素。
    依據欄裡反引號寫的規格檔是這一列的檔;整列反引號裡的字串依序試原樣、`operations.<字串>`、`[data-state="<字串>"]`,
    在那些檔裡找得到的就是點名的元素。"""
    required: set[tuple[str, str]] = set()
    for dsl in dsl_files:
        in_table = False
        for line in read_text(dsl).splitlines():
            if line.startswith("## "):
                in_table = line.strip() == "## 介面來源"
                continue
            cells = table_cells(line) if in_table else None
            if not cells or len(cells) < 3 or cells[1] != "正式":
                continue
            files: list[str] = []
            previous: str | None = None
            for token in BACKTICK.findall(cells[2]):
                resolved = resolve_spec_path(token, anchors, package_name, previous)
                if resolved:
                    files.append(resolved)
                    previous = resolved
            tokens = BACKTICK.findall(" | ".join(cells))
            for file in files:
                for token in tokens:
                    for candidate in (token, f"operations.{token}", f'[data-state="{token}"]'):
                        if candidate in anchors[file] and named_anchor(candidate):
                            required.add((file, candidate))
                            break
    return required


def split_references(text: str) -> list[str]:
    """以括號與反引號外的 `;` 切開一行裡的各個引用。"""
    parts, current, depth, in_code = [], "", 0, False
    for char in text:
        if char == "`":
            in_code = not in_code
        elif not in_code and char in OPEN:
            depth += 1
        elif not in_code and char in CLOSE:
            depth = max(0, depth - 1)
        if char in ";;" and not in_code and depth == 0:
            parts.append(current.strip())
            current = ""
        else:
            current += char
    if current.strip():
        parts.append(current.strip())
    return parts


def anchor_tokens(text: str) -> list[str]:
    """取出錨點區裡括號以外的反引號字串;括號裡的是欄位或補充說明,不當錨點。"""
    tokens, current, depth, in_code = [], "", 0, False
    for char in text:
        if char == "`":
            if in_code and depth == 0:
                tokens.append(current)
            in_code, current = not in_code, ""
        elif in_code:
            current += char
        elif char in OPEN:
            depth += 1
        elif char in CLOSE:
            depth = max(0, depth - 1)
    return tokens


def resolve_file(name: str, anchors: dict[str, set[str]], previous: str | None) -> str | None:
    """把引用裡的檔名對到規格檔(Truth 的寫 `specs/truth/…`,Plan 的寫相對於 Plan 的路徑);只寫檔名時以結尾比對,同資料夾的簡寫沿用上一個檔的資料夾。"""
    if name in anchors:
        return name
    matches = [key for key in anchors if key.endswith("/" + name)]
    if previous and "/" in previous:
        sibling = previous.rsplit("/", 1)[0] + "/" + name
        if sibling in anchors:
            return sibling
    return matches[0] if len(matches) == 1 else None


def expand(tokens: list[str], known: set[str]) -> list[tuple[str, bool]]:
    """把簡寫(`MatchStart`、`nickname-empty`)補成完整錨點;回傳 (錨點, 找不找得到)。"""
    result: list[tuple[str, bool]] = []
    previous = ""
    for token in tokens:
        candidates = [token]
        if previous.startswith('[data-state="'):
            candidates.append(f'[data-state="{token}"]')
        if "." in previous and not token.startswith(("#", ".", "[")):
            candidates.append(previous.rsplit(".", 1)[0] + "." + token)
        found = next((c for c in candidates if c in known or any(k.startswith(c + ".") for k in known)), None)
        result.append((found or token, found is not None))
        if found:
            previous = found
    return result


def code_path(text: str, must_contain: str = "") -> str | None:
    """回傳描述裡第一個以反引號寫出、看得出是檔案或資料夾的路徑;must_contain 有給時,路徑要含這個字(不分大小寫)。"""
    for token in BACKTICK.findall(text):
        if ("/" in token or re.search(r"\.\w+$", token)) and " " not in token and must_contain in token.lower():
            return token
    return None


def is_file_path(token: str) -> bool:
    """和 plan_scope.py 的 file_paths 同一套規則:長得像路徑、不是 @ 開頭的套件名稱、不以 / 結尾,含 / 或有副檔名或是 Dockerfile 這類檔名。"""
    token = token.strip()
    if token.startswith("@") or not PATH_LIKE.match(token) or token.endswith("/"):
        return False
    return "/" in token or bool(FILE_SUFFIX.search(token) or FILE_NAME.search(token))


def paren_end(text: str, start: int) -> int:
    """text[start] 是 ( 或 (,回傳對應的右括號之後的位置;沒有配對時回傳字串結尾。"""
    depth = 0
    for index in range(start, len(text)):
        if text[index] in "((":
            depth += 1
        elif text[index] in "))":
            depth -= 1
            if depth == 0:
                return index + 1
    return len(text)


def cited_paths(text: str) -> list[tuple[str, str]]:
    """🔴、🟢 描述裡出現在引用字句、卻加了反引號的路徑,回傳 [(路徑, 哪一種引用)]。引用字句有四種:
    「沿用」後面緊接的反引號清單;路徑後面緊接的括號裡寫「沿用」或「已由 T<編號> 寫好」;「… 已由 T<編號> 寫好」前面同一個子句;
    「會被 … 做到」之間,以及「做到」後面緊接的那一段括號。反引號路徑代表這個 phase 要改的檔,只引用的檔不加反引號。"""
    spans: list[tuple[int, int, str]] = []

    def clause_start(index: int) -> int:
        return max(text.rfind(ch, 0, index) for ch in CLAUSE_END + "((") + 1

    for match in CITE_REUSE.finditer(text):
        # 「沿用」後面緊接的反引號清單(以空白、、、與、和 分隔)
        end = match.end()
        listed = CITE_LIST.match(text, end)
        if listed:
            spans.append((end, listed.end(), "沿用 …"))
    for match in CITE_WRITTEN.finditer(text):
        spans.append((clause_start(match.start()), match.start(), "… 已由 T<編號> 寫好"))
    for match in CITE_DONE.finditer(text):
        if any(ch in match.group(1) for ch in ";;。"):
            continue
        end = match.end()
        if end < len(text) and text[end] in "((":
            end = paren_end(text, end)
        spans.append((match.start(), end, "會被 … 做到(…)"))
    found: list[tuple[str, str]] = []
    for match in BACKTICK.finditer(text):
        token = match.group(1).strip()
        if not is_file_path(token):
            continue
        kind = next((k for s, e, k in spans if s <= match.start() and match.end() <= e), None)
        rest = match.end()
        while rest < len(text) and text[rest] == " ":
            rest += 1
        if kind is None and rest < len(text) and text[rest] in "((":
            inside = text[rest:paren_end(text, rest)]
            if CITE_REUSE.search(inside) or CITE_WRITTEN.search(inside):
                kind = "路徑後面的括號寫沿用或已由 T<編號> 寫好"
        if kind and (token, kind) not in found:
            found.append((token, kind))
    return found


def named_paths(text: str) -> list[tuple[str, bool]]:
    """🔴、🟢 描述裡每個以反引號包起來、長得像路徑的字串(規則同 is_file_path),回傳 [(路徑, 後面是否緊接以「新檔」開頭的括號)];
    同一個路徑出現好幾次,每一次各自判斷。"""
    found: list[tuple[str, bool]] = []
    for match in BACKTICK.finditer(text):
        token = match.group(1).strip()
        if is_file_path(token):
            found.append((token, bool(NEW_FILE.match(text, match.end()))))
    return found


def expand_braces(token: str) -> list[str]:
    """把 `a/{b,c}.ts` 展開成 a/b.ts、a/c.ts;沒有大括號時原樣回傳。"""
    match = BRACES.search(token)
    if not match:
        return [token]
    result: list[str] = []
    for option in match.group(1).split(","):
        result += expand_braces(token[:match.start()] + option + token[match.end():])
    return result


def path_exists(repo: Path, token: str) -> bool:
    """token 是相對於 repo 的路徑,在 repo 的工作區存在時為真;含 * 的要至少對到一個,走出 repo(..)的一律為假。"""
    for pattern in expand_braces(token):
        if ".." in Path(pattern).parts or Path(pattern).is_absolute():
            return False
        if "*" in pattern:
            if any(True for _ in repo.glob(pattern)):
                return True
        elif (repo / pattern).exists():
            return True
    return False


def repo_files(repo: Path) -> dict[str, list[str]]:
    """repo 裡 git 追蹤或未被忽略的檔,依檔名分組;不是 git repo 或沒有 git 時回傳空的(只少了候選路徑的提示)。"""
    try:
        done = subprocess.run(["git", "-C", str(repo), "ls-files", "-co", "--exclude-standard", "-z"],
                              capture_output=True, text=True, encoding="utf-8", check=False)
    except OSError:
        return {}
    index: dict[str, list[str]] = {}
    if done.returncode == 0:
        for name in filter(None, done.stdout.split("\0")):
            index.setdefault(Path(name).name, []).append(name)
    return index


def scenario_lines(path: Path) -> set[int] | None:
    """回傳 .feature 裡每個 Scenario / Example / Scenario Outline 關鍵字所在的行號(官方 parser 的 location,含 Rule 底下的);
    檔案不存在或解析不了時回傳 None。"""
    if not path.is_file():
        return None
    try:
        document = Parser().parse(read_text(path))
    except Exception:  # gherkin 的語法錯誤種類很多,一律當成解析不了
        return None
    lines: set[int] = set()
    stack = list((document.get("feature") or {}).get("children", []))
    while stack:
        child = stack.pop()
        if "scenario" in child:
            lines.add(child["scenario"]["location"]["line"])
        elif "rule" in child:
            stack += child["rule"].get("children", [])
    return lines


def next_task_ids(previous: str | None) -> list[str]:
    """回傳緊接在 previous 之後可以出現的任務編號:下一個編號(不帶字尾或從 a 起拆),或同一個編號的下一個字尾。"""
    number = int(previous[1:4]) if previous else 0
    suffix = previous[4:] if previous else ""
    allowed = []
    if suffix and suffix < "z":
        allowed.append(f"T{number:03d}{chr(ord(suffix) + 1)}")
    allowed += [f"T{number + 1:03d}", f"T{number + 1:03d}a"]
    return allowed


def phase_kind(title: str) -> str:
    """phase 的種類:setup、feature(標題是 Feature File 路徑)、nfr、global 或 other。"""
    if FEATURE_TITLE.match(title):
        return "feature"
    if "Setup" in title:
        return "setup"
    if title.startswith("NFR 重構"):
        return "nfr"
    if title.startswith("全域測試區"):
        return "global"
    return "other"


def support_problems(repo: Path, cell: str) -> list[str]:
    """〈端點〉表「測試支援資料夾」那一格的問題:寫「無」開頭,或以反引號寫出以 / 結尾、--repo 裡存在、不在 specs/ 底下、不是專案根目錄的資料夾。"""
    if cell.startswith("無"):
        return []
    folders = BACKTICK.findall(cell)
    if not folders:
        return ["「測試支援資料夾」以反引號寫出這個 Endpoint 的 Step Definition 與測試支援檔所在的資料夾(例如 `backend/tests/`),"
                "沒有獨立的測試資料夾時寫「無」;/implement 只把這些資料夾底下沒點名的檔當成測試支援檔,其餘都當產品碼"]
    problems = []
    for folder in folders:
        clean = folder.strip().removeprefix("./")
        if not clean.endswith("/") or clean.strip("/") in ("", "."):
            problems.append(f"「測試支援資料夾」的 `{folder}` 要寫成從專案根目錄起、以 / 結尾的資料夾,不能是專案根目錄")
        elif clean.startswith("specs/"):
            problems.append(f"「測試支援資料夾」的 `{folder}` 在 specs/ 底下;寫 Step Definition 與測試支援檔所在的資料夾,規格檔不算")
        elif not (repo / clean).is_dir():
            problems.append(f"「測試支援資料夾」的 `{folder}` 在 --repo 找不到這個資料夾")
    return problems


def endpoint_name(text: str) -> str:
    """Endpoint 欄或表格第一欄去掉括號說明後的名稱。"""
    return re.split(r"[((]", text, maxsplit=1)[0].strip()


def plan_endpoints(plan: str) -> dict[str, str]:
    """回傳 plan.md〈端點盤點〉表的 E 編號 → 端點名稱(去掉括號說明)。"""
    result: dict[str, str] = {}
    in_section = False
    for line in plan.splitlines():
        if line.startswith("#"):
            in_section = "端點盤點" in line
            continue
        cells = table_cells(line) if in_section else None
        if cells and len(cells) >= 2 and re.fullmatch(r"E\d+", cells[0]):
            result[cells[0]] = endpoint_name(cells[1])
    return result


def plan_planners(plan: str) -> dict[str, set[str]]:
    """回傳 plan.md〈分析波段〉表的 E 編號 → 這個端點各步驟 Planner 欄的名稱(「、」分隔的每一支,或「無合適的 planner」)。"""
    result: dict[str, set[str]] = {}
    in_section = False
    for line in plan.splitlines():
        if line.startswith("#"):
            in_section = "分析波段" in line
            continue
        cells = table_cells(line) if in_section else None
        if cells and len(cells) >= 4 and re.fullmatch(r"S\d+", cells[1]):
            code = re.match(r"(E\d+)\b", cells[2])
            if code:
                result.setdefault(code.group(1), set()).update(x.strip() for x in cells[3].split("、") if x.strip())
    return result


def plan_design_docs(plan: str) -> tuple[dict[str, set[str]], list[str]]:
    """回傳 E 編號 → 它的設計文件(`specs/truth/design/…`),以及對不上的地方。
    〈分析波段〉Planner 是 design-plan 的步驟給出 S → E;Documentation 樹裡註解寫那個 S、design-plan 的檔就是它的產出。"""
    steps: dict[str, str] = {}
    in_section = False
    for line in plan.splitlines():
        if line.startswith("#"):
            in_section = "分析波段" in line
            continue
        cells = table_cells(line) if in_section else None
        if cells and len(cells) >= 4 and re.fullmatch(r"S\d+", cells[1]) and DESIGN_PLANNER in [x.strip() for x in cells[3].split("、")]:
            code = re.match(r"(E\d+)\b", cells[2])
            if code:
                steps[cells[1]] = code.group(1)
    outputs: dict[str, set[str]] = {}
    root, stack = None, []
    for line in plan.splitlines():
        if m := DOC_ROOT.match(line):
            root, stack = m.group(1), []
            continue
        m = DOC_ENTRY.match(line)
        if not m or root is None:
            continue
        depth = len(m.group(1)) // 4
        del stack[depth:]
        path = root + "".join(stack) + m.group(2)
        if m.group(2).endswith("/"):
            stack.append(m.group(2))
        out = DOC_OUTPUT.search(m.group(3))
        if out and out.group(2) == DESIGN_PLANNER:
            for step in out.group(1).split("、"):
                outputs.setdefault(step, set()).add(path)
    result: dict[str, set[str]] = {}
    problems: list[str] = []
    for step, code in sorted(steps.items()):
        paths = outputs.get(step, set())
        if not paths:
            problems.append(f"plan.md〈分析波段〉{step} 是 {code} 的 design-plan,Documentation 樹卻沒有註解寫 {step}、design-plan 的檔;補上它的產出 `{DESIGN_PREFIX}<端點短名>.md`")
        for path in sorted(paths):
            if not path.startswith(DESIGN_PREFIX) or not path.endswith(".md"):
                problems.append(f"plan.md 的 Documentation 樹把 `{path}` 寫成 {step} design-plan 的產出;設計文件在 `{DESIGN_PREFIX}` 底下、是 .md")
            else:
                result.setdefault(code, set()).add(path)
    for step in sorted(set(outputs) - set(steps)):
        problems.append(f"plan.md 的 Documentation 樹把 {'、'.join(sorted(outputs[step]))} 寫成 {step} design-plan 的產出,〈分析波段〉的 {step} 卻不是 design-plan,對不到 Endpoint")
    return result, problems


def design_item_problem(text: str, item: str) -> str | None:
    """設計文件 § 後的一項找不到時回傳原因:流程、模組、模式寫編號,類別寫名稱,其餘當段落名(某個標題的文字)。"""
    found = DESIGN_ITEM.match(item)
    if found:
        kind, name = found.groups()
        pattern = rf"(?<![\w]){re.escape(name)}(?![\w])"
        return None if re.search(pattern, text) else f"{kind}「{name}」在設計文件裡找不到"
    headings = [line.lstrip("#").strip() for line in text.splitlines() if line.startswith("#")]
    return None if any(item in heading for heading in headings) else f"「{item}」不是設計文件裡任何標題的文字;寫「流程 流N」「模組 模N」「模式 候N」「類別 <名稱>」或段落名"


def find_cycle(graph: dict[str, set[str]]) -> list[str] | None:
    """在「phase → 它要等的 phase」的圖裡找一個循環;沒有時回傳 None。"""
    state: dict[str, int] = {}
    stack: list[str] = []

    def visit(node: str) -> list[str] | None:
        state[node] = 1
        stack.append(node)
        for target in sorted(graph.get(node, ())):
            if state.get(target) == 1:
                return stack[stack.index(target):] + [target]
            if not state.get(target):
                cycle = visit(target)
                if cycle:
                    return cycle
        stack.pop()
        state[node] = 2
        return None

    for node in sorted(graph):
        if not state.get(node):
            cycle = visit(node)
            if cycle:
                return cycle
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tasks", required=True, type=Path, help="要檢查的 tasks.md 的路徑")
    parser.add_argument("--plan", required=True, type=Path, help="Plan 資料夾的路徑(spec.md、plan.md、truth-changes.md 所在的資料夾),例如 specs/plans/004-chat-after-start")
    parser.add_argument("--repo", type=Path, help="專案根目錄(底下有 specs/truth);省略時用 Plan 資料夾往上三層")
    parser.add_argument("--impact", type=Path, help="find_truth_impact.py --plan <Plan> --repo <專案根目錄> --from-changes 寫到 stdout 的 JSON 存成的檔;省略時「影響」這一項標為未檢查")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    if not args.tasks.is_file():
        print(f"錯誤: 找不到 {args.tasks}。--tasks 要給 tasks.md 的路徑。", file=sys.stderr)
        return 2
    if not (args.plan / "spec.md").is_file():
        print(f"錯誤: {args.plan} 底下沒有 spec.md。--plan 要給 Plan 資料夾(spec.md 所在的資料夾),例如 specs/plans/004-chat-after-start。", file=sys.stderr)
        return 2
    plan_dir = args.plan.resolve()
    repo = args.repo.resolve() if args.repo else plan_dir.parents[2] if len(plan_dir.parents) > 2 else plan_dir
    truth = repo / TRUTH
    if not truth.is_dir():
        print(f"錯誤: 找不到 {truth}。--repo 要給專案根目錄(底下有 specs/truth);Plan 不在 <專案根目錄>/specs/plans/ 底下時一定要給。", file=sys.stderr)
        return 2
    package_name = plan_dir.name
    numbered = re.match(r"\d+", package_name)
    if not numbered:
        print(f"錯誤: Plan 資料夾的名稱「{package_name}」不是以編號開頭(例如 004-chat-after-start),無法得知 Truth 標籤的 plan 前綴。--plan 要給 specify 建立的 Plan 資料夾。", file=sys.stderr)
        return 2
    prefix = numbered.group(0)
    plan_display = plan_dir.relative_to(repo).as_posix() if plan_dir.is_relative_to(repo) else package_name
    changes = read_changes(plan_dir)
    feature_files = read_features(plan_dir, truth, prefix, changes)
    if not feature_files:
        print(f"錯誤: {plan_dir / 'truth-changes.md'} 沒有登記任何 Feature File,{plan_dir / 'features' / 'acceptance'} 底下也沒有 .feature。"
              "tasks.md 以 Feature File 為 phase;還沒有就先跑 spec-by-example 與 dsl-refine。", file=sys.stderr)
        return 2

    required, anchors, message_schemas = collect(plan_dir, truth)
    dsl_files = sorted((truth / "features").glob("*/dsl.md")) + sorted((plan_dir / "features").rglob("dsl.md"))
    required |= dsl_required(dsl_files, package_name, anchors)
    # 清單在契約與資料檔登記的每一列都要覆蓋;登記的元素也算那個檔的錨點(被刪掉的元素已經不在檔裡)
    for row in changes:
        if row["path"].startswith(("contracts/", "data/")):
            name = f"{TRUTH}/{row['path']}"
            element = row["element"].strip().strip("`")
            anchors.setdefault(name, set()).add(element)
            required.add((name, element))
    docs = {name: read_text(plan_dir / name) for name in ("spec.md", "research.md", "plan.md") if (plan_dir / name).is_file()}
    spec_text = docs["spec.md"]
    violations: dict[str, list[dict]] = {check: [] for check in CHECKS}

    files_index: dict[str, list[str]] | None = None  # repo 裡依檔名分組的檔,完整路徑不過時才建

    def bad(check: str, line: int, text: str, reason: str) -> None:
        violations[check].append({"line": line, "text": text, "reason": reason})

    def check_reference(owner: str, number: int, mark: str, body: str, holder: dict) -> None:
        """檢查一行 ⚙ 或 📎 的每個引用,把 ⚙ 的錨點、§ 全檔 與 📎 的 spec.md 編號記到 holder。"""
        previous_file: str | None = None
        for reference in split_references(body):
            parsed = REFERENCE.match(reference)
            if not parsed:
                bad(C_ANCHOR, number, reference, f"{owner} 的 {mark} 引用沒有寫成 `檔案` § 錨點")
                continue
            name, anchor_text = parsed.groups()
            if mark == "📎":
                holder["clips"].append((name, anchor_text))
                doc = Path(name).name
                if doc == "spec.md":
                    holder["clip_ids"].update(SPEC_ID.findall(anchor_text))
                if doc in docs:
                    pattern = {"spec.md": SPEC_ID, "research.md": RESEARCH_ID, "plan.md": PLAN_ID}[doc]
                    for match in pattern.finditer(anchor_text):
                        found = {
                            "spec.md": lambda m: re.search(rf"\*\*{re.escape(m.group(1))}\*\*", docs[doc]),
                            "research.md": lambda m: re.search(rf"^## R{m.group(1)}\.", docs[doc], re.MULTILINE),
                            "plan.md": lambda m: re.search(rf"^\| Q{m.group(1)} \|", docs[doc], re.MULTILINE),
                        }[doc](match)
                        if not found:
                            bad(C_CLIP, number, reference, f"{owner} 引用的 {match.group(0)} 在 {doc} 裡找不到")
                continue
            resolved = resolve_file(name, anchors, previous_file)
            if not resolved:
                bad(C_GEAR, number, reference, f"{owner} 的 ⚙ 指到 `{name}`,{truth} 與 {plan_dir} 裡都沒有這個規格檔;Truth 的檔寫成 `{TRUTH}/…`,Plan 的檔寫成相對於 Plan 資料夾的路徑(`ui/…`)")
                continue
            if "/" in name and name != resolved:
                bad(C_GEAR, number, reference, f"{owner} 的 ⚙ 把 `{resolved}` 寫成 `{name}`;Truth 的檔寫成從專案根目錄起的完整路徑,Plan 的檔寫成相對於 Plan 資料夾的路徑")
            previous_file = resolved
            if anchor_text.strip().startswith("全檔"):
                holder["whole"].add(resolved)
                continue
            tokens = anchor_tokens(anchor_text)
            if not tokens:
                bad(C_GEAR, number, reference, f"{owner} 的 ⚙ 在 § 後面沒有任何用反引號標出的錨點")
            for anchor, ok in expand(tokens, anchors[resolved]):
                if ok:
                    holder["gear"].add((resolved, anchor))
                else:
                    bad(C_GEAR, number, reference, f"{owner} 的 ⚙ 錨點 `{anchor}` 在 `{resolved}` 裡找不到")

    lines = read_text(args.tasks).splitlines()
    tasks: dict[str, dict] = {}
    order: list[str] = []
    phases: list[dict] = []
    endpoint_rows: list[tuple[int, list[str]]] = []
    endpoint_heading: int | None = None
    impact_rows: list[tuple[int, list[str]]] = []
    impact_heading: int | None = None
    calls_line: tuple[int, str] | None = None
    matrix_heading: int | None = None
    matrix_rows: list[tuple[int, list[str]]] = []
    impact_summary: tuple[int, int] | None = None
    unresolved_summary: tuple[int, int] | None = None
    unresolved_lines: list[tuple[int, str, str]] = []
    section = ""
    current: str | None = None
    for number, line in enumerate(lines, start=1):
        heading = PHASE_HEADING.match(line)
        if heading:
            title = heading.group(2).strip()
            feature = FEATURE_TITLE.match(title)
            phases.append({
                "number": int(heading.group(1)), "title": title, "line": number, "kind": phase_kind(title),
                "feature": feature.group(1) if feature else None, "fields": {}, "gear": set(), "whole": set(),
                "clip_ids": set(), "clips": [], "marks": set(), "tasks": [], "checkpoint": None, "nfr_rows": [],
                "gear_none": None, "gear_lines": 0,
            })
            section, current = "phase", None
            continue
        if line.startswith("## "):
            section = {"## 端點": "endpoints", "## 影響": "impact"}.get(line.strip(), "other")
            if section == "endpoints":
                endpoint_heading = number
            if section == "impact":
                impact_heading = number
            current = None
            continue
        if section == "endpoints":
            call = CALLS.match(line)
            if call:
                calls_line = (number, call.group(1).strip())
            if line.strip() == MATRIX_HEADING:
                matrix_heading = number
            cells = table_cells(line)
            if cells and matrix_heading is not None:
                matrix_rows.append((number, cells))
            elif cells and cells[0] != "Endpoint":
                endpoint_rows.append((number, cells))
            continue
        if section == "impact":
            cells = table_cells(line)
            if cells and not cells[0].startswith("被波及的 Feature File"):
                impact_rows.append((number, cells))
            summary_line = IMPACT_SUMMARY.match(line.strip())
            if summary_line:
                impact_summary = (number, int(summary_line.group(1)))
            unresolved_line = IMPACT_UNRESOLVED.match(line.strip())
            if unresolved_line:
                unresolved_summary = (number, int(unresolved_line.group(1)))
            item = IMPACT_UNRESOLVED_ITEM.match(line.strip())
            if item and unresolved_summary:
                unresolved_lines.append((number, bare(item.group(1)), bare(item.group(2))))
            continue
        if section != "phase":
            continue
        phase = phases[-1]
        task = TASK_LINE.match(line)
        if task:
            current = "T" + task.group(1)
            if current in tasks:
                bad(C_IDS, number, line[:60], f"{current} 重複出現")
            rest = task.group(2)
            tags = LEADING_TAGS.match(rest)
            if tags:
                rest = rest[tags.end():]
            step = STEP.match(rest)
            tasks[current] = {
                "line": number, "text": line, "tags": tags.group(1).strip() if tags else None,
                "step": STEP_NAMES[step.group(1)] if step else None, "phase": phase,
                "gear": set(), "whole": set(), "clip_ids": set(), "clips": [], "flask": None,
            }
            phase["tasks"].append(current)
            order.append(current)
            continue
        sub = TASK_SUB.match(line)
        if sub and current:
            mark, body = sub.groups()
            if mark == "🧪":
                tasks[current]["flask"] = (number, body)
            elif mark == "⚙" and body.strip().startswith("無"):
                bad(C_FIELDS, number, line.strip()[:60], f"{current} 在任務層寫了 ⚙ 無;`⚙ 無(<理由>)` 只寫在 phase 層,任務沒有規格元素就不寫 ⚙")
            else:
                check_reference(current, number, mark, body, tasks[current])
            continue
        if line.strip() and not line.startswith((" ", "\t")):
            current = None
        field = PHASE_FIELD.match(line)
        if field:
            phase["fields"][field.group(1)] = (number, field.group(2).strip())
            continue
        sub = PHASE_SUB.match(line)
        if sub:
            mark, body = sub.groups()
            phase["marks"].add(mark)
            if mark == "⚙":
                phase["gear_lines"] += 1
                if body.strip().startswith("無"):
                    none = GEAR_NONE.match(body.strip())
                    if none:
                        phase["gear_none"] = (number, none.group(1))
                    else:
                        bad(C_FIELDS, number, line.strip()[:60], f"Phase {phase['number']} 的 ⚙ 無 要寫成 `⚙ 無(<理由>)`,括號裡寫為什麼沒有規格檔(例如 plan.md〈分析波段〉E1 是「{NO_PLANNER}」)")
                    continue
            check_reference(f"Phase {phase['number']} 的 phase 層", number, mark, body, phase)
            continue
        if CHECKPOINT.match(line):
            phase["checkpoint"] = number
            continue
        if phase["kind"] == "nfr":
            cells = table_cells(line)
            if cells and len(cells) >= 3 and cells[0] != "NFR":
                phase["nfr_rows"].append((number, cells))

    # 任務編號:依數字排序後檢查連號;檔案裡的先後不限
    previous: str | None = None
    for index, task_id in enumerate(sorted(order, key=lambda t: (int(t[1:4]), t[4:])), start=1):
        allowed = next_task_ids(previous)
        if task_id not in allowed:
            bad(C_IDS, tasks[task_id]["line"], task_id, f"編號排序後第 {index} 個應該是 {' 或 '.join(allowed)},實際是 {task_id};編號要從 T001 起不跳號,補的任務從最大編號 +1 起取號")
            break
        previous = task_id

    # 步驟標記、🧪、紅綠寫出的檔
    allowed_steps = {"setup": {None}, "feature": {"red", "green", "refactor", "remove"}, "nfr": {"nfr"}, "global": {"measure"}}
    step_label = {None: "不標步驟", "red": "🔴 /bdd Red", "green": "🟢 /bdd Green", "refactor": "🔵 /bdd Refactor", "remove": "🗑 移除", "nfr": "🔵 NFR 重構", "measure": "📏 量測"}
    phase_label = {"setup": "Setup", "feature": "Feature File phase", "nfr": "NFR 重構 phase", "global": "全域測試區"}
    measured: set[str] = set()
    for task_id in order:
        info = tasks[task_id]
        kind = info["phase"]["kind"]
        if info["tags"]:
            bad(C_STEP, info["line"], info["text"][:60], f"{task_id} 寫了 {info['tags']};任務列是 `T<編號> <步驟>:描述`,故事寫在 phase 的 **Story**,不寫 [US1]、[G]、[P]")
        allowed = allowed_steps.get(kind)
        if allowed is None:
            if info["step"] is None:
                bad(C_STEP, info["line"], info["text"][:60], f"{task_id} 沒有標步驟,但不在 Setup;不標步驟的只限 Setup 的工具鏈設定、原樣複製規格檔、CI 設定")
        elif info["step"] not in allowed:
            names = "、".join(step_label[s] for s in step_label if s in allowed)
            bad(C_STEP, info["line"], info["text"][:60], f"{task_id} 是「{step_label[info['step']]}」,但{phase_label[kind]}只放 {names}")
        if info["step"] == "measure":
            if not info["flask"]:
                bad(C_FLASK, info["line"], info["text"][:60], f"{task_id} 是 📏 量測,底下沒有 🧪 指到 spec.md 的 SC、NFR")
            else:
                flask_line, body = info["flask"]
                parsed = REFERENCE.match(body.strip())
                ids = MEASURE_ID.findall(parsed.group(2)) if parsed else []
                if not parsed or Path(parsed.group(1)).name != "spec.md" or not ids:
                    bad(C_FLASK, flask_line, body[:60], f"{task_id} 的 🧪 要寫成 `spec.md` § SC-編號 / NFR-編號")
                for item in ids:
                    if not re.search(rf"\*\*{item}\*\*", spec_text):
                        bad(C_FLASK, flask_line, body[:60], f"{task_id} 的 🧪 引用 {item},spec.md 裡沒有這一條")
                measured.update(ids)
        elif info["flask"]:
            bad(C_FLASK, info["flask"][0], info["flask"][1][:60], f"{task_id} 不是 📏 量測,不寫 🧪;Feature File 由 phase 標題決定,案例由 Runner 執行")
        if info["step"] == "red" and not code_path(info["text"], "step"):
            bad(C_GREEN_FILE, info["line"], task_id, f"{task_id} 的描述沒有用反引號寫出 Step Definition 檔路徑(路徑含 step);寫成「在 `<Step Definition 檔路徑>` 寫這個檔的 Step Definition」")
        if info["step"] == "green" and not code_path(info["text"]):
            bad(C_GREEN_FILE, info["line"], task_id, f"{task_id} 的描述沒有用反引號寫出要改的實作檔;寫成「在 `<實作檔路徑>` 讓這個檔全綠」")
        if info["step"] == "remove" and not code_path(info["text"]):
            bad(C_GREEN_FILE, info["line"], task_id, f"{task_id} 的描述沒有用反引號寫出要刪的 Step Definition 檔或實作檔;寫成「刪掉 `<檔案路徑>` 裡…」")
        if info["step"] in ("red", "green"):
            cited = cited_paths(info["text"])
            if cited:
                listed = "、".join(f"`{path}`({kind})" for path, kind in cited)
                bad(C_CITE, info["line"], task_id, f"{task_id} 在引用的字句裡用反引號寫了 {listed};反引號路徑代表這個 phase 要改的檔,"
                    "只引用、不改的檔寫成「沿用 T<編號>」、任務編號,或不加反引號的檔名")
            missing = [token for token, new_file in named_paths(info["text"]) if not new_file and not path_exists(repo, token)]
            if missing:
                if files_index is None:
                    files_index = repo_files(repo)
                hints = []
                for token in dict.fromkeys(missing):
                    same = [c for c in files_index.get(Path(token).name, []) if c != token]
                    near = sorted([c for c in same if c.endswith("/" + token)] or same, key=lambda c: (c.startswith("specs/plans/"), c))
                    more = f" 等 {len(near)} 個" if len(near) > 3 else ""
                    hints.append(f"`{token}`" + (f"(--repo 裡同檔名的有 {'、'.join(f'`{c}`' for c in near[:3])}{more})" if near else ""))
                bad(C_PATH, info["line"], task_id, f"{task_id} 的 {'、'.join(hints)} 在 --repo 找不到;反引號路徑要寫成從專案根目錄起的完整路徑"
                    "(例如 `specs/truth/features/backend/dsl.md`、`backend/features/steps/對局/猜測結果.py`),"
                    "這個 phase 才新增的檔在路徑後面緊接標 `(新檔)`;只引用、不改的檔不加反引號")

    # Feature File 與 phase
    for data in feature_files.values():
        data["auto"] = data["scope_pickles"] - data["scope_manual"]
    manual_only = sorted(path for path, data in feature_files.items() if data["scope_pickles"] and not data["auto"] and not data["deletes"])
    untagged = sorted(path for path, data in feature_files.items() if data["scope"] == "partial" and not data["scope_pickles"]
                      and any(r["action"] != "DELETE" for r in data["rows"]))
    for path in untagged:
        bad(C_FEATURE_PHASE, 0, path, f"清單登記了這個檔的 ADD 或 MODIFY,檔裡卻沒有任何帶 @{prefix}- 標籤的 Example,看不出這次要做哪幾個;回 dsl-refine 替這次新增或修改的 Example 加上這次迭代的標籤")
    need_phase = {path for path, data in feature_files.items() if data["auto"] or data["deletes"]}
    feature_phases: dict[str, dict] = {}
    for index, phase in enumerate(phases, start=1):
        if phase["number"] != index:
            bad(C_FEATURE_PHASE, phase["line"], f"Phase {phase['number']}", f"這是第 {index} 個 phase,編號應該是 Phase {index};phase 編號照位置從 1 起連號")
        if phase["kind"] == "other":
            bad(C_FEATURE_PHASE, phase["line"], phase["title"][:60], "phase 標題要是 Setup、`features/<端點>/<檔名>.feature`、NFR 重構或全域測試區其中一種")
        path = phase["feature"]
        if not path:
            continue
        if path not in feature_files:
            where = f"{plan_dir / 'features' / 'acceptance'} 裡沒有這個檔" if path.startswith(ACCEPTANCE) else "truth-changes.md 沒有登記這個檔;這次沒有改到的 Truth Feature File 不排 phase,有改到就回 dsl-refine 登記"
            bad(C_FEATURE_PHASE, phase["line"], path, f"`{path}` 不在這次的範圍:{where}")
        elif path in manual_only and (not phase["tasks"] or any(tasks[t]["step"] != "remove" for t in phase["tasks"])):
            bad(C_FEATURE_PHASE, phase["line"], path, f"`{path}` 這次範圍的 {feature_files[path]['scope_pickles']} 個 Scenario 都帶 @人工,不排 🔴🟢🔵,由 /implement 的完成報告列為待人工驗證;"
                "它的 Rule 留下孤兒句型時 phase 只排 🗑 移除,沒有就不排 phase")
        if path in feature_phases:
            bad(C_FEATURE_PHASE, phase["line"], path, f"`{path}` 已經有 Phase {feature_phases[path]['number']};一個 Feature File 只排一個 phase")
        else:
            feature_phases[path] = phase
    for path in sorted(need_phase - set(feature_phases)):
        data = feature_files[path]
        what = f"這次範圍有 {data['auto']} 個可自動執行的 Scenario" if data["auto"] else f"清單有 {len(data['deletes'])} 列 DELETE"
        source = "Plan 的 acceptance" if path.startswith(ACCEPTANCE) else "truth-changes.md 登記了這個 Feature File"
        bad(C_FEATURE_PHASE, 0, path, f"{source},{what},卻沒有標題是 `{path}` 的 phase")
    rank = {"setup": 0, "nfr": 3, "global": 4}
    highest = -1
    for phase in phases:
        if phase["kind"] == "feature":
            value = 2 if phase["feature"].startswith("features/acceptance/") else 1
        else:
            value = rank.get(phase["kind"], -1)
        if value < 0:
            continue
        if value < highest:
            bad(C_FEATURE_PHASE, phase["line"], phase["title"][:60], "phase 的先後要是 Setup、端點的 Feature File、`features/acceptance/` 的 Feature File、NFR 重構、全域測試區")
        highest = max(highest, value)

    # 三個任務、移除任務與範圍
    for phase in phases:
        if phase["kind"] != "feature":
            continue
        data = feature_files.get(phase["feature"])
        ids = phase["tasks"]
        steps = [tasks[t]["step"] for t in ids]
        removes = [t for t in ids if tasks[t]["step"] == "remove"]
        bdd = [t for t in ids if tasks[t]["step"] != "remove"]
        bdd_steps = [tasks[t]["step"] for t in bdd]
        listed = "、".join(f"{t} {step_label[s]}" for t, s in zip(ids, steps)) or "空的"
        need_triple = bool(data["auto"]) if data else bool(bdd)
        if need_triple and (not bdd or len(bdd) % 3 or any(bdd_steps[i:i + 3] != ["red", "green", "refactor"] for i in range(0, len(bdd), 3))):
            bad(C_TRIPLE, phase["line"], phase["title"][:60], f"Phase {phase['number']} 的任務是 {listed};🗑 移除以外要是一組以上依序的 🔴 /bdd Red、🟢 /bdd Green、🔵 /bdd Refactor")
        elif not need_triple and bdd:
            bad(C_TRIPLE, phase["line"], phase["title"][:60], f"Phase {phase['number']} 的任務是 {listed};清單在這個檔只有 DELETE,沒有這次要走紅綠燈的 Scenario,只排 🗑 移除")
        else:
            for i in range(0, len(bdd), 3):
                group = bdd[i:i + 3]
                if any(len(t) != 4 for t in group):
                    bad(C_TRIPLE, tasks[group[0]]["line"], "、".join(group), "Feature File phase 的 🔴🟢🔵 不帶字尾")
                elif [int(t[1:]) for t in group] != [int(group[0][1:]) + k for k in range(3)]:
                    bad(C_TRIPLE, tasks[group[0]]["line"], "、".join(group), "同一組 🔴🟢🔵 的編號要連續")
        if not data:
            continue
        if data["deletes"] and not removes:
            names = "、".join(r["element"] for r in data["deletes"])
            bad(C_REMOVE, phase["line"], phase["title"][:60], f"清單在這個檔有 DELETE({names}),Phase {phase['number']} 卻沒有 🗑 移除任務;排一個,寫出要刪的 Step Definition 檔與不再需要的實作")
        elif removes and not data["deletes"] and not any(r["action"] == "MODIFY" for r in data["rows"]) and not any(
                row["action"] == "DELETE" and DSL_PATH.match(row["path"]) and name == f"{TRUTH}/{row['path']}" and row["element"] in text
                for row in changes for name, text in phase["clips"] + [c for t in ids for c in tasks[t]["clips"]]):
            bad(C_REMOVE, tasks[removes[0]]["line"], removes[0], f"{removes[0]} 是 🗑 移除,但清單在 `{phase['feature']}` 沒有 DELETE 或 MODIFY 的列,這個 phase 的 📎 也沒有寫到 dsl.md 的 DELETE;"
                "要刪既有行為先回 specify 補 CH、由 dsl-refine 改 Truth 並登記")
        if phase["feature"].startswith(ACCEPTANCE):
            continue
        if "範圍" not in phase["fields"]:
            bad(C_SCOPE, phase["line"], phase["title"][:60], f"Phase {phase['number']} 沒有 **範圍** 欄位;照抄清單在這個檔的每一列,寫成「動作 元素」,多列用;分隔")
            continue
        line_no, value = phase["fields"]["範圍"]
        for row in data["rows"]:
            if f"{row['action']} {row['element']}" not in value:
                bad(C_SCOPE, line_no, value[:60], f"範圍少了清單第 {row['line']} 行的「{row['action']} {row['element']}」;照抄清單的動作與元素")
        count = len(SCOPE_ITEM.findall(value))
        if count != len(data["rows"]):
            bad(C_SCOPE, line_no, value[:60], f"範圍寫了 {count} 項,清單在 `{phase['feature']}` 有 {len(data['rows'])} 列;一列一項,不多不少")

    # 〈端點〉表
    rows: dict[str, dict] = {}
    if endpoint_heading is None:
        bad(C_ENDPOINT_TABLE, 0, "## 端點", "沒有 `## 端點` 表;放在 Format 之後、Phase 1 之前,一個 Endpoint 一列")
    elif phases and endpoint_heading > phases[0]["line"]:
        bad(C_ENDPOINT_TABLE, endpoint_heading, "## 端點", "`## 端點` 表要放在第一個 phase 之前")
    planned = plan_endpoints(docs.get("plan.md", ""))
    planners = plan_planners(docs.get("plan.md", ""))
    for number, cells in endpoint_rows:
        if len(cells) not in (4, 5):
            bad(C_ENDPOINT_TABLE, number, cells[0][:60], f"〈端點〉表每一列要有 5 欄(Endpoint、`features/` 資料夾、資料夾 Runner、回歸、測試支援資料夾),這一列有 {len(cells)} 欄")
            continue
        if len(cells) == 4:  # 舊格式少了測試支援資料夾:只報這一欄,其餘照常檢查
            bad(C_ENDPOINT_TABLE, number, cells[0][:60], "〈端點〉表每一列要有 5 欄(Endpoint、`features/` 資料夾、資料夾 Runner、回歸、測試支援資料夾),"
                "這一列有 4 欄;補上「測試支援資料夾」,照專案現有的檔寫 Step Definition 與測試支援檔所在的資料夾,分不出來時寫「無」")
            cells = [*cells, None]
        name, folder_cell, own, regression, support = cells
        for reason in support_problems(repo, support) if support is not None else []:
            bad(C_ENDPOINT_TABLE, number, name, reason)
        folder = folder_cell.strip("`").rstrip("/")
        commands = BACKTICK.findall(own)
        rows[name] = {"folder": folder, "own": commands}
        if folder == "acceptance":
            if name != "跨端點":
                bad(C_ENDPOINT_TABLE, number, name, "`acceptance/` 那一列的 Endpoint 寫「跨端點」")
        else:
            code = re.match(r"(E\d+)\s+(.+)$", name)
            if not code:
                bad(C_ENDPOINT_TABLE, number, name, "Endpoint 要寫成 `E<編號> <端點名稱>`,照 plan.md〈端點盤點〉")
            elif planned and planned.get(code.group(1)) != code.group(2).strip():
                bad(C_ENDPOINT_TABLE, number, name, f"plan.md〈端點盤點〉的 {code.group(1)} 是「{planned.get(code.group(1), '沒有這個編號')}」,〈端點〉表寫「{code.group(2).strip()}」")
        if len(commands) != 1:
            bad(C_ENDPOINT_TABLE, number, name, "「資料夾 Runner」欄要以反引號寫出一行可以直接執行的指令")
        else:
            ending = f"{plan_display}/features/acceptance" if folder == "acceptance" else f"{TRUTH}/features/{folder}"
            if "not @人工" not in commands[0]:
                bad(C_ENDPOINT_TABLE, number, name, "「資料夾 Runner」的指令要帶 `--tags \"not @人工\"` 排除人工案例")
            if not commands[0].rstrip().endswith(ending):
                bad(C_ENDPOINT_TABLE, number, name, f"「資料夾 Runner」的指令要以 `{ending}` 的完整路徑結尾,只跑這個資料夾")
        if folder == "acceptance":
            if not regression.startswith("無"):
                bad(C_ENDPOINT_TABLE, number, name, "`acceptance/` 那一列的「回歸」寫「無」與原因;各次迭代的 acceptance 只在那次迭代的 Acceptance Gate 跑,不進回歸")
        else:
            if regression.startswith("無") or not BACKTICK.findall(regression):
                bad(C_ENDPOINT_TABLE, number, name, f"「回歸」以反引號寫出跑這個端點 `{TRUTH}/features/{folder}` 全部 Feature File 的指令;Truth 是累積的,每個端點都有回歸")
            if "not @人工" in regression:
                bad(C_ENDPOINT_TABLE, number, name, "「回歸」不排除 @人工")
    folders = {feature_files[path]["folder"] for path in need_phase}
    for folder in sorted(folders - {row["folder"] for row in rows.values()}):
        bad(C_ENDPOINT_TABLE, 0, folder, f"features/{folder}/ 有這次要排 phase 的 Feature File,〈端點〉表卻沒有這個資料夾的列")

    # phase 欄位、📎 涵蓋 tag 行、Checkpoint
    spec_stories = set(re.findall(r"^###\s*使用者故事\s*(\d+)", spec_text, re.MULTILINE))
    lanes: dict[str, list[str]] = {}
    for phase in phases:
        title = phase["title"][:60]
        if phase["kind"] in ("nfr", "global"):
            if not phase["checkpoint"]:
                bad(C_CHECKPOINT, phase["line"], title, f"Phase {phase['number']} {phase['title']} 要寫 **Checkpoint**")
            continue
        if phase["kind"] != "feature":
            continue
        path = phase["feature"]
        data = feature_files.get(path)
        fields = phase["fields"]
        remove_only = bool(data) and not data["auto"]
        needed_fields = ["Endpoint"] + ([] if remove_only else ["Story"]) + ([] if data and data["scope"] == "deleted" else ["Runner"])
        for name in needed_fields:
            if name not in fields:
                bad(C_FIELDS, phase["line"], title, f"Phase {phase['number']} 沒有 **{name}** 欄位")
        if data and data["scope"] == "deleted" and "Runner" in fields:
            bad(C_FIELDS, fields["Runner"][0], title, f"`{path}` 整個檔被刪了,沒有 Runner 可以跑;拿掉 **Runner**,完成條件是此刻應綠範圍全綠")
        for mark in ("📎",) if remove_only else ("⚙", "📎"):
            if mark not in phase["marks"]:
                bad(C_FIELDS, phase["line"], title, f"Phase {phase['number']} 沒有 phase 層的 {mark}")
        if phase["gear_none"]:
            line_no, _reason = phase["gear_none"]
            if phase["gear_lines"] > 1:
                bad(C_FIELDS, line_no, title, f"Phase {phase['number']} 寫了 ⚙ 無,又寫了其他 ⚙;沒有規格檔只寫 `⚙ 無(<理由>)` 一行,有規格元素就拿掉 ⚙ 無")
            endpoint_value = fields.get("Endpoint", (0, ""))[1]
            folder = data["folder"] if data else ""
            if folder == "acceptance":
                codes = sorted(planned, key=lambda c: int(c[1:]))
                having = [c for c in codes if planners.get(c, set()) != {NO_PLANNER}]
                if not codes:
                    bad(C_FIELDS, line_no, title, f"Phase {phase['number']} 寫了 ⚙ 無,但 plan.md 沒有〈端點盤點〉,無法確認沒有規格檔;照 dsl.md 介面來源表正式欄的規格錨點寫 ⚙")
                elif having:
                    bad(C_FIELDS, line_no, title, f"Phase {phase['number']} 是跨端點的 phase,寫了 ⚙ 無,但 {'、'.join(having)} 在 plan.md〈分析波段〉指派了 planner(有規格檔);⚙ 寫這個檔的旅程用到的規格錨點")
            else:
                code = re.match(r"(E\d+)\b", endpoint_name(endpoint_value))
                assigned = planners.get(code.group(1), set()) if code else set()
                if not code:
                    bad(C_FIELDS, line_no, title, f"Phase {phase['number']} 寫了 ⚙ 無,但 Endpoint「{endpoint_name(endpoint_value)}」沒有 E 編號,無法對照 plan.md〈分析波段〉")
                elif not assigned:
                    bad(C_FIELDS, line_no, title, f"Phase {phase['number']} 寫了 ⚙ 無,但 plan.md〈分析波段〉沒有 {code.group(1)} 的步驟,無法確認它沒有規格檔")
                elif assigned != {NO_PLANNER}:
                    bad(C_FIELDS, line_no, title, f"Phase {phase['number']} 寫了 ⚙ 無,但 {code.group(1)} 在 plan.md〈分析波段〉指派了 {'、'.join(sorted(assigned - {NO_PLANNER}))}(有規格檔);⚙ 照 dsl.md 介面來源表正式欄的規格錨點寫")
        row = None
        if "Endpoint" in fields:
            line_no, value = fields["Endpoint"]
            row = rows.get(endpoint_name(value))
            if not row:
                bad(C_FIELDS, line_no, value[:60], f"Endpoint「{endpoint_name(value)}」不是〈端點〉表的任何一列")
            elif data and row["folder"] != data["folder"]:
                bad(C_FIELDS, line_no, value[:60], f"`{path}` 在 features/{data['folder']}/,但 Endpoint「{endpoint_name(value)}」那一列的資料夾是 {row['folder']}/")
            lanes.setdefault(endpoint_name(value), []).append(path)
        if "Story" in fields:
            line_no, value = fields["Story"]
            stories = set(STORY_ID.findall(value))
            if not stories:
                bad(C_FIELDS, line_no, value[:60], "Story 要寫 US<n>,橫跨幾個故事寫 `US1、US2`")
            for story in sorted(stories - spec_stories):
                bad(C_FIELDS, line_no, value[:60], f"Story 寫了 US{story},spec.md 沒有使用者故事 {story}")
            for story in sorted((data["stories"] if data else set()) - stories):
                bad(C_FIELDS, line_no, value[:60], f"`{path}` 有這次迭代 US{story} 的案例,Story 卻沒有寫 US{story}")
        if "Runner" in fields and row and data and data["scope"] != "deleted" and len(row["own"]) == 1:
            line_no, value = fields["Runner"]
            commands = BACKTICK.findall(value)
            base = row["own"][0].rstrip()
            inner = data["inner"]
            expected = {f"{base}/{inner}", f"{base}/{inner[:-len('.feature')]}"}
            if len(commands) != 1 or commands[0].strip() not in expected:
                bad(C_FIELDS, line_no, value[:60], f"Runner 要是〈端點〉表「資料夾 Runner」的指令接上這個檔的路徑:`{base}/{inner}`(可以不寫 .feature)")
        if data:
            missing = sorted(data["tag_ids"] - phase["clip_ids"])
            if missing:
                bad(C_CLIP_TAGS, phase["line"], title, f"`{path}` 這次迭代的 tag 有 {'、'.join(missing)},Phase {phase['number']} 的 📎 沒有列")
            basis = {part for r in data["rows"] for part in r["basis"] if SPEC_ID.fullmatch(part)}
            missing = sorted(basis - data["tag_ids"] - phase["clip_ids"])
            if missing:
                bad(C_CLIP_TAGS, phase["line"], title, f"清單在 `{path}` 的依據有 {'、'.join(missing)},Phase {phase['number']} 的 📎 沒有列")
        if path.startswith("features/acceptance/"):
            if not phase["checkpoint"]:
                bad(C_CHECKPOINT, phase["line"], title, f"跨端點的 Phase {phase['number']} 要寫 **Checkpoint**")
        elif phase["checkpoint"]:
            bad(C_CHECKPOINT, phase["checkpoint"], title, f"端點的 Feature File phase 不寫 **Checkpoint**,完成條件照 Format;Phase {phase['number']} 寫了")

    # 設計文件:Endpoint 的設計文件從 plan.md 查;有設計文件的 Endpoint,🔴🟢🔵 的 phase 引用它或寫 設計:無(理由)
    design_docs, design_problems = plan_design_docs(docs.get("plan.md", ""))
    for reason in design_problems:
        bad(C_DESIGN, 0, "plan.md", reason)
    for code, paths in sorted(design_docs.items()):
        for path in sorted(paths):
            if not (repo / path).is_file():
                bad(C_DESIGN, 0, path, f"plan.md 寫 {code} 的設計文件是 `{path}`,--repo 裡沒有這個檔;先跑 design-plan,或改正 plan.md 的 Documentation 樹")
    mapped = {path for paths in design_docs.values() for path in paths}
    for row in changes:
        if row["path"].startswith("design/") and f"{TRUTH}/{row['path']}" not in mapped:
            bad(C_DESIGN, 0, f"{row['path']} § {row['element']}"[:80], f"清單第 {row['line']} 行登記了 `{TRUTH}/{row['path']}`,plan.md〈分析波段〉卻沒有任何 design-plan 的步驟以它為產出,對不到 Endpoint;"
                "回 system-analysis 在波段表與 Documentation 樹補上那一步")
    design_cited = 0
    for phase in phases:
        if phase["kind"] != "feature":
            continue
        title = phase["title"][:60]
        value = phase["fields"].get("Endpoint", (phase["line"], ""))[1]
        code = re.match(r"(E\d+)\b", endpoint_name(value))
        own = design_docs.get(code.group(1), set()) if code else set()
        clips = list(phase["clips"]) + [clip for t in phase["tasks"] for clip in tasks[t]["clips"]]
        cited = set()
        for name, anchor_text in clips:
            if not name.startswith(DESIGN_PREFIX):
                continue
            cited.add(name)
            design_cited += 1
            if name not in own:
                where = f"{code.group(1)} 的設計文件是 {'、'.join(f'`{p}`' for p in sorted(own))}" if own else f"plan.md 沒有替 Endpoint「{endpoint_name(value)}」指派 design-plan"
                bad(C_DESIGN, phase["line"], title, f"Phase {phase['number']} 的 📎 引用 `{name}`,但 {where};📎 只引用這個 phase 的 Endpoint 的設計文件")
            if not (repo / name).is_file():
                bad(C_DESIGN, phase["line"], title, f"Phase {phase['number']} 的 📎 引用 `{name}`,--repo 裡沒有這個檔")
                continue
            text = read_text(repo / name)
            for item in [part.strip() for part in re.split(r"[、,,]", anchor_text) if part.strip()]:
                problem = design_item_problem(text, item)
                if problem:
                    bad(C_DESIGN, phase["line"], title, f"Phase {phase['number']} 的 📎 `{name}` § {item}:{problem}")
        none_field = phase["fields"].get("設計")
        if none_field:
            line_no, body = none_field
            if not own:
                bad(C_DESIGN, line_no, title, f"Phase {phase['number']} 寫了 **設計**,但這個 Endpoint 在 plan.md 沒有設計文件;拿掉這一行")
            elif not GEAR_NONE.match(body):
                bad(C_DESIGN, line_no, title, f"Phase {phase['number']} 的 **設計** 要寫成 `- **設計**:無(<理由>)`,括號裡寫這個 Feature File 為什麼不走設計裡任何流程")
            if cited:
                bad(C_DESIGN, line_no, title, f"Phase {phase['number']} 寫了 **設計**:無,📎 又引用了設計文件;二選一")
        elif own and not cited & own and feature_files.get(phase["feature"], {}).get("auto"):
            bad(C_DESIGN, phase["line"], title, f"Endpoint「{endpoint_name(value)}」的設計文件是 {'、'.join(f'`{p}`' for p in sorted(own))},Phase {phase['number']} 的 📎 卻沒有引用它;"
                "寫 `<設計文件>` § 這個檔走到的流程與模組,不走設計裡任何流程就在 phase 層寫 `- **設計**:無(<理由>)`")

    # 依賴矩陣:呼叫關係的每一組(消費端 → 提供端),消費端有 🔴🟢🔵 的 phase × 提供端有 phase 的檔,每一格都有交代
    depends: dict[str, list[str]] = {}
    graph: dict[str, set[str]] = {path: set() for path in feature_phases}
    for lane in lanes.values():
        for before, after in zip(lane, lane[1:]):
            graph.setdefault(after, set()).add(before)
    for path, phase in feature_phases.items():
        if "依賴" in phase["fields"]:
            line_no, value = phase["fields"]["依賴"]
            bad(C_DEPEND, line_no, value[:60], "phase 底下不寫 **依賴**;依賴寫在〈端點〉表下方的 `### 依賴矩陣`,一個消費端 phase 一列")
    codes = {name.split()[0]: name for name in lanes if re.match(r"E\d+\b", name)}
    table_codes = {name.split()[0] for name in rows if re.match(r"E\d+\b", name)}
    calls: list[tuple[str, str]] = []
    if calls_line is None:
        if len(table_codes) > 1:
            bad(C_DEPEND, endpoint_heading or 0, "呼叫關係", "〈端點〉表下方沒有「- **呼叫關係**:…」這一行;寫出哪個 Endpoint 的測試要靠哪個 Endpoint 的行為(`E1 → E2`,消費端 → 提供端),都沒有就寫「無」")
    else:
        line_no, value = calls_line
        calls = list(dict.fromkeys(CALL_PAIR.findall(value)))
        if not calls and not value.startswith("無"):
            bad(C_DEPEND, line_no, value[:60], "呼叫關係要寫成 `E1 → E2`(消費端 → 提供端),多組用、分隔;都沒有就寫「無」")
        for consumer, provider in calls:
            for code in (consumer, provider):
                if code not in table_codes:
                    bad(C_DEPEND, line_no, code, f"呼叫關係寫了 {code},〈端點〉表沒有這個 Endpoint")
            if consumer == provider:
                bad(C_DEPEND, line_no, f"{consumer} → {provider}", "呼叫關係的兩邊是同一個 Endpoint;同一個 Endpoint 依編號串行,不用寫")
    wanted_cells: dict[str, list[str]] = {}
    for consumer, provider in calls:
        providers = lanes.get(codes.get(provider, ""), [])
        for path in lanes.get(codes.get(consumer, ""), []):
            if any(tasks[t]["step"] != "remove" for t in feature_phases[path]["tasks"]) if path in feature_phases else False:
                wanted_cells.setdefault(path, [])
                wanted_cells[path] += [target for target in providers if target not in wanted_cells[path]]
    wanted_cells = {path: targets for path, targets in wanted_cells.items() if targets}
    if wanted_cells and not matrix_rows:
        bad(C_DEPEND, calls_line[0] if calls_line else 0, MATRIX_HEADING, f"呼叫關係底下沒有 `{MATRIX_HEADING}` 表;{len(wanted_cells)} 個消費端 phase 各一列,"
            "提供端這次範圍的每個 Feature File 一欄,每格填「依賴」或「不依賴:<理由>」")
    elif matrix_rows:
        header_line, header = matrix_rows[0]
        columns = [(BACKTICK.findall(cell) or [cell.strip()])[0] for cell in header[1:]]
        all_targets = list(dict.fromkeys(t for targets in wanted_cells.values() for t in targets))
        for column in columns:
            if column not in all_targets:
                bad(C_DEPEND, header_line, column[:80], f"依賴矩陣的欄 `{column}` 不是提供端這次有 phase 的 Feature File;欄只列呼叫關係裡提供端的 phase 標題路徑")
        for target in all_targets:
            if target not in columns:
                bad(C_DEPEND, header_line, target, f"依賴矩陣少了提供端 `{target}` 這一欄;提供端這次有 phase 的每個 Feature File 一欄")
        seen_rows: set[str] = set()
        for number, cells in matrix_rows[1:]:
            name = (BACKTICK.findall(cells[0]) or [cells[0].strip()])[0]
            if name not in wanted_cells:
                bad(C_DEPEND, number, name[:80], f"依賴矩陣的列 `{name}` 不是消費端有 🔴🟢🔵 的 phase;列只寫呼叫關係裡消費端的 phase 標題路徑,只有 🗑 的 phase 不寫")
                continue
            if name in seen_rows:
                bad(C_DEPEND, number, name, f"`{name}` 在依賴矩陣出現兩列;一個消費端 phase 一列")
            seen_rows.add(name)
            if len(cells) != len(header):
                bad(C_DEPEND, number, name, f"這一列有 {len(cells)} 欄,表頭有 {len(header)} 欄;格子裡不能有 |")
                continue
            for column, cell in zip(columns, cells[1:]):
                if column not in wanted_cells[name]:
                    if cell.strip() not in ("", "—", "-"):
                        bad(C_DEPEND, number, f"{name} × {column}"[:80], "這一格不在呼叫關係裡(這個消費端不靠這個提供端),寫「—」")
                    continue
                text = cell.strip()
                if CELL_NO.match(text):
                    continue
                if text.startswith("不依賴"):
                    bad(C_DEPEND, number, f"{name} × {column}"[:80], "「不依賴」後面要寫理由:`不依賴:<這個 phase 這次範圍的每個 Scenario 為什麼都走不到它定義的行為>`")
                elif CELL_YES.match(text):
                    depends.setdefault(name, []).append(column)
                    graph.setdefault(name, set()).add(column)
                else:
                    bad(C_DEPEND, number, f"{name} × {column}"[:80], f"這一格寫的是「{text[:30]}」;每一格以「依賴」或「不依賴:<理由>」開頭,不能留空")
        for name in wanted_cells:
            if name not in seen_rows:
                bad(C_DEPEND, header_line, name, f"依賴矩陣少了消費端 `{name}` 這一列;消費端有 🔴🟢🔵 的每個 phase 一列")
    cycle = find_cycle(graph)
    if cycle:
        bad(C_DEPEND, 0, " → ".join(cycle), "依賴矩陣填「依賴」的格加上同一個 Endpoint 依編號串行的先後形成循環,沒有一個 phase 能先開始")

    # 量測護欄:techstack.md 有這一段,每個 📏 的 📎 指到它、寫出判定者
    measure_tasks = [t for t in order if tasks[t]["step"] == "measure"]
    if measure_tasks:
        techstack = truth / "techstack.md"
        if not techstack.is_file() or not GUARD_HEADING.search(read_text(techstack)):
            bad(C_GUARD, 0, f"{TRUTH}/techstack.md", f"{techstack} 沒有 `## 量測護欄`;📏 量測的護欄與判定者照抄這一段,沒有就回 technical-research 補,不自己寫、不沿用前面 Plan 的 plan.md")
        for task_id in measure_tasks:
            info = tasks[task_id]
            if not any(name == f"{TRUTH}/techstack.md" and "量測護欄" in text for name, text in info["clips"]):
                bad(C_GUARD, info["line"], task_id, f"{task_id} 是 📏 量測,它的 📎 沒有寫 `{TRUTH}/techstack.md` § 量測護欄")
            if "判定者" not in info["text"]:
                bad(C_GUARD, info["line"], task_id, f"{task_id} 是 📏 量測,任務文字沒有寫「判定者:…」;照抄 techstack.md § 量測護欄的判定者")

    # 已交付 Plan 的 acceptance:設定裡還有它的路徑時,Setup 要有任務寫出那個檔與那個 Plan
    retire_found: dict[str, list[str]] = {}
    plans_root = repo / "specs" / "plans"
    setup_texts = [tasks[t]["text"] for p in phases if p["kind"] == "setup" for t in p["tasks"]]

    def retired(hit: str, plan_name: str) -> bool:
        """Setup 有任務寫出那個 Plan 的資料夾名稱,並以反引號寫出這個檔或它上層的資料夾。"""
        for text in setup_texts:
            if plan_name in text and any(hit == token or hit.startswith(token.rstrip("/") + "/") for token in BACKTICK.findall(text)):
                return True
        return False

    for spec in sorted(plans_root.glob("*/spec.md")) if plans_root.is_dir() else []:
        other = spec.parent
        if other.resolve() == plan_dir or not DELIVERED.search(read_text(spec).split("\n## ", 1)[0]):
            continue
        if not any((other / "features" / "acceptance").glob("*.feature")):
            continue
        needle = f"specs/plans/{other.name}/features/acceptance"
        done = subprocess.run(["git", "-C", str(repo), "-c", "core.quotepath=false", "grep", "-l", "-F", needle, "--", ".", ":(exclude)specs", ":(exclude)*.md"], capture_output=True, text=True, encoding="utf-8")
        if done.returncode not in (0, 1):
            continue
        for hit in sorted(filter(None, done.stdout.splitlines())):
            retire_found.setdefault(other.name, []).append(hit)
            if not retired(hit, other.name):
                bad(C_RETIRE, 0, hit, f"`{other.name}` 已交付,它的 acceptance 路徑 `{needle}` 還在 `{hit}`;Setup 排一個任務把它從 runner 設定移除、刪掉只給它用的步驟,"
                    f"任務文字要寫出 `{other.name}`,並以反引號寫出 `{hit}` 或它上層的資料夾")

    # NFR 判斷表
    spec_nfrs = sorted(set(re.findall(r"^\s*- \*\*(NFR-\d{3})\*\*", spec_text, re.MULTILINE)))
    spec_scs = sorted(set(re.findall(r"^\s*- \*\*(SC-\d{3})\*\*", spec_text, re.MULTILINE)))
    nfr_phases = [p for p in phases if p["kind"] == "nfr"]
    if spec_nfrs and not nfr_phases:
        bad(C_NFR, 0, "NFR 重構", f"spec.md 有 {len(spec_nfrs)} 條 NFR,tasks.md 卻沒有 `## Phase N: NFR 重構`")
    listed_tasks: set[str] = set()
    for phase in nfr_phases:
        seen: set[str] = set()
        for number, cells in phase["nfr_rows"]:
            nfr = re.match(r"(NFR-\d{3})", cells[0])
            if not nfr:
                continue
            seen.add(nfr.group(1))
            if not cells[1].strip():
                bad(C_NFR, number, nfr.group(1), f"{nfr.group(1)} 的判斷是空的;寫出有沒有缺口與證據")
            for task_id in ["T" + t for t in TASK_ID.findall(cells[2])]:
                listed_tasks.add(task_id)
                if task_id not in tasks:
                    bad(C_NFR, number, nfr.group(1), f"{nfr.group(1)} 的任務欄寫了 {task_id},但沒有這個任務")
                elif tasks[task_id]["step"] != "nfr":
                    bad(C_NFR, number, nfr.group(1), f"{nfr.group(1)} 的任務欄寫了 {task_id},它不是 🔵 NFR 重構")
                elif nfr.group(1) not in tasks[task_id]["clip_ids"]:
                    bad(C_NFR, tasks[task_id]["line"], task_id, f"{task_id} 補的是 {nfr.group(1)} 的缺口,它的 📎 卻沒有指到 {nfr.group(1)}")
        for nfr in spec_nfrs:
            if nfr not in seen:
                bad(C_NFR, phase["line"], nfr, f"NFR 判斷表沒有 {nfr} 這一列;每條 NFR 都寫出判斷與證據")
    for task_id in order:
        if tasks[task_id]["step"] == "nfr" and task_id not in listed_tasks:
            bad(C_NFR, tasks[task_id]["line"], task_id, f"{task_id} 是 🔵 NFR 重構,但不在 NFR 判斷表的任務欄")

    # SC、NFR 量測
    skipped: set[str] = set()
    skip_lines = [p["fields"]["不排量測的 SC、NFR"] for p in phases if p["kind"] == "global" and "不排量測的 SC、NFR" in p["fields"]]
    if not skip_lines:
        bad(C_SC, 0, "不排量測的 SC、NFR", "全域測試區沒有「- **不排量測的 SC、NFR**:…」這一行;每條都有量測時寫「無」")
    for line_no, value in skip_lines:
        for item in MEASURE_ID.findall(value):
            skipped.add(item)
            if not re.search(rf"\*\*{item}\*\*", spec_text):
                bad(C_SC, line_no, item, f"「不排量測的 SC、NFR」寫了 {item},spec.md 裡沒有這一條")
    for item in spec_scs + spec_nfrs:
        if item not in measured and item not in skipped:
            bad(C_SC, 0, item, f"{item} 沒有 📏 任務的 🧪 指到它,也不在「不排量測的 SC、NFR」那一行;排一個 📏,或寫進那一行並寫出理由")

    # dsl.md 的 MODIFY 與 DELETE:同一個端點某個 phase 的 📎 要寫出來
    dsl_rows = [(row, DSL_PATH.match(row["path"]).group(1)) for row in changes if DSL_PATH.match(row["path"]) and row["action"] != "ADD"]
    for row, folder in dsl_rows:
        owners_clips = [clip for path, phase in feature_phases.items() if feature_files.get(path, {}).get("folder") == folder
                        for clip in phase["clips"] + [c for t in phase["tasks"] for c in tasks[t]["clips"]]]
        target = f"{TRUTH}/{row['path']}"
        if not any(name == target and row["element"] in text for name, text in owners_clips):
            bad(C_DSL, 0, f"{row['path']} § {row['element']}", f"清單第 {row['line']} 行 {row['action']} 了 dsl.md 的既有定義,features/{folder}/ 卻沒有任何 phase 的 📎 寫 `{target}` § {row['element']};"
                "寫進第一個用到它的 phase,並在那個 phase 的 🔴 列出要跟著改的既有 Step Definition 檔")

    # 影響:by_file 每一列(清單外、定義改變的檔 × 來源變更)在〈影響〉表恰好一列,去處對得上;可能波及只核對摘要的檔數
    needed: dict[tuple, list[str]] = {}
    possible = 0
    extra: dict = {"orphans": [], "removed": [], "unresolved": [], "new": []}
    if args.impact:
        needed, possible, extra = read_impact(args.impact)
        own_phase = {p["feature"]: p for p in phases if p["kind"] == "feature" and any(tasks[t]["step"] == "green" for t in p["tasks"])}
        remove_texts = {p["number"]: [tasks[t]["text"] for t in p["tasks"] if tasks[t]["step"] == "remove"] for p in phases}
        phase_by_number = {p["number"]: p for p in phases}
        questions = set(re.findall(r"^\|\s*Q(\d+)\s*\|", docs.get("plan.md", ""), re.MULTILINE))
        seen_keys: dict[tuple, int] = {}
        example_lines: dict[str, set[int] | None] = {}  # 被波及的檔 → Example 關鍵字所在的行
        runnable: dict[str, int] = {}  # 清單外的被波及檔:扣掉 @人工 之後的 Scenario 數
        none_rows = [(n, c) for n, c in impact_rows if c and c[0] == "沒有"]
        if impact_heading is None:
            bad(C_IMPACT, 0, "## 影響", f"沒有 `## 影響` 表;放在〈端點〉表之後、Phase 1 之前,find_truth_impact 的 by_file 有 {len(needed)} 列要判讀,每列一行,沒有就寫一列「沒有」")
        else:
            if phases and impact_heading > phases[0]["line"]:
                bad(C_IMPACT, impact_heading, "## 影響", "`## 影響` 表要放在第一個 phase 之前")
            if not impact_rows:
                bad(C_IMPACT, impact_heading, "## 影響", "〈影響〉表沒有任何一列;by_file 是空的時寫一列「沒有」")
            if not impact_summary:
                bad(C_IMPACT, impact_heading, "可能波及", f"〈影響〉表下面沒有「可能波及:<N> 個檔(…),不逐列判讀」這一行;find_truth_impact 的 possible_files 有 {possible} 個檔")
            elif impact_summary[1] != possible:
                bad(C_IMPACT, impact_summary[0], "可能波及", f"摘要寫 {impact_summary[1]} 個檔,find_truth_impact 的 possible_files 有 {possible} 個")
        if none_rows and needed:
            bad(C_IMPACT, none_rows[0][0], "沒有", f"〈影響〉表寫「沒有」,但 find_truth_impact 的 by_file 有 {len(needed)} 列要判讀")
        for number, cells in impact_rows:
            if cells[0] == "沒有":
                continue
            if len(cells) != 5:
                bad(C_IMPACT, number, cells[0][:60], f"〈影響〉表每一列要有 5 欄(被波及的 Feature File、來自哪一列變更、類別、意思會變的 Rule、去處),這一列有 {len(cells)} 欄")
                continue
            feature, source, category, rules, target = cells
            hit = IMPACT_FEATURE.match(feature)
            origin = IMPACT_FROM.match(source)
            if not hit or not origin:
                bad(C_IMPACT, number, feature[:60], "前兩欄要寫成 `features/<端點>/<檔名>.feature` 與 `<Truth 檔>` § <元素>(照抄 by_file 的 feature 與 source)")
                continue
            key = (hit.group(1), bare(origin.group(1)), bare(origin.group(2)))
            if key in seen_keys:
                bad(C_IMPACT, number, feature[:60], f"和第 {seen_keys[key]} 行是同一個檔與同一列變更;一個檔 × 一列來源變更寫一列")
                continue
            seen_keys[key] = number
            if key not in needed:
                bad(C_IMPACT, number, feature[:60], "find_truth_impact 的 by_file 沒有這一列:清單登記的 Rule 由它自己那一列負責,可能波及只寫摘要,shared_sentences 與孤兒句型由 🗑 處理,都不進這張表;"
                    "檔名與來自哪一列變更要照抄 by_file")
                continue
            meaning = category.startswith("意思會變")
            data = feature_files.get(key[0])
            if data is None and key[0] not in runnable and (truth / key[0]).is_file():
                runnable[key[0]] = (lambda d: d["pickles"] - d["manual"])(read_feature(truth / key[0], prefix, True))
            auto = (data["pickles"] - data["manual"]) if data is not None else runnable.get(key[0])
            manual_check = category == MANUAL_CHECK or re.match(rf"^{MANUAL_CHECK}\s*[::]", category)
            if auto == 0 and category.startswith("跟著改實作"):
                bad(C_IMPACT, number, feature[:60], f"這個檔扣掉 @人工 之後沒有任何 Scenario(Runner 跑不到它),排進 phase 也跑不出測試、做不了突變;類別要寫 `{MANUAL_CHECK}`、去處寫 `{IMPACT_REPORT}`,"
                    f"由完成報告列出要人工驗證的案例;這一列寫「{category}」(讀過確認不受影響或意思會變的,照那兩類寫)")
                continue
            if meaning and rules.strip() in ("", "—", "-", "–"):
                bad(C_IMPACT, number, feature[:60], "類別是意思會變,「意思會變的 Rule」要寫出期望結果不再成立的 Rule「標題」")
            elif not meaning and rules.strip() not in ("—", "-", "–"):
                bad(C_IMPACT, number, feature[:60], f"類別不是意思會變,「意思會變的 Rule」寫 —,這一列寫「{rules}」")
            if manual_check:
                if auto != 0:
                    bad(C_IMPACT, number, feature[:60], f"類別是{MANUAL_CHECK},但這個檔扣掉 @人工 之後還有 {auto} 個 Scenario(Runner 跑得到);"
                        "判讀它是跟著改實作、意思會變還是不受影響" if auto is not None else
                        f"類別是{MANUAL_CHECK},但找不到 `{TRUTH}/{key[0]}`,算不出扣掉 @人工 之後的 Scenario 數")
                if target != IMPACT_REPORT:
                    bad(C_IMPACT, number, feature[:60], f"類別是{MANUAL_CHECK},去處要寫 `{IMPACT_REPORT}`(Runner 跑不到這個檔,不能排進 phase),這一列寫「{target}」")
            elif category.startswith("跟著改實作"):
                suffix = category[len("跟著改實作"):].strip()
                compatible = re.match(r"^[((]\s*相容擴充\s*[))]\s*[::]?\s*(.*)$", suffix)
                plain = re.match(r"^[::]\s*(.*)$", suffix)
                if not suffix or (plain and not plain.group(1).strip()):
                    bad(C_IMPACT, number, feature[:60], "類別是跟著改實作,要寫成「跟著改實作:<理由>」,寫出這個檔哪個 Example 斷言到被改掉的部分"
                        "(implement 會把這一列的來源變更改回舊行為,確認那個 Example 變紅)")
                elif not plain and not compatible:
                    bad(C_IMPACT, number, feature[:60], f"類別「{category}」要寫成 `跟著改實作:<理由>`,或 `跟著改實作(相容擴充):<理由>`")
                elif compatible and not compatible.group(1).strip():
                    bad(C_IMPACT, number, feature[:60], "類別是跟著改實作(相容擴充),要寫成「跟著改實作(相容擴充):<理由>」,"
                        "寫出實作改回舊行為時這個檔既有 Example 的斷言結果為什麼都不變")
                elif plain:
                    cited_lines = [int(n) for n in LINE_REF.findall(plain.group(1))]
                    if key[0] not in example_lines:
                        example_lines[key[0]] = scenario_lines(truth / key[0])
                    known = example_lines[key[0]]
                    if not cited_lines:
                        bad(C_IMPACT, number, feature[:60], "類別是跟著改實作,理由要寫出斷言到改掉部分的那個 Example 在這個檔的行號:"
                            "「跟著改實作:第 <N> 行 <Example 名稱> …」,N 是 Example / Scenario / Scenario Outline 關鍵字所在的行;"
                            "逐個 Example 讀過還指不出是哪一行,就是沒有 Example 走到改掉的部分,寫成 `跟著改實作(相容擴充):<理由>`")
                    elif known is None:
                        bad(C_IMPACT, number, feature[:60], f"理由寫了第 {'、'.join(map(str, cited_lines))} 行,但 `{TRUTH}/{key[0]}` 不在 --repo 或解析不了,無法核對行號")
                    elif any(n not in known for n in cited_lines):
                        wrong = "、".join(str(n) for n in cited_lines if n not in known)
                        bad(C_IMPACT, number, feature[:60], f"理由寫的第 {wrong} 行在 `{TRUTH}/{key[0]}` 不是 Example / Scenario / Scenario Outline 關鍵字所在的行"
                            f"(這個檔的 Example 在第 {'、'.join(map(str, sorted(known)[:12]))}{' …' if len(known) > 12 else ''} 行);"
                            "寫斷言到改掉部分的那個 Example 的行號,不寫 Rule、Then 步驟或 Examples 表的行")
                matched = IMPACT_PHASE.match(target)
                phase = phase_by_number.get(int(matched.group(1))) if matched else None
                if not matched:
                    bad(C_IMPACT, number, feature[:60], f"類別是跟著改實作,去處要寫 `Phase <N>`,這一列寫「{target}」")
                elif not phase or phase["kind"] != "feature":
                    bad(C_IMPACT, number, feature[:60], f"去處 {target} 不是 tasks.md 裡的 Feature File phase")
                elif key[0] in own_phase and own_phase[key[0]]["number"] != phase["number"]:
                    bad(C_IMPACT, number, feature[:60], f"這個檔自己有 Phase {own_phase[key[0]]['number']}(有 🟢),去處要寫它自己的 phase,這一列寫「{target}」;"
                        "它這次的 Example 要到自己的 phase 才會綠,別的 phase 的 🟢 沒辦法讓整個檔全綠")
                elif phase["feature"] != key[0] and not any(key[0] in tasks[t]["text"] for t in phase["tasks"] if tasks[t]["step"] == "green"):
                    bad(C_IMPACT, number, feature[:60], f"去處是 Phase {phase['number']},它的 🟢 任務卻沒有寫出被波及的 `{TRUTH}/{key[0]}`;寫成「…直到 phase 的 Runner 與被波及的 `{TRUTH}/{key[0]}` 全綠」")
            elif meaning:
                matched = IMPACT_QUESTION.match(target)
                if not matched:
                    bad(C_IMPACT, number, feature[:60], f"類別是意思會變,去處要寫 plan.md 待決問題的題號 `Q<n>`,這一列寫「{target}」")
                elif matched.group(1) not in questions:
                    bad(C_IMPACT, number, feature[:60], f"去處 {target} 在 plan.md 的待決問題表裡找不到;登記一題(提出的步驟 tasks、擋住寫那個 phase、決定待決),寫明退回 specify 補 CH")
            elif category.startswith("不受影響"):
                if not re.sub(r"^不受影響\s*[::]?", "", category).strip():
                    bad(C_IMPACT, number, feature[:60], "類別是不受影響,要寫成「不受影響:<理由>」,寫出這個檔的 Rule 為什麼沒用到改掉的部分")
                if target not in ("—", "-", "–"):
                    bad(C_IMPACT, number, feature[:60], f"類別是不受影響,去處寫 —,這一列寫「{target}」")
            else:
                bad(C_IMPACT, number, feature[:60], f"類別「{category}」要是 跟著改實作:<理由>、跟著改實作(相容擴充):<理由>、意思會變、不受影響:<理由>,或 {MANUAL_CHECK}")
        for key in sorted(set(needed) - set(seen_keys)):
            rules = "、".join(f"Rule「{r}」" for r in dict.fromkeys(needed[key])) or "沒有 Rule 標題"
            bad(C_IMPACT, 0, f"`{key[0]}`", f"find_truth_impact 的 by_file 有這一列(來自 `{key[1]}` § {key[2]},命中 {rules})在〈影響〉表沒有一列;判讀它是跟著改實作、意思會變還是不受影響,寫出去處")
        # 追不到的元素:表下「追不到:<N> 項」與每一項的判讀
        wanted = {(bare(u["truth_file"]), bare(u["element"])) for u in extra["unresolved"]}
        if impact_heading is not None:
            if not unresolved_summary:
                bad(C_IMPACT, impact_heading, "追不到", f"〈影響〉表下面沒有「追不到:<N> 項」這一行;find_truth_impact 的 unresolved_items 有 {len(wanted)} 項,沒有時寫「追不到:0 項」")
            elif unresolved_summary[1] != len(wanted):
                bad(C_IMPACT, unresolved_summary[0], "追不到", f"摘要寫 {unresolved_summary[1]} 項,find_truth_impact 的 unresolved_items 有 {len(wanted)} 項")
            written = {(f, e) for _, f, e in unresolved_lines}
            for truth_file, element in sorted(wanted - written):
                bad(C_IMPACT, unresolved_summary[0] if unresolved_summary else impact_heading, f"`{truth_file}` § {element}"[:80],
                    "find_truth_impact 追不到這個元素,「追不到」底下卻沒有它的一行;寫成「- `<Truth 檔>` § <元素>:<讀過之後的判讀:哪個任務負責跟著改,或為什麼沒有既有測試受影響>」")
            for number, truth_file, element in unresolved_lines:
                if (truth_file, element) not in wanted:
                    bad(C_IMPACT, number, f"`{truth_file}` § {element}"[:80], "find_truth_impact 的 unresolved_items 沒有這一項;Truth 檔與元素要照抄 unresolved_items")
        # 新句型:同一條車道第一個用到它、有 🔴 的 phase,🔴 寫出句型原文
        position = {p["feature"]: p["number"] for p in phases if p["feature"]}
        for fresh in extra["new"]:
            users = [p for p in phases if p["feature"] in fresh["users"] and any(tasks[t]["step"] == "red" for t in p["tasks"])]
            if not users:
                continue
            first = min(users, key=lambda p: position[p["feature"]])
            reds = [tasks[t] for t in first["tasks"] if tasks[t]["step"] == "red"]
            if not any(fresh["sentence"] in info["text"] for info in reds):
                bad(C_SENTENCE, reds[0]["line"], fresh["sentence"][:80], f"{fresh['type']} 句型「{fresh['sentence']}」是這次新增的,`{fresh['endpoint']}/` 這條車道第一個用到它的是 Phase {first['number']} `{first['feature']}`;"
                    "它的 🔴 要寫出這個句型的原文與 Step Definition 檔,後面的 phase 寫沿用")
        # 孤兒句型:那個 Feature File 的 phase 有 🗑 寫出這個句型
        for orphan in extra["orphans"]:
            phase = next((p for p in phases if p["feature"] == orphan["feature"]), None)
            if not phase or not any(orphan["sentence"] in text for text in remove_texts[phase["number"]]):
                where = f"Phase {phase['number']}" if phase else "它的 phase"
                bad(C_IMPACT, phase["line"] if phase else 0, f"`{orphan['feature']}`", f"{orphan['element']} 改掉之後,句型「{orphan['sentence']}」在這個端點已經沒有任何步驟用到;"
                    f"{where} 要排一個 🗑 移除,寫出這個句型與要刪的 Step Definition 檔")
        # dsl.md 已經刪掉的定義:同一個端點某個 phase 有 🗑 寫出它的名稱
        for gone in extra["removed"]:
            folder = DSL_PATH.match(gone["truth_file"])
            inner = re.search(r"「(.*)」", gone["element"])
            names = [inner.group(1), inner.group(1).partition("/")[2]] if inner else [gone["element"]]
            same = [p["number"] for p in phases if p["feature"] and folder and feature_files.get(p["feature"], {}).get("folder") == folder.group(1)]
            if not any(n and n in text for number in same for text in remove_texts[number] for n in names):
                users = "、".join(dict.fromkeys(u["feature"] for u in gone["base_users"])) or "沒有 Rule"
                bad(C_IMPACT, 0, f"`{gone['truth_file']}` § {gone['element']}"[:80], f"dsl.md 刪掉了這個定義(分支起點那一版用到它的是 {users}),同一個端點卻沒有任何 🗑 移除任務寫出它;"
                    "排一個 🗑,寫出照這個定義寫的 Step Definition 與列舉對照在哪個檔、要刪掉")

    # 介面覆蓋:phase 層與任務層 ⚙ 的聯集,§ 全檔 不算
    owners = [(p["title"], p["gear"]) for p in phases] + [(tasks[t]["phase"]["title"], tasks[t]["gear"]) for t in order]
    titles_in_order = [p["title"] for p in phases]

    def covers(gear: set, file: str, anchor: str) -> bool:
        if anchor == WHOLE_FILE:
            return any(f == file for f, _ in gear)
        schemas = message_schemas.get((file, anchor), set())
        return any(f == file and (a == anchor or a.startswith(anchor + ".") or anchor.startswith(a + ".") or a in schemas) for f, a in gear)

    element_phases: dict[str, list[str]] = {}
    for file, anchor in sorted(required):
        titles = sorted({title for title, gear in owners if covers(gear, file, anchor)}, key=titles_in_order.index)
        element_phases[f"{file} § {anchor}"] = titles
        if not titles:
            bad(C_COVER, 0, f"{file} § {anchor}", "這個介面元素(變更清單登記的,或 dsl.md 點名的原型元素)沒有出現在任何 phase 或任務的 ⚙(`§ 全檔` 不算);寫進第一個需要它的 phase 的 ⚙")

    evidence = {
        C_IDS: f"{len(order)} 個任務的編號從 T001 到 {max(order, key=lambda t: (int(t[1:4]), t[4:])) if order else 'T000'} 不跳號、不重複",
        C_ANCHOR: "每個 ⚙ 與 📎 的引用都有 § 錨點",
        C_GEAR: f"{sum(len(p['gear']) for p in phases) + sum(len(t['gear']) for t in tasks.values())} 個 ⚙ 錨點都在規格檔裡找得到",
        C_CLIP: "📎 引用的 FR / NFR / SC / CH、R、Q 編號都找得到",
        C_COVER: f"{len(required)} 個必須覆蓋的介面元素都出現在某個 ⚙",
        C_SC: f"{len(spec_scs)} 條 SC、{len(spec_nfrs)} 條 NFR:{len(measured & set(spec_scs + spec_nfrs))} 條有 📏,其餘寫在「不排量測的 SC、NFR」",
        C_STEP: f"{len(order)} 個任務都沒有標籤,步驟都在所屬的 phase",
        C_FLASK: f"{sum(1 for t in tasks.values() if t['step'] == 'measure')} 個 📏 的 🧪 都指到 spec.md 的 SC、NFR,其他任務沒有 🧪",
        C_GREEN_FILE: "每個 🔴 都寫出 Step Definition 檔,每個 🟢 都寫出實作檔,每個 🗑 都寫出要刪的檔",
        C_CITE: f"{sum(1 for t in tasks.values() if t['step'] in ('red', 'green'))} 個 🔴、🟢 的引用字句(沿用、已由 T<編號> 寫好、會被…做到)裡都沒有加反引號的路徑",
        C_PATH: f"{sum(len(named_paths(t['text'])) for t in tasks.values() if t['step'] in ('red', 'green'))} 個 🔴、🟢 的反引號路徑都在 --repo 存在或標了 (新檔)",
        C_FEATURE_PHASE: f"這次範圍的 {len(need_phase)} 個 Feature File 各有一個 phase,{len(manual_only)} 個這次範圍整個 @人工 不排;phase 編號與先後都對",
        C_TRIPLE: f"{sum(1 for path in feature_phases if feature_files.get(path, {}).get('auto'))} 個有這次範圍 Scenario 的 phase 都是連號的 🔴、🟢、🔵",
        C_REMOVE: f"清單在 Feature File 的 {sum(len(d['deletes']) for d in feature_files.values())} 列 DELETE 都有 🗑 移除任務",
        C_SCOPE: "每個端點的 Feature File phase 的範圍都照抄了清單的列",
        C_FIELDS: "每個 Feature File phase 的 Endpoint、Story、Runner、⚙、📎 都在,而且對得上",
        C_ENDPOINT_TABLE: f"〈端點〉表 {len(rows)} 列,資料夾、名稱與指令都對得上",
        C_DEPEND: f"呼叫關係 {len(calls)} 組,依賴矩陣 {sum(len(v) for v in wanted_cells.values())} 格都有交代,其中 {sum(len(v) for v in depends.values())} 格是依賴,沒有循環",
        C_SENTENCE: f"{len(extra['new'])} 個新句型都寫在車道裡第一個用到它的 phase 的 🔴",
        C_GUARD: f"{len(measure_tasks)} 個 📏 量測都照 techstack.md 的量測護欄、寫了判定者",
        C_RETIRE: f"已交付 Plan 的 acceptance 還留在設定裡的 {sum(len(v) for v in retire_found.values())} 處都有 Setup 任務退役",
        C_NFR: f"NFR 判斷表涵蓋 {len(spec_nfrs)} 條 NFR,{len(listed_tasks)} 個 🔵 NFR 重構任務都在表上",
        C_CHECKPOINT: "端點的 Feature File phase 都沒有 Checkpoint,跨端點、NFR 重構與全域測試區都有",
        C_CLIP_TAGS: "每個 Feature File phase 的 📎 都涵蓋這次的 tag 與清單依據的 CH、FR、NFR、SC",
        C_DSL: f"清單裡 dsl.md 的 {len(dsl_rows)} 列 MODIFY、DELETE 都寫在同端點某個 phase 的 📎",
        C_DESIGN: f"plan.md 對到 {len(design_docs)} 個有設計文件的 Endpoint,{design_cited} 個 📎 引用都對得上,有設計文件的 phase 都引用了它或寫了 設計:無",
        C_IMPACT: f"find_truth_impact 的 by_file {len(needed)} 列在〈影響〉表各有一列,去處的 phase 與待決問題都對得上,跟著改實作的理由寫的行號都是 Example;可能波及的摘要寫了 {possible} 個檔;"
                  f"追不到的 {len(extra['unresolved'])} 項都有判讀,{len(extra['orphans'])} 個孤兒句型與 {len(extra['removed'])} 個已刪掉的定義都有 🗑 移除任務"
        if args.impact else "沒有給 --impact,這一項沒有檢查;把 find_truth_impact.py --from-changes 的輸出存成檔再以 --impact 帶進來",
    }
    checks = [
        {
            "check": check,
            "result": "不過" if violations[check] else NOT_CHECKED if check in (C_IMPACT, C_SENTENCE) and not args.impact else "過",
            "evidence": ";".join(f"第 {v['line']} 行:{v['reason']}" if v["line"] else v["text"] + ":" + v["reason"] for v in violations[check][:20])
            if violations[check]
            else evidence[check],
            "violations": violations[check],
        }
        for check in CHECKS
    ]
    passed = not any(violations.values())
    print(f"檢查了 {len(phases)} 個 phase、{len(order)} 個任務、{len(feature_files)} 個 Feature File,{sum(len(v) for v in violations.values())} 個不符項", file=sys.stderr)
    output = {
        "tasks": str(args.tasks), "plan": str(args.plan), "repo": str(repo), "prefix": prefix, "passed": passed, "checks": checks,
        "element_phases": element_phases, "lanes": lanes, "depends": depends, "calls": [f"{a} → {b}" for a, b in calls], "manual_only_files": manual_only,
        "impact_rows": {"needed": len(needed), "rows": len(impact_rows), "possible_files": possible, "unresolved": len(extra["unresolved"]),
                        "orphan_sentences": len(extra["orphans"]), "removed_definitions": len(extra["removed"])} if args.impact else None,
        "feature_files": {path: {"scope": data["scope"], "pickles": data["pickles"], "manual": data["manual"], "scope_pickles": data["scope_pickles"],
                                 "scope_manual": data["scope_manual"], "deletes": len(data["deletes"])} for path, data in feature_files.items()},
    }
    json.dump(output, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
