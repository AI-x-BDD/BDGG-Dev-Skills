Feature: 房間關閉與聊天
  對局結束或有人離開時房間關閉,聊天跟著結束:不能再傳訊息,聊天紀錄也跟房間一起刪除。

  Rule: 對局結束後,雙方傳訊息都必須被拒絕

    Scenario Outline: <資料情境>
      Given 房號 "1234" 的房間裡有:
        | 玩家  | 身分   | 答案 |
        | Alice | 房主   | 4567 |
        | Bob   | 挑戰者 | 0123 |
      And "Alice" 已開始對局
      And "Alice" 已猜 "0132"
      And "Bob" 已猜 "4567"
      When "<發話者>" 傳訊息 "再來一局"
      Then 前一個動作被拒絕,原因是 "不在房間裡"

      @旅程1 @US2-BE-06 @FR-005
      Examples:
        | 資料情境             | 發話者 |
        | 對局結束後房主傳     | Alice  |
        | 對局結束後挑戰者傳   | Bob    |

  Rule: 有人離開後房間關閉,留下的人傳訊息必須被拒絕

    @旅程2 @US2-BE-07 @FR-005
    Example: 對局中挑戰者離開
      Given 房號 "1234" 的房間裡有:
        | 玩家  | 身分   | 答案 |
        | Alice | 房主   | 4567 |
        | Bob   | 挑戰者 | 0123 |
      And "Alice" 已開始對局
      And "Bob" 已離開
      When "Alice" 傳訊息 "人呢"
      Then 前一個動作被拒絕,原因是 "不在房間裡"

  Rule: 有人離開時,房間連同聊天紀錄必須一起刪除

    @旅程2 @US2-BE-08 @FR-005 @NFR-002
    Example: 聊過兩句後挑戰者離開
      Given 房號 "1234" 的房間裡有:
        | 玩家  | 身分   |
        | Alice | 房主   |
        | Bob   | 挑戰者 |
      And "Alice" 已傳訊息 "你好"
      And "Bob" 已傳訊息 "嗨"
      When "Bob" 離開
      Then 房號 "1234" 的房間已關閉

  Rule: 房間關閉後,同房號再開的新房聊天紀錄必須從空的開始

    @旅程2 @US2-BE-08 @FR-005 @NFR-002
    Example: 聊過兩句後挑戰者離開,另外兩人用同一房號開新房
      Given 房號 "1234" 的房間裡有:
        | 玩家  | 身分   |
        | Alice | 房主   |
        | Bob   | 挑戰者 |
      And "Alice" 已傳訊息 "你好"
      And "Bob" 已傳訊息 "嗨"
      And "Bob" 已離開
      And "Carol" 已輸入房號 "1234"
      When "Dave" 輸入房號 "1234"
      Then "Carol、Dave" 沒有看到任何聊天訊息
