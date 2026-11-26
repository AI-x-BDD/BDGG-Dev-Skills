#!/usr/bin/env python3
"""核對或同步共用檔:shared/ 底下的正本與它散在各支 Skill 裡的複本。

對照表在 shared/manifest.json 的 files:key 是正本路徑(相對 repo 根),值是複本清單
[{"skill": <Skill 名稱>, "path": <Skill 內的相對路徑>}]。每份複本在 .agents/skills/<skill>/<path>
與 .claude/skills/<skill>/<path> 兩處都要和正本逐位元相同。

預設是比對模式:列出每一份不同或缺少的複本,有任何一份不符就 exit 1。
--write:把正本複製到兩處的所有複本(必要時建目錄),之後再比對一次。
正本不存在時不會有東西可以複製,一律回報「正本不存在」並算不過。
manifest 讀不到或格式不對時 exit 2。只用標準函式庫。
"""

import argparse
import json
import shutil
import sys
from pathlib import Path

MIRRORS = [Path(".agents") / "skills", Path(".claude") / "skills"]


def load_manifest(path: Path) -> dict[str, list[dict]]:
    if not path.is_file():
        print(f"錯誤: 找不到 {path};--manifest 要給 shared/manifest.json 的路徑。", file=sys.stderr)
        sys.exit(2)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        print(f"錯誤: {path} 不是合法的 JSON:{error}", file=sys.stderr)
        sys.exit(2)
    files = data.get("files") if isinstance(data, dict) else None
    if not isinstance(files, dict) or not all(
        isinstance(copies, list) and all(isinstance(c, dict) and {"skill", "path"} <= set(c) for c in copies)
        for copies in files.values()
    ):
        print(f"錯誤: {path} 要有 files 物件,值是 [{{\"skill\": ..., \"path\": ...}}] 清單。", file=sys.stderr)
        sys.exit(2)
    return files


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent, help="repo 根目錄(底下有 shared/、.agents/skills、.claude/skills),預設為這支腳本上一層")
    parser.add_argument("--manifest", type=Path, default=None, help="對照表路徑,預設為 <root>/shared/manifest.json")
    parser.add_argument("--write", action="store_true", help="把正本複製到所有複本,再比對一次")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    root = args.root.resolve()
    files = load_manifest(args.manifest or root / "shared" / "manifest.json")
    problems: list[str] = []
    written = 0

    for source_rel, copies in files.items():
        source = root / source_rel
        if not source.is_file():
            problems.append(f"正本不存在 {source_rel}(要先寫好正本,{len(copies)} 份複本無從同步)")
            continue
        content = source.read_bytes()
        for copy in copies:
            for mirror in MIRRORS:
                target = root / mirror / copy["skill"] / copy["path"]
                if args.write and (not target.is_file() or target.read_bytes() != content):
                    if not (root / mirror / copy["skill"]).is_dir():
                        problems.append(f"Skill 不存在 {(mirror / copy['skill']).as_posix()}(manifest 寫錯 Skill 名稱?)")
                        continue
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source, target)
                    written += 1
                rel = (mirror / copy["skill"] / copy["path"]).as_posix()
                if not target.is_file():
                    problems.append(f"缺少複本 {rel}(正本 {source_rel})")
                elif target.read_bytes() != content:
                    problems.append(f"複本不同 {rel}(正本 {source_rel});改共用檔只改正本,再跑 python3 ci/sync_shared.py --write")

    if args.write:
        print(f"寫入 {written} 份複本")
    for problem in dict.fromkeys(problems):
        print(f"不過 {problem}")
    if not problems:
        print(f"共用檔全部同步({len(files)} 份正本)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
