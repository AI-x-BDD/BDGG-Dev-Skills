"""ci/check_private_values.py:skills 裡不能有本機私人值(issue #19)。

fixture 是暫存目錄裡的 .agents/skills/<名稱>/,一次放一個檔。
涵蓋:
- 對照組:通用值(/home/dev/projects/、~/.claude/skills/、/tmp/claude-session-7f3a/、192.168.1.50、192.168.10.20、registry.home.example/)→ 通過
- 家目錄、/tmp/claude-<數字>/、192.168.0.x、內網網域(punycode 與中文)→ 各自判不過;fixture 都是假值(不是任何真實環境),公開版不必替換
- .claude/skills 那一份也掃
- 這個 repo 現在的兩份 skills → 通過
用法:python3 -m unittest ci.test_check_private_values(只用標準函式庫)
"""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "ci" / "check_private_values.py"

CLEAN = """ln -s /home/dev/projects/ch5-1a2b/node_modules ../ch5-1a2b-wt-E1-p4/node_modules
uv run ~/.claude/skills/implement/scripts/run_evidence.py --dir /tmp/claude-session-7f3a/evidence-E1-p13
人工驗證用 `http://192.168.1.50:3000`;反向代理轉到 192.168.10.20
build 把 image 推到 `registry.home.example/tools/photo-albums`
"""


class CheckPrivateValuesTest(unittest.TestCase):
    def run_on(self, text: str, top: str = ".agents/skills") -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp) / top / "demo" / "rules"
            skill.mkdir(parents=True)
            (skill / "範例-規範.md").write_text(text, encoding="utf-8")
            return subprocess.run([sys.executable, str(SCRIPT), "--root", tmp], capture_output=True, text=True)

    def test_generic_values_pass(self) -> None:
        result = self.run_on(CLEAN)
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_private_values_fail(self) -> None:
        cases = {
            "家目錄": "ln -s /home/someone/Desktop/Projects/app/node_modules ../wt/node_modules",
            "session 暫存區": "對照表在 `/tmp/claude-1001/session-0000/`",
            "家裡區網": "用手機連 `http://192.168.0.23:3000` 檢查顯示",
            "內網網域": "推到 https://demo.home.example.tw/x",
        }
        for kind, line in cases.items():
            with self.subTest(kind=kind):
                result = self.run_on(CLEAN + line + "\n")
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn(kind, result.stdout)
                self.assertIn("範例-規範.md:5", result.stdout)

    def test_chinese_domain_fails(self) -> None:
        result = self.run_on("登入 https://demo.home.範例.tw\n")
        self.assertEqual(result.returncode, 1, result.stdout)

    def test_claude_copy_is_scanned(self) -> None:
        result = self.run_on("cd /home/someone/projects\n", top=".claude/skills")
        self.assertEqual(result.returncode, 1, result.stdout)

    def test_repo_skills_pass(self) -> None:
        result = subprocess.run([sys.executable, str(SCRIPT), "--root", str(ROOT)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout)


if __name__ == "__main__":
    unittest.main()
