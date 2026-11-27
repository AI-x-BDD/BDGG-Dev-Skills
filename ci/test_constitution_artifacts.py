"""check_constitution.py 讀各支 Skill 的 constitution-artifacts.json:新增 Skill 不用改腳本,鎖住的範圍會被擋下。"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / ".agents" / "skills"
CHECKER = SKILLS / "constitution" / "scripts" / "check_constitution.py"

ARTICLE = """# Rule 1 [must] - 測試用的條文
- 要求一件看得到的事
{replace}- 為什麼:測試

## good example
- 符合
```
ok
```

## bad example
- 不符合
```
ng
```
"""
RULES = "# Rule 1 [must] - 可以被取代的\n- x\n- 為什麼:y\n\n# Rule 2 [must] - 鎖住的\n- x\n- 為什麼:y\n"


def run(constitution: Path, skills: Path) -> tuple[int, dict]:
    result = subprocess.run(
        [sys.executable, str(CHECKER), "--constitution", str(constitution), "--skills", str(skills)],
        capture_output=True, text=True, encoding="utf-8",
    )
    return result.returncode, json.loads(result.stdout) if result.stdout.strip() else {}


def messages(report: dict) -> list[str]:
    return [v["message"] for c in report["checks"] for v in c["violations"]]


class DeclarationTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.skills = base / "skills"
        self.constitution = base / "constitution"
        skill = self.skills / "newskill"
        (skill / "rules").mkdir(parents=True)
        (skill / "rules" / "寫法-規範.md").write_text(RULES, encoding="utf-8")
        (skill / "rules" / "整檔鎖-規範.md").write_text(RULES, encoding="utf-8")
        (skill / "constitution-artifacts.json").write_text(json.dumps({
            "artifacts": {"report": "新 Skill 的產出物"},
            "locked": {"files": {"整檔鎖-規範.md": "流程契約"}, "rules": {"寫法-規範.md〈鎖住的〉": "流程契約"}},
        }, ensure_ascii=False), encoding="utf-8")
        (self.constitution / "newskill").mkdir(parents=True)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write(self, replace: str = "") -> None:
        line = f"- 取代:{replace}\n" if replace else ""
        (self.constitution / "newskill" / "report.md").write_text(ARTICLE.format(replace=line), encoding="utf-8")

    def test_new_skill_is_legal_without_touching_the_script(self) -> None:
        self.write()
        code, report = run(self.constitution, self.skills)
        self.assertEqual(code, 0, report)
        self.assertEqual(report["legal_artifacts"], ["newskill/report"])

    def test_undeclared_artifact_is_rejected(self) -> None:
        self.write()
        (self.constitution / "newskill" / "other.md").write_text(ARTICLE.format(replace=""), encoding="utf-8")
        (self.constitution / "ghost").mkdir()
        (self.constitution / "ghost" / "x.md").write_text(ARTICLE.format(replace=""), encoding="utf-8")
        code, report = run(self.constitution, self.skills)
        self.assertEqual(code, 1)
        text = "\n".join(messages(report))
        self.assertIn("newskill 沒有「other」這個產出物", text)
        self.assertIn("「ghost」沒有宣告受憲法約束的產出物", text)

    def test_replace_respects_locks(self) -> None:
        self.write("newskill/rules/寫法-規範.md〈可以被取代的〉")
        self.assertEqual(run(self.constitution, self.skills)[0], 0)
        self.write("newskill/rules/寫法-規範.md〈鎖住的〉")
        code, report = run(self.constitution, self.skills)
        self.assertEqual(code, 1)
        self.assertIn("〈鎖住的〉不可取代", "\n".join(messages(report)))
        self.write("newskill/rules/整檔鎖-規範.md〈可以被取代的〉")
        code, report = run(self.constitution, self.skills)
        self.assertEqual(code, 1)
        self.assertIn("整個檔不可取代", "\n".join(messages(report)))


class RepoDeclarationTest(unittest.TestCase):
    """repo 裡每一份宣告檔點名的規範檔與 Rule 都真的存在,改 Rule 名稱時這裡會先紅。"""

    def test_every_locked_target_exists(self) -> None:
        import re
        heading = re.compile(r"^# Rule \d+ \[(?:must|should)\] - (.+?)\s*$", re.MULTILINE)
        declarations = sorted(SKILLS.glob("*/constitution-artifacts.json"))
        self.assertGreaterEqual(len(declarations), 14)
        for path in declarations:
            locked = json.loads(path.read_text(encoding="utf-8")).get("locked", {})
            rules_dir = path.parent / "rules"
            for name in locked.get("files", {}):
                self.assertTrue((rules_dir / name).is_file(), f"{path}: {name}")
            for key in locked.get("rules", {}):
                rule_file, rule_name = re.match(r"(.+?)〈(.+)〉$", key).groups()
                names = heading.findall((rules_dir / rule_file).read_text(encoding="utf-8"))
                self.assertIn(rule_name, names, f"{path}: {key}")

    def test_bdd_artifacts_are_legal_and_locks_hold(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "constitution"
            cases = {
                "spec-by-example/acceptance.md": "",
                "dsl-refine/feature.md": "",
                "bdd/product-code.md": "",
                "bdd/step-definition.md": "- 取代:bdd/rules/glue-規範.md〈依領域物件分檔,不依 feature 分檔〉\n",
                "dsl-refine/dsl.md": "- 取代:dsl-refine/rules/展開-規範.md〈每個 Example 只有一個 When〉\n",
            }
            for rel, replace in cases.items():
                target = root / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(ARTICLE.format(replace=replace), encoding="utf-8")
            code, report = run(root, SKILLS)
            found = messages(report)
            self.assertEqual(code, 1)
            self.assertEqual(len(found), 1, found)
            self.assertIn("dsl-refine 的規範不可取代", found[0])


if __name__ == "__main__":
    unittest.main()
