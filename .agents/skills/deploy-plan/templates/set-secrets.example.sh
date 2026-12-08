#!/usr/bin/env bash
# 落點:repo 的 deploy/set-secrets.sh
# 設定 album-share 在 Fly.io 上的機密;照部署手冊〈第一次部署〉與〈改設定之後〉執行。
#   外部服務發的:TURNSTILE_SECRET(Cloudflare Turnstile)、TUNNEL_TOKEN(Cloudflare Tunnel);從密碼管理器貼上,嚴格驗證
#   腳本產生的:ADMIN_TOKEN、SOURCE_HASH_KEY;平台上已有的重跑時保留,要換新才用 ROTATE="名稱" 指定
#   交給你保存的:ADMIN_TOKEN(下架相片時的站長憑證)、SOURCE_HASH_KEY(日後換新時要先貼上舊值)
# 值不印出、不放進指令參數;暫存檔權限 0600,結束時銷毀。請在自己的終端機執行,不要讓輸出進任何紀錄。
set -euo pipefail

APP="${APP:-album-share}"
CLI="${CLI:-flyctl}"
TUNNEL_ID="3f2a9c1e-5b7d-4e8a-9c0f-1a2b3c4d5e6f"   # Cloudflare Tunnel「album-share」的 ID,不是機密
EXTERNAL=(TURNSTILE_SECRET TUNNEL_TOKEN)
GENERATED=(ADMIN_TOKEN SOURCE_HASH_KEY)
HANDED=(ADMIN_TOKEN SOURCE_HASH_KEY)
ALL=("${EXTERNAL[@]}" "${GENERATED[@]}")
ROTATE="${ROTATE:-}"   # 要換新的產生機密名稱,以空白分隔;預設不換,平台上已有的產生機密一律保留

tmp="$(mktemp)"
chmod 600 "$tmp"
trap 'shred -u "$tmp" 2>/dev/null || rm -f "$tmp"' EXIT

# 每個外部機密的最短長度
min_len() {
  case "$1" in
    TURNSTILE_SECRET) echo 20 ;;
    TUNNEL_TOKEN) echo 100 ;;
    *) echo 1 ;;
  esac
}

# 格式已知的外部機密:值從 stdin 讀入,只以結束碼回答,過不了時只印結構上的事實
format_ok() {
  case "$1" in
    TUNNEL_TOKEN) python3 -c '
import base64, binascii, json, re, sys
v = sys.stdin.read()
def ok(s):
    if not s.startswith("eyJ") or not re.fullmatch(r"[A-Za-z0-9+/]+={0,2}", s) or len(s) % 4:
        return False
    try:
        d = json.loads(base64.b64decode(s, validate=True))
    except (binascii.Error, ValueError):
        return False
    return isinstance(d, dict) and d.get("t") == sys.argv[1] and bool(d.get("a")) and bool(d.get("s"))
if not ok(v):
    eyj = v.count("eyJ")
    spaces = sum(c.isspace() for c in v)
    others = len(re.findall(r"[^A-Za-z0-9+/=]", v))
    print(f"  長度 {len(v)};eyJ 出現 {eyj} 次;空白 {spaces} 個;不屬於 base64 的字元 {others} 個", file=sys.stderr)
    sys.exit(1)
' "$TUNNEL_ID" ;;
    *) cat >/dev/null ;;
  esac
}

put() { printf '%s=%s\n' "$1" "$2" >> "$tmp"; }

# 從終端機讀一個外部機密:去掉頭尾空白、檢查長度與格式,只印長度
ask() {
  local name="$1" v
  while true; do
    read -rsp "貼上 $name(從密碼管理器)後按 Enter: " v || { echo >&2; echo "讀不到輸入,中止" >&2; exit 1; }
    echo >&2
    v="${v#"${v%%[![:space:]]*}"}"; v="${v%"${v##*[![:space:]]}"}"
    if (( ${#v} < $(min_len "$name") )); then
      echo "  長度 ${#v},不像 $name(至少 $(min_len "$name") 字元),請重貼" >&2
      continue
    fi
    if ! printf '%s' "$v" | format_ok "$name"; then
      echo "  $name 的格式不對,請重貼" >&2
      continue
    fi
    put "$name" "$v"
    echo "  $name 長度 ${#v}" >&2
    return
  done
}

# 換新前要有舊值:從密碼管理器貼上、必須是這支腳本產生的格式(64 個十六進位字元),存成 <名稱>_PREVIOUS;沒有舊值就中止、不換
ask_old() {
  local name="$1" v
  read -rsp "貼上舊的 $name(從密碼管理器;沒存過就直接按 Enter 中止換新)後按 Enter: " v || { echo >&2; echo "讀不到輸入,中止" >&2; exit 1; }
  echo >&2
  v="${v#"${v%%[![:space:]]*}"}"; v="${v%"${v##*[![:space:]]}"}"
  if [[ ! "$v" =~ ^[0-9a-f]{64}$ ]]; then
    echo "  舊值格式不對(長度 ${#v}),中止;舊值留不下來就不換,沒有寫進平台" >&2
    exit 1
  fi
  put "${name}_PREVIOUS" "$v"
}

copy() {
  if [[ "${XDG_SESSION_TYPE:-}" == wayland ]] && command -v wl-copy >/dev/null; then wl-copy
  elif command -v xclip >/dev/null; then xclip -selection clipboard
  else return 1; fi
}
clear_clip() {
  if [[ "${XDG_SESSION_TYPE:-}" == wayland ]] && command -v wl-copy >/dev/null; then wl-copy --clear
  elif command -v xclip >/dev/null; then printf '' | xclip -selection clipboard; fi
}

# 把腳本產生的值經剪貼簿交給人保存;寫不進剪貼簿就中止,一個值都不寫進平台
hand_over() {
  local name="$1"
  if ! grep "^$name=" "$tmp" | cut -d= -f2- | tr -d '\n' | copy; then
    echo "  剪貼簿寫入失敗,中止;沒有寫進平台" >&2
    exit 1
  fi
  read -rp "  $name 已放進剪貼簿:請存進密碼管理器(下架相片時、或日後換新要貼舊值時用),存好後按 Enter(會清空剪貼簿)" _
  clear_clip
}

echo "== 1/4 外部服務發的機密" >&2
for name in "${EXTERNAL[@]}"; do ask "$name"; done

echo "== 2/4 產生機密(平台上已有的保留,不重新產生)" >&2
for name in $ROTATE; do
  [[ " ${GENERATED[*]} " == *" $name "* ]] || { echo "  ROTATE 的 $name 不是腳本產生的機密,中止" >&2; exit 1; }
done
existing="$("$CLI" secrets list -a "$APP" --json | python3 -c '
import json, sys
print("\n".join(s["name"] for s in json.load(sys.stdin)))
')" || { echo "  讀不到平台上現有的機密,中止;沒有寫進平台" >&2; exit 1; }
fresh=(); prev=()
for name in "${GENERATED[@]}"; do
  if [[ " $ROTATE " == *" $name "* ]]; then
    echo "  $name 依 ROTATE 換新:舊值要先貼上(平台讀不回來),會存成 ${name}_PREVIOUS 讓程式遷移期間仍能驗證舊資料" >&2
    ask_old "$name"; prev+=("${name}_PREVIOUS")
  elif grep -qx "$name" <<<"$existing"; then
    echo "  $name 平台上已有,保留" >&2
    continue
  fi
  put "$name" "$(openssl rand -hex 32)"; fresh+=("$name"); echo "  $name 已產生(64 字元)" >&2
done

echo "== 3/4 寫入前檢查:每個名稱一行、值彼此不同;過了才把要保存的值交給你" >&2
python3 - "$tmp" "${EXTERNAL[@]}" ${fresh[@]+"${fresh[@]}"} ${prev[@]+"${prev[@]}"} <<'PY'
import sys
path, names = sys.argv[1], sys.argv[2:]
rows = [line.rstrip("\n").split("=", 1) for line in open(path, encoding="utf-8")]
got = [name for name, _ in rows]
values = [value for _, value in rows]
if sorted(got) != sorted(names) or len(set(values)) != len(values):
    print(f"  名稱 {len(got)}/{len(names)} 個、相同的值 {len(values) - len(set(values))} 個,中止;沒有寫進平台", file=sys.stderr)
    sys.exit(1)
PY
for name in "${HANDED[@]}"; do
  if [[ " ${fresh[*]-} " == *" $name "* ]]; then hand_over "$name"; fi
done

echo "== 4/4 寫進平台並套用" >&2
"$CLI" secrets import -a "$APP" --stage < "$tmp"
"$CLI" secrets deploy -a "$APP"

# 自我檢查:用平台回報的衍生值確認每個名稱都在、而且彼此不同;不印值與衍生值
"$CLI" secrets list -a "$APP" --json | python3 -c '
import json, sys
names = sys.argv[1:]
d = {s["name"]: s["digest"] for s in json.load(sys.stdin) if s["name"] in names}
missing, dup = len(names) - len(d), len(d) - len(set(d.values()))
print(f"平台上的機密:缺 {missing} 個、相同 {dup} 個", file=sys.stderr)
sys.exit(0 if not missing and not dup else 1)
' "${ALL[@]}" ${prev[@]+"${prev[@]}"}
echo "完成。接著照部署手冊〈確認〉確認執行中的實例與對外入口。" >&2
