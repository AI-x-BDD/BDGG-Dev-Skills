# Rule 1 [must] - 只產一份 feature,放在 features/acceptance/
- 總驗收只產一份 feature 檔,放在這次 Plan 資料夾(`specs/plans/<NNN>-<簡稱>/`)的 `features/acceptance/` 底下
- 不放進 `specs/truth/features/`(那裡是各端點的 Feature File),也不產 dsl.md
- 為什麼:這份 Gherkin 的顆粒度是總驗收,只描述這次迭代,後面才會拆成前後端各自的 Gherkin;放進 Truth 的端點資料夾會被當成其中一端的測試、每次回歸都跑,而 dsl.md 要等系統分析之後才能定義每個句子的語意,現在產出只會是憑空猜的

## good example
- 一份 feature 放在 **Plan 資料夾的 `features/acceptance/`**,沒有 dsl.md
```
specs/plans/002-in-game-chat/
├── spec.md
└── features/
    └── acceptance/
        └── 房內聊天.feature
```

## bad example
- 同一份驗收,但**拆成前後端各一份,還附了 dsl.md**;總驗收被切成兩端的測試,dsl.md 的句子語意也是憑空猜的
```
specs/truth/
└── features/
    ├── backend/
    │   ├── 房內聊天.feature
    │   └── dsl.md
    └── frontend/
        ├── 房內聊天.feature
        └── dsl.md
```

## good example
- 邊界:Truth 的 `features/` 已經有 `backend/`、`frontend/` 兩個資料夾,**`acceptance/` 仍然放在 Plan 資料夾,不放進 Truth**
```
specs/plans/002-in-game-chat/features/
└── acceptance/房內聊天.feature
specs/truth/features/
├── backend/
└── frontend/
```

## bad example
- 邊界:同一次迭代,為了「Feature File 都放在一起」,**把 `acceptance/` 放進 Truth 的 `features/` 底下**;它變成每次回歸都要跑的測試,下一次迭代的旅程還會和它的 `@旅程1` 撞名
```
specs/truth/features/
├── acceptance/房內聊天.feature
├── backend/
└── frontend/
```

# Rule 2 [must] - 不用 Rule 包裝
- feature 裡的每個旅程直接是 Feature 底下的 Example,不用 `Rule:` 包起來
- 為什麼:旅程型的 Example 同時驗很多條業務規則,硬套一個 Rule 會讓那條 Rule 裝了好幾件事,對不回任何一條可以單獨成立的規則;原子化的 Rule 留給後面拆前後端 Gherkin 時再用

## good example
- 旅程**直接放在 Feature 底下**,一個 Example 就是一條旅程
```
Feature: 電商購物與訂單履約

  @旅程1 @主流程
  Example: 金卡 Amy 買特價鍵盤、耳機與帽子,付款出貨到收貨完成
```

## bad example
- 同一條旅程,但**外面又包了一層 Rule**;這條 Rule 底下的 Example 驗的是折扣、庫存、付款、出貨好幾件事
```
Feature: 電商購物與訂單履約

  Rule: 買家必須能從結帳一路買到收貨

    @旅程1 @主流程
    Example: 金卡 Amy 買特價鍵盤、耳機與帽子,付款出貨到收貨完成
```

# Rule 3 [must] - Background 只放所有旅程共用的前置
- 所有旅程的 Given 都以它開頭才放進 Background
- 只有一條旅程用到的前置寫在那條旅程的 Given
- 為什麼:放進 Background 的前置會套用到每一條旅程;只有部分旅程需要的前置放進去,其他旅程就被迫從錯的狀態開始,PM 也得上下對照才讀得懂單一旅程

## good example
- 4 條旅程**都從同一份商品目錄開始**,商品目錄放進 Background
```
Background:
  Given 商品目錄有:
    | 商品     | 品類 | 定價 | 特價 |
    | 藍牙耳機 | 3C   | 2990 |      |
    | 機械鍵盤 | 3C   | 3200 | 2680 |
```

## bad example
- 同一份 feature,但 **Background 還放了「Amy 是金卡會員」**;旅程 2 的 Amy 是一般會員,旅程 3 根本沒有 Amy,它們都被迫從錯的狀態開始
```
Background:
  Given 商品目錄有:
    | 商品     | 品類 | 定價 | 特價 |
    | 藍牙耳機 | 3C   | 2990 |      |
    | 機械鍵盤 | 3C   | 3200 | 2680 |
  And "Amy" 是 "金卡" 會員
```

## good example
- 邊界:旅程 3 用不到機械鍵盤,但**商品目錄是 4 條旅程共同的起點**,所以仍屬 Background;「機械鍵盤庫存剩 5 件」只有旅程 1 需要,寫在旅程 1 自己的 Given
```
@旅程1 @主流程
Example: 金卡 Amy 買特價鍵盤、耳機與帽子,付款出貨到收貨完成
  Given "Amy" 是 "金卡" 會員
  And "機械鍵盤" 的庫存剩 5 件
```

## bad example
- 邊界:同一個庫存前置,**因為旅程 1 與旅程 2 都有機械鍵盤就搬進 Background**;旅程 2 要的是庫存剩 1 件,被 Background 的 5 件蓋掉,而旅程 3、4 根本用不到它
```
Background:
  Given 商品目錄有:
    | 商品     | 品類 | 定價 | 特價 |
    | 機械鍵盤 | 3C   | 3200 | 2680 |
  And "機械鍵盤" 的庫存剩 5 件
```

# Rule 4 [must] - 步驟只用業務語言
- 步驟句子不出現 HTTP 狀態碼、欄位名、錯誤碼、選擇器、API 路徑、函式名稱這類只有工程師看得懂的字
- 畫面上看得到的字(按鈕名稱、輸入的內容)是業務語言,可以寫
- 為什麼:這份 Gherkin 是給 PM 驗收「要 Demo 的流程」用的;句子一出現技術字眼,PM 就讀不懂旅程在驗什麼,也無法判斷驗得對不對

## good example
- 句子講的是**買家遇到什麼**,PM 讀得懂
```
When "Amy" 結帳
Then "Amy" 的訂單成立,狀態是 "待付款"
```

## bad example
- 同一個檢查,但**句子裡直接寫了狀態碼與欄位名**
```
When 呼叫 POST /orders 結帳
Then 回應狀態碼是 201,orderStatus 為 PENDING
```

## good example
- 邊界:「結帳」是畫面上一顆按鈕,**買家看得到,不是技術字眼**
```
When "Amy" 按下「結帳」
```

## bad example
- 邊界:同一個動作,但**寫出了元素的選擇器**;買家在畫面上看不到它
```
When "Amy" 點擊 [data-testid=checkout-btn]
```

# Rule 5 [must] - 被拒絕寫成「前一個動作被拒絕,原因是 "列舉值"」
- 緊接在動作之後驗的是被拒絕時,Then 寫成 `前一個動作被拒絕,原因是 "<原因>"`,原因是固定幾種的列舉值
- 被拒絕的是更早的動作(中間隔了別的 When)時,Then 直接接那個動作的原句:`<那個 When 的原句> 被拒絕,原因是 "<原因>"`
- 為什麼:被拒絕的寫法不固定,每種寫法就多一個句型;後面定義 DSL 時,「前一個動作」與列舉的原因才能各只定義一次

## good example
- 被拒絕的就是緊接在前面的結帳,**用「前一個動作」,原因是列舉值**
```
When "Amy" 結帳
Then 前一個動作被拒絕,原因是 "庫存不足"
```

## bad example
- 同一個情境,但**把整句 When 抄進 Then,原因也寫成自由文字**
```
When "Amy" 結帳
Then "Amy" 結帳失敗,畫面提示商品庫存不夠
```

## good example
- 邊界:被拒絕的是更早的「套用優惠碼」,中間隔了結帳,**「前一個動作」指不到它,所以直接接它的原句**
```
When "Amy" 在購物車套用優惠碼 "FREESHIP"
And "Amy" 結帳
Then "Amy" 在購物車套用優惠碼 "FREESHIP" 被拒絕,原因是 "已用過"
```

## bad example
- 邊界:同一個情境,Then 寫成「前一個動作」,但**前一個動作是結帳,不是被拒絕的套用優惠碼**;檢查的對象錯了
```
When "Amy" 在購物車套用優惠碼 "FREESHIP"
And "Amy" 結帳
Then 前一個動作被拒絕,原因是 "已用過"
```

# Rule 6 [should] - Example 標題是旅程的資料情境名稱
- Example 標題用一句話講出這條旅程是誰、用什麼資料、走到哪裡
- 不用案例編號、「驗證」「測試」這類字當標題
- 為什麼:PM 要靠標題決定 Demo 順序與要不要細讀;標題只有編號或「測試結帳功能」,他得讀完整條旅程才知道它在講什麼
- 例外:專案憲法對標題格式另有約定時,照憲法

## good example
- 標題講出**誰、什麼資料、走到哪裡**
```
Example: 金卡 Amy 買特價鍵盤、耳機與帽子,用 SAVE150 與 500 點紅利,付款出貨到收貨完成
```

## bad example
- 同一條旅程,但**標題只有編號與「驗證」**,PM 看不出它在講什麼
```
Example: TC-01 驗證主流程
```

## good example
- 邊界:標題很長,但**每一段都是這條旅程的資料或走向**,PM 讀標題就能決定要不要細讀
```
Example: 機械鍵盤只剩 1 件,Ben 先結帳卻沒付款,Amy 被擋下,等 Ben 的訂單逾時後買到
```

## bad example
- 邊界:標題很短,看起來乾淨,但**只說了功能、沒說資料與走向**
```
Example: 庫存搶購
```

# Rule 7 [should] - 前置放 Given,When 與 Then 交錯
- Given 建立旅程開始前的狀態,When 只寫動作,Then 只驗緊接在它前面那一段 When 的結果
- 旅程可以讓 When 與 Then 交錯;連續的 When 之間沒有要驗的結果時,合成一段,最後才接 Then
- 為什麼:旅程是一整段 Demo;所有 When 擠在前面、所有 Then 擠在最後,PM 看不出哪個動作造成哪個結果,出錯時也無從得知是哪一步壞了。前置狀態塞進 When,同一個動作會被寫成好幾種句型

## good example
- 結帳後驗訂單成立,付款後驗狀態,**每個 Then 都緊接在它驗的動作後面**
```
When "Amy" 結帳
Then "Amy" 的訂單成立,狀態是 "待付款"
When "Amy" 完成付款
Then "Amy" 的訂單狀態是 "已付款"
When "商家" 將 "Amy" 的訂單出貨
Then "Amy" 的訂單狀態是 "已出貨"
```

## bad example
- 同一段旅程,但**三個 When 擠在一起、結果全放最後**;PM 看不出「已付款」是哪個動作造成的
```
When "Amy" 結帳
And "Amy" 完成付款
And "商家" 將 "Amy" 的訂單出貨
Then "Amy" 的訂單成立,狀態是 "待付款"
And "Amy" 的訂單狀態是 "已付款"
And "Amy" 的訂單狀態是 "已出貨"
```

## good example
- 邊界:「新會員」是旅程開始前的狀態,**寫在 Given**;When 仍然只是「套用優惠碼」這個動作
```
Given "Cece" 還沒成立過任何訂單
When "Cece" 在購物車套用優惠碼 "WELCOME15"
```

## bad example
- 邊界:同一個動作,但**把「還沒成立過訂單」塞進 When**;這個動作會多出一個句型
```
When 還沒成立過任何訂單的 "Cece" 在購物車套用優惠碼 "WELCOME15"
```

# Rule 8 [should] - 多列資料用 Data Table,單列寫成句子
- 一句話要帶的資料有好幾列,或參數超過 3 個時,用 Data Table
- 只有一列、參數不超過 3 個時,寫成一般句子
- 為什麼:一列一欄的表格讓 PM 讀旅程時卡在表格與欄名上;而好幾列資料拆成好幾句,又讀不出它們是同一台購物車的樣子

## good example
- 購物車有三樣商品、每樣有數量,是多列資料,**用 Data Table**
```
And "Amy" 的購物車寄送到 "本島",裡面有:
  | 商品     | 數量 |
  | 機械鍵盤 | 1    |
  | 藍牙耳機 | 1    |
  | 帽子     | 1    |
```

## bad example
- 同一台購物車,但**拆成好幾句,每句只描述一樣商品**
```
And "Amy" 的購物車寄送到 "本島"
And "Amy" 的購物車裡有 1 件 "機械鍵盤"
And "Amy" 的購物車裡有 1 件 "藍牙耳機"
And "Amy" 的購物車裡有 1 件 "帽子"
```

## good example
- 邊界:只有一個優惠碼不能使用,**只有一列、兩個參數,寫成一句話**
```
Then "Amy" 在購物車套用優惠碼 "SAVE999" 被拒絕,原因是 "不存在"
```

## bad example
- 邊界:同一個檢查,但**用了只有一列的表格**
```
Then 下列優惠碼被拒絕:
  | 優惠碼  | 原因   |
  | SAVE999 | 不存在 |
```
