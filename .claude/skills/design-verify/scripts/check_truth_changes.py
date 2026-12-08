# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""核對一個 Plan 的 truth-changes.md(這次迭代對 specs/truth 的變更清單)和實際的改動、和 spec.md 的 CH 對得上。

檢查項目:清單的每一列欄位齊全、動作只用 ADD / MODIFY / DELETE;依據引用的 CH、FR、NFR、SC 在 spec.md 裡有定義,研究項 R<n> 在 research.md 裡有定義(Plan 裡有 research.md 時才查);
刪除與「修改既有 Rule」的列有 CH 當依據(techstack.md 的刪除不對應到行為,改成要有研究項當依據;design/ 底下設計文件的列是端點的內部結構,不要求 CH);清單列到的 Truth 檔和 `git diff <分支起點> -- specs/truth`(含還沒 commit 與未追蹤的檔)兩邊一致,
新增的檔剛好一列整個檔的 ADD(之後的回寫或修改不另加列)、刪掉的檔有一列整個檔的 DELETE;符號連結(git 的 mode 120000,例如替 behave 連進端點資料夾的 steps、environment.py)不是 Truth 檔,不比對、不必登記;給 --require-ch-coverage 時,spec.md 的每一條 CH 都要有一列登記在它指到的 Feature File 上。
分支起點讀自 spec.md 檔頭的 `**分支起點**`。任何 Truth 檔整份新增或刪除時,元素都寫 `(整個檔)`。
比對只到「檔」的層級:一個已經登記過的檔裡再多改一個元素而沒有補列,這支腳本看不出來。
stdout 的 changes 依 Truth 檔分組列出每一列(line 是它在 truth-changes.md 的行號),counts 有 ADD、MODIFY、DELETE 各幾列。結果以 JSON 寫到 stdout;有任何一項不過時 exit code 是 1。
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ACTIONS = ["ADD", "MODIFY", "DELETE"]
COLUMNS = ["Truth 檔", "元素", "動作", "登記者", "依據"]
BASE = re.compile(r"^\*\*分支起點\*\*:`([0-9a-f]{7,40})`\s*$")
CHANGE = re.compile(r"^- \*\*CH-(\d{3})\*\*\((.*?)\)`(.*?)` Rule「(.*)」:")
ITEM = re.compile(r"^- \*\*(FR|NFR|SC)-(\d{3})\*\*")
BASIS = re.compile(r"^(?:(CH|FR|NFR|SC)-(\d{3})|R(\d+))$")
WHOLE_FILE = "(整個檔)"
SYMLINK_MODE = "120000"
ABSENT_MODE = "000000"

R_FORMAT = "每一列欄位齊全、動作只用規定的值"
R_BASIS = "依據引用的編號都存在"
R_CH = "刪除與修改既有 Rule 的列有 CH 當依據"
RESEARCH_ITEM = re.compile(r"^## R(\d+)[.\s]")
TECHSTACK = "techstack.md"
DESIGN_PREFIX = "design/"
R_DIFF = "清單和實際改到的 Truth 檔一致"
R_COVERAGE = "每一條 CH 都登記在它指到的 Feature File 上"


def read_text(path: Path, what: str) -> str:
    if not path.is_file():
        print(f"錯誤: 找不到{what} {path};--plan 要給 Plan 資料夾(裡面有 spec.md 與 truth-changes.md)。", file=sys.stderr)
        sys.exit(2)
    return path.read_text(encoding="utf-8")


def cells(line: str) -> list[str]:
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), "-c", "core.quotepath=false", *args], capture_output=True, text=True, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--plan", required=True, type=Path, help="Plan 資料夾的路徑,例如 specs/plans/004-rematch-same-room")
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="專案根目錄(git repo 的根,底下有 specs/truth),預設為目前的工作目錄")
    parser.add_argument("--require-ch-coverage", action="store_true", help="要求 spec.md 的每一條 CH 都已登記在它指到的 Feature File 上;dsl-refine 寫完端點 Feature File 之後才給")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    spec_lines = read_text(args.plan / "spec.md", " spec.md").splitlines()
    list_lines = read_text(args.plan / "truth-changes.md", " truth-changes.md").splitlines()
    rules = [R_FORMAT, R_BASIS, R_CH, R_DIFF] + ([R_COVERAGE] if args.require_ch_coverage else [])
    violations: dict[str, list[dict]] = {rule: [] for rule in rules}

    def bad(rule: str, number: int, text: str, reason: str) -> None:
        violations[rule].append({"line": number, "text": text, "reason": reason})

    # spec.md:分支起點、CH 與需求編號
    base = next((m.group(1) for line in spec_lines if (m := BASE.match(line.strip()))), None)
    changes = {f"CH-{m.group(1)}": {"action": m.group(2), "feature": f"features/{m.group(3)}", "rule": m.group(4)}
               for line in spec_lines if (m := CHANGE.match(line.strip()))}
    defined = set(changes) | {f"{m.group(1)}-{m.group(2)}" for line in spec_lines if (m := ITEM.match(line.strip()))}
    research_path = args.plan / "research.md"
    research = {m.group(1) for line in research_path.read_text(encoding="utf-8").splitlines() if (m := RESEARCH_ITEM.match(line))} if research_path.is_file() else None

    # 清單的列
    rows = []
    header_seen = False
    for number, line in enumerate(list_lines, start=1):
        if not line.strip().startswith("|"):
            continue
        row = cells(line)
        if row == COLUMNS:
            header_seen = True
            continue
        if all(set(c) <= set("-: ") for c in row):
            continue
        if len(row) != len(COLUMNS) or not all(row):
            bad(R_FORMAT, number, line.strip(), f"每一列要有 {len(COLUMNS)} 欄({'、'.join(COLUMNS)}),而且每一格都要有值")
            continue
        path, element, action, owner, basis = row
        path = path.strip("`")
        if action not in ACTIONS:
            bad(R_FORMAT, number, line.strip(), f"動作「{action}」要是 {'、'.join(ACTIONS)} 之一")
        if path.startswith("specs/") or path.startswith("/"):
            bad(R_FORMAT, number, line.strip(), "Truth 檔寫成相對於 specs/truth 的路徑,例如 `features/backend/輪流猜測.feature`")
        ids = [part.strip() for part in basis.split("、")]
        for part in ids:
            match = BASIS.match(part)
            if not match:
                bad(R_BASIS, number, line.strip(), f"依據「{part}」看不懂;寫 CH-001、FR-001、NFR-001、SC-001 或研究項 R1,多個以「、」分隔")
            elif match.group(1) and part not in defined:
                bad(R_BASIS, number, line.strip(), f"依據 {part} 在 spec.md 裡沒有定義")
            elif match.group(3) and research is not None and match.group(3) not in research:
                bad(R_BASIS, number, line.strip(), f"依據 {part} 在這個 Plan 的 research.md 裡沒有對應的 `## {part}.` 研究項")
        rows.append({"line": number, "text": line.strip(), "path": path, "element": element, "action": action, "owner": owner, "basis": ids})
    if not header_seen:
        bad(R_FORMAT, 0, "", f"找不到表頭 `| {' | '.join(COLUMNS)} |`;truth-changes.md 由 specify 的 create_feature.py 建立,不要改表頭")

    # 刪除與修改既有 Rule 的列有 CH 當依據
    for row in rows:
        has_ch = any(part.startswith("CH-") for part in row["basis"])
        is_rule = row["path"].endswith(".feature") and (row["element"].startswith("Rule「") or row["element"] == WHOLE_FILE)
        if row["path"].startswith(DESIGN_PREFIX):
            continue  # 設計文件是端點的內部結構,不是對外行為;spec.md 的 CH 只指到 Feature File 的 Rule,刪除內部類別與模式不需要 CH
        if row["path"] == TECHSTACK:
            if row["action"] == "DELETE" and not any(re.fullmatch(r"R\d+", part) for part in row["basis"]):
                bad(R_CH, row["line"], row["text"], "techstack.md 的 DELETE 要有這次的研究項(R<n>)當依據,理由寫在 research.md;它牽涉到行為變更時再加上 CH")
        elif row["action"] == "DELETE" and not has_ch:
            bad(R_CH, row["line"], row["text"], "DELETE 的依據要有 spec.md「對既有行為的變更」的 CH;spec.md 沒有對應的 CH 時先回 specify 補上,不能自行刪除既有的東西")
        elif row["action"] == "MODIFY" and is_rule and not has_ch:
            bad(R_CH, row["line"], row["text"], "修改既有 Rule 的依據要有 CH;spec.md 沒有對應的 CH 時先回 specify 補上")

    # 清單和實際改到的 Truth 檔一致
    if base is None:
        bad(R_DIFF, 0, "", "spec.md 檔頭沒有 `**分支起點**:`<commit>``,無法和 git 比對")
    else:
        diff = git(args.repo, "diff", "--no-renames", "--raw", base, "--", "specs/truth")
        untracked = git(args.repo, "ls-files", "--others", "--exclude-standard", "--", "specs/truth")
        if diff.returncode != 0:
            bad(R_DIFF, 0, "", f"git diff 失敗:{diff.stderr.strip()};確認 --repo 是專案根目錄、分支起點 {base} 存在")
        else:
            actual: dict[str, str] = {}
            for line in diff.stdout.splitlines():
                meta, _, name = line.partition("\t")
                old_mode, new_mode, _old_sha, _new_sha, status = meta.lstrip(":").split()[:5]
                if {old_mode, new_mode} <= {SYMLINK_MODE, ABSENT_MODE}:
                    continue
                actual[name.removeprefix("specs/truth/")] = status[0]
            for name in untracked.stdout.splitlines():
                if (args.repo / name).is_symlink():
                    continue
                actual[name.removeprefix("specs/truth/")] = "A"
            listed: dict[str, list[dict]] = {}
            for row in rows:
                listed.setdefault(row["path"], []).append(row)
            for name, status in sorted(actual.items()):
                if name not in listed:
                    bad(R_DIFF, 0, name, f"specs/truth/{name} 從分支起點之後被{'新增' if status == 'A' else '刪除' if status == 'D' else '修改'}了,清單卻沒有登記;改它的那一支 Skill 要補一列")
                elif status == "A" and [(r["element"], r["action"]) for r in listed[name]] != [(WHOLE_FILE, "ADD")]:
                    bad(R_DIFF, listed[name][0]["line"], name, f"這個檔是這次新增的,清單只登記一列 {WHOLE_FILE} ADD;之後的回寫或修改不另加列")
                elif status == "D" and not any(r["action"] == "DELETE" and r["element"] == WHOLE_FILE for r in listed[name]):
                    bad(R_DIFF, listed[name][0]["line"], name, f"這個檔被刪掉了,清單要有一列元素是 {WHOLE_FILE}、動作是 DELETE")
                elif status == "M" and any(r["element"] == WHOLE_FILE for r in listed[name]):
                    bad(R_DIFF, listed[name][0]["line"], name, f"這個檔還在、只是內容改了,元素不能寫 {WHOLE_FILE};寫出改到的元素")
            for name in sorted(set(listed) - set(actual)):
                bad(R_DIFF, listed[name][0]["line"], name, f"清單登記了 specs/truth/{name},但它和分支起點比沒有任何改動;沒改就拿掉這一列,要改就去改")

    # 每一條 CH 都登記在它指到的 Feature File 上
    if args.require_ch_coverage:
        for ch, info in sorted(changes.items()):
            if not any(ch in row["basis"] and row["path"] == info["feature"] for row in rows):
                bad(R_COVERAGE, 0, ch, f"{ch} 指到 {info['feature']} 的 Rule「{info['rule']}」,清單裡卻沒有一列登記在這個檔、依據含 {ch};由 dsl-refine 改完那條 Rule 後登記")

    checks = [{"rule": rule, "result": "不過" if violations[rule] else "過", "violations": violations[rule]} for rule in rules]
    passed = not any(violations.values())
    by_file: dict[str, list[dict]] = {}
    for row in rows:
        by_file.setdefault(row["path"], []).append({k: row[k] for k in ("line", "element", "action", "owner", "basis")})
    report = {"plan": args.plan.as_posix(), "base": base, "passed": passed, "counts": {"rows": len(rows), "files": len(by_file), "CH": len(changes), **{action: sum(1 for row in rows if row["action"] == action) for action in ACTIONS}}, "changes": by_file, "checks": checks}
    print(f"清單 {len(rows)} 列、{len(by_file)} 個 Truth 檔,{sum(len(v) for v in violations.values())} 個不符項", file=sys.stderr)
    json.dump(report, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
