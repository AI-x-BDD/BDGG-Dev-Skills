# Rule 1 [must] - 沿用專案既有的語言與 runner
- 專案已經有執行 `.feature` 的 BDD runner(cucumber-js、Cucumber-JVM、behave)時,用它與它的語言,在它既有的設定檔上加設定,不另開第二套 runner 或第二份設定檔
- 這裡的 runner 指 BDD runner;專案只有 Jest、JUnit、pytest 這類單元測試 runner、沒有 BDD runner 時,算是「沒有既有 runner」
- 為什麼:兩套 runner 各有自己的 step、hook 與 World,同一句 step 得寫兩份 glue;兩份設定檔各自決定要載入哪些檔、開不開 strict,CI 只跑其中一份,另一份的情境就沒人執行

## good example
- 專案已經用 cucumber-js 跑 `features/cart/`;**新的優惠券情境沿用 cucumber-js 與既有的 `cucumber.js`**
```
專案現況   package.json 有 @cucumber/cucumber,cucumber.js 設定 paths: ['features/**/*.feature']
這次要做   features/coupon/coupon.feature
runner     沿用 cucumber-js(TypeScript),不改設定檔;paths 已經涵蓋 features/coupon/
```

## bad example
- 同一個專案,但因為**優惠券服務是用 Python 寫的,就另裝 behave**;`購物車有商品` 這句 step 得在 TypeScript 與 Python 各寫一份,CI 也只跑了 cucumber-js
```
專案現況   package.json 有 @cucumber/cucumber,cucumber.js 設定 paths: ['features/**/*.feature']
這次要做   features/coupon/coupon.feature
runner     新裝 behave,新增 features/environment.py 與 features/steps/coupon_steps.py
```

## good example
- 邊界:要加 junit 報告,**改在既有的 `cucumber.js` 的 `format` 裡加一項**,整個專案仍然只有一份設定
```js
// cucumber.js
module.exports = {
  default: {
    paths: ['features/**/*.feature'],
    requireModule: ['ts-node/register'],
    require: ['features/**/*.ts'],
    format: ['progress-bar', 'junit:reports/cucumber.xml'],
    strict: true,
  },
};
```

## bad example
- 邊界:runner 一樣是 cucumber-js,看起來有沿用;但**另開了一份 `cucumber.yaml` 放新設定**,cucumber-js 只會讀其中一份,另一份寫的 `paths` 與 `format` 形同不存在,而且看設定檔的人分不出是哪一份生效
```yaml
# cucumber.yaml(cucumber.js 仍然在)
default:
  paths: ['features/coupon/**/*.feature']
  format: ['junit:reports/cucumber.xml']
```

# Rule 2 [must] - 沒有既有 runner 時,依使用者確認的語言選 runner
- 專案沒有 BDD runner 時,依使用者在 Gherkin 審查時確認的語言,照下表選

| 語言 | runner |
|---|---|
| JavaScript / TypeScript | cucumber-js |
| Java | Cucumber-JVM |
| Python | behave |

- 不改選表外的 BDD 工具,也不在使用者確認語言之前就先裝
- 為什麼:這支 Skill 的 World、hook、strict、formatter 規則都是照這三個 runner 寫的,換成表外的工具,後面每一步都對不上;語言是使用者在 review 時拍板的,自己改選等於推翻他的決定

## good example
- 專案沒有 BDD runner,使用者在 review 時確認用 Python;**照表選 behave**
```
專案現況   src/ 是 Python,pyproject.toml 有 pytest,沒有任何 BDD runner
review     使用者:Feature File 通過,語言用 Python
runner     behave
```

## bad example
- 同一個專案、同一個回答,但**因為比較熟就選了 cucumber-js**;glue 得另外起一個 Node 專案去呼叫 Python 的產品碼
```
專案現況   src/ 是 Python,pyproject.toml 有 pytest,沒有任何 BDD runner
review     使用者:Feature File 通過,語言用 Python
runner     cucumber-js
```

## good example
- 邊界:專案已經有 pytest,看起來可以「沿用」;但 **pytest 不是 BDD runner,仍然算沒有既有 runner**,照表選 behave
```
專案現況   pyproject.toml 有 pytest,tests/ 有 120 個單元測試,沒有 BDD runner
review     使用者:語言用 Python
runner     behave(pytest 的單元測試照舊)
```

## bad example
- 邊界:同一個專案,因為已經有 pytest 就**選了 pytest-bdd**,理由是「沿用既有的 runner」;但它不在表上,使用者 review 的是 behave 這個選項
```
專案現況   pyproject.toml 有 pytest,tests/ 有 120 個單元測試,沒有 BDD runner
review     使用者:語言用 Python
runner     pytest-bdd
```

# Rule 3 [must] - 開 strict
- runner 設定成 strict:undefined 與 pending 的 step 視為失敗,讓整次執行的結束碼不是 0
- runner 有 strict 選項時,strict 寫在本機與 CI 都會讀到的設定檔裡,不只寫在某一個人的指令或 npm script
- runner 沒有 strict 選項、預設就把 undefined 與 pending 當失敗時(behave 1.3.x),不寫任何 strict 設定;改成對一個只有 undefined step 的 feature 執行 dry-run,確認結束碼不是 0,把指令與結束碼記進驗收紀錄
- 為什麼:沒開 strict,沒寫完的 step 只會被標成 undefined 或 pending,整次執行仍然回報成功;CI 一片綠,其實有情境一句都沒驗。runner 沒有選項時,不實測就沒有人知道這個版本的預設是不是真的會失敗

## good example
- **strict 寫在 `cucumber.js`**;有一句 step 還是 pending 時,執行的結束碼是 1
```
// cucumber.js
  strict: true,

$ npx cucumber-js
1 scenario (1 pending)
$ echo $?
1
```

## bad example
- 同一個專案,但 **strict 沒有開**;同一個 pending 的情境,結束碼是 0,CI 判定通過
```
// cucumber.js
  strict: false,

$ npx cucumber-js
1 scenario (1 pending)
$ echo $?
0
```

## good example
- 邊界:本機用 npm script、CI 用 `npx`,**兩邊都讀同一份 `cucumber.js`,strict 只寫在那裡**
```
// cucumber.js
  strict: true,

// package.json
"scripts": { "bdd": "cucumber-js" }

# .gitlab-ci.yml
    - npx cucumber-js
```

## bad example
- 邊界:本機跑 `npm run bdd` 確實是 strict;但 **strict 只寫在 npm script 的參數裡**,CI 直接呼叫 `npx cucumber-js`,沒有讀到它
```
// cucumber.js
  (沒有 strict)

// package.json
"scripts": { "bdd": "cucumber-js --strict" }

# .gitlab-ci.yml
    - npx cucumber-js
```

## good example
- 邊界:behave 1.3.3 沒有 strict 選項;**不寫設定,改成實測一個 undefined step 的 dry-run**,結束碼是 1,指令與結果記進驗收紀錄
```
# features/probe.feature:只有一句沒有定義的 step
$ uv run behave --dry-run features/probe.feature
0 steps passed, 0 failed, 0 skipped, 1 undefined
$ echo $?
1

驗收紀錄:behave 1.3.3 沒有 strict 選項,預設把 undefined 當失敗(上面的指令,結束碼 1)
```

## bad example
- 邊界:同一個 behave 專案,為了「開 strict」**在設定檔寫 `strict = true`、在 CI 指令加 `--strict`**;前者被默默忽略、沒有任何警告,後者讓 behave 直接拒絕執行,而且兩者都沒有人實測過 undefined 時的結束碼
```
# pyproject.toml
[tool.behave]
strict = true          ← behave 不認得,沒有警告,也沒有作用

# .gitlab-ci.yml
    - uv run behave --strict
behave: error: unrecognized arguments: --strict
```

# Rule 4 [must] - Python 專案在 environment.py 第一行關掉 bytecode 快取
- runner 是 behave(或其他用 Python 執行產品碼的 runner)時,`features/environment.py` 的第一個敘述就是 `sys.dont_write_bytecode = True`,並在設定 runner 時清掉專案裡既有的 `__pycache__`
- 新建 `environment.py` 時照骨架 `templates/environment.py` 與範例 `templates/environment.example.py` 寫,第一行就是這個敘述;既有的 `environment.py` 只把這一行補到最前面
- 既有的 `environment.py` 以 `from __future__ import ...` 開頭時(可能有多行連續的),**所有** `__future__` import 都必須留在檔案最前面(設定放到任何一行前面或夾在它們中間都是 SyntaxError),設定放在最後一個 `__future__` import 之後、任何其他 import 之前
- 為什麼:產品碼在同一秒內被改成同樣長度的內容時,Python 會沿用舊的 `.pyc`;執行到的是改之前的產品碼,紅燈、綠燈與突變的結果全都是假的,而且沒有任何錯誤訊息

## good example
- **`environment.py` 第一行就關掉 bytecode**;同一秒內把運費 200 改成 201,這次執行到的是改過的產品碼,情境正確地失敗
```
# features/environment.py
import sys
sys.dont_write_bytecode = True

from shop.checkout import CheckoutService   # 產品碼在關掉之後才 import

$ uv run behave          # 運費 200 → 1 scenario passed
（同一秒內把 200 改成 201)
$ uv run behave          # 結束碼 1:運費預期 200,實際 201
```

## bad example
- 同一個專案,但**沒有關掉 bytecode**;同一秒內改成 201 之後,執行到的還是舊的 `.pyc`,情境照樣通過
```
# features/environment.py
from shop.checkout import CheckoutService

$ uv run behave          # 運費 200 → 1 scenario passed
（同一秒內把 200 改成 201)
$ uv run behave          # 結束碼 0:舊的 .pyc 還在,執行的仍是 200
```

## good example
- 邊界:`sys.dont_write_bytecode = True` 是**第一個敘述,產品碼的 import 都在它之後**,所以產品碼的 `.pyc` 從來不會寫出來
```
# features/environment.py
import sys
sys.dont_write_bytecode = True
from shop.checkout import CheckoutService
```

## bad example
- 邊界:同一行有寫,看起來照做了;但**它排在產品碼的 import 之後**,產品碼的 `.pyc` 在這一行執行前就已經寫出來
```
# features/environment.py
from shop.checkout import CheckoutService
import sys
sys.dont_write_bytecode = True
```

## good example
- 邊界:既有的 `environment.py` 以 `from __future__ import annotations` 開頭;**`__future__` import 留在最前面,設定緊接其後、產品碼 import 之前**
```
# features/environment.py
from __future__ import annotations
import sys; sys.dont_write_bytecode = True
from shop.checkout import CheckoutService
```

## bad example
- 邊界:照「補到最前面」硬把設定插在 `__future__` import 之前;**Python 拒絕載入,runner 一啟動就 SyntaxError**
```
# features/environment.py
import sys; sys.dont_write_bytecode = True
from __future__ import annotations

$ uv run behave
SyntaxError: from __future__ imports must occur at the beginning of the file
```

## good example
- 邊界:既有的 `environment.py` 有**多行** `__future__` import;設定放在**最後一個**之後、產品碼 import 之前
```
# features/environment.py
from __future__ import annotations
from __future__ import print_function
import sys; sys.dont_write_bytecode = True
from shop.checkout import CheckoutService
```

## bad example
- 邊界:設定插在兩行 `__future__` import 中間(只看第一行就「緊接其後」);**後面那行 `__future__` 不在檔案開頭,SyntaxError**
```
# features/environment.py
from __future__ import annotations
import sys; sys.dont_write_bytecode = True
from __future__ import print_function

$ uv run behave
SyntaxError: from __future__ imports must occur at the beginning of the file
```

# Rule 5 [should] - 報告用 runner 內建的 formatter,含 junit
- 報告用 runner 內建的 formatter 產生(behave 的 HTML 報告例外,見〈behave 的 HTML 報告預設用 behave-modern-html-report〉),至少有一個 junit 格式,路徑與 GitLab CI 的 `artifacts:reports:junit` 一致
- 不自己寫 hook 或腳本去收集結果、轉格式
- 專案不用 GitLab CI、也沒有其他系統要讀 junit 時,可以不加 junit,但要向使用者說明
- 為什麼:自造的報告要自己維護,runner 升級改了結果的結構就悄悄壞掉;GitLab 只認 junit,少了它或路徑對不上,MR 頁面看不到哪個情境失敗

## good example
- **用內建的 `junit` formatter**,輸出路徑與 `.gitlab-ci.yml` 的 `reports:junit` 相同
```
// cucumber.js
  format: ['progress-bar', 'html:reports/cucumber.html', 'junit:reports/cucumber.xml'],

# .gitlab-ci.yml
bdd:
  script:
    - npx cucumber-js --dry-run
    - npx cucumber-js
  artifacts:
    when: always
    reports:
      junit: reports/cucumber.xml
```

## bad example
- 同一個專案,但**自己在 `After` hook 收集結果,再用腳本轉成 XML**;cucumber-js 升級後 `result` 的欄位改了,報告開始少情境,沒有人發現
```
// features/support/report-hook.ts
After(function (this: ShopWorld, { pickle, result }) {
  results.push({ name: pickle.name, status: result?.status });
});

# .gitlab-ci.yml
    - npx cucumber-js
    - node scripts/to-junit.js results.json > reports/cucumber.xml
```

## good example
- 邊界:除了 junit 之外**再加內建的 `json` formatter 給本機看**也可以,junit 那一項與 CI 的路徑仍然一致
```
// cucumber.js
  format: ['progress-bar', 'json:reports/cucumber.json', 'junit:reports/cucumber.xml'],

# .gitlab-ci.yml
    reports:
      junit: reports/cucumber.xml
```

## bad example
- 邊界:formatter 是內建的 junit,看起來都對;但**輸出路徑與 CI 讀的路徑差一個目錄**,GitLab 找不到檔,MR 頁面一樣沒有測試報告
```
// cucumber.js
  format: ['progress-bar', 'junit:cucumber.xml'],

# .gitlab-ci.yml
    reports:
      junit: reports/cucumber.xml
```

## good example
- 邊界:behave 的 `[tool.behave]` 用**內建的 `junit` 設定**;要多一個 formatter 時,`outfiles` 裡終端機那一項寫 `"-"`
```
# pyproject.toml
[tool.behave]
junit = true
junit_directory = "reports"
format = ["progress", "plain"]
outfiles = ["-", "reports/plain.txt"]

$ uv run behave
1 scenario passed, 0 failed, 0 skipped
$ ls reports
TESTS-f.xml  plain.txt
```

## bad example
- 邊界:同樣兩個 formatter,但**終端機那一項寫成空字串**,behave 把它當成目錄,整次執行失敗、什麼報告都沒有;只設 `format` 不設 `outfiles` 也不行,根目錄會多出 `progress.output`
```
# pyproject.toml
[tool.behave]
format = ["progress", "plain"]
outfiles = ["", "reports/plain.txt"]

$ uv run behave
IsADirectoryError: [Errno 21] Is a directory: '.'
$ echo $?
1
```

# Rule 6 [should] - behave 的 HTML 報告預設用 behave-modern-html-report
- runner 是 behave、需要人看的 HTML 報告時,用 `behave-modern-html-report`(formatter 名稱 `modern-html`),依賴版本鎖在 `>=2.4.1,<2.5`
- 不改選別的 HTML 報告套件(allure-behave、behave-html-formatter、pytest-html 等);使用者明確指定別的才換
- 為什麼:沒有指定時,每次由模型自己挑,不同專案的報告格式與開啟方式都不一樣;這個套件輸出單一 HTML 檔,不必另外安裝 CLI 或起服務

## good example
- **`format` 同時有終端機與 `modern-html`**,formatter 在 `[behave.formatters]` 註冊,junit 仍在
```
# behave.ini
[behave]
format = progress2
    modern-html
outfiles = -
    reports/index.html
junit = true
junit_directory = reports

[behave.formatters]
modern-html = behave_modern_html_report.formatter:ModernHTMLFormatter

# pyproject.toml
dependencies = ["behave-modern-html-report>=2.4.1,<2.5"]
```

## bad example
- **沒問使用者就改裝 allure-behave**;要另外裝 allure CLI 才看得到報告,和其他專案的報告不一致
```
# pyproject.toml
dependencies = ["allure-behave"]

$ behave -f allure_behave.formatter:AllureFormatter -o allure-results
$ allure serve allure-results    # 要另裝 allure CLI
```

# Rule 7 [must] - 報告若會離開本機,要清掉環境欄位
- 報告會進 CI artifact 或推上 remote 時,用 formatter 的子類別在收集完的當下,清掉主機名稱、工作目錄、使用者、git remote 網址與 CI 環境變數
- 只設 `bmr.show_environment_vars=false` 或 `bmr.hidden_views=environment` 不算,它們只藏畫面,資料仍寫在 HTML 內嵌的 JSON 裡
- 實作直接照下面 good example 的 `src/bdd_report/__init__.py` 建立(專案要能 import `bdd_report`,例如 `PYTHONPATH=src` 或把 `src` 放進套件路徑),不依賴 skill 以外的檔案;它依據 `behave-modern-html-report` 2.4.x 的 `Collector` 在 formatter 建構時一次抓完 `execution.environment`,所以建構完立刻清掉
- 清掉的欄位:`hostname`、`cwd`、`command`、`user`、`git_branch`、`git_commit`、`git_remote`、`env_vars`、`extra`;`env_vars` 整個清空,不靠套件的 `***` 遮罩,因為它只遮鍵名看起來敏感的變數,`CI_REPOSITORY_URL` 這類值裡帶 token 的變數不會被遮
- 驗證:交付前一定用假 token 的 remote 與 CI 變數實跑一次,再 grep HTML 原始內容,結果要是 0
- 為什麼:GitLab CI 的 origin 網址帶有 job token,寫進報告再當 artifact 上傳,等於把 token 發給每一個看得到 artifact 的人,而且畫面上看不出來

## good example
- **formatter 換成清掉環境欄位的子類別**;用帶假 token 的 remote 與 CI 變數跑過,HTML 裡找不到那兩個假值
```
# src/bdd_report/__init__.py
from behave_modern_html_report.formatter import ModernHTMLFormatter


class SafeModernHTMLFormatter(ModernHTMLFormatter):
    """收集環境資料的當下就清掉,HTML 內嵌的 JSON 裡不會有這些欄位。"""

    def __init__(self, stream_opener, config):
        super().__init__(stream_opener, config)
        env = self._collector.execution.environment
        env.hostname = ""
        env.cwd = ""
        env.command = ""
        env.user = ""
        env.git_branch = ""
        env.git_commit = ""
        env.git_remote = ""
        env.env_vars = {}
        env.extra = {}

# behave.ini
[behave]
format = progress2
    modern-html
outfiles = -
    reports/index.html

[behave.formatters]
modern-html = bdd_report:SafeModernHTMLFormatter

$ git remote set-url origin https://oauth2:FAKE-TOKEN-123@git.example/x.git
$ export CI_REPOSITORY_URL=https://gitlab-ci-token:FAKE-CI-SECRET-456@git.example/x.git
$ PYTHONPATH=src uv run behave
$ grep -c -e FAKE-TOKEN-123 -e FAKE-CI-SECRET-456 reports/index.html
0
```

## bad example
- **只設 `bmr.show_environment_vars=false`**;畫面上看不到環境欄位,但假 token 照樣在 HTML 內嵌的 JSON 裡
```
# behave.ini
[behave.userdata]
bmr.show_environment_vars = false

$ git remote set-url origin https://oauth2:FAKE-TOKEN-123@git.example/x.git
$ uv run behave
$ grep -c FAKE-TOKEN-123 reports/index.html
1
```

# Rule 8 [must] - behave 找到的 steps/ 不是 behave 的時,把 steps 與 environment.py 以符號連結放進端點資料夾
- behave 從 Feature File 所在的資料夾往上找第一個 `steps/`,找到的那一層就是它載入 Step Definition 與 `environment.py` 的地方;Feature File 在 `specs/truth/features/<端點>/`,而往上先碰到專案根目錄原有的 `steps/`(例如放 bash 腳本)時,step 全部 undefined
- 這時 Step Definition 與 `environment.py` 放在 Truth 以外、只屬於 behave 的資料夾(例如 `tests/behave/steps/`、`tests/behave/environment.py`),在每個要跑的 `specs/truth/features/<端點>/` 放兩個相對路徑的符號連結 `steps` 與 `environment.py` 指過去;不改名或搬動專案原有的 `steps/`,也不靠 `behave.ini` 的 `steps_dir`
- 專案已經有指定 steps 位置的自訂 runner 時沿用它,這條不適用
- 符號連結不是 Truth 檔,不登記進 truth-changes.md;設好之後,用一句已經有 Step Definition 的 step(既有的,或臨時寫的探針 step)對該端點執行 dry-run,確認這一句不是 undefined、`steps`、`environment.py` 有被載入,把指令與計數記進驗收紀錄;還沒寫 glue 的新 step 本來就是 undefined(Phase 2 先列 undefined、再逐個 Scenario 寫 Step Definition),不要求在這一步清到 0,等對應的 Step Definition 寫完才要求沒有 undefined
- 為什麼:behave 1.3.3 停在第一個找到的 `steps/`,裡面沒有 `.py` 就把每一句都當 undefined;`steps_dir` 只改它要找的資料夾名稱,改成 `tests/behave/steps` 這種路徑一樣找不到,實測照樣 undefined。搬動專案原有的 `steps/` 會改到產品碼,不在 bdd 的範圍

## good example
- 專案根目錄的 `steps/` 是部署用的 bash 腳本;**Step Definition 放在 `tests/behave/`,`specs/truth/features/cli/` 只放兩個符號連結**,探針 step 的 dry-run 不是 undefined(已有 glue 的兩句都是 untested)
```
steps/deploy.sh                                   (專案原有,不動)
tests/behave/steps/cli_steps.py
tests/behave/environment.py
specs/truth/features/cli/steps          -> ../../../../tests/behave/steps
specs/truth/features/cli/environment.py -> ../../../../tests/behave/environment.py

$ uvx --from behave==1.3.3 behave --dry-run specs/truth/features/cli
0 steps passed, 0 failed, 0 skipped, 2 untested   ← 驗收紀錄:這兩句已有 glue,載入成功、沒有 undefined
```

## bad example
- 同一個專案,**只在 `behave.ini` 寫 `steps_dir`**;behave 照樣停在根目錄的 `steps/`,兩句都是 undefined
```
# behave.ini
[behave]
steps_dir = tests/behave/steps

$ uvx --from behave==1.3.3 behave specs/truth/features/cli
0 steps passed, 0 failed, 0 skipped, 2 undefined
```

## good example
- 邊界:ch5-1a2b 的後端已經有 `framework.runner:SpecsRunner` 指定 steps 與 environment 的位置;**沿用它,不另放符號連結**
```
# backend/behave.ini
[behave]
runner = framework.runner:SpecsRunner
paths = ../specs/truth/features/backend
```

## bad example
- 邊界:同一個後端,看到 `specs/truth/features/backend/` 底下沒有 `steps/`,就**再放一組符號連結**;steps 的位置變成兩處各說一套,改了自訂 runner 的設定,看符號連結的人不會知道
```
specs/truth/features/backend/steps          -> ../../../../backend/features/steps
specs/truth/features/backend/environment.py -> ../../../../backend/features/environment.py
(backend/behave.ini 仍然是 runner = framework.runner:SpecsRunner)
```
