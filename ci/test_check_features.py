"""implement 的 check_features.py(Acceptance Gate)遇到 tasks.md 有 phase、Feature File 卻不存在時,要算沒對上,不能默默通過。

全範圍與 --scope 指到缺檔 phase 兩種都要 exit 1,且 uncovered 列出缺的檔;範圍沒碰到缺檔的 phase 時不受影響。
用法:python3 -m unittest ci.test_check_features(需要 gherkin-official;沒裝時整組跳過)
"""

import json
import os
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
CHECK_FEATURES = ROOT / "implement" / "scripts" / "check_features.py"

FEATURE = "Feature: 範例\n\n  Scenario: 第一個\n    Given 有一個東西\n"
PHASE = ("## Phase {n}: `features/{name}`\n\n- **Endpoint**:E1 後端\n- **Story**:US1(P1)\n- **Runner**:`echo 1 scenario passed, 0 failed, 0 skipped`\n\n"
         "- [X] T{n}01 🔴 /bdd Red:寫 `a.py`\n- [X] T{n}02 🟢 /bdd Green:寫 `b.py`\n- [X] T{n}03 🔵 /bdd Refactor:範圍限 `src/`\n\n")


def run(tasks: Path, features: Path, repo: Path, scope: str | None = None) -> tuple[int, dict]:
    cmd = [sys.executable, str(CHECK_FEATURES), "--tasks", str(tasks), "--features", str(features), "--repo", str(repo)]
    if scope:
        cmd += ["--scope", scope]
    done = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    try:
        return done.returncode, json.loads(done.stdout)
    except json.JSONDecodeError:
        return done.returncode, {"stdout": done.stdout, "stderr": done.stderr}


@unittest.skipUnless(HAS_GHERKIN, "沒裝 gherkin-official")
class MissingFeatureFileTest(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = tempfile.TemporaryDirectory()
        base = Path(self.dir.name)
        self.features = base / "specs" / "x" / "features"
        self.features.mkdir(parents=True)
        (self.features / "exists.feature").write_text(FEATURE, encoding="utf-8")
        self.tasks = base / "tasks.md"
        self.tasks.write_text("# Tasks\n\n" + PHASE.format(n=1, name="exists.feature") + PHASE.format(n=2, name="gone.feature"), encoding="utf-8")

    def tearDown(self) -> None:
        self.dir.cleanup()

    def test_full_scope_missing_file_is_uncovered(self) -> None:
        code, result = run(self.tasks, self.features, Path(self.dir.name))
        self.assertEqual(code, 1, result)
        self.assertEqual([u["feature"] for u in result["uncovered"]], ["features/gone.feature"])
        self.assertEqual(result["uncovered"][0]["phase"], 2)

    def test_scope_on_missing_phase_is_uncovered(self) -> None:
        code, result = run(self.tasks, self.features, Path(self.dir.name), "Phase 2")
        self.assertEqual(code, 1, result)
        self.assertEqual([u["feature"] for u in result["uncovered"]], ["features/gone.feature"])

    def test_scope_not_touching_missing_phase_passes(self) -> None:
        code, result = run(self.tasks, self.features, Path(self.dir.name), "Phase 1")
        self.assertEqual(code, 0, result)
        self.assertEqual(result["uncovered"], [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
