"""掃 .agents/skills 與 .claude/skills 的文字檔,找出寫死的本機私人值(issue #19)。

範例常從實跑貼進來,真實的家目錄、session 暫存區與家裡區網位址就跟著進了 Skill;
這個 repo 會公開到學院 GitHub,道館四送件前清過一次又長回來,所以由 CI 擋。
命中的樣式:
- 家目錄:`/home/<名字>/`,`/home/dev/` 是範例約定的通用家目錄,不算
- session 暫存區:`/tmp/claude-<數字>/`
- 家裡區網:`192.168.0.<數字>`(範例改用 `192.168.1.50` 這類通用位址)
- 內網網域:`*.home.<網域>.tw`(ASCII、punycode 或中文網域);樣式不寫出真實網域,這支守門也會公開
用法:python3 ci/check_private_values.py [--root <repo 根目錄>];有命中時逐行列出位置並 exit 1,沒有就 exit 0。
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PATTERNS = {
    "家目錄": re.compile(r"/home/(?!dev/)[A-Za-z_][A-Za-z0-9_.-]*/"),
    "session 暫存區": re.compile(r"/tmp/claude-\d+/"),
    "家裡區網": re.compile(r"(?<![\d.])192\.168\.0\.\d{1,3}(?![\d])"),
    "內網網域": re.compile(r"\.home\.(?:[A-Za-z0-9-]+|[^\x00-\x7f]+)\.tw(?![A-Za-z0-9-])"),
}
SCANNED = (".agents/skills", ".claude/skills")


def scan(root: Path) -> list[str]:
    hits: list[str] = []
    for top in SCANNED:
        base = root / top
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            if not path.is_file():
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            for number, line in enumerate(text.splitlines(), 1):
                for kind, pattern in PATTERNS.items():
                    for match in pattern.finditer(line):
                        hits.append(f"{path.relative_to(root)}:{number}: {kind} {match.group(0)}")
    return hits


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    args = parser.parse_args()
    hits = scan(args.root)
    for hit in hits:
        print(hit)
    if hits:
        print(f"不過 skills 裡有 {len(hits)} 處本機私人值,範例改用通用值(/home/dev/projects/、~/.claude/skills/、/tmp/claude-session-…/、192.168.1.50)")
        return 1
    print("沒有本機私人值")
    return 0


if __name__ == "__main__":
    sys.exit(main())
