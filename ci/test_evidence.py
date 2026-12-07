"""implement 的 run_evidence.py(存證據)與 check_evidence.py(不重跑、只核對存檔)。

夾具是一個暫時的 git repo:`out.txt` 的內容就是「runner 的輸出」,指令是 `cat out.txt`,改 out.txt 就等於改了程式碼與測試結果。
要擋下的:測試之後又改檔才 commit(tree 對不上)、同一個突變沒有理由就當成兩個來源的證據(分開的兩筆存檔)、多個來源一次突變卻沒有 --site、
通過數和 Feature File 的 Scenario 數不符、要做突變的來源沒有突變、突變沒有變紅、commit 改到規格檔、抽查的計數和存檔不一致、
改到沒點名的產品碼;
要放行的:正常的一輪、相容擴充的來源沒做突變、沒有重構時沿用 🟢、多個來源加 --site 一次突變、舊格式(只有 source)的 manifest、
改到沒點名的測試支援檔(列在 unnamed_test_files)、改到「範圍限」目錄底下的檔。
另外核對結束訊號(last.json 與 stdout 最後一行的 RESULT)、點名沒改到的檔的三種分類,以及 `--run command` 的長指令警告(--phase 與 --summary)。
夾具的 Endpoint 測試資料夾是 `steps/`(段檔 endpoints 的 feature_command 開頭 `cd steps`);out.txt 是 🟢 點名的產品碼。
架構修正輪(RoundTest):tasks.md〈端點〉表的回歸欄寫 `cat out.txt`(E2,backend/ 4 個 Scenario)與 `cat front.txt`(E1,frontend/ 2 個);
要放行的:正常一輪、tree 沒變(tree_changed false)、改到報告沒點名的產品碼(只列 unnamed_product_files);
要擋下的:重構後通過數少於基準、改到 .feature、改到 dsl.md、改到 runner 設定、refactor 記錄的 tree 對不上 commit、spot-round 計數不同。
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
THIRD = "`features/backend/dsl.md` § 句型「丙」"
SITE = "src/room.ts:closeRoom"
ENDPOINT = "E2 後端"


def run_raw(script: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True, encoding="utf-8")


def call(script: Path, *args: str) -> tuple[int, dict]:
    """執行腳本,把 stdout 當 JSON 讀;run_evidence.py 最後一行的 RESULT 另外放在 result 鍵。"""
    done = run_raw(script, *args)
    lines = done.stdout.rstrip("\n").split("\n")
    last = lines.pop() if lines and lines[-1].startswith("RESULT ") else None
    try:
        parsed = json.loads("\n".join(lines))
    except json.JSONDecodeError:
        parsed = {"stdout": done.stdout, "stderr": done.stderr}
    if last is not None and isinstance(parsed, dict):
        parsed["result"] = last
    return done.returncode, parsed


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

    def write_scope(self, mutate: list[str], compatible: list[str], steps: tuple[str, ...] = ("red", "green", "refactor"),
                    affected: list[dict] | None = None) -> None:
        if affected is None:
            affected = [{"feature_file": "features/backend/b.feature", "sources": mutate + compatible, "mutate": mutate,
                         "compatible": compatible, "command": "cat out.txt"}]
        phase = {"number": 1, "runner": "cat out.txt", "endpoint": ENDPOINT,
                 "green_scope": {"commands": ["cat out.txt"], "command_files": [["features/backend/a.feature"]]},
                 "affected": affected,
                 "tasks": [{"id": f"T00{i}", "step": step, "files": {"red": ["steps/步驟.py"], "green": ["out.txt"]}.get(step, []),
                            "scopes": ["lib/"] if step == "refactor" else []} for i, step in enumerate(steps, 1)]}
        endpoints = [{"endpoint": ENDPOINT, "folder": "steps/", "feature_command": "cd steps && cat ../out.txt", "regression_command": None,
                      "support_folders": ["steps/"]}]
        self.scope.write_text(json.dumps({"endpoints": endpoints, "phases": [phase]}, ensure_ascii=False), encoding="utf-8")

    def run_tests(self, what: str, label: str, source: str | list[str] | None = None, reason: str | None = None, site: str | None = None,
                  expect: int = 0) -> dict:
        args = ["--dir", str(self.dir), "--repo", str(self.repo), "--scope-file", str(self.scope), "--phase", "1", "--run", what, "--label", label]
        sources = [source] if isinstance(source, str) else (source or [])
        code, result = call(RUN, *args, *[a for s in sources for a in ("--source", s)], *(["--shared-reason", reason] if reason else []),
                            *(["--site", site] if site else []))
        self.assertEqual(code, expect, result)
        return result

    def last(self) -> dict:
        return json.loads((self.dir / "last.json").read_text(encoding="utf-8"))

    def set_base(self) -> str:
        """在 Plan 的 spec.md 寫下分支起點(此刻的 HEAD)並 commit;回傳分支起點。"""
        base = self.git("rev-parse", "HEAD")
        (self.plan / "spec.md").write_text(f"# Spec\n\n**分支起點**:`{base}`\n", encoding="utf-8")
        self.commit("docs: spec")
        return base

    def check(self, green: str, *extra: str) -> tuple[int, dict]:
        return call(CHECK, "--dir", str(self.dir), "--scope-file", str(self.scope), "--repo", str(self.repo), "--plan", str(self.plan),
                    "--phase", "1", "--green-commit", green, *extra)

    def go_green(self, mutation: bool = True, extra: tuple[str, ...] = ()) -> str:
        """紅燈 → 改成綠(extra 的每個檔也一起寫)→ 全綠的存檔 →(突變並還原)→ commit;回傳 🔴🟢 的 commit。"""
        self.run_tests("runner", "red")
        (self.repo / "out.txt").write_text(GREEN, encoding="utf-8")
        (self.repo / "steps").mkdir(exist_ok=True)
        (self.repo / "steps" / "步驟.py").write_text("# step\n", encoding="utf-8")
        for name in extra:
            (self.repo / name).parent.mkdir(parents=True, exist_ok=True)
            (self.repo / name).write_text("// 沒點名\n", encoding="utf-8")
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

    def multi_source_round(self, site: str | None = SITE, third: bool = False) -> tuple[int, dict]:
        """b.feature 以 SOURCE 為來源、a.feature 以 SOURCE 與 OTHER 為來源;一次突變帶兩個來源。third 時另一筆存檔以 THIRD 跑同一個改法、沒有理由。"""
        affected = [{"feature_file": "features/backend/b.feature", "sources": [SOURCE], "mutate": [SOURCE], "compatible": [], "command": "cat out.txt"},
                    {"feature_file": "features/backend/a.feature", "sources": [SOURCE, OTHER] + ([THIRD] if third else []),
                     "mutate": [SOURCE, OTHER] + ([THIRD] if third else []), "compatible": [], "command": "cat out.txt"}]
        self.write_scope(mutate=[], compatible=[], affected=affected)
        self.run_tests("runner", "red")
        (self.repo / "out.txt").write_text(GREEN, encoding="utf-8")
        self.run_tests("green_scope", "green")
        self.run_tests("affected", "green")
        (self.repo / "out.txt").write_text(RED, encoding="utf-8")
        result = self.run_tests("affected", "mutation", [SOURCE, OTHER], site=site)
        self.assertEqual(sorted(r["target"] for r in result["records"]), ["affected:features/backend/a.feature", "affected:features/backend/b.feature"])
        self.assertEqual({(tuple(r["sources"]), r["source"], r["site"]) for r in result["records"]}, {((SOURCE, OTHER), SOURCE, site)})
        if third:
            self.run_tests("affected", "mutation", THIRD)
        (self.repo / "out.txt").write_text(GREEN, encoding="utf-8")
        return self.check(self.commit("feat: 綠"))

    def test_multi_source_with_site_passes(self) -> None:
        """一次突變帶兩個來源加 --site:被波及檔取聯集各跑一次,兩個來源都算有證據,列在 shared_mutations 並附 site。"""
        code, result = self.multi_source_round()
        self.assertEqual(code, 0, result)
        self.assertEqual({(tuple(s["sources"]), s["site"]) for s in result["shared_mutations"]}, {((SOURCE, OTHER), SITE)})

    def test_multi_source_without_site_exits_2(self) -> None:
        self.run_tests("runner", "red")
        (self.repo / "out.txt").write_text(GREEN, encoding="utf-8")
        self.write_scope(mutate=[SOURCE, OTHER], compatible=[])
        result = self.run_tests("affected", "mutation", [SOURCE, OTHER], expect=2)
        self.assertIn("--site", result["stderr"])
        self.assertEqual(self.last()["all_green"], None)
        self.assertIn("--site", self.last()["error"])

    def test_separate_record_same_tree_without_reason_still_fails(self) -> None:
        """對照組:兩個來源一次突變之外,另一筆存檔以第三個來源跑同一個改法、沒有理由,照舊判不過。"""
        code, result = self.multi_source_round(third=True)
        self.assertEqual(code, 1)
        self.assertTrue(any(p.startswith(f"突變 {THIRD}") and "同一個改法" in p for p in result["problems"]), result["problems"])

    def test_old_manifest_with_only_source_is_read(self) -> None:
        green = self.go_green()
        manifest = self.dir / "manifest.jsonl"
        rows = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines()]
        for row in rows:
            row.pop("sources", None)
            row.pop("site", None)
        manifest.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        code, result = self.check(green)
        self.assertEqual(code, 0, result)

    def test_end_signal_on_green_red_and_fail(self) -> None:
        result = self.run_tests("runner", "red")
        self.assertRegex(result["result"], r"^RESULT all_green=false seqs=1 seconds=\d+$")
        self.assertEqual((self.last()["all_green"], self.last()["seqs"], self.last()["error"]), (False, [1], None))
        (self.repo / "out.txt").write_text(GREEN, encoding="utf-8")
        result = self.run_tests("affected", "green")
        self.assertRegex(result["result"], r"^RESULT all_green=true seqs=2 seconds=\d+$")
        self.assertEqual((self.last()["all_green"], self.last()["seqs"]), (True, [2]))
        self.assertTrue(self.last()["finished"])
        done = run_raw(RUN, "--dir", str(self.dir), "--repo", str(self.repo), "--run", "runner", "--label", "red")  # 沒給 --phase
        self.assertEqual(done.returncode, 2)
        self.assertRegex(done.stdout.splitlines()[-1], r"^RESULT all_green=error seqs= seconds=\d+$")
        self.assertEqual((self.last()["all_green"], self.last()["seqs"]), (None, []))
        self.assertIn("--phase", self.last()["error"])
        done = run_raw(RUN, "--repo", str(self.repo))  # 參數錯,--dir 還沒解析出來:只印 RESULT 行
        self.assertEqual(done.returncode, 2)
        self.assertEqual(done.stdout.splitlines()[-1].split(" seconds=")[0], "RESULT all_green=error seqs=")

    def test_untouched_red_file_when_never_changed(self) -> None:
        self.set_base()
        code, result = self.check(self.go_green(), "--refactor-commit", self.empty_refactor())
        self.assertEqual(result["untouched_red_files"], ["steps/其他.py"])
        self.assertEqual((result["untouched_changed_earlier"], result["untouched_control_only"]), ([], []))

    def test_untouched_changed_earlier_on_branch(self) -> None:
        self.set_base()
        (self.repo / "steps").mkdir()
        (self.repo / "steps" / "其他.py").write_text("# 前一個 phase 寫的\n", encoding="utf-8")
        self.commit("feat: 前一個 phase")
        code, result = self.check(self.go_green(), "--refactor-commit", self.empty_refactor())
        self.assertEqual(result["untouched_changed_earlier"], ["steps/其他.py"])
        self.assertEqual((result["untouched_red_files"], result["untouched_control_only"]), ([], []))

    def test_untouched_control_only_for_empty_commit(self) -> None:
        self.set_base()
        self.write_scope(mutate=[], compatible=[SOURCE])
        self.run_tests("runner", "red")
        self.git("commit", "-q", "--allow-empty", "-m", "test: 只放證據")
        code, result = self.check(self.git("rev-parse", "HEAD"))
        self.assertEqual(result["untouched_control_only"], ["steps/步驟.py"])
        self.assertEqual((result["untouched_red_files"], result["untouched_changed_earlier"]), ([], []))

    def empty_refactor(self) -> str:
        """讓 🔴 多點名一個這個 phase 沒改到的檔 steps/其他.py;回傳一個空的 🔵 commit(不影響分類)。"""
        scope = json.loads(self.scope.read_text(encoding="utf-8"))
        scope["phases"][0]["tasks"][0]["files"].append("steps/其他.py")
        self.scope.write_text(json.dumps(scope, ensure_ascii=False), encoding="utf-8")
        self.git("commit", "-q", "--allow-empty", "-m", "refactor: 沒有")
        return self.git("rev-parse", "HEAD")

    def test_unnamed_test_file_is_listed_and_passes(self) -> None:
        """005 E1 Phase 10 的情況:改了沒點名的 support 檔;在測試資料夾底下,列在 unnamed_test_files,ok 不受影響。"""
        code, result = self.check(self.go_green(extra=("steps/support/world.ts",)))
        self.assertEqual(code, 0, result)
        self.assertEqual((result["unnamed_test_files"], result["unnamed_product_files"]), (["steps/support/world.ts"], []))

    def test_unnamed_product_file_fails(self) -> None:
        code, result = self.check(self.go_green(extra=("src/x.ts",)))
        self.assertEqual(code, 1)
        self.assertEqual((result["unnamed_test_files"], result["unnamed_product_files"]), ([], ["src/x.ts"]))
        self.assertTrue(any("src/x.ts" in p and "待決" in p for p in result["problems"]), result["problems"])

    def test_scope_folder_counts_as_named(self) -> None:
        """對照組:🔵 的「範圍限 `lib/`」點名了 lib/ 底下的檔,lib/x.ts 不算沒點名。"""
        code, result = self.check(self.go_green(extra=("lib/x.ts",)))
        self.assertEqual(code, 0, result)
        self.assertEqual((result["unnamed_test_files"], result["unnamed_product_files"]), ([], []))

    def set_endpoint(self, **fields) -> None:
        scope = json.loads(self.scope.read_text(encoding="utf-8"))
        scope["endpoints"][0].update(fields)
        self.scope.write_text(json.dumps(scope, ensure_ascii=False), encoding="utf-8")

    def test_unnamed_without_support_folders_counts_as_product(self) -> None:
        """段檔沒有寫明這個 Endpoint 的 support_folders(舊 tasks.md 沒有這一欄)時,即使 Runner 是 `cd steps`,沒點名的檔也一律當產品碼,notes 說明預設。"""
        green = self.go_green(extra=("steps/support/world.ts",))
        scope = json.loads(self.scope.read_text(encoding="utf-8"))
        del scope["endpoints"][0]["support_folders"]
        self.scope.write_text(json.dumps(scope, ensure_ascii=False), encoding="utf-8")
        code, result = self.check(green)
        self.assertEqual(code, 1)
        self.assertEqual(result["unnamed_product_files"], ["steps/support/world.ts"])
        self.assertTrue(any("support_folders" in n and "一律當產品碼" in n for n in result["notes"]), result["notes"])

    def test_runner_cd_folder_is_not_support_folder(self) -> None:
        """一般專案:Runner 是 `cd backend && uv run pytest`、測試支援資料夾寫 `backend/tests/`;改了沒點名的 backend/app/x.py 是產品碼,判不過,
        backend/tests/ 底下的照樣算測試支援檔。"""
        green = self.go_green(extra=("backend/app/x.py", "backend/tests/conftest.py"))
        self.set_endpoint(feature_command="cd backend && uv run pytest ../specs/truth/features/backend", support_folders=["backend/tests/"])
        code, result = self.check(green)
        self.assertEqual(code, 1)
        self.assertEqual((result["unnamed_test_files"], result["unnamed_product_files"]), (["backend/tests/conftest.py"], ["backend/app/x.py"]))

    def test_long_command_warnings(self) -> None:
        """005 E1 Phase 11 的情況:`--run command` 跑整個 features 資料夾、或超過 120 秒,列在 warnings,ok 不受影響;
        對照組:指到單一 .feature 的、或不是 --run command 的長執行(red 的 runner)不列。"""
        whole = "cat out.txt # specs/truth/features/backend"
        single = "cat out.txt # specs/truth/features/backend/a.feature"
        self.run_tests("runner", "red")
        for command in (whole, single, single):
            code, _ = call(RUN, "--dir", str(self.dir), "--repo", str(self.repo), "--scope-file", str(self.scope), "--phase", "1",
                           "--run", "command", "--command", command, "--label", "other")
            self.assertEqual(code, 0)
        manifest = self.dir / "manifest.jsonl"
        rows = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines()]
        for row in rows:
            if row["seq"] in (1, 3):  # red 的 runner 與第一筆單一 .feature 的指令改成 250 秒
                row["seconds"] = 250.0
        manifest.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        code, result = self.check(self.go_green())
        self.assertEqual(code, 0, result)
        self.assertEqual([(w["seq"], w["reason"]) for w in result["warnings"]],
                         [(2, "跑整個 features 資料夾,沒有指到單一 .feature 或 Scenario"), (3, "超過 120 秒")])
        self.assertEqual(result["warnings"][0]["command"], whole)
        code, result = call(CHECK, "--dir", str(self.dir), "--summary")
        self.assertEqual(code, 0, result)
        self.assertEqual([(w["phase"], w["seq"]) for w in result["warnings"]], [(1, 2), (1, 3)])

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

    def test_init_writes_kind_segment(self) -> None:
        segment = json.loads((self.dir / "segment.json").read_text(encoding="utf-8"))
        self.assertEqual((segment["kind"], segment["lane"], segment["phases"]), ("segment", "E2", [1]))


FOUR = "4 scenarios passed, 0 failed, 0 skipped\n"
THREE = "3 scenarios passed, 0 failed, 0 skipped\n"
TASKS = """# Tasks

## 端點

| Endpoint | `features/` 資料夾 | 資料夾 Runner(排除 `@人工`) | 回歸(不排除 `@人工`) | 測試支援資料夾 |
|---|---|---|---|---|
| E1 前端 | `frontend/` | `cat front.txt` | `cat front.txt`(Truth 前端的全部 Feature File) | `steps/` |
| E2 後端 | `backend/` | `cat out.txt` | `cat out.txt`(Truth 後端的全部 Feature File) | `steps/` |
| 跨端點 | `acceptance/` | `cat out.txt` | 無(不進回歸) | `steps/` |

### 依賴矩陣

| | E1 | E2 |
"""
REPORT = "# 架構驗收報告\n\n## 架構修正項\n\n- 委派殼 `src/core.py:Room` 只轉呼叫,拆掉\n- `lib/` 底下還指向舊位置的 import\n"


@unittest.skipUnless(HAS_GHERKIN and shutil.which("git"), "沒裝 gherkin-official 或沒有 git")
class RoundTest(unittest.TestCase):
    """架構修正輪:run_evidence.py --init --round / --run regression,check_evidence.py --round / --spot-round / --summary。"""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.repo, self.dir = base / "repo", base / "evidence"
        truth = self.repo / "specs" / "truth" / "features"
        for folder, names in (("backend", ("a.feature", "b.feature")), ("frontend", ("c.feature",))):
            (truth / folder).mkdir(parents=True)
            for name in names:
                (truth / folder / name).write_text(FEATURE, encoding="utf-8")
        self.tasks = self.repo / "specs" / "plans" / "001-x" / "tasks.md"
        self.tasks.parent.mkdir(parents=True)
        self.tasks.write_text(TASKS, encoding="utf-8")
        self.report = base / "report.md"
        self.report.write_text(REPORT, encoding="utf-8")
        (self.repo / "src").mkdir()
        (self.repo / "src" / "core.py").write_text("# core\n", encoding="utf-8")
        (self.repo / "src" / "caller.py").write_text("# caller\n", encoding="utf-8")
        (self.repo / "out.txt").write_text(FOUR, encoding="utf-8")
        (self.repo / "front.txt").write_text(GREEN, encoding="utf-8")
        for args in (("init", "-q"), ("config", "user.email", "t@example.invalid"), ("config", "user.name", "t")):
            self.git(*args)
        self.base = self.commit("起點")
        code, result = call(RUN, "--dir", str(self.dir), "--repo", str(self.repo), "--init", "--round", "1", "--tasks", str(self.tasks),
                            "--report", str(self.report), "--model", "opus")
        self.assertEqual(code, 0, result)
        self.assertTrue(self.regression("green")["all_green"])

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def git(self, *args: str) -> str:
        return subprocess.run(["git", "-C", str(self.repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()

    def commit(self, message: str, allow_empty: bool = False) -> str:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message, *(["--allow-empty"] if allow_empty else []))
        return self.git("rev-parse", "HEAD")

    def regression(self, label: str, *extra: str, expect: int = 0) -> dict:
        code, result = call(RUN, "--dir", str(self.dir), "--repo", str(self.repo), "--run", "regression", "--tasks", str(self.tasks),
                            "--label", label, *extra)
        self.assertEqual(code, expect, result)
        return result

    def write(self, name: str, text: str = "# 改過\n") -> None:
        (self.repo / name).parent.mkdir(parents=True, exist_ok=True)
        (self.repo / name).write_text(text, encoding="utf-8")

    def refactor_round(self, *names: str, step: tuple[str, ...] = ()) -> str:
        """改 names 的每個檔 → 小步跑一次回歸(預設全部端點;step 給 `--endpoint E2` 這類參數時照給的跑)→ 結束跑全部回歸 → commit;
        回傳這一輪的 commit。"""
        for name in names:
            self.write(name)
        self.regression("refactor-step", *step)
        self.assertTrue(self.regression("refactor")["all_green"])
        return self.commit("refactor: 架構修正")

    def check(self, refactor: str) -> tuple[int, dict]:
        return call(CHECK, "--dir", str(self.dir), "--round", "1", "--base-commit", self.base, "--refactor-commit", refactor,
                    "--tasks", str(self.tasks), "--repo", str(self.repo))

    def test_init_and_records(self) -> None:
        segment = json.loads((self.dir / "segment.json").read_text(encoding="utf-8"))
        self.assertEqual((segment["kind"], segment["round"], segment["base"], segment["model"]), ("round", 1, self.base, "opus"))
        self.assertEqual((segment["tasks"], segment["report"]), (str(self.tasks.resolve()), str(self.report.resolve())))
        rows = [json.loads(line) for line in (self.dir / "manifest.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([(r["round"], r["phase"], r["target"], r["command"]) for r in rows],
                         [(1, None, "regression[E1]", "cat front.txt"), (1, None, "regression[E2]", "cat out.txt")])
        self.assertTrue(rows[0]["log"].startswith("001-r1-green-"))
        result = self.regression("spot", "--endpoint", "E2")
        self.assertEqual([r["target"] for r in result["records"]], ["regression[E2]"])
        self.assertRegex(result["result"], r"^RESULT all_green=true seqs=3 seconds=\d+$")
        done = run_raw(RUN, "--dir", str(self.dir), "--repo", str(self.repo), "--run", "regression", "--label", "green", "--phase", "1")
        self.assertEqual(done.returncode, 2)
        self.assertIn("--phase", json.loads((self.dir / "last.json").read_text(encoding="utf-8"))["error"])

    def test_normal_round_passes(self) -> None:
        code, result = self.check(self.refactor_round("src/core.py"))
        self.assertEqual(code, 0, result)
        self.assertEqual((result["tree_changed"], result["unnamed_product_files"], result["changed_files"]), (True, [], ["src/core.py"]))
        self.assertEqual(sorted(result["refactor"]), ["regression[E1]", "regression[E2]"])
        self.assertEqual([s["endpoint"] for s in result["skipped"]], ["跨端點"])

    def test_steps_on_every_endpoint_pass(self) -> None:
        for name in ("src/core.py", "src/caller.py"):
            self.write(name)
            self.regression("refactor-step")
        self.assertTrue(self.regression("refactor")["all_green"])
        code, result = self.check(self.commit("refactor: 兩小步"))
        self.assertEqual(code, 0, result)
        self.assertEqual(result["refactor_steps"], {"regression[E1]": 2, "regression[E2]": 2})

    def test_step_on_one_endpoint_fails(self) -> None:
        code, result = self.check(self.refactor_round("src/core.py", step=("--endpoint", "E2")))
        self.assertEqual(code, 1)
        self.assertEqual(result["refactor_steps"], {"regression[E1]": 0, "regression[E2]": 1})
        self.assertTrue(any("refactor-step" in p and "regression[E1] 0 次" in p for p in result["problems"]), result["problems"])

    def test_no_steps_is_not_required(self) -> None:
        self.write("src/core.py")
        self.assertTrue(self.regression("refactor")["all_green"])
        code, result = self.check(self.commit("refactor: 一次改完"))
        self.assertEqual(code, 0, result)
        self.assertEqual(set(result["refactor_steps"].values()), {0})

    def test_scope_folder_in_report_counts_as_named(self) -> None:
        code, result = self.check(self.refactor_round("lib/x.py"))
        self.assertEqual(code, 0, result)
        self.assertEqual(result["unnamed_product_files"], [])

    def test_unchanged_tree_passes(self) -> None:
        code, result = self.check(self.commit("refactor: 沒有變化", allow_empty=True))
        self.assertEqual(code, 0, result)
        self.assertFalse(result["tree_changed"])
        self.assertNotIn("refactor", result)
        self.assertTrue(any("沿用" in n for n in result["notes"]), result["notes"])

    def test_unnamed_product_file_is_listed_only(self) -> None:
        code, result = self.check(self.refactor_round("src/core.py", "src/caller.py"))
        self.assertEqual(code, 0, result)
        self.assertEqual(result["unnamed_product_files"], ["src/caller.py"])

    def test_fewer_passes_than_base_fails(self) -> None:
        self.write("out.txt", THREE)
        code, result = self.check(self.refactor_round("src/core.py"))
        self.assertEqual(code, 1)
        self.assertTrue(any("regression[E2]" in p and "一樣多" in p for p in result["problems"]), result["problems"])
        self.assertTrue(any("regression[E2]" in p and "有 4 個" in p for p in result["problems"]), result["problems"])

    def test_feature_file_change_fails(self) -> None:
        code, result = self.check(self.refactor_round("src/core.py", "tests/extra.feature"))
        self.assertEqual(code, 1)
        self.assertTrue(any("tests/extra.feature" in p and "Feature File" in p for p in result["problems"]), result["problems"])
        self.assertNotIn("tests/extra.feature", result["unnamed_product_files"])

    def test_truth_feature_change_fails(self) -> None:
        self.write("specs/truth/features/backend/a.feature", FEATURE + "\n")
        code, result = self.check(self.refactor_round("src/core.py"))
        self.assertEqual(code, 1)
        self.assertTrue(any("specs/truth/features/backend/a.feature" in p for p in result["problems"]), result["problems"])

    def test_dsl_change_fails(self) -> None:
        code, result = self.check(self.refactor_round("src/core.py", "steps/dsl.md"))
        self.assertEqual(code, 1)
        self.assertTrue(any("steps/dsl.md" in p and "dsl.md" in p for p in result["problems"]), result["problems"])

    def test_runner_config_change_fails(self) -> None:
        code, result = self.check(self.refactor_round("src/core.py", "behave.ini", "frontend/playwright.acceptance.config.ts", "setup.cfg"))
        self.assertEqual(code, 1)
        flagged = [n for n in ("behave.ini", "frontend/playwright.acceptance.config.ts", "setup.cfg") if any(n in p and "runner 設定" in p for p in result["problems"])]
        self.assertEqual(flagged, ["behave.ini", "frontend/playwright.acceptance.config.ts"])

    def test_refactor_tree_mismatch_fails(self) -> None:
        self.write("src/core.py")
        self.regression("refactor")
        self.write("src/later.py", "# 測試之後才加的\n")
        code, result = self.check(self.commit("refactor: 測試之後又改"))
        self.assertEqual(code, 1)
        self.assertTrue(any(p.startswith("refactor 的 regression[E1]") and "src/later.py" in p for p in result["problems"]), result["problems"])

    def test_base_needs_green_on_base_commit(self) -> None:
        """基準(label green 的 regression 記錄)不見時判不過。"""
        refactor = self.refactor_round("src/core.py")
        manifest = self.dir / "manifest.jsonl"
        rows = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines()]
        rows = [r for r in rows if r["label"] != "green"]
        manifest.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        code, result = self.check(refactor)
        self.assertEqual(code, 1)
        self.assertTrue(any(p.startswith("green 的 regression[E2]") and "沒有存檔" in p for p in result["problems"]), result["problems"])

    def test_spot_round_and_summary(self) -> None:
        self.refactor_round("src/core.py")
        self.regression("spot")
        code, result = call(CHECK, "--dir", str(self.dir), "--spot-round", "1")
        self.assertEqual(code, 0, result)
        self.assertEqual({r["stored"]["label"] for r in result["compared"]}, {"refactor"})
        self.write("out.txt", THREE)
        self.regression("spot")
        code, result = call(CHECK, "--dir", str(self.dir), "--spot-round", "1", "--rebased")
        self.assertEqual(code, 1)
        self.assertTrue(any(p.startswith("regression[E2]") and "不一致" in p for p in result["problems"]), result["problems"])
        code, result = call(CHECK, "--dir", str(self.dir), "--summary")
        self.assertEqual(code, 0, result)
        self.assertEqual((result["kind"], result["round"], result["model"]), ("round", 1, "opus"))
        self.assertEqual([(r["round"], r["model"], r["runs"]) for r in result["rounds"]], [(1, "opus", 6)])  # green 2、step 2、refactor 2
        self.assertEqual(result["rounds"][0]["by_label"]["spot"]["runs"], 4)

    def test_spot_round_without_refactor_uses_green(self) -> None:
        self.regression("spot")
        code, result = call(CHECK, "--dir", str(self.dir), "--spot-round", "1")
        self.assertEqual(code, 0, result)
        self.assertEqual({r["stored"]["label"] for r in result["compared"]}, {"green"})


if __name__ == "__main__":
    unittest.main()
