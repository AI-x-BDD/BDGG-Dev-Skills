# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""比對設計文件與 scan_code.py 的掃描結果,列出兩邊不一致的事實;只列事實,不判過或不過。

設計端取自設計文件:
- §4 每個 `### 4.N 模N 名稱` 底下 mermaid classDiagram 的 class(`class X {…}`、`class X`、`<<…>> X`)與 stereotype
  (`<<新增 interface>>` → interface、含 abstract → abstract、含 enumeration/enum → enum,其他 → class;含「刪除」的視為要刪掉的類別),
  所屬模組取標題的 模N;繼承與實作邊認 `A --|> B`、`A ..|> B` 與反向寫法 `B <|-- A`、`B <|.. A`。
  只出現在關係線、整份 §4 都沒有宣告的名稱,歸到它第一次出現的那張圖。
- §5.2 依賴方向檢查:「結果」以「過」開頭、「方向」不是「無」的列給出允許的模組對;`模A -> 模B、模C` 展開成多對,括號裡的說明不算。
- 開頭的 `## 模式對照表` 與 §6 每個 `### 候N` 的 `#### 角色對照表`。

程式端取自 --scan(scan_code.py 的輸出):每個檔的 declarations、imports、reexport_only 與模組間的 edges。
型別宣告指 kind 是 class、interface、abstract、struct、enum 的宣告;具體宣告指 class、struct、object。

輸出 JSON 到 stdout:
- missing_in_code:設計有、程式裡沒有同名型別宣告的類別(name、module、stereotype)。每一項附 similar_declarations:
  名稱去掉底線、不分大小寫後相同的其他宣告(含 function、object,檔:行)。這只是候選:類別可能以函式或物件字面值實作,
  要人用 grep 確認。標成「刪除」的類別不列。
- deleted_still_in_code:設計標成刪除、程式裡還有同名型別宣告的類別。
- wrong_module:程式裡有同名型別宣告,但都不在設計寫的模組裡(列出實際所在)。
- extra_in_code:模組路徑底下的程式有、設計沒有的型別宣告(name、kind、file、line、module);outside 的另列 outside_declarations。
- single_implementation:只判模式的抽象角色(patterns 的 abstract_roles):程式裡與抽象角色同名的型別宣告,
  bases 含它的具體宣告剛好 1 個的;0 個的列 zero_implementation。不是任何模式角色的 interface / abstract
  (例如當資料型別用的 TypeScript interface)一律不判、不列。每一項附 candidates(它是哪幾個 候N 的抽象角色)。
  只算直接繼承或實作;另附 sub_abstractions(bases 含它的 interface/abstract),經過中間抽象層的實作要人自己往下看。
- dependency_violations:兩端都是模組、卻不在 §5.2 允許清單裡的 edge(from、to、file、line、target);
  牽涉 outside 的 edge 另列 outside_edges,不算違反。allowed_dependencies 列出讀到的允許清單。
- cycles:模組圖(不含 outside)裡大小超過 1 的強連通分量。
- imports_to_shells:import 解析到 reexport_only 檔(委派殼)的 import(file、line、raw、target)。
- patterns:模式對照表每一列:candidate(第一欄括號裡的第一個 候N)、pattern、role_classes(§6 該候角色對照表「對應類別.操作」欄裡出現在 §4 的類別;
  括號(全形、半形)與反引號裡的內容不算,免得 `handle(event : Event)` 的參數型別被當成角色)、
  abstract_roles(其中 stereotype 是 interface 或 abstract 的)、design_concrete(§4 有 --|> 或 ..|> 邊指向抽象角色的類別)、
  code_implementations(程式裡 bases 含任一抽象角色名的具體宣告,檔:行)、implementation_count;
  沒有抽象角色時 implementation_count 為 null 並附 note「無抽象角色」。
- summary:各清單的數量。
exit code:正常 0(不論有沒有差異);參數或檔案錯誤 2。
"""

import argparse
import json
import re
import sys
from pathlib import Path

TYPE_KINDS = {"class", "interface", "abstract", "struct", "enum"}
CONCRETE_KINDS = {"class", "struct", "object"}
ABSTRACT_KINDS = {"interface", "abstract"}
SIMILAR_NOTE = "similar_declarations 只是候選:類別可能以函式或物件字面值實作,也可能只是名字像;要人用 grep 確認。"

IDENT = r"[A-Za-z_]\w*"
CLASS_OPEN = re.compile(rf"^\s*class\s+({IDENT})(?:~[^~]*~)?\s*(?:<<([^<>]*)>>)?\s*(\{{)?\s*(?:\}})?\s*$")
STANDALONE_STEREOTYPE = re.compile(rf"^\s*<<([^<>]*)>>\s+({IDENT})\s*;?\s*$")
STEREOTYPE_LINE = re.compile(r"^\s*<<([^<>]*)>>\s*$")
RELATION = re.compile(
    rf"^\s*({IDENT})(?:~[^~]*~)?\s*(?:\"[^\"]*\"\s*)?"
    r"(<\|--|<\|\.\.|--\|>|\.\.\|>|\*--|--\*|o--|--o|-->|<--|\.\.>|<\.\.|--|\.\.)"
    rf"\s*(?:\"[^\"]*\"\s*)?({IDENT})(?:~[^~]*~)?\s*(?::.*)?$"
)
MODULE_ID = re.compile(r"模\d+")
CANDIDATE_ID = re.compile(r"候\d+")
PAREN = re.compile(r"[((]([^()()]*)[))]")


def fail(message: str) -> None:
    print(f"錯誤: {message}", file=sys.stderr)
    sys.exit(2)


# ---------------------------------------------------------------- Markdown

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


def tables(numbered: list[tuple[int, str]]) -> list[tuple[list[str], list[tuple[int, list[str]]]]]:
    result, i = [], 0
    while i < len(numbered):
        line = numbered[i][1]
        nxt = numbered[i + 1][1] if i + 1 < len(numbered) else ""
        if line.strip().startswith("|") and nxt.strip().startswith("|") and all(set(c) <= set("-: ") and c for c in cells(nxt)):
            header, rows = cells(line), []
            i += 2
            while i < len(numbered) and numbered[i][1].strip().startswith("|"):
                rows.append((numbered[i][0], cells(numbered[i][1])))
                i += 1
            result.append((header, rows))
            continue
        i += 1
    return result


def find_table(numbered, keyword: str):
    for header, rows in tables(numbered or []):
        if any(keyword in h for h in header):
            return header, rows
    return None, []


def column(header: list[str], keyword: str, fallback: int) -> int:
    return next((i for i, h in enumerate(header) if keyword in h), fallback)


def cell(row: list[str], index: int) -> str:
    return row[index] if index < len(row) else ""


# ---------------------------------------------------------------- 設計端

def stereotype_kind(stereotype: str | None) -> str:
    text = (stereotype or "").lower()
    if "interface" in text:
        return "interface"
    if "abstract" in text:
        return "abstract"
    if "enum" in text:
        return "enum"
    return "class"


def read_class_diagrams(lines: list[str]) -> tuple[dict[str, dict], list[tuple[str, str]]]:
    """回傳 (類別名 → {module, stereotype, kind, deleted, line}, [(子類別, 父類別)])。"""
    classes: dict[str, dict] = {}
    referenced: dict[str, dict] = {}
    inherits: list[tuple[str, str]] = []
    in_section4, module, heading_line = False, None, 0
    fenced, mermaid, current = False, False, None
    for number, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            if not fenced:
                fenced, mermaid = True, stripped[3:].strip().startswith("mermaid")
            else:
                fenced, mermaid, current = False, False, None
            continue
        if not fenced:
            h2 = re.match(r"^##\s+(.*)$", line)
            if h2 and not line.startswith("###"):
                in_section4 = h2.group(1).startswith("4.")
                module = None
                continue
            h3 = re.match(r"^###\s+(.*)$", line)
            if h3 and in_section4 and not line.startswith("####"):
                found = MODULE_ID.search(h3.group(1))
                module, heading_line = (found.group(0) if found else None), number
            continue
        if not (in_section4 and mermaid) or stripped in ("classDiagram", ""):
            continue

        def declare(name: str, stereotype: str | None) -> None:
            if name not in classes:
                classes[name] = {"module": module, "stereotype": None, "line": number}
            if stereotype is not None and classes[name]["stereotype"] is None:
                classes[name]["stereotype"] = stereotype.strip()

        if current is not None:
            if stripped.startswith("}"):
                current = None
                continue
            m = STEREOTYPE_LINE.match(line)
            if m:
                declare(current, m.group(1))
            continue
        m = CLASS_OPEN.match(line)
        if m:
            declare(m.group(1), m.group(2))
            if m.group(3) and not stripped.endswith("}"):
                current = m.group(1)
            continue
        m = STANDALONE_STEREOTYPE.match(line)
        if m:
            declare(m.group(2), m.group(1))
            continue
        m = RELATION.match(line)
        if m:
            left, arrow, right = m.group(1), m.group(2), m.group(3)
            for name in (left, right):
                referenced.setdefault(name, {"module": module, "stereotype": None, "line": number})
            if arrow in ("--|>", "..|>"):
                inherits.append((left, right))
            elif arrow in ("<|--", "<|.."):
                inherits.append((right, left))
    for name, info in referenced.items():
        classes.setdefault(name, info)
    for info in classes.values():
        info["kind"] = stereotype_kind(info["stereotype"])
        info["deleted"] = "刪除" in (info["stereotype"] or "")
    return classes, inherits


def read_allowed(numbered: list[tuple[int, str]]) -> list[tuple[str, str]]:
    body = section(numbered, re.compile(r"^### 5\.2(\s|$)"), 3)
    if body is None:
        fail("設計文件裡找不到 `### 5.2 依賴方向檢查`;格式以 design-plan 的 templates/design.md 為準。")
    header, rows = find_table(body, "依賴")
    if header is None:
        fail("§5.2 裡找不到表頭含「依賴」的表。")
    dep_col, dir_col, result_col = column(header, "依賴", 0), column(header, "方向", 1), column(header, "結果", 2)
    allowed: list[tuple[str, str]] = []
    for _, row in rows:
        if not cell(row, result_col).startswith("過") or cell(row, dir_col).strip() == "無":
            continue
        dependency = PAREN.sub("", cell(row, dep_col))
        m = re.match(r"^\s*(模\d+)\s*(?:->|→|—>|=>)\s*(.+)$", dependency)
        if not m:
            continue
        for target in MODULE_ID.findall(m.group(2)):
            if (m.group(1), target) not in allowed:
                allowed.append((m.group(1), target))
    return allowed


def read_patterns(numbered: list[tuple[int, str]]) -> list[dict]:
    body = section(numbered, re.compile(r"^## 模式對照表\s*$"), 2)
    header, rows = find_table(body, "用了什麼模式")
    if header is None:
        fail("設計文件裡找不到 `## 模式對照表` 與表頭含「用了什麼模式」的表。")
    patterns = []
    for number, row in rows:
        first = cell(row, 0)
        paren = PAREN.search(first)
        found = CANDIDATE_ID.search(paren.group(1)) if paren else None
        patterns.append({"row": first, "line": number, "pattern": PAREN.sub("", first).strip(),
                         "candidate": found.group(0) if found else None})
    return patterns


def strip_asides(text: str) -> str:
    """去掉反引號與括號(全形、半形,含巢狀)裡的內容;參數型別與補充說明不算角色。"""
    text = re.sub(r"`[^`]*`", " ", text)
    previous = None
    while previous != text:
        previous = text
        text = re.sub(r"[((][^()()]*[))]", " ", text)
    return text


def role_table_classes(numbered: list[tuple[int, str]], candidate: str, classes: dict[str, dict]) -> list[str] | None:
    record = section(numbered, re.compile(rf"^### {candidate}(\s|$)"), 3)
    if record is None:
        return None
    roles = section(record, re.compile(r"^#### 角色對照表"), 4) or []
    header, rows = find_table(roles, "對應類別")
    if header is None:
        return []
    col = column(header, "對應類別", 2)
    names: list[str] = []
    for _, row in rows:
        for token in re.findall(IDENT, strip_asides(cell(row, col))):
            if token in classes and token not in names:
                names.append(token)
    return names


# ---------------------------------------------------------------- 程式端

def normalized(name: str) -> str:
    return name.replace("_", "").lower()


def declarations(scan: dict) -> list[dict]:
    out = []
    for path, info in scan["files"].items():
        for d in info.get("declarations", []):
            out.append({"name": d["name"], "kind": d["kind"], "file": path, "line": d["line"],
                        "module": info.get("module"), "bases": d.get("bases", [])})
    return out


def brief(d: dict, **extra) -> dict:
    return {"name": d["name"], "kind": d["kind"], "file": d["file"], "line": d["line"], "module": d["module"], **extra}


def strongly_connected(nodes: list[str], graph: dict[str, set[str]]) -> list[list[str]]:
    index_of, low, stack, on_stack, result, counter = {}, {}, [], set(), [], [0]

    def visit(v: str) -> None:
        index_of[v] = low[v] = counter[0]
        counter[0] += 1
        stack.append(v)
        on_stack.add(v)
        for w in sorted(graph.get(v, ())):
            if w not in index_of:
                visit(w)
                low[v] = min(low[v], low[w])
            elif w in on_stack:
                low[v] = min(low[v], index_of[w])
        if low[v] == index_of[v]:
            component = []
            while True:
                w = stack.pop()
                on_stack.discard(w)
                component.append(w)
                if w == v:
                    break
            result.append(sorted(component, key=lambda x: int(x[1:]) if x[1:].isdigit() else 0))

    for v in nodes:
        if v not in index_of:
            visit(v)
    return [c for c in result if len(c) > 1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--design", required=True, type=Path, help="設計文件的路徑(specs/truth/design/<端點>.md)")
    parser.add_argument("--scan", required=True, type=Path, help="scan_code.py 的輸出檔(JSON)")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    for path, what in ((args.design, "--design 設計文件"), (args.scan, "--scan 掃描結果")):
        if not path.is_file():
            fail(f"找不到{what} {path}。")
    try:
        lines = args.design.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError as exc:
        fail(f"設計文件 {args.design} 不是 UTF-8 文字檔({exc})。")
    try:
        scan = json.loads(args.scan.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        fail(f"--scan {args.scan} 不是合法的 JSON({exc});要給 scan_code.py 寫到 stdout 的那份輸出。")
    if not isinstance(scan, dict) or not isinstance(scan.get("files"), dict) or not isinstance(scan.get("edges"), list):
        fail(f"--scan {args.scan} 沒有 files 與 edges;要給 scan_code.py 的輸出。")

    numbered = prose_lines(lines)
    if section(numbered, re.compile(r"^## 4\.(\s|$)"), 2) is None:
        fail(f"設計文件 {args.design} 裡找不到 `## 4. 類別圖`。")
    classes, inherits = read_class_diagrams(lines)
    allowed = read_allowed(numbered)
    pattern_rows = read_patterns(numbered)

    decls = declarations(scan)
    type_decls = [d for d in decls if d["kind"] in TYPE_KINDS]
    by_name: dict[str, list[dict]] = {}
    for d in type_decls:
        by_name.setdefault(d["name"], []).append(d)

    missing, deleted_present, wrong_module = [], [], []
    for name, info in classes.items():
        found = by_name.get(name, [])
        if info["deleted"]:
            if found:
                deleted_present.append({"name": name, "module": info["module"], "found": [brief(d) for d in found]})
            continue
        if not found:
            similar = [brief(d) for d in decls if normalized(d["name"]) == normalized(name) and not (d["name"] == name and d["kind"] in TYPE_KINDS)]
            missing.append({"name": name, "module": info["module"], "stereotype": info["stereotype"], "similar_declarations": similar})
        elif info["module"] and all(d["module"] != info["module"] for d in found):
            wrong_module.append({"name": name, "design_module": info["module"], "found": [brief(d) for d in found]})

    extra = [brief(d) for d in type_decls if d["name"] not in classes and d["module"] != "outside"]
    outside_decls = [brief(d) for d in type_decls if d["name"] not in classes and d["module"] == "outside"]

    allowed_set = set(allowed)
    violations, outside_edges = [], []
    graph: dict[str, set[str]] = {}
    for e in scan["edges"]:
        edge = {k: e.get(k) for k in ("from", "to", "file", "line", "target")}
        if "outside" in (e["from"], e["to"]):
            outside_edges.append(edge)
            continue
        graph.setdefault(e["from"], set()).add(e["to"])
        if (e["from"], e["to"]) not in allowed_set:
            violations.append(edge)
    nodes = sorted(set(graph) | {t for ts in graph.values() for t in ts})
    cycles = strongly_connected(nodes, graph)

    shells = []
    for path, info in scan["files"].items():
        for item in info.get("imports", []):
            target = item.get("resolved")
            if target and scan["files"].get(target, {}).get("reexport_only"):
                shells.append({"file": path, "line": item["line"], "raw": item["raw"], "target": target})

    patterns = []
    for row in pattern_rows:
        entry = {"candidate": row["candidate"], "pattern": row["pattern"], "row": row["row"]}
        if row["candidate"] is None:
            entry.update(role_classes=[], abstract_roles=[], design_concrete=[], code_implementations=[],
                         implementation_count=None, note="模式對照表第一欄的括號裡找不到 候N")
            patterns.append(entry)
            continue
        role_classes = role_table_classes(numbered, row["candidate"], classes)
        if role_classes is None:
            entry.update(role_classes=[], abstract_roles=[], design_concrete=[], code_implementations=[],
                         implementation_count=None, note=f"§6 找不到 ### {row['candidate']}")
            patterns.append(entry)
            continue
        abstract_roles = [n for n in role_classes if classes[n]["kind"] in ABSTRACT_KINDS]
        design_concrete = sorted({child for child, parent in inherits if parent in abstract_roles})
        code_impls = [brief(d, base=next(b for b in d["bases"] if b in abstract_roles))
                      for d in decls if d["kind"] in CONCRETE_KINDS and any(b in abstract_roles for b in d["bases"])]
        entry.update(role_classes=role_classes, abstract_roles=abstract_roles, design_concrete=design_concrete,
                     code_implementations=code_impls,
                     implementation_count=len(code_impls) if abstract_roles else None)
        if not abstract_roles:
            entry["note"] = "無抽象角色"
        patterns.append(entry)

    # 只判模式的抽象角色:不是任何模式角色的 interface / abstract(例如當資料型別用的介面)不判、不列
    role_candidates: dict[str, list[str]] = {}
    for entry in patterns:
        for name in entry["abstract_roles"]:
            role_candidates.setdefault(name, [])
            if entry["candidate"] not in role_candidates[name]:
                role_candidates[name].append(entry["candidate"])
    single, zero = [], []
    for d in type_decls:
        if d["name"] not in role_candidates:
            continue
        impls = [brief(c) for c in decls if c["kind"] in CONCRETE_KINDS and d["name"] in c["bases"]]
        subs = [brief(c) for c in decls if c["kind"] in ABSTRACT_KINDS and d["name"] in c["bases"]]
        item = brief(d, candidates=role_candidates[d["name"]], implementations=impls, sub_abstractions=subs)
        if len(impls) == 1:
            single.append(item)
        elif not impls:
            zero.append(item)

    result = {
        "design": str(args.design),
        "scan": str(args.scan),
        "note": SIMILAR_NOTE,
        "design_classes": {n: {k: v for k, v in info.items() if k != "line"} for n, info in classes.items()},
        "missing_in_code": missing,
        "deleted_still_in_code": deleted_present,
        "wrong_module": wrong_module,
        "extra_in_code": extra,
        "outside_declarations": outside_decls,
        "single_implementation": single,
        "zero_implementation": zero,
        "allowed_dependencies": [f"{a} -> {b}" for a, b in allowed],
        "dependency_violations": violations,
        "outside_edges": outside_edges,
        "cycles": cycles,
        "imports_to_shells": shells,
        "patterns": patterns,
    }
    result["summary"] = {k: len(result[k]) for k in (
        "missing_in_code", "deleted_still_in_code", "wrong_module", "extra_in_code", "outside_declarations",
        "single_implementation", "zero_implementation", "dependency_violations", "outside_edges", "cycles",
        "imports_to_shells", "patterns")}
    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    print("比對完成:" + "、".join(f"{k} {v}" for k, v in result["summary"].items()), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
