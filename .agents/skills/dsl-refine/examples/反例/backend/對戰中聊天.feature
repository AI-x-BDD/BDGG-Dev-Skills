Feature: 對戰中聊天
  對局進行中,兩位玩家隨時都能聊天,不分輪到誰;聊天不能改變輪次、補猜狀態、猜測紀錄或勝負。

  Background:
    Given 房號 "1234" 的房間裡有:
      | 玩家  | 身分   | 答案 |
      | Alice | 房主   | 4567 |
      | Bob   | 挑戰者 | 0123 |
    And "Alice" 已開始對局

  Rule: 傳訊息不能改變補猜狀態

    @002-US2-BE-02 @002-FR-004
    Example: 房主猜中 4A 後挑戰者傳訊息
      Given "Alice" 已猜 "0123"
      When "Bob" 傳訊息 "等一下"
      Then 對局的進行沒有改變

  Rule: 補猜期間傳過訊息之後,補猜仍依原規則判定勝負

    Scenario Outline: <資料情境>
      Given "Alice" 已猜 "0123"
      And "Bob" 已傳訊息 "等一下"
      When "Bob" 猜 "<補猜>"
      Then "Alice、Bob" 看到對局結束,結果是 "<結果>"

      @002-US2-BE-03 @002-FR-004
      Examples:
        | 資料情境       | 補猜 | 結果   |
        | 補猜也猜中 4A | 4567 | 平手   |
        | 補猜沒有猜中   | 0132 | 房主勝 |

  Rule: 對局中的訊息必須在 1 秒內送到對方

    @002-US2-BE-05 @002-NFR-001
    Example: 輪到房主時挑戰者催一句
      When "Bob" 傳訊息 "快一點"
      Then "Alice" 在 1 秒內收到 "挑戰者" 的聊天訊息 "快一點"
