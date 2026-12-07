"""shared/scripts/check_workflows.py:workflow 的結構與每個 uses 引用的 action 是否存在。

git 與 GitHub API 都換成替身,不連網路:PATH 最前面放一支假的 git(依 repo 名稱與 ref 回 exit 0、2 或 128),
--api-base 指向本機的 HTTP 替身(SHA 開頭是 a 的回 200,其餘回 422)。
對照組:同一份 workflow 只差 `@v10` 與 `@v10.4.2`,前者要判不過、後者要判過;repo 不存在、連不上、運算式、
缺 on、step 同時有 uses 與 run 都要判不過;compose.yaml 放在同一個資料夾不能被當成 workflow。
用法:python3 -m unittest ci.test_check_workflows(要先裝 pyyaml)
"""

import http.server
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "shared" / "scripts" / "check_workflows.py"

FAKE_GIT = """#!/bin/sh
# 假的 git:只處理 ls-remote。repo 名稱含 nope 回「找不到」,含 offline 回連線失敗,ref 是 v10 回 exit 2。
url=""; ref=""
for a in "$@"; do
  case "$a" in
    http*) url="$a" ;;
    refs/tags/*) ref="${a#refs/tags/}" ;;
  esac
done
case "$url" in
  *nope*) echo "remote: Repository not found." >&2; echo "fatal: repository '$url/' not found" >&2; exit 128 ;;
  *offline*) echo "fatal: unable to access '$url/': Could not resolve host: fake.invalid" >&2; exit 128 ;;
esac
[ "$ref" = "v10" ] && exit 2
printf '1111111111111111111111111111111111111111\\trefs/tags/%s\\n' "$ref"
exit 0
"""

WORKFLOW = """name: deploy
on:
  push:
    branches: [main]
jobs:
  test:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v7
      - uses: astral-sh/setup-uv@{uv}
      - run: uv sync --frozen
"""

COMPOSE = """services:
  app:
    image: demo:1.0
"""


class Api(http.server.BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        sha = self.path.rsplit("/", 1)[-1]
        self.send_response(200 if sha.startswith("a") else 422)
        self.end_headers()
        self.wfile.write(b"{}")

    def log_message(self, *args) -> None:
        pass


class CheckWorkflowsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = http.server.HTTPServer(("127.0.0.1", 0), Api)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.api = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        git = bin_dir / "git"
        git.write_text(FAKE_GIT, encoding="utf-8")
        git.chmod(0o755)
        self.env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}/usr/bin{os.pathsep}/bin"}

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write(self, name: str, text: str) -> Path:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def run_check(self, *paths: Path) -> tuple[int, dict, str]:
        args = [sys.executable, str(SCRIPT), "--git-base", "https://fake.invalid", "--api-base", self.api, "--timeout", "5"]
        for path in paths:
            args += ["--path", str(path)]
        done = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", env=self.env)
        data = json.loads(done.stdout) if done.stdout.strip() else {}
        return done.returncode, data, done.stderr

    def statuses(self, data: dict) -> dict[str, str]:
        return {u["uses"]: u["status"] for f in data["files"] for u in f["uses"]}

    def test_floating_tag_that_does_not_exist_fails(self) -> None:
        folder = self.root / "deploy"
        self.write("deploy/deploy.yml", WORKFLOW.format(uv="v10"))
        self.write("deploy/compose.yaml", COMPOSE)
        code, data, _ = self.run_check(folder)
        self.assertEqual(code, 1)
        self.assertEqual(self.statuses(data)["astral-sh/setup-uv@v10"], "missing")
        self.assertEqual(self.statuses(data)["actions/checkout@v7"], "exists")
        self.assertEqual(data["files"][0]["uses"][1]["line"], 10)
        self.assertEqual([Path(p).name for p in data["ignored"]], ["compose.yaml"])

    def test_full_version_tag_passes(self) -> None:
        code, data, _ = self.run_check(self.write("deploy.yml", WORKFLOW.format(uv="v10.4.2")))
        self.assertEqual(code, 0, data)
        self.assertTrue(data["passed"])
        self.assertFalse(data["files"][0]["structure_problems"])

    def test_repo_missing_and_unreachable_both_fail(self) -> None:
        text = WORKFLOW.format(uv="v10.4.2").replace("actions/checkout@v7", "actions/nope@v7") + "      - uses: acme/offline@v1\n"
        code, data, _ = self.run_check(self.write("deploy.yml", text))
        self.assertEqual(code, 1)
        self.assertEqual(self.statuses(data)["actions/nope@v7"], "repo-missing")
        self.assertEqual(self.statuses(data)["acme/offline@v1"], "unreachable")

    def test_sha_is_checked_through_api(self) -> None:
        good, bad = "a" * 40, "b" * 40
        text = WORKFLOW.format(uv="v10.4.2").replace("actions/checkout@v7", f"actions/checkout@{good}") + f"      - uses: acme/tool@{bad}\n"
        code, data, _ = self.run_check(self.write("deploy.yml", text))
        self.assertEqual(code, 1)
        self.assertEqual(self.statuses(data)[f"actions/checkout@{good}"], "exists")
        self.assertEqual(self.statuses(data)[f"acme/tool@{bad}"], "missing")

    def test_local_and_docker_are_not_failures_but_expressions_are(self) -> None:
        base = WORKFLOW.format(uv="v10.4.2")
        ok = base + "      - uses: ./.github/actions/setup\n      - uses: docker://alpine:3.20\n"
        code, data, _ = self.run_check(self.write("ok.yml", ok))
        self.assertEqual(code, 0, data)
        self.assertEqual(self.statuses(data)["docker://alpine:3.20"], "unverified")
        bad = base + "      - uses: actions/setup-node@${{ matrix.v }}\n"
        code, data, _ = self.run_check(self.write("bad.yml", bad))
        self.assertEqual(code, 1)
        self.assertEqual(self.statuses(data)["actions/setup-node@${{ matrix.v }}"], "invalid")
        self.assertEqual(data["files"][0]["uses"][-1]["line"], 12)

    def test_reusable_workflow_job_is_checked(self) -> None:
        text = "on: push\njobs:\n  call:\n    uses: acme/nope/.github/workflows/x.yml@v1\n"
        code, data, _ = self.run_check(self.write("call.yml", text))
        self.assertEqual(code, 1)
        self.assertEqual(self.statuses(data)["acme/nope/.github/workflows/x.yml@v1"], "repo-missing")

    def test_structure_problems_fail(self) -> None:
        text = "jobs:\n  a:\n    steps:\n      - run: echo hi\n        uses: actions/checkout@v7\n"
        code, data, _ = self.run_check(self.write("broken.yml", text))
        self.assertEqual(code, 1)
        problems = " ".join(data["files"][0]["structure_problems"])
        self.assertIn("缺少 on", problems)
        self.assertIn("沒有 runs-on", problems)
        self.assertIn("要有而且只有 uses 與 run 其中一個", problems)

    def test_no_workflow_is_skipped_but_a_non_workflow_file_fails(self) -> None:
        (self.root / "empty").mkdir()
        self.write("empty/compose.yaml", COMPOSE)
        code, data, _ = self.run_check(self.root / "empty")
        self.assertEqual((code, data["skipped"]), (0, True))
        code, data, _ = self.run_check(self.write("compose.yaml", COMPOSE))
        self.assertEqual(code, 1, "單一檔不是 workflow 就判不過")
        missing = self.root / "repo" / ".github" / "workflows"
        code, data, stderr = self.run_check(missing)
        self.assertEqual((code, data["skipped"], data["missing_paths"]), (0, True, [str(missing)]), "repo 沒有 workflow 資料夾算跳過")
        self.assertIn("不存在", stderr)

    def test_github_workflows_folder_checks_every_yaml(self) -> None:
        folder = self.root / "repo" / ".github" / "workflows"
        self.write("repo/.github/workflows/broken.yml", "on: push\njobs: [\n")
        self.write("repo/.github/workflows/nojobs.yml", "on: push\n")
        code, data, _ = self.run_check(folder)
        self.assertEqual(code, 1)
        self.assertFalse(data["skipped"])
        self.assertEqual(data["ignored"], [])
        self.assertEqual(sorted(Path(f["path"]).name for f in data["files"]), ["broken.yml", "nojobs.yml"])

    def test_other_folder_flags_unparsable_file_with_top_level_jobs(self) -> None:
        folder = self.root / "deploy"
        self.write("deploy/deploy.yml", "on: push\njobs: [\n")
        self.write("deploy/compose.yaml", COMPOSE)
        code, data, _ = self.run_check(folder)
        self.assertEqual(code, 1)
        self.assertEqual([Path(f["path"]).name for f in data["files"]], ["deploy.yml"])
        self.assertEqual([Path(p).name for p in data["ignored"]], ["compose.yaml"])


if __name__ == "__main__":
    unittest.main()
