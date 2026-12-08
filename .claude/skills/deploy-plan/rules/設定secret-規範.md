# Rule 1 [must] - 能自己產生的機密由腳本產生
- 只是一串亂數、不由外部服務發的機密(站長憑證、HMAC 金鑰、session 金鑰這類),由腳本以 `openssl rand -hex 32` 產生,不叫人自己產生再貼回來
- 之後有人要拿來用的(例如站長憑證),腳本把它放進剪貼簿、請對方存進密碼管理器,按 Enter 後清空剪貼簿;不印在畫面上
- 剪貼簿寫不進去時中止,一個值都不寫進平台;沒有人要用、也不會換新的(例如不拿來算持久資料的 session 金鑰)不交出去;會拿來算持久資料(雜湊、簽章)的金鑰要交出去,日後才換得了
- 重跑時,平台上已有的產生機密一律保留、不重新產生(先讀平台列出的名稱判斷);要換新的,只有呼叫時明確指定(`ROTATE="名稱"`)才換
- 換新要能還原:平台讀不回舊值,所以換新前先要求貼上舊值(從密碼管理器;格式不符或沒有就中止、不換),存成 `<名稱>_PREVIOUS` 與新值一起寫入,程式在遷移期間先用新值、對不上再用 `_PREVIOUS` 驗證舊資料;遷移完才刪 `_PREVIOUS`;新值同樣經剪貼簿交出保存
- 為什麼(重跑):部署手冊叫人改設定後重跑腳本;若每次都覆寫,只想換一個外部 token 也會把 HMAC 金鑰換掉,既有的衍生資料就再也驗證不了
- 為什麼:叫人自己產生再貼,就多了一個「貼錯、貼空、兩個貼成同一個」的機會;亂數本來就不需要人經手,經手只會帶進錯誤

## good example
- `ADMIN_TOKEN` 與 `SOURCE_HASH_KEY` **都由腳本產生**;要給站長用的 `ADMIN_TOKEN` 經剪貼簿交出、存好就清空
```bash
GENERATED=(ADMIN_TOKEN SOURCE_HASH_KEY)
HANDED=(ADMIN_TOKEN SOURCE_HASH_KEY)
for name in "${GENERATED[@]}"; do put "$name" "$(openssl rand -hex 32)"; done
hand_over ADMIN_TOKEN    # 放進剪貼簿 → 請存進密碼管理器 → Enter → 清空;寫不進剪貼簿就 exit 1
```

## bad example
- 同兩個機密,**請人先在終端機跑 `openssl rand` 存進密碼管理器,再一個一個貼回來**;多了兩次人工複製,貼空或貼重複都不會被發現
```
2. 產生兩個亂數並存進 Vaultwarden:ADMIN_TOKEN 和 SOURCE_HASH_KEY,在你的終端機跑兩次 `openssl rand -base64 32`
3. read -rs V && fly secrets set -a album-share --stage ADMIN_TOKEN="$V"; unset V
```

## good example
- 邊界:`SESSION_KEY` 只給程式簽短期 session,沒有人要拿它做事、換掉也沒有持久資料對不上;**產生後直接寫入,不放進剪貼簿**
```bash
GENERATED=(ADMIN_TOKEN SESSION_KEY)
HANDED=(ADMIN_TOKEN)
```

## bad example
- 邊界:為了「讓人看一下有產生」,**把產生的值印出來**;值就進了終端機的捲動紀錄與任何正在錄的 log
```bash
admin="$(openssl rand -hex 32)"; echo "ADMIN_TOKEN=$admin"
```

## good example
- 邊界:只更新 `TUNNEL_TOKEN` 而重跑;**平台上已有的 `ADMIN_TOKEN`、`SOURCE_HASH_KEY` 保留**
```bash
elif grep -qx "$name" <<<"$existing"; then echo "  $name 平台上已有,保留" >&2; continue
```

## bad example
- 邊界:重跑時**無條件重新產生每一個**;只想換 token,`SOURCE_HASH_KEY` 也被換掉,以舊金鑰算出的來源雜湊再也對不上
```bash
for name in "${GENERATED[@]}"; do put "$name" "$(openssl rand -hex 32)"; done
```

## good example
- 邊界:`ROTATE="SOURCE_HASH_KEY"` 要換新;**先貼上舊值、存成 `SOURCE_HASH_KEY_PREVIOUS`** 再寫入新值,舊雜湊在遷移期間仍驗得了
```bash
if [[ " $ROTATE " == *" $name "* ]]; then ask_old "$name"; prev+=("${name}_PREVIOUS"); fi   # 舊值格式不符就 exit 1,不換
```

## bad example
- 邊界:`ROTATE` 直接產生新值覆寫、**沒有要舊值也沒留 `_PREVIOUS`**,只印警告;舊金鑰從此消失,舊資料永久對不上
```bash
if [[ " $ROTATE " == *" $name "* ]]; then echo "  $name 換新;舊資料會對不上,先備妥遷移" >&2; fi
put "$name" "$(openssl rand -hex 32)"
```

# Rule 2 [must] - 外部服務發的機密嚴格驗證後才寫入
- 外部服務發的值(Turnstile secret、Tunnel token、第三方 API 金鑰)從終端機讀入後先去掉頭尾空白;空值或短於該格式的最短長度就要求重貼
- 格式已知的,照格式嚴格解碼並比對裡面的識別碼;例如 Cloudflare Tunnel token 是 base64 的 JSON,以 `base64.b64decode(..., validate=True)` 解碼,`t` 要等於這條 Tunnel 的 ID,`a`、`s` 不得為空;解不開或 ID 不符就要求重貼
- 全部的機密(含腳本產生的)寫入前彼此比對,有兩個相同就中止
- 驗證不過時只印長度與結構上的事實(例如「`eyJ` 出現 2 次」「有 3 個空白」),不印內容
- 為什麼:平台只會照收到的值存,空字串與貼了兩次的 token 都會存成功;要到程式啟動失敗、或外部服務拒絕連線時才看得出來,那時已經不知道是哪一個值錯了

## good example
- Tunnel token **嚴格 base64 解碼並比對 Tunnel ID**;不過就重貼,只印結構事實
```python
def tunnel_token_ok(v: str, tunnel_id: str) -> bool:
    if not v.startswith("eyJ") or not re.fullmatch(r"[A-Za-z0-9+/]+={0,2}", v) or len(v) % 4:
        return False
    try:
        d = json.loads(base64.b64decode(v, validate=True))
    except (binascii.Error, ValueError):
        return False
    return isinstance(d, dict) and d.get("t") == tunnel_id and bool(d.get("a")) and bool(d.get("s"))
```

## bad example
- 同一個 token,**只看開頭與長度**;兩顆 token 接在一起的 681 字元也會通過,cloudflared 啟動時才報「Provided Tunnel token is not valid」
```bash
[[ "$v" == eyJ* && ${#v} -ge 100 ]] && echo "TUNNEL_TOKEN OK"
```

## good example
- 邊界:Turnstile secret 沒有公開的內部格式;**只檢查非空、長度下限與「和其他值不同」**,不自己發明格式
```bash
ask TURNSTILE_SECRET 20 ""          # 最短 20 字元,沒有格式驗證函式
```

## bad example
- 邊界:每個值**各自檢查都過,卻沒有比對彼此**;從密碼管理器複製時兩次拿到同一欄,TURNSTILE_SECRET 與 TUNNEL_TOKEN 存成同一串,平台照存
```bash
for n in TURNSTILE_SECRET ADMIN_TOKEN SOURCE_HASH_KEY TUNNEL_TOKEN; do ask "$n" 20 ""; done
"$CLI" secrets import -a "$APP" --stage < "$tmp"
```

# Rule 3 [must] - 值不進指令參數,也不印出
- 值只經 stdin,或權限 0600、`trap` 在結束時銷毀(`shred -u`,沒有 shred 時 `rm -f`)的暫存檔,交給平台的 CLI(例如 `fly secrets import < "$tmp"`)
- 不寫 `NAME="$V"`、`--value "$V"` 這種讓值出現在指令參數的寫法;參數會出現在 `ps`、shell history 與平台 CLI 的錯誤訊息裡
- 讀入用 `read -rs`;畫面上只印名稱與長度
- 為什麼:指令參數對同一台機器的其他使用者可見,也會被 shell 與 CLI 的除錯輸出原樣記下;遮罩是事後補救,寫法上不讓值出現才擋得住

## good example
- 值**寫進 0600 暫存檔、經 stdin 匯入**,畫面只有長度
```bash
tmp="$(mktemp)"; chmod 600 "$tmp"
trap 'shred -u "$tmp" 2>/dev/null || rm -f "$tmp"' EXIT
printf '%s=%s\n' "$name" "$v" >> "$tmp"; echo "  $name 長度 ${#v}" >&2
"$CLI" secrets import -a "$APP" --stage < "$tmp"
```

## bad example
- 同一個值,**放在 `secrets set` 的參數裡**;`ps` 看得到,CLI 出錯時也會把整行印出來
```bash
read -rs V && fly secrets set -a album-share --stage TUNNEL_TOKEN="$V"; unset V
```

## good example
- 邊界:要確認「讀到的是不是空的」,**只印長度**
```bash
echo "  TURNSTILE_SECRET 長度 ${#v}" >&2
```

## bad example
- 邊界:為了「不印全部」而**印前後幾碼**;前綴加長度已經足以讓人猜出或比對 token
```bash
echo "  TUNNEL_TOKEN ${v:0:6}…${v: -4}" >&2
```

# Rule 4 [must] - 寫入後用平台回報的衍生值自我檢查
- 寫入並套用後,讀平台列出的衍生值(例如 `fly secrets list --json` 的 `digest`),確認每一個名稱都在、而且彼此不同
- 有缺或有相同就以非 0 結束,並說出是哪一類問題(缺幾個、有幾個相同),不印值與衍生值本身
- 為什麼:前面的驗證只看得到腳本讀到的值;平台實際存了什麼,只有平台回報的衍生值看得到,四個存成同一個值時,這是唯一一個在上線前就看得出來的地方

## good example
- **以 digest 比對**,只印結論
```bash
"$CLI" secrets list -a "$APP" --json | python3 -c '
import json, sys
names = sys.argv[1:]
d = {s["name"]: s["digest"] for s in json.load(sys.stdin) if s["name"] in names}
missing, dup = len(names) - len(d), len(d) - len(set(d.values()))
print(f"缺 {missing} 個、相同 {dup} 個", file=sys.stderr)
sys.exit(0 if not missing and not dup else 1)' "${ALL[@]}"
```

## bad example
- 同一步,**只看狀態欄是不是 Deployed**;四個存成同一個空字串時狀態照樣是 Deployed
```bash
"$CLI" secrets list -a "$APP" | grep -c Deployed
```

# Rule 5 [must] - 涵蓋 `.env.example` 的每一個機密
- `.env.example` 裡名稱像機密的每一個變數(含 SECRET、TOKEN、PASSWORD、KEY 這類字),都由這支腳本設定;腳本照骨架在開頭把它們分成外部發的與自己產生的兩組列出
- 不由這支腳本設定的(例如只放在 CI 的部署 token),不寫進 `.env.example` 的變數行,寫在部署手冊〈前置〉
- 為什麼:漏掉的那一個沒有任何地方會設定,程式啟動時才會發現少了它;而部署手冊叫人「執行腳本」之後,不會再想到還有一個要手動設

## good example
- `.env.example` 有四個機密;**腳本的兩組合起來剛好四個**
```
.env.example   TURNSTILE_SECRET= ADMIN_TOKEN= SOURCE_HASH_KEY= TUNNEL_TOKEN=
set-secrets.sh EXTERNAL=(TURNSTILE_SECRET TUNNEL_TOKEN)  GENERATED=(ADMIN_TOKEN SOURCE_HASH_KEY)
```

## bad example
- 同一份 `.env.example`,**腳本只處理 Cloudflare 發的兩個**,另外兩個留給人手動設
```
set-secrets.sh EXTERNAL=(TURNSTILE_SECRET TUNNEL_TOKEN)
部署手冊       另外用 fly secrets set 設 ADMIN_TOKEN、SOURCE_HASH_KEY
```

# Rule 6 [must] - 其他附檔講到機密怎麼設定時只指向 set-secrets.sh
- `.env.example`、平台設定檔(例如 `fly.toml`)、`start.sh`、CI workflow 這些附檔的註解,講到機密怎麼設定時,只寫「由 `<set-secrets.sh 在 repo 的路徑>` 設定」
- 前面步驟已經寫好的附檔裡,有 `fly secrets set`、`gh secret set` 這類逐值設定的手動指令或「由站長手動注入」的說法,寫完腳本時一併改掉;其他內容不動
- 不由這支腳本設定的值(公開設定、只放在 CI 的部署 token)照原本的說法寫,不改
- 為什麼:附檔的註解是部署的人最先讀到的地方;腳本寫好了,註解卻還教手動指令,照著做的人就繞過了驗證與自我檢查,空值與重複值又回來了

## good example
- 腳本寫好之後,**`.env.example` 與 `fly.toml` 講機密的那一句都改成指向腳本**,講公開設定的照舊
```
.env.example
# 正式(Fly.io):標「機密」的由 deploy/set-secrets.sh 設定;標「Actions variable」的放 GitHub 的 repository variables

fly.toml
# 機密(TURNSTILE_SECRET、ADMIN_TOKEN、SOURCE_HASH_KEY、TUNNEL_TOKEN)由 deploy/set-secrets.sh 設定,不寫在這裡。
```

## bad example
- 同兩個檔,**腳本寫好了,註解還是手動指令**;部署的人先讀到這兩句,照著一個一個 `fly secrets set`
```
.env.example
# 正式(Fly.io):下面標「fly secrets」的由站長以 `fly secrets set` 注入

fly.toml
# 密鑰一律用 `fly secrets set` 注入(TURNSTILE_SECRET、ADMIN_TOKEN、SOURCE_HASH_KEY、TUNNEL_TOKEN),不寫在這裡。
```

## good example
- 邊界:`.env.example` 的 `PUBLIC_BASE_URL` 註解寫「Actions variable」;**它不是機密,不由腳本設定,照舊**
```
# 網站對外的根網址,用來組分享連結。Actions variable
PUBLIC_BASE_URL=
```

## bad example
- 邊界:為了「全部統一」,**把公開設定也改成指向腳本**;腳本裡沒有它,照註解做的人會找不到它該放哪裡
```
# 網站對外的根網址,用來組分享連結。由 deploy/set-secrets.sh 設定
PUBLIC_BASE_URL=
```
