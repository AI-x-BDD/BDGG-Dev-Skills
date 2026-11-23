# Gherkin 審查

## 要你回答的事

1. 下面的 Feature File 與選定的 runner 是否通過 review?
2. 要修改的話,改哪裡?(指出 Rule、Example 或哪一句)

## Feature File

路徑:`features/cart/checkout.feature`

```gherkin
Feature: 結帳計價
  需求:購物車滿 1000 元免運,未滿收 60 元;黃金會員打 9 折。

  Rule: 商品小計滿 1000 元免運,未滿收 60 元運費

    Example: 小計 999 元收 60 元運費
      Given 會員等級為 "一般"
      And 購物車有商品 "滑鼠" 單價 999 元 數量 1
      When 會員結帳
      Then 運費為 60 元

    Example: 小計剛好 1000 元免運
      Given 會員等級為 "一般"
      And 購物車有商品 "鍵盤" 單價 1000 元 數量 1
      When 會員結帳
      Then 運費為 0 元

  Rule: 黃金會員的商品小計打 9 折

    Example: 一般會員小計 1000 元不打折
      Given 會員等級為 "一般"
      And 購物車有商品 "鍵盤" 單價 1000 元 數量 1
      When 會員結帳
      Then 商品金額為 1000 元

    Example: 黃金會員小計 1000 元打 9 折
      Given 會員等級為 "黃金"
      And 購物車有商品 "鍵盤" 單價 1000 元 數量 1
      When 會員結帳
      Then 商品金額為 900 元
```

## 情境清單

| Rule | Example | 驗的行為 | 對應的需求句 |
|---|---|---|---|
| 商品小計滿 1000 元免運,未滿收 60 元運費 | 小計 999 元收 60 元運費 | 小計比門檻少 1 元時運費為 60 | 未滿收 60 元 |
| 商品小計滿 1000 元免運,未滿收 60 元運費 | 小計剛好 1000 元免運 | 小計等於門檻 1000 元時運費為 0 | 購物車滿 1000 元免運 |
| 黃金會員的商品小計打 9 折 | 一般會員小計 1000 元不打折 | 非黃金會員的商品金額等於小計 | 黃金會員打 9 折 |
| 黃金會員的商品小計打 9 折 | 黃金會員小計 1000 元打 9 折 | 黃金會員的商品金額是小計的 9 折 | 黃金會員打 9 折 |

## 選定的語言與 runner

- 語言:TypeScript
- runner:`@cucumber/cucumber`(cucumber-js),以 `ts-node/register` 載入 TypeScript
- 依據:專案的 `package.json` 已有 `typescript` 與 `ts-node`,產品碼 `src/checkout.ts` 是 TypeScript

## 我自己補的假設

- 「滿 1000 元」包含剛好 1000 元,影響「小計剛好 1000 元免運」
- 只有黃金會員打折,一般會員照原價,影響「一般會員小計 1000 元不打折」
- 9 折只打在商品金額上,運費不打折;目前沒有 Example 驗這一點

## 待確認的問題

- 免運門檻看折扣前還是折扣後的金額?黃金會員小計 1000 元、折後 900 元時,運費是 0 還是 60?推薦看折扣前,運費為 0;確認後補一個 Example
- 折後金額有小數時怎麼取整數?例如黃金會員小計 999 元,折後 899.1 元。推薦四捨五入到元;確認後補一個 Example

## 結構檢查結果

- 指令:`uv run ~/.claude/skills/bdd-gherkin-tdd/scripts/check_feature.py features/cart/checkout.feature`
- 結果:檢查 1 個檔:0 個 error、0 個 warning,通過
