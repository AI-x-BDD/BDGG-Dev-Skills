# 設計文件 — notifier

> 端點:notifier(scan_code、compare_design 的測試素材,最小可讀)

---

## 模式對照表

| 用了什麼模式 | 解決哪個 Force | 來自哪條需求 | 現在有幾種實作 | 哪個 Scenario 用到 |
|---|---|---|---|---|
| 策略模式(候1) | 力1、力2、力3 | 001-FR-001 | 待驗收 | 待驗收 |

---

## 4. 類別圖

### 4.1 模1 core

```mermaid
classDiagram
    class Notifier {
        <<新增 interface>>
        +notify(String message) void
    }
    class Order {
        <<新增>>
        +total() int
    }
    class Priority {
        <<新增 enumeration>>
        Low
        High
    }
    Order --> Priority
```

### 4.2 模2 channels

```mermaid
classDiagram
    class EmailNotifier {
        <<新增>>
        +notify(String message) void
    }
    class SmsNotifier {
        <<新增>>
        +notify(String message) void
    }
    EmailNotifier ..|> Notifier
    Notifier <|.. SmsNotifier
```

### 4.3 模3 app

```mermaid
classDiagram
    class App {
        <<新增>>
        +run(Order order) void
    }
    App --> Notifier : notifiers
```

---

## 5. Ⓓ 軟體架構

### 5.1 模組表

| # | 模組 | 程式位置 | Level | 改變原因 | 內含類別 |
|---|---|---|---|---|---|
| 模1 | core | `src/core/` | L0 | 核心競爭力:訂單與通知的抽象(001-FR-001) | Notifier、Order、Priority |
| 模2 | channels | `src/channels/`(殼在 `src/channels/__init__.py`) | L1 | 豐富的選項:各種通知管道(001-FR-001) | EmailNotifier、SmsNotifier |
| 模3 | app | `src/app/` | L3 | 應用(001-FR-001) | App |

### 5.2 依賴方向檢查

| 依賴 | 方向 | 結果 |
|---|---|---|
| 模2 -> 模1(EmailNotifier、SmsNotifier 實作 Notifier) | 指向較穩定的一方 | 過 |
| 模3 -> 模1、模2 | 指向較穩定的一方 | 過 |
| 模1 -> 模3 | 無 | 過;核心不認識應用 |
| 循環 | 無 | 過 |

### 5.3 模擬需求變化

| 改變原因 | 模擬的需求變化 | 動到的模組 | 結果 |
|---|---|---|---|
| 豐富的選項 | 新增 LINE 通知管道 | 模2(新增一個 Notifier 實作) | 過 |
| 應用 | 訂單完成時改成同時通知兩個管道 | 模3;組裝在 模3 | 過 |

---

## 6. 模式紀錄

### 候1 策略模式

#### 角色對照表

- 模式:策略模式(基本版)

| 角色 | 模式卡上的操作 | 對應類別.操作 | 既有或新增 | 哪一步長出來 |
|---|---|---|---|---|
| Context | `+ 操作() : void` | App.run(order) | 新增 | 委派 |
| Strategy | `<<interface>>` | Notifier.notify(message) | 新增 | 萃取共同行為 |
| ConcreteStrategy | 覆寫操作 | EmailNotifier、SmsNotifier | 新增 | 封裝行為變種 |

#### Resulting Context

| Force | 轉綠? | 理由 |
|---|---|---|
| 力1 | 是 | 擴充新的通知管道時只要新增一個 Notifier 實作,不必修改 App |
| 力2 | 是 | App 只依賴 Notifier 介面 |
| 力3 | 否 | 管道的重試策略還寫死在各實作裡 |

- 組裝:main 建立 EmailNotifier、SmsNotifier,交給 App
