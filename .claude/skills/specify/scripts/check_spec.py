# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""檢查一份 spec.md 的結構是否符合本 skill 的骨架 templates/spec.template.md。

檢查項目:每一行都對得回骨架(使用者故事標題下的描述行對不回時,指出它要以骨架的哪個字開頭)、沒有殘留填位符號、必填段落齊全且順序正確、每個使用者故事都有驗收情境、功能需求與非功能需求、
FR / NFR / SC 各自從 001 連號、不重複(改既有的規格時新編號接在最大編號後面,所以不要求依出現順序)、全域需求的每一條都標出兩個以上存在的故事、內文引用的編號都存在(帶 plan 前綴的引用如 003-FR-005 指的是別次迭代,不檢查)、
檔頭的狀態與分支起點只用規定的值、「對既有行為的變更」寫了讀過的 Truth Feature File,而且每條 CH 從 001 連號、指到的 Feature File 與 Rule 在 --truth 底下真的存在。
CH 指到的是「這次迭代開始之前」的 Rule:--truth 在 git repo 裡而且 spec.md 有分支起點時,以分支起點那個 commit 的 Feature File 為準
(這次迭代改過或刪掉那條 Rule 之後,CH 仍然對得上);不在 git repo 裡或讀不到時才看工作目錄裡的檔。
結果以 JSON 寫到 stdout;有任何一項不過時 exit code 是 1。
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

DEFAULT_TEMPLATE = Path(__file__).resolve().parent.parent / "templates" / "spec.template.md"
PLACEHOLDER = re.compile(r"\{\{(.+?)\}\}")
STORY_HEADING = re.compile(r"^### 使用者故事 (\d+) - ")
ITEM = re.compile(r"^- \*\*(FR|NFR|SC)-(\d{3})\*\*")
APPLIES = re.compile(r"\(適用:使用者故事 ([^)]*)\)")
# 前面帶 plan 編號的(例如 003-FR-005)是引用別次迭代的需求,不在這份規格裡找
REFERENCE = re.compile(r"(?<!\d\d\d-)\b(FR|NFR|SC)-(\d{3})\b")
STATUS = re.compile(r"^\*\*狀態\*\*:(.*)$")
STATUSES = ["草稿", "審查中", "已核准", "已交付"]
BASE = re.compile(r"^\*\*分支起點\*\*:`(.*)`$")
COMMIT = re.compile(r"^[0-9a-f]{7,40}$")
CHANGES_HEADING = "## 對既有行為的變更"
READ_FILES = re.compile(r"^讀過的 Truth Feature File:(.*)$")
CHANGE = re.compile(r"^- \*\*CH-(\d{3})\*\*\((.*?)\)`(.*?)` Rule「(.*)」:(.*)$")
CHANGE_START = re.compile(r"^- \*\*CH-")
ACTIONS = ["MODIFY", "DELETE"]
RULE_LINE = re.compile(r"^\s*Rule:\s*(.*?)\s*$")
STORY_PARTS = ["**驗收情境**:", "**功能需求**:", "**非功能需求**:"]

R_LINES = "每一行都對得回骨架"
R_SECTIONS = "必填段落齊全且順序正確"
R_STORY = "每個使用者故事都有驗收情境、功能需求與非功能需求"
R_NUMBER = "FR、NFR、SC 各自從 001 連號、不重複"
R_GLOBAL = "全域需求標出兩個以上存在的故事"
R_REFERENCE = "引用的編號都存在"
R_HEADER = "檔頭的狀態與分支起點只用規定的值"
R_CHANGES = "對既有行為的變更指到 Truth 裡存在的 Rule"
RULES = [R_LINES, R_SECTIONS, R_STORY, R_NUMBER, R_GLOBAL, R_REFERENCE, R_HEADER, R_CHANGES]


def read_lines(path: Path, what: str) -> list[str]:
    if not path.is_file():
        print(f"錯誤: 找不到{what} {path};請給存在的檔案路徑。", file=sys.stderr)
        sys.exit(2)
    try:
        return path.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError:
        print(f"錯誤: {what} {path} 不是 UTF-8 編碼;請轉存成 UTF-8 再執行。", file=sys.stderr)
        sys.exit(2)


def feature_lines_at(base: str | None, path: Path) -> list[str] | None:
    """分支起點那個 commit 裡這個 Feature File 的內容;讀不到(不是 git repo、沒有起點、那時還沒有這個檔)回 None。"""
    if base is None:
        return None
    top = subprocess.run(["git", "-C", str(path.parent if path.parent.is_dir() else Path.cwd()), "rev-parse", "--show-toplevel"], capture_output=True, text=True, encoding="utf-8")
    if top.returncode != 0:
        return None
    root = Path(top.stdout.strip())
    try:
        relative = path.resolve().relative_to(root.resolve())
    except ValueError:
        return None
    shown = subprocess.run(["git", "-C", str(root), "show", f"{base}:{relative.as_posix()}"], capture_output=True, text=True, encoding="utf-8")
    return shown.stdout.splitlines() if shown.returncode == 0 else None


def line_pattern(line: str) -> re.Pattern[str]:
    """骨架的一行變成比對樣式:固定的字照原樣,填位符號可以換成任何內容。"""
    parts = PLACEHOLDER.split(line.strip())
    body = "".join(re.escape(part) if index % 2 == 0 else ".*?" for index, part in enumerate(parts))
    return re.compile(f"^{body}$")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--spec", required=True, type=Path, help="要檢查的 spec.md 檔案路徑,例如 specs/001-photo-album-organizer/spec.md")
    parser.add_argument("--truth", type=Path, help="專案的 specs/truth 資料夾路徑;用來核對每條 CH 指到的 Feature File 與 Rule。專案還沒有 Truth 時省略")
    parser.add_argument("--template", type=Path, default=DEFAULT_TEMPLATE, help="骨架檔案路徑,預設為本 skill 的 templates/spec.template.md")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    skeleton = [line.strip() for line in read_lines(args.template, "骨架") if line.strip()]
    lines = list(enumerate(read_lines(args.spec, "spec.md"), start=1))
    violations: dict[str, list[dict]] = {rule: [] for rule in RULES}

    def bad(rule: str, number: int, text: str, reason: str) -> None:
        violations[rule].append({"line": number, "text": text, "reason": reason})

    # 每一行都對得回骨架
    patterns = [line_pattern(line) for line in skeleton]
    # 故事標題下的第一行是故事描述:骨架在這一行有固定開頭(例如「使用者」),對不回時直接點出要以什麼開頭
    description_skeleton = next((skeleton[i + 1] for i, line in enumerate(skeleton[:-1]) if line.startswith("### 使用者故事 ")), None)
    description_prefix = PLACEHOLDER.split(description_skeleton)[0] if description_skeleton else ""
    descriptions: dict[int, str] = {}
    for index, (number, line) in enumerate(lines):
        heading = STORY_HEADING.match(line)
        if heading:
            following = next((n for n, text in lines[index + 1 :] if text.strip()), None)
            if following is not None:
                descriptions[following] = heading.group(1)
    for number, line in lines:
        text = line.strip()
        if not text:
            continue
        if PLACEHOLDER.search(text):
            bad(R_LINES, number, text, "還留著填位符號 `{{…}}`;換成具體內容")
        elif not any(pattern.match(text) for pattern in patterns):
            if number in descriptions and description_prefix and not text.startswith(description_prefix):
                bad(
                    R_LINES,
                    number,
                    text,
                    f"使用者故事 {descriptions[number]} 的描述是骨架的 `{description_prefix}{{{{…}}}}` 那一行,要以「{description_prefix}」開頭;"
                    f"角色不是一般使用者時寫成「{description_prefix}(維運者)…」",
                )
            else:
                bad(R_LINES, number, text, "對不回骨架的任何一行:骨架沒有這一行,或骨架裡固定的字被改了")

    # 必填段落齊全且順序正確
    expected = [line for line in skeleton if line.startswith("## ")]
    found = [(number, line.strip()) for number, line in lines if line.startswith("## ")]
    found_titles = [title for _, title in found]
    for title in expected:
        if title not in found_titles:
            bad(R_SECTIONS, 0, title, "缺少這個段落")
    order = [title for title in found_titles if title in expected]
    if order != [title for title in expected if title in order]:
        bad(R_SECTIONS, 0, " → ".join(order), "段落順序和骨架不同:" + " → ".join(expected))

    # 切出每個使用者故事與全域需求的範圍
    stories: dict[int, list[tuple[int, str]]] = {}
    global_lines: list[tuple[int, str]] = []
    current: list[tuple[int, str]] | None = None
    for number, line in lines:
        heading = STORY_HEADING.match(line)
        if heading:
            current = stories.setdefault(int(heading.group(1)), [])
            current.append((number, line))
            continue
        if line.startswith("## 全域需求"):
            current = global_lines
            continue
        if line.startswith("## ") or line.startswith("### 邊界情況"):
            current = None
            continue
        if current is not None:
            current.append((number, line))

    if not stories:
        bad(R_STORY, 0, "", "找不到任何 `### 使用者故事 <序號> - ` 標題")
    if sorted(stories) != list(range(1, len(stories) + 1)):
        bad(R_STORY, 0, "、".join(map(str, sorted(stories))), "使用者故事的序號要從 1 開始連號")
    for story, block in stories.items():
        texts = [text.strip() for _, text in block]
        for part in STORY_PARTS:
            if part not in texts:
                bad(R_STORY, block[0][0], block[0][1].strip(), f"使用者故事 {story} 缺少 `{part}`")
        if not any(ITEM.match(text) for text in texts if text.startswith("- **FR-")):
            bad(R_STORY, block[0][0], block[0][1].strip(), f"使用者故事 {story} 的功能需求底下沒有任何一條 FR")

    # FR、NFR、SC 各自從 001 連號、不重複
    defined: dict[str, list[int]] = {"FR": [], "NFR": [], "SC": []}
    for number, line in lines:
        item = ITEM.match(line.strip())
        if item:
            kind, value = item.group(1), int(item.group(2))
            if value in defined[kind]:
                bad(R_NUMBER, number, line.strip(), f"{kind}-{value:03d} 重複;新需求接在最大編號後面")
            defined[kind].append(value)

    for kind, values in defined.items():
        for missing in sorted(set(range(1, max(values, default=0) + 1)) - set(values)):
            bad(R_NUMBER, 0, f"{kind}-{missing:03d}", f"缺 {kind}-{missing:03d};編號要從 001 連號,整條拿掉的需求保留編號")

    # 全域需求標出兩個以上存在的故事
    for number, line in global_lines:
        text = line.strip()
        if not ITEM.match(text):
            continue
        applies = APPLIES.search(text)
        if not applies:
            bad(R_GLOBAL, number, text, "全域需求要寫出 `(適用:使用者故事 <序號>、<序號>)`")
            continue
        listed = [part.strip() for part in applies.group(1).split("、")]
        if not all(part.isdigit() for part in listed):
            bad(R_GLOBAL, number, text, "適用的故事要寫成以「、」分隔的序號,例如 `1、3`")
            continue
        numbers = [int(part) for part in listed]
        if len(set(numbers)) < 2:
            bad(R_GLOBAL, number, text, "只適用一個故事的需求要放在那個故事底下,不放進全域需求")
        missing = [n for n in numbers if n not in stories]
        if missing:
            bad(R_GLOBAL, number, text, f"適用的使用者故事 {'、'.join(map(str, missing))} 不存在")

    # 引用的編號都存在
    for number, line in lines:
        text = line.strip()
        item = ITEM.match(text)
        body = text[item.end():] if item else text
        for kind, value in REFERENCE.findall(body):
            if int(value) not in defined[kind]:
                bad(R_REFERENCE, number, text, f"引用的 {kind}-{value} 沒有在這份規格裡定義")

    # 檔頭的狀態與分支起點只用規定的值
    texts = [(number, line.strip()) for number, line in lines]
    status = [(number, STATUS.match(text)) for number, text in texts if STATUS.match(text)]
    if not status:
        bad(R_HEADER, 0, "", "檔頭缺少 `**狀態**:` 這一行")
    for number, match in status:
        if match.group(1).strip() not in STATUSES:
            bad(R_HEADER, number, match.group(0), f"狀態「{match.group(1).strip()}」要是 {'、'.join(STATUSES)} 之一")
    base = [(number, text, BASE.match(text)) for number, text in texts if text.startswith("**分支起點**")]
    if not base:
        bad(R_HEADER, 0, "", "檔頭缺少 `**分支起點**:` 這一行;值是 create_feature.py 輸出的 base")
    for number, text, match in base:
        if not match or not COMMIT.match(match.group(1)):
            bad(R_HEADER, number, text, "分支起點要寫成反引號包住的 commit(7 到 40 位小寫十六進位),照 create_feature.py 輸出的 base 填")

    # 對既有行為的變更指到 Truth 裡存在的 Rule
    section: list[tuple[int, str]] = []
    inside = False
    for number, text in texts:
        if text.startswith("## "):
            inside = text.startswith(CHANGES_HEADING)
            continue
        if inside and text:
            section.append((number, text))
    features_root = args.truth / "features" if args.truth else None
    if not any(READ_FILES.match(text) for _, text in section):
        bad(R_CHANGES, 0, CHANGES_HEADING, "這一節要有一行 `讀過的 Truth Feature File:…`")
    items = [(number, text) for number, text in section if text.startswith("- ")]
    changes = [(number, text) for number, text in items if CHANGE_START.match(text)]
    if not items:
        bad(R_CHANGES, 0, CHANGES_HEADING, "這一節底下沒有任何一條;沒有要修改或刪除的既有行為時寫 `- 無`")
    if changes and len(changes) != len(items):
        for number, text in items:
            if not CHANGE_START.match(text):
                bad(R_CHANGES, number, text, "有 CH 的時候這一節只放 CH,不另寫「無」或其他條列")
    if not changes and items and [text for _, text in items] != ["- 無"]:
        for number, text in items:
            bad(R_CHANGES, number, text, "沒有 CH 時這一節只寫一條 `- 無`;要列變更就寫成 `- **CH-001**(MODIFY)…`")
    seen: list[int] = []
    rules_cache: dict[Path, list[str] | None] = {}
    base_commit = next((m.group(1) for _, t, m in base if m and COMMIT.match(m.group(1))), None)
    for number, text in changes:
        match = CHANGE.match(text)
        if not match:
            bad(R_CHANGES, number, text, "寫成 `- **CH-001**(MODIFY 或 DELETE)`端點/檔名.feature` Rule「Rule 的原標題」:改成什麼`")
            continue
        value, action, feature, rule_title = int(match.group(1)), match.group(2), match.group(3), match.group(4)
        if value in seen:
            bad(R_CHANGES, number, text, f"CH-{value:03d} 重複")
        seen.append(value)
        if action not in ACTIONS:
            bad(R_CHANGES, number, text, f"動作「{action}」要是 {'、'.join(ACTIONS)} 之一;新增的行為不列在這一節")
        if features_root is None or not features_root.is_dir():
            bad(R_CHANGES, number, text, "列了 CH 卻沒有可核對的 Truth:給 `--truth <specs/truth 的路徑>`,而且底下要有 features/")
            continue
        path = features_root / feature
        if path not in rules_cache:
            at_base = feature_lines_at(base_commit, path)
            if at_base is None and path.is_file():
                at_base = path.read_text(encoding="utf-8").splitlines()
            rules_cache[path] = None if at_base is None else [m.group(1) for line in at_base if (m := RULE_LINE.match(line))]
        if rules_cache[path] is None:
            bad(R_CHANGES, number, text, f"找不到 {path.as_posix()}(分支起點與工作目錄都沒有);Feature File 寫成相對於 specs/truth/features 的路徑,例如 `backend/判定勝負.feature`")
            continue
        if rule_title not in rules_cache[path]:
            bad(R_CHANGES, number, text, f"{feature} 裡沒有標題是「{rule_title}」的 Rule;照 list_truth_rules.py 輸出的原標題寫,一個字都不改(以分支起點當時的 Feature File 為準)")
    for missing in sorted(set(range(1, max(seen, default=0) + 1)) - set(seen)):
        bad(R_CHANGES, 0, f"CH-{missing:03d}", f"缺 CH-{missing:03d};編號要從 001 連號")

    checks = [
        {"rule": rule, "result": "不過" if violations[rule] else "過", "violations": violations[rule]}
        for rule in RULES
    ]
    passed = not any(violations.values())
    report = {
        "spec": args.spec.as_posix(),
        "passed": passed,
        "counts": {"stories": len(stories), **{kind: len(values) for kind, values in defined.items()}, "CH": len(changes)},
        "checks": checks,
    }
    print(f"檢查了 {len(lines)} 行,{sum(len(v) for v in violations.values())} 個不符項", file=sys.stderr)
    json.dump(report, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
