# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml>=6,<7"]
# ///
"""照部署流程的安裝方式,在沒有任何憑證的乾淨環境實際安裝一次,並查部署流程會跑的程式直接 import 的套件裝了沒有。

1. 以 `git archive <ref>` 把 repo 匯出到暫存資料夾(不用 worktree,匯出的是 commit 裡的內容,未提交的變更不算)。
2. 安裝指令取自 `.github/workflows/*.yml|yaml` 每個 job 的 `run:`,與 repo 裡每個 Dockerfile(檔名 Dockerfile 或 *.Dockerfile、Dockerfile.*,不含 .dockerignore)的 `RUN`:
   每一處 `uv sync …` 取出它的旗標,照原旗標執行。Plan 資料夾(specs/plans/)裡的部署檔是設計稿,部署用的是複製到落點的那一份,不算。
3. 每次安裝都在沒有憑證的環境:環境變數只留 PATH,HOME 指向空的暫存資料夾(讀不到 ~/.gitconfig、~/.netrc、~/.ssh、uv 的設定與憑證),
   GIT_CONFIG_GLOBAL=/dev/null、GIT_CONFIG_NOSYSTEM=1、GIT_TERMINAL_PROMPT=0、GIT_ASKPASS=/bin/true、沒有 SSH_AUTH_SOCK,
   UV_CACHE_DIR 是空的新資料夾、UV_PROJECT_ENVIRONMENT 是每次安裝各自的新 venv;Python 直譯器沿用本機 uv 已裝好的(UV_PYTHON_INSTALL_DIR)。
   安裝失敗(例如要憑證才拿得到的私有依賴)就不過,附 stderr 最後幾行。
4. workflow 的每個 job 安裝成功後,在那個 venv 檢查同一個 job 的 `uv run …` 會跑到的程式:
   指令裡指到 repo 內模組(`tests.frontend.runner:Runner` 這種點號寫法取它所在的套件資料夾 `tests/frontend/`)或路徑(資料夾或 .py)的,
   以 ast 讀出底下每個 .py 頂層與函式內的 import,repo 裡找得到同名 .py 或資料夾的算本地模組不查,
   包在 `except ImportError`/`ModuleNotFoundError` 的 try 裡的不查,其餘以 importlib.util.find_spec 查,找不到就不過(附檔名、行號);
   `-m <模組>` 指到不在 repo 裡的模組也一樣查。只查不 import,不會執行測試程式碼。
沒有任何 `uv sync` 時回報 skipped: true,exit code 0(例如 npm 專案,這支腳本不適用)。

結果以 JSON 寫到 stdout:passed、skipped、installs(來源、指令、exit code、stderr 尾段)、imports(查不到的 import)、problems。
有任何安裝失敗或查不到的 import 時 exit code 是 1;參數錯誤、--repo 不是 git repo、找不到 uv 時是 2。
"""

import argparse
import ast
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

import yaml

UV_SYNC = re.compile(r"\buv\s+sync\b([^\n;&|]*)")
UV_RUN = re.compile(r"\buv\s+run\b([^\n;&|]*)")
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__"}
DESIGN_COPIES = Path("specs") / "plans"  # Plan 資料夾裡的部署檔是設計稿,不是部署用的那一份
IMPORT_ERRORS = {"ImportError", "ModuleNotFoundError"}


def flags_of(fragment: str) -> list[str]:
    """`uv sync` 後面的旗標;行尾的 `\\` 續行符號與引號照 shell 拆。"""
    return [token for token in shlex.split(fragment.replace("\\\n", " ").replace("\\", " ")) if token]


def workflow_jobs(root: Path) -> list[tuple[str, list[str]]]:
    """(來源, 這個 job 每個 run: 的文字)。YAML 解析失敗的檔交給 check_workflows.py 判,這裡略過。"""
    jobs = []
    folder = root / ".github" / "workflows"
    for file in sorted([*folder.glob("*.yml"), *folder.glob("*.yaml")]) if folder.is_dir() else []:
        try:
            data = yaml.safe_load(file.read_text(encoding="utf-8"))
        except yaml.YAMLError:
            continue
        for name, job in ((data or {}).get("jobs") or {}).items() if isinstance(data, dict) else []:
            steps = job.get("steps") if isinstance(job, dict) else None
            runs = [str(step["run"]) for step in steps or [] if isinstance(step, dict) and "run" in step]
            jobs.append((f"{file.relative_to(root)} jobs.{name}", runs))
    return jobs


def dockerfiles(root: Path) -> list[Path]:
    found = []
    for path in root.rglob("*"):
        relative = path.relative_to(root)
        if any(part in SKIP_DIRS for part in relative.parts) or not path.is_file() or relative.is_relative_to(DESIGN_COPIES):
            continue
        name = path.name
        if name.endswith(".dockerignore"):
            continue
        if name == "Dockerfile" or name.startswith("Dockerfile.") or name.endswith(".Dockerfile"):
            found.append(path)
    return sorted(found)


def local_names(root: Path) -> set[str]:
    names = set()
    for path in root.rglob("*"):
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts):
            continue
        if path.is_dir():
            names.add(path.name)
        elif path.suffix == ".py":
            names.add(path.stem)
    return names


def guarded(node: ast.AST, parents: dict[ast.AST, ast.AST]) -> bool:
    """這個 import 包在會接住 ImportError 的 try 裡。"""
    current = node
    while current in parents:
        parent = parents[current]
        if isinstance(parent, ast.Try) and current in parent.body:
            for handler in parent.handlers:
                kinds = handler.type.elts if isinstance(handler.type, ast.Tuple) else [handler.type]
                if handler.type is None or any(isinstance(k, ast.Name) and k.id in IMPORT_ERRORS for k in kinds):
                    return True
        current = parent
    return False


def imports_in(file: Path) -> list[tuple[int, str]]:
    try:
        tree = ast.parse(file.read_text(encoding="utf-8"))
    except (SyntaxError, UnicodeDecodeError):
        return []
    parents = {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names = [node.module]
        else:
            continue
        if not guarded(node, parents):
            found += [(node.lineno, name.split(".")[0]) for name in names]
    return found


def targets_of(command: str, root: Path) -> tuple[list[Path], list[str]]:
    """一行 uv run 指到的 repo 內路徑,與 `-m` 指到、不在 repo 裡的模組。"""
    paths, modules = [], []
    tokens = flags_of(command)
    for index, token in enumerate(tokens):
        value = token.split("=", 1)[1] if token.startswith("--") and "=" in token else token
        if value.startswith("-"):
            continue
        dotted = value.split(":", 1)[0]
        as_path = root / dotted
        as_module = root / Path(*dotted.split(".")) if re.fullmatch(r"[A-Za-z_][\w.]*", dotted) else None
        if as_path.exists() and (as_path.is_dir() or as_path.suffix == ".py"):
            paths.append(as_path)
        elif as_module and (as_module.with_suffix(".py").is_file() or as_module.is_dir()):
            paths.append(as_module.parent if as_module.with_suffix(".py").is_file() else as_module)
        elif index > 0 and tokens[index - 1] == "-m" and as_module is not None:
            modules.append(dotted.split(".")[0])
    return paths, modules


def run_install(source: str, flags: list[str], src: Path, work: Path, index: int, base_env: dict, timeout: float) -> dict:
    venv = work / f"venv-{index}"
    env = {**base_env, "UV_PROJECT_ENVIRONMENT": str(venv)}
    command = ["uv", "sync", *flags]
    try:
        done = subprocess.run(command, cwd=src, env=env, capture_output=True, text=True, encoding="utf-8", timeout=timeout)
        code, stderr = done.returncode, done.stderr
    except subprocess.TimeoutExpired:
        code, stderr = None, f"超過 {timeout:g} 秒沒有結束"
    return {"source": source, "command": " ".join(command), "exit_code": code,
            "stderr_tail": "\n".join(stderr.strip().splitlines()[-8:]), "venv": str(venv)}


def missing_modules(venv: Path, names: list[str], env: dict) -> set[str]:
    python = venv / "bin" / "python"
    probe = "import importlib.util, json, sys\nprint(json.dumps([n for n in json.load(sys.stdin) if importlib.util.find_spec(n) is None]))"
    done = subprocess.run([str(python), "-c", probe], input=json.dumps(sorted(set(names))), env=env,
                          capture_output=True, text=True, encoding="utf-8")
    if done.returncode != 0:
        raise RuntimeError(f"在 {venv} 查 import 失敗:{done.stderr.strip()[-300:]}")
    return set(json.loads(done.stdout))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", required=True, type=Path, help="專案根目錄(git repo)")
    parser.add_argument("--ref", default="HEAD", help="要匯出的 commit,預設 HEAD;未提交的變更不在內")
    parser.add_argument("--timeout", type=float, default=600, help="每一次 uv sync 的逾時秒數,預設 600")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    if not shutil.which("uv"):
        print("錯誤: 找不到 uv;先安裝 uv(https://docs.astral.sh/uv/)再執行", file=sys.stderr)
        return 2
    repo = args.repo.resolve()
    if subprocess.run(["git", "-C", str(repo), "rev-parse", "--verify", f"{args.ref}^{{commit}}"], capture_output=True).returncode != 0:
        print(f"錯誤: {repo} 不是 git repo,或沒有 {args.ref} 這個 commit;--repo 給專案根目錄", file=sys.stderr)
        return 2
    python_dir = subprocess.run(["uv", "python", "dir"], capture_output=True, text=True, encoding="utf-8").stdout.strip()

    with tempfile.TemporaryDirectory(prefix="deploy-install-") as tmp:
        work = Path(tmp)
        src, home = work / "src", work / "home"
        src.mkdir()
        home.mkdir()
        archive = work / "src.tar"
        with archive.open("wb") as handle:
            subprocess.run(["git", "-C", str(repo), "archive", "--format=tar", args.ref], stdout=handle, check=True)
        with tarfile.open(archive) as tar:
            tar.extractall(src, filter="data")

        base_env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(home), "LANG": "C.UTF-8",
            "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0", "GIT_ASKPASS": "/bin/true",
            "UV_CACHE_DIR": str(work / "cache"), "UV_NO_CONFIG": "1",
        }
        if python_dir:
            base_env["UV_PYTHON_INSTALL_DIR"] = python_dir

        plans = []  # (來源, 旗標, 這個 job 的 uv run 指令)
        for source, runs in workflow_jobs(src):
            text = "\n".join(runs)
            syncs = [flags_of(m.group(1)) for m in UV_SYNC.finditer(text)]
            commands = [m.group(1) for m in UV_RUN.finditer(text)]
            if syncs:
                plans.append((source, syncs[-1], commands))
        for file in dockerfiles(src):
            for match in UV_SYNC.finditer(file.read_text(encoding="utf-8")):
                plans.append((str(file.relative_to(src)), flags_of(match.group(1)), []))

        if not plans:
            print(json.dumps({"passed": True, "skipped": True, "reason": "workflow 與 Dockerfile 都沒有 uv sync,這支腳本不適用"}, ensure_ascii=False, indent=2))
            return 0

        names = local_names(src)
        installs, missing, problems = [], [], []
        for index, (source, flags, commands) in enumerate(plans):
            result = run_install(source, flags, src, work, index, base_env, args.timeout)
            installs.append({k: v for k, v in result.items() if k != "venv"})
            if result["exit_code"] != 0:
                problems.append(f"{source}:`{result['command']}` 在沒有憑證的乾淨環境裝不起來(exit {result['exit_code']}):{result['stderr_tail'][-400:]}")
                continue
            wanted: list[tuple[str, int, str]] = []
            for command in commands:
                paths, modules = targets_of(command, src)
                wanted += [(f"uv run{command}", 0, module) for module in modules if module not in names]
                for path in paths:
                    files = [path] if path.is_file() else [f for f in path.rglob("*.py") if not any(p in SKIP_DIRS for p in f.parts)]
                    for file in files:
                        wanted += [(str(file.relative_to(src)), line, name) for line, name in imports_in(file) if name not in names]
            if not wanted:
                continue
            absent = missing_modules(Path(result["venv"]), [name for _, _, name in wanted], base_env)
            seen = set()
            for where, line, name in wanted:
                if name in absent and (where, line, name) not in seen:
                    seen.add((where, line, name))
                    missing.append({"source": source, "file": where, "line": line, "module": name})
                    problems.append(f"{source}:{where}:{line} import {name} 在部署流程安裝的環境裡找不到;把提供它的套件直接宣告在部署會安裝的分組")

    result = {"passed": not problems, "skipped": False, "installs": installs, "imports": missing, "problems": problems}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
