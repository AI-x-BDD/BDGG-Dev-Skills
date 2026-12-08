Feature: 對戰中聊天
  對局進行中,兩位玩家隨時都能聊天,不分輪到誰;聊天不能改變輪次、補猜狀態、猜測紀錄或勝負。

  Background:
    Given 房號 "1234" 的房間裡有:
      | 玩家  | 身分   | 答案 |
      | Alice | 房主   | 4567 |
      | Bob   | 挑戰者 | 0123 |
    And "Alice" 已開始對局

  Rule: 對局進行中,不論輪到誰,雙方都必須能傳訊息

    Scenario Outline: <資料情境>
      When "<發話者>" 傳訊息 "<內容>"
      Then "Alice、Bob" 收到 "<身分>" 的聊天訊息 "<內容>"

      @002-旅程1 @002-US2-BE-01 @002-FR-004
      Examples:
        | 資料情境             | 發話者 | 身分   | 內容   |
        | 輪到房主時房主傳     | Alice  | 房主   | 加油   |
        | 輪到房主時挑戰者傳   | Bob    | 挑戰者 | 快一點 |

    Scenario Outline: <資料情境>
      Given "Alice" 已猜 "0132"
      When "<發話者>" 傳訊息 "<內容>"
      Then "Alice、Bob" 收到 "<身分>" 的聊天訊息 "<內容>"

      @002-旅程1 @002-US2-BE-01 @002-FR-004
      Examples:
        | 資料情境               | 發話者 | 身分   | 內容   |
        | 輪到挑戰者時房主傳     | Alice  | 房主   | 換你了 |
        | 輪到挑戰者時挑戰者傳   | Bob    | 挑戰者 | 好難   |

  Rule: 傳訊息不能改變輪到誰猜

    @002-旅程1 @002-US2-BE-02 @002-FR-004
    Example: 輪到挑戰者時房主傳訊息
      Given "Alice" 已猜 "0132"
      When "Alice" 傳訊息 "換你了"
      Then 對局的進行沒有改變

  Rule: 整局穿插聊天,勝負必須和沒有聊天時完全相同

    @002-旅程1 @002-US2-BE-04 @002-FR-004 @002-SC-003
    Example: 穿插三則訊息走完一局到平手
      Given "Alice" 已猜 "0132"
      And "Bob" 已傳訊息 "好難"
      And "Bob" 已猜 "4576"
      And "Alice" 已傳訊息 "我要贏了"
      And "Alice" 已猜 "0123"
      And "Bob" 已傳訊息 "等等"
      When "Bob" 猜 "4567"
      Then "Alice、Bob" 看到對局結束,結果是 "平手"
