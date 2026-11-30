# Rule 1 [must] - 完全化解才轉綠並寫出理由
- 只有完全化解的 Force 才轉綠;每道 Force 都寫理由,擴充性寫成「擴充 X 時只要新增 Y,不必修改 Z」,行為變動性寫出變化現在落在哪些類別
- 化解了一部分的不轉綠,寫出還剩什麼
- 為什麼:套了模式不等於 Force 化解;沒寫理由,轉綠只是照模式卡宣稱,Phase 3 Step 1 的重新判斷關卡無從檢查,模式對照表上的 Force 也會和實際的類別圖對不起來

## good example
- 副本二08 題1 ⟨00:10:36–00:10:57⟩:**寫出擴充時新增什麼、不必修改什麼**
```
| 力1 | 是 | 三種開話題行為各封裝在一個 交友大師開話題策略 子類別,處理不了就交給 next |
| 力2 | 是 | 擴充新的開話題策略時只要新增一個 交友大師開話題策略 子類別,不必修改 交友大師 APP |
```

## bad example
- 同一題,**只寫套了什麼模式**
```
| 力1 | 是 | 已套責任鏈 |
| 力2 | 是 | 已套責任鏈 |
```

## good example
- 邊界:(推論,改寫題2)套了策略模式,但 `排序演算法套件.排序()` 裡還留著 `if 名稱 == "快速"` 來建立具體演算法;新增演算法仍要改套件,**擴充性不轉綠,寫出還剩什麼**
```
| 力2 | 否 | 新增演算法時,排序演算法套件.排序() 裡建立具體演算法的 if 還要加一個分支 |
```

## bad example
- 邊界:同一個設計,**角色都對到了就轉綠**;類別圖上有 Strategy 介面,但擴充時要改的地方還在
```
| 力2 | 是 | 擴充新的排序演算法時只要新增一個 排序演算法 實作類別 |
```

# Rule 2 [must] - 新浮現的 Force 只列出來,回關卡
- 套完之後新浮現的 Force,只寫進這一筆的「新浮現的 Force」,寫出力編號與落點;不在這一筆裡接著分類或套模式
- 寫完這一筆就回 Phase 3 Step 1 重新判斷關卡,由關卡把新 Force 寫進 §3.2、決定它組不組成候選 Problem、排第幾
- 為什麼:這一筆接著解,就同時處理了兩個 Problem,Resulting Context 分不出是哪一個模式化解了哪道 Force,關卡也沒機會重新排順序

## good example
- `templates/design.example.md` 候6:套完樣板方法之後,組一台機器人要認識 fsm module 的大量類別;**只列出來,回關卡**,之後由候7 處理
```
- 新浮現的 Force:力18(fsm module 的類別多、組法不規律,見候7)
```

## bad example
- (推論,改寫 design.example.md)同一個情況,**在候6 這一筆裡順手加上門面**
```
- 新浮現的 Force:力18 fsm module 的類別多 → 已加上 BotModule、BotDefinition 門面解掉
```

# Rule 3 [must] - 組裝寫出誰建立具體角色、怎麼交給 Context
- §6 這一筆的「組裝」寫出三件事:建立者是誰、建立了哪些具體角色、用什麼方式交給 Context(建構子注入、設定操作、串 next);只記下來,不算一道 Force,也不在 Resulting Context 表裡判轉綠
- 組裝落在 Context 自己身上(Context 自己 new 具體角色)時,新增具體角色仍要改 Context,擴充性不轉綠,照〈完全化解才轉綠並寫出理由〉寫出還剩什麼
- 課程的做法:Main 實體化整條責任鏈,next 與 MessageHandler 都從建構子依賴注入(副本二06 ⟨00:13:22⟩、⟨00:13:56–00:14:22⟩);擴充時新增 Concrete Handler,串上鏈並依賴注入 Context(副本二06 ⟨00:22:05–00:22:12⟩)
- 為什麼:角色表只畫出誰依賴誰,沒說具體角色從哪裡來;組裝沒寫,之後實作時只能自己猜建立方式,常常變成 Context 自己 new,擴充性在程式裡又退回去,設計文件上的轉綠和程式對不起來

## good example
- 副本二06 ⟨00:13:22⟩、⟨00:13:56–00:14:22⟩:**寫出 Main 建出整條鏈,next 與 Handler 都從建構子注入**
```
- 組裝:Main 建立每一個 Concrete Handler,以建構子傳入 next 串成整條責任鏈,再把鏈頭以建構子注入 Context
```

## bad example
- 同一題,**只寫「由外部交進來」**;看不出是誰建立、建立了哪些、用建構子還是設定操作交付
```
- 組裝:由外部交進來
```

## good example
- 邊界:(推論,改寫題2)排序演算法套件套了策略模式,**使用者建立具體演算法,以 `設定排序演算法()` 交給套件**;組裝在 Context 外面,擴充性可以轉綠
```
- 組裝:套件使用者建立泡沫排序、插入排序、快速排序其中一個,以 排序演算法套件.設定排序演算法() 交給套件
```

## bad example
- 邊界:(推論,改寫題2)同一個設計,**組裝寫成套件自己 new**;組裝落在 Context 身上,新增演算法還要改套件,Resulting Context 的力2 卻仍寫轉綠
```
- 組裝:排序演算法套件.排序() 依名稱 new 出對應的具體演算法
| 力2 | 是 | 擴充新的排序演算法時只要新增一個 排序演算法 實作類別 |
```

# Rule 4 [must] - 轉綠理由寫設計上為什麼成立,不寫實測
- 理由從這一筆的角色對照表與類別圖推得出來:變化落在哪些類別、擴充時新增什麼、不必修改什麼、Client 要認識哪些型別
- 不寫實測的結果(實際加一個新種類跑過、量依賴方向、跑測試);實測留給之後的架構驗收,模式對照表的「現在有幾種實作」「哪個 Scenario 用到」也由架構驗收補
- 為什麼:設計階段還沒有程式,寫進理由的實測不是編出來的,就是拿別的版本的結果充數;讀的人會以為已經驗過,架構驗收就少驗了這一道

## good example
- `templates/design.example.md` 候1:**從設計推得出擴充時要新增什麼、不必修改什麼**
```
| 力2 | 是 | 擴充新的狀態時只要新增一個 CommunityBotState 子類別、覆寫它要反應的事件並在 BotDefinition 寫一行,不必修改 CommunityBot 與 FiniteStateMachine |
```

## bad example
- (推論,改寫 design.example.md)同一道 Force,**寫成實測的結果**
```
| 力2 | 是 | 已實際新增一個 TestState 並跑過全部 Scenario,只改了 BotDefinition 一行,CommunityBot 與 FiniteStateMachine 的 diff 為 0 |
```

## good example
- 邊界:`templates/design.example.md` 候7 的力18 有寫數字,但**數的是設計上 Client 要認識的型別**,從類別圖數得出來,仍是設計推論
```
| 力18 | 是 | Client 認識的 fsm module 與插件型別從 10 個(FiniteStateMachine、State、SubMachineState、FinalState、Transition、Trigger、EventNameTrigger、Guard、Action、Event)降為 0 個;改用 bot module 的門面詞彙 8 個與內建條件行為 4 個;組法只有 BotDefinition 一種規律寫法 |
```

## bad example
- 邊界:(推論,改寫 design.example.md)同一道 Force 也寫數字,但**數字來自量測工具跑在程式上**;設計階段沒有程式可以量
```
| 力18 | 是 | 依賴分析工具量得應用層 import fsm module 的次數為 0,bot module → fsm module 依賴方向無違規 |
```
