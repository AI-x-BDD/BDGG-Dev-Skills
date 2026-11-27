"""implement 的 run_evidence.py(存證據)與 check_evidence.py(不重跑、只核對存檔)。

夾具是一個暫時的 git repo:`out.txt` 的內容就是「runner 的輸出」,指令是 `cat out.txt`,改 out.txt 就等於改了程式碼與測試結果。
要擋下的:測試之後又改檔才 commit(tree 對不上)、同一個突變沒有理由就當成兩個來源的證據、通過數和 Feature File 的 Scenario 數不符、要做突變的來源沒有突變、突變沒有變紅、
commit 改到規格檔、抽查的計數和存檔不一致;要放行的:正常的一輪、相容擴充的來源沒做突變、沒有重構時沿用 🟢。
用法:python3 -m unittest ci.test_evidence(需要 gherkin-official 與 git;沒有時整組跳過)
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

try:
    import gherkin  # noqa: F401
    HAS_GHERKIN = True
except ImportError:
    HAS_GHERKIN = False

ROOT = Path(os.environ.get("SKILLS_ROOT", Path(__file__).resolve().parent.parent / ".agents" / "skills"))
RUN = ROOT / "implement" / "scripts" / "run_evidence.py"
CHECK = ROOT / "implement" / "scripts" / "check_evidence.py"
GREEN = "2 scenarios passed, 0 failed, 0 skipped\n"
RED = "1 scenario passed, 1 failed, 0 skipped\n"
FEATURE = "Feature: 範例\n\n  Scenario: 第一個\n    Given 有一個東西\n\n  Scenario: 第二個\n    Given 有一個東西\n"
SOURCE = "`features/backend/dsl.md` § 句型「甲」"
OTHER = "`features/backend/dsl.md` § 句型「乙」"


def call(script: Path, *args: str) -> tuple[int, dict]:
    done = subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True, encoding="utf-8")
    try:
        return done.returncode, json.loads(done.stdout)
    except json.JSONDecodeError:
        return done.returncode, {"stdout": done.stdout, "stderr": done.stderr}


@unittest.skipUnless(HAS_GHERKIN and shutil.which("git"), "沒裝 gherkin-official 或沒有 git")
class EvidenceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.repo, self.dir = base / "repo", base / "evidence"
        self.plan = self.repo / "specs" / "plans" / "001-x"
        features = self.repo / "specs" / "truth" / "features" / "backend"
        features.mkdir(parents=True)
        self.plan.mkdir(parents=True)
        for name in ("a.feature", "b.feature"):
            (features / name).write_text(FEATURE, encoding="utf-8")
        (self.plan / "tasks.md").write_text("# Tasks\n", encoding="utf-8")
        (self.repo / "out.txt").write_text(RED, encoding="utf-8")
        self.git("init", "-q")
        self.git("config", "user.email", "t@example.invalid")
        self.git("config", "user.name", "t")
        self.commit("起點")
        self.scope = base / "scope.json"
        self.write_scope(mutate=[SOURCE], compatible=[])
        code, _ = call(RUN, "--dir", str(self.dir), "--repo", str(self.repo), "--init", "--lane", "E2", "--phases", "1", "--model", "sonnet")
        self.assertEqual(code, 0)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def git(self, *args: str) -> str:
        return subprocess.run(["git", "-C", str(self.repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()

    def commit(self, message: str) -> str:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD")

    def write_scope(self, mutate: list[str], compatible: list[str], steps: tuple[str, ...] = ("red", "green", "refactor")) -> None:
        phase = {"number": 1, "runner": "cat out.txt",
                 "green_scope": {"commands": ["cat out.txt"], "command_files": [["features/backend/a.feature"]]},
                 "affected": [{"feature_file": "features/backend/b.feature", "sources": mutate + compatible, "mutate": mutate,
                               "compatible": compatible, "command": "cat out.txt"}],
                 "tasks": [{"id": f"T00{i}", "step": step, "files": ["steps/步驟.py"] if step == "red" else []} for i, step in enumerate(steps, 1)]}
        self.scope.write_text(json.dumps({"phases": [phase]}, ensure_ascii=False), encoding="utf-8")

    def run_tests(self, what: str, label: str, source: str | None = None, reason: str | None = None) -> dict:
        args = ["--dir", str(self.dir), "--repo", str(self.repo), "--scope-file", str(self.scope), "--phase", "1", "--run", what, "--label", label]
        code, result = call(RUN, *args, *(["--source", source] if source else []), *(["--shared-reason", reason] if reason else []))
        self.assertEqual(code, 0, result)
        return result

    def check(self, green: str, *extra: str) -> tuple[int, dict]:
        return call(CHECK, "--dir", str(self.dir), "--scope-file", str(self.scope), "--repo", str(self.repo), "--plan", str(self.plan),
                    "--phase", "1", "--green-commit", green, *extra)

    def go_green(self, mutation: bool = True) -> str:
        """紅燈 → 改成綠 → 全綠的存檔 →(突變並還原)→ commit;回傳 🔴🟢 的 commit。"""
        self.run_tests("runner", "red")
        (self.repo / "out.txt").write_text(GREEN, encoding="utf-8")
        (self.repo / "steps").mkdir(exist_ok=True)
        (self.repo / "steps" / "步驟.py").write_text("# step\n", encoding="utf-8")
        self.assertTrue(self.run_tests("green_scope", "green")["all_green"])
        self.run_tests("affected", "green")
        if mutation:
            (self.repo / "out.txt").write_text(RED, encoding="utf-8")
            self.run_tests("affected", "mutation", SOURCE)
            (self.repo / "out.txt").write_text(GREEN, encoding="utf-8")
        return self.commit("feat: 綠")

    def test_normal_round_passes_without_refactor(self) -> None:
        code, result = self.check(self.go_green())
        self.assertEqual(code, 0, result)
        self.assertEqual(result["untouched_red_files"], [])
        self.assertEqual(len(result["red"]), 1)
        self.assertTrue(any("沿用" in n for n in result["notes"]))

    def test_edit_after_test_fails(self) -> None:
        self.run_tests("runner", "red")
        (self.repo / "out.txt").write_text(GREEN, encoding="utf-8")
        self.run_tests("green_scope", "green")
        self.run_tests("affected", "green")
        (self.repo / "later.py").write_text("# 測試之後才加的\n", encoding="utf-8")
        code, result = self.check(self.commit("feat: 綠"))
        self.assertEqual(code, 1)
        self.assertTrue(any("later.py" in p for p in result["problems"]), result["problems"])

    def test_count_mismatch_fails(self) -> None:
        self.run_tests("runner", "red")
        (self.repo / "out.txt").write_text("1 scenario passed, 0 failed, 0 skipped\n", encoding="utf-8")
        self.run_tests("green_scope", "green")
        self.run_tests("affected", "green")
        code, result = self.check(self.commit("feat: 少跑一個"))
        self.assertEqual(code, 1)
        self.assertTrue(any("預期 2 個" in p for p in result["problems"]), result["problems"])

    def test_missing_mutation_fails(self) -> None:
        code, result = self.check(self.go_green(mutation=False))
        self.assertEqual(code, 1)
        self.assertTrue(any(p.startswith("突變") for p in result["problems"]), result["problems"])

    def test_mutation_without_red_fails(self) -> None:
        self.run_tests("runner", "red")
        (self.repo / "out.txt").write_text(GREEN, encoding="utf-8")
        self.run_tests("green_scope", "green")
        self.run_tests("affected", "green")
        (self.repo / "noise.txt").write_text("改了別的地方,測試照樣綠\n", encoding="utf-8")
        self.run_tests("affected", "mutation", SOURCE)
        (self.repo / "noise.txt").unlink()
        code, result = self.check(self.commit("feat: 綠"))
        self.assertEqual(code, 1)
        self.assertTrue(any("沒有一個變紅" in p for p in result["problems"]), result["problems"])

    def two_sources(self, second_text: str, reason: str | None = None) -> tuple[int, dict]:
        """兩個要做突變的來源:第一個把 out.txt 改成 RED,第二個改成 second_text;回傳核對結果。"""
        self.write_scope(mutate=[SOURCE, OTHER], compatible=[])
        self.run_tests("runner", "red")
        (self.repo / "out.txt").write_text(GREEN, encoding="utf-8")
        self.run_tests("green_scope", "green")
        self.run_tests("affected", "green")
        (self.repo / "out.txt").write_text(RED, encoding="utf-8")
        self.run_tests("affected", "mutation", SOURCE)
        (self.repo / "out.txt").write_text(second_text, encoding="utf-8")
        self.run_tests("affected", "mutation", OTHER, reason)
        (self.repo / "out.txt").write_text(GREEN, encoding="utf-8")
        return self.check(self.commit("feat: 綠"))

    def test_same_mutation_for_two_sources_fails(self) -> None:
        code, result = self.two_sources(RED)
        self.assertEqual(code, 1)
        self.assertTrue(any("同一個改法" in p for p in result["problems"]), result["problems"])

    def test_different_mutations_for_two_sources_pass(self) -> None:
        """對照組:同樣兩個來源,各用不同的改法,不需要理由就過。"""
        code, result = self.two_sources("0 scenarios passed, 2 failed, 0 skipped\n")
        self.assertEqual(code, 0, result)
        self.assertEqual(result["shared_mutations"], [])

    def test_same_mutation_with_reason_passes(self) -> None:
        """對照組:同一個改法,但寫了理由,放行並列在 shared_mutations。"""
        code, result = self.two_sources(RED, "兩個句型都由 started 廣播的同一個欄位做出來")
        self.assertEqual(code, 0, result)
        self.assertEqual([(s["source"], s["same_as"]) for s in result["shared_mutations"]], [(OTHER, SOURCE)])

    def test_compatible_source_needs_no_mutation(self) -> None:
        self.write_scope(mutate=[], compatible=[SOURCE])
        code, result = self.check(self.go_green(mutation=False))
        self.assertEqual(code, 0, result)
        self.assertTrue(any("相容擴充" in n for n in result["notes"]))

    def test_refactor_needs_run_on_its_own_tree(self) -> None:
        green = self.go_green()
        (self.repo / "steps" / "步驟.py").write_text("# step,整理過\n", encoding="utf-8")
        refactor = self.commit("refactor: 整理")
        code, result = self.check(green, "--refactor-commit", refactor)
        self.assertEqual(code, 1)
        self.assertTrue(any(p.startswith("refactor") for p in result["problems"]), result["problems"])
        self.run_tests("green_scope", "refactor")
        code, result = self.check(green, "--refactor-commit", refactor)
        self.assertEqual(code, 0, result)

    def test_commit_touching_spec_fails(self) -> None:
        self.run_tests("runner", "red")
        (self.repo / "out.txt").write_text(GREEN, encoding="utf-8")
        (self.repo / "specs" / "truth" / "features" / "backend" / "a.feature").write_text(FEATURE + "\n", encoding="utf-8")
        self.run_tests("green_scope", "green")
        self.run_tests("affected", "green")
        (self.repo / "out.txt").write_text(RED, encoding="utf-8")
        self.run_tests("affected", "mutation", SOURCE)
        (self.repo / "out.txt").write_text(GREEN, encoding="utf-8")
        code, result = self.check(self.commit("feat: 順手改了 Feature File"))
        self.assertEqual(code, 1)
        self.assertTrue(any("規格檔" in p for p in result["problems"]), result["problems"])
        self.assertEqual(result["untouched_red_files"], ["steps/步驟.py"])

    def test_spot_check_and_summary(self) -> None:
        self.go_green()
        self.run_tests("green_scope", "spot")
        code, result = call(CHECK, "--dir", str(self.dir), "--spot", "1")
        self.assertEqual(code, 0, result)
        (self.repo / "out.txt").write_text(RED, encoding="utf-8")
        self.run_tests("green_scope", "spot")
        code, result = call(CHECK, "--dir", str(self.dir), "--spot", "1", "--rebased")
        self.assertEqual(code, 1)
        self.assertTrue(any("不一致" in p for p in result["problems"]), result["problems"])
        code, result = call(CHECK, "--dir", str(self.dir), "--summary")
        self.assertEqual(code, 0, result)
        self.assertEqual((result["model"], result["lane"]), ("sonnet", "E2"))
        self.assertEqual(result["phases"][0]["runs"], 4)  # red、green_scope、affected、mutation;抽查不算
        self.assertEqual(result["phases"][0]["by_label"]["spot"]["runs"], 2)


if __name__ == "__main__":
    unittest.main()
