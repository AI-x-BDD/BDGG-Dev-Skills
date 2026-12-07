"""deploy-plan/scripts/check_deploy.py:設定 secret 的腳本與部署手冊(issue #14)。

每個測試在暫存目錄建一份最小的部署資料夾:compose.yaml(一個服務、用到四個機密與一個公開設定)、.env.example、
deploy-plan 樣板的範例 set-secrets.example.sh 與 部署手冊.example.md(複製成 set-secrets.sh、部署手冊.md),
加上 plan.md(S1 → E1)與 spec.md(FR-001)。
涵蓋:照範例寫的資料夾兩項都過;.env.example 沒有機密時不需要腳本;
對照組:沒有腳本、腳本漏一個機密(名稱只留在註解裡也算漏)、腳本語法錯、手冊沒提腳本、沒有手冊、手冊少一段、〈確認〉少「對外入口」都判不過,而且只落在對應的那一項。
用法:python3 -m unittest ci.test_check_deploy_ops(要有 pyyaml 與 bash)
"""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / ".agents" / "skills" / "deploy-plan"
SCRIPT = SKILL / "scripts" / "check_deploy.py"
R_SECRETS = "設定 secret 的腳本涵蓋每一個機密且語法正確"
R_RUNBOOK = "部署手冊照樣板的段落寫出"
SECRETS = ["TURNSTILE_SECRET", "TUNNEL_TOKEN", "ADMIN_TOKEN", "SOURCE_HASH_KEY"]

COMPOSE = """name: album-share
x-source: S1(E1 部署與網路)依 spec.md、plan.md 與前幾步的規格檔產出
services:
  app:
    x-requirements: [FR-001]
    image: album-share:0.1.0
    environment:
      PUBLIC_BASE_URL: ${{PUBLIC_BASE_URL}}
{secret_env}
"""
PLAN = "# 計畫\n\n### 端點盤點\n\n| 端點 | 名稱 | 需求出處 |\n|---|---|---|\n| E1 | 部署與網路 | FR-001 |\n\n### 分析波段\n\n| 波 | 步驟 | 端點 |\n|---|---|---|\n| 1 | S1 | E1 | deploy-plan |\n"
SPEC = "# 規格\n\n- **FR-001** 使用者可以分享相簿\n"


class CheckDeployOpsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.deploy = root / "deploy"
        self.deploy.mkdir()
        (root / "plan.md").write_text(PLAN, encoding="utf-8")
        (root / "spec.md").write_text(SPEC, encoding="utf-8")
        self.plan, self.spec = root / "plan.md", root / "spec.md"
        self.write_env(SECRETS)
        shutil.copy(SKILL / "templates" / "set-secrets.example.sh", self.deploy / "set-secrets.sh")
        shutil.copy(SKILL / "templates" / "部署手冊.example.md", self.deploy / "部署手冊.md")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write_env(self, secrets: list[str]) -> None:
        env = "".join(f"      {name}: ${{{name}}}\n" for name in secrets)
        (self.deploy / "compose.yaml").write_text(COMPOSE.format(secret_env=env.rstrip("\n")), encoding="utf-8")
        (self.deploy / ".env.example").write_text("".join(f"{name}=\n" for name in ["PUBLIC_BASE_URL", *secrets]), encoding="utf-8")

    def edit(self, name: str, old: str, new: str) -> None:
        path = self.deploy / name
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new), encoding="utf-8")

    def run_check(self) -> tuple[int, dict[str, dict]]:
        result = subprocess.run([sys.executable, str(SCRIPT), "--compose", str(self.deploy / "compose.yaml"), "--plan", str(self.plan), "--spec", str(self.spec), "--step", "S1"],
                                capture_output=True, text=True, encoding="utf-8")
        report = json.loads(result.stdout)
        return result.returncode, {c["rule"]: c for c in report["checks"]}

    def assert_only(self, rule: str, words: str) -> None:
        code, checks = self.run_check()
        self.assertEqual(code, 1)
        failing = [name for name, c in checks.items() if c["result"] == "不過"]
        self.assertEqual(failing, [rule])
        self.assertIn(words, checks[rule]["evidence"])

    def test_example_folder_passes(self) -> None:
        code, checks = self.run_check()
        self.assertEqual(checks[R_SECRETS]["result"], "過", checks[R_SECRETS]["evidence"])
        self.assertEqual(checks[R_RUNBOOK]["result"], "過", checks[R_RUNBOOK]["evidence"])
        self.assertEqual(code, 0)

    def test_no_secrets_needs_no_script(self) -> None:
        self.write_env([])
        (self.deploy / "set-secrets.sh").unlink()
        code, checks = self.run_check()
        self.assertEqual(checks[R_SECRETS]["result"], "過")
        self.assertIn("沒有機密", checks[R_SECRETS]["evidence"])
        self.assertEqual(code, 0)

    def test_missing_script_fails(self) -> None:
        (self.deploy / "set-secrets.sh").unlink()
        self.assert_only(R_SECRETS, "不存在")

    def test_script_missing_one_secret_fails(self) -> None:
        self.edit("set-secrets.sh", "GENERATED=(ADMIN_TOKEN SOURCE_HASH_KEY)", "GENERATED=(ADMIN_TOKEN)")
        self.edit("set-secrets.sh", "HANDED=(ADMIN_TOKEN SOURCE_HASH_KEY)", "HANDED=(ADMIN_TOKEN)")
        self.assert_only(R_SECRETS, "SOURCE_HASH_KEY")

    def test_script_syntax_error_fails(self) -> None:
        self.edit("set-secrets.sh", "put() { printf", "put() {{ printf")
        self.assert_only(R_SECRETS, "bash -n")

    def test_runbook_not_pointing_to_script_fails(self) -> None:
        text = (self.deploy / "部署手冊.md").read_text(encoding="utf-8").replace("deploy/set-secrets.sh", "fly secrets set")
        (self.deploy / "部署手冊.md").write_text(text, encoding="utf-8")
        self.assert_only(R_SECRETS, "沒有提到 set-secrets.sh")

    def test_missing_runbook_fails(self) -> None:
        (self.deploy / "部署手冊.md").unlink()
        self.assert_only(R_RUNBOOK, "不存在")

    def test_runbook_missing_section_fails(self) -> None:
        self.edit("部署手冊.md", "## 改設定之後\n", "## 之後\n")
        self.assert_only(R_RUNBOOK, "段落要依序是")

    def test_runbook_without_entry_check_fails(self) -> None:
        self.edit("部署手冊.md", "| 對外入口 | `curl", "| 首頁 | `curl")
        self.assert_only(R_RUNBOOK, "對外入口")


if __name__ == "__main__":
    unittest.main()
