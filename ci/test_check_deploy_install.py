"""implement/scripts/check_deploy_install.py:照部署流程在沒有憑證的乾淨環境安裝,並查部署會跑的程式直接 import 的套件。

每個測試建一個沒有任何依賴的小 repo(不需要連網路),commit 後交給腳本。
對照組:只 import 標準函式庫與本地模組的要過;直接 import 沒宣告的 yaml 要判不過並指出檔名與行號;
uv run 預設會再同步一次(--no-sync 才不會)、同一個 job 多次 uv sync 要逐一驗證;同一個 import 包在 `except ImportError` 裡不算;依賴指到連不上的 git 來源(等同要憑證才拿得到)要在安裝那一關判不過;
Plan 資料夾(specs/plans/)裡的 Dockerfile 是設計稿,不算;完全沒有 uv sync 時回報 skipped。
用法:python3 -m unittest ci.test_check_deploy_install(要有 git、uv 與 pyyaml)
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "implement" / "scripts" / "check_deploy_install.py"

PYPROJECT = """[project]
name = "demo"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = [{deps}]

[tool.uv]
package = false
{sources}
"""

WORKFLOW = """name: deploy
on: push
jobs:
  test:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v7
      - run: uv sync
      - run: uv run --no-sync python -m web.run
"""


class CheckDeployInstallTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write(self, path: str, text: str) -> None:
        file = self.repo / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")

    def project(self, deps: str = "", sources: str = "", workflow: str = WORKFLOW) -> None:
        self.write("pyproject.toml", PYPROJECT.format(deps=deps, sources=sources))
        self.write(".github/workflows/deploy.yml", workflow)
        self.write("web/__init__.py", "")
        self.write("web/run.py", "import json\nfrom web import helper\n")

    def check(self) -> tuple[int, dict]:
        git = ["git", "-C", str(self.repo), "-c", "user.name=t", "-c", "user.email=t@t"]
        subprocess.run([*git, "add", "-A"], check=True)
        subprocess.run([*git, "commit", "-qm", "t"], check=True)
        done = subprocess.run([sys.executable, str(SCRIPT), "--repo", str(self.repo), "--timeout", "120"],
                              capture_output=True, text=True, encoding="utf-8")
        return done.returncode, json.loads(done.stdout) if done.stdout.strip() else {"stderr": done.stderr}

    def test_stdlib_and_local_imports_pass(self) -> None:
        self.project()
        self.write("web/helper.py", "import os\n")
        code, data = self.check()
        self.assertEqual(code, 0, data)
        self.assertEqual(data["installs"][0]["exit_code"], 0)

    def test_undeclared_import_fails_with_file_and_line(self) -> None:
        self.project()
        self.write("web/helper.py", "import os\nimport yaml\n")
        code, data = self.check()
        self.assertEqual(code, 1, data)
        self.assertEqual([(m["file"], m["line"], m["module"]) for m in data["imports"]], [("web/helper.py", 2, "yaml")])

    def test_import_guarded_by_import_error_is_not_counted(self) -> None:
        self.project()
        self.write("web/helper.py", "try:\n    import yaml\nexcept ImportError:\n    yaml = None\n")
        code, data = self.check()
        self.assertEqual(code, 0, data)

    def test_dependency_that_cannot_be_fetched_fails_at_install(self) -> None:
        self.project(deps='"privpkg"', sources='\n[tool.uv.sources]\nprivpkg = { git = "https://127.0.0.1:9/private/privpkg.git" }\n')
        self.write("web/helper.py", "")
        code, data = self.check()
        self.assertEqual(code, 1, data)
        self.assertNotEqual(data["installs"][0]["exit_code"], 0)
        self.assertIn("裝不起來", data["problems"][0])

    def test_plan_folder_dockerfile_is_ignored_and_no_uv_sync_is_skipped(self) -> None:
        self.write("README.md", "demo\n")
        self.write("specs/plans/001-demo/deploy/Dockerfile", "FROM python:3.12\nRUN uv sync --frozen\n")
        code, data = self.check()
        self.assertEqual((code, data.get("skipped")), (0, True), data)

    @staticmethod
    def job(*runs: str) -> str:
        steps = "".join(f"      - run: {run}\n" for run in runs)
        return f"name: d\non: push\njobs:\n  test:\n    runs-on: x\n    steps:\n{steps}"

    def test_uv_run_resyncs_with_its_own_flags_and_fails(self) -> None:
        # uv run 預設會再同步一次,旗標(例如指到不存在的分組,等同 dev 分組裝不起來)要照跑
        self.project(workflow=self.job("uv sync", "uv run --group nope python -m web.run"))
        self.write("web/helper.py", "")
        code, data = self.check()
        self.assertEqual(code, 1, data)
        self.assertEqual(data["installs"][0]["exit_code"], 0)
        self.assertNotEqual(data["installs"][1]["exit_code"], 0)
        self.assertIn("uv run --group nope", data["problems"][0])

    def test_uv_run_no_sync_does_not_resync(self) -> None:
        self.project(workflow=self.job("uv sync", "uv run --no-sync --group nope python -m web.run"))
        self.write("web/helper.py", "")
        code, data = self.check()
        self.assertEqual(code, 0, data)
        self.assertEqual(len(data["installs"]), 1)

    def test_every_uv_sync_in_a_job_is_checked_not_just_the_last(self) -> None:
        # 沒有 uv.lock 時 --frozen 會失敗;只驗最後一個 uv sync 會漏掉
        self.project(workflow=self.job("uv sync --frozen", "uv sync"))
        self.write("web/helper.py", "")
        code, data = self.check()
        self.assertEqual(code, 1, data)
        self.assertNotEqual(data["installs"][0]["exit_code"], 0)
        self.assertEqual(len(data["installs"]), 1)


if __name__ == "__main__":
    unittest.main()
