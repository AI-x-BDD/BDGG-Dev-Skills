# 設計文件 — backend

> 端點:backend
> 入口契約:`specs/truth/contracts/backend.asyncapi.yaml`(循序圖的入口是它的操作,類別與操作命名沿用契約)
> 需求編號:`<plan>-FR-xxx`、`<plan>-NFR-xxx`,指到各次 Plan 的 spec.md
> 記號:`[擋]` 想往設計方向改、被規則擋下
> 編號前綴:`流` 流程、`變` 變化點、`精` 初步精煉、`力` Force、`候` 候選 Problem、`模` 模組

---

## 模式對照表

| 用了什麼模式 | 解決哪個 Force | 來自哪條需求 | 現在有幾種實作 | 哪個 Scenario 用到 |
|---|---|---|---|---|
| 狀態模式(候1) | 力1、力2 | 001-FR-002、001-NFR-001 | 待驗收 | 待驗收 |
| 樣板方法,組合取代繼承變體(候6,一併化解候4) | 力8、力9、力14、力15、力16 | 001-FR-003、001-NFR-001、001-NFR-002、001-NFR-005 | 待驗收 | 待驗收 |
| 指令模式(候3) | 力6、力7 | 001-NFR-001、001-NFR-002 | 待驗收 | 待驗收 |
| 複合模式(候2) | 力3、力4、力5、力14、力17 | 001-NFR-001、001-NFR-003、001-NFR-004 | 待驗收 | 待驗收 |
| 觀察者模式(候5) | 力10、力11 | 001-FR-002、001-NFR-006 | 待驗收 | 待驗收 |
| 門面模式(候7) | 力12、力18 | 001-NFR-007 | 待驗收 | 待驗收 |

---

## 1. Ⓐ 循序圖

### 1.1 流程清單

| # | 流程 | 旅程 | 入口操作 | 種類 | 涵蓋的需求 |
|---|---|---|---|---|---|
| 流1 | 管理員在預設對話狀態下 king | @旅程1 | `receiveNewMessage` | 主流程 | 001-FR-002、001-FR-003、001-FR-004、001-FR-005、001-FR-007 |
| 流2 | 第 10 人上線,預設對話切到互動 | @旅程2 | `receiveLogin` | 補充流程:主流程沒有的「登入事件與子狀態切換」 | 001-FR-001、001-FR-005 |
| 流3 | 互動狀態有新貼文,留言標記所有在線成員 | @旅程2 | `receiveNewPost` | 補充流程:主流程沒有的「論壇事件與留言」 | 001-FR-001、001-FR-005 |
| 流4 | 錄音:開始廣播、說話、停止廣播 | @旅程3 | `receiveGoBroadcasting`、`receiveSpeak`、`receiveStopBroadcasting` | 補充流程:主流程沒有的「廣播事件與錄音子狀態」 | 001-FR-001、001-FR-006 |
| 流5 | 知識王最後一題答對 -> 感謝參與,機器人廣播公布結果 | @旅程1 | `receiveNewMessage` | 補充流程:主流程只到出第 0 題 | 001-FR-007 |
| 流6 | 感謝參與 20 秒後回正常 | @旅程1 | `receiveTimeElapsed` | 補充流程:主流程沒有的「時間流逝」 | 001-FR-005、001-FR-007 |

### 1.2 關鍵情境循序圖

#### 流1:管理員在預設對話狀態下 king(@旅程1)

出現的模式:觀察者(候5)、狀態(候1)、樣板方法(候6,一併化解候4 的指令分派)、指令(候3)、複合(候2)、門面的內部接線(候7)

```mermaid
sequenceDiagram
    autonumber
    participant In as receiveNewMessage
    participant Com as Community
    participant Bot as CommunityBot
    participant Top as FiniteStateMachine(頂層)
    participant Normal as SubMachineBinding(normal)
    participant Leaf as StateBinding(DefaultConversationState)
    participant T as Transition(normal -> knowledgeKing)
    participant CG as CommandGuard(king)
    participant DQ as DeductQuotaAction(king)
    participant KK as SubMachineBinding(knowledgeKing)
    participant Q as StateBinding(QuestioningState)
    In->>Com: sendMessage(author, "king", [bot])
    Com->>Bot: handleEvent(new message)
    Note over Com,Bot: 觀察者:Community 對每個 CommunityObserver 通知
    Bot->>Top: handle(event)
    Top->>Normal: handle(event)
    Normal->>Leaf: handle(event)(normal 的子機轉交)
    Leaf->>Leaf: onChatMessage(message)
    Note over Leaf: 狀態:依目前的葉狀態回應
    Leaf->>Com: bot.sendMessage("good to hear", [author])
    Top->>T: isTriggeredBy(event)
    T->>CG: test(event)
    Note over T,CG: 樣板方法的步驟:觸發 -> 條件;標記 bot、內容是 king、Admin、額度 >= 5
    CG-->>T: true
    Top->>Normal: exit(event)
    Top->>DQ: execute(event)
    DQ->>Bot: deductQuota(5)
    Top->>KK: enter(event)
    Note over KK: 指令:進場的 BotAction 依序執行(StartGameAction)
    KK->>Q: enter(event)(knowledgeKing 的子機 start)
    Q->>Com: bot.sendMessage(第 0 題)
    Note over Q: 指令:ResetTimerAction、AskQuestionAction
```

#### 流2:第 10 人上線,預設對話切到互動(@旅程2)

出現的模式:複合(候2,子機內的轉移和頂層走同一個流程)、樣板方法(候6,條件換成 OnlineCountGuard)

```mermaid
sequenceDiagram
    autonumber
    participant In as receiveLogin
    participant Com as Community
    participant Bot as CommunityBot
    participant Top as FiniteStateMachine(頂層)
    participant Normal as SubMachineBinding(normal)
    participant Sub as FiniteStateMachine(normal 的子機)
    participant DC as StateBinding(DefaultConversationState)
    participant G as OnlineCountGuard(>= 10)
    participant IA as StateBinding(InteractingState)
    In->>Com: login(member)
    Com->>Bot: handleEvent(login)
    Bot->>Top: handle(event)
    Top->>Normal: handle(event)
    Normal->>Sub: handle(event)
    Sub->>DC: handle(event)
    Sub->>G: test(event)
    G->>Com: countOnlineMembers()
    G-->>Sub: true
    Sub->>DC: exit(event)
    Sub->>IA: enter(event)
    Note over Top,Sub: 頂層沒有 login 的轉移,不轉移
```

#### 流5:知識王最後一題答對,子機結束回到外層(@旅程1)

出現的模式:複合(候2,FinalState 與 exited)、指令(候3,AnnounceResultAction)

```mermaid
sequenceDiagram
    autonumber
    participant In as receiveNewMessage
    participant Com as Community
    participant Bot as CommunityBot
    participant Top as FiniteStateMachine(頂層)
    participant KK as SubMachineBinding(knowledgeKing)
    participant Sub as FiniteStateMachine(knowledgeKing 的子機)
    participant Q as StateBinding(QuestioningState)
    participant TJ as StateBinding(ThanksForJoiningState)
    participant F as FinalState
    In->>Com: sendMessage(author, 最後一題的答案, [bot])
    Com->>Bot: handleEvent(new message)
    Bot->>Top: handle(event)
    Top->>KK: handle(event)
    KK->>Sub: handle(event)
    Sub->>Q: handle(event)(onChatMessage:game.answer 計分)
    Sub->>TJ: enter(event)(GameFinishedGuard 成立)
    Note over TJ: 指令:ResetTimerAction、AnnounceResultAction
    Note over Sub,F: 20 秒後(receiveTimeElapsed)ThanksForJoining -> FinalState
    Sub->>F: enter(event)
    KK->>Top: handle(exited)
    Note over Top: 外層正在處理事件:exited 先排隊,處理完再取出
    Top->>KK: exit(event)
    Top->>Top: currentState = normal,enter(event)
```

### 1.3 變化點

| # | 變化點 | 樸素畫法 | 對到的 Force |
|---|---|---|---|
| 變1 | 流1 `CommunityBot.handleEvent`:依 currentState 把事件交給不同的大狀態 | 便利貼 `if currentState == normal -> normal.onChatMessage` | 力1、力2 |
| 變2 | 流1、流3 `NormalState.onChatMessage/onNewPost`:依子狀態(預設對話、互動)做法不同 | 便利貼 `if subState == defaultConversation -> ...` | 力1、力3 |
| 變3 | 流1 `CommunityBot` 執行指令:依 command.effect 做不同的事 | 便利貼列出五種 effect | 力8、力9 |
| 變4 | 流2 `CommunityBot.switchState`:目標是子狀態就交給大狀態 switchSubState,否則換大狀態 | 便利貼 | 力3、力4;新浮現「重複程式」(見 §2 精10) |
| 變5 | 流4 `RecordState`:依子狀態(等待、錄音中)分派三種廣播事件 | 便利貼 | 力1、力3 |
| 變6 | 流5 `ThanksForJoiningState.enter`:有人在廣播 -> 聊天訊息公布,否則機器人自己廣播;有無獲勝者 -> Tie! 或 The winner is | 便利貼 | 業務邏輯分支,不是擴充點(001-FR-007 只有這兩種),不交關卡 |
| 變7 | 流6 時間流逝:出題狀態看 1 小時、感謝參與看 20 秒 | 便利貼 | 力1 |
| 變8 | 流1~流5 `Community` 直接呼叫唯一的 `bot.handleEvent` | Community -> CommunityBot 的單一關聯 | 力10、力11 |

---

## 2. Ⓑ 初步精煉

| # | 關注點 | 修改 | 觸發理由 | 處置 |
|---|---|---|---|---|
| 精1 | 解耦①去除雙向關聯 | Message、Post、Comment -> Member(sender/author、tags)改成單向;Member 端不持有自己發過的訊息、貼文、留言 | Member 從來不需要找回自己發過的東西,雙向只讓建立時兩端都要設定 | 已改 |
| 精2 | 解耦②不和朋友的朋友說話 + 解耦①去除雙向關聯 | 成員的八個動作改成先交給 Community 轉手:`Member.sendMessage` -> `community.sendMessage(this, content, tags)`,同理 publishPost、comment、goBroadcasting、speak、stopBroadcasting(login、logout 本來就是);Community 再交給頻道並通知機器人。刪除頻道回呼社群的 notifyNewMessage、notifyNewPost、notifyGoBroadcasting、notifySpeak、notifyStopBroadcasting,頻道不再反向持有 Community | (a) Member 要先拿到 community、再拿到頻道才能發話,是和朋友的朋友說話(流1、流3、流4);(b) 頻道為了通知社群而反向持有 Community,只有一端有事件,屬非必要雙向;(只是轉手,不是中介者,不交關卡) | 已改 |
| 精3 | 解耦②(去掉多餘的轉手) | 刪 `CommunityBot.isSomeoneBroadcasting()`;感謝參與直接問 `community.isBroadcasting()` | 狀態已經持有 community,機器人在中間多轉一手,被迫知道它用不到的廣播狀態 | 已改 |
| 精4 | 封裝 | 開 `KnowledgeKingGame.answer(member : Member, answer : String) : boolean`,內部判對錯、每題第一位答對才加分;`addScore` 改私有,`isCorrectAnswer` 刪除 | QuestioningState 被迫知道遊戲的計分規則(先判對錯、再看是不是第一位、再加分,流5) | 已改 |
| 精5 | 解耦④區分主動和被動 | 保留雙向 Community <-> CommunityBot:主動方是 Community(驗證登入、維護在線名單、決定通知誰),CommunityBot 只開 `handleEvent` 被動接收;機器人以成員身分發話時走 Community 的公開操作(精2) | 兩端都有事件:社群有事件要通知機器人,機器人要以成員身分在社群發話(只標明主被動,結構不變) | 已改 |
| 精6 | 解耦④區分主動和被動 | 保留雙向 CommunityBot <-> State(currentState / bot):主動方是 CommunityBot(持有目前狀態、切換時呼叫 enter);狀態只透過 `bot.switchState`、`bot.sendMessage` 請求。[擋] 原本想把「誰決定下一個狀態」從 CommunityBot 搬走、讓狀態回傳下一個狀態 | 未來會新增狀態與轉移(001-NFR-001) | 轉關卡(力1、力2) |
| 精7 | 萃取 | [擋] 想替 `handleEvent` 的「事件種類 x 目前狀態」雙重分派(變1、變2、變5、變7)抽出共同的狀態介面 | 會新增狀態(001-NFR-001) | 轉關卡(力1、力2) |
| 精8 | 萃取 | [擋] 想把指令執行依 `command.effect` 的分岔(變3)抽成多型的指令 | 會新增指令(001-NFR-005) | 轉關卡(力8、力9) |
| 精9 | 萃取 | [擋] 想把 Community 直接呼叫唯一 `bot.handleEvent`(變8)萃取成通知介面 | 會換成另一款機器人(001-NFR-006) | 轉關卡(力10、力11) |
| 精10 | 萃取 | [擋] 三個含子狀態的狀態各寫一份 `switchSubState` 與子狀態分派(變4、變5),想萃取成共用的子狀態機 | 擴充新的含子狀態的狀態、子狀態任意深度(001-NFR-001、001-NFR-003、001-NFR-004);不必重寫轉移流程(001-NFR-001) | 轉關卡(力3、力4、力5;新浮現「重複程式」) |
| 精11 | 萃取 | [擋] 各狀態的進場行為寫死在 `enter()`(如 knowledgeKing.enter 建立遊戲並出題),想改成可注入 | 進場行為要能注入(001-NFR-002) | 轉關卡(力6、力7) |
| 精12 | 封裝 | 檢查:所有屬性已是私有;新開的查詢只回剛好的值(countOnlineMembers 回 int、listOnlineMembers 回成員清單的複本) | 狀態類別只需要在線人數與名單,不該拿到 Community 的成員集合本身(無結構修改) | 已改 |
| 精13 | 封裝(資訊在誰身上就由誰負責) | 「只有錄音者能下 stop-recording」的檢查放在握有錄音者資訊的應用層:`RecorderOnlyCondition`(持有 record,`test(bot, event)` 比對事件作者是不是 `record.getRecorder()`),組裝時當成 stop-recording 指令轉移的額外條件;`BotDefinition.command` 有 `condition : BotCondition[0..1]`;Command 只留 name、requiredQuota、permission(Admin、Anyone) | Command 沒有錄音者的資訊,放在 Command 只能從外面塞函式進去(001-FR-006) | 已改 |
| 精14 | 解耦(去除非必要的長期關聯) | 狀態、條件、行為不以關聯長期持有 bot:`BotCondition.test(bot : CommunityBot, event : CommunityEvent)`、`BotAction.execute(bot : CommunityBot, event : CommunityEvent)`;CommunityBotState 私有的 `- bot : CommunityBot[0..1]` 由 bot module 在 defineBot 時接上(應用層看不到接線),子類別以受保護的 `bot() : CommunityBot` 取用;需要社群時用 `bot.getCommunity()` | 狀態與 Action 只在執行當下需要 bot,若在建立時就要拿到,會和 defineBot 才產生 bot 形成循環建構 | 已改 |
| 精15 | 封裝(建立順序寫進門面) | defineBot(id, quota, definition) 先建 CommunityBot、再依定義建 FSM 並把 bot 接到每個狀態與步驟;manageBots(community, bots) 讓機器人加入社群、上線、register、啟動 FSM。定義本身不需要 bot,建立順序只有一種 | 「定義」與「產生 bot」的先後不寫死在門面裡,組裝端就得自己記得順序 | 已改 |

---

## 3. 重新判斷關卡

### 3.1 候選 Problem 判定

| 候選 Problem | 組成 | 判定 | 證據 |
|---|---|---|---|
| 候1 | 力1 x 力2 | 已解 | §6 候1 |
| 候2 | 力3 x 力4 x 力5 x 力14 x 力17 | 已解 | §6 候2 |
| 候3 | 力6 x 力7 | 已解 | §6 候3 |
| 候4 | 力8 x 力9 | 已解 | 由 §6 候6 的結構化解,不另套模式 |
| 候5 | 力10 x 力11 | 已解 | §6 候5 |
| 候6 | 力14 x 力15 x 力16 | 已解 | §6 候6;力14 的子狀態切換由 §6 候2 化解 |
| 候7 | 力12 x 力18 | 已解 | §6 候7 |

### 3.2 關卡浮現的 Force

| # | 類型 | 填滿的關鍵句型 | 來源需求 |
|---|---|---|---|
| 力14 | 重複程式 | NormalState、RecordState、KnowledgeKingState 的 onXxx() 與 CommunityBot.switchState() 這多道行為之間有部分重複:都是「在某狀態下發生某事件、符合條件就轉移,並依序執行 exit、轉移本身的 action、entry」 | 001-NFR-001 |
| 力15 | 行為變動性 | 但這些重複的程式碼中又有部分行為是不同的:觸發的事件(新訊息、登入、廣播、時間流逝)、條件(線上人數 >= 10、標記機器人且內容是 king、管理員、額度足夠、滿 20 秒)與行為(切子狀態、扣額度、出題、發 Record Replay)各自變化,三組彼此獨立 | 001-NFR-001、001-NFR-002 |
| 力16 | 擴充性(樣板方法卡第三道) | 開發同類型行為(新的狀態轉移)時,被迫以撰寫重複程式再加以改寫的方式實作,希望能只實作變動之處就好 | 001-NFR-001 |
| 力17 | 擴充性(FSM 模組的 OCP) | 調整轉移、擴充狀態、擴充 Trigger/Guard/Action、支援或取消子狀態機時不必修改 FiniteStateMachine | 001-NFR-001、001-NFR-004 |
| 力18 | 高結構複雜度 | 1. fsm module 中存在許多的類別/介面(FiniteStateMachine、State、Transition、Trigger、Guard、Action、Event、EventNameTrigger) 2. 類別/介面之間的關係錯綜複雜,組成較不規律(一台機器人要同時組 State 子類別、Transition、三種步驟介面的實作與 Command) | 001-NFR-007 |

### 3.3 掛著的 Force

| # | Force | 為什麼仍掛著 |
|---|---|---|
| 力13 | 指令執行前的權限與額度控制(001-FR-004) | 控制已由 CommandGuard 與應用層條件承接(落在握有資訊的一方);代理人卡的「不可修改既有程式」「透明度」兩道在 spec.md 找不到對應的 NFR,湊不齊 |

---

## 4. 類別圖

### 4.1 模1 community

```mermaid
classDiagram
    class Community {
        <<新增>>
        +login(Member member) void
        +logout(Member member) void
        +sendMessage(Member author, String content, List~Member~ tags) void
        +publishPost(Member author, String id, String title, String content, List~Member~ tags) void
        +comment(Member author, Post post, String content, List~Member~ tags) void
        +goBroadcasting(Member member) void
        +speak(Member member, String content) void
        +stopBroadcasting(Member member) void
        +elapse(Duration duration) void
        +countOnlineMembers() int
        +listOnlineMembers() List~Member~
        +isBroadcasting() boolean
        +registerObserver(CommunityObserver observer) void
        +unregisterObserver(CommunityObserver observer) void
    }
    class CommunityObserver {
        <<新增 interface>>
        +handleEvent(CommunityEvent event) void
    }
    class CommunityEvent {
        <<新增>>
        +getName() String
        +clone() Event
        +getMember() Member
        +getMessage() Message
        +getPost() Post
        +getContent() String
        +getDuration() Duration
    }
    class Member {
        <<新增>>
        +getId() String
        +getRole() Role
        +getCommunity() Community
    }
    class Role {
        <<新增 enumeration>>
        Admin
        Member
    }
    class Channel {
        <<新增 abstract>>
    }
    class ChatRoom {
        <<新增>>
        +addMessage(Message message) Message
    }
    class Forum {
        <<新增>>
        +addPost(Post post) Post
    }
    class Broadcast {
        <<新增>>
        +goBroadcasting(Member member) boolean
        +stopBroadcasting(Member member) boolean
        +isBroadcasting() boolean
    }
    class Message {
        <<新增>>
        +getSender() Member
        +getContent() String
        +getTags() List~Member~
    }
    class Post {
        <<新增>>
        +addComment(Comment comment) void
        +getAuthor() Member
        +getComments() List~Comment~
    }
    class Comment {
        <<新增>>
        +getAuthor() Member
        +getContent() String
    }
    class Duration {
        <<新增>>
        +toSeconds() long
    }
    ChatRoom --|> Channel
    Forum --|> Channel
    Broadcast --|> Channel
    Community *-- ChatRoom
    Community *-- Forum
    Community *-- Broadcast
    Community o-- Member : members、onlineMembers
    Community --> CommunityObserver : observers
    ChatRoom *-- Message
    Forum *-- Post
    Post *-- Comment
    Message --> Member : sender、tags
    Post --> Member : author、tags
    Comment --> Member : author、tags
    Member --> Role
    CommunityEvent ..|> Event : 實作(模2)
```

### 4.2 模2 fsm module

```mermaid
classDiagram
    class FiniteStateMachine {
        <<新增>>
        +start(Event event) void
        +handle(Event event) void
        +getCurrentState() State
    }
    class State {
        <<新增 abstract>>
        +enter(Event event) void
        +exit(Event event) void
        +handle(Event event) void
    }
    class Transition {
        <<新增>>
        +isTriggeredBy(Event event) boolean
    }
    class Trigger {
        <<新增 interface>>
        +matches(Event event) boolean
    }
    class Guard {
        <<新增 interface>>
        +test(Event event) boolean
    }
    class Action {
        <<新增 interface>>
        +execute(Event event) void
    }
    class Event {
        <<新增 interface>>
        +getName() String
        +clone() Event
    }
    class EventNameTrigger {
        <<新增>>
        +matches(Event event) boolean
    }
    FiniteStateMachine *-- Transition : transitions
    FiniteStateMachine --> State : currentState
    FiniteStateMachine --> Event : queue
    Transition --> State : from 0..1、to
    Transition --> Trigger
    Transition --> Guard : 0..1
    Transition --> Action : actions {ordered}
    State --> Action : entryActions、exitActions {ordered}
    EventNameTrigger ..|> Trigger
```

### 4.3 模3 fsm submachine plugin

```mermaid
classDiagram
    class SubMachineState {
        <<新增>>
        +enter(Event event) void
        +exit(Event event) void
        +handle(Event event) void
    }
    class FinalState {
        <<新增>>
    }
    SubMachineState --|> State
    FinalState --|> State
    SubMachineState --> FiniteStateMachine : machine、parent
```

### 4.4 模4 bot module

```mermaid
classDiagram
    class BotModule {
        <<新增>>
        +defineBot(String id, int quota, BotDefinition definition) CommunityBot
        +manageBots(Community community, List~CommunityBot~ bots) void
    }
    class BotDefinition {
        <<新增>>
        +initial(CommunityBotState state, BotCondition condition) BotDefinition
        +when(CommunityBotState from, String eventName, BotCondition condition, CommunityBotState to, List~BotAction~ actions) BotDefinition
        +command(CommunityBotState from, Command command, CommunityBotState to, List~BotAction~ actions, BotCondition condition) BotDefinition
        +subMachine(CommunityBotState state, BotDefinition definition) BotDefinition
        +finish(CommunityBotState from, String eventName, BotCondition condition) BotDefinition
        +onEnter(CommunityBotState state, List~BotAction~ actions) BotDefinition
    }
    class CommunityBot {
        <<新增>>
        +handleEvent(CommunityEvent event) void
        +deductQuota(int amount) boolean
        +hasQuota(int amount) boolean
    }
    class CommunityBotState {
        <<新增 abstract>>
        +onChatMessage(Message message) void
        +onNewPost(Post post) void
        +onLogin(Member member) void
        +onLogout(Member member) void
        +onGoBroadcasting(Member member) void
        +onSpeak(Member member, String content) void
        +onStopBroadcasting(Member member) void
        +onTimeElapsed(Duration duration) void
        +onEnter() void
    }
    class BotCondition {
        <<新增 interface>>
        +test(CommunityBot bot, CommunityEvent event) boolean
    }
    class BotAction {
        <<新增 interface>>
        +execute(CommunityBot bot, CommunityEvent event) void
    }
    class Command {
        <<新增>>
        +checkPermission(Member member) boolean
        +getName() String
        +getRequiredQuota() int
    }
    class CommandPermission {
        <<新增 enumeration>>
        Admin
        AnyMember
    }
    class OnlineCountGuard {
        <<新增>>
        +test(CommunityBot bot, CommunityEvent event) boolean
    }
    class ElapsedGuard {
        <<新增>>
        +test(CommunityBot bot, CommunityEvent event) boolean
        +reset() void
    }
    class BroadcastingGuard {
        <<新增>>
        +test(CommunityBot bot, CommunityEvent event) boolean
    }
    class ResetTimerAction {
        <<新增>>
        +execute(CommunityBot bot, CommunityEvent event) void
    }
    class StateBinding {
        <<新增>>
        +enter(Event event) void
        +handle(Event event) void
    }
    class SubMachineBinding {
        <<新增>>
        +enter(Event event) void
    }
    class GuardBinding {
        <<新增>>
        +test(Event event) boolean
    }
    class ActionBinding {
        <<新增>>
        +execute(Event event) void
    }
    class CommandGuard {
        <<新增>>
        +test(CommunityBot bot, CommunityEvent event) boolean
    }
    class DeductQuotaAction {
        <<新增>>
        +execute(CommunityBot bot, CommunityEvent event) void
    }
    BotModule ..> BotDefinition
    BotModule ..> CommunityBot
    BotModule ..> Community
    BotDefinition --> CommunityBotState
    BotDefinition --> BotCondition
    BotDefinition --> BotAction
    BotDefinition --> Command
    CommunityBot --|> Member
    CommunityBot ..|> CommunityObserver
    CommunityBot --> FiniteStateMachine : fsm
    CommunityBotState --> CommunityBot : bot 0..1
    Command --> CommandPermission
    OnlineCountGuard ..|> BotCondition
    ElapsedGuard ..|> BotCondition
    BroadcastingGuard ..|> BotCondition
    ResetTimerAction ..|> BotAction
    ResetTimerAction --> ElapsedGuard : timer
    StateBinding --|> State
    StateBinding --> CommunityBotState
    SubMachineBinding --|> SubMachineState
    SubMachineBinding --> CommunityBotState
    GuardBinding ..|> Guard
    GuardBinding --> BotCondition
    ActionBinding ..|> Action
    ActionBinding --> BotAction
    CommandGuard ..|> BotCondition
    CommandGuard --> Command
    CommandGuard --> BotCondition : extra 0..1
    DeductQuotaAction ..|> BotAction
    DeductQuotaAction --> Command
```

### 4.5 模5 application layer

```mermaid
classDiagram
    class WaterballBotApp {
        <<新增>>
        +defineWaterballBot(BotModule botModule, int quota) CommunityBot
    }
    class NormalState {
        <<新增>>
    }
    class RecordState {
        <<新增>>
        +setRecorder(Member member) void
        +getRecorder() Member
    }
    class KnowledgeKingState {
        <<新增>>
    }
    class DefaultConversationState {
        <<新增>>
        +onChatMessage(Message message) void
        +onNewPost(Post post) void
        +onEnter() void
    }
    class InteractingState {
        <<新增>>
        +onChatMessage(Message message) void
        +onNewPost(Post post) void
        +onEnter() void
    }
    class WaitingState {
        <<新增>>
    }
    class RecordingState {
        <<新增>>
        +onSpeak(Member member, String content) void
        +takeSpeeches() List~String~
    }
    class QuestioningState {
        <<新增>>
        +onChatMessage(Message message) void
    }
    class ThanksForJoiningState {
        <<新增>>
    }
    class KnowledgeKingGame {
        <<新增>>
        +restart() void
        +askQuestion() Question
        +askNextQuestion() Question
        +hasNextQuestion() boolean
        +answer(Member member, String answer) boolean
        +decideWinner() Member
    }
    class Question {
        <<新增>>
        +getNumber() int
        +getContent() String
        +getAnswer() String
    }
    class AskQuestionAction {
        <<新增>>
        +execute(CommunityBot bot, CommunityEvent event) void
    }
    class AnnounceResultAction {
        <<新增>>
        +execute(CommunityBot bot, CommunityEvent event) void
    }
    class StartGameAction {
        <<新增>>
        +execute(CommunityBot bot, CommunityEvent event) void
    }
    class PlayAgainAction {
        <<新增>>
        +execute(CommunityBot bot, CommunityEvent event) void
    }
    class SetRecorderAction {
        <<新增>>
        +execute(CommunityBot bot, CommunityEvent event) void
    }
    class ReplayAction {
        <<新增>>
        +execute(CommunityBot bot, CommunityEvent event) void
    }
    class GameFinishedGuard {
        <<新增>>
        +test(CommunityBot bot, CommunityEvent event) boolean
    }
    class RecorderOnlyCondition {
        <<新增>>
        +test(CommunityBot bot, CommunityEvent event) boolean
    }
    WaterballBotApp ..> BotModule
    WaterballBotApp ..> BotDefinition
    NormalState --|> CommunityBotState
    RecordState --|> CommunityBotState
    KnowledgeKingState --|> CommunityBotState
    DefaultConversationState --|> CommunityBotState
    InteractingState --|> CommunityBotState
    WaitingState --|> CommunityBotState
    RecordingState --|> CommunityBotState
    QuestioningState --|> CommunityBotState
    ThanksForJoiningState --|> CommunityBotState
    KnowledgeKingState --> KnowledgeKingGame : game
    QuestioningState --> KnowledgeKingGame : game
    ThanksForJoiningState --> KnowledgeKingGame : game
    KnowledgeKingGame *-- Question
    AskQuestionAction ..|> BotAction
    AnnounceResultAction ..|> BotAction
    StartGameAction ..|> BotAction
    PlayAgainAction ..|> BotAction
    SetRecorderAction ..|> BotAction
    ReplayAction ..|> BotAction
    GameFinishedGuard ..|> BotCondition
    RecorderOnlyCondition ..|> BotCondition
    AskQuestionAction --> KnowledgeKingGame
    AnnounceResultAction --> KnowledgeKingGame
    StartGameAction --> KnowledgeKingGame
    PlayAgainAction --> KnowledgeKingGame
    GameFinishedGuard --> KnowledgeKingGame
    SetRecorderAction --> RecordState
    RecorderOnlyCondition --> RecordState
    ReplayAction --> RecordingState
    ReplayAction --> RecordState
```

---

## 5. Ⓓ 軟體架構

### 5.1 模組表

| # | 模組 | 程式位置 | Level | 改變原因 | 內含類別 |
|---|---|---|---|---|---|
| 模1 | community | `src/community/` | L0 | 核心競爭力:Waterball 社群本身的規則(頻道、成員、訊息、登入、廣播);不依賴機器人,機器人透過 CommunityObserver 依賴它(001-FR-001、001-NFR-006) | Community、Member、Role、Channel、ChatRoom、Forum、Broadcast、Message、Post、Comment、CommunityEvent、CommunityObserver、Duration |
| 模2 | fsm module | `src/fsm/` | L0 | 核心競爭力:有限狀態機的通用流程與抽象(001-NFR-001、001-NFR-002) | FiniteStateMachine、State、Transition、Trigger、Guard、Action、Event、EventNameTrigger |
| 模3 | fsm submachine plugin | `src/fsm_plugin/` | L1 | 豐富的選項:子狀態機是可選的插件(001-NFR-004) | SubMachineState、FinalState |
| 模4 | bot module | `src/bot/`(門面內部在 `src/bot/internal/`) | L2 | 整合的易用性:社群機器人模組當門面,讓開發者用最少量的程式定義機器人(001-NFR-007);也放各款機器人通用的部分;fsm 的型別只在本模組內部出現 | 門面:BotModule、BotDefinition;門面詞彙:CommunityBot、CommunityBotState、BotCondition、BotAction、Command、CommandPermission;內建條件行為:OnlineCountGuard、ElapsedGuard、ResetTimerAction、BroadcastingGuard;內部(應用層看不到):CommandGuard、DeductQuotaAction、StateBinding、SubMachineBinding、GuardBinding、ActionBinding |
| 模5 | application layer | `src/waterball/` | L3 | 應用:這一款 Waterball 機器人的狀態、指令設定與知識王、錄音的行為(001-FR-002~001-FR-007);接收契約操作、轉成 Community 呼叫的入口屬最外層,不在本模組 | WaterballBotApp、NormalState、RecordState、KnowledgeKingState、DefaultConversationState、InteractingState、WaitingState、RecordingState、QuestioningState、ThanksForJoiningState、KnowledgeKingGame、Question、AskQuestionAction、AnnounceResultAction、GameFinishedGuard、RecorderOnlyCondition、ReplayAction、SetRecorderAction、StartGameAction、PlayAgainAction |

- 抽象放在較穩定的模組:Trigger、Guard、Action、Event、State 在 L0 的 fsm module;CommunityObserver 在 L0 的 community;具體的 Guard/Action 在 L2、L3

### 5.2 依賴方向檢查

| 依賴 | 方向 | 結果 |
|---|---|---|
| 模3 -> 模2(SubMachineState 繼承 State、持有 FiniteStateMachine) | 指向較穩定的一方 | 過;模2 完全不認識模3(001-NFR-004) |
| 模1 -> 模2(CommunityEvent 實作 Event) | 同為 L0,指向純抽象的介面 | 過;模2 不認識社群(001-NFR-002) |
| 模4 -> 模1、模2、模3 | 指向較穩定的一方 | 過;BotDefinition.subMachine 用到插件,等於 bot module 選用了插件 |
| 模5 -> 模4 | 指向較穩定的一方 | 過 |
| 模5 -> 模1(只用事件內容型別 CommunityEvent、Message、Post、Member、Duration 與 Community) | 指向較穩定的一方 | 過;這些型別本來就出現在 bot module 的公開介面(onChatMessage(message)、BotCondition.test(bot, event)、bot.getCommunity() 等) |
| 模5 -> 模2、模3 | 無 | 過;門面的簽章只用 bot module 的型別,fsm 與插件只在 bot module 內部(001-NFR-007) |
| 循環 | 無 | 過 |

### 5.3 模擬需求變化

| 改變原因 | 模擬的需求變化 | 動到的模組 | 結果 |
|---|---|---|---|
| 核心競爭力(社群) | 訊息內容上限從 1000 字改成 2000 字 | 模1 | 過 |
| 核心競爭力(fsm) | 新增「定時觸發」的 Trigger 種類 | 模2(新增一個 Trigger 實作) | 過 |
| 豐富的選項 | 取消支援子狀態機 | 模3 拿掉;bot module(模4)的 subMachine、finish 與 SubMachineBinding 跟著拿掉,用到子機的機器人(模5)要改寫成平的狀態機;模2 不改 | 過(模2 不動;模4 是選用插件的那一方,屬預期) |
| 整合的易用性 | BotDefinition 加一種「任何狀態都適用的指令」寫法 | 模4 | 過 |
| 應用 | 新增一個指令 dance(額度 1,任何成員,進入新的跳舞狀態) | 模5(新增狀態類別、Command 設定與一行 BotDefinition) | 過 |

---

## 6. 模式紀錄

### 候1 狀態模式

- 候選 Problem:候1,力1 x 力2
- 需求出處:001-FR-002、001-FR-005~001-FR-007、001-NFR-001
- 落點:`CommunityBot.handleEvent` 依 currentState 分岔(變1)

#### Force 填空

| 力編號 | 句型 | 填空後全文 | 來源需求 |
|---|---|---|---|
| 力1 | Force-BV（狀態型） | 當 CommunityBot 中處於不同的狀態下，會引起多道行為上的變化，好比 NormalState, RecordState 兩者狀態下的 onChatMessage() 的行為不同，以及 NormalState, RecordState, KnowledgeKingState 三者狀態下的 onGoBroadcasting()、onTimeElapsed() 的行為也不同 （越多例子，代表變化越強） | 001-FR-002、001-FR-005、001-FR-006、001-FR-007 |
| 力2 | Force-擴充性(狀態模式卡) | 擴充新的狀態時，不必修改既有的 CommunityBot | 001-NFR-001 |

#### 分類

- 行為型 → Force-BV(狀態型):兩道 Force 都在 CommunityBot.handleEvent 依 currentState 分岔,而且隨狀態變的不只一個操作(聊天訊息、廣播、時間流逝)

#### Problem

- 組成:力1 x 力2
- 問題:CommunityBot 在不同狀態下回應同一個事件的做法各不相同,而且擴充新的狀態時不想修改 CommunityBot,如何設計?

#### 角色對照表

- 模式:狀態模式(基本版)

| 角色 | 模式卡上的操作 | 對應類別.操作 | 既有或新增 | 哪一步長出來 |
|---|---|---|---|---|
| Context | `+ 操作 1() : void`、`+ 操作 2() : void`,便利貼「state.操作 1()」 | FiniteStateMachine.handle(event : Event) : void,便利貼「currentState.handle(event)」;CommunityBot.handleEvent 只委派 fsm.handle(event) | 新增 | 萃取共同行為 |
| Context -> 狀態 | 關聯 `- state`,兩端 `1` | FiniteStateMachine -> State,`- currentState`,`1` | 新增 | 委派 |
| 狀態 | 抽象類別,`+ 操作 1()`、`+ 操作 2()`,便利貼「預設行為」 | CommunityBotState(bot module 門面給應用層的抽象狀態):onChatMessage(message)、onNewPost(post)、onLogin(member)、onLogout(member)、onGoBroadcasting(member)、onSpeak(member, content)、onStopBroadcasting(member)、onTimeElapsed(duration),便利貼「預設行為:不反應」;fsm 看到的 State 由 bot module 內部的 StateBinding 承擔,依事件名稱分派到這 8 個 onXxx | 新增 | 萃取共同行為 |
| 狀態 A | 覆寫部分操作 | DefaultConversationState、InteractingState:onChatMessage、onNewPost、onLogin、onLogout | 既有 | 封裝行為變種 |
| 狀態 B | 覆寫部分操作 | WaitingState、RecordingState:onGoBroadcasting、onSpeak、onStopBroadcasting | 既有 | 封裝行為變種 |
| 狀態 C | 覆寫部分操作 | QuestioningState、ThanksForJoiningState:onChatMessage、onTimeElapsed | 既有 | 封裝行為變種 |

- 連帶修改:大狀態 NormalState、RecordState、KnowledgeKingState 不是本模式的角色,它們是子機的外殼(候2 的 Composite),具體狀態由葉狀態承擔

#### Resulting Context

| Force | 轉綠? | 理由 |
|---|---|---|
| 力1 | 是 | 各狀態的回應封裝在各自的 CommunityBotState 葉子類別;FiniteStateMachine 只把事件交給 currentState,CommunityBot 不再依狀態分岔 |
| 力2 | 是 | 擴充新的狀態時只要新增一個 CommunityBotState 子類別、覆寫它要反應的事件並在 BotDefinition 寫一行,不必修改 CommunityBot 與 FiniteStateMachine |

- 取捨:無
- 組裝:由 BotModule.defineBot 依 BotDefinition 建立 FiniteStateMachine,把每個 CommunityBotState 包進 StateBinding(候7)
- 新浮現的 Force:無
- 和其他模式共用的角色:無

### 候2 複合模式

- 候選 Problem:候2,力3 x 力4 x 力5 x 力14 x 力17
- 需求出處:001-NFR-001、001-NFR-003、001-NFR-004
- 落點:NormalState、RecordState、KnowledgeKingState 各自持有子狀態、各寫一份 switchSubState 與事件轉手

#### Force 填空

| 力編號 | 句型 | 填空後全文 | 來源需求 |
|---|---|---|---|
| 力3 | Force-樹狀結構 | 1. 結構存在至少一個遞迴關聯(狀態 包含 一台子狀態機,子狀態機裡的狀態又可以再包含子狀態機:RecordState 包含 WaitingState、RecordingState) 2. 嚴格階層關係，不能存在循環關聯、每個物件最多只能有一個父親 | 001-NFR-003、001-FR-006 |
| 力4 | Force-擴充性(複合模式卡) | 未來擴充不同種 含子狀態機的狀態(NormalState、RecordState、KnowledgeKingState 這類) 或 一般狀態(WaitingState、RecordingState 這類) 等等新的結構成員類別時，皆不必修改 Client(FiniteStateMachine)所依賴的既有程式碼 | 001-NFR-001、001-NFR-004 |
| 力5 | Force-結構變動性 | 結構中的組成類別或是類別之間的關係可能會新增或改變，好比未來可能會有更多不同種 含子狀態機的狀態 或 一般狀態(子子狀態機、子子子狀態機…) | 001-NFR-003 |

#### 分類

- 結構型 → 複合模式:Force 落在 State 與它包含的子狀態機之間的遞迴結構,橫跨 State、FiniteStateMachine 兩個介面

#### Problem

- 組成:力3 x 力4 x 力5
- 問題:狀態可以包含一台子狀態機、子狀態機裡的狀態又可以再包含子狀態機(任意深度),而且未來會出現更多種含子機的狀態與一般狀態,擴充(甚至拿掉子狀態機功能)時不想修改 FiniteStateMachine,如何設計?

#### 角色對照表

- 模式:複合模式(基本版)

| 角色 | 模式卡上的操作 | 對應類別.操作 | 既有或新增 | 哪一步長出來 |
|---|---|---|---|---|
| Client | actor -> Component | FiniteStateMachine(只呼叫 currentState.enter/exit/handle,不認識子狀態機) | 既有 | 既有 |
| Component | `<<interface>>`,`+ 操作() : void` | State.enter(event)、exit(event)、handle(event)(fsm module 的抽象類別) | 既有 | 既有 |
| Composite | `+ 操作() : void`;-> Component(`*`) | SubMachineState(fsm submachine plugin):handle(event) -> machine.handle(event),子機走到 FinalState 就往外層送 Event「exited」;enter(event) -> 自己的 entryActions,再 machine.start(event);exit(event) -> machine.getCurrentState().exit(event),再自己的 exitActions。-> Component:SubMachineState -> FiniteStateMachine(`- machine`,1),子機的轉移 from/to 與 currentState 就是它的子狀態(`*`)。應用層的大狀態(NormalState、RecordState、KnowledgeKingState)繼承門面的 CommunityBotState,由 bot module 內部的 SubMachineBinding(繼承 SubMachineState)承擔 Composite,子機由 `BotDefinition.subMachine(state, definition)` 建立 | 新增 | 萃取共同行為 |
| Leaf A | `+ 操作() : void` | 一般狀態:CommunityBotState 的葉子類別(DefaultConversationState、InteractingState、WaitingState、RecordingState、QuestioningState、ThanksForJoiningState),由 bot module 內部的 StateBinding 包住 | 既有 | 既有 |
| Leaf B | `+ 操作() : void` | FinalState(fsm submachine plugin):子機的結束狀態,由 `BotDefinition.finish(from, eventName, condition)` 在門面內部建立;外層用 `when(state, BotDefinition.finished, …)` 接 | 新增 | 封裝行為變種 |

- 連帶修改:如下
  - FiniteStateMachine 不加「子機完成」的處理(001-NFR-004);SubMachineState -> FiniteStateMachine(`- parent`,外層)用來送 exited,外層用一般的 EventNameTrigger("exited") 接
  - FiniteStateMachine 依序處理事件(run-to-completion):處理中收到的事件(如子機送出的 exited)先排進 `- queue : Event[0..*]`(存複本,Event 開 `clone() : Event`),處理完再取出
  - Transition.from 是 `0..1`:from 為空就是初始轉移,可帶 guard,`FiniteStateMachine.start(event)` 選第一條 guard 成立的初始轉移進入
  - 不開 FiniteStateMachine -> State 的 -states(狀態集合從轉移推得出來)
  - 組裝要用到的具體步驟:BroadcastingGuard(有人在廣播)、GameFinishedGuard(題目答完)、ReplayAction(發 Record Replay、清空錄音)、SetRecorderAction(記下錄音者)、StartGameAction(開新的一場並發 started)、PlayAgainAction(發 gonna start again 並開新的一場)

#### Resulting Context

| Force | 轉綠? | 理由 |
|---|---|---|
| 力3 | 是 | SubMachineState 是一個 State、又持有一台 FiniteStateMachine,子機裡的狀態也可以是 SubMachineState,任意深度;每個狀態只會出現在一台機器裡,只有一個父 |
| 力4 | 是 | 擴充新的含子機的狀態只要在 BotDefinition 寫 subMachine,一般狀態只要繼承 CommunityBotState,FiniteStateMachine 不必修改 |
| 力5 | 是 | 子機的組成(狀態與轉移)由組裝端決定,結構改變只改組裝,不改類別 |
| 力14 | 是 | 子狀態之間的切換和頂層一樣走 FiniteStateMachine.handle 的同一個流程,沒有各寫一份 switchSubState |
| 力17 | 是 | FiniteStateMachine 不認識 SubMachineState 與 FinalState;子狀態機功能全在 fsm submachine plugin 套件,拿掉插件不必改核心 |

- 取捨:透明度與安全性選**安全性**。子機的組成只在 subMachine 給定,State 介面不放加入/移除子狀態的操作;FiniteStateMachine 只透過 State 的 enter/exit/handle 對待葉狀態與子機,這部分是透明的。理由:Client(FiniteStateMachine)從不需要在執行時增減子狀態,子機的結構只由組裝端決定(力5)
- 組裝:BotDefinition 為每個大狀態寫一份子機定義,例如 record 的子機:initial([BroadcastingGuard] -> recording、[else] -> waiting);waiting -[go broadcasting]-> recording;recording -[stop broadcasting] / ReplayAction-> waiting;頂層 command(normal, record, record, [SetRecorderAction]);command(record, stop-recording, normal, [ReplayAction], RecorderOnlyCondition);when(knowledgeKing, finished, normal)
- 新浮現的 Force:無
- 和其他模式共用的角色:候1 的具體狀態由本模式的葉狀態承擔;和候6 共用 Transition(from 為 0..1 是初始轉移)

### 候3 指令模式

- 候選 Problem:候3,力6 x 力7
- 需求出處:001-NFR-001、001-NFR-002
- 落點:`State.enter(event)`、`State.exit(event)`(fsm module)

#### Force 填空

| 力編號 | 句型 | 填空後全文 | 來源需求 |
|---|---|---|---|
| 力6 | Force-行為賦予 | State 有多個操作 (e.g., enter() & exit())，enter() & exit() 都未定義行為，我們希望能動態設定 enter() & exit() 的行為，設定成對 KnowledgeKingGame, CommunityBot, ElapsedGuard 類別的操作呼叫，好比設定成當 QuestioningState 的 enter() 執行時，要去呼叫 KnowledgeKingGame 的 askQuestion 操作。 | 001-NFR-002 |
| 力7 | Force-擴充性(指令模式卡) | 當擴充新的 Receiver(KnowledgeKingGame、CommunityBot、ElapsedGuard 以外的功能類別) ，並且想要動態將 State 的 enter() / exit()，設定成呼叫新的 Receiver 的操作時，不必修改 State，以及既有 KnowledgeKingGame、CommunityBot、ElapsedGuard | 001-NFR-001、001-NFR-002 |

#### 分類

- 行為型 → 行為賦予:fsm 的 State 不認識社群機器人,進場/離場要做什麼只能由組裝端設定成呼叫其他類別的操作

#### Problem

- 組成:力6 x 力7
- 問題:fsm 的 State 進場、離場時要做的事由開發者決定、要呼叫機器人這一層的類別,而且接上新的功能類別時不想修改 State 與既有類別,如何設計?

#### 角色對照表

- 模式:指令模式(基本版);Command 角色與候6 的步驟介面(行為)是同一個介面

| 角色 | 模式卡上的操作 | 對應類別.操作 | 既有或新增 | 哪一步長出來 |
|---|---|---|---|---|
| Context | `+ 操作 1() : void`、`+ 操作 2() : void` | State.enter(event)、State.exit(event),便利貼「for a in entryActions: a.execute(event)」「for a in exitActions: a.execute(event)」;應用層以 `BotDefinition.onEnter(state, actions)` 設定 | 既有 | 既有 |
| Context -> Command | 與 Command 關聯,Command 端 `*` | State -> Action:`- entryActions`、`- exitActions`(各 `0..*` {ordered});Transition -> Action 也是 `- actions` `0..*` {ordered} | 新增 | 委派 |
| Command | `<<interface>>`,`+ execute() : void` | 應用層看到的是門面的 BotAction.execute(bot : CommunityBot, event : CommunityEvent) : void;bot module 內部的 ActionBinding 實作 fsm 的 Action.execute(event),把 BotAction 接到 entryActions 與 Transition 的 actions | 新增 | 萃取共同行為 |
| CommandA | `+ execute()`,便利貼「A.任務 A()」 | AskQuestionAction.execute(bot, event),便利貼「game.askQuestion(),bot.sendMessage(題目)」 | 新增 | 封裝行為變種 |
| CommandB | `+ execute()` | AnnounceResultAction.execute(bot, event),便利貼「winner = game.decideWinner();沒人廣播 -> bot 廣播公布,否則聊天訊息公布」 | 新增 | 封裝行為變種 |
| CommandC | `+ execute()` | ResetTimerAction.execute(bot, event),便利貼「timer.reset()」 | 新增 | 封裝行為變種 |
| Receiver A | `+ 任務 A() : void` | KnowledgeKingGame.askQuestion() : Question | 既有 | 既有 |
| Receiver B | `+ 任務 B() : void` | CommunityBot.speak()/sendMessage()(繼承自 Member)、Community.isBroadcasting();執行時由參數 bot 取得,不以關聯持有 | 既有 | 既有 |
| Receiver C | `+ 任務 C() : void` | ElapsedGuard.reset() | 既有 | 既有 |

- 連帶修改:刪掉 KnowledgeKingState、QuestioningState、ThanksForJoiningState 寫死的 `enter` 覆寫(改由 onEnter 設定);DefaultConversationState、InteractingState 的 `onEnter` 只重設自己的輪播位置、不呼叫其他類別,不屬力6,保留

#### Resulting Context

| Force | 轉綠? | 理由 |
|---|---|---|
| 力6 | 是 | State 的進場/離場行為由組裝端以 BotAction 物件設定(依序執行),State 本身不寫死要呼叫誰 |
| 力7 | 是 | 擴充新的 Receiver 時只要新增一個 BotAction 實作去呼叫它,不必修改 State、既有的 KnowledgeKingGame、CommunityBot、ElapsedGuard |

- 取捨:無
- 組裝:onEnter(knowledgeKing, [StartGameAction]);onEnter(questioning, [ResetTimerAction, AskQuestionAction]);onEnter(thanksForJoining, [ResetTimerAction, AnnounceResultAction]);一個狀態或轉移要做多件事就放多個 BotAction,依序執行(清單,不另開組合類別)
- 新浮現的 Force:無
- 和其他模式共用的角色:候6 的 Action,同一個介面同時是樣板方法的「步驟介面(行為)」與指令模式的 Command

### 候5 觀察者模式

- 候選 Problem:候5,力10 x 力11
- 需求出處:001-FR-002、001-NFR-006
- 落點:`Community` 的轉手操作(login、sendMessage、publishPost…、elapse)直接呼叫唯一的 `bot.handleEvent`

#### Force 填空

| 力編號 | 句型 | 填空後全文 | 來源需求 |
|---|---|---|---|
| 力10 | Force-行為變動性 (響應式) | 於 Community 中 有成員登入、登出、發訊息、發貼文、開始或停止廣播、說話、時間流逝 而得到一個 CommunityEvent 後，上線的那一款 CommunityBot(A/B Test 時可換成另一款 CommunityObserver 實作,同一時間只有一款) 需要執行一些行為來響應此事件，好比 CommunityBot 需要做 依目前狀態回覆或轉移……等等 | 001-FR-002、001-NFR-006 |
| 力11 | Force-擴充性(觀察者模式卡) | 擴充新的社群機器人(觀察者) or 響應式行為時，不必修改既有的 Community | 001-NFR-006 |

#### 分類

- 行為型 → Force-BV(響應式):Community 做完一件事得到事件,上線的那一款機器人要響應,而且機器人可以換

#### Problem

- 組成:力10 x 力11
- 問題:社群裡發生的各種事件都要讓上線的那一款 CommunityBot 響應,而且換成另一款機器人時不想修改 Community,如何設計?(同一時間只有一款)

#### 角色對照表

- 模式:觀察者模式(基本版)

| 角色 | 模式卡上的操作 | 對應類別.操作 | 既有或新增 | 哪一步長出來 |
|---|---|---|---|---|
| Context | `<<Observable>>`,`+ 做某件事()`、`+ register(o)`、`+ unregister(o)` | Community:login(member)、sendMessage(author, content, tags)… 等轉手操作與 elapse(duration);新增 register(o : CommunityObserver)、unregister(o : CommunityObserver),便利貼「處理完之後建立 CommunityEvent / for all o in observers: o.handleEvent(event)」(register、unregister 兩個操作是新增的) | 既有 | 既有 |
| Context -> 觀察者 | 觀察者端 `0..*` | Community -> CommunityObserver(`- observers`,`0..*`),取代原本 Community -> CommunityBot 的單一關聯 | 新增 | 委派 |
| 觀察者 | `<<interface>>`,`+ 響應(e : 事件) : void` | CommunityObserver.handleEvent(event : CommunityEvent) : void | 新增 | 萃取共同行為 |
| 觀察者 A | `+ 響應(e : 事件) : void` | CommunityBot.handleEvent(event)(-> fsm.handle(event)) | 既有 | 封裝行為變種 |
| 觀察者 B / C | `+ 響應(e : 事件) : void` | 擴充點,本次未實作:替換上線的另一款社群機器人(001-NFR-006 的 A/B Test);**同一時間只 register 一款**,換一款就 unregister 舊的、register 新的 | 新增 | 封裝行為變種 |

- 連帶修改:「機器人不回應自己發出的訊息」放在 CommunityBot.handleEvent(事件的作者是自己就忽略),Community 不再認識任何一款機器人

#### Resulting Context

| Force | 轉綠? | 理由 |
|---|---|---|
| 力10 | 是 | 每一款機器人各自實作 CommunityObserver.handleEvent;Community 只對 observers 逐一通知 |
| 力11 | 是 | 換成新的一款機器人時只要新增一個 CommunityObserver 實作、unregister 舊的並 register 新的,不必修改 Community;同一時間只有一款上線(兩款並存會互相回覆,不是需求) |

- 取捨:無
- 組裝:bot module 的 manageBots 分兩步:先把機器人加進 Community 的在線名單、排最前,再 community.register(bot);register 只管通知,不兼做登入(觀察者不一定是成員)
- 新浮現的 Force:無
- 和其他模式共用的角色:CommunityBot.handleEvent 同時是候1、候6 的委派入口

### 候6 樣板方法

- 候選 Problem:候6,力14 x 力15 x 力16;一併化解候4(力8 x 力9,新增指令不必修改機器人)
- 需求出處:001-NFR-001、001-NFR-002、001-NFR-005
- 落點:各狀態的 onXxx 與 CommunityBot.switchState 裡的轉移段落(變3、變4)

#### Force 填空

| 力編號 | 句型 | 填空後全文 | 來源需求 |
|---|---|---|---|
| 力14 | Force-重複程式 | 這多道行為之間有部分重複:NormalState、RecordState、KnowledgeKingState、各子狀態的 onXxx() 與 CommunityBot.switchState()、執行指令的分岔,都在做「目前狀態下發生某事件、符合條件就轉移,依序執行 exit、轉移本身的行為、entry」 | 001-NFR-001 |
| 力15 | Force-行為變動性 | 但這些重複的程式碼中又有部分行為是不同的:觸發的事件(new message、login、go broadcasting、time elapsed…)、條件(標記 bot 且內容是 king 且是管理員且額度 >= 5、線上人數 >= 10、滿 20 秒…)與轉移本身的行為(扣額度、記下錄音者、發 Record Replay…);三組各自變化,同一個事件會配上不同的條件與行為,子類別化每一種組合會組合爆炸 | 001-NFR-001、001-FR-003~001-FR-007 |
| 力16 | Force(樣板方法卡第三道,擴充性) | 開發同類型行為(新的狀態轉移、新的指令)時,被迫以撰寫重複程式再加以改寫的方式實作,希望能只實作變動之處就好 | 001-NFR-001、001-NFR-005 |
| 力8 | Force-BV (輸入比對型) | FiniteStateMachine.handle(event) 執行時，系統會先解析 new message 的內容(是否標記 bot、內容等於哪個指令名稱) 的類型，每一類對應的處理行為不同，好比： king 進入知識王、record 進入錄音並記下錄音者、stop-recording 發 Record Replay 並回正常、king-stop 回正常、play again 開新的一場 且未來會持續擴充新的 指令 及對應處理行為。 | 001-FR-003、001-NFR-005 |
| 力9 | Force-擴充性(責任鏈模式卡) | 擴充新的指令類型 or 每類對應的處理方式時，不必修改既有的 CommunityBot | 001-NFR-005 |

#### 分類

- 行為型 → 樣板方法(組合取代繼承變體):多道行為之間有重複程式,固定流程裡的觸發、條件、行為三組各自變,子類別化每種組合會組合爆炸

#### Problem

- 組成:力14 x 力15 x 力16
- 問題:每個狀態處理事件時都重複「符合事件與條件就轉移、依序執行 exit、轉移行為、entry」,但事件、條件、轉移行為三組各自不同,而且新增轉移或指令時只想實作變動之處,如何設計?

#### 角色對照表

- 模式:樣板方法(組合取代繼承變體)

| 角色 | 模式卡上的操作 | 對應類別.操作 | 既有或新增 | 哪一步長出來 |
|---|---|---|---|---|
| Context | `+ templateMethod() : void`,便利貼「A / step1介面.step() / B / step2介面.step()」 | FiniteStateMachine.handle(event : Event) : void,便利貼「currentState.handle(event) / 找 from == currentState 且 trigger.matches(event) 的轉移 / guard 為空或 guard.test(event) / currentState.exit(event) / action.execute(event) / currentState = to / to.enter(event)」(fsm module) | 新增 | 萃取共同行為 |
| 步驟介面 1(觸發) | `<<interface>>`,`+ step() : void` | Trigger.matches(event : Event) : boolean(fsm module) | 新增 | 萃取共同行為 |
| 步驟介面 2(條件) | `<<interface>>`,`+ step() : void` | Guard.test(event : Event) : boolean(fsm module);應用層看到的是門面的 BotCondition.test(bot, event),由 bot module 內部的 GuardBinding 接到 Guard | 新增 | 萃取共同行為 |
| 步驟介面 3(行為) | `<<interface>>`,`+ step() : void` | Action.execute(event : Event) : void(fsm module);應用層看到的是門面的 BotAction.execute(bot, event),由 ActionBinding 接到 Action | 新增 | 萃取共同行為 |
| 具體步驟(觸發) | `+ step() : void` | EventNameTrigger.matches(event)(fsm module 的預設實作,比對事件名稱) | 新增 | 封裝行為變種 |
| 具體步驟(條件) | `+ step() : void` | CommandGuard.test(event)(bot module 內部;讀 Command:標記 bot、內容等於指令名、權限、額度足夠,再檢查組裝端給的額外條件 `- extra : BotCondition[0..1]`)、OnlineCountGuard、ElapsedGuard、BroadcastingGuard(實作 BotCondition) | 新增 | 封裝行為變種 |
| 具體步驟(行為) | `+ step() : void` | DeductQuotaAction.execute(event)(bot module 內部;讀 Command.requiredQuota -> CommunityBot.deductQuota)、ResetTimerAction(實作 BotAction) | 新增 | 封裝行為變種 |
| Context -> 步驟介面 | Context -> 每組一個步驟介面 | FiniteStateMachine -> Transition(`- transitions`,`*`);Transition -> Trigger(1)、Guard(0..1)、Action(`- actions`,`0..*` {ordered})、from(0..1)/to State | 新增 | 委派 |

- 連帶修改:如下
  - State 在 fsm module 是通用的:`enter(event)`、`exit(event)`、`handle(event)`(預設什麼都不做);Event 是介面 `getName() : String`,`CommunityEvent` 實作它並帶事件的資料
  - CommunityBot 持有 `- fsm : FiniteStateMachine`,`handleEvent` 只做 `fsm.handle(event)`
  - 指令 = Command 設定 + 一條轉移:`Command`(名稱、所需額度、權限)當設定資料,CommandGuard 與 DeductQuotaAction 都讀同一個 Command(額度只寫一次);組法寫在 `BotDefinition.command(from, command, to, actions, condition)`

#### Resulting Context

| Force | 轉綠? | 理由 |
|---|---|---|
| 力14 | 是 | 頂層的轉移流程只寫一次在 FiniteStateMachine.handle;子狀態之間的切換也走同一個流程(候2) |
| 力15 | 是 | 事件、條件、轉移行為三組變動各自封裝在 Trigger、BotCondition、BotAction 的實作裡,同一個事件可以配不同的條件與行為,不必為每種組合寫子類別 |
| 力16 | 是 | 新增一條轉移或一個指令時,只要新增(或重用)一個 BotCondition/BotAction 實作並在 BotDefinition 寫一行,不必修改 FiniteStateMachine 與 CommunityBot |
| 力8 | 是 | 每個指令是一條轉移:CommandGuard 讀該指令的 Command 判斷是不是自己的指令,FiniteStateMachine 依序問到能處理的那一條(責任鏈的 Force 由轉移清單化解,不另套責任鏈) |
| 力9 | 是 | 擴充新的指令時只要新增一個 Command 設定並在 BotDefinition 寫一行 command,不必修改 CommunityBot 與 FiniteStateMachine |

- 取捨:無
- 組裝:BotDefinition 寫 command(normal, king, knowledgeKing) 等語句;BotModule.defineBot 在內部建 Command king("king", 5, Admin) 對應的 Transition(from, EventNameTrigger("new message"), CommandGuard(king), [DeductQuotaAction(king)], to),交給 FiniteStateMachine
- 新浮現的 Force:力18(fsm module 的類別多、組法不規律,見候7)
- 和其他模式共用的角色:候1 的 Context 由 FiniteStateMachine.handle 承擔

### 候7 門面模式

- 候選 Problem:候7,力12 x 力18
- 需求出處:001-NFR-007
- 落點:組裝機器人的地方,要直接認識 fsm module 與插件的全部類別

#### Force 填空

| 力編號 | 句型 | 填空後全文 | 來源需求 |
|---|---|---|---|
| 力12 | Force-易用性 | 希望能夠簡化 fsm module 的使用方式。Client(應用層的機器人開發者) 為了 定義一款社群機器人的行為，被迫了解和與 FiniteStateMachine、State、SubMachineState、FinalState、Transition、EventNameTrigger、Guard、Action 的個介面互動才得以實現此意圖，對於一般 Client 來說，易用性 (Usability) 實在太差了。 | 001-NFR-007 |
| 力18 | Force-高結構複雜度 | 1. fsm module(含子狀態機插件)中存在許多的類別/介面 (Interface) 2. 類別/介面之間的關係錯綜複雜，組成較不規律(一台機器人要組:每個大狀態一台子機、初始轉移、指令轉移 = EventNameTrigger + CommandGuard + DeductQuotaAction、進場 Action 清單) | 001-NFR-007 |

#### 分類

- 結構型 → 門面模式:Client 為了一個意圖(定義機器人)要認識多個介面,而且組裝方式不規律

#### Problem

- 組成:力12 x 力18
- 問題:開發者定義一款社群機器人時被迫認識 fsm module 與插件的大量類別、而且組裝方式不規律,如何設計?

#### 角色對照表

- 模式:門面模式(基本版)

| 角色 | 模式卡上的操作 | 對應類別.操作 | 既有或新增 | 哪一步長出來 |
|---|---|---|---|---|
| Client | actor,依賴 Facade | WaterballBotApp 與應用層的狀態、條件、行為:只認識 bot module 的 BotModule、BotDefinition、CommunityBotState、BotCondition、BotAction、Command、CommandPermission(與 community 的社群型別) | 既有 | 委派 |
| Facade | `+ 實現意圖() : void`,依賴模組內的 A~D | BotModule.defineBot(id : String, quota : int, definition : BotDefinition) : CommunityBot、manageBots(community : Community, bots : CommunityBot[0..*]) : void;BotDefinition(定義機器人的語法,簽章只用 bot module 的型別):initial(state : CommunityBotState, condition : BotCondition[0..1])、when(from : CommunityBotState, eventName : String, condition : BotCondition[0..1], to : CommunityBotState, actions : BotAction[0..*])、command(from : CommunityBotState, command : Command, to : CommunityBotState, actions : BotAction[0..*], condition : BotCondition[0..1])、subMachine(state : CommunityBotState, definition : BotDefinition)、finish(from : CommunityBotState, eventName : String, condition : BotCondition[0..1])、onEnter(state : CommunityBotState, actions : BotAction[0..*]) | 既有(簽章改) | 萃取共同行為 |
| Facade 的詞彙 | (門面給 Client 的型別) | CommunityBotState(抽象,不再是 fsm 的 State):`# onEnter()`、onChatMessage、onNewPost、onLogin、onLogout、onGoBroadcasting、onSpeak、onStopBroadcasting、onTimeElapsed、`# bot() : CommunityBot`;`<<interface>> BotCondition.test(bot : CommunityBot, event : CommunityEvent) : boolean`;`<<interface>> BotAction.execute(bot : CommunityBot, event : CommunityEvent) : void` | 新增(BotCondition、BotAction)/ 既有(CommunityBotState) | 封裝 |
| Facade 內部的接線 | (模組內的 A~D 怎麼被組起來) | StateBinding(繼承 fsm 的 State,持有一個 CommunityBotState,依事件名稱分派到 onXxx,enter 時呼叫 onEnter 與進場行為)、SubMachineBinding(繼承插件的 SubMachineState,持有一個 CommunityBotState)、GuardBinding(實作 fsm 的 Guard,持有 BotCondition 與 bot)、ActionBinding(實作 fsm 的 Action,持有 BotAction 與 bot);finish 在內部建立插件的 FinalState。四個接線類別與 CommandGuard、DeductQuotaAction 只在 bot module 內部使用,Client 看不到;子機結束的事件名稱以常數 `BotDefinition.finished` 提供,Client 不寫 "exited" | 新增 | 封裝 |
| 模組 | 套件,內含 A~F | fsm module 與 fsm submachine plugin(不變) | 既有 | 既有 |

- 連帶修改:接線類別不是另一個模式,它們沒有自己的 Force,只是門面「依賴模組內的 A~D」的實作方式(模式卡 Facade 依賴子系統)

#### Resulting Context

| Force | 轉綠? | 理由 |
|---|---|---|
| 力12 | 是 | 定義一款機器人只寫 BotDefinition 的六種語句與兩個門面操作 |
| 力18 | 是 | Client 認識的 fsm module 與插件型別從 10 個(FiniteStateMachine、State、SubMachineState、FinalState、Transition、Trigger、EventNameTrigger、Guard、Action、Event)降為 0 個;改用 bot module 的門面詞彙 8 個(BotModule、BotDefinition、CommunityBotState、BotCondition、BotAction、Command、CommandPermission、CommunityBot)與內建條件行為 4 個(OnlineCountGuard、BroadcastingGuard、ElapsedGuard、ResetTimerAction);組法只有 BotDefinition 一種規律寫法 |

- 取捨:無
- 組裝:WaterballBotApp.defineWaterballBot(botModule, quota) 建各狀態、條件、行為與 Command 設定,寫 BotDefinition,交給 defineBot 取得 CommunityBot;建 Community 與成員、manageBots(community, [bot]) 由接收契約操作的最外層入口負責
- 新浮現的 Force:無
- 和其他模式共用的角色:候2 的 Composite 由 SubMachineBinding 承擔;候3、候6 的具體條件與行為實作 BotAction/BotCondition,由 ActionBinding/GuardBinding 接到 fsm
