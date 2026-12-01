# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""執行回歸指令,解析它產生的 junit XML,列出每個 Scenario 的結果;給了 --baseline 時另列這次新壞掉的 Scenario。

步驟:
1. 先記下 --junit 底下既有 .xml 的修改時間與大小;不刪、不改任何既有檔(資料夾裡可能有使用者自己的 XML)。
2. 在 --repo 以 shell 執行 --cmd,記下秒數與 exit code;指令自己的 stdout、stderr 轉寫到本腳本的 stderr,
   本腳本的 stdout 只有結果 JSON。超過 --timeout 秒就結束整個行程群組並以 exit code 2 結束。
3. 解析 junit:只讀指令跑完後新出現或內容被改寫的 .xml(--junit 是資料夾就找底下含子資料夾的 .xml),沒動過的舊檔不讀。每個 testcase 變成一個 scenario:
   id、feature(testcase 的 classname,沒有就用所在 testsuite 的 name)、name、status(passed|failed|skipped|error)、file。
   id 是每個 scenario 的唯一鍵,在同一份程式上重跑時不變:
   `<junit 檔相對 --junit 的路徑>::<feature>::<name>`,testcase 有 line 屬性時再接 `@<line>`;
   同一個檔裡 feature、name(與 line)都相同的 testcase(例如 behave 同一個 Feature File 不同 Rule 底下的同名 Scenario)
   依出現順序從第 2 個起接 `#2`、`#3`…。junit 檔名(behave 的 TESTS-<feature>.xml)與 testcase 順序由 runner 決定,重跑時一樣。

各 runner 開 junit 的方式(把參數加進 --cmd):
- behave:`behave --junit --junit-directory reports/junit`,--junit 給 `reports/junit`(資料夾,每個 feature 一個 TESTS-*.xml)。
- cucumber-js:`npx cucumber-js --format junit:reports/cucumber.xml`,--junit 給 `reports/cucumber.xml`。
- playwright(含 playwright-bdd):`PLAYWRIGHT_JUNIT_OUTPUT_NAME=reports/playwright.xml npx playwright test --reporter=junit`,
  --junit 給 `reports/playwright.xml`。
- pytest(pytest-bdd):`pytest --junitxml=reports/pytest.xml`,--junit 給 `reports/pytest.xml`。

輸出 JSON 到 stdout:
- exit_code、seconds、scenarios、counts(passed、failed、skipped、error、total)。
- all_green:指令 exit 0、至少一個 passed、沒有 failed、error、skipped。
- 有 --baseline 時加 newly_failing:基準是 passed、這次不是 passed 的 scenario(這次找不到的 status 是 missing),
  以 id 比對(基準沒有 id 的舊輸出才退回用 (feature, name) 比對);另加 newly_failing_count(不重複 id 數)。
exit code:測試紅燈也是 0(紅燈是結果,不是腳本失敗);沒有產生 junit、junit 解析不了、指令逾時、參數或檔案錯誤是 2。
"""

import argparse
import json
import os
import signal
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

STATUSES = ("passed", "failed", "skipped", "error")


def fail(message: str) -> None:
    print(f"錯誤: {message}", file=sys.stderr)
    sys.exit(2)


def snapshot(junit: Path) -> dict[Path, tuple[int, int]]:
    files = [junit] if junit.is_file() else sorted(junit.rglob("*.xml")) if junit.is_dir() else []
    return {f: (f.stat().st_mtime_ns, f.stat().st_size) for f in files}


def fresh_xml(junit: Path, before: dict[Path, tuple[int, int]]) -> list[Path]:
    files = [junit] if junit.is_file() else sorted(junit.rglob("*.xml")) if junit.is_dir() else []
    return [f for f in files if before.get(f) != (f.stat().st_mtime_ns, f.stat().st_size)]


def run(cmd: str, cwd: Path, timeout: int) -> tuple[int, float]:
    started = time.monotonic()
    posix = os.name == "posix"
    proc = subprocess.Popen(cmd, shell=True, cwd=str(cwd), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            start_new_session=posix)
    try:
        output, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        if posix:
            os.killpg(proc.pid, signal.SIGKILL)
        else:
            proc.kill()
        output, _ = proc.communicate()
        sys.stderr.write(output.decode("utf-8", errors="replace"))
        fail(f"指令執行超過 --timeout {timeout} 秒,已中止:{cmd}。確認指令不會等待輸入,或把 --timeout 調大。")
    sys.stderr.write(output.decode("utf-8", errors="replace"))
    return proc.returncode, round(time.monotonic() - started, 3)


def testcase_status(case: ET.Element) -> str:
    tags = {child.tag for child in case}
    if "error" in tags:
        return "error"
    if "failure" in tags:
        return "failed"
    if "skipped" in tags:
        return "skipped"
    status = (case.get("status") or "").lower()
    if status in ("skipped", "untested", "undefined"):
        return "skipped"
    if status in ("failed", "failure"):
        return "failed"
    return "passed"


def parse(xml_file: Path, label: str) -> list[dict]:
    try:
        root = ET.parse(xml_file).getroot()
    except ET.ParseError as exc:
        fail(f"junit 檔 {xml_file} 不是合法的 XML({exc});確認 runner 的 junit 輸出參數。")
    scenarios = []
    seen: dict[str, int] = {}

    def collect(parent: ET.Element, suite_name: str) -> None:
        for case in parent.findall("testcase"):
            feature, name = case.get("classname") or suite_name, case.get("name") or ""
            key = f"{label}::{feature}::{name}" + (f"@{case.get('line')}" if case.get("line") else "")
            seen[key] = seen.get(key, 0) + 1
            scenario_id = key if seen[key] == 1 else f"{key}#{seen[key]}"
            scenarios.append({"id": scenario_id, "feature": feature, "name": name,
                              "status": testcase_status(case), "file": label})

    if root.tag != "testsuite":
        collect(root, root.get("name") or "")
    for suite in root.iter("testsuite"):
        collect(suite, suite.get("name") or "")
    return scenarios


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", required=True, type=Path, help="專案根目錄;指令在這裡執行,--junit 也相對它")
    parser.add_argument("--cmd", required=True, help="回歸指令(以 shell 執行),要含讓 runner 輸出 junit 的參數")
    parser.add_argument("--junit", required=True, help="junit 輸出的檔或資料夾,相對 --repo;資料夾會讀底下所有 .xml")
    parser.add_argument("--baseline", type=Path, help="先前一次本腳本的輸出檔(JSON),用來列出這次新壞掉的 scenario")
    parser.add_argument("--timeout", type=int, default=1800, help="指令最多跑幾秒,預設 1800")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    if not args.repo.is_dir():
        fail(f"找不到專案根目錄 {args.repo};--repo 要給要執行回歸指令的那個目錄。")
    if args.timeout <= 0:
        fail(f"--timeout 收到 {args.timeout};要給正整數秒數。")
    baseline = None
    if args.baseline is not None:
        if not args.baseline.is_file():
            fail(f"找不到 --baseline {args.baseline};要給先前一次本腳本寫到 stdout 的輸出檔。")
        try:
            baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            fail(f"--baseline {args.baseline} 不是合法的 JSON({exc})。")
        if not isinstance(baseline, dict) or not isinstance(baseline.get("scenarios"), list):
            fail(f"--baseline {args.baseline} 沒有 scenarios 清單;要給本腳本的輸出檔。")

    junit = args.repo / args.junit
    before = snapshot(junit)
    exit_code, seconds = run(args.cmd, args.repo, args.timeout)

    xml_files = fresh_xml(junit, before)
    if not xml_files:
        fail(f"指令跑完(exit {exit_code})但 {junit} 沒有產生 junit XML;確認 --cmd 有加輸出 junit 的參數,且 --junit 指到同一個位置。")

    scenarios = [s for f in xml_files for s in parse(f, f.name if f == junit else f.relative_to(junit).as_posix())]
    counts = {status: sum(1 for s in scenarios if s["status"] == status) for status in STATUSES}
    counts["total"] = len(scenarios)
    result = {
        "repo": str(args.repo),
        "cmd": args.cmd,
        "junit": args.junit,
        "exit_code": exit_code,
        "seconds": seconds,
        "scenarios": scenarios,
        "counts": counts,
        "all_green": exit_code == 0 and counts["passed"] > 0 and not (counts["failed"] or counts["error"] or counts["skipped"]),
    }
    if baseline is not None:
        now_by_id = {s["id"]: s["status"] for s in scenarios}
        now_by_name = {(s["feature"], s["name"]): s["status"] for s in scenarios}
        newly = []
        for s in baseline["scenarios"]:
            if s.get("status") != "passed":
                continue
            status = now_by_id.get(s["id"], "missing") if s.get("id") else now_by_name.get((s.get("feature"), s.get("name")), "missing")
            if status != "passed":
                newly.append({"id": s.get("id"), "feature": s.get("feature"), "name": s.get("name"), "status": status})
        result["newly_failing"] = newly
        result["newly_failing_count"] = len({n["id"] or (n["feature"], n["name"]) for n in newly})
    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    print(f"exit {exit_code}、{seconds} 秒:" + "、".join(f"{k} {v}" for k, v in counts.items()), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
