# Rule 1 [must] - glue 要薄:只解析參數、呼叫產品碼、斷言
- 每個 Step Definition 只做三件事:把參數轉成產品碼要的型別、呼叫產品碼、用斷言比對結果
- 計價、折扣、運費這類算式不出現在 glue 裡,預期值也直接取自 step 的參數,不在 glue 裡另外算
- 為什麼:算式寫進 glue,情境驗的是 glue 自己算出來的數字,產品碼沒做也一樣綠;預期值在 glue 裡算,等於把同一段業務邏輯寫兩次,兩邊一起錯時測試照樣通過

## good example
- **When 只呼叫 `placeOrder`,Then 只把結果和參數比對**,折扣怎麼算完全在產品碼
```ts
// features/step_definitions/order.steps.ts
When('會員結帳', function (this: ShopWorld) {
  this.result = this.checkout.placeOrder(this.member, this.cart);
});

Then('應付金額為 {int} 元', function (this: ShopWorld, payable: number) {
  assert.equal(this.result?.payable, payable);
});
```

## bad example
- 同一組 step,但 **When 自己算了黃金會員的 9 折**;產品碼的 `placeOrder` 根本沒有折扣,情境照樣綠
```ts
When('會員結帳', function (this: ShopWorld) {
  const subtotal = this.cart.subtotal();
  const payable = this.member.level.name === '黃金' ? subtotal * 0.9 : subtotal;
  this.result = { ...this.checkout.placeOrder(this.member, this.cart), payable };
});
```

## good example
- 邊界:glue 裡有一段迴圈與 `Number()`,但**只是把 Data Table 的字串轉成產品碼要的欄位與型別**,屬於「解析參數」
```ts
Given('購物車有以下商品', function (this: ShopWorld, table: DataTable) {
  for (const row of table.hashes()) {
    this.cart.add({ name: row.name, unitPrice: Number(row.price), qty: Number(row.qty) });
  }
});
```

## bad example
- 邊界:When 很乾淨,但 **Then 自己算了預期值**;它和產品碼用同一個 0.9,改錯折扣率時兩邊一起錯,斷言照樣相等
```ts
Then('黃金會員的應付金額正確', function (this: ShopWorld) {
  const expected = this.cart.subtotal() * 0.9;
  assert.equal(this.result?.payable, expected);
});
```

# Rule 2 [must] - glue 用到的產品碼還不存在時先建空殼
- Step Definition 會呼叫的產品碼類別、函式、方法、模組,或會讀的結果欄位還不存在時,在產品碼的位置(`src/`、套件目錄,不是 `features/` 底下)建出空殼
- 空殼的簽章與型別齊全,能編譯、能載入;回傳值一律是型別上的預設值:數字 0、字串空字串、清單空清單、物件型別的欄位 None 或 undefined
- 空殼不寫任何業務行為:不判斷、不計算、不回傳需求裡才有的值
- 空殼的預設值剛好等於某個 Example 的預期值、讓 Scenario 一寫完就通過時,它仍然是空殼,不改預設值去製造紅燈;照 `rules/紅燈-規範.md` 的〈Scenario 一寫完就通過,回頭檢查 Step Definition〉檢查
- 為什麼:不建空殼,執行停在編譯或載入,斷言跑不到,永遠拿不到紅燈;空殼裡先寫了行為,紅燈就消失,這一步偷做了綠燈的事

## good example
- `When 會員使用優惠碼 {string} 結帳` 要呼叫的 `applyCoupon` 還不存在;**在 `src/checkout.ts` 建出簽章齊全的空殼,每個欄位都回 0**,再跑就在 Then 看到斷言不符
```ts
// src/checkout.ts
applyCoupon(member: Member, cart: Cart, code: string): OrderResult {
  return { itemsTotal: 0, shippingFee: 0, payable: 0 };
}
```
```
✖ Then 應付金額為 1100 元
    AssertionError [ERR_ASSERTION]: Expected values to be strictly equal:
    0 !== 1100
```

## bad example
- 同一個 `applyCoupon`,但**空殼裡已經扣掉了 100 元**;Scenario 一寫完就通過,紅燈從來沒有出現,折抵的行為也沒有一個紅燈證明它需要
```ts
// src/checkout.ts
applyCoupon(member: Member, cart: Cart, code: string): OrderResult {
  const result = this.placeOrder(member, cart);
  return { ...result, payable: result.payable - 100 };
}
```
```
1 scenario (1 passed)
```

## good example
- 邊界:「小計剛好 1000 元免運」要讀的 `shippingFee` 還不存在;空殼照型別回 0,**剛好等於這個 Example 預期的 0 元**,Scenario 一寫完就通過。它沒有任何判斷,仍然是空殼;照〈Scenario 一寫完就通過,回頭檢查 Step Definition〉確認 Then 有比對 `shippingFee` 後照實記錄,另一側「999 元收 60 元」會在 `0 !== 60` 拿到紅燈
```ts
// src/checkout.ts
placeOrder(member: Member, cart: Cart): OrderResult {
  return { itemsTotal: 0, shippingFee: 0, payable: 0 };
}
```
```
寫完執行   1 scenario (1 passed)
檢查       Then('運費為 {int} 元') 用 assert.equal 比對 this.result.shippingFee
紀錄       寫完即通過;0 是空殼的預設值,不是運費規則
```

## bad example
- 邊界:同一個空殼,為了讓免運情境先紅,**把 `shippingFee` 的預設值改成 60**;看起來拿到了 `60 !== 0` 的紅燈,但 60 是需求裡的運費,空殼偷寫了「未滿門檻收 60 元」,下一個「999 元收 60 元」一寫完就通過
```ts
// src/checkout.ts
placeOrder(member: Member, cart: Cart): OrderResult {
  return { itemsTotal: 0, shippingFee: 60, payable: 0 };
}
```
```
小計剛好 1000 元免運    ✖ AssertionError: 60 !== 0
小計 999 元收 60 元運費  1 scenario (1 passed)
```

# Rule 3 [must] - 依領域物件分檔,不依 feature 分檔
- Step Definition 依它操作的領域物件分檔:購物車的 step 在 `cart.steps.ts`、訂單的在 `order.steps.ts`、會員的在 `member.steps.ts`
- 不因為有某個 `.feature` 就開一個同名的 steps 檔
- 為什麼:Cucumber 會載入 `features/` 底下所有層級的 step 檔,step 不會只屬於某個 feature;依 feature 分檔,同一句「購物車有商品」在每個檔各寫一份,step 數量爆炸,還會撞成 ambiguous

## good example
- **購物車、訂單、會員各一個檔**,`coupon.feature` 用到的「購物車有商品」直接重用 `cart.steps.ts` 裡的那一句
```
features/
├── cart/checkout.feature
├── coupon/coupon.feature
└── step_definitions/
    ├── cart.steps.ts      ← Given 購物車有商品 {string} 單價 {int} 元 數量 {int}
    ├── order.steps.ts     ← When 會員結帳、Then 應付金額為 {int} 元
    ├── member.steps.ts    ← Given 會員 {string} 已登入
    └── coupon.steps.ts    ← When 會員使用優惠碼 {string} 結帳
```

## bad example
- 同樣兩個 feature,但 **steps 檔照 feature 命名**;兩個檔各有一份「購物車有商品」,dry-run 回報 ambiguous
```
features/
├── cart/checkout.feature
├── coupon/coupon.feature
└── step_definitions/
    ├── checkout.steps.ts  ← Given 購物車有商品 {string} 單價 {int} 元 數量 {int}、When 會員結帳
    └── coupon-feature.steps.ts ← Given 購物車有商品 {string} 單價 {int} 元 數量 {int}、When 會員使用優惠碼 {string} 結帳
```

## good example
- 邊界:`coupon.steps.ts` 和 `coupon.feature` 同名,但**它是以「優惠券」這個領域物件命名**,裡面只有操作優惠券的 step
```ts
// features/step_definitions/coupon.steps.ts
When('會員使用優惠碼 {string} 結帳', function (this: ShopWorld, code: string) {
  this.result = this.checkout.placeOrder(this.member, this.cart, Coupon.of(code));
});
```

## bad example
- 邊界:檔名一樣是 `coupon.steps.ts`,看起來是依領域分;但**裡面放了一句只給優惠券情境用的購物車 step**,它其實是依 feature 分,購物車的 step 散在兩個檔
```ts
// features/step_definitions/coupon.steps.ts
Given('優惠券情境的購物車有 {int} 元商品', function (this: ShopWorld, price: number) {
  this.cart.add({ name: '測試商品', unitPrice: price, qty: 1 });
});
```

# Rule 4 [must] - 不從 step 呼叫 step,共用的抽 helper
- 一個 Step Definition 不呼叫另一句 step 的文字,也不呼叫另一個 Step Definition 的函式
- 兩個以上的 step 要做同一件事時,把它抽成 `features/support/` 底下的 helper 函式,各自呼叫 helper
- 為什麼:step 呼叫 step,被呼叫的那句一改寫法或參數,呼叫它的 step 跟著壞,錯誤卻指向外層那一句;helper 是一般的函式,改它的人看得到所有呼叫端

## good example
- behave 的兩個 step 都要把商品放進購物車,**各自呼叫 helper `add_item`**
```python
# features/steps/cart_steps.py
from features.support.cart_helpers import add_item

@given('購物車有商品 "{name}" 單價 {price:d} 元 數量 {qty:d}')
def step_cart_has_item(context, name, price, qty):
    add_item(context, name, price, qty)

@given('購物車有以下商品')
def step_cart_has_items(context):
    for row in context.table:
        add_item(context, row["name"], int(row["price"]), int(row["qty"]))
```

## bad example
- 同樣兩個 step,但 **Data Table 那句用 `execute_steps` 呼叫另一句 step 的文字**;第一句改成「單價 X 元 × 數量 Y」,第二句就變成 undefined
```python
@given('購物車有以下商品')
def step_cart_has_items(context):
    for row in context.table:
        context.execute_steps(
            f'Given 購物車有商品 "{row["name"]}" 單價 {row["price"]} 元 數量 {row["qty"]}'
        )
```

## good example
- 邊界:cucumber-js 不支援用文字呼叫 step;**兩個 step 共用的動作抽成 `support/cart-helpers.ts` 的 `addItem`**
```ts
// features/support/cart-helpers.ts
export function addItem(world: ShopWorld, name: string, unitPrice: number, qty: number) {
  world.cart.add({ name, unitPrice, qty });
}

// features/step_definitions/cart.steps.ts
Given('購物車有商品 {string} 單價 {int} 元 數量 {int}',
  function (this: ShopWorld, name: string, price: number, qty: number) {
    addItem(this, name, price, qty);
  });

Given('購物車有以下商品', function (this: ShopWorld, table: DataTable) {
  for (const row of table.hashes()) {
    addItem(this, row.name, Number(row.price), Number(row.qty));
  }
});
```

## bad example
- 邊界:同樣沒有用文字呼叫,看起來像抽了函式;但**被呼叫的 `cartHasItem` 本身就是另一句 step 的定義**,它的參數順序跟著那句 step 的文字走,那句一改,這裡就傳錯參數
```ts
const cartHasItem = function (this: ShopWorld, name: string, price: number, qty: number) {
  this.cart.add({ name, unitPrice: price, qty });
};
Given('購物車有商品 {string} 單價 {int} 元 數量 {int}', cartHasItem);

Given('購物車有以下商品', function (this: ShopWorld, table: DataTable) {
  for (const row of table.hashes()) {
    cartHasItem.call(this, row.name, Number(row.price), Number(row.qty));
  }
});
```

# Rule 5 [must] - 用斷言判定結果,不靠回傳值
- Then 的結果一律用會拋例外的斷言判定(`assert`、`expect`),比對預期值與實際值
- 不用 `return false`、`return null`、印 log 來表示失敗
- 為什麼:Cucumber 只在 step 拋出例外時判定失敗,回傳 `false` 或 `null` 的 step 是 passed;結果明明不對,情境照樣綠

## good example
- **用 `assert.equal` 比對運費**,不相等時拋出 `AssertionError`,step 是 failed
```ts
Then('運費為 {int} 元', function (this: ShopWorld, fee: number) {
  assert.equal(this.result?.shippingFee, fee);
});
```

## bad example
- 同一個 step,但**回傳比較的結果**;運費算成 60 元時回傳 `false`,step 仍然是 passed
```ts
Then('運費為 {int} 元', function (this: ShopWorld, fee: number) {
  return this.result?.shippingFee === fee;
});
```

## good example
- 邊界:斷言之前先**用 `assert.ok` 確認有結果**,再比對值;兩個都是會拋例外的斷言
```ts
Then('運費為 {int} 元', function (this: ShopWorld, fee: number) {
  assert.ok(this.result, 'When 沒有留下結帳結果');
  assert.equal(this.result.shippingFee, fee);
});
```

## bad example
- 邊界:同一個 step 有判斷不相等、也印出了錯誤,看起來有在檢查;但 **`console.error` 不會拋例外**,報告裡這句是 passed,只有翻 log 的人才看得到
```ts
Then('運費為 {int} 元', function (this: ShopWorld, fee: number) {
  if (this.result?.shippingFee !== fee) {
    console.error(`運費預期 ${fee},實際 ${this.result?.shippingFee}`);
  }
});
```

# Rule 6 [must] - 狀態放 World 或 context,不用全域變數,由 Before hook 重設
- 同一個 Scenario 裡 step 之間要傳的東西(購物車、會員、最後一次的結帳結果)放 World(cucumber-js 的 `this`、behave 的 `context`、Cucumber-JVM 的 glue class 實例)
- 不用模組層級的變數或 static 變數存狀態
- World 以外、跨 Scenario 存在的東西(fake 的訂單儲存庫、庫存、資料庫)在 `Before` hook 重設
- 為什麼:每個 Scenario 都要能單獨跑、以任意順序跑;狀態留在全域,上一個 Scenario 放進購物車的商品會出現在下一個 Scenario,單獨跑綠、一起跑紅

## good example
- **購物車與結果放在 `ShopWorld`**,cucumber-js 每個 Scenario 都建一個新的實例,step 之間用 `this` 傳
```ts
// features/support/world.ts
export class ShopWorld extends World {
  cart = new Cart();
  orders = new InMemoryOrderRepository();
  checkout = new CheckoutService(this.orders);
  member = Member.guest();
  result?: OrderResult;
}
setWorldConstructor(ShopWorld);

// features/step_definitions/cart.steps.ts
Given('購物車有商品 {string} 單價 {int} 元 數量 {int}',
  function (this: ShopWorld, name: string, price: number, qty: number) {
    this.cart.add({ name, unitPrice: price, qty });
  });
```

## bad example
- 同一組 step,但**購物車是 `cart.steps.ts` 的模組層級變數**;第一個 Scenario 放進的鍵盤,第二個 Scenario 結帳時還在
```ts
// features/step_definitions/cart.steps.ts
const cart = new Cart();

Given('購物車有商品 {string} 單價 {int} 元 數量 {int}',
  function (name: string, price: number, qty: number) {
    cart.add({ name, unitPrice: price, qty });
  });
```

## good example
- 邊界:fake 庫存要在 World 建立前就存在,只能放在模組層級;**`Before` hook 每個 Scenario 都把它重設**
```ts
// features/support/hooks.ts
import { fakeStock } from './fakes';

Before(function (this: ShopWorld) {
  fakeStock.reset({ 鍵盤: 10 });
});
```

## bad example
- 邊界:購物車與結果都放在 World,看起來沒有全域狀態;但 **World 共用的 fake 庫存從來沒有重設**,第一個 Scenario 賣掉 10 個鍵盤,第二個 Scenario 一結帳就是「庫存不足」
```ts
// features/support/fakes.ts
export const fakeStock = new FakeStock({ 鍵盤: 10 });

// features/support/world.ts
export class ShopWorld extends World {
  cart = new Cart();
  checkout = new CheckoutService(fakeStock);
}
```

# Rule 7 [must] - cucumber-js 的 step 與 hook 不用箭頭函數
- cucumber-js 的 `Given`、`When`、`Then`、`Before`、`After` 等傳入的函式一律寫成 `function`
- step 內部的回呼(`map`、`filter`)不在此限
- 為什麼:箭頭函數綁定外層的 `this`,拿不到這個 Scenario 的 World;`this.cart` 是 `undefined`,紅燈變成 glue 自己的 `TypeError`

## good example
- **step 寫成 `function`**,`this` 是這個 Scenario 的 `ShopWorld`
```ts
When('會員結帳', function (this: ShopWorld) {
  this.result = this.checkout.placeOrder(this.member, this.cart);
});
```

## bad example
- 同一個 step,但**寫成箭頭函數**;`this` 不是 World,執行時拋出 `TypeError: Cannot read properties of undefined (reading 'placeOrder')`
```ts
When('會員結帳', () => {
  this.result = this.checkout.placeOrder(this.member, this.cart);
});
```

## good example
- 邊界:step 本身是 `function`,**裡面的 `map` 用箭頭函數**;它沿用 step 的 `this`,正是想要的
```ts
Then('購物車商品為 {string}', function (this: ShopWorld, names: string) {
  assert.equal(this.cart.items.map((item) => item.name).join('、'), names);
});
```

## bad example
- 邊界:step 都寫成 `function` 了,但 **`Before` hook 用了箭頭函數**;hook 也是由 cucumber-js 帶入 World 呼叫的,同樣拿不到 `this`
```ts
Before(() => {
  this.orders.clear();
});
```

# Rule 8 [should] - 用自訂參數型別把字串轉成領域物件
- step 參數代表一個領域物件(會員等級、商品分類)時,用 `defineParameterType`(Cucumber-JVM 用 `@ParameterType`、behave 用 `register_type`)定義參數型別,regexp 只列出合法的值
- 純數字、純字串用內建的 `{int}`、`{string}`,不為它們另立型別
- 這個值只在一句 step 出現、而且產品碼沒有對應的領域物件時,可以留用 `{string}`,但要向使用者說明
- 為什麼:型別定義把驗證與轉型集中在一處,打錯字(「黃今」)直接不匹配、成為 undefined,而不是跑進產品碼才出錯;glue 拿到的已經是領域物件,不必每個 step 各轉一次

## good example
- **會員等級定義成 `{level}`**,regexp 只認三種等級,glue 拿到的是 `MemberLevel`
```ts
// features/support/parameter-types.ts
defineParameterType({
  name: 'level',
  regexp: /一般|黃金|白金/,
  transformer: (s: string) => MemberLevel.from(s),
});

// features/step_definitions/member.steps.ts
Given('會員等級為 {level}', function (this: ShopWorld, level: MemberLevel) {
  this.member.level = level;
});
```

## bad example
- 同一句 step,但**用 `{string}` 接、在 glue 裡轉**;Feature File 寫成「黃今」時照樣匹配,錯誤要到 `MemberLevel.from` 拋出才看得到,而且每句用到等級的 step 都要各轉一次
```ts
Given('會員等級為 {string}', function (this: ShopWorld, level: string) {
  this.member.level = MemberLevel.from(level);
});
```

## good example
- 邊界:單價是一個數字,**直接用內建的 `{int}`**,沒有領域物件要轉
```ts
Given('購物車有商品 {string} 單價 {int} 元 數量 {int}',
  function (this: ShopWorld, name: string, price: number, qty: number) {
    this.cart.add({ name, unitPrice: price, qty });
  });
```

## bad example
- 邊界:同一句 step,為了「用自訂型別」**替金額另立了 `{yuan}`**;它只是把數字轉成數字,沒有領域物件,和 `{int}` 匹配同一段文字,dry-run 的 snippet 還會多產生一組用 `{yuan}` 的版本
```ts
defineParameterType({
  name: 'yuan',
  regexp: /\d+/,
  transformer: (s: string) => Number(s),
});

Given('購物車有商品 {string} 單價 {yuan} 元 數量 {int}',
  function (this: ShopWorld, name: string, price: number, qty: number) {
    this.cart.add({ name, unitPrice: price, qty });
  });
```

# Rule 9 [should] - 相近句型合併成一個參數化 step
- 只差在值的幾句 step,合併成一個參數化的 Step Definition,值從參數來,不在 glue 寫死
- 意思不同、合併後得在 glue 裡用 if 分辨的句子,不合併
- 合併後的句子在 Feature File 裡讀起來明顯不自然時,可以保留分開的句型,但要向使用者說明
- 為什麼:每個值各寫一個 step,新增一個運費金額就要多一段幾乎相同的 glue;把不同意思硬合併,glue 裡長出分支,step 變成一段要另外除錯的邏輯

## good example
- **三種運費合併成 `運費為 {int} 元`**,值從參數來
```ts
Then('運費為 {int} 元', function (this: ShopWorld, fee: number) {
  assert.equal(this.result?.shippingFee, fee);
});
```

## bad example
- 同樣的三句,但**每個金額各寫一個 step**,值寫死在 glue 裡;偏遠地區運費 120 元出現時,又要再複製一段
```ts
Then('運費為 0 元', function (this: ShopWorld) {
  assert.equal(this.result?.shippingFee, 0);
});
Then('運費為 60 元', function (this: ShopWorld) {
  assert.equal(this.result?.shippingFee, 60);
});
Then('運費為 120 元', function (this: ShopWorld) {
  assert.equal(this.result?.shippingFee, 120);
});
```

## good example
- 邊界:「會員已登入」與「訪客未登入」句型相近,但**一個建立會員、一個不建立,是兩種不同的前置**,保持兩個 step
```ts
Given('會員 {string} 已登入', function (this: ShopWorld, name: string) {
  this.member = Member.named(name);
});

Given('訪客未登入', function (this: ShopWorld) {
  this.member = Member.guest();
});
```

## bad example
- 邊界:同樣兩句,為了合併**改成一個帶「登入狀態」參數的 step**;glue 裡多了一個 if,Feature File 也得改寫成不自然的「"Alice" 的登入狀態為 "已登入"」
```ts
Given('{string} 的登入狀態為 {string}', function (this: ShopWorld, name: string, state: string) {
  if (state === '已登入') {
    this.member = Member.named(name);
  } else {
    this.member = Member.guest();
  }
});
```

# Rule 10 [should] - 不寫沒有 Scenario 用到的 step
- 只寫目前 Feature File 裡有 Scenario 用到的 Step Definition;重構後沒有 Scenario 再用到的 step 就刪掉
- 下一個要做的 Scenario 已經寫進 Feature File、這一輪先寫好它的 step 可以少跑一次 dry-run 時,可以先寫,但要向使用者說明
- 為什麼:沒有 Scenario 用到的 step 從來沒有執行過,寫錯了也不會紅;它留在檔案裡,日後有人以為它驗證過、拿來重用

## good example
- **只寫 dry-run 列出 undefined 的那幾句**,每一句都有 Scenario 在用
```
$ npx cucumber-js --dry-run features/cart/checkout.feature
Undefined. Implement with the following snippet:
  Given('購物車有商品 {string} 單價 {int} 元 數量 {int}', ...)
  When('會員結帳', ...)
  Then('運費為 {int} 元', ...)

這一輪寫的 step   上面 3 句
```

## bad example
- 同一次 dry-run,但**順手加了「會員獲得 {int} 點紅利」**,因為紅利功能「之後應該會做」;沒有任何 Scenario 用它
```
$ npx cucumber-js --dry-run features/cart/checkout.feature
Undefined. Implement with the following snippet:
  Given('購物車有商品 {string} 單價 {int} 元 數量 {int}', ...)
  When('會員結帳', ...)
  Then('運費為 {int} 元', ...)

這一輪寫的 step   上面 3 句,加上 Then('會員獲得 {int} 點紅利', ...)
```

## good example
- 邊界:重構把 `Then 免運` 改寫成 `Then 運費為 0 元` 之後,**舊的 `免運` step 已經沒有 Scenario 在用,一併刪掉**
```
重構前  Then('免運', ...)        ← 被「剛好 1000 元免運」使用
重構後  Then('運費為 {int} 元', ...) ← 所有 Scenario 改用這句
        Then('免運', ...)        ← 刪除
```

## bad example
- 邊界:同一次重構,舊的 step 看起來「之後也許用得到」就**留在檔案裡**;dry-run 不會抱怨多出來的 step,它就一直沒人執行
```
重構前  Then('免運', ...)        ← 被「剛好 1000 元免運」使用
重構後  Then('運費為 {int} 元', ...) ← 所有 Scenario 改用這句
        Then('免運', ...)        ← 保留,沒有 Scenario 使用
```
