# Truth 變更清單:002-in-game-chat

> 這次迭代對 `specs/truth/` 的每一項新增、修改、刪除。改 Truth 的 Skill 改完就各自追加一列;下游的 Skill 以這份清單得知上游改了什麼。
> 動作只用 ADD、MODIFY、DELETE;MODIFY 與 DELETE 的依據寫 spec.md「對既有行為的變更」的 CH 編號,ADD 的依據寫需求或研究的編號。
> 這份參考範例只收 002 新增的 Feature File 與它們用到的句型,沒有收 001 既有的檔,所以每一列都是 `(整個檔)` 的 ADD;修改、刪除既有 Rule 與 dsl.md 逐項登記的寫法見 `rules/變更清單-規範.md`。

| Truth 檔 | 元素 | 動作 | 登記者 | 依據 |
|---|---|---|---|---|
| `features/backend/傳送訊息.feature` | (整個檔) | ADD | dsl-refine | FR-001、FR-003 |
| `features/backend/訊息內容限制.feature` | (整個檔) | ADD | dsl-refine | FR-002、NFR-003 |
| `features/backend/對戰中聊天.feature` | (整個檔) | ADD | dsl-refine | FR-004 |
| `features/backend/房間關閉與聊天.feature` | (整個檔) | ADD | dsl-refine | FR-005、NFR-002 |
| `features/backend/dsl.md` | (整個檔) | ADD | dsl-refine | FR-001、FR-002、FR-003、FR-004、FR-005 |
| `features/frontend/聊天區的開放與關閉.feature` | (整個檔) | ADD | dsl-refine | FR-001、FR-005、NFR-001、NFR-002 |
| `features/frontend/傳送與顯示訊息.feature` | (整個檔) | ADD | dsl-refine | FR-002、FR-003、NFR-003 |
| `features/frontend/對戰中聊天.feature` | (整個檔) | ADD | dsl-refine | FR-004、NFR-001 |
| `features/frontend/dsl.md` | (整個檔) | ADD | dsl-refine | FR-001、FR-002、FR-003、FR-004、FR-005 |
