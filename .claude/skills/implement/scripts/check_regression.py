# /// script
# requires-python = ">=3.10"
# dependencies = ["gherkin-official>=43.0.0,<44"]
# ///
"""交付前的 Truth 全部回歸:執行 tasks.md〈端點〉表每個 Endpoint 的回歸指令,比對通過的 Scenario 數和那個端點資料夾全部的 Scenario 數。

端點:tasks.md `## 端點` 表(到下一個 `#` 開頭的標題為止,`### 依賴矩陣` 不算)第一欄是 `E<數字>…` 或以「跨端點」開頭的每一列;第二欄是 `features/` 底下的資料夾,標題含「回歸」的那一欄(沒有時取第四欄)第一段反引號是回歸指令;
      那一欄以「無」開頭或沒有反引號指令的列(跨端點)不跑,列在 skipped
Scenario 數:以官方 Gherkin parser 編譯 `<--repo>/specs/truth/features/<資料夾>/` 底下每個 `.feature` 的 pickle
      (Scenario Outline 每個 Examples 列一個),total 是全部,manual 是其中帶 `@人工` 的
執行:在 `--repo`(專案根目錄)以 shell 照原文執行回歸指令,一條跑完才跑下一條;解析 behave、playwright 或 cucumber-js 印出的計數
判定:結束碼是 0,failed、skipped、undefined、pending、untested、flaky、did not run、interrupted、ambiguous、error 都是 0,
      而且通過數等於 total;通過數等於 total − manual 也算過(runner 的設定排除了 `@人工`),這時 manual_excluded 是 true。
      通過數比這兩個數都少,代表有 Feature File 沒有被回歸指令收進去,problems 寫出差幾個
結果以 JSON 寫到 stdout:endpoints(每個端點的 folder、command、total、manual、run、manual_excluded、problems、ok)、skipped、summary。
全部過時 exit code 是 0,有端點不過時是 1,參數、檔案、Gherkin 語法有問題或看不懂 runner 的計數時是 2。
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from gherkin.parser import Parser
from gherkin.pickles.compiler import Compiler

ENDPOINT_HEADING = re.compile(r"^## 端點\s*$")
CODE = re.compile(r"`([^`]+)`")
ENDPOINT_ROW = re.compile(r"^(?:E\d+|跨端點)")
CELL_SPLIT = re.compile(r"(?<!\\)\|")
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
BEHAVE_LINE = re.compile(r"^\s*(\d+) scenarios? passed,(.*)$", re.MULTILINE)
BEHAVE_STEPS = re.compile(r"^\s*(\d+) steps? passed,(.*)$", re.MULTILINE)
PAIR = re.compile(r"(\d+) ([a-z][a-z ]*?)(?=,|$|\))")
PLAYWRIGHT_LINE = re.compile(r"^\s*(\d+) (passed|failed|flaky|skipped|did not run|interrupted)\b", re.MULTILINE)
CUCUMBER_LINE = re.compile(r"^\s*(\d+) scenarios? \(([^)]*)\)", re.MULTILINE)
MANUAL = "@人工"
BAD_STATES = ("failed", "skipped", "undefined", "pending", "untested", "flaky", "did not run", "interrupted", "ambiguous", "error", "errored")


def fail(message: str) -> None:
    print(f"錯誤: {message}", file=sys.stderr)
    sys.exit(2)


def read_text(path: Path, hint: str) -> str:
    if not path.is_file():
        fail(f"找不到 {path}。{hint}")
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        fail(f"{path} 不是 UTF-8 編碼。請把它轉存成 UTF-8 再執行。")
    return ""


def parse_endpoints(text: str) -> list[dict]:
    """讀 `## 端點` 表(到下一個 `#` 開頭的標題為止,`### 依賴矩陣` 不算進來;只收第一欄是 `E<數字>…` 或以「跨端點」開頭的列):第一欄 Endpoint、第二欄資料夾、回歸欄的第一段反引號指令(以「無」開頭或沒有指令時是 None)。"""
    rows: list[dict] = []
    inside = False
    regression_index = 3
    for line in text.splitlines():
        if ENDPOINT_HEADING.match(line):
            inside = True
            continue
        if inside and line.startswith("#"):  # 下一個標題(含 `### 依賴矩陣`)就是表的結尾
            break
        if not inside or not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in CELL_SPLIT.split(line.strip().strip("|"))]
        if all(set(c) <= set("-: ") for c in cells):
            continue
        if cells[0] == "Endpoint":
            regression_index = next((i for i, c in enumerate(cells) if "回歸" in c), 3)
            continue
        if not ENDPOINT_ROW.match(cells[0]) or len(cells) <= regression_index:
            continue
        cell = cells[regression_index]
        codes = CODE.findall(cell)
        command = None if cell.startswith("無") or not codes else codes[0]
        rows.append({"endpoint": cells[0], "folder": cells[1].strip("`").rstrip("/"), "command": command})
    return rows


def count_pickles(folder: Path) -> tuple[int, int, int]:
    """回傳 (Feature File 數, pickle 數, 其中帶 @人工 的數)。"""
    files = sorted(folder.rglob("*.feature"))
    total = manual = 0
    for path in files:
        try:
            doc = Parser().parse(read_text(path, "Feature File 讀不到。"))
        except Exception as error:  # gherkin 的語法錯誤有好幾種類別,一律回報檔名與原因
            fail(f"{path} 不是合法的 Gherkin:{error}。先修好 Feature File 再跑回歸。")
        doc["uri"] = str(path)
        for pickle in Compiler().compile(doc):
            total += 1
            manual += any(t["name"] == MANUAL for t in pickle["tags"])
    return len(files), total, manual


def parse_counts(output: str) -> tuple[str, dict[str, int]] | None:
    """從 runner 的輸出取出 Scenario 的計數;認得 behave、playwright、cucumber-js,都認不得時回傳 None。"""
    text = ANSI.sub("", output)
    behave = BEHAVE_LINE.findall(text)
    if behave:
        passed, rest = behave[-1]
        counts = {"passed": int(passed)}
        counts.update({name.strip(): int(n) for n, name in PAIR.findall(rest)})
        steps = BEHAVE_STEPS.findall(text)
        if steps:
            for n, name in PAIR.findall(steps[-1][1]):
                if name.strip() in ("undefined", "pending"):
                    counts[name.strip()] = counts.get(name.strip(), 0) + int(n)
        return "behave", counts
    cucumber = CUCUMBER_LINE.findall(text)
    if cucumber:
        total, inner = cucumber[-1]
        counts = {name.strip(): int(n) for n, name in PAIR.findall(inner)}
        counts.setdefault("passed", 0)
        counts["total"] = int(total)
        return "cucumber-js", counts
    playwright = PLAYWRIGHT_LINE.findall(text)
    if playwright:
        counts = {name: int(n) for n, name in playwright}
        counts.setdefault("passed", 0)
        return "playwright", counts
    return None


def run(command: str, repo: Path, timeout: int) -> dict:
    print(f"執行: {command}", file=sys.stderr)
    try:
        done = subprocess.run(command, shell=True, cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"command": command, "exit_code": None, "error": f"超過 {timeout} 秒沒有結束"}
    output = done.stdout + "\n" + done.stderr
    parsed = parse_counts(output)
    if parsed is None:
        tail = "\n".join(ANSI.sub("", output).strip().splitlines()[-15:])
        fail(f"看不懂這個回歸指令的輸出,取不到 Scenario 的計數(結束碼 {done.returncode}):`{command}`\n--- 輸出最後 15 行 ---\n{tail}\n"
             "要認得的是 behave 的「N scenarios passed, …」、playwright 的「N passed」或 cucumber-js 的「N scenarios (…)」;"
             "確認指令照 tasks.md〈端點〉表原文、在專案根目錄(--repo)執行得起來。")
    kind, counts = parsed
    return {"command": command, "exit_code": done.returncode, "runner": kind, "counts": counts}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tasks", required=True, type=Path, help="tasks.md 的路徑,讀裡面的 `## 端點` 表")
    parser.add_argument("--repo", required=True, type=Path, help="專案根目錄(底下有 specs/truth);回歸指令(`cd backend && …` 這種寫法)在這裡執行")
    parser.add_argument("--timeout", type=int, default=3600, help="每一條回歸指令最多跑幾秒,預設 3600")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    rows = parse_endpoints(read_text(args.tasks, "--tasks 要給 tasks.md 的路徑。"))
    if not rows:
        fail(f"{args.tasks} 裡沒有 `## 端點` 表,或表裡沒有任何一列。--tasks 要給 tasks skill 產出的 tasks.md。")
    truth = args.repo / "specs" / "truth" / "features"
    if not truth.is_dir():
        fail(f"{args.repo} 底下沒有 specs/truth/features。--repo 要給專案根目錄。")

    endpoints: list[dict] = []
    skipped: list[dict] = []
    for row in rows:
        if row["command"] is None:
            skipped.append({"endpoint": row["endpoint"], "folder": row["folder"], "reason": "〈端點〉表的回歸欄寫「無」或沒有指令"})
            continue
        folder = truth / row["folder"]
        if not folder.is_dir():
            fail(f"〈端點〉表的 {row['endpoint']} 寫資料夾 `{row['folder']}/`,但 {folder} 不存在。")
        files, total, manual = count_pickles(folder)
        result = run(row["command"], args.repo, args.timeout)
        entry = {"endpoint": row["endpoint"], "folder": row["folder"], "command": row["command"], "feature_files": files,
                 "total": total, "manual": manual, "run": result, "manual_excluded": False, "problems": [], "ok": False}
        endpoints.append(entry)
        if result.get("error"):
            entry["problems"].append(result["error"])
            continue
        counts = result["counts"]
        passed = counts.get("passed", 0)
        if passed == total:
            pass
        elif manual and passed == total - manual:
            entry["manual_excluded"] = True
        else:
            entry["problems"].append(f"通過 {passed} 個 Scenario,資料夾裡有 {total} 個(其中 @人工 {manual} 個);"
                                     f"差 {total - passed} 個,確認回歸指令有收到 specs/truth/features/{row['folder']}/ 的每個 Feature File")
        bad = {k: v for k, v in counts.items() if k in BAD_STATES and v}
        if bad:
            entry["problems"].append("有 " + "、".join(f"{v} 個 {k}" for k, v in bad.items()))
        if result["exit_code"] != 0:
            entry["problems"].append(f"回歸指令的結束碼是 {result['exit_code']}")
        entry["ok"] = not entry["problems"]

    failed = [e for e in endpoints if not e["ok"]]
    summary = {"endpoints": len(endpoints), "ok": len(endpoints) - len(failed), "failed": len(failed), "skipped": len(skipped),
               "total_scenarios": sum(e["total"] for e in endpoints), "passed": sum(e["run"].get("counts", {}).get("passed", 0) for e in endpoints)}
    print(json.dumps({"tasks": str(args.tasks), "repo": str(args.repo), "endpoints": endpoints, "skipped": skipped, "summary": summary},
                     ensure_ascii=False, indent=2))
    print(f"回歸 {summary['endpoints']} 個端點,{summary['ok']} 個過、{summary['failed']} 個不過;通過 {summary['passed']} 個 Scenario,"
          f"資料夾裡共 {summary['total_scenarios']} 個;不跑的 {summary['skipped']} 列", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
