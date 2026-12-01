# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""量出「加一個新變體」在丟棄式 worktree 裡改到了哪些既有檔、動到哪些模組,判定是否只新增檔、只改允許的註冊點。

取 --worktree 相對 --base 的所有變更,含已 commit、已 stage、還沒 stage 與未追蹤(不含 .gitignore 掉的)的檔:
- 追蹤中的檔用 `git diff --name-status --no-renames <base>`(工作目錄對 base,不讀寫 index);
- 未追蹤的檔用 `git ls-files --others --exclude-standard`,一律算新增;
- 全程加 `--no-optional-locks`,不會改到使用者的 index。改名視為刪除加新增。
再用設計文件 §5.1 的程式位置把改到的檔對到模組;不在任何模組路徑底下的檔(例如測試檔)對到 `outside`。

輸出 JSON 到 stdout:
- added、modified、deleted:相對 worktree 根目錄的路徑。
- files:每個改到的檔的 path、status(added|modified|deleted)、module。
- modified_not_allowed:modified 裡不在 --allowed 的檔。
- actual_modules:改到的檔對到的模組(含 outside);expected_modules:--expected-modules。
- module_mismatch:actual_modules 去掉 outside 之後與 expected_modules 不同時為 true;unexpected_modules 是多的、missing_modules 是少的。
- passed:deleted 為空、modified 都在 --allowed 裡、modified 數不超過 --max-modified;reasons 列出不過的原因。
  passed 不看 module_mismatch(那是另一項發現)。
exit code:passed 為 true 時 0、false 時 1;參數錯、不是 git worktree、base 不存在或設計文件讀不了時 2。
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

BACKTICK = re.compile(r"`([^`]+)`")
MODULE_ID = re.compile(r"^模\d+$")


def fail(message: str) -> None:
    print(f"錯誤: {message}", file=sys.stderr)
    sys.exit(2)


def cells(line: str) -> list[str]:
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def prose_lines(lines: list[str]) -> list[tuple[int, str]]:
    out, fenced = [], False
    for number, line in enumerate(lines, start=1):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if not fenced:
            out.append((number, line))
    return out


def section(numbered: list[tuple[int, str]], pattern: re.Pattern, level: int) -> list[tuple[int, str]] | None:
    picked, inside, found = [], False, False
    for number, line in numbered:
        m = re.match(r"^(#+)\s", line)
        if m and len(m.group(1)) <= level:
            inside = len(m.group(1)) == level and bool(pattern.match(line))
            found = found or inside
            continue
        if inside:
            picked.append((number, line))
    return picked if found else None


def tables(numbered: list[tuple[int, str]]) -> list[tuple[list[str], list[list[str]]]]:
    result, i = [], 0
    while i < len(numbered):
        line = numbered[i][1]
        nxt = numbered[i + 1][1] if i + 1 < len(numbered) else ""
        if line.strip().startswith("|") and nxt.strip().startswith("|") and all(set(c) <= set("-: ") and c for c in cells(nxt)):
            header, rows = cells(line), []
            i += 2
            while i < len(numbered) and numbered[i][1].strip().startswith("|"):
                rows.append(cells(numbered[i][1]))
                i += 1
            result.append((header, rows))
            continue
        i += 1
    return result


def normalize_path(raw: str) -> str:
    text = raw.strip().replace("\\", "/")
    while text.startswith("./"):
        text = text[2:]
    return text.rstrip("/")


def read_module_paths(design: Path) -> list[tuple[str, str]]:
    """從 §5.1 取出 [(模N, 程式位置)],依路徑長度由長到短排,方便取最長的前綴。"""
    if not design.is_file():
        fail(f"找不到設計文件 {design};--design 要給 specs/truth/design/<端點>.md 的路徑。")
    try:
        lines = design.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError as exc:
        fail(f"設計文件 {design} 不是 UTF-8 文字檔({exc})。")
    body = section(prose_lines(lines), re.compile(r"^### 5\.1(\s|$)"), 3)
    if body is None:
        fail(f"設計文件 {design} 裡找不到 `### 5.1 模組表`。")
    for header, rows in tables(body):
        if not any("程式位置" in h for h in header):
            continue
        id_col = next((i for i, h in enumerate(header) if h == "#"), 0)
        path_col = next(i for i, h in enumerate(header) if "程式位置" in h)
        pairs = [(row[id_col], normalize_path(p)) for row in rows if id_col < len(row) and MODULE_ID.match(row[id_col])
                 for p in BACKTICK.findall(row[path_col] if path_col < len(row) else "") if normalize_path(p)]
        return sorted(pairs, key=lambda x: -len(x[1]))
    fail(f"設計文件 {design} 的 §5.1 裡找不到表頭含「程式位置」的模組表。")
    return []


def module_of(path: str, module_paths: list[tuple[str, str]]) -> str:
    for module_id, prefix in module_paths:
        if path == prefix or path.startswith(prefix + "/"):
            return module_id
    return "outside"


def git(worktree: Path, *args: str) -> str:
    result = subprocess.run(["git", "--no-optional-locks", "-C", str(worktree), *args],
                            capture_output=True, text=True, encoding="utf-8")
    if result.returncode != 0:
        fail(f"git {' '.join(args)} 失敗(exit {result.returncode}):{result.stderr.strip()}")
    return result.stdout


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--worktree", required=True, type=Path, help="加了新變體的丟棄式 git worktree 根目錄")
    parser.add_argument("--base", required=True, help="開 worktree 時的 commit(雜湊、分支或 tag),變更都相對它算")
    parser.add_argument("--design", required=True, type=Path, help="設計文件的路徑,從 §5.1 的程式位置把檔對到模組")
    parser.add_argument("--allowed", action="append", default=[],
                        help="允許修改的既有檔(註冊點),相對 --worktree,可重複")
    parser.add_argument("--expected-modules", required=True,
                        help="§5.3 寫的、這個需求變化預期動到的模組,逗號分隔,例如 模2 或 模2,模5")
    parser.add_argument("--max-modified", type=int, default=1, help="最多允許修改幾個既有檔,預設 1")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    if not args.worktree.is_dir():
        fail(f"找不到 worktree {args.worktree};--worktree 要給加了新變體的那個 git worktree 的根目錄。")
    if args.max_modified < 0:
        fail(f"--max-modified 收到 {args.max_modified};要給 0 以上的整數。")
    expected = [m.strip() for m in re.split(r"[,,、]", args.expected_modules) if m.strip()]
    bad = [m for m in expected if not MODULE_ID.match(m)]
    if bad:
        fail(f"--expected-modules 裡的 {'、'.join(bad)} 不是 模N;要給逗號分隔的模組編號,例如 模2,模5。")
    module_paths = read_module_paths(args.design)

    toplevel = Path(git(args.worktree, "rev-parse", "--show-toplevel").strip()).resolve()
    if toplevel != args.worktree.resolve():
        fail(f"--worktree {args.worktree} 不是 git worktree 的根目錄(根目錄是 {toplevel});路徑都相對根目錄算,請改給根目錄。")
    check = subprocess.run(["git", "-C", str(args.worktree), "rev-parse", "--verify", "--quiet", f"{args.base}^{{commit}}"],
                           capture_output=True, text=True, encoding="utf-8")
    if check.returncode != 0:
        fail(f"--base {args.base} 在 {args.worktree} 裡找不到這個 commit;要給開 worktree 時的 commit。")

    added, modified, deleted = [], [], []
    fields = git(args.worktree, "diff", "--name-status", "--no-renames", "-z", args.base).split("\0")
    for status, path in zip(fields[0::2], fields[1::2]):
        {"A": added, "D": deleted}.get(status[:1], modified).append(path)
    for path in git(args.worktree, "ls-files", "--others", "--exclude-standard", "-z").split("\0"):
        if path and path not in added:
            added.append(path)
    added.sort()
    modified.sort()
    deleted.sort()

    allowed = {normalize_path(p) for p in args.allowed}
    modified_not_allowed = [p for p in modified if p not in allowed]
    files = ([{"path": p, "status": "added", "module": module_of(p, module_paths)} for p in added]
             + [{"path": p, "status": "modified", "module": module_of(p, module_paths)} for p in modified]
             + [{"path": p, "status": "deleted", "module": module_of(p, module_paths)} for p in deleted])
    actual = sorted({f["module"] for f in files}, key=lambda m: (m == "outside", int(m[1:]) if m[1:].isdigit() else 0))
    actual_set, expected_set = {m for m in actual if m != "outside"}, set(expected)

    reasons = []
    if deleted:
        reasons.append(f"刪除了 {len(deleted)} 個既有檔")
    if modified_not_allowed:
        reasons.append(f"修改了 {len(modified_not_allowed)} 個不在 --allowed 的既有檔")
    if len(modified) > args.max_modified:
        reasons.append(f"修改了 {len(modified)} 個既有檔,超過 --max-modified {args.max_modified}")
    passed = not reasons

    result = {
        "worktree": str(args.worktree),
        "base": args.base,
        "added": added,
        "modified": modified,
        "deleted": deleted,
        "files": files,
        "allowed": sorted(allowed),
        "modified_not_allowed": modified_not_allowed,
        "max_modified": args.max_modified,
        "actual_modules": actual,
        "expected_modules": expected,
        "module_mismatch": actual_set != expected_set,
        "unexpected_modules": sorted(actual_set - expected_set),
        "missing_modules": sorted(expected_set - actual_set),
        "passed": passed,
        "reasons": reasons,
    }
    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    print(f"新增 {len(added)}、修改 {len(modified)}、刪除 {len(deleted)};" + ("過" if passed else "不過:" + ";".join(reasons)),
          file=sys.stderr)
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
