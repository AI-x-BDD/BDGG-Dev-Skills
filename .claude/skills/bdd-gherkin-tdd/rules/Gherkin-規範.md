# Rule 1 [must] - 寫宣告式,不寫 UI 操作
- 每一句寫「發生了什麼」,不寫「怎麼操作」:沒有點擊、輸入、按鈕、欄位、網址、API 路徑
- 判準:實作方式改了(換畫面、換 API、換資料庫),這句話要不要跟著改?要改,它寫的就是「怎麼做」,搬進 Step Definition
- 為什麼:命令式的句子綁死了當下的實作,UI 一改 Feature File 就跟著壞;已經 review 過的行為沒有變,卻得重寫情境、重新 review

## good example
- **一句話說出受測的動作**,點哪個按鈕、填哪個欄位都留在 glue 裡
```gherkin
Example: 剛好 1000 元免運
  Given 購物車有商品 "鍵盤" 單價 1000 元 數量 1
  When 會員結帳
  Then 運費為 0 元
```

## bad example
- 同一個情境,但 **When 寫成三個 UI 操作**;結帳頁把按鈕改名或改成一頁式結帳,這個情境就跟著壞
```gherkin
Example: 剛好 1000 元免運
  Given 購物車有商品 "鍵盤" 單價 1000 元 數量 1
  When 會員點擊 "前往結帳" 按鈕
  And 會員在 "配送方式" 下拉選單選擇 "宅配"
  And 會員點擊 "確認下單" 按鈕
  Then 運費為 0 元
```

## good example
- 邊界:句子裡有優惠碼的具體值,看起來像在描述輸入;但**改用 App、改用 API 下單,「會員使用優惠碼 SAVE100」這件事都不變**,所以是宣告式
```gherkin
Example: 優惠碼折抵 100 元
  Given 購物車有商品 "鍵盤" 單價 1200 元 數量 1
  When 會員使用優惠碼 "SAVE100" 結帳
  Then 應付金額為 1100 元
```

## bad example
- 邊界:同一個情境,句子裡沒有任何 UI 字眼,但**寫出了 API 路徑與欄位名**;後端把 `/orders` 改成 `/checkout` 或把欄位改名,這句就得跟著改,仍然是「怎麼做」
```gherkin
Example: 優惠碼折抵 100 元
  Given 購物車有商品 "鍵盤" 單價 1200 元 數量 1
  When 會員送出 POST /orders 並帶 couponCode "SAVE100"
  Then 應付金額為 1100 元
```

# Rule 2 [must] - 一個 Example 只驗一個行為
- 一個 Example 只驗一條業務規則;要驗第二條規則,另寫一個 Example
- 同一條規則的結果可以用好幾句 Then 觀察,只要它們都是那一條規則推出來的
- 為什麼:一個 Example 混了兩條規則,失敗時分不出是哪一條壞了;句子變長、Then 變多,通常就是混了兩個行為

## good example
- **免運與會員折扣各一個 Example**,其中一個紅了,看標題就知道是哪條規則壞了
```gherkin
Rule: 滿 1000 元免運

  Example: 剛好 1000 元免運
    Given 購物車有商品 "鍵盤" 單價 1000 元 數量 1
    When 會員結帳
    Then 運費為 0 元

Rule: 黃金會員打 9 折

  Example: 黃金會員小計 1000 元打 9 折
    Given 會員等級為 "黃金"
    And 購物車有商品 "鍵盤" 單價 1000 元 數量 1
    When 會員結帳
    Then 應付金額為 900 元
```

## bad example
- 同樣的兩條規則,但**塞進同一個 Example**;它紅了的時候,不看 log 分不出是免運壞了還是折扣壞了
```gherkin
Example: 黃金會員結帳
  Given 會員等級為 "黃金"
  And 購物車有商品 "鍵盤" 單價 1000 元 數量 1
  When 會員結帳
  Then 運費為 0 元
  And 應付金額為 900 元
```

## good example
- 邊界:有兩句 Then,但**「應付金額不含運費」正是免運這條規則推出來的結果**,兩句在驗同一個行為
```gherkin
Example: 剛好 1000 元免運
  Given 購物車有商品 "鍵盤" 單價 1000 元 數量 1
  When 會員結帳
  Then 運費為 0 元
  And 應付金額為 1000 元
```

## bad example
- 邊界:同一個 Example 只多了半行,但**紅利點數是另一條規則**,和免運無關;紅利算錯時,這個叫「剛好 1000 元免運」的情境會紅
```gherkin
Example: 剛好 1000 元免運
  Given 購物車有商品 "鍵盤" 單價 1000 元 數量 1
  When 會員結帳
  Then 運費為 0 元
  And 會員獲得 10 點紅利
```

# Rule 3 [must] - 用具體值,規則的邊界兩側各一個 Example
- 金額、數量、等級都寫具體值,不寫「達到門檻」「有折扣」這類抽象描述
- 有門檻的規則,值要釘在門檻上:剛好達到的那一側一個 Example,差一點沒達到的那一側一個 Example
- 為什麼:抽象的句子 glue 只能自己挑一個值,挑到哪裡沒有人 review 過;值離門檻太遠,`>` 寫成 `>=` 這種最常見的錯兩個 Example 都抓不到

## good example
- **金額是具體值,而且剛好落在 1000 元門檻的兩側**,`>=` 寫成 `>` 時「剛好 1000 元」會紅
```gherkin
Rule: 滿 1000 元免運

  Example: 剛好 1000 元免運
    Given 購物車有商品 "鍵盤" 單價 1000 元 數量 1
    When 會員結帳
    Then 運費為 0 元

  Example: 999 元要收運費
    Given 購物車有商品 "滑鼠" 單價 999 元 數量 1
    When 會員結帳
    Then 運費為 60 元
```

## bad example
- 同一條規則,但**值是抽象描述**;「達到免運門檻」是多少錢由 glue 自己決定,review 的人看不出測的是 1000 還是 5000
```gherkin
Rule: 滿 1000 元免運

  Example: 達到門檻免運
    Given 購物車金額達到免運門檻
    When 會員結帳
    Then 不收運費
```

## good example
- 邊界:除了門檻兩側,**再加一個遠離門檻的值也可以**,但門檻兩側那兩個不能少
```gherkin
Example: 剛好 1000 元免運
  Given 購物車有商品 "鍵盤" 單價 1000 元 數量 1
  When 會員結帳
  Then 運費為 0 元

Example: 999 元要收運費
  Given 購物車有商品 "滑鼠" 單價 999 元 數量 1
  When 會員結帳
  Then 運費為 60 元

Example: 3000 元免運
  Given 購物車有商品 "螢幕" 單價 3000 元 數量 1
  When 會員結帳
  Then 運費為 0 元
```

## bad example
- 邊界:同一組 Example 留下 3000 元、把門檻兩側換成 500 元;值都是具體的,也是一邊免運、一邊收運費,但**3000 與 500 都離門檻太遠**,產品碼把 `>= 1000` 寫成 `> 1000`,兩個 Example 照樣綠
```gherkin
Example: 3000 元免運
  Given 購物車有商品 "螢幕" 單價 3000 元 數量 1
  When 會員結帳
  Then 運費為 0 元

Example: 500 元要收運費
  Given 購物車有商品 "滑鼠" 單價 500 元 數量 1
  When 會員結帳
  Then 運費為 60 元
```

# Rule 4 [must] - 只適用於部分對象的規則,加一個最相近、但不該套用的 Example
- 規則只對某些商品、品類、地區、會員等級成立時,除了適用的對象,至少再寫一個 Example:挑一個和適用對象最相近、但需求說它不適用的對象,預期它不受這條規則影響
- 「最相近」指的是和適用對象共用最多屬性的那一個(同品類的另一個商品、同一種會員的另一個等級);離得遠的對象,換一個更寬的判斷條件照樣不受影響,證明不了什麼
- 為什麼:只寫適用的對象,實作時用更寬的條件(整個品類、所有會員)也能讓每個 Example 通過;測試全綠,上線卻把不該打的折也打了

## good example
- 「咖啡豆第二件 6 折」旁邊**加了一個同為食品、但不參加活動的餅乾**;實作成「食品都打折」時,這個 Example 會紅
```gherkin
Rule: 咖啡豆每 2 件,第 2 件以 6 折計

  Example: 咖啡豆買 2 件,第 2 件 6 折
    Given 購物車有以下商品
      | 商品   | 品類 | 單價 | 數量 |
      | 咖啡豆 | 食品 | 420  | 2    |
    When 會員結帳
    Then 品類活動折抵為 168 元

  Example: 同為食品的餅乾買 2 件,不參加第二件 6 折
    Given 購物車有以下商品
      | 商品 | 品類 | 單價 | 數量 |
      | 餅乾 | 食品 | 300  | 2    |
    When 會員結帳
    Then 品類活動折抵為 0 元
```

## bad example
- 同一條規則,但**只寫了咖啡豆**;實作成「食品第二件 6 折」照樣全綠,餅乾買 2 件被折了 120 元也沒有任何 Example 會紅
```gherkin
Rule: 咖啡豆每 2 件,第 2 件以 6 折計

  Example: 咖啡豆買 2 件,第 2 件 6 折
    Given 購物車有以下商品
      | 商品   | 品類 | 單價 | 數量 |
      | 咖啡豆 | 食品 | 420  | 2    |
    When 會員結帳
    Then 品類活動折抵為 168 元
```

## good example
- 邊界:不適用的對象**挑同品類的餅乾**,它和咖啡豆只差在「是不是咖啡豆」;實作用品類判斷時,只有它會紅
```gherkin
Example: 同為食品的餅乾買 2 件,不參加第二件 6 折
  Given 購物車有以下商品
    | 商品 | 品類 | 單價 | 數量 |
    | 餅乾 | 食品 | 300  | 2    |
  When 會員結帳
  Then 品類活動折抵為 0 元
```

## bad example
- 邊界:同樣有一個「不適用」的 Example,看起來照做了;但**挑的是 3C 的耳機**,實作成「食品都打折」時耳機照樣不打折,這個 Example 照樣綠
```gherkin
Example: 藍牙耳機買 2 件,不參加第二件 6 折
  Given 購物車有以下商品
    | 商品     | 品類 | 單價 | 數量 |
    | 藍牙耳機 | 3C   | 2990 | 2    |
  When 會員結帳
  Then 品類活動折抵為 0 元
```

# Rule 5 [must] - Given 寫前置狀態、When 只寫一個動作、Then 只寫可觀察的結果
- 每個關鍵字只放它那一類的內容,依下表

| 關鍵字 | 放什麼 | 不放 |
|---|---|---|
| `Given` | 受測動作發生前已經成立的狀態 | 受測的動作 |
| `When` | **一個**受測動作 | 前置的準備動作、第二個動作 |
| `Then` | 使用者看得到的結果:應付金額、訂單狀態、通知 | 資料庫欄位、內部旗標等使用者看不到的東西 |

- `And` / `But` 延續上一句的類型,接在 When 後面的 `And` 也算 When
- 為什麼:When 有兩個動作,失敗時分不出是哪一個動作造成的;Then 驗資料庫內部,重構資料表就讓情境變紅,但使用者看到的行為根本沒變

## good example
- **放進購物車是前置狀態,寫在 Given**;When 只有「結帳」一個動作
```gherkin
Example: 結帳後訂單成立
  Given 會員 "Alice" 已登入
  And 購物車有商品 "鍵盤" 單價 1000 元 數量 1
  When 會員結帳
  Then 訂單狀態為 "已成立"
```

## bad example
- 同一個情境,但**把商品放進購物車寫成 When**;When 變成兩個動作,紅燈時分不出是加入購物車壞了還是結帳壞了
```gherkin
Example: 結帳後訂單成立
  Given 會員 "Alice" 已登入
  When 會員把 "鍵盤" 加入購物車
  And 會員結帳
  Then 訂單狀態為 "已成立"
```

## good example
- 邊界:訂單狀態存在資料庫裡,但**會員在「我的訂單」看得到它**,所以是可觀察的結果
```gherkin
Example: 結帳後訂單成立
  Given 會員 "Alice" 已登入
  And 購物車有商品 "鍵盤" 單價 1000 元 數量 1
  When 會員結帳
  Then 訂單狀態為 "已成立"
```

## bad example
- 邊界:同一個情境,句子裡沒有資料表名稱,但**`version` 是樂觀鎖用的內部欄位**,會員在任何地方都看不到它
```gherkin
Example: 結帳後訂單成立
  Given 會員 "Alice" 已登入
  And 購物車有商品 "鍵盤" 單價 1000 元 數量 1
  When 會員結帳
  Then 訂單的 version 欄位為 1
```

# Rule 6 [must] - 不寫一句做兩件事的連接句
- 一句 step 只陳述一件事;要用「和」「並且」「且」「同時」才講得完的,拆成兩句,第二句用 `And`
- 值本身含「和」(例如商品名稱)不算連接句
- 為什麼:連接句只匹配那一種組合,只要其中一半換了值或單獨出現,就得再寫一個 Step Definition,step 數量跟著組合爆炸,也沒辦法重用

## good example
- **登入與購物車內容拆成兩句**,兩句都能被別的情境單獨重用
```gherkin
Example: 結帳後訂單成立
  Given 會員 "Alice" 已登入
  And 購物車有商品 "鍵盤" 單價 1000 元 數量 1
  When 會員結帳
  Then 訂單狀態為 "已成立"
```

## bad example
- 同一個情境,但**登入與購物車內容用「並且」併成一句**;另一個情境只需要「已登入」,就得再寫一個 step
```gherkin
Example: 結帳後訂單成立
  Given 會員 "Alice" 已登入並且購物車有商品 "鍵盤" 單價 1000 元 數量 1
  When 會員結帳
  Then 訂單狀態為 "已成立"
```

## good example
- 邊界:句子裡有「和」,但**「鍵盤和滑鼠組」是一個商品的名稱**,是參數的值,這句仍然只陳述一件事
```gherkin
Example: 組合商品滿額免運
  Given 購物車有商品 "鍵盤和滑鼠組" 單價 1200 元 數量 1
  When 會員結帳
  Then 運費為 0 元
```

## bad example
- 邊界:看起來是在描述「一個結果」,但**運費與應付金額是兩個斷言**,用「且」黏成一句之後,只要驗運費的情境就用不了它
```gherkin
Example: 剛好 1000 元免運
  Given 購物車有商品 "鍵盤" 單價 1000 元 數量 1
  When 會員結帳
  Then 運費為 0 元且應付金額為 1000 元
```

# Rule 7 [must] - 同一個意思只用一種句型
- 同一個意思在所有 Feature File 裡都用同一句寫法,不寫同義不同句
- 比對 step 時不看關鍵字:`Given 訂單已成立` 與 `Then 訂單已成立` 綁到同一個 Step Definition;前置與結果要寫成不同的句子
- 為什麼:同義不同句會變成兩個 Step Definition,邏輯重複、日後只改到其中一個;前置與結果用同一句,會綁到同一段 glue,它要嘛只會設定狀態、要嘛只會斷言,另一邊就測錯了

## good example
- **前置寫「訂單已成立」、結果寫「訂單狀態為 "已成立"」**,兩句綁到不同的 Step Definition;兩個情境的結果也都用「訂單狀態為」這一種句型
```gherkin
Example: 已成立的訂單可以取消
  Given 會員 "Alice" 的訂單已成立
  When 會員取消訂單
  Then 訂單狀態為 "已取消"

Example: 結帳後訂單成立
  Given 會員 "Alice" 已登入
  And 購物車有商品 "鍵盤" 單價 1000 元 數量 1
  When 會員結帳
  Then 訂單狀態為 "已成立"
```

## bad example
- 同樣兩個情境,但**結果也寫成「訂單已成立」**;它和第一個情境的 Given 是同一句,綁到同一段只會建立訂單的 glue,Then 什麼都沒有驗
```gherkin
Example: 已成立的訂單可以取消
  Given 會員 "Alice" 的訂單已成立
  When 會員取消訂單
  Then 訂單狀態為 "已取消"

Example: 結帳後訂單成立
  Given 會員 "Alice" 已登入
  And 購物車有商品 "鍵盤" 單價 1000 元 數量 1
  When 會員結帳
  Then 會員 "Alice" 的訂單已成立
```

## good example
- 邊界:兩個 Feature File 都要放商品進購物車,**第二個檔沿用第一個檔已經有的句型**
```gherkin
# features/cart/checkout.feature
Given 購物車有商品 "鍵盤" 單價 1000 元 數量 1

# features/coupon/coupon.feature
Given 購物車有商品 "滑鼠" 單價 300 元 數量 2
```

## bad example
- 邊界:同樣的意思,第二個檔只是**換了語序與量詞**,讀起來都通順;但 Cucumber 視為兩個不同的 step,要多寫一份做同一件事的 glue
```gherkin
# features/cart/checkout.feature
Given 購物車有商品 "鍵盤" 單價 1000 元 數量 1

# features/coupon/coupon.feature
Given 購物車放入 2 件 "滑鼠",每件 300 元
```

# Rule 8 [should] - Background 只放每個 Example 都需要、讀者需要知道的前置
- Background 裡的每一句,這個 Feature(或 Rule)底下的每個 Example 都需要,而且讀情境的人需要知道它才看得懂
- 讀者不必知道的技術前置(清資料庫、建立 fake、開瀏覽器)放 `Before` hook;只有部分 Example 需要的前置,寫回那幾個 Example
- Background 很短、而且幾乎每個 Example 都需要時,可以為了可讀性保留,但要向使用者說明
- 為什麼:Background 會在每個 Example 前執行、也會被每個讀者讀到;放了技術細節,讀者要跳過雜訊才看到業務前提,放了部分 Example 才需要的前置,其他 Example 就帶著一個和它無關的狀態在跑

## good example
- **Background 只有「會員已登入」**,每個 Example 都需要,讀者也需要知道結帳的是會員
```gherkin
Feature: 結帳計價

  Background:
    Given 會員 "Alice" 已登入

  Example: 剛好 1000 元免運
    Given 購物車有商品 "鍵盤" 單價 1000 元 數量 1
    When 會員結帳
    Then 運費為 0 元

  Example: 999 元要收運費
    Given 購物車有商品 "滑鼠" 單價 999 元 數量 1
    When 會員結帳
    Then 運費為 60 元
```

## bad example
- 同一份 Feature,但 **Background 放了清空訂單資料表**;這是讀者不必知道的技術前置,應該放 `Before` hook
```gherkin
Feature: 結帳計價

  Background:
    Given 訂單資料表已清空
    And 會員 "Alice" 已登入

  Example: 剛好 1000 元免運
    Given 購物車有商品 "鍵盤" 單價 1000 元 數量 1
    When 會員結帳
    Then 運費為 0 元

  Example: 999 元要收運費
    Given 購物車有商品 "滑鼠" 單價 999 元 數量 1
    When 會員結帳
    Then 運費為 60 元
```

## good example
- 邊界:只有折扣的 Example 需要「黃金會員」,**所以它留在那一個 Example 裡**,Background 仍然只有每個 Example 都需要的那一句
```gherkin
Feature: 結帳計價

  Background:
    Given 會員 "Alice" 已登入

  Example: 剛好 1000 元免運
    Given 購物車有商品 "鍵盤" 單價 1000 元 數量 1
    When 會員結帳
    Then 運費為 0 元

  Example: 黃金會員小計 1000 元打 9 折
    Given 會員等級為 "黃金"
    And 購物車有商品 "鍵盤" 單價 1000 元 數量 1
    When 會員結帳
    Then 應付金額為 900 元
```

## bad example
- 邊界:同一份 Feature,把「黃金會員」也搬進 Background,看起來少寫了一行;但**免運的 Example 從此是用黃金會員在跑**,免運規則壞了還是折扣規則干擾了,分不出來
```gherkin
Feature: 結帳計價

  Background:
    Given 會員 "Alice" 已登入
    And 會員等級為 "黃金"

  Example: 剛好 1000 元免運
    Given 購物車有商品 "鍵盤" 單價 1000 元 數量 1
    When 會員結帳
    Then 運費為 0 元

  Example: 黃金會員小計 1000 元打 9 折
    Given 購物車有商品 "鍵盤" 單價 1000 元 數量 1
    When 會員結帳
    Then 應付金額為 900 元
```

# Rule 9 [should] - 先寫具體 Example,出現重複句型才收斂成 Scenario Outline
- 一開始每個情境都寫成具體的 Example;同一個句型只換資料的 Example 已經有兩三個,才收斂成 Scenario Outline
- 句型不同的 Example 不收斂,不用 placeholder 去填句子裡不同的字
- 只有一兩列、但使用者在 review 時明確要求先留表格給之後擴充時,可以先寫 Outline,但要向使用者說明
- 為什麼:一開始就寫 Outline,表格只有一兩列,讀者要在句子與表格之間來回對照才知道測什麼;為了收斂而把不同句型塞進 placeholder,一個 Outline 就混了不同的行為

## good example
- **一般、黃金兩個具體 Example 先寫好**;加入白金時三個 Example 只差資料,才收斂成 Outline
```gherkin
Scenario Outline: 會員等級折扣
  Given 會員等級為 "<level>"
  And 購物車有商品 "鍵盤" 單價 <price> 元 數量 1
  When 會員結帳
  Then 應付金額為 <payable> 元

  Examples:
    | level | price | payable |
    | 一般  | 1000  | 1000    |
    | 黃金  | 1000  | 900     |
    | 白金  | 1000  | 800     |
```

## bad example
- 同一條規則,但需求才剛提到黃金會員,**就先寫成只有一列的 Outline**;讀者得對照表格才知道測的是 900 元
```gherkin
Scenario Outline: 會員等級折扣
  Given 會員等級為 "<level>"
  And 購物車有商品 "鍵盤" 單價 <price> 元 數量 1
  When 會員結帳
  Then 應付金額為 <payable> 元

  Examples:
    | level | price | payable |
    | 黃金  | 1000  | 900     |
```

## good example
- 邊界:免運與折扣的 Example 都以「會員結帳」為動作,看起來很像;但**Then 一個驗運費、一個驗應付金額,句型不同**,所以各自保持具體 Example
```gherkin
Example: 剛好 1000 元免運
  Given 購物車有商品 "鍵盤" 單價 1000 元 數量 1
  When 會員結帳
  Then 運費為 0 元

Example: 黃金會員小計 1000 元打 9 折
  Given 會員等級為 "黃金"
  And 購物車有商品 "鍵盤" 單價 1000 元 數量 1
  When 會員結帳
  Then 應付金額為 900 元
```

## bad example
- 邊界:同樣兩個 Example,為了收斂成 Outline,**把 Then 裡不同的字也做成 placeholder**;表格每一列在驗不同的規則
```gherkin
Scenario Outline: 結帳計價
  Given 會員等級為 "<level>"
  And 購物車有商品 "鍵盤" 單價 1000 元 數量 1
  When 會員結帳
  Then <field>為 <amount> 元

  Examples:
    | level | field    | amount |
    | 一般  | 運費     | 0      |
    | 黃金  | 應付金額 | 900    |
```

# Rule 10 [should] - 參數超過 3 個改用 Data Table
- 一句 step 的參數超過 3 個,改成 Data Table,不再全部塞進句子
- 多筆同類資料(多個商品)也用 Data Table
- 參數雖然有 4 個、但讀起來是一句自然的話,而且整份 Feature 只出現一次時,可以留在句子裡,但要向使用者說明
- 為什麼:參數一多,句子變得難讀,每加一個欄位就得改句子、改 pattern、改 glue 的參數列;Data Table 加欄位只改表頭,句子與 pattern 都不動

## good example
- **商品有名稱、單價、數量、分類 4 個欄位,改用 Data Table**,句子只剩「購物車有以下商品」
```gherkin
Example: 周邊商品滿額免運
  Given 購物車有以下商品
    | name | price | qty | category |
    | 鍵盤 | 1200  | 1   | 周邊     |
    | 滑鼠 | 300   | 2   | 周邊     |
  When 會員結帳
  Then 運費為 0 元
```

## bad example
- 同一個情境,但 **4 個參數全塞在句子裡,兩個商品寫成兩句**;要再加「重量」欄位,句子、pattern、glue 全部要改
```gherkin
Example: 周邊商品滿額免運
  Given 購物車有商品 "鍵盤" 單價 1200 元 數量 1 分類 "周邊"
  And 購物車有商品 "滑鼠" 單價 300 元 數量 2 分類 "周邊"
  When 會員結帳
  Then 運費為 0 元
```

## good example
- 邊界:**名稱、單價、數量剛好 3 個參數**,沒有超過,留在句子裡讀起來最直接
```gherkin
Example: 剛好 1000 元免運
  Given 購物車有商品 "鍵盤" 單價 1000 元 數量 1
  When 會員結帳
  Then 運費為 0 元
```

## bad example
- 邊界:同一句只多了一個「折扣 10 %」,看起來還算短;但**參數已經是 4 個**,下一次再加欄位,這句就會繼續變長
```gherkin
Example: 折扣商品滿額免運
  Given 購物車有商品 "鍵盤" 單價 1200 元 數量 1 折扣 10 %
  When 會員結帳
  Then 運費為 0 元
```
