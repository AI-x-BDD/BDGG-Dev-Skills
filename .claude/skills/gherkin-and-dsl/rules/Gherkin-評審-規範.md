# Rule 1 [must] - 憲法的條文照著判,既有的違反不算必修
- `constitution_rules.py` 交回的條文和本檔某條標準要求相反時,照條文判,不照本檔;那一條在問題表的「標準」欄註明「依憲法」
- 例外:那條標準管的是 dsl-refine 鎖住的結構(Rule 原子化、單一 When、`@旅程` 與案例 tag、引號)時,照本檔判,摘要寫出它和哪一條條文衝突
- 評審對象違反條文也列成問題:「標準」欄寫 `憲法〈條文名稱〉`,條文是 must 列必修,should 列建議
- 評審對象在 `specs/truth/` 底下、這次 Plan 有 truth-changes.md 時,違反的地方不在它登記的範圍裡(登記的 Rule 與它底下的 Example),就不列進問題表,改列進報告的「既有違反」,不算必修也不算建議;違反的是憲法條文、本檔的標準或試寫判成的問題都一樣。腳本檢查的結果不適用這一條,照腳本的嚴重度
- 沒有 truth-changes.md 時(不走 SDD 流程,或整個資料夾都是這次新寫的),每一處都照常列進問題表
- 憲法沒有提到的,照本檔判
- 為什麼:本檔是給沒有約定的專案用的預設;團隊已經在憲法裡定好的寫法,照本檔判會把他們刻意的選擇報成問題。但 dsl-refine 鎖住的結構被下游腳本讀取,照條文放行,tasks 與 implement 會讀不到;把這次沒改到的舊 Rule 也列成必修,這次的迭代會被和它無關的東西擋住

## good example
- 範例資料沒有專案憲法;以 `examples/電商訂單與優惠/features/backend/優惠碼.feature:181` 的 Example 搭配一段**假設的**條文。條文寫明 Example 標題以案例 ID 開頭;**照條文判,不報 A3**
```
條文(假設)  constitution/dsl-refine/feature.md〈Example 標題以案例 ID 開頭〉
步驟        Example: TC-B-18 已過期的 SAVE150
判定        符合憲法;不列入問題表
```

## bad example
- 同一條假設的條文、同一個 Example,但**仍照本檔的 A3 報成問題**,要團隊把他們刻意加上的 TC-B-18 拿掉
```
條文(假設)  constitution/dsl-refine/feature.md〈Example 標題以案例 ID 開頭〉
步驟        Example: TC-B-18 已過期的 SAVE150
問題        A3 建議:Example 標題不是資料情境名稱,請拿掉 TC-B-18
```

## good example
- 邊界:假設的條文說同一張優惠碼的規則可以併成一條 Rule,**和 A2 相反,但 Rule 原子化是 dsl-refine 鎖住的結構**;A2 照本檔判,摘要寫出衝突。評審對象是假設把 `examples/電商訂單與優惠/features/backend/優惠碼.feature:17-70` 的兩條 SAVE150 Rule 併成一條
```
條文(假設)  constitution/dsl-refine/feature.md〈同一張優惠碼的規則併成一條 Rule〉
Rule        SAVE150 必須依條件使用(底下的 Example 驗的是「滿 1,500」與「全站限量 1,000 次」兩件事)
問題        A2 必修:Rule 沒有原子化;和條文〈同一張優惠碼的規則併成一條 Rule〉衝突,dsl-refine 的規範不可取代
```

## bad example
- 邊界:同一條假設的條文、同一條併起來的 Rule,**因為憲法有約定就把 A2 當成被覆寫**,沒有報
```
條文(假設)  constitution/dsl-refine/feature.md〈同一張優惠碼的規則併成一條 Rule〉
Rule        SAVE150 必須依條件使用(底下的 Example 驗的是「滿 1,500」與「全站限量 1,000 次」兩件事)
判定        憲法已有約定,不判
```

## good example
- 邊界:評審對象在 Truth,假設的條文要 Rule 標題帶編號;**這次登記的那條 Rule 不符合,列必修;沒登記的舊 Rule 列進既有違反**
```
條文(假設)        constitution/dsl-refine/feature.md〈Rule 標題以 BR-<兩位數> 開頭〉[must]
truth-changes.md  MODIFY specs/truth/features/backend/優惠碼.feature § Rule: SAVE150 要滿 1,500 才能用
問題              憲法〈Rule 標題以 BR-<兩位數> 開頭〉 必修:優惠碼.feature:17 這次修改的 Rule 標題沒有編號
既有違反          優惠碼.feature:45 Rule: SAVE150 全站限量 1,000 次(這次沒有登記)
```

## bad example
- 邊界:同一條假設的條文、同一份變更清單,**整個檔每一條舊 Rule 都列成必修**;判定變成不能開始,擋住它的是這次沒有改的 Rule
```
條文(假設)        constitution/dsl-refine/feature.md〈Rule 標題以 BR-<兩位數> 開頭〉[must]
truth-changes.md  MODIFY specs/truth/features/backend/優惠碼.feature § Rule: SAVE150 要滿 1,500 才能用
問題              憲法〈Rule 標題以 BR-<兩位數> 開頭〉 必修:優惠碼.feature:17、45、71、98
```

## good example
- 邊界:違反的是本檔自己的標準,不是憲法條文;**判法一樣:這次沒登記的舊 Rule 列進既有違反**。評審對象是假設 `examples/電商訂單與優惠/features/backend/優惠碼.feature` 在 Truth,這次只登記修改第 17 行的 Rule,第 45 行的舊 Rule 底下有一個 Example 標題用了案例編號
```
truth-changes.md  MODIFY specs/truth/features/backend/優惠碼.feature § Rule: SAVE150 要滿 1,500 才能用
第 45 行的 Rule   Example: TC-B-21 第 1,001 次使用(這次沒有登記)
問題表            (不列)
既有違反          A3:優惠碼.feature:52 Example 標題不是資料情境名稱
```

## bad example
- 邊界:同一份變更清單,**因為違反的是本檔的標準就照常列成問題**;dsl-refine 依規則不能動 CH 範圍以外的 Rule,這一項每次迭代都修不掉
```
truth-changes.md  MODIFY specs/truth/features/backend/優惠碼.feature § Rule: SAVE150 要滿 1,500 才能用
問題              A3 建議:優惠碼.feature:52 Example 標題不是資料情境名稱
```

# Rule 2 [must] - A2 Rule 原子化
- 標準 A2,嚴重度必修
- 一條 Rule 只驗一件可以單獨成立的業務規則,寫成「…必須…」「…不能…」這類讀得出驗證對象的句子
- 判斷方法:把 Rule 底下每個 Example 的標題念出來,聽起來像另一條規則(而不是同一條規則的另一組資料)時,這條 Rule 就沒有原子化
- 為什麼:一條 Rule 裝了好幾件事,某個 Example 失敗時說不清是哪一條規則壞了;Step Definition 也會為了同時滿足幾件事而寫出互相牽制的斷言

## good example
- 「告知不能使用的原因」與「訂單仍以不帶優惠碼的金額成立」是兩件可以各自成立的事,**分成兩條 Rule**;第一條底下的 Example 只是不同組資料(不存在的碼、已過期的碼…)。摘自 `examples/電商訂單與優惠/features/backend/優惠碼.feature:169-181`
```
  Rule: 不存在、已過期、已用過的優惠碼不能使用,並告知原因

    @TC-B-18 @S5
    Example: 不存在的 SAVE999
      Given "Amy" 的購物車寄送到 "本島",裡面有:
        | 商品     | 數量 |
        | 藍牙耳機 | 1    |
      When "Amy" 在購物車套用優惠碼 "SAVE999"
      And "Amy" 結帳
      Then 優惠碼 "SAVE999" 不能使用,原因是 "不存在"

    @TC-B-18 @S5
    Example: 已過期的 SAVE150
```
- 摘自 `examples/電商訂單與優惠/features/backend/優惠碼.feature:200-203`
```
  Rule: 優惠碼不能使用時,訂單仍必須以不帶優惠碼的金額成立

    @TC-B-18 @S5
    Example: 已過期的 SAVE150
```

## bad example
- 改寫自 `examples/電商訂單與優惠/features/backend/優惠碼.feature:169-214`:兩條規則**併成同一條 Rule**,句子用「而且」接上了第二件事;Example 標題仍是資料情境,但「已過期的 SAVE150」失敗時,說不清是「告知原因」還是「訂單仍成立」壞了
```
  Rule: 不存在、已過期、已用過的優惠碼不能使用,而且訂單仍必須以不帶優惠碼的金額成立

    Example: 不存在的 SAVE999
    Example: 已過期的 SAVE150
      …
      Then 優惠碼 "SAVE150" 不能使用,原因是 "已過期"
      And "Amy" 的訂單成立,狀態是 "待付款"
    Example: Amy 已經用過的 FREESHIP
```

## good example
- 邊界:一個 Example 裡有兩個結果(結帳被拒絕、被告知是哪個商品庫存不足),但**驗的都是「超過庫存時不能結帳,並指出是哪個商品」這一件事的兩面**,不用拆。摘自 `examples/電商訂單與優惠/features/backend/成立訂單.feature:13-24`
```
  Rule: 購物車數量超過庫存時不能結帳,並必須指出是哪個商品

    @TC-B-27 @商品庫存
    Example: 藍牙耳機只剩 1 件,購物車裡有 2 件
      Given "Amy" 是 "一般" 會員
      And "藍牙耳機" 的庫存剩 1 件
      And "Amy" 的購物車寄送到 "本島",裡面有:
        | 商品     | 數量 |
        | 藍牙耳機 | 2    |
      When "Amy" 結帳
      Then "Amy" 結帳 被拒絕,原因是 "庫存不足"
      And "Amy" 被告知 "藍牙耳機" 庫存不足
```

## bad example
- 邊界:改寫自 `examples/電商訂單與優惠/features/backend/優惠碼.feature:17-70`。Rule 看起來是一句話,Example 標題也都是資料情境;但**念出來,前兩個改變的是金額、後兩個改變的是全站使用次數**,驗的是「滿 1,500 才能使用」與「全站限量 1,000 次」兩條可以各自成立的規則
```
  Rule: SAVE150 必須依條件使用

    Example: 剛好滿 1,500 的行動電源
    Example: 差 1 元滿 1,500 的隨身碟
    Example: 全站已使用 999 次
    Example: 全站已使用 1,000 次
```

# Rule 3 [must] - B1 步驟只用業務語言
- 標準 B1,嚴重度必修
- 步驟句子裡不出現 HTTP 狀態碼、欄位名、錯誤碼、選擇器、API 路徑、函式名稱這類只有工程師看得懂的字;這些只能出現在 dsl.md 的測試撰寫語意欄
- 為什麼:Gherkin 是給 PM 與需求提出者驗收的;句子裡一出現技術字眼,他們就讀不懂這條情境在驗什麼,也沒辦法判斷它驗的對不對

## good example
- 句子講的是**會員遇到什麼**;狀態碼 422、`POINTS_OVER_LIMIT` 與 `pointsLimit` 欄位都留在 `features/backend/dsl.md` 的列舉與測試撰寫語意。摘自 `examples/電商訂單與優惠/features/backend/紅利點數與運費.feature:52-53`
```
      Then "Amy" 結帳 被拒絕,原因是 "超過紅利上限"
      And "Amy" 被告知這次最多可使用 598 點紅利
```

## bad example
- 改寫自 `examples/電商訂單與優惠/features/backend/紅利點數與運費.feature:52-53`:同一個檢查,但**句子裡直接寫了狀態碼、錯誤碼與回應欄位名**
```
      Then 回應的狀態碼是 422,code 為 POINTS_OVER_LIMIT
      And 回應的 pointsLimit 是 598
```

## good example
- 邊界:「使用紅利點數」是按鈕上的字、「599」是會員輸入的點數,**都是會員在畫面上看得到的**,不是技術字眼。摘自 `examples/電商訂單與優惠/features/frontend/結帳.feature:43`
```
      When "Amy" 輸入 599 點紅利並按下「使用紅利點數」
```

## bad example
- 邊界:改寫自 `examples/電商訂單與優惠/features/frontend/結帳.feature:43`。同一個動作,但**寫出了元素的 `data-testid`**;會員在畫面上看不到 `points-input` 與 `points-apply`,它們只該出現在 `features/frontend/dsl.md`
```
      When "Amy" 在 points-input 填入 599 並點擊 points-apply
```

# Rule 4 [should] - A1 Feature 依受測功能切分
- 標準 A1,嚴重度建議
- 一個 Feature File 放同一個受測功能的 Rule;檔名用團隊語言,看得出受測的動作或面向,例如「購物車」「套用折價券」「結帳」
- 測試計畫本來就以功能分節,或整份規格只有一個功能時,一個檔也可以
- 為什麼:以使用者故事或測試計畫的章節切檔,同一條業務規則會散在好幾個檔;要確認某個功能有沒有驗齊,得把所有檔讀完

## good example
- **一個功能一個檔**:優惠碼的規則不論是 SAVE150、WELCOME15 還是不能使用的碼,都在 `優惠碼.feature`,連測試計畫最後才補上的 TC-B-30 也在同一處。摘自 `examples/電商訂單與優惠/features/backend/優惠碼.feature:1-3`
```
Feature: 優惠碼
  一張訂單最多使用一個優惠碼,每個會員每個優惠碼限用一次(S5)。
  優惠碼不能使用時告知原因,訂單仍以不帶優惠碼的金額成立。
```
- 摘自 `examples/電商訂單與優惠/features/backend/優惠碼.feature:140-142`
```
  Rule: WELCOME15 的折抵不能超過 500

    @TC-B-30 @S5
```

## bad example
- 改寫自 `examples/電商訂單與優惠/testplan.md:16-47`:同樣的案例,但**依測試計畫的案例編號切檔**;優惠碼的規則分散在兩個檔,要確認 S5 有沒有驗齊得把兩個檔都讀完
```
features/backend/testplan-TC-B-01~15.feature   ← 含 SAVE150、FREESHIP
features/backend/testplan-TC-B-16~30.feature   ← 含 WELCOME15、不能使用的優惠碼
```

## good example
- 邊界:FREESHIP 會讓運費變成 0,看起來可以放進 `紅利點數與運費.feature`;但**它驗的是優惠碼的規則「FREESHIP 必須免運費」**,留在 `優惠碼.feature`。摘自 `examples/電商訂單與優惠/features/backend/優惠碼.feature:76-79`
```
  Rule: FREESHIP 必須免運費,離島也免

    @TC-B-15 @S5 @S7
    Example: 離島買一件 T恤
```

## bad example
- 邊界:改寫自 `examples/電商訂單與優惠/features/backend/優惠碼.feature:76-88`。同一條 Rule,**依它影響的金額項目搬進運費的檔**;要確認優惠碼有沒有驗齊,得同時看兩個檔
```
features/backend/優惠碼.feature           ← SAVE150、WELCOME15、不能使用的優惠碼
features/backend/紅利點數與運費.feature   ← 含「FREESHIP 必須免運費,離島也免」
```

# Rule 5 [should] - A3 Example 標題是資料情境名稱
- 標準 A3,嚴重度建議
- Example 的標題寫這一組資料的情境,例如「最後一件剛被買走」「數量超過庫存」,不重述 Rule,也不寫成另一條規則
- 為什麼:Rule 已經說了驗什麼;標題再寫一次規則,讀的人分不出同一條 Rule 底下的 Example 差在哪一組資料

## good example
- 標題只寫**這組資料是什麼**:同一台藍牙耳機,一個剛好用到上限、一個超過 1 點。摘自 `examples/電商訂單與優惠/features/backend/紅利點數與運費.feature:29-32`
```
  Rule: 要用的點數不能超過優惠碼之後商品金額的 20%

    @TC-B-22 @S6
    Example: 藍牙耳機 2,990 元,剛好用到上限 598 點
```
- 摘自 `examples/電商訂單與優惠/features/backend/紅利點數與運費.feature:44-45`
```
    @TC-B-22 @S6
    Example: 藍牙耳機 2,990 元,超過上限 1 點
```

## bad example
- 改寫自 `examples/電商訂單與優惠/features/backend/紅利點數與運費.feature:29-45`:同兩個 Example,但**標題重述了規則**,看不出兩者差在哪一組資料
```
  Rule: 要用的點數不能超過優惠碼之後商品金額的 20%

    @TC-B-22 @S6
    Example: 點數沒有超過 20% 時可以折抵

    @TC-B-22 @S6
    Example: 點數超過 20% 時不能結帳
```

## good example
- 邊界:標題裡有動作「從 1 件改成 2 件」,但**它描述的是這一組操作資料**,不是一條規則。摘自 `examples/電商訂單與優惠/features/frontend/購物車試算.feature:23-26`
```
  Rule: 改數量後,畫面的金額明細必須跟著更新

    @TC-F-01 @套用順序
    Example: 咖啡豆從 1 件改成 2 件
```

## bad example
- 邊界:改寫自 `examples/電商訂單與優惠/features/frontend/購物車試算.feature:26`。同一個 Example,標題改成「改數量後金額明細必須重算」;**這句話本身就是一條可以驗的規則**,應該是 Rule 而不是 Example 標題
```
    Example: 改數量後金額明細必須重算
```

# Rule 6 [should] - A4 只差資料的 Example 改用 Scenario Outline
- 標準 A4,嚴重度建議
- 同一條 Rule 底下的 Example,把參數與表格格子換成佔位符之後步驟完全相同,只差在值時,合併成一個 Scenario Outline;標題用 `<資料情境>` 這類欄位,讓展開後的名稱就是資料情境
- 步驟數或步驟順序不同的 Example 不合併,硬套只會讓 Examples 表多出一堆欄位
- 為什麼:同一段步驟複製好幾份,改其中一份時其他份容易忘了改;Outline 讓每一列只寫不同的那一點

## good example
- 三個會員等級只差等級與金額,**合成一個 Outline,每一列一組資料**。摘自 `examples/電商訂單與優惠/features/backend/會員折扣與滿額折.feature:16-34`
```
  Rule: 會員必須依等級打折

    Scenario Outline: <資料情境>
      Given "Amy" 是 "<會員等級>" 會員
      And "Amy" 的購物車寄送到 "本島",裡面有:
        | 商品     | 數量 |
        | 藍牙耳機 | 1    |
      When "Amy" 結帳
      Then 金額明細是:
        | 項目     | 金額       |
        | 會員折扣 | <會員折扣> |
        | 應付金額 | <應付金額> |

      @TC-B-08 @S3
      Examples:
        | 資料情境 | 會員等級 | 會員折扣 | 應付金額 |
        | 一般會員 | 一般     | 0        | 2990     |
        | 銀卡會員 | 銀卡     | 150      | 2840     |
        | 金卡會員 | 金卡     | 299      | 2691     |
```

## bad example
- 改寫自 `examples/電商訂單與優惠/features/backend/會員折扣與滿額折.feature:16-34`:同一組資料,但**每一組各寫一個完整的 Example**,步驟一模一樣
```
  Rule: 會員必須依等級打折

    Example: 銀卡會員
      Given "Amy" 是 "銀卡" 會員
      And "Amy" 的購物車寄送到 "本島",裡面有:
        | 商品     | 數量 |
        | 藍牙耳機 | 1    |
      When "Amy" 結帳
      Then 金額明細是:
        | 項目     | 金額 |
        | 會員折扣 | 150  |
        | 應付金額 | 2840 |

    Example: 金卡會員
      Given "Amy" 是 "金卡" 會員
      And "Amy" 的購物車寄送到 "本島",裡面有:
        | 商品     | 數量 |
        | 藍牙耳機 | 1    |
      When "Amy" 結帳
      Then 金額明細是:
        | 項目     | 金額 |
        | 會員折扣 | 299  |
        | 應付金額 | 2691 |
```

## good example
- 邊界:同一條「本島滿 1,500 免運」的 Rule 底下,Outline 只放兩個商品;**用 300 點的那個 Example 多了「持有點數」與「使用點數」兩步**,步驟數不同,另寫一個 Example。摘自 `examples/電商訂單與優惠/features/backend/紅利點數與運費.feature:83-87`
```
    Scenario Outline: <資料情境>
      Given "Amy" 的購物車寄送到 "本島",裡面有:
        | 商品   | 數量 |
        | <商品> | 1    |
      When "Amy" 結帳
```
- 摘自 `examples/電商訂單與優惠/features/backend/紅利點數與運費.feature:99-106`
```
    @TC-B-25 @S6 @S7
    Example: 行動電源 1,500 元用 300 點,用點數之後低於 1,500
      Given "Amy" 持有 300 點紅利
      And "Amy" 的購物車寄送到 "本島",裡面有:
        | 商品     | 數量 |
        | 行動電源 | 1    |
      When "Amy" 在購物車使用 300 點紅利
      And "Amy" 結帳
```

## bad example
- 邊界:改寫自 `examples/電商訂單與優惠/features/backend/紅利點數與運費.feature:83-111`。為了合併,**把點數做成三個欄位**;只有一列用得到,另外兩列被迫填 0,還多送一次「使用 0 點紅利」
```
    Scenario Outline: <資料情境>
      Given "Amy" 持有 <持有點數> 點紅利
      And "Amy" 的購物車寄送到 "本島",裡面有:
        | 商品   | 數量 |
        | <商品> | 1    |
      When "Amy" 在購物車使用 <使用點數> 點紅利
      And "Amy" 結帳
      Then 金額明細是:
        | 項目     | 金額       |
        | 紅利折抵 | <紅利折抵> |
        | 運費     | <運費>     |
        | 應付金額 | <應付金額> |

      Examples:
        | 資料情境                 | 商品     | 持有點數 | 使用點數 | 紅利折抵 | 運費 | 應付金額 |
        | 差 1 元滿 1,500 的隨身碟 | 隨身碟   | 0        | 0        | 0        | 80   | 1579     |
        | 剛好滿 1,500 的行動電源  | 行動電源 | 0        | 0        | 0        | 0    | 1500     |
        | 行動電源用 300 點        | 行動電源 | 300      | 300      | 300      | 0    | 1200     |
```

# Rule 7 [should] - A4 Outline 的資料依來源分成不同 Examples 區塊
- 標準 A4,嚴重度建議
- Outline 的資料列來自不同的測試案例時,每個案例一個 `Examples:` 區塊,各自帶那個案例的 tag
- 為什麼:tag 掛在 `Examples:` 區塊上;不同來源的列擠在同一個區塊,追溯時會把這些列都算成同一個案例

## good example
- 範例資料的每個 Outline 都只有一個來源,沒有現成的對照;以 `examples/電商訂單與優惠/features/backend/會員折扣與滿額折.feature:80-87` 為底,**假設**測試計畫把「3 台螢幕共 9,000」另外登記成案例 TC-B-31(範例資料裡沒有這個案例)。兩個來源**分成兩個區塊、各帶自己的 tag**
```
      @TC-B-11 @S4
      Examples:
        | 資料情境        | 商品   | 數量 | 滿額折 | 應付金額 |
        | 差 1 元滿 3,000 | 印表機 | 1    | 0      | 2999     |
        | 剛好滿 3,000    | 螢幕   | 1    | 300    | 2700     |
        | 差 1 元滿 6,000 | 投影機 | 1    | 300    | 5699     |
        | 剛好滿 6,000    | 筆電   | 1    | 800    | 5200     |

      @TC-B-31 @S4
      Examples:
        | 資料情境         | 商品 | 數量 | 滿額折 | 應付金額 |
        | 3 台螢幕共 9,000 | 螢幕 | 3    | 800    | 8200     |
```

## bad example
- 同一個假設,但**兩個來源的列收在同一個區塊**;「3 台螢幕共 9,000」那一列被追溯成 TC-B-11,TC-B-31 看起來沒有任何情境驗過
```
      @TC-B-11 @S4
      Examples:
        | 資料情境         | 商品   | 數量 | 滿額折 | 應付金額 |
        | 差 1 元滿 3,000  | 印表機 | 1    | 0      | 2999     |
        | 剛好滿 3,000     | 螢幕   | 1    | 300    | 2700     |
        | 差 1 元滿 6,000  | 投影機 | 1    | 300    | 5699     |
        | 剛好滿 6,000     | 筆電   | 1    | 800    | 5200     |
        | 3 台螢幕共 9,000 | 螢幕   | 3    | 800    | 8200     |
```

## good example
- 邊界:五列的門檻各不相同,但**都來自同一個案例 TC-B-11**,所以只有一個區塊,不依門檻再切。摘自 `examples/電商訂單與優惠/features/backend/會員折扣與滿額折.feature:80-87`
```
      @TC-B-11 @S4
      Examples:
        | 資料情境         | 商品   | 數量 | 滿額折 | 應付金額 |
        | 差 1 元滿 3,000  | 印表機 | 1    | 0      | 2999     |
        | 剛好滿 3,000     | 螢幕   | 1    | 300    | 2700     |
        | 差 1 元滿 6,000  | 投影機 | 1    | 300    | 5699     |
        | 剛好滿 6,000     | 筆電   | 1    | 800    | 5200     |
        | 3 台螢幕共 9,000 | 螢幕   | 3    | 800    | 8200     |
```

## bad example
- 邊界:改寫自 `examples/電商訂單與優惠/features/backend/會員折扣與滿額折.feature:80-87`。同五列,**依 3,000 與 6,000 兩個門檻切成兩個區塊**;同一個案例在追溯裡出現兩次,看起來像兩個案例
```
      @TC-B-11 @S4
      Examples:
        | 資料情境        | 商品   | 數量 | 滿額折 | 應付金額 |
        | 差 1 元滿 3,000 | 印表機 | 1    | 0      | 2999     |
        | 剛好滿 3,000    | 螢幕   | 1    | 300    | 2700     |

      @TC-B-11 @S4
      Examples:
        | 資料情境         | 商品   | 數量 | 滿額折 | 應付金額 |
        | 差 1 元滿 6,000  | 投影機 | 1    | 300    | 5699     |
        | 剛好滿 6,000     | 筆電   | 1    | 800    | 5200     |
        | 3 台螢幕共 9,000 | 螢幕   | 3    | 800    | 8200     |
```

# Rule 8 [should] - A5 Background 只抽真正共用的前置
- 標準 A5,嚴重度建議
- Feature 層級的 Background:該檔所有 Example(含 Outline)的 Given 都以這幾句開頭才抽;Rule 層級的 Background:該 Rule 至少兩個 Example 共用才抽
- 不為了湊出 Background 去搬動 Feature 或 Rule 的切分
- 為什麼:只有一個 Example 用到的前置放進 Background,讀的人得上下對照才知道這個 Example 從什麼狀態開始;為了抽 Background 改切分,功能的邊界就被執行細節牽著走

## good example
- 「優惠碼」的每個 Example **都從同一份商品目錄與一般會員 Amy 開始**,抽成 Feature 層級的 Background。摘自 `examples/電商訂單與優惠/features/backend/優惠碼.feature:5-15`
```
  Background:
    Given 商品目錄有:
      | 商品     | 品類 | 定價 | 特價 |
      | 藍牙耳機 | 3C   | 2990 |      |
      | 機械鍵盤 | 3C   | 3200 | 2680 |
      | 螢幕     | 3C   | 3000 |      |
      | 筆電     | 3C   | 6000 |      |
      | 隨身碟   | 3C   | 1499 |      |
      | 行動電源 | 3C   | 1500 |      |
      | T恤      | 服飾 | 590  |      |
    And "Amy" 是 "一般" 會員
```

## bad example
- 改寫自 `examples/電商訂單與優惠/features/backend/商品特價與品類活動.feature:5-33`:「商品特價與品類活動」有幾個 Example 驗的是金卡會員,**仍把「Amy 是一般會員」抽進 Feature 層級的 Background**,那幾個 Example 被迫從錯的狀態開始
```
  Background:
    Given 商品目錄有:
      | 商品     | 品類 | 定價 | 特價 |
      | 機械鍵盤 | 3C   | 3200 | 2680 |
      …
    And "Amy" 是 "一般" 會員

  Rule: 特價品不能再打會員折扣

    @TC-B-02 @S1 @S3
    Example: 金卡會員買特價的機械鍵盤
      Given "Amy" 是 "金卡" 會員   ← Background 已經把 Amy 建成一般會員,這條的前置被弄錯了
```

## good example
- 邊界:這條 Rule 只有一個 Example,**雖然它的 Given 和同檔別的 Rule 一樣以「Amy 是一般會員」開頭,也不抽 Rule 層級的 Background**。摘自 `examples/電商訂單與優惠/features/backend/成立訂單.feature:26-37`
```
  Rule: 訂單成立時必須扣掉購買的數量

    @TC-B-28 @成立訂單
    Example: 藍牙耳機庫存 10 件,買 2 件
      Given "Amy" 是 "一般" 會員
      And "藍牙耳機" 的庫存剩 10 件
      And "Amy" 的購物車寄送到 "本島",裡面有:
        | 商品     | 數量 |
        | 藍牙耳機 | 2    |
      When "Amy" 結帳
      Then "Amy" 的訂單成立,狀態是 "待付款"
      And "藍牙耳機" 的庫存變成 8 件
```

## bad example
- 邊界:改寫自 `examples/電商訂單與優惠/features/backend/成立訂單.feature:26-37`。同一條 Rule,**只有一個 Example 也抽了 Rule 層級的 Background**;Given 只是換了位置,讀的人反而要往上找
```
  Rule: 訂單成立時必須扣掉購買的數量

    Background:
      Given "Amy" 是 "一般" 會員
      And "藍牙耳機" 的庫存剩 10 件

    @TC-B-28 @成立訂單
    Example: 藍牙耳機庫存 10 件,買 2 件
      Given "Amy" 的購物車寄送到 "本島",裡面有:
        | 商品     | 數量 |
        | 藍牙耳機 | 2    |
      When "Amy" 結帳
```

# Rule 9 [should] - A6 Given、When、Then 各司其職
- 標準 A6,嚴重度建議
- Given 建立受測前的目標狀態,When 是受測的動作,Then 是預期的輸出;When 的句子不寫前置狀態或結果的字眼
- Journey 型的驗收可以讓 When 與 Then 交錯,每一段 Then 只驗它緊接的那個 When
- 為什麼:When 裡夾了狀態或結果,同一個動作會被寫成好幾種句子,Step Definition 也分不清哪些是要做的、哪些是要驗的

## good example
- 庫存與購物車的狀態放在 Given、結果放在 Then,**When 只寫動作**。摘自 `examples/電商訂單與優惠/features/backend/成立訂單.feature:16-24`
```
    Example: 藍牙耳機只剩 1 件,購物車裡有 2 件
      Given "Amy" 是 "一般" 會員
      And "藍牙耳機" 的庫存剩 1 件
      And "Amy" 的購物車寄送到 "本島",裡面有:
        | 商品     | 數量 |
        | 藍牙耳機 | 2    |
      When "Amy" 結帳
      Then "Amy" 結帳 被拒絕,原因是 "庫存不足"
      And "Amy" 被告知 "藍牙耳機" 庫存不足
```

## bad example
- 改寫自 `examples/電商訂單與優惠/features/backend/成立訂單.feature:16-24`:同一個情境,但**When 裡寫了庫存狀態與結果**。狀態塞進 When 必然會多出一個句型,主要違反的是本條
```
      When "藍牙耳機" 只剩 1 件時 "Amy" 結帳而失敗
```

## good example
- 邊界:WELCOME15 只限新會員,業務上叫「新會員套用」;**它仍然是套用優惠碼這個動作**,「新會員」的狀態由 Given 建立。摘自 `examples/電商訂單與優惠/features/backend/優惠碼.feature:143-149`
```
    Example: 3,000 元的螢幕,85 折折 450 元
      Given "Amy" 還沒成立過任何訂單
      And "Amy" 的購物車寄送到 "本島",裡面有:
        | 商品 | 數量 |
        | 螢幕 | 1    |
      When "Amy" 在購物車套用優惠碼 "WELCOME15"
      And "Amy" 結帳
```

## bad example
- 邊界:改寫自 `examples/電商訂單與優惠/features/backend/優惠碼.feature:143-149`。同一個動作寫成「還沒成立過任何訂單的 Amy 套用」;**拿掉了 Given,把狀態塞回了 When**。這樣寫必然會多出一個句型,主要違反的是本條
```
    Example: 3,000 元的螢幕,85 折折 450 元
      Given "Amy" 的購物車寄送到 "本島",裡面有:
        | 商品 | 數量 |
        | 螢幕 | 1    |
      When 還沒成立過任何訂單的 "Amy" 在購物車套用優惠碼 "WELCOME15"
      And "Amy" 結帳
```

# Rule 10 [should] - B2 語意一致的動作用同一個句型
- 標準 B2,嚴重度建議
- 兩句步驟做的動作 100% 相同、只差參數時,寫成同一個句型;判斷時只看動作本身,前置狀態與結果的字眼不算差異
- 為什麼:語意相同卻寫成兩種句子,就要實作兩個內容一樣的 Step Definition,改一個忘了改另一個時,兩邊的行為就分岔了

## good example
- 能用的 SAVE150 與會讓結帳被拒絕的第二個碼 FREESHIP,**都是同一個套用動作**,用同一個句型。摘自 `examples/電商訂單與優惠/features/backend/優惠碼.feature:223-225`
```
      When "Amy" 在購物車套用優惠碼 "SAVE150"
      And "Amy" 在購物車套用優惠碼 "FREESHIP"
      And "Amy" 結帳
```

## bad example
- 改寫自 `examples/電商訂單與優惠/features/backend/優惠碼.feature:223-225`:同兩個動作,但**依預期的結果把第二次套用寫成另一種句子**
```
      When "Amy" 在購物車套用優惠碼 "SAVE150"
      And "Amy" 嘗試再加入第二個優惠碼 "FREESHIP"
      And "Amy" 結帳
```

## good example
- 邊界:「加入購物車」與「改數量」送出的都是同一個 `PUT /api/carts/{cartId}/items/{商品}`,看起來是同一個動作;但**一個是按商品列表上的「加入購物車」,一個是在購物車的數量框填值**,畫面操作不同,所以是兩個句型。摘自 `examples/電商訂單與優惠/features/frontend/購物車試算.feature:18`
```
      When "Amy" 把 "藍牙耳機" 加入購物車
```
- 摘自 `examples/電商訂單與優惠/features/frontend/購物車試算.feature:31`
```
      When "Amy" 把 "咖啡豆" 的數量改成 2
```

## bad example
- 邊界:改寫自 `examples/電商訂單與優惠/features/frontend/購物車試算.feature:15-18`。同一個情境,**併成「改數量」的句型**;空購物車裡還沒有藍牙耳機的數量框,這句驗不到按下「加入購物車」的那一步
```
    Example: 空的購物車加入一副藍牙耳機
      Given "Amy" 的購物車寄送到 "本島",目前是空的
      And "Amy" 打開購物車頁
      When "Amy" 把 "藍牙耳機" 的數量改成 1
```

# Rule 11 [should] - B2 能拆成核心句型的句子就拆
- 標準 B2,嚴重度建議
- 一句步驟裡包著兩個以上可以各自成立的動作或檢查時,拆成幾句已有的核心句型
- 為什麼:複合句型只在一個地方用得到,卻要另外實作一個 Step Definition;拆成核心句型,實作與驗證都能重用

## good example
- 「套用優惠碼、使用點數、結帳」**拆成三句核心句型**。摘自 `examples/電商訂單與優惠/features/backend/成立訂單.feature:91-93`
```
      When "Amy" 在購物車套用優惠碼 "SAVE150"
      And "Amy" 在購物車使用 500 點紅利
      And "Amy" 結帳
```

## bad example
- 改寫自 `examples/電商訂單與優惠/features/backend/成立訂單.feature:91-93`:同一件事寫成**一個只用一次的複合句**
```
      When "Amy" 用優惠碼 "SAVE150" 與 500 點紅利結帳
```

## good example
- 邊界:「訂單成立,狀態是…」與「庫存變成…」驗的是同一次結帳的兩個面向,**各自是一條原子規則的檢查**,所以拆成兩句。摘自 `examples/電商訂單與優惠/features/backend/成立訂單.feature:36-37`
```
      Then "Amy" 的訂單成立,狀態是 "待付款"
      And "藍牙耳機" 的庫存變成 8 件
```

## bad example
- 邊界:改寫自 `examples/電商訂單與優惠/features/backend/成立訂單.feature:36-37`。同兩個檢查,**合成一句要求狀態與庫存一起寫的句子**;只想驗庫存的 Example 也被迫寫出訂單狀態
```
      Then "Amy" 的訂單成立,狀態是 "待付款",而且 "藍牙耳機" 的庫存變成 8 件
```

# Rule 12 [should] - B4 Data Table 只用在多列資料或超過三個參數
- 標準 B4,嚴重度建議
- 一句話要帶的資料有好幾列,或參數超過 3 個時才用 Data Table;只有一列、參數不超過 3 個,寫成一般句子
- 為什麼:一列一欄的表格讓 PM 讀規格時卡在表格與欄名上,句子本來一眼就能讀完

## good example
- 只有一個碼不能使用,**寫成一句話**。摘自 `examples/電商訂單與優惠/features/backend/優惠碼.feature:178`
```
      Then 優惠碼 "SAVE999" 不能使用,原因是 "不存在"
```

## bad example
- 改寫自 `examples/電商訂單與優惠/features/backend/優惠碼.feature:178`:同一個檢查,但**用了只有一列的表格**
```
      Then 下列優惠碼不能使用:
        | 優惠碼  | 原因   |
        | SAVE999 | 不存在 |
```

## good example
- 邊界:購物車裡有四樣商品,每樣有數量,**是多列資料**,用表格。摘自 `examples/電商訂單與優惠/features/backend/成立訂單.feature:85-90`
```
      And "Amy" 的購物車寄送到 "本島",裡面有:
        | 商品     | 數量 |
        | 牛仔褲   | 1    |
        | T恤      | 2    |
        | 帽子     | 1    |
        | 機械鍵盤 | 1    |
```

## bad example
- 邊界:改寫自 `examples/電商訂單與優惠/features/backend/成立訂單.feature:85-90`。同一個前置**拆成好幾句**,每句只描述一樣商品,反而讀不出這是同一台購物車的樣子
```
      And "Amy" 的購物車寄送到 "本島"
      And "Amy" 的購物車裡有 1 件 "牛仔褲"
      And "Amy" 的購物車裡有 2 件 "T恤"
      And "Amy" 的購物車裡有 1 件 "帽子"
      And "Amy" 的購物車裡有 1 件 "機械鍵盤"
```

# Rule 13 [should] - B4 Then 的表格不重抄 When 的欄位
- 標準 B4,嚴重度建議
- When 已經用表格列出輸入時,Then 不再用另一張表格把同樣的輸入抄一次;改成每一列同時寫輸入與預期(例如 Scenario Outline 的 Examples 表),或 Then 用不必重抄的一般句子
- 為什麼:同一組輸入寫兩次,兩張表的順序或內容一旦不一致,讀的人與 Step Definition 都不知道該信哪一張

## good example
- **一列就是一組輸入加預期**:商品寫在 Examples 表,運費與應付金額寫在同一列。摘自 `examples/電商訂單與優惠/features/backend/紅利點數與運費.feature:83-97`
```
    Scenario Outline: <資料情境>
      Given "Amy" 的購物車寄送到 "本島",裡面有:
        | 商品   | 數量 |
        | <商品> | 1    |
      When "Amy" 結帳
      Then 金額明細是:
        | 項目     | 金額       |
        | 運費     | <運費>     |
        | 應付金額 | <應付金額> |

      @TC-B-25 @S7
      Examples:
        | 資料情境                 | 商品     | 運費 | 應付金額 |
        | 差 1 元滿 1,500 的隨身碟 | 隨身碟   | 80   | 1579     |
        | 剛好滿 1,500 的行動電源  | 行動電源 | 0    | 1500     |
```

## bad example
- 改寫自 `examples/電商訂單與優惠/features/backend/紅利點數與運費.feature:83-97`:同一組資料,但**When 與 Then 各一張表,商品與數量抄了兩次**
```
    Example: 隨身碟與行動電源
      When 下列購物車各自結帳:
        | 商品     | 數量 |
        | 隨身碟   | 1    |
        | 行動電源 | 1    |
      Then 運費與應付金額依序是:
        | 商品     | 數量 | 運費 | 應付金額 |
        | 隨身碟   | 1    | 80   | 1579     |
        | 行動電源 | 1    | 0    | 1500     |
```

## good example
- 邊界:購物車一張表、Then 也一張表,看起來像兩張表各寫一次;但**Then 列的是金額明細的項目,沒有重抄商品或數量**。摘自 `examples/電商訂單與優惠/features/backend/成立訂單.feature:85-104`
```
      And "Amy" 的購物車寄送到 "本島",裡面有:
        | 商品     | 數量 |
        | 牛仔褲   | 1    |
        | T恤      | 2    |
        | 帽子     | 1    |
        | 機械鍵盤 | 1    |
      When "Amy" 在購物車套用優惠碼 "SAVE150"
      And "Amy" 在購物車使用 500 點紅利
      And "Amy" 結帳
      Then "Amy" 的訂單成立,狀態是 "待付款"
      And 金額明細是:
        | 項目         | 金額 |
        | 特價折扣     | 520  |
        | 品類活動折扣 | 590  |
        | 會員折扣     | 23   |
        | 滿額折       | 300  |
        | 優惠碼折抵   | 150  |
        | 紅利折抵     | 500  |
        | 運費         | 0    |
        | 應付金額     | 4027 |
```

## bad example
- 邊界:改寫自 `examples/電商訂單與優惠/features/backend/成立訂單.feature:85-104`。同一次結帳,**Then 改成依商品逐列列出折扣,把購物車表格的商品與數量又抄了一次**;兩張表的順序或數量一不一致,就不知道該信哪一張
```
      When "Amy" 在購物車套用優惠碼 "SAVE150"
      And "Amy" 在購物車使用 500 點紅利
      And "Amy" 結帳
      Then 各商品的折扣依序是:
        | 商品     | 數量 | 特價折扣 | 品類活動折扣 |
        | 牛仔褲   | 1    | 0        | 0            |
        | T恤      | 2    | 0        | 590          |
        | 帽子     | 1    | 0        | 0            |
        | 機械鍵盤 | 1    | 520      | 0            |
```

# Rule 14 [should] - B5 通知、畫面與原因一律是列舉參數
- 標準 B5,嚴重度建議
- 通知、畫面狀態、錯誤原因這類有固定幾種值的東西,在句子裡一律寫成參數,值對應 dsl.md 的列舉表;不為某一個值另寫一個固定文字的句型
- 為什麼:同一類東西有的是參數、有的是固定文字,就會為了一個值多出一個句型與一個 Step Definition,而且列舉表管不到那個值

## good example
- WELCOME15 擇優的兩種提示**用同一個句型**,值對應 `features/backend/dsl.md` 的列舉「提示」。摘自 `examples/電商訂單與優惠/features/backend/優惠碼.feature:117`
```
      Then "Amy" 收到提示 "已套用 WELCOME15,滿額折未套用"
```
- 摘自 `examples/電商訂單與優惠/features/backend/優惠碼.feature:133`
```
      Then "Amy" 收到提示 "已套用滿額折,WELCOME15 未套用"
```

## bad example
- 改寫自 `examples/電商訂單與優惠/features/backend/優惠碼.feature:117`、`:133`:同兩個檢查,但**「已套用 WELCOME15,滿額折未套用」被寫死在句型裡**
```
      Then "Amy" 收到「已套用 WELCOME15,滿額折未套用」的提示
      Then "Amy" 收到提示 "已套用滿額折,WELCOME15 未套用"
```

## good example
- 邊界:「結帳」是畫面上一顆固定的按鈕,**句子在講按下哪一顆鈕,不是在比對一個會變的值**,寫成固定文字。摘自 `examples/電商訂單與優惠/features/frontend/結帳.feature:18`
```
      When "Amy" 按下「結帳」
```

## bad example
- 邊界:改寫自 `examples/電商訂單與優惠/features/frontend/結帳.feature:18`。同一句,把按鈕名稱**也做成參數**;這個參數只會有一個值,列舉表裡多了一個沒有意義的列舉
```
      When "Amy" 按下 "結帳"
```

# Rule 15 [should] - B6 Then 的對象是前一個動作時不重抄 When
- 標準 B6,嚴重度建議
- Then 驗的就是緊接在它前面的那個 When 的結果時,句型不帶 When 句子參數,對象取「前一個動作」;「前一個動作」怎麼取,寫在 dsl.md 的共用定義
- Then 要指向更早的 When(中間隔了別的 When)時,才直接接那個 When 的原句
- 只有這兩種寫法,不另外發明改寫過的「動作引用」,例如「最後一次結帳」「第二個優惠碼」
- 為什麼:前一個動作就能指到時還把整句 When 抄進 Then,Then 與 When 兩處要同步,句型還多一個要求逐字相同、只出現一次的參數,改一個字另一邊就對不上;指向更早的 When 卻不寫原句,或寫成自創的說法,讀的人與 Step Definition 得自己猜對回哪一個動作

## good example
- 被拒絕的就是緊接在前面的結帳,**Then 不帶 When 句子,對象是前一個動作**。(假設的句型,範例資料沒有這一句)
```
      When "Amy" 結帳
      Then 前一個動作被拒絕,原因是 "庫存不足"
```

## bad example
- 同一個情境,但**把整句 When 又抄進 Then**;要同步兩處,句型也多了一個 When 句子參數
```
      When "Amy" 結帳
      Then "Amy" 結帳 被拒絕,原因是 "庫存不足"
```

## good example
- 邊界:被拒絕的是更早的「套用優惠碼」,中間隔了結帳,**前一個動作指不到它,所以直接接它的原句**。(假設的情境)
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

## good example
- 邊界:同一個情境,**直接接更早那個 When 的原句**,不必說明是第幾個動作。(假設的情境)
```
      When "Amy" 在購物車套用優惠碼 "FREESHIP"
      And "Amy" 結帳
      Then "Amy" 在購物車套用優惠碼 "FREESHIP" 被拒絕,原因是 "已用過"
```

## bad example
- 邊界:同一個情境,**改寫成自創的「優惠碼被拒絕」引用**;讀的人與 Step Definition 要自己把它對回哪一個 When,拿掉引號與「在購物車套用」之後,也比對不到原句
```
      When "Amy" 在購物車套用優惠碼 "FREESHIP"
      And "Amy" 結帳
      Then Amy 的 FREESHIP 優惠碼被拒絕,原因是 "已用過"
```
