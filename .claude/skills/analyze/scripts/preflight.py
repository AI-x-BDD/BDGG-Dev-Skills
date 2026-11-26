# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""跑一個 Plan 的前置檢查:核對 Truth 變更清單,再轉交同層 specify、spec-by-example、system-analysis、tasks(有 testplan.md 時加 testplan)的檢查腳本,彙整結果。

  truth-changes.md  本 skill 的 scripts/check_truth_changes.py(帶 --require-ch-coverage:清單和 git 一致、每條 CH 都已落實)
  spec.md           specify/scripts/check_spec.py(帶 --truth <專案根目錄>/specs/truth)
  features/acceptance/*.feature  spec-by-example/scripts/check_acceptance.py(每個檔一筆,帶 --spec;spec.md 後來補的 CH 有沒有進檔頭與旅程標籤在這裡擋)
  plan.md           system-analysis/scripts/check_plan.py(帶 --spec 與 --repo)
  testplan.md       testplan/scripts/check_testplan.py(帶 --contracts <專案根目錄>/specs/truth/contracts,資料夾存在時)
  tasks.md          tasks/scripts/check_tasks.py(帶 --plan 與 --repo;這次的範圍由 truth-changes.md 決定)

結構規則只維護在產出那份檔的 skill;這支腳本只負責找到腳本、以 uv run 執行並彙整。
tasks.md 以 Feature File 為 phase,不再依賴 testplan.md:testplan.md 不存在時略過這一筆,存在時(舊流程留下的)才照舊檢查。
結果以 JSON 寫到 stdout:每支一筆,含是否通過與不過的項目;有任何一支不過時 exit code 是 1,
找不到腳本、找不到 uv 或某支腳本無法執行時是 2。
"""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
SKILLS = SCRIPTS.parent.parent
TRUTH = Path("specs") / "truth"


def checks_for(plan: Path, repo: Path) -> list[tuple[str, Path, list[str]]]:
    """回傳 (檢查的檔名, 腳本路徑, 參數);testplan.md 不存在時沒有那一筆。"""
    spec = plan / "spec.md"
    testplan = plan / "testplan.md"
    truth = repo / TRUTH
    contracts = truth / "contracts"
    testplan_args = ["--spec", str(spec), "--plan", str(testplan)] + (["--contracts", str(contracts)] if contracts.is_dir() else [])
    checks = [
        ("truth-changes.md", SCRIPTS / "check_truth_changes.py", ["--plan", str(plan), "--repo", str(repo), "--require-ch-coverage"]),
        ("spec.md", SKILLS / "specify" / "scripts" / "check_spec.py", ["--spec", str(spec)] + (["--truth", str(truth)] if truth.is_dir() else [])),
        ("plan.md", SKILLS / "system-analysis" / "scripts" / "check_plan.py", ["--plan", str(plan / "plan.md"), "--spec", str(spec), "--repo", str(repo)]),
        ("tasks.md", SKILLS / "tasks" / "scripts" / "check_tasks.py", ["--tasks", str(plan / "tasks.md"), "--plan", str(plan), "--repo", str(repo)]),
    ]
    acceptance = sorted((plan / "features" / "acceptance").glob("*.feature"))
    checks[2:2] = [
        (f"features/acceptance/{feature.name}", SKILLS / "spec-by-example" / "scripts" / "check_acceptance.py", ["--feature", str(feature), "--spec", str(spec)])
        for feature in acceptance
    ]
    if testplan.is_file():
        checks.insert(len(checks) - 1, ("testplan.md", SKILLS / "testplan" / "scripts" / "check_testplan.py", testplan_args))
    return checks


def failed_items(report: dict) -> list[dict]:
    """從某支檢查腳本的 JSON 取出不過的規則與它的不符項。"""
    return [
        {"rule": check.get("rule") or check.get("check"), "violations": check.get("violations", [])}
        for check in report.get("checks", [])
        if check.get("result") == "不過"
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--plan",
        required=True,
        type=Path,
        help="要分析的 Plan 資料夾,也就是 spec.md、plan.md、tasks.md、truth-changes.md 所在的那一層,例如 specs/plans/004-chat-after-start",
    )
    parser.add_argument("--repo", type=Path, help="專案根目錄(git repo 的根,底下有 specs/truth);省略時用 Plan 資料夾往上三層")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    if not args.plan.is_dir():
        print(f"找不到 Plan 資料夾:{args.plan};請給 spec.md、plan.md、tasks.md 所在的那一層目錄,例如 specs/plans/004-chat-after-start。", file=sys.stderr)
        return 2
    plan = args.plan.resolve()
    repo = args.repo.resolve() if args.repo else plan.parents[2] if len(plan.parents) > 2 else plan
    if not (repo / "specs").is_dir():
        print(f"{repo} 底下沒有 specs/;--repo 要給專案根目錄,Plan 不在 <專案根目錄>/specs/plans/ 底下時一定要給。", file=sys.stderr)
        return 2

    uv = shutil.which("uv")
    if uv is None:
        print("找不到 uv;前置檢查的腳本以 uv run 執行,請先安裝 uv(https://docs.astral.sh/uv/)後重跑。", file=sys.stderr)
        return 2

    results = []
    for target, script, script_args in checks_for(plan, repo):
        if not script.is_file():
            print(
                f"找不到 {target} 的檢查腳本:{script}。"
                "check_truth_changes.py 在本 skill 的 scripts/,其餘要和 analyze 放在同一個 skills 資料夾底下(specify、spec-by-example、system-analysis、tasks,有 testplan.md 時加 testplan);請先安裝那支 skill,或把它們放到同一層後重跑。",
                file=sys.stderr,
            )
            return 2
        print(f"檢查 {target}:{script.relative_to(SKILLS).as_posix()}", file=sys.stderr)
        run = subprocess.run([uv, "run", "--quiet", str(script), *script_args], capture_output=True, text=True, encoding="utf-8")
        try:
            # 有的檢查腳本在 JSON 前面先印一行摘要,從第一個 { 開始解析
            report = json.loads(run.stdout[run.stdout.index("{"):])
        except (json.JSONDecodeError, ValueError):
            print(
                f"{target} 的檢查腳本沒有交回 JSON(exit code {run.returncode});它的錯誤訊息如下,照訊息修正輸入後重跑:\n{run.stderr.strip()}",
                file=sys.stderr,
            )
            return 2
        results.append(
            {
                "target": target,
                "script": script.relative_to(SKILLS).as_posix(),
                "passed": run.returncode == 0,
                "failed": failed_items(report),
            }
        )

    passed = all(result["passed"] for result in results)
    json.dump({"plan": args.plan.as_posix(), "repo": repo.as_posix(), "passed": passed, "checks": results}, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    failed = [result["target"] for result in results if not result["passed"]]
    print(f"{len(results)} 支前置檢查都通過" if passed else f"不過:{'、'.join(failed)}", file=sys.stderr)
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
