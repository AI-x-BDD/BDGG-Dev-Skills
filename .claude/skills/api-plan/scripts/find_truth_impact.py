# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""找出改一個 Truth 元素會連帶影響到哪些既有的 Feature File Rule,並標出它們在不在這次 Plan 的範圍內。

用途:owner(dsl-refine、api-plan、data-plan、technical-research)在寫 Truth 之前,用 --element 查「改這個元素會碰到誰」;
tasks 用 --from-changes 把 Plan 的 truth-changes.md 每一列都查一次。兩者擇一。元素寫法和 truth-changes.md 的「Truth 檔|元素」相同,
Truth 檔相對於 specs/truth,例如 `features/backend/dsl.md|共用定義「聊天訊息」`、`contracts/game.asyncapi.yaml|operations.receiveChat`。
--element 可以在最後再加一段 `|DELETE`(或 ADD、MODIFY)寫出動作;沒寫時 action 為 null。

追蹤方式(啟發式,每個命中的 via 寫出走過的路):
- dsl.md 的句型:句型表「用到它的案例」欄的案例 ID(不帶 @)→ Feature File 裡帶 `@<案例ID>` 的 Example → 它所屬的 Rule;
  另外把每個 Feature File 的步驟和句型比對(`"{x}"` 對任一段雙引號字串、裸的 `{x}` 對任意文字),對得上的也算。
- 共用定義、列舉值、情境結束檢查:dsl.md 裡哪些句型的整列(句型、參數、Data Table、預設參數、測試撰寫語意)提到它的名稱,再走句型 → 案例;
  共用定義與介面 token 多走一層:提到它的其他共用定義,再找提到那些定義的句型。列舉值另外直接搜 Feature File 步驟裡的 `"<值>"`
  與 Data Table、Examples 表裡等於值的格子;列舉值只經由句型語意命中的 Example 標「可能波及」(用到那個句型不代表用到這個值),
  照樣放進 hits(tasks 靠它找要跟著改的 Step Definition)。情境結束檢查的章節開頭寫了「一律執行」時,這個端點每一個非單元情境
  (When 對到的句型語意不含「不用伺服器」)都算命中。
- 契約、DBML、techstack 元素:各端點 dsl.md「介面來源」表中,依據欄同時提到該 Truth 檔檔名與元素末段名稱
  (`operations.receiveChat` → receiveChat、`components.schemas.Error` → Error、`Table rooms.rematch_count` → rooms、
  `一覽列「behave」` → behave;依據寫 `send*` 這類萬用字元時以前綴比對)的列 → 該列介面項目欄裡反引號包住的 token
  (`{ t: "chat", text }` 取 chat、`tripleUsed: {…}` 取 tripleUsed、含 / 或 . 的整段原樣)→ 提到這些 token 的句型 → 案例。
  元素是 (整個檔) 時,依據提到檔名的列都算。
- Feature File 的 Rule:只有 DELETE 才追蹤:被刪 Rule(工作目錄裡已刪掉時改讀分支起點的版本)的步驟對到的句型,
  還被哪些其他 Rule 使用,以句型為單位寫進元素的 shared_sentences(告訴 tasks 哪些 Step Definition 要留著),不放進 hits。
  MODIFY、ADD 的 Rule 不產生命中。Feature File 整個檔 DELETE 時對它的每一條 Rule 都這樣查。
- 反方向(Feature File 的 Rule 是 MODIFY 或 DELETE 時):那條 Rule 改之前(分支起點那一版,用舊標題;讀不到才讀工作目錄)
  依賴 dsl.md 的哪些定義,寫進元素的 depends_on:步驟對到的句型、步驟裡出現的列舉值(依句型參數或 Data Table 欄標的列舉型別,
  Scenario Outline 取 Examples 表的值)、這些句型整列直接提到的共用定義、以雙引號或「」寫出的列舉值、提到的情境結束檢查編號,
  以及寫明「一律執行」的每一項情境結束檢查。dsl-refine 拿它逐項判讀「這個定義在這次的新行為下還成立嗎」。

- dsl.md 已經刪掉的定義(句型、列舉值、共用定義、情境結束檢查在工作目錄的 dsl.md 找不到,分支起點那一版有):改讀分支起點那一版,
  寫進元素的 removed:{kind, name, base_users: [{feature, rule}]},base_users 是分支起點那一版用到它的 Rule,
  給 tasks 找「照這個定義寫的既有 Step Definition」用;工作目錄裡還對得上它的步驟(已刪掉的句型、列舉值)照樣放進 hits。
- 孤兒句型(Feature File 的 Rule 是 MODIFY 或 DELETE 時):那條 Rule 改之前(分支起點那一版)的步驟對到的句型
  (先對分支起點那一版的 dsl.md,讀不到才對工作目錄的),工作目錄裡這個端點已經沒有任何步驟對得上的,寫進元素的 orphan_sentences;
  它的 Step Definition 沒有人用了,tasks 要排 🗑 移除。

動作是 ADD 的元素不追蹤(新增的元素沒有既有的使用者),hits 為空陣列。
設計文件(design/**)的元素不追蹤:Feature File 不經 dsl.md 用到它,實作照 tasks.md 的 📎 讀它;hits 為空陣列,不算追不到。

kind:只有來源是 features/**(dsl.md 的定義、Feature File 的 Rule)而且是直接引用(句型本身、它的案例或步驟、句型的語意
直接提到該元素(列舉值除外)、步驟或表格裡直接出現列舉值、情境結束檢查寫明一律執行)才是「定義改變」;多走一層定義才到的、
列舉值只經由句型語意提到它才到的,標「可能波及」。
來源是契約(contracts/**)、DBML(data/**)、techstack.md 的命中一律是「可能波及」:Feature File 只經由 dsl.md 的句型看到這些介面,
介面真的改了句型的意思時,dsl-refine 必須 MODIFY 那個句型,清單裡那一列才是精準的觸發點;這裡列出的只是要回頭確認的候選。
同一條 Rule 有任一條直接的路就算「定義改變」,via 裡間接的那幾條路前面標〔可能波及〕。

scope:命中的 (Feature File, Rule) 是 spec.md 某條 CH 的目標(`- **CH-001**(MODIFY)`backend/x.feature` Rule「標題」:`)、
已登記在 truth-changes.md(該 Rule 或該檔的 (整個檔)),或在分支起點(spec.md 的 `**分支起點**:`<sha>``)那一版還不存在,
就是「CH 範圍內」,否則是「超出」。spec.md 沒有分支起點、或 --element 模式下沒有 truth-changes.md 時照樣執行,少掉的那一項判斷不做,
並在 stderr 與 notes 說明。

輸出:stdout 一份 JSON:{plan, repo, base, mode, notes, elements: [{truth_file, element, action, hits: [{feature, rule, example_tags, via,
kind, scope, scope_reason, ch}], shared_sentences: [{sentence, used_by: [{feature, rule}]}], orphan_sentences: [句型],
depends_on: [{kind(句型/列舉值/共用定義/情境結束檢查), dsl, name(truth-changes.md 的元素寫法), via}], removed, unresolved, notes}],
summary: {elements, hits, definition_changed, possible, out_of_scope, in_scope, shared_sentences, depends_on, unresolved, by_file, possible_files,
orphan_sentences, removed_definitions, unresolved_items, new_sentences}}。
out_of_scope、in_scope 只算 kind 為「定義改變」的命中;possible 是「可能波及」的命中數。
by_file:kind 為「定義改變」的命中,依「Feature File × 來源元素」彙總成 [{feature, source: {truth_file, element}, rules: [...], scope, listed}]
(有任一條超出即「超出」)。所在 Feature File 沒有出現在 truth-changes.md 的命中全部都算(listed 為 false);所在檔在清單裡時,
只算清單沒有登記的 Rule(那個檔沒有 (整個檔) 的列,也沒有一列 Rule 的新標題或原標題是它),listed 為 true:
清單登記的 Rule 由它自己那一列負責,同一個檔裡沒登記的既有 Rule 一樣要判讀。
possible_files:kind 為「可能波及」、所在檔不在清單的 Feature File 路徑(去重排序)。
orphan_sentences:[{feature, element, sentence}],每一項是一條 MODIFY 或 DELETE 的 Rule 留下的孤兒句型;
removed_definitions:[{truth_file, element, base_users}],每一項是 dsl.md 已經刪掉、從分支起點讀回的定義;
unresolved_items:[{truth_file, element, action, reason}],每一項是追不到的元素。
new_sentences:[{endpoint, type, sentence, users}],每一項是工作目錄的 dsl.md 有、分支起點那一版沒有的句型(沒有分支起點時是空的),
users 是這個端點裡有步驟對得上它的 Feature File(去重排序);tasks 把它的 Step Definition 排在同一條車道第一個用到它的 phase。
這幾項是 tasks 排任務與 check_tasks.py 核對的依據。
unresolved 是元素在 dsl.md(工作目錄與分支起點)或介面來源都找不到時的說明(找得到時為 null)。正常 exit 0;參數或檔案錯誤 exit 2。

已知限制:比對是字面的,dsl.md 用不同說法提到同一件事時追不到;名稱很短或很常見(例如列舉值「房主」、token `message`)時會多報;
一層之外的間接引用(定義引用定義再引用定義)不追;「用到它的案例」欄過期時,步驟比對會補上一部分,但案例 ID 對不到的會列在 notes;
只看 Rule 標題判斷是否同一條 Rule,標題改了視為新的 Rule。
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

COLUMNS = ["Truth 檔", "元素", "動作", "登記者", "依據"]
ACTIONS = ["ADD", "MODIFY", "DELETE"]
BASE = re.compile(r"^\*\*分支起點\*\*:`([0-9a-f]{7,40})`\s*$")
CHANGE = re.compile(r"^- \*\*CH-(\d{3})\*\*\((.*?)\)`(.*?)` Rule「(.*)」:")
WHOLE_FILE = "(整個檔)"
KIND_DEF = "定義改變"
KIND_MAYBE = "可能波及"
IN_SCOPE = "CH 範圍內"
OUT_SCOPE = "超出"
UNIT_MARK = "不用伺服器"

KEYWORDS = {
    "feature": ["Feature", "Business Need", "Ability", "功能"],
    "rule": ["Rule", "規則"],
    "background": ["Background", "背景"],
    "scenario": ["Scenario Outline", "Scenario Template", "Scenario", "Example", "場景大綱", "劇本大綱", "場景", "劇本"],
    "examples": ["Examples", "Scenarios", "例子"],
}
STEP_WORDS = {
    "Given": "Given", "When": "When", "Then": "Then", "And": None, "But": None, "*": None,
    "假如": "Given", "假設": "Given", "假定": "Given", "當": "When", "那麼": "Then",
    "而且": None, "並且": None, "同時": None, "但是": None,
}
NON_CASE_TAG = re.compile(r"-(?:FR|NFR|SC)-\d+$|-R\d+$")


def fail(message: str) -> None:
    print(f"錯誤: {message}", file=sys.stderr)
    sys.exit(2)


def cells(line: str) -> list[str]:
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), "-c", "core.quotepath=false", *args], capture_output=True, text=True, encoding="utf-8")


def mentions(text: str, term: str) -> bool:
    """term 是英數識別字時要求前後不接英數、底線、連字號(chat 不會對到 chatted、#chat-log),其餘用子字串比對。"""
    if not term:
        return False
    if re.fullmatch(r"[A-Za-z0-9_]+", term):
        return re.search(rf"(?<![A-Za-z0-9_#-]){re.escape(term)}(?![A-Za-z0-9_-])", text) is not None
    return term in text


# ---------- Feature File ----------

def parse_feature(text: str, path: str) -> list[dict]:
    """把一份 Feature File 拆成 Example 清單:{feature, rule, name, tags, steps: [(type, text, table)], cells, outline}。
    table 是步驟底下 Data Table 的列(沒有時為 None);outline 是 Examples 表「欄名 → 各列的值」;Background 的步驟併進每個 Example。"""
    examples: list[dict] = []
    tags: list[str] = []
    rule = None
    feature_bg: list[tuple[str, str]] = []
    rule_bg: list[tuple[str, str]] = []
    target = None  # "feature_bg" | "rule_bg" | dict(example)
    last_type = "Given"
    in_doc = None
    last_step = None
    examples_header: list[str] | None = None
    in_examples = False
    for raw in text.splitlines():
        line = raw.strip()
        if in_doc:
            if line.startswith(in_doc):
                in_doc = None
            continue
        if line.startswith('"""') or line.startswith("```"):
            in_doc = line[:3]
            continue
        if not line or line.startswith("#"):
            continue
        if line.startswith("@"):
            tags += [t[1:] for t in line.split() if t.startswith("@")]
            continue
        kind, title = None, None
        for k, words in KEYWORDS.items():
            for w in words:
                if line.startswith(w) and line[len(w):].lstrip().startswith(":"):
                    kind, title = k, line[len(w):].lstrip()[1:].strip()
                    break
            if kind:
                break
        if kind == "feature":
            tags = []
            continue
        if kind == "rule":
            rule, rule_bg, target, tags = title, [], None, []
            continue
        if kind == "background":
            target = "rule_bg" if rule is not None else "feature_bg"
            last_type, tags = "Given", []
            continue
        if kind == "scenario":
            target = {"feature": path, "rule": rule, "name": title, "tags": tags, "steps": list(feature_bg) + list(rule_bg), "cells": [], "outline": {}}
            examples.append(target)
            last_type, tags, last_step, in_examples = "Given", [], None, False
            continue
        if kind == "examples":
            if isinstance(target, dict):
                target["tags"] = target["tags"] + tags
            tags, in_examples, examples_header, last_step = [], True, None, None
            continue
        if line.startswith("|"):
            row = cells(line)
            if isinstance(target, dict):
                target["cells"] += [c for c in row if c]
            if in_examples and isinstance(target, dict):
                if examples_header is None:
                    examples_header = row
                else:
                    for name, value in zip(examples_header, row):
                        target["outline"].setdefault(name, []).append(value)
            elif last_step is not None:
                last_step[2].append(row)
            continue
        for word, step_type in STEP_WORDS.items():
            if line.startswith(word) and (not word.isascii() or line[len(word):len(word) + 1] == " "):
                rest = line[len(word):].strip()
                last_type = step_type or last_type
                step = (last_type, rest, [])
                last_step = step
                if target == "feature_bg":
                    feature_bg.append(step)
                elif target == "rule_bg":
                    rule_bg.append(step)
                elif isinstance(target, dict):
                    target["steps"].append(step)
                break
    return examples


def rule_titles(text: str) -> set[str]:
    return {e["rule"] for e in parse_feature(text, "") if e["rule"] is not None} | {
        m.group(1).strip() for m in re.finditer(r"^\s*(?:Rule|規則)\s*:(.*)$", text, re.M)}


# ---------- dsl.md ----------

def parse_dsl(text: str) -> dict:
    """讀 dsl.md 的表格:句型(Given/When/Then)、共用定義、情境結束檢查、列舉值、介面來源。"""
    sections: dict[str, dict] = {}
    current = None
    for line in text.splitlines():
        if line.startswith("## "):
            current = {"intro": [], "rows": [], "header": None}
            sections[line[3:].strip()] = current
            continue
        if current is None or line.startswith("### "):
            continue
        if line.strip().startswith("|"):
            row = cells(line)
            if all(set(c) <= set("-: ") for c in row):
                continue
            if current["header"] is None:
                current["header"] = row
            else:
                current["rows"].append(dict(zip(current["header"], row)))
        elif current["header"] is None:
            current["intro"].append(line)

    sentences = []
    for name, sec in sections.items():
        if not name.endswith("句型") or not sec["header"] or "句型" not in sec["header"]:
            continue
        step_type = name.split()[0]
        for row in sec["rows"]:
            sentence = row.get("句型", "").strip("`")
            cases = [c.strip().lstrip("@") for c in re.split(r"[、,]", row.get("用到它的案例", "")) if c.strip()]
            body = " ".join(v for k, v in row.items() if k != "用到它的案例")
            sentences.append({"type": step_type, "text": sentence, "cases": cases, "body": body,
                              "semantics": row.get("測試撰寫語意", ""), "regex": sentence_regex(sentence),
                              "capture": sentence_capture(sentence),
                              "enum_params": dict(ENUM_PARAM.findall(row.get("Gherkin 參數", ""))),
                              "enum_columns": dict(ENUM_PARAM.findall(row.get("Data Table", "")))})

    def table(name: str) -> dict:
        return sections.get(name, {"intro": [], "rows": [], "header": None})

    return {"sentences": sentences, "definitions": table("共用定義")["rows"], "checks": table("情境結束檢查"),
            "enums": table("列舉值")["rows"], "sources": table("介面來源")["rows"]}


def sentence_regex(sentence: str) -> re.Pattern:
    parts = re.split(r'("\{[^}]*\}"|\{[^}]*\})', sentence)
    out = "".join('"[^"]*"' if p.startswith('"{') else ".+?" if p.startswith("{") else re.escape(p) for p in parts)
    return re.compile(rf"^{out}$")


ENUM_PARAM = re.compile(r"`([^`]+)`(?:\([^)]*\))?:列舉\(([^)]+)\)")


def sentence_capture(sentence: str) -> tuple[re.Pattern, dict[str, str]]:
    """和 sentence_regex 相同,但每個參數各是一個群組;回傳 (regex, 群組名 → 參數名)。"""
    parts = re.split(r'("\{[^}]*\}"|\{[^}]*\})', sentence)
    names: dict[str, str] = {}
    out = []
    for p in parts:
        if p.startswith('"{') or p.startswith("{"):
            group = f"p{len(names)}"
            names[group] = p.strip('"')[1:-1]
            out.append(f'"(?P<{group}>[^"]*)"' if p.startswith('"') else f"(?P<{group}>.+?)")
        else:
            out.append(re.escape(p))
    return re.compile(rf"^{''.join(out)}$"), names


def step_sentences(dsl: dict, step: tuple) -> list[dict]:
    return [s for s in dsl["sentences"] if s["type"] == step[0] and s["regex"].match(step[1])]


# ---------- 專案 ----------

class Project:
    def __init__(self, repo: Path, base: str | None):
        self.repo, self.base = repo, base
        self.truth = repo / "specs" / "truth"
        self._base_cache: dict[str, str | None] = {}
        self._base_endpoints: dict[str, dict | None] = {}
        self.endpoints: dict[str, dict] = {}
        features_dir = self.truth / "features"
        for dsl_path in sorted(features_dir.glob("*/dsl.md")):
            ep = dsl_path.parent
            examples = []
            for f in sorted(ep.rglob("*.feature")):
                rel = f.relative_to(self.truth).as_posix()
                examples += parse_feature(f.read_text(encoding="utf-8"), rel)
            self.endpoints[ep.relative_to(self.truth).as_posix()] = {
                "dsl": parse_dsl(dsl_path.read_text(encoding="utf-8")), "examples": examples}

    def base_text(self, rel: str) -> str | None:
        if self.base is None:
            return None
        if rel not in self._base_cache:
            done = git(self.repo, "show", f"{self.base}:specs/truth/{rel}")
            self._base_cache[rel] = done.stdout if done.returncode == 0 else None
        return self._base_cache[rel]


    def base_endpoint(self, key: str) -> dict | None:
        """分支起點那一版的端點(dsl.md 與底下每個 Feature File 的 Example);沒有分支起點或那一版沒有 dsl.md 時回傳 None。"""
        if self.base is None:
            return None
        if key not in self._base_endpoints:
            dsl_text = self.base_text(f"{key}/dsl.md")
            endpoint = None
            if dsl_text is not None:
                listing = git(self.repo, "ls-tree", "-r", "--name-only", self.base, f"specs/truth/{key}/")
                examples = []
                for line in sorted(listing.stdout.splitlines()):
                    if line.endswith(".feature"):
                        rel = line[len("specs/truth/"):]
                        examples += parse_feature(self.base_text(rel) or "", rel)
                endpoint = {"dsl": parse_dsl(dsl_text), "examples": examples}
            self._base_endpoints[key] = endpoint
        return self._base_endpoints[key]


def example_ids(example: dict) -> list[str]:
    return [t for t in example["tags"] if not NON_CASE_TAG.search(t)]


class Hits:
    """依 (feature, rule) 合併命中:任一條路是直接引用就是「定義改變」,否則「可能波及」;via 去重後以「;」串起來,間接的路標〔可能波及〕。"""

    def __init__(self):
        self.items: dict[tuple, dict] = {}

    def add(self, example: dict, via: str, kind: str) -> None:
        key = (example["feature"], example["rule"])
        hit = self.items.setdefault(key, {"feature": example["feature"], "rule": example["rule"], "example_tags": [], "via": [], "kind": kind})
        if kind == KIND_DEF:
            hit["kind"] = KIND_DEF
        else:
            via = f"〔可能波及〕{via}"
        for tag in example_ids(example):
            if tag not in hit["example_tags"]:
                hit["example_tags"].append(tag)
        if via not in hit["via"]:
            hit["via"].append(via)


def sentence_examples(endpoint: dict, sentence: dict, notes=None) -> list[tuple[dict, list[str]]]:
    """句型 → 案例:「用到它的案例」欄的案例 ID,加上步驟對得上這個句型的 Example;回傳 (Example, 是哪一種或兩種都有)。"""
    sources: dict[int, tuple[dict, list[str]]] = {}
    for case in sentence["cases"]:
        tagged = [ex for ex in endpoint["examples"] if case in ex["tags"]]
        if not tagged and notes is not None:
            notes.append(f"句型 `{sentence['text']}` 的「用到它的案例」{case} 在 Feature File 找不到 @{case}")
        for ex in tagged:
            sources.setdefault(id(ex), (ex, []))[1].append("用到它的案例")
    for ex in endpoint["examples"]:
        if any(st[0] == sentence["type"] and sentence["regex"].match(st[1]) for st in ex["steps"]):
            sources.setdefault(id(ex), (ex, []))[1].append("步驟比對")
    return list(sources.values())


def hit_sentence(hits: Hits, endpoint: dict, sentence: dict, prefix: str, kind: str = KIND_DEF, notes=None) -> None:
    for ex, how in sentence_examples(endpoint, sentence, notes):
        hits.add(ex, f"{prefix}句型 `{sentence['text']}`({'、'.join(dict.fromkeys(how))})", kind)


def sentences_mentioning(dsl: dict, term: str, hop: bool) -> list[tuple[dict, str, str]]:
    """提到 term 的句型(定義改變);hop 時再多走一層:提到 term 的共用定義,再找提到那些定義名稱的句型(可能波及)。"""
    out = [(s, f"句型的語意提到「{term}」→ ", KIND_DEF) for s in dsl["sentences"] if mentions(s["body"], term)]
    if hop:
        for d in dsl["definitions"]:
            name = d.get("詞", "")
            if name and name != term and mentions(d.get("意思", ""), term):
                out += [(s, f"共用定義「{name}」提到「{term}」→ 句型的語意提到「{name}」→ ", KIND_MAYBE) for s in dsl["sentences"] if mentions(s["body"], name)]
    return out


# ---------- 各類元素 ----------

def users_of(found: list) -> list[dict]:
    """Example 清單 → 去重排序的 [{feature, rule}]。"""
    keys = {(ex["feature"], ex["rule"]) for ex in found}
    return [{"feature": f, "rule": r} for f, r in sorted(keys, key=lambda k: (k[0], k[1] or ""))]


def trace_removed(project: Project, endpoint_key: str, endpoint: dict, what: str, name: str, hits: Hits) -> list[dict] | None:
    """工作目錄的 dsl.md 找不到的定義改讀分支起點那一版:回傳那一版用到它的 Rule(base_users);那一版也沒有時回傳 None。
    工作目錄裡還對得上已刪掉的句型或列舉值的步驟放進 hits(Truth 還有人在用被刪掉的定義)。"""
    old = project.base_endpoint(endpoint_key)
    if old is None:
        return None
    dsl = old["dsl"]
    if what == "句型":
        sentence = next((s for s in dsl["sentences"] if s["text"] == name.strip("`")), None)
        if sentence is None:
            return None
        for ex in endpoint["examples"]:
            if any(st[0] == sentence["type"] and sentence["regex"].match(st[1]) for st in ex["steps"]):
                hits.add(ex, f"步驟還對得上已刪掉的句型 `{sentence['text']}`", KIND_DEF)
        return users_of([ex for ex, _ in sentence_examples(old, sentence)])
    if what == "共用定義":
        if not any(d.get("詞") == name for d in dsl["definitions"]):
            return None
        return users_of([ex for s, _, kind in sentences_mentioning(dsl, name, hop=False) for ex, _ in sentence_examples(old, s)])
    if what == "列舉值":
        param, _, value = name.partition("/")
        if not value or not any(r.get("參數") == param and r.get("值") == value for r in dsl["enums"]):
            return None

        def uses(ex: dict) -> bool:
            return any(f'"{value}"' in st[1] for st in ex["steps"]) or value in ex["cells"]

        for ex in endpoint["examples"]:
            if uses(ex):
                hits.add(ex, f"步驟或表格裡還有已刪掉的列舉值 \"{value}\"", KIND_DEF)
        return users_of([ex for ex in old["examples"] if uses(ex)])
    row = next((r for r in dsl["checks"]["rows"] if name in (r.get("#"), r.get("檢查"))), None)
    if row is None:
        return None
    found = [ex for term in {row.get("#", ""), row.get("檢查", "")} - {""}
             for s, _, kind in sentences_mentioning(dsl, term, hop=False) for ex, _ in sentence_examples(old, s)]
    return users_of(found)


def trace_dsl(project: Project, endpoint_key: str, element: str, hits: Hits, notes: list[str], removed: list[dict] | None = None) -> str | None:
    endpoint = project.endpoints.get(endpoint_key)
    if endpoint is None:
        return f"specs/truth/{endpoint_key}/dsl.md 不存在,找不到這個端點的句型"
    dsl = endpoint["dsl"]
    m = re.fullmatch(r"(?:(?:Given|When|Then) )?(句型|列舉值|共用定義|情境結束檢查)「(.*)」", element)
    if element == WHOLE_FILE:
        return "整份 dsl.md 的變動不逐條追蹤;改成登記具體的元素(句型「…」、共用定義「…」、列舉值「…」、情境結束檢查「…」)再查"
    if not m:
        return f"不追蹤 dsl.md 的元素「{element}」;支援 句型「…」(可加 Given/When/Then 前綴)、列舉值「參數/值」、共用定義「…」、情境結束檢查「…」"
    what, name = m.groups()

    def gone() -> bool:
        """工作目錄找不到時改讀分支起點;讀得到就記進 removed,這個元素算找到了。"""
        users = trace_removed(project, endpoint_key, endpoint, what, name, hits) if removed is not None else None
        if users is None:
            return False
        removed.append({"kind": what, "name": element, "base_users": users})
        notes.append("工作目錄的 dsl.md 已經沒有這個定義,改讀分支起點那一版")
        return True

    if what == "句型":
        sentence = next((s for s in dsl["sentences"] if s["text"] == name.strip("`")), None)
        if sentence is None:
            if gone():
                return None
            return f"dsl.md 的句型表裡沒有 `{name}`;句型要和表格「句型」欄完全相同(含雙引號與 {{參數}})"
        hit_sentence(hits, endpoint, sentence, "", notes=notes)
    elif what == "共用定義":
        if not any(d.get("詞") == name for d in dsl["definitions"]):
            if gone():
                return None
            return f"dsl.md 的「共用定義」表沒有「{name}」這個詞"
        for sentence, via, kind in sentences_mentioning(dsl, name, hop=True):
            hit_sentence(hits, endpoint, sentence, via, kind, notes=notes)
    elif what == "列舉值":
        param, _, value = name.partition("/")
        if not value or not any(r.get("參數") == param and r.get("值") == value for r in dsl["enums"]):
            if gone():
                return None
            return f"dsl.md 的「列舉值」表沒有 參數「{param}」值「{value}」;寫成 列舉值「參數/值」"
        # 只經由句型語意提到這個值命中的 Example 不一定用到這個值,降為可能波及;步驟或表格裡真的出現這個值的才是定義改變
        for sentence, via, _ in sentences_mentioning(dsl, value, hop=False):
            hit_sentence(hits, endpoint, sentence, via, KIND_MAYBE, notes=notes)
        for ex in endpoint["examples"]:
            if any(f'"{value}"' in st[1] for st in ex["steps"]):
                hits.add(ex, f"步驟裡有 \"{value}\"", KIND_DEF)
            elif value in ex["cells"]:
                hits.add(ex, f"Data Table 或 Examples 表的格子是 {value}", KIND_DEF)
    else:
        row = next((r for r in dsl["checks"]["rows"] if name in (r.get("#"), r.get("檢查"))), None)
        if row is None:
            if gone():
                return None
            return f"dsl.md 的「情境結束檢查」表沒有「{name}」;寫編號(例如 E3)或檢查名稱"
        for term in {row.get("#", ""), row.get("檢查", "")} - {""}:
            for sentence, via, kind in sentences_mentioning(dsl, term, hop=True):
                hit_sentence(hits, endpoint, sentence, via, kind, notes=notes)
        if any("一律執行" in line for line in dsl["checks"]["intro"]):
            unit = [s for s in dsl["sentences"] if UNIT_MARK in s["semantics"]]
            for ex in endpoint["examples"]:
                if not any(s in unit for st in ex["steps"] for s in step_sentences(dsl, st)):
                    hits.add(ex, f"情境結束檢查 {row.get('#')} 每個非單元情境都一律執行", KIND_DEF)
    return None


def element_name(truth_file: str, element: str) -> str | None:
    """元素的末段名稱;外層的反引號拿掉。「」裡含反引號 token 時(一覽列「`src/room.ts` 的房間狀態」)取第一個 token。"""
    if element == WHOLE_FILE:
        return None
    element = element.strip().strip("`")
    m = re.search(r"「(.*)」", element)
    if m:
        inner = re.findall(r"`([^`]+)`", m.group(1))
        return inner[0] if inner else m.group(1)
    if truth_file.endswith(".dbml"):
        words = element.split()
        return (words[1] if len(words) > 1 else words[0]).split(".")[0]
    return element.split(".")[-1]


def token_keywords(cell: str) -> list[str]:
    """介面項目欄的反引號 token 轉成要搜尋的字。訊息形狀 `{ t: "chat", … }` 轉成帶雙引號的 "chat"(只對到 `t: "chat"` 這種寫法,
    不會對到快照的 `chat` 欄);同一格裡同名的裸 token(`chat` 訊息)也視為訊息。"""
    tokens = re.findall(r"`([^`]+)`", cell)
    messages = {m.group(1) for token in tokens if (m := re.match(r'^\{\s*t:\s*"(\w+)"', token))}
    out = []
    for token in tokens:
        m = re.match(r'^\{\s*t:\s*"(\w+)"', token)
        if m or token in messages:
            out.append(f'"{m.group(1) if m else token}"')
        elif "/" in token or "." in token:
            out.append(token)
        elif (m := re.match(r"[A-Za-z_]\w*", token)):
            out.append(m.group(0))
        else:
            out.append(token)
    return list(dict.fromkeys(out))


def basis_mentions(basis: str, name: str) -> str | None:
    """依據欄直接寫出 name 回 "direct";只以 `receive*` 這類萬用字元對到回 "wildcard";都沒有回 None。"""
    if mentions(basis, name):
        return "direct"
    wildcards = [w for w in re.findall(r"`([A-Za-z_]\w*\*)`", basis) if name.startswith(w[:-1])]
    return "wildcard" if wildcards else None


def trace_interface(project: Project, truth_file: str, element: str, hits: Hits, notes: list[str]) -> str | None:
    name = element_name(truth_file, element)
    filename = Path(truth_file).name
    matched = 0
    for key, endpoint in project.endpoints.items():
        dsl = endpoint["dsl"]
        for row in dsl["sources"]:
            basis = row.get("依據", "")
            how = "direct" if name is None else basis_mentions(basis, name)
            if filename not in basis or how is None:
                continue
            matched += 1
            item = row.get("介面項目", "")
            said = f"以萬用字元對到 {name}" if how == "wildcard" else f"提到 {name or filename}"
            label = f"{key}/dsl.md 介面來源「{item[:40]}{'…' if len(item) > 40 else ''}」的依據{said} → "
            keywords = token_keywords(item)
            if not keywords:
                notes.append(f"{label}介面項目欄沒有反引號 token,追不下去")
            for kw in keywords:
                for sentence, via, _ in sentences_mentioning(dsl, kw, hop=True):
                    # 來源是契約、DBML、techstack:一律可能波及,精準的觸發點是 dsl.md 句型的 MODIFY
                    hit_sentence(hits, endpoint, sentence, f"{label}token `{kw}` → {via}", KIND_MAYBE, notes=notes)
    if matched == 0:
        what = f"同時提到 {filename} 與 {name}" if name else f"提到 {filename}"
        return f"各端點 dsl.md 的「介面來源」表沒有依據欄{what}的列;這個元素目前沒有句型在用,或介面來源沒登記"
    return None


def rule_titles_of(element: str) -> tuple[str, str] | None:
    """`Rule「新標題」(原「舊標題」)` → (新標題, 舊標題);沒改標題時兩個相同;不是 Rule 的元素回傳 None。標題裡可以有「」。"""
    if not element.startswith("Rule「"):
        return None
    body = element[len("Rule「"):]
    if "」(原「" in body and body.endswith("」)"):
        cut = body.rindex("」(原「")
        return body[:cut], body[cut + len("」(原「"):-2]
    return (body[:-1], body[:-1]) if body.endswith("」") else None


def load_rule(project: Project, truth_file: str, element: str, base_first: bool, notes: list[str]) -> tuple[list[dict], str | None] | str:
    """讀出元素指到的 Rule 底下的 Example(整個檔時是全部),回傳 (Example 清單, 標題);找不到時回傳說明。
    base_first:先讀分支起點那一版(用舊標題),找不到再讀工作目錄(用新標題);否則反過來。"""
    titles = (None, None) if element == WHOLE_FILE else rule_titles_of(element)
    if titles is None:
        return f"看不懂 Feature File 的元素「{element}」;寫 Rule「標題」、Rule「新標題」(原「舊標題」)或 {WHOLE_FILE}"
    new, old = titles
    path = project.truth / truth_file

    def from_tree() -> list[dict]:
        found = parse_feature(path.read_text(encoding="utf-8"), truth_file) if path.is_file() else []
        return [ex for ex in found if new is None or ex["rule"] == new]

    def from_base() -> list[dict]:
        text = project.base_text(truth_file)
        found = parse_feature(text, truth_file) if text else []
        return [ex for ex in found if old is None or ex["rule"] == old]

    order = [("分支起點那一版", from_base), ("工作目錄", from_tree)]
    if not base_first:
        order.reverse()
    for i, (label, load) in enumerate(order):
        examples = load()
        if examples:
            if i == 1:
                notes.append(f"{order[0][0]}找不到這條 Rule,改讀{label}的步驟")
            return examples, new
    where = "工作目錄與分支起點" if project.base else "工作目錄(spec.md 沒有分支起點,無法讀舊版)"
    return f"{where}都找不到 {truth_file} 的 {element}"


def trace_rule_delete(project: Project, truth_file: str, element: str, shared: list[dict], notes: list[str]) -> str | None:
    endpoint_key = "/".join(truth_file.split("/")[:2])
    endpoint = project.endpoints.get(endpoint_key)
    if endpoint is None:
        return f"specs/truth/{endpoint_key}/dsl.md 不存在,無法對句型"
    loaded = load_rule(project, truth_file, element, base_first=False, notes=notes)
    if isinstance(loaded, str):
        return loaded
    deleted, title = loaded

    def is_deleted(ex: dict) -> bool:
        return ex["feature"] == truth_file and (title is None or ex["rule"] == title)

    used = {}
    for ex in deleted:
        for step in ex["steps"]:
            found = step_sentences(endpoint["dsl"], step)
            if not found:
                notes.append(f"步驟「{step[0]} {step[1]}」對不到 dsl.md 的任何句型")
            for s in found:
                used[s["text"]] = s
    for sentence in used.values():
        users = {(ex["feature"], ex["rule"]): None for ex, _ in sentence_examples(endpoint, sentence) if not is_deleted(ex)}
        shared.append({"sentence": sentence["text"], "used_by": [{"feature": f, "rule": r} for f, r in sorted(users, key=lambda k: (k[0], k[1] or ""))]})
    return None


def trace_orphans(project: Project, truth_file: str, element: str, orphans: list[str]) -> None:
    """被 MODIFY、DELETE 的 Rule 改之前的步驟對到的句型(先對分支起點那一版的 dsl.md),工作目錄這個端點已經沒有任何步驟對得上的。"""
    endpoint_key = "/".join(truth_file.split("/")[:2])
    endpoint = project.endpoints.get(endpoint_key)
    if endpoint is None or project.base is None:
        return
    loaded = load_rule(project, truth_file, element, base_first=True, notes=[])
    if isinstance(loaded, str):
        return
    titles = None if element == WHOLE_FILE else rule_titles_of(element)
    old_title = titles[1] if titles else None
    text = project.base_text(truth_file)
    before = [ex for ex in (parse_feature(text, truth_file) if text else []) if old_title is None or ex["rule"] == old_title]
    dsl = (project.base_endpoint(endpoint_key) or endpoint)["dsl"]
    used: dict[tuple, dict] = {}
    for ex in before:
        for step in ex["steps"]:
            for s in step_sentences(dsl, step):
                used[(s["type"], s["text"])] = s
    for s in used.values():
        alive = any(st[0] == s["type"] and s["regex"].match(st[1]) for ex in endpoint["examples"] for st in ex["steps"])
        if not alive and s["text"] not in orphans:
            orphans.append(s["text"])


def new_sentences(project: Project) -> list[dict]:
    """工作目錄的 dsl.md 有、分支起點那一版沒有的句型,與這個端點裡有步驟對得上它的 Feature File。"""
    found = []
    if project.base is None:
        return found
    for key, endpoint in sorted(project.endpoints.items()):
        base = project.base_endpoint(key)
        old = {(s["type"], s["text"]) for s in base["dsl"]["sentences"]} if base else set()
        for s in endpoint["dsl"]["sentences"]:
            if (s["type"], s["text"]) in old:
                continue
            users = sorted({ex["feature"] for ex in endpoint["examples"] for st in ex["steps"] if st[0] == s["type"] and s["regex"].match(st[1])})
            found.append({"endpoint": key, "type": s["type"], "sentence": s["text"], "users": users})
    return found


DEP_ORDER = {"句型": 0, "列舉值": 1, "共用定義": 2, "情境結束檢查": 3}


def trace_dependencies(project: Project, truth_file: str, element: str, depends: list[dict], notes: list[str]) -> str | None:
    """反方向追蹤:被 MODIFY、DELETE 的 Rule 依賴 dsl.md 的哪些定義(讀分支起點那一版,也就是改之前的 Rule)。
    步驟對到的句型、步驟裡出現的列舉值(依句型參數或 Data Table 欄標的列舉型別;Scenario Outline 取 Examples 表的值)、
    這些句型的整列直接提到的共用定義、以雙引號或「」寫出的列舉值、提到的情境結束檢查編號,以及寫明一律執行的情境結束檢查。"""
    endpoint_key = "/".join(truth_file.split("/")[:2])
    endpoint = project.endpoints.get(endpoint_key)
    if endpoint is None:
        return f"specs/truth/{endpoint_key}/dsl.md 不存在,無法對句型"
    loaded = load_rule(project, truth_file, element, base_first=True, notes=notes)
    if isinstance(loaded, str):
        return loaded
    examples, _ = loaded
    dsl = endpoint["dsl"]
    dsl_path = f"{endpoint_key}/dsl.md"
    enums = {(r.get("參數", ""), r.get("值", "")) for r in dsl["enums"]}
    found: dict[str, dict] = {}

    def add(kind: str, name: str, via: str) -> None:
        dep = found.setdefault(name, {"kind": kind, "dsl": dsl_path, "name": name, "via": []})
        if via not in dep["via"]:
            dep["via"].append(via)

    def add_enum(param: str, value: str, outline: dict, via: str) -> None:
        values = outline.get(value[1:-1], []) if value.startswith("<") and value.endswith(">") else [value]
        for v in values:
            if (param, v) in enums:
                add("列舉值", f"列舉值「{param}/{v}」", via)

    used: dict[str, dict] = {}
    unit = [s for s in dsl["sentences"] if UNIT_MARK in s["semantics"]]
    non_unit = False
    for ex in examples:
        # 單元情境:有一個步驟對到語意寫「不用伺服器」的句型(和正向追蹤的判法相同)
        non_unit = non_unit or not any(s in unit for st in ex["steps"] for s in step_sentences(dsl, st))
        for step in ex["steps"]:
            matched = step_sentences(dsl, step)
            if not matched:
                notes.append(f"步驟「{step[0]} {step[1]}」對不到 dsl.md 的任何句型")
            for s in matched:
                via = f"步驟「{step[0]} {step[1]}」"
                add("句型", f"句型「{s['text']}」", via)
                used[s["text"]] = s
                regex, groups = s["capture"]
                m = regex.match(step[1])
                for group, param in groups.items():
                    if m and param in s["enum_params"]:
                        add_enum(s["enum_params"][param], m.group(group), ex["outline"], f"{via}的參數 {param}")
                if step[2] and s["enum_columns"]:
                    header = step[2][0]
                    for row in step[2][1:]:
                        for col, value in zip(header, row):
                            if col in s["enum_columns"] and value:
                                add_enum(s["enum_columns"][col], value, ex["outline"], f"{via}的 Data Table 欄 {col}")
    for s in used.values():
        via = f"句型 `{s['text']}` 的定義提到"
        for d in dsl["definitions"]:
            name = d.get("詞", "")
            if name and mentions(s["body"], name):
                add("共用定義", f"共用定義「{name}」", f"{via}「{name}」")
        for param, value in enums:
            if f'"{value}"' in s["body"] or f"「{value}」" in s["body"]:
                add("列舉值", f"列舉值「{param}/{value}」", f"{via} \"{value}\"")
        for row in dsl["checks"]["rows"]:
            number = row.get("#", "")
            if number and mentions(s["body"], number):
                add("情境結束檢查", f"情境結束檢查「{number}」", f"{via} {number}")
    if non_unit and any("一律執行" in line for line in dsl["checks"]["intro"]):
        for row in dsl["checks"]["rows"]:
            if row.get("#"):
                add("情境結束檢查", f"情境結束檢查「{row['#']}」", "情境結束檢查寫明每個非單元情境一律執行")
    for dep in sorted(found.values(), key=lambda d: (DEP_ORDER[d["kind"]], d["name"])):
        depends.append({**dep, "via": ";".join(dep["via"])})
    return None


# ---------- scope ----------

def judge_scope(project: Project, hit: dict, ch_targets: dict, registered: list[dict]) -> tuple[str, str, str | None]:
    key = (hit["feature"], hit["rule"])
    if key in ch_targets:
        return IN_SCOPE, f"是 {ch_targets[key]} 的目標", ch_targets[key]
    for row in registered:
        if row["path"] == hit["feature"] and (row["element"] == WHOLE_FILE or row["element"] == f"Rule「{hit['rule']}」"):
            ch = next((b for b in row["basis"] if b.startswith("CH-")), None)
            return IN_SCOPE, f"已登記在 truth-changes.md 第 {row['line']} 行", ch
    if project.base is not None:
        old = project.base_text(hit["feature"])
        if old is None:
            return IN_SCOPE, "Feature File 在分支起點還不存在(這次新增)", None
        if hit["rule"] is not None and hit["rule"] not in rule_titles(old):
            return IN_SCOPE, "Rule 在分支起點還不存在(這次新增)", None
    return OUT_SCOPE, "不是 CH 的目標、沒有登記在 truth-changes.md,而且分支起點就已存在" if project.base else "不是 CH 的目標、沒有登記在 truth-changes.md(沒有分支起點,無法判斷是不是新的 Rule)", None


# ---------- 主程式 ----------

def read_changes(path: Path) -> list[dict]:
    rows = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip().startswith("|"):
            continue
        row = cells(line)
        if row == COLUMNS or all(set(c) <= set("-: ") for c in row) or len(row) != len(COLUMNS):
            continue
        rows.append({"line": number, "path": row[0].strip("`"), "element": row[1], "action": row[2],
                     "basis": [b.strip() for b in row[4].split("、")]})
    return rows


def parse_element(raw: str) -> tuple[str, str, str | None]:
    parts = raw.split("|")
    if len(parts) == 3 and parts[2].strip() in ACTIONS:
        return parts[0].strip().strip("`"), parts[1].strip(), parts[2].strip()
    if len(parts) != 2 or not all(p.strip() for p in parts):
        fail(f"--element 「{raw}」要寫成 \"<Truth 檔>|<元素>\"(可以再加 \"|DELETE\" 之類的動作),例如 \"features/backend/dsl.md|共用定義「聊天訊息」\"")
    return parts[0].strip().strip("`"), parts[1].strip(), None


def trace(project: Project, truth_file: str, element: str, action: str | None) -> dict:
    hits, shared, depends, notes, removed, orphans = Hits(), [], [], [], [], []

    def result(unresolved: str | None) -> dict:
        return {"hits": hits, "shared": shared, "depends": depends, "unresolved": unresolved, "notes": list(dict.fromkeys(notes)),
                "removed": removed[0] if removed else None, "orphans": orphans}

    if action == "ADD":
        notes.append("新增的元素沒有既有的使用者,不追蹤")
        return result(None)
    if truth_file.startswith("features/") and truth_file.endswith("/dsl.md"):
        unresolved = trace_dsl(project, truth_file.rsplit("/", 1)[0], element, hits, notes, removed)
    elif truth_file.startswith("features/") and truth_file.endswith(".feature"):
        unresolved = None
        if action in ("MODIFY", "DELETE"):
            unresolved = trace_dependencies(project, truth_file, element, depends, notes)
            trace_orphans(project, truth_file, element, orphans)
        if action == "DELETE":
            unresolved = trace_rule_delete(project, truth_file, element, shared, notes) or unresolved
        else:
            notes.append("Feature File 的 Rule 只有 DELETE 才追蹤共用句型;MODIFY、ADD 不影響其他 Rule" + ("(--element 要查刪除的影響時在最後加 |DELETE)" if action is None else ""))
    elif truth_file.startswith(("contracts/", "data/")) or truth_file == "techstack.md":
        unresolved = trace_interface(project, truth_file, element, hits, notes)
    elif truth_file.startswith("design/") and truth_file.endswith(".md"):
        notes.append("設計文件不經 dsl.md 被 Feature File 用到,不追蹤;實作照 tasks.md 的 📎 讀它")
        unresolved = None
    else:
        unresolved = f"不支援的 Truth 檔 {truth_file};支援 features/<端點>/dsl.md、features/<端點>/*.feature、contracts/*、data/*、design/*.md、techstack.md"
    return result(unresolved)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--plan", required=True, type=Path, help="Plan 資料夾的路徑(裡面有 spec.md,--from-changes 時還要有 truth-changes.md),例如 specs/plans/004-rematch-same-room")
    parser.add_argument("--repo", required=True, type=Path, help="專案根目錄(git repo 的根,底下有 specs/truth)")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--element", action="append", metavar="TRUTH_FILE|ELEMENT", help="要查的 Truth 元素,寫法同 truth-changes.md,例如 \"features/backend/dsl.md|共用定義「聊天訊息」\";可重複")
    group.add_argument("--from-changes", action="store_true", help="改為逐列讀 Plan 的 truth-changes.md,每一列都查一次")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    spec_path = args.plan / "spec.md"
    if not spec_path.is_file():
        fail(f"找不到 {spec_path};--plan 要給 Plan 資料夾(裡面有 spec.md)")
    if not (args.repo / "specs" / "truth").is_dir():
        fail(f"{args.repo} 底下沒有 specs/truth;--repo 要給專案根目錄")
    spec_lines = spec_path.read_text(encoding="utf-8").splitlines()
    base = next((m.group(1) for line in spec_lines if (m := BASE.match(line.strip()))), None)
    ch_targets = {(f"features/{m.group(3)}", m.group(4)): f"CH-{m.group(1)}" for line in spec_lines if (m := CHANGE.match(line.strip()))}
    general_notes = []
    if base is None:
        general_notes.append("spec.md 沒有 `**分支起點**`,不判斷 Rule 是不是這次新增的;被刪的 Rule 也無法從舊版讀回")
    elif git(args.repo, "cat-file", "-e", f"{base}^{{commit}}").returncode != 0:
        fail(f"分支起點 {base} 在 {args.repo} 找不到;確認 --repo 是這個專案的 git 根目錄")

    changes_path = args.plan / "truth-changes.md"
    if changes_path.is_file():
        registered = read_changes(changes_path)
    elif args.from_changes:
        fail(f"找不到 {changes_path};--from-changes 要讀 Plan 的 truth-changes.md")
    else:
        registered = []
        general_notes.append("Plan 沒有 truth-changes.md,不判斷「已登記」")

    targets = [(r["path"], r["element"], r["action"]) for r in registered] if args.from_changes else [parse_element(e) for e in args.element]
    for note in general_notes:
        print(f"注意: {note}", file=sys.stderr)

    project = Project(args.repo, base)
    results = []
    for truth_file, element, action in targets:
        traced = trace(project, truth_file, element, action)
        out = []
        for hit in traced["hits"].items.values():
            scope, reason, ch = judge_scope(project, hit, ch_targets, registered)
            out.append({**hit, "via": ";".join(hit["via"]), "scope": scope, "scope_reason": reason, "ch": ch})
        out.sort(key=lambda h: (h["kind"] != KIND_DEF, h["scope"] != OUT_SCOPE, h["feature"], h["rule"] or ""))
        results.append({"truth_file": truth_file, "element": element, "action": action, "hits": out, "shared_sentences": traced["shared"],
                        "orphan_sentences": traced["orphans"], "depends_on": traced["depends"], "removed": traced["removed"],
                        "unresolved": traced["unresolved"], "notes": traced["notes"]})

    hits_all = [h for r in results for h in r["hits"]]
    summary = {"elements": len(results), "hits": len(hits_all),
               "definition_changed": sum(1 for h in hits_all if h["kind"] == KIND_DEF),
               "possible": sum(1 for h in hits_all if h["kind"] == KIND_MAYBE),
               "out_of_scope": sum(1 for h in hits_all if h["kind"] == KIND_DEF and h["scope"] == OUT_SCOPE),
               "in_scope": sum(1 for h in hits_all if h["kind"] == KIND_DEF and h["scope"] == IN_SCOPE),
               "shared_sentences": sum(len(r["shared_sentences"]) for r in results),
               "depends_on": sum(len(r["depends_on"]) for r in results),
               "unresolved": sum(1 for r in results if r["unresolved"])}
    listed = {row["path"] for row in registered}

    def rule_registered(feature: str, rule: str | None) -> bool:
        """清單在這個檔有 (整個檔) 的列,或有一列 Rule 的新標題或原標題是它。"""
        for row in registered:
            if row["path"] != feature:
                continue
            if row["element"] == WHOLE_FILE or rule in (rule_titles_of(row["element"]) or ()):
                return True
        return False

    by_file: dict[tuple, dict] = {}
    possible_files: set[str] = set()
    for r in results:
        for h in r["hits"]:
            in_list = h["feature"] in listed
            if in_list and (h["kind"] == KIND_MAYBE or rule_registered(h["feature"], h["rule"])):
                continue
            if h["kind"] == KIND_MAYBE:
                possible_files.add(h["feature"])
                continue
            entry = by_file.setdefault((h["feature"], r["truth_file"], r["element"]), {
                "feature": h["feature"], "source": {"truth_file": r["truth_file"], "element": r["element"]}, "rules": [], "scope": IN_SCOPE,
                "listed": in_list})
            if h["rule"] not in entry["rules"]:
                entry["rules"].append(h["rule"])
            if h["scope"] == OUT_SCOPE:
                entry["scope"] = OUT_SCOPE
    summary["by_file"] = sorted(by_file.values(), key=lambda e: (e["feature"], e["source"]["truth_file"], e["source"]["element"]))
    summary["possible_files"] = sorted(possible_files)
    summary["orphan_sentences"] = [{"feature": r["truth_file"], "element": r["element"], "sentence": s} for r in results for s in r["orphan_sentences"]]
    summary["removed_definitions"] = [{"truth_file": r["truth_file"], "element": r["element"], "base_users": r["removed"]["base_users"]}
                                      for r in results if r["removed"]]
    summary["unresolved_items"] = [{"truth_file": r["truth_file"], "element": r["element"], "action": r["action"], "reason": r["unresolved"]}
                                   for r in results if r["unresolved"]]
    summary["new_sentences"] = new_sentences(project)
    report = {"plan": args.plan.as_posix(), "repo": args.repo.as_posix(), "base": base, "mode": "from-changes" if args.from_changes else "element",
              "notes": general_notes, "elements": results, "summary": summary}
    print(f"{summary['elements']} 個元素,命中 {summary['hits']} 條 Rule(定義改變 {summary['definition_changed']}、可能波及 {summary['possible']}),"
          f"定義改變中超出 {summary['out_of_scope']} 條,共用句型 {summary['shared_sentences']} 個,孤兒句型 {len(summary['orphan_sentences'])} 個,"
          f"已刪掉的定義 {len(summary['removed_definitions'])} 個,依賴定義 {summary['depends_on']} 項,找不到 {summary['unresolved']} 個", file=sys.stderr)
    json.dump(report, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
