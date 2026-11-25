# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""開出這次迭代的 Plan Package:specs/plans/<NNN>-<功能簡稱>/、它的分支、分支起點與空的 truth-changes.md。

編號一律取 specs/plans/ 底下 NNN- 開頭資料夾的最大編號加 1,沒有就從 001 開始;功能簡稱和既有的 Plan 相同也另開新的,不沿用。
預設以 `git switch -c <NNN>-<功能簡稱>` 開分支並切過去;給 --reuse-branch 時留在目前的分支。分支起點是執行當下的 HEAD commit。
結果以 JSON 寫到 stdout:branch、base、spec_dir、spec_path、truth_changes_path、number。
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

SHORT_NAME = re.compile(r"^[a-z][a-z0-9]*(-[a-z][a-z0-9]*){1,3}$")
PLAN_DIR = re.compile(r"^(\d{3})-(.+)$")

TRUTH_CHANGES = """# Truth 變更清單:{plan}

> 這次迭代對 `specs/truth/` 的每一項新增、修改、刪除。改 Truth 的 Skill 改完就各自追加一列;下游的 Skill 以這份清單得知上游改了什麼。
> Truth 檔寫相對於 `specs/truth` 的路徑;元素寫改到的最小單位,整份新增或刪除的檔寫 `(整個檔)`;動作只用 ADD、MODIFY、DELETE。
> 依據寫這次 Plan 的編號:修改或刪除既有的 Rule、刪除契約或資料的元素,要有 spec.md「對既有行為的變更」的 CH;`techstack.md` 寫研究項(R1);其餘寫需求編號(FR、NFR、SC)。

| Truth 檔 | 元素 | 動作 | 登記者 | 依據 |
|---|---|---|---|---|
"""


def git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--short-name", required=True, help="功能簡稱:2 到 4 個小寫英文單字,以連字號連接,例如 photo-album-organizer")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="專案根目錄(git repo 的根),預設為目前的工作目錄")
    parser.add_argument("--reuse-branch", action="store_true", help="沿用目前的分支,不另開 <NNN>-<功能簡稱> 分支;使用者選擇沿用時才給")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    if not SHORT_NAME.match(args.short_name):
        print(
            f"錯誤: 收到的功能簡稱是 {args.short_name!r};預期是 2 到 4 個小寫英文單字、以連字號連接,"
            "每個單字以字母開頭,例如 photo-album-organizer。",
            file=sys.stderr,
        )
        return 1
    if not args.root.is_dir():
        print(f"錯誤: --root 收到 {args.root},這不是一個存在的目錄;請給專案的根目錄。", file=sys.stderr)
        return 1

    head = git(args.root, "rev-parse", "--verify", "HEAD")
    if head.returncode != 0:
        print(
            f"錯誤: {args.root} 不是 git repo,或還沒有任何 commit;分支起點要記一個 commit,"
            "請先 `git init` 並提交一次,或把 --root 指到 repo 的根目錄。",
            file=sys.stderr,
        )
        return 1
    base = head.stdout.strip()

    plans = args.root / "specs" / "plans"
    numbers = [int(m.group(1)) for p in (plans.iterdir() if plans.is_dir() else []) if p.is_dir() and (m := PLAN_DIR.match(p.name))]
    number = max(numbers, default=0) + 1
    plan = f"{number:03d}-{args.short_name}"

    if args.reuse_branch:
        current = git(args.root, "branch", "--show-current").stdout.strip()
        if not current:
            print("錯誤: 目前不在任何分支上(detached HEAD),沒有分支可以沿用;拿掉 --reuse-branch 讓腳本另開分支。", file=sys.stderr)
            return 1
        branch = current
    else:
        branch = plan
        switched = git(args.root, "switch", "-c", branch)
        if switched.returncode != 0:
            print(
                f"錯誤: 開不出分支 {branch}:{switched.stderr.strip()};分支已存在時先刪掉或改名,"
                "要留在目前的分支就加 --reuse-branch。",
                file=sys.stderr,
            )
            return 1

    spec_dir = plans / plan
    spec_dir.mkdir(parents=True)
    truth_changes = spec_dir / "truth-changes.md"
    truth_changes.write_text(TRUTH_CHANGES.format(plan=plan), encoding="utf-8")

    print(f"開出 {spec_dir.as_posix()},分支 {branch},起點 {base[:7]}", file=sys.stderr)
    result = {
        "branch": branch,
        "base": base,
        "spec_dir": spec_dir.as_posix(),
        "spec_path": (spec_dir / "spec.md").as_posix(),
        "truth_changes_path": truth_changes.as_posix(),
        "number": f"{number:03d}",
    }
    json.dump(result, sys.stdout, ensure_ascii=False)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
