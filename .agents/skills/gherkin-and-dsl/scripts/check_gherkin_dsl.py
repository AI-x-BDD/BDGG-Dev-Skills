# /// script
# requires-python = ">=3.10"
# dependencies = ["gherkin-official>=43.0.0,<44"]
# ///
"""以官方 Gherkin parser 展開 Feature File,再以 dsl.md 的句型逐步比對,列出可以機械判定的問題。

每個 --features 資料夾要同時有 *.feature 與 dsl.md(給上層資料夾時,改用它底下每一個同時有這兩種檔的子資料夾);句型的 regex 直接由 dsl.md 的「句型」欄編譯,
步驟取自官方 parser 編譯出的 pickle(Background 已展開、Scenario Outline 已代入)。

檢查項目(標準編號與嚴重度):
  解析  必修  Feature File 能被官方 parser 解析並編譯成 pickle
  D1    必修  每一步剛好對到 dsl.md 的一個句型;dsl.md 沒有句型沒被用到
  D2    必修  Data Table 的有無、欄名、必填欄與 dsl 一致;列舉參數的值在列舉值表內;
              「Gherkin 參數」欄有內容(不是「無」)卻解析不出任何 `• `名稱`:說明` 項時也報,否則它的列舉值與型別都不會被檢查;
              步驟與 Data Table 裡的〔…〕、〈…〉只能是約定的空白記號(〔空〕〔半形空白〕〔全形空白〕〔Tab〕),
              用到的每個記號,dsl.md 的「共用定義」都要寫到
  D3    必修  dsl.md「用到它的案例」欄與實際用到這個句型的案例 ID 一致
  D4    必修  測試計畫裡的每一個案例 ID 都出現在某個 Example 的 tag(有給 --plan 時)
  B3    必修  句型裡沒加引號的參數只能是整數或整句參數;Data Table 與 Examples 表的格子不含約定的引號
  B7    建議  同一個句型只用在一類步驟(Given/When/Then),而且和它在 dsl.md 所在的段落一致
  A7    建議  每一個 Example 都有案例 ID 的 tag
  B6    建議  Then 步驟的文字完整包含緊鄰在它前面的那個 When 步驟的文字(重抄了 When 的原句);Then 指向更早的 When 時不報
  C3    建議  同名的參數或 Data Table 欄,在這次給的 dsl.md 之間(或同一份的不同句型之間)型別不同:整數、列舉(X)、字串,或同為列舉但 X 不同

輸出:預設每項一行 `<嚴重度> <標準> <檔案>:<行號> <訊息>` 寫到 stdout,摘要寫到 stderr;
加 --json 時 stdout 改為一份 JSON(findings、parse_failed、summary)。
exit code:有必修問題 1;只有建議 0;參數或讀檔錯誤 2。

案例 ID 的 tag 可以帶三位數的 plan 前綴(`@004-US1-BE-01`,specs/truth/features 底下的寫法),也可以不帶(`@US1-BE-01`);
取出的 ID 連同前綴一起和 dsl.md「用到它的案例」欄比對,所以那一欄也要寫 `004-US1-BE-01`。
給 --plan 時,測試計畫裡的案例 ID 不帶前綴,tag 上是 `@<前綴>-<案例 ID>` 也算標到;前綴取自 --plan-prefix,
沒給時取測試計畫所在資料夾名稱開頭的三位數(`specs/plans/004-…/testplan.md` → 004)。不在測試計畫裡的 tag 仍照約定的 case_tag 認(別次迭代的案例)。

約定 JSON(--conventions)可覆寫的鍵與預設值見 DEFAULTS;只需寫出要改的鍵。
"""

import argparse
import json
import re
import sys
from pathlib import Path

from gherkin.parser import Parser
from gherkin.pickles.compiler import Compiler

DEFAULTS = {
    "string_quote": '"',                    # 句子裡字串參數的引號
    "table_forbidden": ['"', "「", "」"],   # Data Table 格子裡不准出現的字元
    "blank_markers": ["〔空〕", "〔半形空白〕", "〔全形空白〕", "〔Tab〕"],  # 空值與空白字元的記號(dsl-refine 展開-規範的約定)
    "marker_token": r"[〔〈][^〔〕〈〉]*[〕〉]",  # 步驟與格子裡長得像記號的片段(〔…〕或〈…〉);不在 blank_markers 裡就報 D2
    "shared_section": "## 共用定義",         # 用到記號時,dsl.md 要在這一節寫到它
    "sections": {"Given": "## Given 句型", "When": "## When 句型", "Then": "## Then 句型", "enum": "## 列舉值"},
    "columns": {"pattern": "句型", "params": "Gherkin 參數", "table": "Data Table", "cases": "用到它的案例"},
    "no_table": "不支援",                    # Data Table 欄寫這個字表示不支援
    "no_params": "無",                       # Gherkin 參數欄寫這個字表示這個句型沒有參數
    "int_type": "整數",                      # 參數說明以這個字開頭的視為整數參數
    "enum_marker": "列舉",                   # 參數說明寫「列舉(X)」表示取值於列舉 X
    "sentence_hint": "步驟的原文",           # 參數說明含這段字時,視為可以不加引號的整句參數
    "case_tag": r"^@((?:\d{3}-)?US\d+-[A-Z]+-\d+)$",  # 認案例 ID tag 的 regex(第 1 群組是 ID,含 plan 前綴);給 --plan 時用在不屬於測試計畫的 tag
    "plan_case_id": r"^\|\s*([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+)\s*\|",  # 從測試計畫表格第一欄抽案例 ID
}
SEVERITY = {"解析": "必修", "D1": "必修", "D2": "必修", "D3": "必修", "D4": "必修", "B3": "必修", "B7": "建議", "A7": "建議", "B6": "建議", "C3": "建議"}
KIND = {"Context": "Given", "Action": "When", "Outcome": "Then"}


class InputError(Exception):
    pass


def load_conventions(path):
    conv = json.loads(json.dumps(DEFAULTS))
    if path:
        try:
            override = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            raise InputError(f"讀不到約定 JSON {path}:{e};--conventions 要給一個 JSON 檔,只寫要覆寫的鍵")
        for k, v in override.items():
            if k not in conv:
                raise InputError(f"約定 JSON 有不認得的鍵 {k!r};可以覆寫的鍵是 {', '.join(DEFAULTS)}")
            conv[k] = {**conv[k], **v} if isinstance(conv[k], dict) else v
    return conv


# ── dsl.md ──────────────────────────────────────────────────────────────

def split_row(line):
    return [c.strip() for c in line.strip().strip("|").split(" | ")]


def parse_params(cell, conv):
    """• `名稱`:說明<br>… → {名稱: 說明}"""
    out = {}
    for part in cell.split("<br>"):
        m = re.match(r"\s*•\s*`([^`]+)`(?:\((必填|可選)\))?\s*[::](.*)", part)
        if m:
            out[m.group(1)] = {"desc": m.group(3).strip(), "need": m.group(2)}
    return out


def enum_of(desc, conv):
    m = re.search(re.escape(conv["enum_marker"]) + r"[((]([^))]+)[))]", desc)
    return m.group(1) if m else None


def type_of(desc, conv):
    """參數說明 → 型別:整數、列舉(X)、字串(其餘一律算字串)"""
    if desc.startswith(conv["int_type"]):
        return conv["int_type"]
    en = enum_of(desc, conv)
    return f"{conv['enum_marker']}({en})" if en else "字串"


def compile_pattern(key, params, conv):
    """句型 → (regex, 每個群組對應的參數名, B3 問題清單)"""
    q = re.escape(conv["string_quote"])
    out, names, problems, pos = "", [], [], 0
    for m in re.finditer(q + r"\{([^}]+)\}" + q + r"|\{([^}]+)\}", key):
        out += re.escape(key[pos:m.start()])
        if m.group(1):
            out += q + "([^" + conv["string_quote"] + "]+)" + q
            names.append(m.group(1))
        else:
            name = m.group(2)
            desc = params.get(name, {}).get("desc", "")
            if desc.startswith(conv["int_type"]):
                out += r"(\d+)"
            elif conv["sentence_hint"] in desc:
                out += r"(.+)"
            else:
                out += r"(.+)"
                problems.append(f"句型裡的參數 {{{name}}} 沒有加引號,但說明裡不是{conv['int_type']}、也不是整句參數")
            names.append(name)
        pos = m.end()
    return out + re.escape(key[pos:]), names, problems


def parse_dsl(path, conv):
    try:
        lines = path.read_text(encoding="utf-8").split("\n")
    except OSError as e:
        raise InputError(f"讀不到 {path}:{e}")
    patterns, enums, section, header = [], {}, None, None
    titles = {v: k for k, v in conv["sections"].items()}
    for i, line in enumerate(lines, 1):
        if line.startswith("## "):
            section, header = titles.get(line.strip()), None
            continue
        if section is None or not line.startswith("|"):
            continue
        cells = split_row(line)
        if header is None:
            header = cells
            continue
        if set(line.replace("|", "").strip()) <= set("-: "):
            continue
        row = dict(zip(header, cells))
        if section == "enum":
            enums.setdefault(cells[0], set()).add(cells[1])
            continue
        col = conv["columns"]
        missing = [c for c in col.values() if c not in row]
        if missing:
            raise InputError(f"{path}:{i} 句型表缺少欄位 {missing};表頭是 {header},欄名可用 --conventions 的 columns 覆寫")
        key = row[col["pattern"]].strip("`")
        params = parse_params(row[col["params"]], conv)
        table_cell = row[col["table"]]
        table = None if table_cell == conv["no_table"] else parse_params(table_cell, conv)
        rx, names, b3 = compile_pattern(key, params, conv)
        cases = {c.strip() for c in row[col["cases"]].split("、") if c.strip()}
        patterns.append({"key": key, "kind": section, "line": i, "rx": re.compile(rx), "names": names,
                         "params": params, "params_cell": row[col["params"]], "table": table, "cases": cases, "b3": b3})
    if not patterns:
        raise InputError(f"{path} 找不到任何句型表;段落標題應為 {list(conv['sections'].values())[:3]},可用 --conventions 的 sections 覆寫")
    return patterns, enums


# ── Feature File ────────────────────────────────────────────────────────

def ast_lines(doc):
    """AST 節點 id → 行號(步驟、Examples 的列、Scenario)"""
    lines = {}

    def walk(node):
        if isinstance(node, dict):
            if "id" in node and "location" in node:
                lines[node["id"]] = node["location"]["line"]
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)
    walk(doc)
    return lines


def load_pickles(path):
    text = path.read_text(encoding="utf-8")
    doc = Parser().parse(text)
    doc["uri"] = str(path)
    return Compiler().compile(doc), ast_lines(doc), doc


def examples_cells(doc):
    """Scenario Outline 的 Examples 表裡每一格:(行號, 值)"""
    out = []

    def walk(node):
        if isinstance(node, dict):
            for ex in node.get("examples", []) if isinstance(node.get("examples"), list) else []:
                for row in ([ex["tableHeader"]] if ex.get("tableHeader") else []) + ex.get("tableBody", []):
                    out.extend((row["location"]["line"], c["value"]) for c in row["cells"])
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)
    walk(doc)
    return out


# ── 檢查 ────────────────────────────────────────────────────────────────

def expand_folders(given):
    """沒有 dsl.md 的資料夾,展開成底下每一個同時有 dsl.md 與 *.feature 的子資料夾。"""
    out = []
    for g in map(Path, given):
        if (g / "dsl.md").is_file() or not g.is_dir():
            out.append(g)
            continue
        subs = sorted(d for d in g.iterdir() if d.is_dir() and (d / "dsl.md").is_file() and any(d.glob("*.feature")))
        out += subs or [g]
    return out


def case_ids_of(tags, plan_ids, plan_prefix, case_rx, plan_of):
    """一個 Example 的 tag → 案例 ID(照 tag 上的寫法,含 plan 前綴);屬於測試計畫的 ID 另外記進 plan_of。"""
    out = []
    for t in tags:
        name = t[1:]
        head = f"{plan_prefix}-" if plan_prefix else None
        if plan_ids is not None and name in plan_ids:
            plan_of[name] = name
            out.append(name)
        elif plan_ids is not None and head and name.startswith(head) and name[len(head):] in plan_ids:
            plan_of[name] = name[len(head):]
            out.append(name)
        elif (m := case_rx.match(t)):
            out.append(m.group(1))
    return out


def check_folder(folder, conv, plan_ids, add, names_seen=None, plan_prefix=None):
    dsl = folder / "dsl.md"
    feats = sorted(folder.glob("*.feature"))
    if not dsl.is_file() or not feats:
        raise InputError(f"{folder} 要同時有 dsl.md 與至少一個 *.feature(找到 dsl.md:{dsl.is_file()},feature:{len(feats)} 個);--features 要給放這兩種檔的資料夾")
    patterns, enums = parse_dsl(dsl, conv)
    marker_rx = re.compile(conv["marker_token"])
    markers_used = {}  # 記號 → 第一次出現的位置

    def check_markers(loc, v):
        for tok in marker_rx.findall(v):
            if tok in conv["blank_markers"]:
                markers_used.setdefault(tok, loc)
            else:
                add("D2", loc, f"「{tok}」不是約定的空白記號;只能用 {'、'.join(conv['blank_markers'])},不要自創記號")
    if names_seen is not None:  # C3:蒐集每個參數與 Data Table 欄的名稱、型別、位置
        for p in patterns:
            for group in (p["params"], p["table"] or {}):
                for name, info in group.items():
                    names_seen.append((name, type_of(info["desc"], conv), f"{dsl}:{p['line']}"))
    b6_seen = set()
    for p in patterns:
        for msg in p["b3"]:
            add("B3", f"{dsl}:{p['line']}", f"`{p['key']}`:{msg}")
        cell = p["params_cell"].strip()
        if cell and cell != conv["no_params"] and not p["params"]:
            add("D2", f"{dsl}:{p['line']}", f"`{p['key']}` 的「{conv['columns']['params']}」欄寫了「{cell}」,卻解析不出任何參數;"
                f"每個參數寫成 `• `名稱`:型別,語意`(型別是字串、整數或 {conv['enum_marker']}(X)),多個以 <br> 分隔,沒有參數寫「{conv['no_params']}」")
    used_cases = {id(p): set() for p in patterns}
    used_kinds = {id(p): set() for p in patterns}
    parse_failed, steps = [], 0
    case_rx = re.compile(conv["case_tag"])
    plan_of = {}
    for f in feats:
        try:
            pickles, lines, doc = load_pickles(f)
        except Exception as e:  # 官方 parser 的各種語法錯誤
            parse_failed.append({"file": str(f), "error": str(e).strip()})
            add("解析", f"{f}:1", f"官方 parser 解析失敗:{str(e).strip()}")
            continue
        for line_no, v in examples_cells(doc):
            bad = [ch for ch in conv["table_forbidden"] if ch in v]
            if bad:
                add("B3", f"{f}:{line_no}", f"Examples 表格子「{v}」含有引號 {bad}")
        for pk in pickles:
            tags = [t["name"] for t in pk["tags"]]
            case_ids = case_ids_of(tags, plan_ids, plan_prefix, case_rx, plan_of)
            first_line = lines.get(pk["astNodeIds"][0], 1)
            if not case_ids:
                add("A7", f"{f}:{first_line}", f"Example「{pk['name']}」沒有案例 ID 的 tag(tag:{tags or '無'})")
            last_when = None
            for st in pk["steps"]:
                steps += 1
                loc = f"{f}:{lines.get(st['astNodeIds'][0], first_line)}"
                text = st["text"]
                kind = KIND.get(st.get("type"))
                table = st.get("argument", {}).get("dataTable")
                rows = [[c["value"] for c in r["cells"]] for r in table["rows"]] if table else None
                if kind == "Then" and last_when and last_when in text and loc not in b6_seen:
                    b6_seen.add(loc)
                    add("B6", loc, f"Then「{text}」重抄了緊鄰在它前面的 When「{last_when}」;驗的就是前一個動作時,句型不帶 When 句子,改看前一個動作")
                if kind == "When":
                    last_when = text
                check_markers(loc, text)
                for r in rows or []:
                    for v in r:
                        check_markers(loc, v)
                hits = [(p, m) for p in patterns if (m := p["rx"].fullmatch(text))]
                if len(hits) != 1:
                    keys = "、".join(f"`{p['key']}`" for p, _ in hits) or "無"
                    add("D1", loc, f"「{text}」對到 {len(hits)} 個句型(對到的:{keys})")
                    continue
                p, m = hits[0]
                used_cases[id(p)].update(case_ids)
                used_kinds[id(p)].add(kind)
                if kind and kind != p["kind"]:
                    add("B7", loc, f"「{text}」是 {kind} 步驟,但句型 `{p['key']}` 定義在 dsl.md 的 {p['kind']} 段落")
                for name, value in zip(p["names"], m.groups()):
                    en = enum_of(p["params"].get(name, {}).get("desc", ""), conv)
                    if en and value not in enums.get(en, set()):
                        add("D2", loc, f"參數 {name} 的值「{value}」不在列舉 {en} 裡(可用:{sorted(enums.get(en, set()))})")
                if (p["table"] is None) != (rows is None):
                    add("D2", loc, f"「{text}」{'帶了' if rows else '沒有帶'} Data Table,但 dsl.md 寫的是{'不支援' if p['table'] is None else '要帶'}")
                    continue
                if rows:
                    head, body = rows[0], rows[1:]
                    need = {k for k, v in p["table"].items() if v["need"] == "必填"}
                    allow = set(p["table"])
                    if not need <= set(head) <= allow:
                        add("D2", loc, f"Data Table 欄名 {head} 不符:必填 {sorted(need)},可用 {sorted(allow)}")
                    for r in body:
                        d = dict(zip(head, r))
                        for k in need & set(head):
                            if d[k] == "":
                                add("D2", loc, f"Data Table 必填欄「{k}」有空格")
                        for k, v in d.items():
                            en = enum_of(p["table"].get(k, {}).get("desc", ""), conv)
                            if en and v and v not in enums.get(en, set()):
                                add("D2", loc, f"Data Table 欄「{k}」的值「{v}」不在列舉 {en} 裡")
                            bad = [ch for ch in conv["table_forbidden"] if ch in v]
                            if bad:
                                add("B3", loc, f"Data Table 格子「{v}」含有引號 {bad}")
    if markers_used:
        text = dsl.read_text(encoding="utf-8")
        head = conv["shared_section"]
        m = re.search(r"^" + re.escape(head) + r"[ \t]*$", text, re.M)
        section = ""
        if m:
            body = text[m.end():]
            nxt = re.search(r"^## ", body, re.M)
            section = body[: nxt.start()] if nxt else body
        for tok, loc in markers_used.items():
            if tok not in section:
                add("D2", loc, f"用到記號 {tok},但 {dsl} 的「{head.lstrip('# ')}」沒有寫到它;在那一節寫出它代換成什麼字元")
    for p in patterns:
        if not used_kinds[id(p)]:
            add("D1", f"{dsl}:{p['line']}", f"句型 `{p['key']}` 沒有任何步驟用到")
            continue
        kinds = {k for k in used_kinds[id(p)] if k}
        if len(kinds) > 1:
            add("B7", f"{dsl}:{p['line']}", f"句型 `{p['key']}` 同時用在 {sorted(kinds)} 步驟")
        if used_cases[id(p)] != p["cases"]:
            add("D3", f"{dsl}:{p['line']}", f"`{p['key']}` 的「用到它的案例」寫 {sorted(p['cases'])},實際是 {sorted(used_cases[id(p)])}")
    tagged = set().union(*used_cases.values()) if used_cases else set()
    return parse_failed, steps, len(patterns), {plan_of[c] for c in tagged if c in plan_of}


def check_same_word(names_seen, add):
    """C3:同一個名稱在不同位置的型別不同,就替每一種較少出現(票數相同時較後出現)的型別各報一行,位置是它第一次出現的地方。"""
    by_name = {}
    for name, typ, loc in names_seen:
        by_name.setdefault(name, []).append((typ, loc))
    for name, seen in by_name.items():
        order = list(dict.fromkeys(t for t, _ in seen))
        if len(order) < 2:
            continue
        count = {t: sum(1 for x, _ in seen if x == t) for t in order}
        main_type = max(order, key=lambda t: (count[t], -order.index(t)))
        main_loc = next(loc for t, loc in seen if t == main_type)
        for t in order:
            if t == main_type:
                continue
            loc = next(l for x, l in seen if x == t)
            add("C3", loc, f"名稱「{name}」在這裡是{t},在 {main_loc} 是{main_type};同一個詞要是同一個意思、同一種型別")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0] + " 詳細的檢查項目見腳本開頭的說明。")
    ap.add_argument("--features", action="append", required=True,
                    help="放 *.feature 與 dsl.md 的資料夾,可重複給多次;給上層資料夾(例如 features/)時展開成底下每一個同時有這兩種檔的子資料夾。共用同一份測試計畫的資料夾要在同一次執行一起給,D4 才不會誤報")
    ap.add_argument("--plan", help="測試計畫(例如 testplan.md)的路徑;給了才檢查 D4,並以它的案例 ID 認 tag")
    ap.add_argument("--plan-prefix", help="tag 上案例 ID 帶的 plan 前綴(三位數,例如 004);沒給時取測試計畫所在資料夾名稱開頭的三位數,資料夾名稱不是這種開頭就當作 tag 不帶前綴")
    ap.add_argument("--conventions", help="覆寫預設約定的 JSON 檔路徑(不走 SDD 流程、單獨評審的專案才用;SDD 流程裡這些約定是流程契約,憲法不能改);只寫要改的鍵")
    ap.add_argument("--json", action="store_true", help="把結果以一份 JSON 寫到 stdout")
    args = ap.parse_args()
    findings = []

    def add(std, loc, msg):
        findings.append({"標準": std, "嚴重度": SEVERITY[std], "位置": loc, "訊息": msg})

    try:
        conv = load_conventions(args.conventions)
        plan_ids, plan_prefix = None, args.plan_prefix
        if plan_prefix and not re.fullmatch(r"\d{3}", plan_prefix):
            raise InputError(f"--plan-prefix 收到 {plan_prefix!r};要給三位數的 plan 編號,例如 004")
        if plan_prefix and not args.plan:
            raise InputError("--plan-prefix 要和 --plan 一起給;沒有測試計畫時,帶前綴的案例 ID 由約定的 case_tag 直接認")
        if args.plan:
            try:
                plan_text = Path(args.plan).read_text(encoding="utf-8")
            except OSError as e:
                raise InputError(f"讀不到測試計畫 {args.plan}:{e}")
            rx = re.compile(conv["plan_case_id"])
            plan_ids = {m.group(1) for line in plan_text.split("\n") if (m := rx.match(line))}
            if not plan_ids:
                raise InputError(f"在 {args.plan} 抽不到任何案例 ID;預設認的是表格第一欄的 ID,可用 --conventions 的 plan_case_id 覆寫")
            if plan_prefix is None and (m := re.match(r"(\d{3})-", Path(args.plan).resolve().parent.name)):
                plan_prefix = m.group(1)
        parse_failed, steps, npat, tagged, names_seen = [], 0, 0, set(), []
        for folder in expand_folders(args.features):
            pf, s, n, t = check_folder(folder, conv, plan_ids, add, names_seen, plan_prefix)
            parse_failed += pf; steps += s; npat += n; tagged |= t
        check_same_word(names_seen, add)
    except InputError as e:
        print(f"錯誤:{e}", file=sys.stderr)
        return 2
    if plan_ids is not None:
        for cid in sorted(plan_ids - tagged):
            add("D4", args.plan, f"案例 {cid} 沒有出現在任何 Example 的 tag")
    must = sum(1 for f in findings if f["嚴重度"] == "必修")
    summary = {"步驟": steps, "句型": npat, "必修": must, "建議": len(findings) - must,
               "各標準": {k: sum(1 for f in findings if f["標準"] == k) for k in SEVERITY}}
    if args.json:
        print(json.dumps({"findings": findings, "parse_failed": parse_failed, "summary": summary}, ensure_ascii=False, indent=1))
    else:
        for f in findings:
            print(f"{f['嚴重度']} {f['標準']} {f['位置']} {f['訊息']}")
    print(f"步驟 {steps} 句、句型 {npat} 個;必修 {must} 項、建議 {len(findings) - must} 項;解析失敗 {len(parse_failed)} 個檔", file=sys.stderr)
    return 1 if must else 0


if __name__ == "__main__":
    sys.exit(main())
