# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""檢查專案 constitution/ 資料夾裡每個憲法檔的結構。

檢查項目:
  路徑合法      每個檔是 <Skill>/<產出物>.md 或 _shared/<主題>.md;合法的產出物來自本 skill 同層
                每支 Skill 的 constitution-artifacts.json 的 artifacts(輸出的 legal_artifacts 是完整清單)
  applies_to    _shared/ 的檔有 applies_to 檔頭,列出的每個 <skill>/<產出物> 都合法;其他檔沒有 applies_to
  Rule 格式     每個 # 標題都是 `# Rule N [must|should] - 名稱`,N 從 1 起連號,每條都有 `- 為什麼:`
  example 成對  每條 Rule 至少有一個 ## good example 與一個 ## bad example,每個 example 都附 code block
  取代合法      `- 取代:<skill>/rules/<規範檔>〈Rule 名稱〉` 指到的規範檔與 Rule 存在,Skill 是這條條文管的產出物
                所屬的 Skill,而且不在各支 Skill 的 constitution-artifacts.json 列的不可取代範圍
結果以 JSON 寫到 stdout;有任何一項不過時 exit code 是 1。
"""

import argparse
import json
import re
import sys
from pathlib import Path

DECLARATION = "constitution-artifacts.json"

RULE_HEADING = re.compile(r"^# Rule (\d+) \[(must|should)\] - \S")
FRONT_APPLIES = re.compile(r"^applies_to:\s*\[(.*)\]\s*$")
REPLACE_LINE = re.compile(r"^- 取代[:：]\s*`?([\w-]+)/rules/([^`〈]+?)`?\s*〈(.+)〉\s*$")
SKILL_RULE = re.compile(r"^# Rule \d+ \[(?:must|should)\] - (.+?)\s*$", re.MULTILINE)

CHECK_PATH = "路徑合法"
CHECK_APPLIES = "applies_to"
CHECK_RULE = "Rule 格式"
CHECK_EXAMPLE = "example 成對"
CHECK_REPLACE = "取代合法"


def load_declarations(skills_dir: Path) -> tuple[dict[str, set[str]], dict, list[str]]:
    """讀同層每支 Skill 的宣告檔;回傳 (每支 Skill 的合法產出物, 不可取代的範圍, 宣告檔的問題)。"""
    artifacts: dict[str, set[str]] = {}
    locked: dict = {"整支 Skill": {}, "Rule 名稱": {}, "規範檔": {}, "Skill 的規範檔": {}, "Rule": {}}
    problems: list[str] = []
    for path in sorted(skills_dir.glob(f"*/{DECLARATION}")):
        skill = path.parent.name
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            problems.append(f"{skill}/{DECLARATION} 不是合法的 JSON:{error}")
            continue
        names = data.get("artifacts", {}) if isinstance(data, dict) else None
        lock = data.get("locked", {}) if isinstance(data, dict) else None
        if not isinstance(names, dict) or not isinstance(lock, dict):
            problems.append(f"{skill}/{DECLARATION} 要有 artifacts 與 locked 兩個物件")
            continue
        artifacts[skill] = set(names)
        if lock.get("skill"):
            locked["整支 Skill"][skill] = lock["skill"]
        for rule_file, reason in lock.get("files", {}).items():
            locked["Skill 的規範檔"][f"{skill}/rules/{rule_file}"] = reason
        for key, reason in lock.get("rules", {}).items():
            locked["Rule"][f"{skill}/rules/{key}"] = reason
        shared = data.get("global_locked", {})
        locked["規範檔"].update(shared.get("files", {}))
        locked["Rule 名稱"].update(shared.get("rule_names", {}))
    return artifacts, locked, problems


def split_front(lines: list[str]) -> tuple[list[str] | None, list[str], int]:
    """拆出檔頭;回傳 (檔頭的行或 None, 本文的行, 本文第一行的行號)。"""
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                return lines[1:i], lines[i + 1 :], i + 2
        return lines[1:], [], len(lines) + 1
    return None, lines, 1


def check_body(rel: str, body: list[str], first_line: int, bad) -> list[dict]:
    """檢查本文的 Rule 與 example;回傳每條 Rule(含它的取代行)。"""
    rules: list[dict] = []
    current: dict | None = None
    section: dict | None = None
    in_fence = False
    for offset, line in enumerate(body):
        lineno = first_line + offset
        if line.startswith("```"):
            in_fence = not in_fence
            if in_fence and section is not None:
                section["fence"] = True
            continue
        if in_fence:
            continue
        if line.startswith("# "):
            m = RULE_HEADING.match(line)
            if not m:
                bad(CHECK_RULE, rel, f"第 {lineno} 行", f"標題「{line.strip()}」不是 `# Rule N [must|should] - 名稱`")
                current = None
                section = None
                continue
            current = {"no": int(m.group(1)), "line": lineno, "why": False, "sections": [], "replaces": []}
            rules.append(current)
            section = None
        elif line.startswith("## "):
            title = line[3:].strip()
            if current is None:
                bad(CHECK_EXAMPLE, rel, f"第 {lineno} 行", f"「{title}」不在任何一條 Rule 底下")
                continue
            if title not in ("good example", "bad example"):
                bad(CHECK_EXAMPLE, rel, f"第 {lineno} 行", f"「## {title}」只能是 `## good example` 或 `## bad example`")
                section = None
                continue
            section = {"kind": title.split()[0], "line": lineno, "fence": False}
            current["sections"].append(section)
        elif current is not None and section is None and line.startswith("- 為什麼:"):
            current["why"] = True
        elif current is not None and section is None and line.startswith("- 取代"):
            current["replaces"].append({"line": lineno, "text": line.strip()})
        elif current is None and line.strip():
            bad(CHECK_RULE, rel, f"第 {lineno} 行", "第一條 Rule 之前有內容;檔頭以外的內容都要放在某一條 Rule 底下")
    if in_fence:
        bad(CHECK_EXAMPLE, rel, "檔尾", "有 code block 沒有用 ``` 收尾")

    if not rules:
        bad(CHECK_RULE, rel, "全檔", "沒有任何一條 `# Rule N [must|should] - 名稱`")
    for expected, rule in enumerate(rules, start=1):
        where = f"第 {rule['line']} 行 Rule {rule['no']}"
        if rule["no"] != expected:
            bad(CHECK_RULE, rel, where, f"流水號是 {rule['no']},照順序應該是 {expected}")
        if not rule["why"]:
            bad(CHECK_RULE, rel, where, "desc 沒有 `- 為什麼:` 這一行")
        kinds = [s["kind"] for s in rule["sections"]]
        if "good" not in kinds or "bad" not in kinds:
            bad(CHECK_EXAMPLE, rel, where, f"要至少一個 good example 與一個 bad example,現在是 {kinds or '沒有 example'}")
        for s in rule["sections"]:
            if not s["fence"]:
                bad(CHECK_EXAMPLE, rel, f"第 {s['line']} 行 {s['kind']} example", "沒有附 code block")
    return rules


def check_replaces(rel: str, rules: list[dict], target_skills: set[str], skills_dir: Path, locked: dict, bad) -> None:
    """檢查每一行取代:指到的 Rule 存在、屬於這條條文管的 Skill、不在不可取代的範圍。"""
    for rule in rules:
        for item in rule["replaces"]:
            where = f"第 {item['line']} 行 Rule {rule['no']}"
            m = REPLACE_LINE.match(item["text"])
            if not m:
                bad(CHECK_REPLACE, rel, where, "取代要寫成 `- 取代:<skill>/rules/<規範檔>〈Rule 名稱〉`")
                continue
            skill, rule_file, name = m.group(1), m.group(2).strip(), m.group(3).strip()
            key = f"{skill}/rules/{rule_file}〈{name}〉"
            if skill not in target_skills:
                bad(CHECK_REPLACE, rel, where, f"取代的是 {skill} 的規範,但這條條文管的產出物屬於 {', '.join(sorted(target_skills))}")
                continue
            path = skills_dir / skill / "rules" / rule_file
            if not path.is_file():
                bad(CHECK_REPLACE, rel, where, f"找不到規範檔 {skill}/rules/{rule_file}")
                continue
            names = SKILL_RULE.findall(path.read_text(encoding="utf-8"))
            if name not in names:
                bad(CHECK_REPLACE, rel, where, f"{skill}/rules/{rule_file} 裡沒有〈{name}〉;現有的是 " + "、".join(f"〈{n}〉" for n in names))
                continue
            if skill in locked.get("整支 Skill", {}):
                bad(CHECK_REPLACE, rel, where, f"{skill} 的規範不可取代:{locked['整支 Skill'][skill]}")
            elif rule_file in locked.get("規範檔", {}):
                bad(CHECK_REPLACE, rel, where, f"{rule_file} 不可取代:{locked['規範檔'][rule_file]}")
            elif f"{skill}/rules/{rule_file}" in locked.get("Skill 的規範檔", {}):
                reason = locked["Skill 的規範檔"][f"{skill}/rules/{rule_file}"]
                bad(CHECK_REPLACE, rel, where, f"{skill}/rules/{rule_file} 整個檔不可取代:{reason}")
            elif name in locked.get("Rule 名稱", {}):
                bad(CHECK_REPLACE, rel, where, f"〈{name}〉不可取代:{locked['Rule 名稱'][name]}")
            elif key in locked.get("Rule", {}):
                bad(CHECK_REPLACE, rel, where, f"〈{name}〉不可取代:{locked['Rule'][key]}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="檢查專案 constitution/ 資料夾裡每個憲法檔的路徑、applies_to 檔頭、Rule 格式、good/bad example 與取代的對象。"
    )
    parser.add_argument(
        "--constitution",
        required=True,
        help="專案根目錄底下的 constitution 資料夾(裡面是 <skill>/<產出物>.md 與 _shared/),不是單一個檔",
    )
    parser.add_argument(
        "--skills",
        help=f"放各支 Skill 的資料夾(每支 Skill 底下有 {DECLARATION});預設是這支腳本往上兩層,通常不用給",
    )
    args = parser.parse_args()

    root = Path(args.constitution)
    if not root.is_dir():
        print(
            f"找不到資料夾 {root};--constitution 要給專案根目錄底下的 constitution 資料夾,不是單一個憲法檔",
            file=sys.stderr,
        )
        return 2

    skills_dir = Path(args.skills).resolve() if args.skills else Path(__file__).resolve().parents[2]
    artifacts, locked, problems = load_declarations(skills_dir)
    if problems:
        print("宣告檔讀不了:" + ";".join(problems), file=sys.stderr)
        return 2
    if not any(artifacts.values()):
        print(
            f"在 {skills_dir} 找不到任何宣告了產出物的 {DECLARATION};"
            "這支腳本要放在和各支 Skill 同一層的 constitution/scripts/ 底下,或用 --skills 指到那一層",
            file=sys.stderr,
        )
        return 2
    legal_ids = {f"{s}/{a}" for s, names in artifacts.items() for a in names}
    owners = sorted(s for s, names in artifacts.items() if names)

    violations: dict[str, list[dict]] = {
        CHECK_PATH: [], CHECK_APPLIES: [], CHECK_RULE: [], CHECK_EXAMPLE: [], CHECK_REPLACE: []
    }

    def bad(check: str, file: str, where: str, message: str) -> None:
        violations[check].append({"file": file, "where": where, "message": message})

    files = sorted(p for p in root.rglob("*") if p.is_file())
    summary = []
    for path in files:
        rel = path.relative_to(root).as_posix()
        parts = rel.split("/")
        shared = len(parts) == 2 and parts[0] == "_shared"
        if path.suffix != ".md":
            bad(CHECK_PATH, rel, "路徑", "憲法檔只能是 .md")
            continue
        if not shared:
            if len(parts) != 2:
                bad(CHECK_PATH, rel, "路徑", "要是 <Skill>/<產出物>.md 或 _shared/<主題>.md")
                continue
            skill, artifact = parts[0], path.stem
            if not artifacts.get(skill):
                bad(CHECK_PATH, rel, "路徑", f"「{skill}」沒有宣告受憲法約束的產出物;可以用的是 {', '.join(owners)}")
                continue
            if artifact not in artifacts.get(skill, set()):
                legal = ", ".join(sorted(artifacts.get(skill, set()))) or "(沒有)"
                bad(CHECK_PATH, rel, "路徑", f"{skill} 沒有「{artifact}」這個產出物;可以用的是 {legal}")

        lines = path.read_text(encoding="utf-8").splitlines()
        front, body, first_line = split_front(lines)
        applies: list[str] = []
        if front is not None:
            for line in front:
                m = FRONT_APPLIES.match(line.strip())
                if m:
                    applies = [x.strip() for x in m.group(1).split(",") if x.strip()]
        if shared:
            if not applies:
                bad(CHECK_APPLIES, rel, "檔頭", "_shared/ 的檔要有 `---` 包住的 `applies_to: [<skill>/<產出物>, ...]`")
            elif len(applies) < 2:
                bad(CHECK_APPLIES, rel, "檔頭", f"applies_to 只有 {applies};只管一種產出物的條文放 <skill>/<產出物>.md")
            for item in applies:
                if item not in legal_ids:
                    bad(CHECK_APPLIES, rel, "檔頭", f"applies_to 的「{item}」不是合法的 <skill>/<產出物>")
        elif front is not None:
            bad(CHECK_APPLIES, rel, "檔頭", "只有 _shared/ 的檔才有檔頭;這個檔的約束對象就是它的路徑")

        rules = check_body(rel, body, first_line, bad)
        targets = applies if shared else [rel[:-3]]
        check_replaces(rel, rules, {t.split("/")[0] for t in targets}, skills_dir, locked, bad)
        summary.append({"file": rel, "rules": len(rules), "applies_to": targets})

    checks = [
        {"check": name, "result": "不過" if items else "過", "violations": items}
        for name, items in violations.items()
    ]
    passed = all(not items for items in violations.values())
    print(
        json.dumps(
            {"constitution": str(root), "passed": passed, "legal_artifacts": sorted(legal_ids),
             "files": summary, "checks": checks},
            ensure_ascii=False,
            indent=2,
        )
    )
    print(f"檢查了 {len(files)} 個檔,{sum(len(v) for v in violations.values())} 個不符項", file=sys.stderr)
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
