# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""交付前用正式的部署方式跑一次煙霧:建置並啟動部署產出,等健康檢查,打入口,最後拆掉。

沒給 --compose 時,依序找 <repo>/deploy/compose.yaml、deploy/compose.yml、deploy/docker-compose.yml、compose.yaml、compose.yml、docker-compose.yml;
都找不到就回報「沒有部署產出,跳過」並以 exit code 0 結束。
找到時以獨立的 project 名稱執行 `docker compose up -d --build --wait`,容器不會和正在跑的同一套服務共用;資料卷一律以覆寫檔改名為 `<project>_<卷名>`(連 compose 寫死 `name:` 的卷也換掉),
可寫入的資料夾 bind mount 改掛成煙霧自己的卷、可寫入的檔案 bind mount 複製一份到暫存資料夾再掛(維持檔案型態與內容,結束時刪掉副本),唯讀的 bind mount 照舊,`external` 的卷與帶 `driver_opts` 的卷(可能指向正式儲存)無法隔離,直接回報錯誤,所以結束時的 `down -v` 只會刪到煙霧建立的資源;
有 `build:` 的服務另外以覆寫檔改成 `<project>-<服務>:smoke` 的映像名稱(引用同一個映像名稱的服務一起換),
不會把 compose 檔寫死的標籤(例如正在跑的 `app:1.0`)改指到這次建出的映像,結束時刪掉這些煙霧映像;
收集每個容器的狀態、健康與重啟情形(一次性的容器以結束碼 0 結束算正常),沒有健康或還在重啟的附上最後幾行 log,再對每個 --url 發一次請求,結束時一律 `down -v`。
正式部署建置時不帶測試用的依賴,所以這一步抓得到「測試全綠、正式映像卻少了套件」這類問題。
結果以 JSON 寫到 stdout;有容器沒起來、還在重啟、健康檢查沒過或入口失敗時 exit code 是 1,參數錯誤或找不到 docker 時是 2。
"""

import argparse
import json
import os
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

CANDIDATES = [
    "deploy/compose.yaml",
    "deploy/compose.yml",
    "deploy/docker-compose.yml",
    "compose.yaml",
    "compose.yml",
    "docker-compose.yml",
]


def fail(message: str) -> int:
    print(f"錯誤: {message}", file=sys.stderr)
    return 2


def run(command: list[str], env: dict[str, str], timeout: int) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(command, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired as error:
        return subprocess.CompletedProcess(command, 124, error.stdout or "", f"逾時 {timeout} 秒:{' '.join(command)}")


def tail(text: str, lines: int = 20) -> list[str]:
    return [line for line in (text or "").splitlines() if line.strip()][-lines:]


def probe(url: str, timeout: int) -> dict:
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    request = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout, context=context) as response:
            return {"url": url, "ok": True, "status": response.status}
    except urllib.error.HTTPError as error:
        return {"url": url, "ok": error.code < 500, "status": error.code}
    except (urllib.error.URLError, OSError) as error:
        reason = getattr(error, "reason", error)
        return {"url": url, "ok": False, "status": None, "error": str(reason)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", required=True, type=Path, help="專案根目錄,部署產出相對於它尋找")
    parser.add_argument("--compose", type=Path, help="compose 檔的路徑;沒給就照說明裡的順序在 --repo 底下找")
    parser.add_argument("--project", help="這次煙霧用的 compose project 名稱;預設是 smoke-<專案資料夾名稱>,和正在跑的服務分開")
    parser.add_argument("--env", action="append", default=[], metavar="KEY=VAL", help="傳給 compose 的環境變數,可重複;用來換掉會和正在跑的服務衝突的 port")
    parser.add_argument("--url", action="append", default=[], help="啟動後要打的入口網址,可重複;回應 5xx 或連不上算失敗,憑證不驗證")
    parser.add_argument("--timeout", type=int, default=300, help="建置與等待健康檢查的秒數上限,預設 300")
    parser.add_argument("--keep", action="store_true", help="結束時不拆掉,留著給人看;預設一律 down -v")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    if not args.repo.is_dir():
        return fail(f"{args.repo} 不是資料夾;請給專案根目錄。")
    compose = args.compose
    if compose is None:
        compose = next((args.repo / c for c in CANDIDATES if (args.repo / c).is_file()), None)
    elif not compose.is_absolute():
        compose = args.repo / compose
    if compose is None:
        report = {"skipped": True, "passed": True, "reason": f"{args.repo} 底下找不到部署產出({'、'.join(CANDIDATES)}),跳過煙霧"}
        print(report["reason"], file=sys.stderr)
        json.dump(report, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
        return 0
    if not compose.is_file():
        return fail(f"找不到 compose 檔 {compose};請給存在的路徑,或拿掉 --compose 讓腳本自己找。")
    if shutil.which("docker") is None:
        return fail("找不到 docker 指令;這一步要在有 Docker 與 compose 外掛的機器上跑。")

    env = dict(os.environ)
    for pair in args.env:
        if "=" not in pair:
            return fail(f"--env 的值「{pair}」要寫成 KEY=VAL。")
        key, value = pair.split("=", 1)
        env[key] = value
    name = args.project or "smoke-" + re.sub(r"[^a-z0-9_-]", "-", args.repo.resolve().name.lower())
    base = ["docker", "compose", "-p", name, "-f", str(compose)]

    config = run(base + ["config", "--format", "json"], env, 120)
    if config.returncode != 0:
        return fail(f"`docker compose config` 失敗:{' '.join(tail(config.stderr, 5))};請先修好 compose 檔或補上 --env。")
    services = json.loads(config.stdout).get("services", {})
    renamed = {}
    for service, spec in services.items():
        if "build" in spec:
            renamed[spec.get("image") or service] = f"{name}-{service}:smoke"
    override_services = {}
    for service, spec in services.items():
        original = spec.get("image") or (service if "build" in spec else None)
        if original in renamed:
            override_services[service] = {"image": renamed[original]}

    # 持久化儲存一律隔離:明確命名的卷(name:)不受 -p 影響,bind mount 指向正式資料夾,down -v 與煙霧寫入都會動到正式資料
    declared_volumes = json.loads(config.stdout).get("volumes") or {}
    external = sorted(key for key, spec in declared_volumes.items() if (spec or {}).get("external"))
    if external:
        return fail(f"compose 檔的卷 {'、'.join(external)} 是 external,無法和正式資料隔離;請在煙霧用的 compose 或 --compose 另給的檔案裡改成一般的卷。")
    # driver_opts 會和覆寫檔合併保留(例如 local driver 的 o: bind、device: 指向正式資料夾),只改卷名擋不住,所以直接拒絕
    redirected = sorted(key for key, spec in declared_volumes.items() if (spec or {}).get("driver_opts"))
    if redirected:
        return fail(f"compose 檔的卷 {'、'.join(redirected)} 帶有 driver_opts,可能指向正式儲存,無法和正式資料隔離;請在煙霧用的 compose 或 --compose 另給的檔案裡改成一般的卷。")
    override_volumes = {key: {"name": f"{name}_{key}"} for key in declared_volumes}
    isolated_binds = []
    bind_copies = tempfile.mkdtemp(prefix="smoke-binds-")
    for service, spec in services.items():
        mounts = []
        for index, mount in enumerate(spec.get("volumes") or []):
            if mount.get("type") == "bind" and not mount.get("read_only"):
                source = Path(mount.get("source") or "")
                if source.is_file():
                    # 檔案掛載要維持檔案型態與內容:複製一份到暫存資料夾再掛,服務改寫的是副本
                    copy = Path(bind_copies) / f"{service}_{index}" / source.name
                    copy.parent.mkdir(parents=True)
                    shutil.copy2(source, copy)
                    mounts.append({"type": "bind", "source": str(copy), "target": mount["target"]})
                else:
                    volume = f"smokebind_{service}_{index}"
                    override_volumes[volume] = {"name": f"{name}_{volume}"}
                    mounts.append({"type": "volume", "source": volume, "target": mount["target"]})
                isolated_binds.append(f"{service}:{mount.get('source')} -> {mount['target']}")
        if mounts:
            override_services.setdefault(service, {})["volumes"] = mounts
    override = None
    if override_services or override_volumes:
        override = tempfile.NamedTemporaryFile("w", suffix=".json", prefix="smoke-override-", delete=False, encoding="utf-8")
        json.dump({"services": override_services, "volumes": override_volumes}, override)
        override.close()
        base += ["-f", override.name]

    up = run(base + ["up", "-d", "--build", "--wait", "--wait-timeout", str(args.timeout)], env, args.timeout + 600)
    ps = run(base + ["ps", "-a", "--format", "json"], env, 60)
    containers = []
    for line in ps.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            items = json.loads(line)
        except json.JSONDecodeError:
            continue
        for item in items if isinstance(items, list) else [items]:
            state = item.get("State", "")
            health = item.get("Health", "")
            exit_code = item.get("ExitCode")
            one_shot = state == "exited" and exit_code == 0
            ok = one_shot or (state == "running" and health in ("", "healthy"))
            entry = {"service": item.get("Service"), "state": state, "health": health, "exit_code": exit_code, "status": item.get("Status"), "ok": ok}
            if not ok:
                logs = run(base + ["logs", "--tail", "20", item.get("Service", "")], env, 60)
                entry["logs"] = tail(logs.stdout + logs.stderr)
            containers.append(entry)

    probes = [probe(url, 15) for url in args.url] if up.returncode == 0 else []

    down = None
    if not args.keep:
        down = run(base + ["down", "-v", "--remove-orphans"], env, 300)
        if renamed:
            run(["docker", "image", "rm", *sorted(set(renamed.values()))], env, 120)
    if override is not None:
        Path(override.name).unlink(missing_ok=True)
    shutil.rmtree(bind_copies, ignore_errors=True)

    problems = []
    if up.returncode != 0:
        problems.append(f"`docker compose up --build --wait` 失敗(exit {up.returncode})")
    problems += [f"容器 {c['service']} 是 {c['state']}{('/' + c['health']) if c['health'] else ''}{(',結束碼 ' + str(c['exit_code'])) if c['state'] == 'exited' else ''}" for c in containers if not c["ok"]]
    problems += [f"入口 {p['url']} {'回應 ' + str(p['status']) if p['status'] else '連不上:' + p.get('error', '')}" for p in probes if not p["ok"]]
    if not containers and up.returncode == 0:
        problems.append("啟動後沒有任何容器;確認 compose 檔的服務沒有全部放在 profile 裡")

    report = {
        "skipped": False,
        "passed": not problems,
        "compose": str(compose),
        "project": name,
        "smoke_images": sorted(set(renamed.values())),
        "isolated_volumes": sorted(f"{name}_{key}" for key in override_volumes),
        "isolated_binds": isolated_binds,
        "problems": problems,
        "up": {"exit_code": up.returncode, "tail": tail(up.stdout + up.stderr)},
        "containers": containers,
        "probes": probes,
        "down": None if down is None else {"exit_code": down.returncode},
    }
    print(f"{len(containers)} 個容器,{len(problems)} 個問題", file=sys.stderr)
    json.dump(report, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
