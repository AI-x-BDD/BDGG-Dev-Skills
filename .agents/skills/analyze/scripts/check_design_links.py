# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""核對這次 Plan 改到的設計文件(specs/truth/design/<端點>.md)和 tasks.md 的 📎、truth-changes.md 的登記對得上。

設計文件從 truth-changes.md 裡 Truth 檔以 `design/` 開頭的列找出;清單沒有這種列時兩項都是「過」,什麼都不讀。

檢查項目(每項一個 rule,結果「過」或「不過」,violations 帶行號與原因):
1. 這次登記的流程與模組有 📎 引用:清單裡元素是「流程 流N」「模組 模N」、動作是 ADD 或 MODIFY 的列
   (整份新寫的設計文件登記 `(整個檔)` ADD 時,當成它的每個流程與模組都是 ADD),
   tasks.md 至少有一個 📎 寫 `specs/truth/design/<檔>` § 流程 流N(或 模組 模N)。
   前幾個 Plan 留下、這次沒登記的流程與模組不查;📎 指到的編號在設計文件裡存不存在由 tasks 的 check_tasks.py 查,這裡不重做。
2. 設計文件的增刪改都逐項登記:拿 spec.md 檔頭 `**分支起點**` 那一版的設計文件(git show)和現在的比,
   流程(流N)、模組(模N)、模式(候N)、類別(classDiagram 的 `class X`,標 `<<刪除>>` 的不算存在)
   現在有、起點沒有的要有那個元素的 ADD 列;起點有、現在沒有的要有 DELETE 列;
   流程、模組、模式兩邊都有但內容變了的要有 MODIFY 或 ADD 列。比的內容:
   流程是 §1.1 那一列加 §1.2 的 `#### 流N` 段落;模組是 §5.1 那一列;模式是模式對照表那一列的前三欄加 §6 的 `### 候N` 段落
   (不比後兩欄,實作前的「待驗收」與架構驗收回寫的值不算修改)。類別是 classDiagram 裡該類別的成員(大括號內或 `X : 成員` 寫的行,排序後比),
   `<<既有>>`、`<<修改>>`、`<<新增>>` 這類標記不比,所以只改標記不算修改;成員變了要有 `類別 X` 的 MODIFY 或 ADD 列。
   起點沒有這份設計文件(整份新寫)時,只要有一列 `(整個檔)` ADD 就過。登記了卻沒改的列不查,依據要不要 CH 也不查。
分支起點的取法和 check_truth_changes.py 的 BASE 相同(spec.md 裡 `**分支起點**:`<commit>`` 那一行),正則逐字一樣。
結果以 JSON 寫到 stdout(plan、designs、passed、checks);有任何一項不過時 exit code 是 1,全過是 0,參數、檔案或 git 錯誤是 2。
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

# 和 check_truth_changes.py 的 BASE 逐字相同;ci/test_check_design_links.py 會比對兩邊
BASE = re.compile(r"^\*\*分支起點\*\*:`([0-9a-f]{7,40})`\s*$")
TRUTH = "specs/truth"
DESIGN_PREFIX = "design/"
WHOLE_FILE = "(整個檔)"
ELEMENT = re.compile(r"^(流程|模組|模式|類別)\s+(\S+)$")
CITATION = re.compile(r"`(specs/truth/design/[^`]+)`\s*§\s*([^;;]+)")
CLASS = re.compile(r"^\s*class\s+([A-Za-z_]\w*)")
MEMBER = re.compile(r"^\s*([A-Za-z_]\w*)\s*:\s*(\S.*)$")
KINDS = {"流": "流程", "模": "模組", "候": "模式"}

R_CITED = "這次登記的流程與模組有 📎 引用"
R_REGISTERED = "設計文件的增刪改都逐項登記"


def fail(message: str) -> None:
    print(f"錯誤: {message}", file=sys.stderr)
    sys.exit(2)


def read_text(path: Path, what: str) -> str:
    if not path.is_file():
        fail(f"找不到{what} {path};--plan 要給 Plan 資料夾(裡面有 spec.md、tasks.md 與 truth-changes.md),--repo 要給專案根目錄。")
    return path.read_text(encoding="utf-8")


def cells(line: str) -> list[str]:
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def change_rows(text: str) -> list[dict]:
    """truth-changes.md 裡 Truth 檔以 design/ 開頭的每一列。"""
    rows = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.startswith("|"):
            continue
        row = cells(line)
        if len(row) < 3:
            continue
        path = row[0].strip("`")
        if path.startswith(DESIGN_PREFIX):
            rows.append({"line": number, "path": path, "element": row[1], "action": row[2]})
    return rows


def sections(text: str) -> dict[str, str]:
    """設計文件裡每個 流N、模N、候N 用來比對的內容,以及 `_classes`(現存類別,以換行分隔)。"""
    lines = text.splitlines()
    found: dict[str, list[str]] = {}

    def add(key: str, part: str) -> None:
        found.setdefault(key, []).append(part)

    h2 = ""
    for line in lines:
        if line.startswith("## "):
            h2 = line
        if not line.startswith("|"):
            continue
        row = cells(line)
        if h2.startswith("## 模式對照表"):
            mark = re.search(r"\((候\d+)\)", row[0]) if row else None
            if mark:
                add(mark.group(1), " | ".join(row[:3]))
        elif h2.startswith("## 1.") and row and re.fullmatch(r"流\d+", row[0]):
            add(row[0], line.strip())
        elif h2.startswith("## 5.") and row and re.fullmatch(r"模\d+", row[0]):
            add(row[0], line.strip())

    def block(start: int, stop) -> str:
        end = start + 1
        while end < len(lines) and not stop(lines[end]):
            end += 1
        return "\n".join(lines[start:end]).strip()

    for index, line in enumerate(lines):
        flow = re.match(r"^#### (流\d+)[::]", line)
        if flow:
            add(flow.group(1), block(index, lambda l: re.match(r"^#{1,4} ", l) is not None))
        pattern = re.match(r"^### (候\d+)(?!\d)", line)
        if pattern:
            add(pattern.group(1), block(index, lambda l: re.match(r"^#{1,3} ", l) is not None))

    classes: dict[str, list[str]] = {}
    in_diagram = False
    current = None
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("```"):
            in_diagram = False  # 開頭或結尾的圍欄;classDiagram 那一行才算進入類別圖
            current = None
            continue
        if stripped == "classDiagram":
            in_diagram = True
            continue
        if not in_diagram:
            continue
        declared = CLASS.match(line)
        if declared:
            current = declared.group(1)
            classes[current] = []
            if "<<刪除>>" in line:
                del classes[current]
                current = None
        elif current and stripped == "<<刪除>>":
            del classes[current]
            current = None
        elif stripped == "}":
            current = None
        elif current and stripped and not stripped.startswith("<<"):
            classes[current].append(stripped)  # 成員;<<既有>>、<<新增>> 這類標記不算內容
        else:
            member = MEMBER.match(line)
            if member and member.group(1) in classes:
                classes[member.group(1)].append(member.group(2).strip())  # `X : +reset()` 寫在大括號外的成員
    result = {key: "\n".join(parts) for key, parts in found.items()}
    result["_classes"] = {name: "\n".join(sorted(members)) for name, members in classes.items()}
    return result


def elements(snapshot: dict) -> dict[str, str]:
    """元素名稱(照清單的寫法)→ 比對內容;類別的內容是它的成員(排序後,不含 <<...>> 標記)。"""
    result: dict[str, str] = {}
    for key, body in snapshot.items():
        if key == "_classes":
            continue
        result[f"{KINDS[key[0]]} {key}"] = body
    for name, body in snapshot["_classes"].items():
        result[f"類別 {name}"] = body
    return result


def git_show(repo: Path, base: str, path: str) -> str | None:
    run = subprocess.run(
        ["git", "-C", str(repo), "-c", "core.quotepath=false", "show", f"{base}:{path}"],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if run.returncode == 0:
        return run.stdout
    probe = subprocess.run(["git", "-C", str(repo), "cat-file", "-e", f"{base}^{{commit}}"], capture_output=True)
    if probe.returncode != 0:
        fail(f"分支起點 {base} 在 {repo} 找不到;確認 --repo 是專案根目錄、spec.md 的 **分支起點** 是這個 repo 的 commit。")
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--plan", required=True, type=Path, help="Plan 資料夾,裡面有 spec.md、tasks.md、truth-changes.md,例如 specs/plans/005-rematch-same-room")
    parser.add_argument("--repo", required=True, type=Path, help="專案根目錄(git repo 的根,底下有 specs/truth)")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    rows = change_rows(read_text(args.plan / "truth-changes.md", "Truth 變更清單"))
    designs = sorted({row["path"] for row in rows})
    cited_violations: list[dict] = []
    registered_violations: list[dict] = []

    if designs:
        spec_lines = read_text(args.plan / "spec.md", "spec.md").splitlines()
        base = next((m.group(1) for line in spec_lines if (m := BASE.match(line.strip()))), None)
        if base is None:
            fail(f"{args.plan / 'spec.md'} 沒有 `**分支起點**:`<commit>`` 這一行;它由 /specify 開分支時寫入,補上後重跑。")
        tasks = read_text(args.plan / "tasks.md", "tasks.md")
        cited: dict[str, set[str]] = {}
        for line in tasks.splitlines():
            if "📎" not in line:
                continue
            for name, items in CITATION.findall(line):
                cited.setdefault(name, set()).update(part.strip() for part in re.split(r"[、,,]", items) if part.strip())

        for design in designs:
            design_rows = [row for row in rows if row["path"] == design]
            full = f"{TRUTH}/{design}"
            current_path = args.repo / full
            if not current_path.is_file():
                continue  # 整份刪掉的設計文件:有沒有登記由 check_truth_changes.py 管
            now = elements(sections(current_path.read_text(encoding="utf-8")))
            before_text = git_show(args.repo, base, full)
            whole_add = any(row["element"] == WHOLE_FILE and row["action"] == "ADD" for row in design_rows)

            # 1. 這次登記 ADD、MODIFY 的流程與模組有 📎 引用
            targets: dict[str, int] = {}
            for row in design_rows:
                found = ELEMENT.match(row["element"])
                if found and found.group(1) in ("流程", "模組") and row["action"] in ("ADD", "MODIFY") and row["element"] in now:
                    targets.setdefault(row["element"], row["line"])
            if whole_add:
                for name in now:
                    if name.split()[0] in ("流程", "模組"):
                        targets.setdefault(name, next(row["line"] for row in design_rows if row["element"] == WHOLE_FILE))
            for name, line in sorted(targets.items(), key=lambda item: item[1]):
                if name not in cited.get(full, set()):
                    cited_violations.append(
                        {"line": line, "text": f"{design} § {name}", "reason": f"清單第 {line} 行這次登記了 {name},tasks.md 沒有任何 📎 寫 `{full}` § {name};回 /tasks 替走到它的 phase 補上"}
                    )

            # 2. 增刪改都逐項登記
            if before_text is None:
                if not whole_add:
                    registered_violations.append({"line": 0, "text": design, "reason": f"分支起點 {base} 沒有 `{full}`,這次是整份新寫,清單要有一列 `{WHOLE_FILE}` ADD;回 /design-plan 登記"})
                continue
            before = elements(sections(before_text))
            registered: dict[str, set[str]] = {}
            for row in design_rows:
                registered.setdefault(row["element"], set()).add(row["action"])
            expected = []
            for name in sorted(set(now) - set(before)):
                expected.append((name, {"ADD"}, "現在有、分支起點沒有"))
            for name in sorted(set(before) - set(now)):
                expected.append((name, {"DELETE"}, "分支起點有、現在沒有"))
            for name in sorted(set(now) & set(before)):
                if now[name] != before[name]:
                    expected.append((name, {"MODIFY", "ADD"}, "兩邊都有但內容變了"))
            for name, actions, why in expected:
                if not registered.get(name, set()) & actions:
                    registered_violations.append(
                        {"line": 0, "text": f"{design} § {name}", "reason": f"{name} {why},清單沒有它的 {' 或 '.join(sorted(actions))} 列;回 /design-plan 登記"}
                    )

    checks = [
        {"rule": R_CITED, "result": "不過" if cited_violations else "過", "violations": cited_violations},
        {"rule": R_REGISTERED, "result": "不過" if registered_violations else "過", "violations": registered_violations},
    ]
    passed = not cited_violations and not registered_violations
    json.dump({"plan": args.plan.as_posix(), "designs": designs, "passed": passed, "checks": checks}, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
