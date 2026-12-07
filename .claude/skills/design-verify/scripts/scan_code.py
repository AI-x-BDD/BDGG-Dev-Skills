# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""掃描產品碼,抽出每個檔的宣告、import 與是不是委派殼,並依設計文件 §5.1 的程式位置把檔歸到模組。

輸入:
- --design 設計文件(specs/truth/design/<端點>.md);從 §5.1 模組表取每個模組的「程式位置」(反引號包住的路徑,可以有多個)。
- --repo 專案根目錄;程式位置與 --src 都相對它。
- --src 產品碼根目錄(可重複);在它底下、卻不在任何模組路徑底下的檔歸到 `outside`。

走訪每個模組路徑與每個 --src 底下的檔(略過隱藏目錄與 node_modules、__pycache__、.venv 等目錄,以及沒有副檔名或隱藏的檔)。
第一版只支援三組語言:
- ts/js:.ts .tsx .js .jsx .mjs .cjs(`.d.ts` 也算)
- py:.py
- c/cpp:.c .cc .cpp .cxx .h .hh .hpp
明顯不是原始碼的副檔名(NON_SOURCE_SUFFIXES:設定檔、樣板、靜態檔,以及沒有類別與 import 的 SQL(DDL、migration))直接略過;其他副檔名列進 unsupported,有任何一個時仍輸出 JSON,
但 exit code 是 2,stderr 寫「不支援的副檔名」與檔名。要加語言,連 `ci/fixtures/design-verify/` 的素材(一個小專案與它的設計文件)
與 `ci/test_scan_code.py` 的測試一起加。

每個檔抽出:
- declarations:name、kind(class|interface|abstract|struct|enum|function|object)、line、bases(它繼承或實作的名稱,只留最後一段名稱)。
  - ts/js:class(有 abstract 是 abstract;extends、implements 進 bases)、interface(extends 進 bases)、enum、
    頂層 function、頂層 `const|let|var x = (`、`= function`、`= async`、箭頭函式 → function;
    頂層 `const x: Iface = {` → object 且 bases=[Iface];`const x = {` → object。
  - py(用標準函式庫 ast 解析,不是正規式):class 的 bases 含 Protocol → interface;含 Enum 家族 → enum;
    含 ABC、metaclass=ABCMeta,或類別裡有 @abstractmethod → abstract;其他 → class。頂層 def → function。
  - c/cpp:`class|struct X ... : public B, ...` → class 或 struct,類別本體裡有 `= 0;` 的純虛擬函式 → abstract;
    enum(含 enum class);頂層(namespace 不算一層)的函式定義 → function;`Foo::bar(...) {` 這種類別外的成員函式定義不列。
- imports:raw(寫在程式裡的模組字串)、line、resolved(解析到 repo 裡的哪個檔,相對 --repo;解析不到為 null)。
  - ts/js:import … from、import '…'、export … from、require()、import();相對路徑依序試原路徑、加副檔名、資料夾的 index.*,
    `.js` 結尾也試同名的 .ts/.tsx;不是相對路徑時依序從各 --src 與 repo 根找(像 baseUrl),套件名稱找不到就是 null。
  - py:`import a.b`、`from .x import y`、`from a.b import c`;相對的從檔案所在目錄往上找,絕對的依序從各 --src 與 repo 根找;
    `from m import n` 的 n 是子模組時解析到子模組(每個子模組一筆),否則解析到 m 本身。
  - c/cpp:`#include "…"` 先相對檔案所在目錄、再依序從各 --src 找;`#include <…>` 從各 --src 找,找得到才列,找不到不列。
- reexport_only:這個檔除了註解與空行之外只有 import / re-export / include(py 另外容許 docstring 與 `__all__`,
  c/cpp 另外容許 include guard 與 #pragma),而且至少有一個 import;也就是委派殼的候選。
- module:這個檔歸屬的模組(模N);都不在而在 --src 底下的是 `outside`。模組路徑互相包含時取最長的那個。

正規式解析的已知限制(ts/js 與 c/cpp):
- 巨集展開、條件編譯(#if/#ifdef 兩邊都會被讀到)、動態組字串的 import(`require(name)`、`import(\\`./${x}\\`)`)抓不到。
- ts/js 的路徑別名(tsconfig paths,如 `@/x`)不解析;正規式字面值、樣板字串裡巢狀的 `${ {} }` 可能讓括號計數錯位。
- ts/js 的 `type X = {…}`、`satisfies`、類別運算式(`const A = class …`)、跨多行的型別註記不認;mixin(`extends M(Base)`)只取到 M。
- c/cpp 的 raw string、數字分隔符號(1'000)、巨集包住的類別宣告、typedef 以外的匿名 struct 可能認錯;只看 `= 0;` 判抽象。
- py 檔有語法錯誤時,那個檔的 declarations 與 imports 為空,並帶 parse_error。

輸出 JSON 到 stdout:
- modules:模N → name、paths、missing_paths(設計寫了但 repo 裡不存在的路徑)、files。
- files:路徑 → module、language、declarations、imports、reexport_only(py 語法錯誤時多 parse_error)。
- edges:模組之間的 import(from、to、file、line、target);同模組內的不列,outside 也當成一個節點
  (import 到不在任何模組、也不在 --src 底下的 repo 檔也算 outside)。
- outside_module_files:歸到 outside 的檔。
- unsupported:副檔名不支援的檔。
exit code:正常 0;參數或檔案錯誤、有不支援的副檔名 2。
"""

import argparse
import ast
import bisect
import json
import os
import re
import sys
from pathlib import Path

LANGUAGES = {
    ".ts": "ts", ".tsx": "ts", ".js": "ts", ".jsx": "ts", ".mjs": "ts", ".cjs": "ts",
    ".py": "py",
    ".c": "cpp", ".cc": "cpp", ".cpp": "cpp", ".cxx": "cpp", ".h": "cpp", ".hh": "cpp", ".hpp": "cpp",
}
NON_SOURCE_SUFFIXES = {
    ".md", ".markdown", ".rst", ".txt", ".json", ".jsonc", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf",
    ".lock", ".css", ".scss", ".sass", ".less", ".html", ".htm", ".svg", ".png", ".jpg", ".jpeg", ".gif",
    ".ico", ".webp", ".bmp", ".map", ".csv", ".tsv", ".xml", ".pdf", ".woff", ".woff2", ".ttf", ".eot",
    ".env", ".example", ".gitignore", ".gitkeep", ".log", ".pyc", ".o", ".a", ".so", ".dll", ".exe",
    ".snap", ".feature", ".sql",
}
SKIP_DIRS = {"node_modules", "__pycache__", ".venv", "venv", ".git", ".mypy_cache", ".pytest_cache", ".tox"}
TYPE_EXTS = [".ts", ".tsx", ".d.ts", ".js", ".jsx", ".mjs", ".cjs"]

BACKTICK = re.compile(r"`([^`]+)`")
MODULE_ID = re.compile(r"^模\d+$")

# ---- ts/js ----
TS_IDENT = r"[A-Za-z_$][\w$]*"
TS_TRANSPARENT = re.compile(r"(?:^|[\s;])(?:export\s+)?(?:declare\s+)?(?:namespace|module)\s+[\w$.'\"]+\s*$|\bdeclare\s+global\s*$")
TS_CLASS = re.compile(rf"(?:^|[\s;(=,])(?:export\s+)?(?:default\s+)?(?:declare\s+)?(abstract\s+)?class\s+({TS_IDENT})(.*)$", re.DOTALL)
TS_INTERFACE = re.compile(rf"(?:^|[\s;])(?:export\s+)?(?:declare\s+)?interface\s+({TS_IDENT})(.*)$", re.DOTALL)
TS_ENUM = re.compile(rf"(?:^|[\s;])(?:export\s+)?(?:declare\s+)?(?:const\s+)?enum\s+({TS_IDENT})\s*$")
TS_FUNCTION = re.compile(rf"\bfunction\s*\*?\s*({TS_IDENT})\s*[<(]")
TS_VARIABLE = re.compile(
    rf"^\s*(?:export\s+)?(?:declare\s+)?(?:const|let|var)\s+({TS_IDENT})\s*(?::\s*((?:[^=]|=>)+?))?\s*=(?!>)\s*(.*)$"
)
TS_FUNCTION_VALUE = re.compile(rf"^(?:async\s+)?(?:function\b|\(|<{TS_IDENT}[^>]*>\s*\(|{TS_IDENT}\s*=>)")
TS_IMPORT_FROM = re.compile(r"\bimport\s+(?:type\s+)?[^'\";=()]*?\bfrom\s*(['\"])([^'\"\n]+)\1")
TS_IMPORT_BARE = re.compile(r"\bimport\s*(['\"])([^'\"\n]+)\1")
TS_EXPORT_FROM = re.compile(r"\bexport\s+(?:type\s+)?[^'\";=()]*?\bfrom\s*(['\"])([^'\"\n]+)\1")
TS_DYNAMIC = re.compile(r"\b(?:require|import)\s*\(\s*(['\"])([^'\"\n]+)\1\s*\)")
TS_SHELL_EXTRA = [
    re.compile(r"\bexport\s*\{[^}]*\}\s*;?"),
    re.compile(r"(?:module\.)?exports(?:\.[\w$]+)?\s*=\s*require\s*\(\s*(['\"])[^'\"\n]+\1\s*\)\s*;?"),
    re.compile(r"\b(?:const|let|var)\s+[^=;]+=\s*require\s*\(\s*(['\"])[^'\"\n]+\1\s*\)\s*;?"),
    re.compile(r"(['\"])use strict\1\s*;?"),
]

# ---- c/cpp ----
CPP_TRANSPARENT = re.compile(r"(?:\bnamespace\b[\s\w:]*|\bextern\s*\"\s*\"\s*)$")
CPP_RECORD = re.compile(r"(?:^|[\s;])(typedef\s+)?(class|struct)\b\s*([\w\s:,]*?)$", re.DOTALL)
CPP_ENUM = re.compile(r"\benum\s+(?:class\s+|struct\s+)?(\w+)\s*(?::\s*[\w:\s]+)?$")
CPP_FUNCTION = re.compile(
    r"(?<![:\w])(~?\w+)\s*\(([^()]*(?:\([^()]*\)[^()]*)*)\)\s*(?:const\b|noexcept\b|override\b|final\b|->\s*[\w:<>*&\s]+|\s)*$"
)
CPP_KEYWORDS = {"if", "for", "while", "switch", "return", "sizeof", "catch", "do", "else", "decltype", "alignof"}
CPP_INCLUDE = re.compile(r"^[ \t]*#[ \t]*include[ \t]*([<\"])([^>\"\n]+)[>\"]", re.MULTILINE)
CPP_SHELL_LINE = re.compile(r"^\s*#\s*(?:include\b|pragma\b|ifndef\b|ifdef\b|if\b|endif\b|else\b|elif\b|define\s+\w+\s*$)")
ACCESS = re.compile(r"\b(?:public|protected|private|virtual)\b")

# ---- py ----
PY_ENUM_BASES = {"Enum", "IntEnum", "StrEnum", "Flag", "IntFlag"}
PY_ABSTRACT_BASES = {"ABC"}
PY_ABSTRACT_DECORATORS = {"abstractmethod", "abstractproperty", "abstractclassmethod", "abstractstaticmethod"}


def fail(message: str) -> None:
    print(f"錯誤: {message}", file=sys.stderr)
    sys.exit(2)


# ---------------------------------------------------------------- 設計文件 §5.1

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


def column(header: list[str], keyword: str, fallback: int) -> int:
    return next((i for i, h in enumerate(header) if keyword in h), fallback)


def normalize_path(raw: str) -> str:
    text = raw.strip().replace("\\", "/")
    while text.startswith("./"):
        text = text[2:]
    return text.rstrip("/")


def read_modules(design: Path) -> dict[str, dict]:
    """從 §5.1 模組表取出 模N → {name, paths}。"""
    if not design.is_file():
        fail(f"找不到設計文件 {design};--design 要給 specs/truth/design/<端點>.md 的路徑。")
    try:
        lines = design.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError as exc:
        fail(f"設計文件 {design} 不是 UTF-8 文字檔({exc});請轉存成 UTF-8。")
    body = section(prose_lines(lines), re.compile(r"^### 5\.1(\s|$)"), 3)
    if body is None:
        fail(f"設計文件 {design} 裡找不到 `### 5.1 模組表`;格式以 design-plan 的 templates/design.md 為準。")
    for header, rows in tables(body):
        if not any("程式位置" in h for h in header):
            continue
        id_col, name_col, path_col = column(header, "#", 0), column(header, "模組", 1), column(header, "程式位置", 2)
        modules = {}
        for _, row in rows:
            module_id = row[id_col] if id_col < len(row) else ""
            if not MODULE_ID.match(module_id):
                continue
            location = row[path_col] if path_col < len(row) else ""
            modules[module_id] = {
                "name": row[name_col] if name_col < len(row) else "",
                "paths": [normalize_path(p) for p in BACKTICK.findall(location) if normalize_path(p)],
            }
        return modules
    fail(f"設計文件 {design} 的 §5.1 裡找不到表頭含「程式位置」的模組表。")
    return {}


# ---------------------------------------------------------------- 共用

class LineIndex:
    def __init__(self, text: str):
        self.starts = [0] + [i + 1 for i, ch in enumerate(text) if ch == "\n"]

    def line(self, offset: int) -> int:
        return bisect.bisect_right(self.starts, offset)


def mask(text: str, quotes: str) -> tuple[str, str]:
    """回傳 (去掉註解, 去掉註解與字串內容) 兩份文字;長度與換行位置都和原文一樣,被去掉的字元換成空白。"""
    no_comment, no_string = list(text), list(text)

    def blank(buffer: list[str], start: int, end: int) -> None:
        for k in range(start, min(end, len(buffer))):
            if buffer[k] != "\n":
                buffer[k] = " "

    i, n = 0, len(text)
    while i < n:
        if text.startswith("//", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
            blank(no_comment, i, j)
            blank(no_string, i, j)
            i = j
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            blank(no_comment, i, j)
            blank(no_string, i, j)
            i = j
        elif text[i] in quotes:
            quote, j = text[i], i + 1
            while j < n and text[j] != quote:
                if text[j] == "\\":
                    j += 2
                    continue
                if text[j] == "\n" and quote != "`":
                    break
                j += 1
            blank(no_string, i + 1, j)
            i = j + 1
        else:
            i += 1
    return "".join(no_comment), "".join(no_string)


def brace_blocks(code: str, transparent: re.Pattern) -> tuple[list[dict], list[int]]:
    """以大括號切出區塊:每個區塊有 open、close、header(前一個 ; { } 之後到 { 之前的文字)、header_start、depth;
    transparent 符合 header 的區塊(namespace 這類)不算一層。另外回傳每一行行首的 depth。"""
    stack: list[dict] = []
    result: list[dict] = []
    line_depth = [0, 0]
    boundary, effective = 0, 0
    for i, ch in enumerate(code):
        if ch == "{":
            header = code[boundary:i]
            is_transparent = bool(transparent.search(header))
            block = {"open": i, "close": len(code), "header": header, "header_start": boundary,
                     "depth": effective, "transparent": is_transparent}
            stack.append(block)
            result.append(block)
            effective += 0 if is_transparent else 1
            boundary = i + 1
        elif ch == "}":
            if stack:
                block = stack.pop()
                block["close"] = i
                effective -= 0 if block["transparent"] else 1
            boundary = i + 1
        elif ch == ";":
            boundary = i + 1
        elif ch == "\n":
            line_depth.append(effective)
    return result, line_depth


def strip_angles(text: str) -> str:
    previous = None
    while previous != text:
        previous = text
        text = re.sub(r"<[^<>]*>", "", text)
    return text


def last_name(text: str) -> str:
    names = re.findall(r"[A-Za-z_$][\w$]*", strip_angles(text).split("(")[0])
    return names[-1] if names else ""


def split_bases(text: str) -> list[str]:
    bases = []
    for part in strip_angles(text).split(","):
        name = last_name(ACCESS.sub(" ", part).replace("::", "."))
        if name:
            bases.append(name)
    return bases


def inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root)
        return True
    except ValueError:
        return False


def rel(path: Path, repo: Path) -> str:
    return path.resolve().relative_to(repo).as_posix()


# ---------------------------------------------------------------- ts/js

def resolve_ts(spec: str, file: Path, repo: Path, src_roots: list[Path]) -> str | None:
    if spec.startswith("."):
        bases = [file.parent / spec]
    elif spec.startswith("/"):
        bases = [repo / spec.lstrip("/")]
    else:
        bases = [root / spec for root in src_roots] + [repo / spec]
    for base in bases:
        base = Path(os.path.normpath(base))
        candidates = [base] + [base.with_name(base.name + e) for e in TYPE_EXTS] + [base / f"index{e}" for e in TYPE_EXTS]
        if base.suffix in (".js", ".jsx", ".mjs", ".cjs"):
            stem = base.with_suffix("")
            candidates += [stem.with_name(stem.name + e) for e in (".ts", ".tsx", ".d.ts", ".mts", ".cts")]
        for candidate in candidates:
            if candidate.is_file() and inside(candidate, repo):
                return rel(candidate, repo)
    return None


def scan_ts(text: str, file: Path, repo: Path, src_roots: list[Path]) -> dict:
    no_comment, code = mask(text, "'\"`")
    index = LineIndex(text)
    blocks, line_depth = brace_blocks(code, TS_TRANSPARENT)
    declarations = []
    for block in blocks:
        header = block["header"]
        m = TS_CLASS.search(header)
        if m and m.group(2) not in ("extends", "implements"):
            rest = strip_angles(m.group(3))
            extends = re.search(r"\bextends\s+(.+?)(?=\bimplements\b|$)", rest, re.DOTALL)
            implements = re.search(r"\bimplements\s+(.+)$", rest, re.DOTALL)
            bases = (split_bases(extends.group(1)) if extends else []) + (split_bases(implements.group(1)) if implements else [])
            declarations.append({"name": m.group(2), "kind": "abstract" if m.group(1) else "class",
                                 "line": index.line(block["header_start"] + m.start(2)), "bases": bases})
            continue
        m = TS_INTERFACE.search(header)
        if m:
            extends = re.search(r"\bextends\s+(.+)$", strip_angles(m.group(2)), re.DOTALL)
            declarations.append({"name": m.group(1), "kind": "interface",
                                 "line": index.line(block["header_start"] + m.start(1)),
                                 "bases": split_bases(extends.group(1)) if extends else []})
            continue
        m = TS_ENUM.search(header)
        if m:
            declarations.append({"name": m.group(1), "kind": "enum",
                                 "line": index.line(block["header_start"] + m.start(1)), "bases": []})
            continue
        m = TS_FUNCTION.search(header)
        if m and block["depth"] == 0:
            declarations.append({"name": m.group(1), "kind": "function",
                                 "line": index.line(block["header_start"] + m.start(1)), "bases": []})
    code_lines = code.split("\n")
    for number, line in enumerate(code_lines, start=1):
        if number < len(line_depth) and line_depth[number] != 0:
            continue
        m = TS_VARIABLE.match(line)
        if not m:
            continue
        value = m.group(3).strip()
        follow = number
        while not value and follow < len(code_lines):
            value = code_lines[follow].strip()
            follow += 1
        annotation = last_name(m.group(2)) if m.group(2) else ""
        if value.startswith("{"):
            kind = "object"
        elif TS_FUNCTION_VALUE.match(value):
            kind = "function"
        else:
            continue
        declarations.append({"name": m.group(1), "kind": kind, "line": number, "bases": [annotation] if annotation else []})
    declarations.sort(key=lambda d: d["line"])

    imports, seen = [], set()
    for pattern in (TS_IMPORT_FROM, TS_IMPORT_BARE, TS_EXPORT_FROM, TS_DYNAMIC):
        for m in pattern.finditer(no_comment):
            if code[m.start()] != no_comment[m.start()] or (m.start(), m.group(2)) in seen:
                continue
            seen.add((m.start(), m.group(2)))
            imports.append({"raw": m.group(2), "line": index.line(m.start()),
                            "resolved": resolve_ts(m.group(2), file, repo, src_roots)})
    imports.sort(key=lambda d: d["line"])

    rest = no_comment
    for pattern in (TS_EXPORT_FROM, TS_IMPORT_FROM, TS_IMPORT_BARE, *TS_SHELL_EXTRA):
        rest = pattern.sub(" ", rest)
    reexport_only = bool(imports) and not re.sub(r"[\s;]", "", rest)
    return {"declarations": declarations, "imports": imports, "reexport_only": reexport_only}


# ---------------------------------------------------------------- py

def py_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Subscript):
        return py_name(node.value)
    return ""


def py_candidates(base: Path, parts: list[str]) -> list[Path]:
    target = base.joinpath(*parts) if parts else base
    return ([target.with_name(target.name + ".py")] if parts else []) + [target / "__init__.py"]


def py_resolve(roots: list[Path], parts: list[str], repo: Path) -> str | None:
    for root in roots:
        for candidate in py_candidates(root, parts):
            if candidate.is_file() and inside(candidate, repo):
                return rel(candidate, repo)
    return None


def scan_py(text: str, file: Path, repo: Path, src_roots: list[Path]) -> dict:
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        return {"declarations": [], "imports": [], "reexport_only": False,
                "parse_error": f"第 {exc.lineno} 行語法錯誤:{exc.msg}"}
    absolute_roots = src_roots + [repo]
    declarations = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef):
            continue
        bases = [b for b in (py_name(base) for base in node.bases) if b and b != "object"]
        metaclass = next((py_name(k.value) for k in node.keywords if k.arg == "metaclass"), "")
        has_abstract_method = any(
            py_name(d.func if isinstance(d, ast.Call) else d) in PY_ABSTRACT_DECORATORS
            for item in node.body if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
            for d in item.decorator_list
        )
        if "Protocol" in bases:
            kind = "interface"
        elif PY_ENUM_BASES & set(bases):
            kind = "enum"
        elif PY_ABSTRACT_BASES & set(bases) or metaclass == "ABCMeta" or has_abstract_method:
            kind = "abstract"
        else:
            kind = "class"
        declarations.append({"name": node.name, "kind": kind, "line": node.lineno, "bases": bases})
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            declarations.append({"name": node.name, "kind": "function", "line": node.lineno, "bases": []})
    declarations.sort(key=lambda d: d["line"])

    imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append({"raw": alias.name, "line": node.lineno,
                                "resolved": py_resolve(absolute_roots, alias.name.split("."), repo)})
        elif isinstance(node, ast.ImportFrom):
            parts = node.module.split(".") if node.module else []
            raw = "." * node.level + (node.module or "")
            if node.level:
                base = file.parent
                for _ in range(node.level - 1):
                    base = base.parent
                roots = [base]
            else:
                roots = absolute_roots
            submodules = []
            for alias in node.names:
                if alias.name == "*":
                    continue
                found = py_resolve(roots, parts + [alias.name], repo)
                if found and found not in submodules:
                    submodules.append(found)
            if submodules:
                imports += [{"raw": raw, "line": node.lineno, "resolved": s} for s in submodules]
            else:
                imports.append({"raw": raw, "line": node.lineno, "resolved": py_resolve(roots, parts, repo)})
    imports.sort(key=lambda d: d["line"])

    def shell_statement(stmt: ast.stmt) -> bool:
        if isinstance(stmt, (ast.Import, ast.ImportFrom)):
            return True
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant) and isinstance(stmt.value.value, str):
            return True
        if isinstance(stmt, (ast.Assign, ast.AnnAssign)):
            targets = stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target]
            return all(isinstance(t, ast.Name) and t.id == "__all__" for t in targets)
        return False

    reexport_only = bool(imports) and all(shell_statement(s) for s in tree.body)
    return {"declarations": declarations, "imports": imports, "reexport_only": reexport_only}


# ---------------------------------------------------------------- c/cpp

def blank_preprocessor(code: str) -> str:
    out, continued = [], False
    for line in code.split("\n"):
        if continued or line.lstrip().startswith("#"):
            continued = line.rstrip().endswith("\\")
            out.append(" " * len(line))
        else:
            out.append(line)
    return "\n".join(out)


def blank_templates(code: str) -> str:
    """把 template<...> 換成空白,免得 `template <class T>` 被認成類別。"""
    chars = list(code)
    for m in re.finditer(r"\btemplate\s*<", code):
        depth, j = 1, m.end()
        while j < len(code) and depth:
            depth += {"<": 1, ">": -1}.get(code[j], 0)
            j += 1
        for k in range(m.start(), j):
            if chars[k] != "\n":
                chars[k] = " "
    return "".join(chars)


def scan_cpp(text: str, file: Path, repo: Path, src_roots: list[Path]) -> dict:
    no_comment, code = mask(text, "'\"")
    code = blank_templates(blank_preprocessor(code))
    index = LineIndex(text)
    blocks, _ = brace_blocks(code, CPP_TRANSPARENT)
    declarations = []
    for block in blocks:
        header, start = block["header"], block["header_start"]
        if header.rstrip().endswith("="):
            continue
        m = CPP_ENUM.search(header)
        if m:
            declarations.append({"name": m.group(1), "kind": "enum", "line": index.line(start + m.start(1)), "bases": []})
            continue
        m = CPP_RECORD.search(strip_angles(header))
        if m:
            head = m.group(3)
            split = re.search(r"(?<!:):(?!:)", head)
            names_part, bases_part = (head[:split.start()], head[split.end():]) if split else (head, "")
            names = re.findall(r"\w+", re.sub(r"\bfinal\b", " ", names_part))
            name = names[-1] if names else ""
            line = index.line(block["open"])
            if name:
                found = re.search(rf"\b{re.escape(name)}\b", header)
                line = index.line(start + found.start()) if found else line
            elif m.group(1):
                after = re.match(r"\s*(\w+)\s*;", code[block["close"] + 1:])
                name = after.group(1) if after else ""
                line = index.line(block["close"] + 1 + after.start(1)) if after else line
            if not name:
                continue
            body = code[block["open"] + 1:block["close"]]
            abstract = bool(re.search(r"=\s*0\s*;", body))
            kind = "abstract" if abstract else ("struct" if m.group(2) == "struct" else "class")
            declarations.append({"name": name, "kind": kind, "line": line,
                                 "bases": split_bases(bases_part) if bases_part.strip() else []})
            continue
        if block["depth"] != 0:
            continue
        m = CPP_FUNCTION.search(header)
        if m and m.group(1) not in CPP_KEYWORDS and not m.group(1).startswith("~"):
            before = header[:m.start(1)].rstrip()
            if before and re.search(r"[\w*&>]$", before):
                declarations.append({"name": m.group(1), "kind": "function", "line": index.line(start + m.start(1)), "bases": []})
    declarations.sort(key=lambda d: d["line"])

    imports = []
    for m in CPP_INCLUDE.finditer(no_comment):
        roots = ([file.parent] if m.group(1) == '"' else []) + src_roots
        resolved = None
        for root in roots:
            candidate = Path(os.path.normpath(root / m.group(2)))
            if candidate.is_file() and inside(candidate, repo):
                resolved = rel(candidate, repo)
                break
        if m.group(1) == "<" and resolved is None:
            continue
        imports.append({"raw": m.group(2), "line": index.line(m.start()), "resolved": resolved})

    meaningful = [line for line in no_comment.split("\n") if line.strip()]
    reexport_only = bool(imports) and all(CPP_SHELL_LINE.match(line) for line in meaningful)
    return {"declarations": declarations, "imports": imports, "reexport_only": reexport_only}


SCANNERS = {"ts": scan_ts, "py": scan_py, "cpp": scan_cpp}


# ---------------------------------------------------------------- 走訪與組裝

def walk(root: Path):
    if root.is_file():
        yield root
        return
    for current, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
        for name in sorted(names):
            yield Path(current) / name


def module_of(path: str, module_paths: list[tuple[str, str]]) -> str | None:
    for module_id, prefix in module_paths:
        if path == prefix or path.startswith(prefix + "/") or prefix == "":
            return module_id
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--design", required=True, type=Path, help="設計文件的路徑(specs/truth/design/<端點>.md),從 §5.1 取模組的程式位置")
    parser.add_argument("--repo", required=True, type=Path, help="專案根目錄;§5.1 的程式位置與 --src 都相對它")
    parser.add_argument("--src", action="append", default=[],
                        help="產品碼根目錄,相對 --repo,可重複;在它底下卻不在任何模組路徑的檔歸到 outside,也是絕對 import 的搜尋起點")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    if not args.repo.is_dir():
        fail(f"找不到專案根目錄 {args.repo};--repo 要給專案的根目錄。")
    repo = args.repo.resolve()
    modules = read_modules(args.design)
    if not modules:
        fail(f"設計文件 {args.design} 的 §5.1 模組表沒有任何 `模N` 列。")

    src_roots = []
    for src in args.src:
        root = repo / normalize_path(src)
        if not root.is_dir():
            fail(f"--src {src} 在 {repo} 底下不是資料夾;--src 要給相對 --repo 的產品碼根目錄。")
        src_roots.append(root.resolve())

    module_paths = sorted(((m, p) for m, info in modules.items() for p in info["paths"]), key=lambda x: -len(x[1]))
    roots: list[Path] = []
    for module_id, info in modules.items():
        info["missing_paths"] = [p for p in info["paths"] if not (repo / p).exists()]
        info["files"] = []
        for p in info["missing_paths"]:
            print(f"警告: {module_id} 的程式位置 {p} 在 {repo} 底下不存在", file=sys.stderr)
        roots += [repo / p for p in info["paths"] if (repo / p).exists()]
    roots += src_roots

    paths: set[str] = set()
    for root in roots:
        for path in walk(root):
            if path.is_file():
                paths.add(rel(path, repo))

    files: dict[str, dict] = {}
    unsupported = []
    for path in sorted(paths):
        name = Path(path).name
        suffix = Path(path).suffix.lower()
        if name.startswith(".") or not suffix or suffix in NON_SOURCE_SUFFIXES:
            continue
        language = LANGUAGES.get(suffix)
        if language is None:
            unsupported.append(path)
            continue
        text = (repo / path).read_text(encoding="utf-8", errors="replace")
        module = module_of(path, module_paths) or "outside"
        files[path] = {"module": module, "language": language, **SCANNERS[language](text, repo / path, repo, src_roots)}
        if module != "outside":
            modules[module]["files"].append(path)

    edges = []
    for path, info in files.items():
        for item in info["imports"]:
            target = item["resolved"]
            if not target:
                continue
            target_module = files[target]["module"] if target in files else (module_of(target, module_paths) or "outside")
            if target_module != info["module"]:
                edges.append({"from": info["module"], "to": target_module, "file": path, "line": item["line"], "target": target})

    result = {
        "design": str(args.design),
        "repo": str(repo),
        "src": [rel(r, repo) for r in src_roots],
        "modules": modules,
        "files": files,
        "edges": edges,
        "outside_module_files": [p for p, info in files.items() if info["module"] == "outside"],
        "unsupported": unsupported,
    }
    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    print(f"掃描了 {len(files)} 個檔,{len(edges)} 條模組間的 import", file=sys.stderr)
    if unsupported:
        print("錯誤: 不支援的副檔名(第一版只支援 ts/js、py、c/cpp;要加語言,連 ci/fixtures/design-verify/ 的素材一起加):", file=sys.stderr)
        for path in unsupported:
            print(f"  {path}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
