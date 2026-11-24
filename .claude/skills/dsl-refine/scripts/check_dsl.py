# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""用 gherkin-and-dsl 的 check_gherkin_dsl.py 檢查端點的 Feature File 與 dsl.md,只回報必修項。

dsl-refine 寫完 dsl.md 之後用它自檢機械性的問題(句型引號、句型重疊、「用到它的案例」欄對不上等)。
它只呼叫 gherkin-and-dsl 的腳本,不做那支 Skill 的評審與試寫;建議項也不列。
結果以 JSON 寫到 stdout,有必修項時 exit code 是 1;gherkin-and-dsl 的腳本找不到或執行失敗時 exit code 是 2。
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

DEFAULT_SCRIPT = Path(__file__).resolve().parents[2] / "gherkin-and-dsl" / "scripts" / "check_gherkin_dsl.py"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--features",
        required=True,
        action="append",
        type=Path,
        help="放 *.feature 與 dsl.md 的端點資料夾;每個端點給一次,例如 --features features/backend --features features/frontend",
    )
    parser.add_argument(
        "--checker",
        type=Path,
        default=DEFAULT_SCRIPT,
        help=f"gherkin-and-dsl 的 check_gherkin_dsl.py 路徑,預設是同一層資料夾的 {DEFAULT_SCRIPT}",
    )
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    if not args.checker.is_file():
        print(f"錯誤: 找不到 {args.checker}。請確認 gherkin-and-dsl 裝在 dsl-refine 的同一層資料夾,或用 --checker 指定它的 scripts/check_gherkin_dsl.py。", file=sys.stderr)
        return 2

    command = ["uv", "run", str(args.checker), "--json"]
    for folder in args.features:
        command += ["--features", str(folder)]
    try:
        done = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", check=False)
    except FileNotFoundError:
        print("錯誤: 找不到 uv。請先安裝 uv(https://docs.astral.sh/uv/getting-started/installation/)。", file=sys.stderr)
        return 2
    try:
        report = json.loads(done.stdout)
    except json.JSONDecodeError:
        print(f"錯誤: gherkin-and-dsl 的腳本沒有輸出 JSON(exit code {done.returncode})。它的錯誤訊息:{done.stderr.strip()[:500]}", file=sys.stderr)
        return 2

    must = [f for f in report.get("findings", []) if f.get("嚴重度") == "必修"]
    parse_failed = report.get("parse_failed", [])
    result = {
        "passed": not must and not parse_failed,
        "summary": report.get("summary", {}),
        "parse_failed": parse_failed,
        "must_fix": must,
    }
    print(f"必修 {len(must)} 項,解析失敗 {len(parse_failed)} 個檔", file=sys.stderr)
    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
