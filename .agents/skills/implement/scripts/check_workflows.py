# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml>=6,<7"]
# ///
"""驗證 GitHub Actions 的 workflow 檔:結構正確,而且每個 `uses:` 引用的 action 或可重用 workflow 確實存在。

--path 可以給檔或資料夾,可重複。給單一檔時它一定要是 workflow,不是就判不過。
給資料夾時(只看頂層的 .yml/.yaml,不往下層找):
- 資料夾是 `.github/workflows` 時,裡面每個 YAML 都是 workflow,解析不了、頂層不是物件、缺 `jobs` 都判不過;
- 其他資料夾(例如部署資料夾)只挑出頂層是物件而且有 `jobs` 鍵的,或解析不了但有頂層 `on:`/`jobs:` 的;
  其餘(compose.yaml、cloudflared.yml…)列在 ignored、不檢查。
一個 workflow 都沒找到時(含 --path 不存在,例如 repo 沒有 .github/workflows)回報 skipped: true,exit code 0;
不存在的路徑列在 missing_paths,打錯路徑時從這裡看得出來。

結構:YAML 解析得了;有 `on`(PyYAML 會把 `on` 讀成布林 True,兩種都認);`jobs` 是非空的物件;
每個 job 有 `runs-on` 或 `uses`(可重用 workflow);每個 step 有而且只有 `uses` 與 `run` 其中一個。

`uses:` 的查證(job 層與 step 層都查,同一個 repo@ref 只查一次):
- `owner/repo[/子路徑]@ref`:ref 是 40 碼十六進位時用 GitHub API `GET <api-base>/repos/<owner>/<repo>/commits/<sha>`,
  其餘用 `git ls-remote --exit-code <git-base>/<owner>/<repo> refs/tags/<ref> refs/heads/<ref>`
  (GIT_TERMINAL_PROMPT=0、GIT_ASKPASS 指向 /bin/true,不會停下來等帳密;LC_ALL=C 讓錯誤訊息固定是英文)。
  結果是 exists(找到)、missing(repo 在、ref 不存在)、repo-missing(repo 不存在)或 unreachable(網路或其他錯誤,附原因)
- `./本地路徑`:local,不查
- `docker://映像`:unverified,不查、不算不過
- 含 `${{ }}` 運算式、或寫法不是上面幾種:invalid
missing、repo-missing、unreachable、invalid 都算不過;查不到不當成通過。

actionlint:PATH 上有 `actionlint` 時對每個 workflow 跑一次,有輸出就算不過;沒有就標 skipped 並寫原因。

結果以 JSON 寫到 stdout:passed、skipped、files(每個 workflow 的 uses 清單與結構問題)、missing_paths、ignored、actionlint、problems。
有任何一項不過時 exit code 是 1;參數錯誤時是 2。
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

import yaml

SHA = re.compile(r"[0-9a-f]{40}")
REMOTE = re.compile(r"(?P<owner>[A-Za-z0-9_.-]+)/(?P<repo>[A-Za-z0-9_.-]+)(?P<sub>/[^@]*)?@(?P<ref>[^@\s]+)")
USES_LINE = re.compile(r"^\s*(?:-\s*)?uses:\s*(.+?)\s*(?:\s#.*)?$")
TOP_LEVEL_WORKFLOW_KEY = re.compile(r"^(?:jobs|on|true|\"on\"|'on')\s*:", re.MULTILINE)
FAILING ={"missing", "repo-missing", "unreachable", "invalid"}


def classify(uses: str) -> dict:
    """把 uses 的字串分成 local、docker、remote 或 invalid。"""
    if "${{" in uses:
        return {"kind": "invalid", "reason": "uses 不能用 ${{ }} 運算式,GitHub 在解析 workflow 時就會拒絕"}
    if uses.startswith("./"):
        return {"kind": "local"}
    if uses.startswith("docker://"):
        return {"kind": "docker"}
    match = REMOTE.fullmatch(uses)
    if not match:
        return {"kind": "invalid", "reason": "寫法不是 owner/repo[/路徑]@ref、./本地路徑 或 docker://映像"}
    return {"kind": "remote", **match.groupdict()}


def check_ref(owner: str, repo: str, ref: str, git_base: str, api_base: str, timeout: float) -> tuple[str, str]:
    """回 (狀態, 說明)。狀態是 exists、missing、repo-missing 或 unreachable。"""
    if SHA.fullmatch(ref):
        url = f"{api_base.rstrip('/')}/repos/{owner}/{repo}/commits/{ref}"
        request = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "check-workflows"})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return ("exists", f"GET {url} → {response.status}")
        except urllib.error.HTTPError as error:
            if error.code in (404, 422):
                return ("missing", f"GET {url} → {error.code};commit 不存在,或 repo 不存在")
            return ("unreachable", f"GET {url} → {error.code}(例如 API 次數用完);沒查到不算通過")
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            return ("unreachable", f"GET {url} 失敗:{error};沒查到不算通過")
    url = f"{git_base.rstrip('/')}/{owner}/{repo}"
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_ASKPASS": "/bin/true", "LC_ALL": "C", "LANGUAGE": "C"}  # 錯誤訊息固定英文才判得出 repo 不存在
    command = ["git", "-c", "credential.helper=", "ls-remote", "--exit-code", url, f"refs/tags/{ref}", f"refs/heads/{ref}"]
    try:
        done = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", env=env, timeout=timeout)
    except subprocess.TimeoutExpired:
        return ("unreachable", f"git ls-remote {url} 超過 {timeout:g} 秒;沒查到不算通過")
    except FileNotFoundError:
        return ("unreachable", "找不到 git 指令;裝好 git 再執行")
    if done.returncode == 0:
        return ("exists", f"git ls-remote {url} 找到 {ref}")
    if done.returncode == 2:
        return ("missing", f"{owner}/{repo} 沒有叫 {ref} 的標籤或分支;到 {url}/tags 找實際存在的標籤")
    stderr = done.stderr.strip().splitlines()
    tail = stderr[-1] if stderr else f"exit code {done.returncode}"
    if re.search(r"not found|Authentication failed|could not read Username", done.stderr, re.IGNORECASE):
        return ("repo-missing", f"{url} 不存在或不是公開的 repo({tail})")
    return ("unreachable", f"git ls-remote {url} 失敗:{tail};沒查到不算通過")


def uses_lines(text: str) -> list[tuple[int, str]]:
    """每個 `uses:` 出現的行號與值,依出現的順序。"""
    return [(number, match.group(1).strip("'\"")) for number, line in enumerate(text.splitlines(), 1) if (match := USES_LINE.match(line))]


def check_structure(data: dict) -> tuple[list[str], list[str]]:
    """回 (結構問題, 依出現順序的 uses 值)。"""
    problems, uses = [], []
    if "on" not in data and True not in data:
        problems.append("缺少 on:workflow 要寫明什麼事件觸發")
    jobs = data.get("jobs")
    if not isinstance(jobs, dict) or not jobs:
        problems.append("jobs 要是至少有一個 job 的物件")
        return problems, uses
    for name, job in jobs.items():
        if not isinstance(job, dict):
            problems.append(f"job {name} 要是物件")
            continue
        if "uses" in job:
            uses.append(str(job["uses"]))
        elif "runs-on" not in job:
            problems.append(f"job {name} 沒有 runs-on,也不是呼叫可重用 workflow 的 uses")
        steps = job.get("steps", [])
        if "uses" not in job and not isinstance(steps, list):
            problems.append(f"job {name} 的 steps 要是清單")
            continue
        for index, step in enumerate(steps or [], 1):
            if not isinstance(step, dict):
                problems.append(f"job {name} 第 {index} 個 step 要是物件")
                continue
            has = [key for key in ("uses", "run") if key in step]
            if len(has) != 1:
                label = step.get("name", f"第 {index} 個")
                problems.append(f"job {name} 的 step「{label}」要有而且只有 uses 與 run 其中一個(現在有 {len(has)} 個)")
            if "uses" in step:
                uses.append(str(step["uses"]))
    return problems, uses


def collect(paths: list[Path]) -> tuple[list[tuple[Path, str, dict | None, str | None]], list[str], list[str]]:
    """回 (要檢查的 workflow, ignored, 不存在的路徑)。workflow 是 (路徑, 原文, 解析結果, 解析錯誤)。"""
    found, ignored, errors = [], [], []
    for path in paths:
        if path.is_dir():
            resolved = path.resolve()
            in_workflows = resolved.name == "workflows" and resolved.parent.name == ".github"
            for file in sorted([*path.glob("*.yml"), *path.glob("*.yaml")]):
                text = file.read_text(encoding="utf-8")
                try:
                    data = yaml.safe_load(text)
                except yaml.YAMLError as error:
                    if in_workflows or TOP_LEVEL_WORKFLOW_KEY.search(text):
                        found.append((file, text, None, f"YAML 解析失敗:{error}"))
                    else:
                        ignored.append(f"{file}(YAML 解析不了,也沒有頂層 on:/jobs:,不當成 workflow)")
                    continue
                if in_workflows:
                    found.append((file, text, data if isinstance(data, dict) else None, None if isinstance(data, dict) else "頂層不是物件,不是 workflow"))
                elif isinstance(data, dict) and "jobs" in data:
                    found.append((file, text, data, None))
                else:
                    ignored.append(str(file))
        elif path.is_file():
            text = path.read_text(encoding="utf-8")
            try:
                data = yaml.safe_load(text)
                found.append((path, text, data if isinstance(data, dict) else None, None if isinstance(data, dict) else "頂層不是物件,不是 workflow"))
            except yaml.YAMLError as error:
                found.append((path, text, None, f"YAML 解析失敗:{error}"))
        else:
            errors.append(str(path))
    return found, ignored, errors


def run_actionlint(files: list[Path]) -> dict:
    binary = shutil.which("actionlint")
    if not binary:
        return {"ran": False, "reason": "PATH 上沒有 actionlint,略過語意檢查;結構與 uses 仍有檢查"}
    done = subprocess.run([binary, "-no-color", *map(str, files)], capture_output=True, text=True, encoding="utf-8")
    output = (done.stdout + done.stderr).strip()
    return {"ran": True, "exit_code": done.returncode, "output": output}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--path", required=True, action="append", type=Path,
                        help="workflow 檔或放 workflow 的資料夾(例如 <repo>/.github/workflows 或 deploy-plan 的部署資料夾);可重複")
    parser.add_argument("--timeout", type=float, default=15, help="每次查一個 ref 的逾時秒數,預設 15")
    parser.add_argument("--git-base", default="https://github.com", help="查標籤與分支用的 git 主機,預設 https://github.com(測試時換成替身)")
    parser.add_argument("--api-base", default="https://api.github.com", help="查 commit SHA 用的 API,預設 https://api.github.com(測試時換成替身)")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    workflows, ignored, missing_paths = collect(args.path)
    for path in missing_paths:
        print(f"注意: --path {path} 不存在,當成沒有 workflow;路徑打錯的話改正再執行", file=sys.stderr)
    if not workflows:
        print(json.dumps({"passed": True, "skipped": True, "reason": "沒有找到 workflow", "missing_paths": missing_paths, "ignored": ignored}, ensure_ascii=False, indent=2))
        return 0

    cache: dict[tuple[str, str, str], tuple[str, str]] = {}
    files, problems = [], []
    for path, text, data, parse_error in workflows:
        entry = {"path": str(path), "structure_problems": [], "uses": []}
        files.append(entry)
        if data is None:
            entry["structure_problems"].append(parse_error)
            problems.append(f"{path}:{parse_error}")
            continue
        structure, values = check_structure(data)
        entry["structure_problems"] = structure
        problems += [f"{path}:{item}" for item in structure]
        lines = uses_lines(text)
        for position, value in enumerate(values):
            line = next((number for number, seen in lines if seen == value), None)
            if line is not None:
                lines.remove((line, value))
            kind = classify(value)
            record = {"uses": value, "line": line}
            if kind["kind"] == "local":
                record["status"] = "local"
            elif kind["kind"] == "docker":
                record["status"] = "unverified"
                record["detail"] = "docker:// 映像不查證"
            elif kind["kind"] == "invalid":
                record["status"], record["detail"] = "invalid", kind["reason"]
            else:
                key = (kind["owner"].lower(), kind["repo"].lower(), kind["ref"])
                if key not in cache:
                    cache[key] = check_ref(kind["owner"], kind["repo"], kind["ref"], args.git_base, args.api_base, args.timeout)
                record["status"], record["detail"] = cache[key]
            entry["uses"].append(record)
            if record["status"] in FAILING:
                problems.append(f"{path}:{line or '?'} uses: {value} → {record['status']}:{record.get('detail', '')}")

    lint = run_actionlint([path for path, _, data, _ in workflows if data is not None])
    if lint.get("ran") and (lint["exit_code"] != 0 or lint["output"]):
        problems.append(f"actionlint 回報問題:{lint['output'][:2000]}")

    result = {"passed": not problems, "skipped": False, "files": files, "missing_paths": missing_paths, "ignored": ignored, "actionlint": lint, "problems": problems}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
