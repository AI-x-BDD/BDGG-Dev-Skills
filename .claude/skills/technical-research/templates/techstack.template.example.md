# 技術堆疊:照片相簿整理應用程式

> 這個專案現在的技術堆疊,只有這一份(Truth)。每次迭代的 `/technical-research` 直接在這裡增、改、刪,只留現況;
> 被推翻的決定與當時的理由留在那一次的 research.md。
> 「決策」欄與各項後面的編號帶 plan 前綴:`002-R6` 是 `specs/plans/` 底下編號 002 那個 Plan 的 research.md 的 R6。
> 需求編號同理(`003-NFR-003`)。

**最後更新**: 2026-10-16(001 照片相簿整理應用程式)

## 一覽

| 層 | 技術 | 版本 | 用途 | 決策 |
|---|---|---|---|---|
| 前端 | 原生 HTML / CSS / JS | 不適用 | 介面,不用框架 | 001-R6 |
| 前端 | Custom Elements | 不適用 | 元件,不用 Shadow DOM | 001-R6 |
| 前端 | Vite | 未定 | 開發伺服器與建置 | 001-R6 |
| 前端 | TypeScript(`tsc --noEmit`) | 未定 | 只做 JSDoc 的嚴格型別檢查 | 001-R6 |
| 後端 | Node.js | 22 LTS | 執行環境,原生 type stripping 直接跑 `.ts` | 001-R5 |
| 後端 | TypeScript | 未定 | 後端語言,嚴格模式,不設編譯步驟 | 001-R5 |
| 後端 | Fastify | 5 | HTTP 與請求驗證 | 001-R5 |
| 後端 | `@fastify/static` | 未定 | 提供前端建置產物 | 001-R5 |
| 資料 | MySQL | 8.4 LTS | 照片與相簿的中繼資料 | 001-R4 |
| 資料 | `mysql2` | 未定 | 資料庫驅動,用 promise API,不用 ORM | 001-R4 |
| 領域 | `sharp` | 0.35.5 | JPEG / PNG 縮圖與轉 WebP | 001-R1 |
| 領域 | `heif-thumbnailer` | 1.23(libheif) | HEIC 讀內嵌縮圖 | 001-R1 |
| 領域 | `heif-dec` | 1.23(libheif) | HEIC 解主圖產生預覽 | 001-R1、001-R9 |
| 領域 | `exiftool-vendored` | 未定 | 讀拍攝時間,需要 `perl` | 001-R3 |
| 測試 | `node:test` | 不適用 | 後端 unit、integration、contract | 001-R11 |
| 測試 | `vitest` | 未定 | 前端 unit | 001-R11 |
| 測試 | `jsdom` | 未定 | `vitest` 的 DOM 環境 | 001-R11 |
| 測試 | `@playwright/test` | 未定 | E2E | 001-R11 |
| 測試 | `@axe-core/playwright` | 未定 | 無障礙檢查 | 001-R11 |
| 測試 | `autocannon` | 未定 | 量 API p95 | 001-R11 |
| 交付 | GitLab CI | 不適用 | lint 到 build 的 pipeline | 001-R12 |
| 交付 | `node:22-trixie-slim` | 22 | image 基底 | 001-R12 |
| 部署 | Unraid Compose Manager | 不適用 | stack 啟停 | 001-R12 |
| 部署 | NPM 存取清單 | 不適用 | 只限內網 | 001-R10 |

## 依賴

- 後端 runtime(5 個):`fastify`(001-R5)、`@fastify/static`(001-R5)、`mysql2`(001-R4)、`sharp`(001-R1)、`exiftool-vendored`(001-R3)
- 前端 runtime(0 個):無(001-R6)
- 開發(9 個):`vite`(001-R6)、`vitest`(001-R11)、`jsdom`(001-R11)、`@playwright/test`(001-R11)、`@axe-core/playwright`(001-R11)、`eslint`(001-R6)、`prettier`(001-R6)、`typescript`(001-R6)、`autocannon`(001-R11)
- 私有開發(1 個):`@photo-lab/e2e-fixtures`(001-R11)
- 系統套件(apt,4 個):`heif-thumbnailer`(001-R12)、`libheif-examples`(001-R12)、`libheif-plugin-libde265`(001-R12)、`perl`(001-R12)

## 自寫取代套件

- promise 併發上限器,約 20 行(001-R2)
- hash router,約 40 行(001-R6)
- 固定格線的虛擬捲動(001-R6)
- migration runner(001-R4)
- 設計 token 檢查 `scripts/check-tokens.mjs`,約 30 行(001-R6)

## 刻意不用

- React、Lit、htmx:使用者指定不用框架(001-R6)
- ORM(Prisma、TypeORM):schema 只有 8 張表(001-R4)
- Express、zod:Fastify 內建 schema 驗證(001-R5)
- BullMQ + Redis、SSE / WebSocket:單人使用,polling 已足夠(001-R7)
- `worker_threads`、piscina:HEIC 已在子行程解碼(001-R2)
- `heic-decode`(wasm)、`exifr`:實測太慢或讀不到 HEIC(001-R1、001-R3)

## 量測護欄

> SC 與 NFR 的量測任務(📏)照這一節執行,`/tasks` 把它照抄進每個 📏 任務;全專案只有這一份,不在各次的 plan.md 另寫。

- 判定者:Claude(Playwright 與腳本自動操作與比對),使用者尚未複核(001-R13)
- P1:只啟動本機的 `node dist/server.js` 子行程(`PORT=0`),量完就結束;不連使用者手動開著的伺服器,也不連外部服務(001-R13)
- P2:量測只寫這次 Plan 的 `measurements.md`;不修改 `src/`、`public/` 與任何 Feature File(001-R13)
- P3:照片只用 `fixtures/photos/` 的測試照片,不讀使用者的相簿資料夾(001-R13)
