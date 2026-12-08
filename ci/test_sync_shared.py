"""ci/sync_shared.py:共用檔的正本與各支 Skill 裡的複本(.agents/skills 與 .claude/skills 兩處)要逐位元相同。

對照組:先 --write 同步、比對要過;故意改壞一份複本要 exit 1 並列出那一份,--write 之後回到 exit 0;
正本不存在要回報「正本不存在」並算不過;少一份複本要回報「缺少複本」。
用法:python3 -m unittest ci.test_sync_shared(只用標準函式庫)
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SYNC = Path(__file__).resolve().parent / "sync_shared.py"


def run(root: Path, *args: str) -> tuple[int, str]:
    done = subprocess.run([sys.executable, str(SYNC), "--root", str(root), *args], capture_output=True, text=True, encoding="utf-8")
    return done.returncode, done.stdout + done.stderr


class SyncSharedTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "shared" / "scripts").mkdir(parents=True)
        (self.root / "shared" / "scripts" / "共用.py").write_text("print('正本')\n", encoding="utf-8")
        for mirror in (".agents", ".claude"):
            for skill in ("甲", "乙"):
                (self.root / mirror / "skills" / skill).mkdir(parents=True)
        manifest = {"files": {
            "shared/scripts/共用.py": [{"skill": "甲", "path": "scripts/共用.py"}, {"skill": "乙", "path": "scripts/共用.py"}],
        }}
        (self.root / "shared" / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_write_then_check_passes(self) -> None:
        code, out = run(self.root)
        self.assertEqual(code, 1, out)  # 還沒同步:四份複本都缺
        self.assertEqual(out.count("缺少複本"), 4, out)
        code, out = run(self.root, "--write")
        self.assertEqual(code, 0, out)
        self.assertTrue((self.root / ".claude" / "skills" / "乙" / "scripts" / "共用.py").is_file())
        self.assertEqual(run(self.root)[0], 0)

    def test_broken_copy_fails_until_write(self) -> None:
        run(self.root, "--write")
        broken = self.root / ".claude" / "skills" / "甲" / "scripts" / "共用.py"
        broken.write_text("print('被改過')\n", encoding="utf-8")
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("複本不同 .claude/skills/甲/scripts/共用.py", out)
        self.assertNotIn(".agents/skills/甲", out)
        self.assertEqual(run(self.root, "--write")[0], 0)
        self.assertEqual(run(self.root)[0], 0)
        self.assertEqual(broken.read_text(encoding="utf-8"), "print('正本')\n")

    def test_missing_source_fails(self) -> None:
        manifest = json.loads((self.root / "shared" / "manifest.json").read_text(encoding="utf-8"))
        manifest["files"]["shared/rules/還沒寫.md"] = [{"skill": "甲", "path": "rules/還沒寫.md"}]
        (self.root / "shared" / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
        code, out = run(self.root, "--write")
        self.assertEqual(code, 1, out)
        self.assertIn("正本不存在 shared/rules/還沒寫.md", out)
        self.assertTrue((self.root / ".agents" / "skills" / "乙" / "scripts" / "共用.py").is_file(), "其他正本照樣同步")

    def test_bad_manifest_exit_2(self) -> None:
        (self.root / "shared" / "manifest.json").write_text("{不是 JSON", encoding="utf-8")
        self.assertEqual(run(self.root)[0], 2)


if __name__ == "__main__":
    unittest.main()
