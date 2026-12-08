# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "gherkin-official>=43,<44",
# ]
# ///
"""核對介面欄位盤點表涵蓋這次 Plan 每個端點的每一種 When,而且每一列的格式對。

只看 --features 底下標了 `@<NNN>-旅程N` 的 Example(Scenario Outline 看 Examples 區塊的 tag);端點是 --features 底下的第一層資料夾名稱。
盤點表是 Markdown 表格,五欄依序是端點、When、介面依據、跟著變的欄位、處理;處理只能是 驗、退回 或 不變,處理是 不變 時跟著變的欄位寫 無。
結果以 JSON 寫到 stdout;有任何一項不過時 exit code 是 1,解析失敗或參數錯誤時是 2。
"""

import argparse
import json
import re
import sys
from pathlib import Path

from gherkin.errors import CompositeParserException, ParserError
from gherkin.parser import Parser

ACTIONS = {"驗", "退回", "不變"}


def fail(message: str) -> int:
    print(f"錯誤: {message}", file=sys.stderr)
    return 2


def scenarios(children: list[dict]):
    for child in children:
        if "scenario" in child:
            yield child["scenario"]
        elif "rule" in child:
            yield from scenarios(child["rule"]["children"])


def in_plan(scenario: dict, journey: re.Pattern) -> bool:
    names = [t["name"] for t in scenario["tags"]]
    for block in scenario.get("examples", []):
        names += [t["name"] for t in block["tags"]]
    return any(journey.fullmatch(n) for n in names)


def when_texts(steps: list[dict]):
    kind = "Given"
    for step in steps:
        word = step["keyword"].strip()
        if word in ("Given", "When", "Then"):
            kind = word
        if kind == "When":
            yield step["text"], step["location"]["line"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--features", required=True, type=Path, help="Truth 的端點資料夾(specs/truth/features),底下每個資料夾是一個端點")
    parser.add_argument("--plan", required=True, help="這次 Plan 的三位數編號,例如 002;只看標了 @002-旅程N 的 Example")
    parser.add_argument("--inventory", required=True, type=Path, help="介面欄位盤點表的路徑(Plan 的 features/介面欄位盤點.md)")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    if not args.features.is_dir():
        return fail(f"{args.features} 不是資料夾。請給 specs/truth/features 的路徑。")
    if not re.fullmatch(r"\d{3}", args.plan):
        return fail(f"--plan 是 {args.plan};請給三位數的 Plan 編號,例如 002。")
    journey = re.compile(rf"@{args.plan}-旅程\d+")

    whens: dict[tuple[str, str], list[str]] = {}
    for endpoint_dir in sorted(p for p in args.features.iterdir() if p.is_dir()):
        for feature_path in sorted(endpoint_dir.glob("*.feature")):
            try:
                document = Parser().parse(feature_path.read_text(encoding="utf-8"))
            except (CompositeParserException, ParserError) as error:
                return fail(f"{feature_path} 解析失敗:{error};請照錯誤訊息的行號修正後再跑。")
            feature = document.get("feature")
            if not feature:
                continue
            for scenario in scenarios(feature["children"]):
                if in_plan(scenario, journey):
                    for text, line in when_texts(scenario["steps"]):
                        whens.setdefault((endpoint_dir.name, text), []).append(f"{feature_path.relative_to(args.features)}:{line}")

    format_violations = []
    rows: dict[tuple[str, str], list[str]] = {}
    if not args.inventory.is_file():
        format_violations.append({"line": 0, "reason": f"找不到盤點表 {args.inventory};依骨架 templates/介面欄位盤點.md 寫在 Plan 的 features/ 底下"})
    else:
        for number, raw in enumerate(args.inventory.read_text(encoding="utf-8").splitlines(), start=1):
            line = raw.strip()
            if not line.startswith("|") or set(line) <= set("|-: "):
                continue
            cells = [c.strip() for c in line.strip("|").split("|")]
            if cells[:2] == ["端點", "When"]:
                continue
            if len(cells) != 5:
                format_violations.append({"line": number, "reason": f"第 {number} 行有 {len(cells)} 欄;盤點表固定五欄:端點、When、介面依據、跟著變的欄位、處理"})
                continue
            endpoint, when, source, field, action = cells
            if action not in ACTIONS:
                format_violations.append({"line": number, "reason": f"第 {number} 行的處理是「{action}」;只能寫 驗、退回 或 不變"})
            if not source:
                format_violations.append({"line": number, "reason": f"第 {number} 行沒有寫介面依據;寫到契約、原型或輸出格式的檔名與元素"})
            if action == "不變" and field != "無":
                format_violations.append({"line": number, "reason": f"第 {number} 行處理是 不變,跟著變的欄位卻寫「{field}」;不變時寫 無"})
            if action in ("驗", "退回") and field in ("", "無"):
                format_violations.append({"line": number, "reason": f"第 {number} 行處理是 {action},卻沒有寫是哪一個欄位"})
            rows.setdefault((endpoint, when.strip("`")), []).append(action)

    missing = [
        {"line": 0, "reason": f"{endpoint} 的 When「{text}」({'、'.join(where)})在盤點表沒有任何一列;打開這個端點的介面依據,列出跟著它變的欄位"}
        for (endpoint, text), where in sorted(whens.items())
        if (endpoint, text) not in rows
    ]
    extra = [
        {"line": 0, "reason": f"盤點表有 {endpoint} 的 When「{text}」,這次 Plan 的 Feature File 裡沒有這一句;照 Feature File 的原文寫,或拿掉這一列"}
        for (endpoint, text) in sorted(rows)
        if (endpoint, text) not in whens
    ]

    checks = [
        {"rule": "盤點表每一列格式對", "source": "templates/介面欄位盤點.md", "result": "不過" if format_violations else "過", "violations": format_violations},
        {"rule": "每個端點的每一種 When 都有盤點", "source": "展開-規範.md", "result": "不過" if missing or extra else "過", "violations": missing + extra},
    ]
    passed = all(c["result"] == "過" for c in checks)
    returned = sorted({f"{e}|{w}" for (e, w), acts in rows.items() if "退回" in acts})
    report = {"inventory": str(args.inventory), "passed": passed, "checks": checks, "stats": {"whens": len(whens), "rows": sum(len(v) for v in rows.values()), "returned": returned}}
    print(f"{len(whens)} 種 When,{len(missing)} 種沒有盤點,{len(format_violations)} 個格式不符", file=sys.stderr)
    json.dump(report, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
