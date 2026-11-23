# Gherkin 審查

## 要你回答的事

1. 下面的 Feature File 與選定的 runner 是否通過 review?
2. 要修改的話,改哪裡?(指出 Rule、Example 或哪一句)

## Feature File

路徑:`{{Feature File 在專案裡的路徑}}`

```gherkin
{{Feature File 的全文}}
```

## 情境清單

| Rule | Example | 驗的行為 | 對應的需求句 |
|---|---|---|---|
| {{Rule 的業務規則}} | {{Example 的名稱}} | {{這個 Example 驗的行為,一句}} | {{需求原文裡對應的那一句,照原文}} |

## 選定的語言與 runner

- 語言:{{產品碼與 Step Definition 用的語言}}
- runner:{{Cucumber runner 的套件名稱與載入語言的方式}}
- 依據:{{選這個語言與 runner 的理由,指出專案裡的哪個檔或設定}}

## 我自己補的假設

- {{需求沒寫、我自己補上的假設,與它影響的 Example;沒有就寫「沒有」}}

## 待確認的問題

- {{需求裡不清楚、要你決定的問題,附推薦的答案;沒有就寫「沒有」}}

## 結構檢查結果

- 指令:`{{執行 check_feature.py 的完整指令}}`
- 結果:{{check_feature.py 輸出的摘要,照原文}}
