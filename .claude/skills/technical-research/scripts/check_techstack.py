# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""檢查專案唯一的一份 specs/truth/techstack.md 的結構是否符合本 skill 的骨架 templates/techstack.template.md,並對照這次 Plan 的 research.md 與 truth-changes.md。

檢查項目:檔頭寫出最後更新的日期與迭代、五節齊全且順序正確、一覽表每一列的層只用七類且一列一個技術、
依賴各類依序齊全(「私有開發」沒有時可省略)且個數和列出的一致、量測護欄有恰好一行判定者與從 P1 起編號遞增的護欄、每一項的出處都帶 plan 前綴且指回那次迭代存在的研究項、
這次 research.md 的每個研究項都有去處(被 techstack.md 引用,或在 research.md「對技術堆疊的變更」列為推翻既有決定或不改變技術堆疊)、
這次動到的每一項都登記在 truth-changes.md(登記為 DELETE 的已經不在 techstack.md)。
結果以 JSON 寫到 stdout;有任何一項不過時 exit code 是 1。
"""

import argparse
import json
import re
import sys
from pathlib import Path

SECTIONS = ["一覽", "依賴", "自寫取代套件", "刻意不用", "量測護欄"]
GUARD = "量測護欄"
GUARD_ITEM = re.compile(r"^- (判定者|P(\d+))[::]\s*\S")
LAYERS = ["前端", "後端", "資料", "領域", "測試", "交付", "部署"]
DEPENDENCY_KINDS = ["後端 runtime", "前端 runtime", "開發", "私有開發", "系統套件"]
OPTIONAL_KINDS = {"私有開發"}  # 加這一類之前寫的 techstack.md 沒有這一行,沒有就當 0 個
OWNER = "technical-research"
TRUTH_FILE = "techstack.md"
WHOLE_FILE = "(整個檔)"
STACK_SECTION = "對技術堆疊的變更"
PLAN_NAME = re.compile(r"^(\d{3})-")
RESEARCH_HEADING = re.compile(r"^## R(\d+)\.")
REFERENCE = re.compile(r"(?<!\d)(\d{3})-R(\d+)")
OWN_REFERENCE = re.compile(r"(?<![\w-])R(\d+)")  # 不帶 plan 前綴的 R<序號>
REFERENCES = r"\d{3}-R\d+(?:、\d{3}-R\d+)*"
DECISION_CELL = re.compile(rf"^{REFERENCES}$")
TRAILING_REFERENCE = re.compile(rf"[((]{REFERENCES}[))]$")
UPDATED = re.compile(r"^\*\*最後更新\*\*[::]\s*\d{4}-\d{2}-\d{2}[((](\d{3}) .+[))]$")
DEPENDENCY_LINE = re.compile(r"^- (後端 runtime|前端 runtime|開發|私有開發|系統套件)[((](?:[^,,))]+[,,])?(\d+) 個[))][::](.*)$")
PACKAGE = re.compile(rf"`([^`]+)`[((]({REFERENCES})[))]")
STACK_ITEM = re.compile(r"^- (新引入|推翻既有決定|不改變技術堆疊)[::](.*)$")
ELEMENT = re.compile(r"^(一覽列|依賴|自寫取代套件|刻意不用|量測護欄)「(.+)」$")
SEPARATOR = re.compile(r"^\|[\s:|-]+\|$")
CELL_SPLIT = re.compile(r"(?<!\\)\|")  # Markdown 表格裡跳脫的 \| 是內容,不是欄分隔

R_HEADER = "檔頭寫出最後更新的日期與迭代"
R_SECTIONS = "五節齊全且順序正確"
R_TABLE = "一覽表的層只用七類且一列一個技術"
R_DEPENDENCY = "依賴各類依序齊全且個數和列出的一致"
R_GUARD = "量測護欄有恰好一行判定者與從 P1 起編號遞增的護欄"
R_REFERENCE_EXISTS = "每一項的出處都帶 plan 前綴且指回存在的研究項"
R_COVERED = "這次的每個研究項都有去處"
R_REGISTERED = "這次動到的每一項都登記在 truth-changes.md"
RULES = [R_HEADER, R_SECTIONS, R_TABLE, R_DEPENDENCY, R_GUARD, R_REFERENCE_EXISTS, R_COVERED, R_REGISTERED]


def read_lines(path: Path, what: str, fix: str) -> list[str]:
    if not path.is_file():
        print(f"錯誤: 找不到 {what} {path};{fix}", file=sys.stderr)
        sys.exit(2)
    try:
        return path.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError:
        print(f"錯誤: {what} {path} 不是 UTF-8 編碼;請轉存成 UTF-8 再執行。", file=sys.stderr)
        sys.exit(2)


def research_items(path: Path) -> set[int]:
    return {int(m.group(1)) for line in path.read_text(encoding="utf-8").splitlines() if (m := RESEARCH_HEADING.match(line))}


def plain(text: str) -> str:
    return text.replace("`", "").strip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--techstack", required=True, type=Path, help="要檢查的 techstack.md 檔案路徑,例如 specs/truth/techstack.md")
    parser.add_argument("--plan", required=True, type=Path, help="這次迭代的 Plan 資料夾(裡面有 research.md 與 truth-changes.md),例如 specs/plans/004-chat-after-start;別次迭代的研究項到它的上一層找")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    plan_dir = args.plan.resolve()
    name = PLAN_NAME.match(plan_dir.name)
    if not name:
        print(f"錯誤: --plan 收到 {args.plan},資料夾名稱 `{plan_dir.name}` 不是三位數編號開頭;請給 specs/plans/<NNN>-<簡稱> 這一層。", file=sys.stderr)
        return 2
    prefix = name.group(1)
    lines = read_lines(args.techstack, "techstack.md", "請給 specs/truth/techstack.md 的路徑;第一次迭代要先建立它。")
    research_path = args.plan / "research.md"
    research_lines = read_lines(research_path, "research.md", "--plan 要給這次迭代的 Plan 資料夾,research.md 寫在裡面。")
    change_lines = read_lines(args.plan / "truth-changes.md", "truth-changes.md", "--plan 要給這次迭代的 Plan 資料夾;truth-changes.md 由 specify 開 Plan 時建立。")
    violations: dict[str, list[dict]] = {rule: [] for rule in RULES}

    def bad(rule: str, number: int, text: str, reason: str) -> None:
        violations[rule].append({"line": number, "text": text, "reason": reason})

    # 各次迭代 research.md 定義的研究項;這次的直接讀,別次的到 Plan 的上一層找
    defined: dict[str, set[int] | None] = {prefix: {int(m.group(1)) for line in research_lines if (m := RESEARCH_HEADING.match(line))}}

    def items_of(plan_prefix: str) -> set[int] | None:
        if plan_prefix not in defined:
            found = sorted(p for p in plan_dir.parent.glob(f"{plan_prefix}-*/research.md"))
            defined[plan_prefix] = research_items(found[0]) if found else None
        return defined[plan_prefix]

    used: set[int] = set()  # 這次的研究項裡,被 techstack.md 引用到的

    def check_references(number: int, text: str, refs: str) -> list[tuple[str, int]]:
        result = []
        for plan_prefix, value in REFERENCE.findall(refs):
            items = items_of(plan_prefix)
            if items is None:
                bad(R_REFERENCE_EXISTS, number, text, f"{plan_prefix}-R{value} 指到的 Plan 找不到:{plan_dir.parent.as_posix()} 底下沒有 {plan_prefix}-*/research.md")
            elif int(value) not in items:
                bad(R_REFERENCE_EXISTS, number, text, f"{plan_prefix}-R{value} 不在編號 {plan_prefix} 的 research.md 裡;它有的是 R1–R{max(items, default=0)}")
            if plan_prefix == prefix:
                used.add(int(value))
            result.append((plan_prefix, int(value)))
        return result

    # 檔頭
    updated = next(((n, m) for n, line in enumerate(lines, start=1) if (m := UPDATED.match(line.strip()))), None)
    if updated is None:
        bad(R_HEADER, 0, "", "找不到 `**最後更新**: <YYYY-MM-DD>(<plan 編號> <功能名稱>)` 這一行;寫在第一個 `##` 標題之前")

    # 依 `## ` 標題切成各節
    sections: dict[str, list[tuple[int, str]]] = {}
    order: list[str] = []
    current = None
    for number, line in enumerate(lines, start=1):
        if line.startswith("## "):
            current = line[3:].strip()
            order.append(current)
            sections[current] = []
        elif current is not None:
            sections[current].append((number, line.strip()))
    if order != SECTIONS:
        hint = f";少了最後一節「{GUARD}」:列一個量測護欄的研究項,使用者確認後補上" if order == SECTIONS[:-1] else ""
        hint = hint or ";「新引入與沿用」描述的是單次迭代,改寫在 research.md 的「對技術堆疊的變更」" if "新引入與沿用" in order else ""
        bad(R_SECTIONS, 0, "", f"`##` 標題要依序是 {'、'.join(SECTIONS)};實際是 {'、'.join(order) or '都沒有'}{hint}")

    # 每一項記成 (元素種類, 名稱, 行號, 原文, 這一項引用的研究項),供登記的核對使用
    elements: list[tuple[str, str, int, str, list[tuple[str, int]]]] = []

    rows = [(n, text) for n, text in sections.get("一覽", []) if text.startswith("|") and not SEPARATOR.match(text)]
    if not rows[1:]:
        bad(R_TABLE, 0, "", "一覽表沒有任何一列技術")
    for n, text in rows[1:]:  # 第一列是表頭
        cells = [cell.strip() for cell in CELL_SPLIT.split(text.strip("|"))]
        if len(cells) != 5:
            bad(R_TABLE, n, text, f"一覽表每一列要有 5 欄(層、技術、版本、用途、決策),這一列有 {len(cells)} 欄")
            continue
        layer, technology, version, _, decision = cells
        if layer not in LAYERS:
            bad(R_TABLE, n, text, f"層只能是 {'、'.join(LAYERS)} 其中之一,實際是 `{layer}`")
        if "、" in technology:
            bad(R_TABLE, n, text, "一列只放一個技術;把「、」分開的技術各拆成一列")
        if not version:
            bad(R_TABLE, n, text, "版本欄不能空;沒定寫「未定」,沒有版本可言寫「不適用」")
        if not DECISION_CELL.match(decision):
            bad(R_REFERENCE_EXISTS, n, text, f"決策欄要寫成 `<plan 編號>-R<序號>`(這次迭代是 `{prefix}-R<序號>`),多個以「、」分隔;實際是 `{decision}`")
        elements.append(("一覽列", plain(technology), n, text, check_references(n, text, decision)))

    found_kinds = []
    for n, text in sections.get("依賴", []):
        if not text.startswith("- "):
            continue
        match = DEPENDENCY_LINE.match(text)
        if not match:
            bad(R_DEPENDENCY, n, text, f"依賴每一行要寫成 `- <類別>(<個數> 個):…`,類別是 {'、'.join(DEPENDENCY_KINDS)}")
            continue
        kind, count, body = match.group(1), int(match.group(2)), match.group(3).strip()
        found_kinds.append(kind)
        listed = PACKAGE.findall(body)
        if count == 0 and not re.fullmatch(rf"無[((]{REFERENCES}[))]", body):
            bad(R_DEPENDENCY, n, text, f"個數是 0 時寫成 `無(<plan 編號>-R<序號>)`,例如 `無({prefix}-R1)`")
        elif count and len(listed) != count:
            bad(R_DEPENDENCY, n, text, f"標的個數是 {count},實際列出 {len(listed)} 個 `套件名`(<plan 編號>-R<序號>)")
        check_references(n, text, body)
        for package, refs in listed:
            elements.append(("依賴", plain(package), n, text, [(p, int(v)) for p, v in REFERENCE.findall(refs)]))
    required = [kind for kind in DEPENDENCY_KINDS if kind not in OPTIONAL_KINDS]
    if found_kinds not in (DEPENDENCY_KINDS, required):
        bad(R_DEPENDENCY, 0, "", f"依賴要依序列出 {'、'.join(DEPENDENCY_KINDS)} 五類(沒有私有開發依賴時「私有開發」可省略);實際是 {'、'.join(found_kinds) or '都沒有'}")

    for section in SECTIONS[2:]:
        for n, text in sections.get(section, []):
            if not text.startswith("- "):
                continue
            trailing = TRAILING_REFERENCE.search(text)
            if not trailing:
                bad(R_REFERENCE_EXISTS, n, text, f"這一項要以 `(<plan 編號>-R<序號>)` 結尾(這次迭代是 `({prefix}-R<序號>)`),指回那次迭代的 research.md")
            elements.append((section, plain(text[2:]), n, text, check_references(n, text, trailing.group(0) if trailing else "")))

    # 量測護欄:恰好一行判定者,護欄從 P1 起編號遞增(刪掉中間的一條時不往前補)
    if GUARD in sections:
        judges, numbers = 0, []
        for n, text in sections[GUARD]:
            if not text.startswith("- "):
                continue
            item = GUARD_ITEM.match(text)
            if not item:
                bad(R_GUARD, n, text, "量測護欄每一項寫成 `- 判定者:…(<出處>)` 或 `- P<序號>:…(<出處>)`")
            elif item.group(1) == "判定者":
                judges += 1
            else:
                numbers.append((n, text, int(item.group(2))))
        if judges != 1:
            bad(R_GUARD, 0, "", f"量測護欄要恰好一行 `- 判定者:…`,實際有 {judges} 行;判定者是 AI 時寫出「使用者尚未複核」")
        if not numbers:
            bad(R_GUARD, 0, "", "量測護欄沒有任何一條 `- P<序號>:…`;至少寫出量測時能啟動什麼、能寫到哪裡")
        for (_, _, before), (n, text, value) in zip(numbers, numbers[1:]):
            if value <= before:
                bad(R_GUARD, n, text, f"P{value} 排在 P{before} 之後;護欄的編號要遞增,新加的接在最大的編號之後")

    # 這次的每個研究項都有去處:被 techstack.md 引用,或在 research.md 的「對技術堆疊的變更」列為推翻既有決定、不改變技術堆疊
    declared: dict[str, set[int]] = {"新引入": set(), "推翻既有決定": set(), "不改變技術堆疊": set()}
    in_stack = False
    for line in research_lines:
        if line.startswith("## "):
            in_stack = line[3:].strip() == STACK_SECTION
        elif in_stack and (item := STACK_ITEM.match(line.strip())):
            declared[item.group(1)] |= {int(value) for value in OWN_REFERENCE.findall(item.group(2))}
    for value in sorted(defined[prefix] or set()):
        if value in declared["不改變技術堆疊"] and value in used:
            bad(R_COVERED, 0, f"R{value}", f"research.md 把 R{value} 列在「不改變技術堆疊」,techstack.md 卻有項目引用 {prefix}-R{value};被引用的研究項列在「新引入」(第一次建立 techstack.md 時,專案原本就在用的技術也算)或「推翻既有決定」,真的沒動到 techstack.md 就拿掉那個引用")
        elif value in declared["新引入"] and value not in used:
            bad(R_COVERED, 0, f"R{value}", f"research.md 把 R{value} 列在「新引入」,techstack.md 卻沒有任何一項引用 {prefix}-R{value};把新引入的技術寫進 techstack.md,出處寫 {prefix}-R{value}")
        elif value not in used and value not in declared["推翻既有決定"] and value not in declared["不改變技術堆疊"]:
            bad(R_COVERED, 0, f"R{value}", f"R{value} 沒有去處:techstack.md 沒有任何一項引用 {prefix}-R{value},research.md 的「{STACK_SECTION}」也沒有把它列在「推翻既有決定」或「不改變技術堆疊」")

    # 這次動到的每一項都登記在 truth-changes.md
    registered: list[tuple[int, str, str, str, str]] = []  # (行號, 原文, 元素種類, 名稱, 動作)
    whole_file = False
    for number, line in enumerate(change_lines, start=1):
        cells = [cell.strip() for cell in CELL_SPLIT.split(line.strip().strip("|"))] if line.strip().startswith("|") else []
        if len(cells) != 5 or cells[0].strip("`") != TRUTH_FILE or cells[3] != OWNER:
            continue
        element, action = cells[1], cells[2]
        if element == WHOLE_FILE:
            whole_file = True
            continue
        match = ELEMENT.match(element)
        if not match:
            bad(R_REGISTERED, number, line.strip(), f"元素「{element}」看不懂;寫成 一覽列「<技術>」、依賴「<套件>」、自寫取代套件「<這一項開頭的文字>」、刻意不用「<這一項開頭的文字>」、量測護欄「判定者」或量測護欄「P<序號>」,第一次建立這個檔時寫 {WHOLE_FILE}")
            continue
        registered.append((number, line.strip(), match.group(1), plain(match.group(2)), action))

    def same(kind: str, name: str, row_kind: str, row_name: str) -> bool:
        if kind != row_kind:
            return False
        if kind == GUARD:
            return re.split(r"[::]", name, maxsplit=1)[0].strip() == row_name
        return name == row_name if kind in ("一覽列", "依賴") else name.startswith(row_name)

    for number, text, row_kind, row_name, action in registered:
        hits = [element for element in elements if same(element[0], element[1], row_kind, row_name)]
        if action == "DELETE" and hits:
            bad(R_REGISTERED, number, text, f"登記為 DELETE,但 techstack.md 第 {hits[0][2]} 行還有這一項;刪掉它,或把動作改成 MODIFY")
        elif action != "DELETE" and not hits:
            bad(R_REGISTERED, number, text, f"登記為 {action},但 techstack.md 的「{'一覽' if row_kind == '一覽列' else row_kind}」找不到 {row_kind}「{row_name}」;名稱照 techstack.md 裡的原樣寫")
        elif action != "DELETE" and not any(p == prefix for hit in hits for p, _ in hit[4]):
            bad(R_REGISTERED, number, text, f"登記為 {action},但 techstack.md 第 {hits[0][2]} 行的出處沒有這次迭代的研究項;加上 `{prefix}-R<序號>`")
    if not whole_file:
        for kind, element_name, n, text, refs in elements:
            if any(p == prefix for p, _ in refs) and not any(action != "DELETE" and same(kind, element_name, row_kind, row_name) for _, _, row_kind, row_name, action in registered):
                bad(R_REGISTERED, n, text, f"這一項的出處有這次迭代的 {prefix}-R<序號>,truth-changes.md 卻沒有登記;補一列 `| `{TRUTH_FILE}` | {kind}「{CELL_SPLIT.split(text.strip('|'))[1].strip() if kind == '一覽列' else element_name if kind == '依賴' else re.split(r'[::]', element_name, maxsplit=1)[0] if kind == GUARD else '<這一項開頭的文字>'}」 | ADD 或 MODIFY | {OWNER} | R<序號> |`")

    touched = bool(used) or bool(registered) or whole_file
    if updated and touched and updated[1].group(1) != prefix:
        bad(R_HEADER, updated[0], lines[updated[0] - 1].strip(), f"這次迭代({prefix})改了 techstack.md,「最後更新」卻還是 {updated[1].group(1)};改成今天的日期與 `{prefix} <功能名稱>`")

    checks = [{"rule": rule, "result": "不過" if violations[rule] else "過", "violations": violations[rule]} for rule in RULES]
    passed = not any(violations.values())
    report = {
        "techstack": args.techstack.as_posix(),
        "plan": args.plan.as_posix(),
        "research": research_path.as_posix(),
        "passed": passed,
        "counts": {
            "technologies": len(rows[1:]),
            "research_items": len(defined[prefix] or set()),
            "referenced_research_items": len(used),
            "registered_changes": len(registered) + int(whole_file),
        },
        "checks": checks,
    }
    print(f"檢查了 {len(rows[1:])} 個技術、這次 {len(defined[prefix] or set())} 個研究項,{sum(len(v) for v in violations.values())} 個不符項", file=sys.stderr)
    json.dump(report, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
