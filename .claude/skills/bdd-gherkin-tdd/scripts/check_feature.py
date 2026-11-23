# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""檢查 Gherkin Feature File(.feature)的結構,列出每一處 error 與 warning。

支援英文關鍵字;檔頭有 `# language: zh-TW` 時改用 Gherkin 官方的繁體中文關鍵字
(依 cucumber/gherkin 的 gherkin-languages.json,寫死在本腳本內)。

檢查項目:
  error    檔案沒有 Feature,或超過一個 Feature
  error    step 關鍵字後多了冒號(例 `Given:`)
  error    Feature/Rule/Background/Scenario/Example/Scenario Outline/Examples 少了冒號(含誤用全形冒號)
  warning  Scenario / Example / Scenario Outline 的步數不在 3~5
  error    Background 超過 4 句
  error    Background 上方有 tag
  error    同一句 step 文字(去掉關鍵字後)出現在不同類型(And / But / * 繼承前一句的類型;跨所有輸入檔比對)
  error    Scenario Outline 的 <placeholder> 在 Examples 表頭找不到,或 Outline 沒有 Examples

輸出:預設每項一行 `檔案:行號 [error|warning] 訊息` 寫到 stdout;加 --json 時改為一份 JSON。
摘要寫到 stderr。有任何 error 時 exit code 是 1;只有 warning 時是 0;參數或讀檔錯誤是 2。
"""

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

# 依 cucumber/gherkin 的 gherkin-languages.json(en、zh-TW)。
# step 關鍵字保留官方寫法:英文帶尾端空白,中文沒有;"* " 不分類型,比照 And 繼承前一句。
LANGUAGES: dict[str, dict[str, list[str]]] = {
    "en": {
        "feature": ["Feature", "Business Need", "Ability"],
        "rule": ["Rule"],
        "background": ["Background"],
        "scenario": ["Example", "Scenario"],
        "scenarioOutline": ["Scenario Outline", "Scenario Template"],
        "examples": ["Examples", "Scenarios"],
        "given": ["* ", "Given "],
        "when": ["* ", "When "],
        "then": ["* ", "Then "],
        "and": ["* ", "And "],
        "but": ["* ", "But "],
    },
    "zh-TW": {
        "feature": ["功能"],
        "rule": ["Rule"],  # 官方 zh-TW 的 rule 關鍵字就是英文 Rule
        "background": ["背景"],
        "scenario": ["場景", "劇本"],
        "scenarioOutline": ["場景大綱", "劇本大綱"],
        "examples": ["例子"],
        "given": ["* ", "假如", "假設", "假定"],
        "when": ["* ", "當"],
        "then": ["* ", "那麼"],
        "and": ["* ", "而且", "並且", "同時"],
        "but": ["* ", "但是"],
    },
}

BLOCK_KINDS = ("feature", "rule", "background", "scenarioOutline", "scenario", "examples")
STEP_KINDS = ("given", "when", "then", "and", "but")
KIND_LABEL = {
    "feature": "Feature",
    "rule": "Rule",
    "background": "Background",
    "scenario": "Scenario",
    "scenarioOutline": "Scenario Outline",
    "examples": "Examples",
    "given": "Given",
    "when": "When",
    "then": "Then",
}

R_FEATURE_COUNT = "一個檔案剛好一個 Feature"
R_STEP_COLON = "step 關鍵字後不加冒號"
R_BLOCK_COLON = "區塊關鍵字後要有冒號"
R_SCENARIO_STEPS = "每個情境 3~5 步"
R_BACKGROUND_STEPS = "Background 不超過 4 句"
R_BACKGROUND_TAG = "Background 上方不放 tag"
R_STEP_TYPE = "同一句 step 只屬於一種類型"
R_OUTLINE = "Scenario Outline 的 placeholder 都在 Examples 表頭"
R_LANGUAGE = "語言要是支援的 Gherkin 語言"

LANGUAGE_LINE = re.compile(r"^\s*#\s*language\s*:\s*(\S+)\s*$")
PLACEHOLDER = re.compile(r"<([^<>\s][^<>]*)>")

SCENARIO_MIN_STEPS = 3
SCENARIO_MAX_STEPS = 5
BACKGROUND_MAX_STEPS = 4


@dataclass
class Issue:
    file: str
    line: int
    level: str  # 'error' 或 'warning'
    rule: str
    message: str


@dataclass
class ExamplesTable:
    line: int
    header: list[str] | None = None


@dataclass
class Block:
    kind: str  # BLOCK_KINDS 之一
    keyword: str
    line: int
    steps: int = 0
    last_type: str | None = None  # 上一句的 given / when / then,給 And / But / * 繼承
    placeholders: list[tuple[str, int]] = field(default_factory=list)  # (名稱, 行號)
    examples: list[ExamplesTable] = field(default_factory=list)


@dataclass
class StepSeen:
    step_type: str
    file: str
    line: int


def build_keyword_table(lang: str) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """回傳 (區塊關鍵字, step 關鍵字) 兩張表,各自依長度由長到短排,避免 Example 先吃掉 Examples。"""
    table = LANGUAGES[lang]
    blocks = [(kw, kind) for kind in BLOCK_KINDS for kw in table[kind]]
    steps: list[tuple[str, str]] = []
    for kind in STEP_KINDS:
        for kw in table[kind]:
            if kw == "* ":
                continue
            steps.append((kw, kind))
    steps.append(("* ", "and"))
    blocks.sort(key=lambda item: -len(item[0]))
    steps.sort(key=lambda item: -len(item[0]))
    return blocks, steps


def detect_language(lines: list[str]) -> str | None:
    """只看第一個非空白、非註解行之前的 `# language:` 註解;沒有就是 en。"""
    for raw in lines:
        stripped = raw.strip()
        if not stripped:
            continue
        if not stripped.startswith("#"):
            break
        match = LANGUAGE_LINE.match(raw)
        if match:
            return match.group(1)
    return "en"


def match_block(stripped: str, blocks: list[tuple[str, str]], lang: str) -> tuple[str, str, bool, str] | None:
    """判斷這行是不是區塊關鍵字開頭。

    回傳 (kind, keyword, 有沒有正確的半形冒號, 冒號問題的說明);不是區塊行回傳 None。
    少冒號只在關鍵字後面接空白、行尾或全形冒號時才算,避免把描述文字誤判成區塊。
    """
    for keyword, kind in blocks:
        if not stripped.startswith(keyword):
            continue
        rest = stripped[len(keyword):]
        if rest.startswith(":"):
            return kind, keyword, True, ""
        if rest.lstrip().startswith(":") and rest[:1].isspace():
            return kind, keyword, False, f"`{keyword}` 與冒號之間有空白,改成 `{keyword}:`"
        if rest.startswith("："):
            return kind, keyword, False, f"`{keyword}` 後面用了全形冒號「：」,改成半形 `{keyword}:`"
        if rest == "" or rest[:1].isspace():
            return kind, keyword, False, f"`{keyword}` 後面少了冒號,改成 `{keyword}:`"
        # 關鍵字後面直接接字(例 `Features`、「背景說明」)是描述文字,不當成區塊
    return None


def match_step(stripped: str, steps: list[tuple[str, str]]) -> tuple[str, str, str] | None:
    """判斷這行是不是 step;回傳 (kind, keyword, 去掉關鍵字後的文字)。"""
    for keyword, kind in steps:
        if stripped.startswith(keyword):
            return kind, keyword.strip(), stripped[len(keyword):].strip()
    return None


def step_keyword_with_colon(stripped: str, steps: list[tuple[str, str]]) -> str | None:
    """`Given:`、`Given :`、`假如：` 這類寫法:回傳那個關鍵字,不是就回傳 None。"""
    for keyword, _kind in steps:
        word = keyword.strip()
        if word == "*":
            continue
        if re.match(re.escape(word) + r"\s*[:：]", stripped):
            return word
    return None


def normalize_step_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip())


def check_file(path: Path, display: str, step_registry: dict[str, StepSeen]) -> list[Issue]:
    issues: list[Issue] = []

    def add(line: int, level: str, rule: str, message: str) -> None:
        issues.append(Issue(display, line, level, rule, message))

    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    lang = detect_language(lines)
    if lang not in LANGUAGES:
        add(1, "error", R_LANGUAGE, f"`# language: {lang}` 不支援;把檔頭改成本腳本認得的 {'、'.join(LANGUAGES)}")
        return issues
    blocks_table, steps_table = build_keyword_table(lang)

    features: list[int] = []
    pending_tags: list[int] = []  # 還沒被區塊吃掉的 tag 行
    current: Block | None = None  # 目前能放 step 的區塊(Background / Scenario / Outline)
    current_examples: ExamplesTable | None = None
    in_docstring: str | None = None
    finished: list[Block] = []

    def close_current() -> None:
        nonlocal current
        if current is not None:
            finished.append(current)
        current = None

    for number, raw in enumerate(lines, start=1):
        stripped = raw.strip()

        # Doc String 內容不檢查,但 Outline 的 placeholder 也可能在裡面
        if in_docstring is not None:
            if stripped.startswith(in_docstring):
                in_docstring = None
            elif current is not None:
                current.placeholders.extend((m.group(1), number) for m in PLACEHOLDER.finditer(stripped))
            continue
        if stripped.startswith('"""') or stripped.startswith("```"):
            in_docstring = stripped[:3]
            continue

        if not stripped or stripped.startswith("#"):
            continue

        if stripped.startswith("@"):
            pending_tags.append(number)
            continue

        if stripped.startswith("|"):
            cells = [cell.strip() for cell in stripped.strip("|").split("|")]
            if current_examples is not None:
                if current_examples.header is None:
                    current_examples.header = cells
            elif current is not None:
                # step 的 Data Table,Outline 的 placeholder 也可能在裡面
                current.placeholders.extend((m.group(1), number) for m in PLACEHOLDER.finditer(stripped))
            continue

        colon_word = step_keyword_with_colon(stripped, steps_table)
        block = match_block(stripped, blocks_table, lang)
        if colon_word is not None and block is None:
            add(number, "error", R_STEP_COLON, f"step 關鍵字 `{colon_word}` 後面不加冒號,改成 `{colon_word} <step 文字>`")
            # 拿掉冒號後仍當成 step 計算,步數與類型比對才不會被這個錯連帶算錯
            stripped = re.sub(re.escape(colon_word) + r"\s*[:：]\s*", colon_word + " ", stripped, count=1)

        if block is not None:
            kind, keyword, colon_ok, colon_reason = block
            if not colon_ok:
                add(number, "error", R_BLOCK_COLON, colon_reason)
            tags, pending_tags = pending_tags, []
            if kind == "feature":
                close_current()
                current_examples = None
                features.append(number)
            elif kind == "rule":
                close_current()
                current_examples = None
            elif kind == "background":
                close_current()
                current_examples = None
                if tags:
                    add(tags[0], "error", R_BACKGROUND_TAG, f"Background(第 {number} 行)上方有 tag;Gherkin 不允許替 Background 加 tag,把 tag 移到 Scenario 或 Feature 上")
                current = Block(kind, keyword, number)
            elif kind in ("scenario", "scenarioOutline"):
                close_current()
                current_examples = None
                current = Block(kind, keyword, number)
            elif kind == "examples":
                current_examples = ExamplesTable(number)
                if current is not None and current.kind != "background":
                    current.examples.append(current_examples)
                else:
                    add(number, "error", R_OUTLINE, f"`{keyword}` 不在任何 Scenario Outline 底下;把它放到對應的 Scenario Outline 後面")
            continue

        step = match_step(stripped, steps_table)
        if step is not None and current is not None and current_examples is None:
            kind, keyword, body = step
            current.steps += 1
            if kind in ("given", "when", "then"):
                step_type = kind
            else:
                step_type = current.last_type
            current.last_type = step_type
            current.placeholders.extend((m.group(1), number) for m in PLACEHOLDER.finditer(body))
            if step_type is not None and body:
                key = normalize_step_text(body)
                seen = step_registry.get(key)
                if seen is None:
                    step_registry[key] = StepSeen(step_type, display, number)
                elif seen.step_type != step_type:
                    add(
                        number,
                        "error",
                        R_STEP_TYPE,
                        f"step「{key}」在這裡是 {KIND_LABEL[step_type]},但在 {seen.file}:{seen.line} 是 {KIND_LABEL[seen.step_type]};"
                        "同一句只能屬於一種類型,改寫其中一句的文字",
                    )
            continue
        # 其他行是描述文字,不檢查

    close_current()

    if not features:
        add(1, "error", R_FEATURE_COUNT, f"檔案裡沒有 Feature;第一個區塊要是 `{LANGUAGES[lang]['feature'][0]}: <功能名稱>`")
    for extra in features[1:]:
        add(extra, "error", R_FEATURE_COUNT, f"檔案裡有第二個 Feature(第一個在第 {features[0]} 行);一個 .feature 檔只能有一個 Feature,拆成另一個檔")

    for blk in finished:
        label = KIND_LABEL[blk.kind]
        if blk.kind == "background":
            if blk.steps > BACKGROUND_MAX_STEPS:
                add(blk.line, "error", R_BACKGROUND_STEPS, f"Background 有 {blk.steps} 句,超過 {BACKGROUND_MAX_STEPS} 句;只留所有情境共用的前提,其餘移回各情境")
            continue
        if not SCENARIO_MIN_STEPS <= blk.steps <= SCENARIO_MAX_STEPS:
            add(blk.line, "warning", R_SCENARIO_STEPS, f"`{blk.keyword}` 有 {blk.steps} 步,建議 {SCENARIO_MIN_STEPS}~{SCENARIO_MAX_STEPS} 步;太少可能缺前提或結果,太多可以拆情境或收進 Background")
        is_outline = blk.kind == "scenarioOutline" or bool(blk.examples)
        if not is_outline:
            continue
        if not blk.examples:
            add(blk.line, "error", R_OUTLINE, f"`{blk.keyword}` 沒有 Examples;在它底下加 `{LANGUAGES[lang]['examples'][0]}:` 與表格")
            continue
        for table in blk.examples:
            if table.header is None:
                add(table.line, "error", R_OUTLINE, f"Examples(屬於第 {blk.line} 行的 {label})沒有表格;第一列要是 placeholder 名稱的表頭")
                continue
            reported: set[str] = set()
            for name, line in blk.placeholders:
                if name in table.header or name in reported:
                    continue
                reported.add(name)
                add(line, "error", R_OUTLINE, f"placeholder `<{name}>` 不在第 {table.line} 行 Examples 的表頭({' | '.join(table.header)});把欄位加進表頭,或改正 placeholder 名稱")

    issues.sort(key=lambda issue: issue.line)
    return issues


def collect_files(inputs: list[Path]) -> tuple[list[Path], list[str]]:
    files: list[Path] = []
    errors: list[str] = []
    for item in inputs:
        if item.is_dir():
            found = sorted(item.rglob("*.feature"))
            if not found:
                errors.append(f"錯誤: 目錄 {item} 底下(含子目錄)找不到任何 .feature 檔。請給含 .feature 的目錄,或直接給 .feature 檔的路徑。")
            files.extend(found)
        elif item.is_file():
            if item.suffix != ".feature":
                errors.append(f"錯誤: {item} 不是 .feature 檔。請給副檔名是 .feature 的檔案,或含 .feature 的目錄。")
            else:
                files.append(item)
        else:
            errors.append(f"錯誤: 找不到 {item}。請給存在的 .feature 檔或目錄路徑。")
    return files, errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="+", type=Path, metavar="PATH", help="要檢查的 .feature 檔或目錄,可給多個;目錄會遞迴找底下所有 *.feature")
    parser.add_argument("--json", action="store_true", help='改以 JSON 輸出:{"passed": bool, "files": [...], "issues": [{file, line, level, rule, message}]}')
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    files, errors = collect_files(args.paths)
    if errors:
        for message in errors:
            print(message, file=sys.stderr)
        return 2

    registry: dict[str, StepSeen] = {}
    issues: list[Issue] = []
    for path in files:
        try:
            issues.extend(check_file(path, str(path), registry))
        except UnicodeDecodeError:
            print(f"錯誤: {path} 不是 UTF-8 編碼。請把它轉存成 UTF-8 再執行。", file=sys.stderr)
            return 2

    error_count = sum(1 for issue in issues if issue.level == "error")
    warning_count = len(issues) - error_count
    passed = error_count == 0

    if args.json:
        report = {"passed": passed, "files": [str(path) for path in files], "issues": [asdict(issue) for issue in issues]}
        json.dump(report, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
    else:
        for issue in issues:
            print(f"{issue.file}:{issue.line} [{issue.level}] {issue.message}")

    verdict = "通過" if passed else "不通過"
    print(f"檢查 {len(files)} 個檔:{error_count} 個 error、{warning_count} 個 warning,{verdict}", file=sys.stderr)
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
