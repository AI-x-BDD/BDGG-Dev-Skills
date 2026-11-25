# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""列出專案 Truth 裡既有的 Feature 與 Rule:specs/truth/features/<端點>/*.feature 的 Feature 標題與每條 Rule 的標題。

用來在寫規格之前對照「這次的需求會修改或刪除哪些既有行為」;spec.md 的 CH 要照這裡輸出的 feature_file 與 Rule 標題原樣引用。
結果以 JSON 寫到 stdout:truth、features(每個檔的 feature_file、endpoint、feature、rules[title、line])、counts。
專案還沒有 specs/truth/features 時 features 是空清單,exit code 仍是 0。
給 --base <commit> 時列的是那個 commit 當時的 Truth(Plan 進行到一半、Truth 已經被改過,要回頭補 CH 時用 spec.md 的分支起點);不給就列工作目錄裡的。
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

FEATURE_LINE = re.compile(r"^\s*Feature:\s*(.*?)\s*$")
RULE_LINE = re.compile(r"^\s*Rule:\s*(.*?)\s*$")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--truth", required=True, type=Path, help="專案的 specs/truth 資料夾路徑,例如 specs/truth;資料夾不存在視為專案還沒有 Truth")
    parser.add_argument("--base", help="改列這個 commit 當時的 Truth,給 spec.md 檔頭的分支起點;省略時列工作目錄裡現在的 Truth")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    if args.truth.exists() and not args.truth.is_dir():
        print(f"錯誤: --truth 收到 {args.truth},它是一個檔案;請給 specs/truth 這個資料夾的路徑。", file=sys.stderr)
        return 1

    root = args.truth / "features"
    sources: list[tuple[Path, list[str]]] = []
    if args.base:
        def git(*a: str) -> subprocess.CompletedProcess:
            return subprocess.run(["git", "-C", str(args.truth if args.truth.is_dir() else Path.cwd()), "-c", "core.quotepath=false", *a], capture_output=True, text=True, encoding="utf-8")
        top = git("rev-parse", "--show-toplevel")
        if top.returncode != 0:
            print(f"錯誤: 給了 --base,但 {args.truth} 不在 git repo 裡;拿掉 --base 改列工作目錄裡的 Truth。", file=sys.stderr)
            return 1
        prefix = root.resolve().relative_to(Path(top.stdout.strip()).resolve()).as_posix()
        listed = subprocess.run(["git", "-C", top.stdout.strip(), "-c", "core.quotepath=false", "ls-tree", "-r", "--name-only", args.base, "--", prefix], capture_output=True, text=True, encoding="utf-8")
        if listed.returncode != 0:
            print(f"錯誤: 讀不到 commit {args.base}:{listed.stderr.strip()};--base 要給 spec.md 檔頭的分支起點。", file=sys.stderr)
            return 1
        for name in sorted(n for n in listed.stdout.splitlines() if n.endswith(".feature")):
            shown = subprocess.run(["git", "-C", top.stdout.strip(), "show", f"{args.base}:{name}"], capture_output=True, text=True, encoding="utf-8")
            sources.append((Path(name).relative_to(prefix), shown.stdout.splitlines()))
    else:
        for path in sorted(root.rglob("*.feature")) if root.is_dir() else []:
            try:
                sources.append((path.relative_to(root), path.read_text(encoding="utf-8").splitlines()))
            except UnicodeDecodeError:
                print(f"錯誤: {path} 不是 UTF-8 編碼;請轉存成 UTF-8 再執行。", file=sys.stderr)
                return 1
    features = []
    for relative, lines in sources:
        title = next((m.group(1) for line in lines if (m := FEATURE_LINE.match(line))), "")
        rules = [{"title": m.group(1), "line": number} for number, line in enumerate(lines, start=1) if (m := RULE_LINE.match(line))]
        features.append({
            "feature_file": relative.as_posix(),
            "endpoint": relative.parts[0] if len(relative.parts) > 1 else "",
            "feature": title,
            "rules": rules,
        })

    if not root.is_dir() and not args.base:
        print(f"{root.as_posix()} 不存在:這個專案還沒有 Truth 的 Feature File", file=sys.stderr)
    report = {
        "truth": args.truth.as_posix(),
        "features": features,
        "counts": {"feature_files": len(features), "rules": sum(len(f["rules"]) for f in features)},
    }
    print(f"列出 {report['counts']['feature_files']} 個 Feature File、{report['counts']['rules']} 條 Rule", file=sys.stderr)
    json.dump(report, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
