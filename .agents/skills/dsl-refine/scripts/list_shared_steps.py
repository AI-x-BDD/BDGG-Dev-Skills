# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "gherkin-official>=43,<44",
# ]
# ///
"""列出這次 Plan 的端點 Example 裡,同一句步驟一字不差出現在兩個以上端點的地方。

只看標了 `@<NNN>-旅程N` 的 Example(Scenario Outline 看 Examples 區塊的 tag);端點是 --features 底下的第一層資料夾名稱。
每一句一字不差的步驟列出關鍵字種類(Given 或 When、Then)、出現的端點與檔案行號,再列每個端點和其他端點相同的句子數與比例。
結果是候選,由執行的人依〈同一步驟在不同端點寫出各自的面向〉判斷要不要改寫,不判過或不過;解析失敗或參數錯誤時 exit code 是 2。
"""

import argparse
import json
import re
import sys
from pathlib import Path

from gherkin.errors import CompositeParserException, ParserError
from gherkin.parser import Parser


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


def step_kinds(steps: list[dict]):
    """把 And、But 換成它前面那個 Given、When 或 Then。"""
    kind = "Given"
    for step in steps:
        word = step["keyword"].strip()
        if word in ("Given", "When", "Then"):
            kind = word
        yield kind, step


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--features", required=True, type=Path, help="Truth 的端點資料夾(specs/truth/features),底下每個資料夾是一個端點")
    parser.add_argument("--plan", required=True, help="這次 Plan 的三位數編號,例如 002;只看標了 @002-旅程N 的 Example")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    if not args.features.is_dir():
        return fail(f"{args.features} 不是資料夾。請給 specs/truth/features 的路徑。")
    if not re.fullmatch(r"\d{3}", args.plan):
        return fail(f"--plan 是 {args.plan};請給三位數的 Plan 編號,例如 002。")
    journey = re.compile(rf"@{args.plan}-旅程\d+")

    occurrences: dict[tuple[str, str], list[dict]] = {}
    per_endpoint: dict[str, set[tuple[str, str]]] = {}
    for endpoint_dir in sorted(p for p in args.features.iterdir() if p.is_dir()):
        endpoint = endpoint_dir.name
        for feature_path in sorted(endpoint_dir.glob("*.feature")):
            try:
                document = Parser().parse(feature_path.read_text(encoding="utf-8"))
            except (CompositeParserException, ParserError) as error:
                return fail(f"{feature_path} 解析失敗:{error};請照錯誤訊息的行號修正後再跑。")
            feature = document.get("feature")
            if not feature:
                continue
            for scenario in scenarios(feature["children"]):
                if not in_plan(scenario, journey):
                    continue
                for kind, step in step_kinds(scenario["steps"]):
                    key = (kind, step["text"])
                    per_endpoint.setdefault(endpoint, set()).add(key)
                    occurrences.setdefault(key, []).append(
                        {"endpoint": endpoint, "file": str(feature_path.relative_to(args.features)), "line": step["location"]["line"]}
                    )

    shared = []
    for (kind, text), places in sorted(occurrences.items(), key=lambda item: (item[0][0] != "Then", item[0][1])):
        endpoints = sorted({p["endpoint"] for p in places})
        if len(endpoints) >= 2:
            shared.append({"kind": kind, "text": text, "endpoints": endpoints, "places": places})
    shared_keys = {(s["kind"], s["text"]) for s in shared}

    stats = {}
    for endpoint, keys in sorted(per_endpoint.items()):
        same = keys & shared_keys
        same_then = {k for k in same if k[0] == "Then"}
        stats[endpoint] = {
            "steps": len(keys),
            "shared_with_other_endpoints": len(same),
            "ratio": round(len(same) / len(keys), 2) if keys else 0,
            "then_steps": sum(1 for k in keys if k[0] == "Then"),
            "shared_then": len(same_then),
        }

    report = {"features": str(args.features), "plan": args.plan, "stats": stats, "shared": shared}
    print(f"{len(per_endpoint)} 個端點,{len(shared)} 句一字不差出現在兩個以上端點(其中 Then {sum(1 for s in shared if s['kind'] == 'Then')} 句)", file=sys.stderr)
    json.dump(report, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
