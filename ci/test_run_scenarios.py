"""design-verify 的 run_scenarios.py:執行回歸指令、解析 junit、比對基準。

用一支假的 runner(python 寫出 junit XML)代替真的測試工具:
  - 全部通過 → all_green true,counts 對得上,feature 取 classname、沒有 classname 時取 testsuite 名
  - 一個 failure、一個 skipped → all_green false,exit 0(紅燈是結果,不是腳本失敗)
  - 給 --baseline:基準 passed、這次 failed 或不見了的列進 newly_failing
  - 每個 scenario 有唯一的 id;同名 testcase 依序接 #2,重跑時 id 不變
  - 對照組:兩個同名 testcase 都從綠變紅 → newly_failing_count 是 2(只用名稱比對會少算成 1)
  - junit 是資料夾:讀底下所有 .xml;既有的 .xml 不刪、不讀,只讀這次新產生的
  - 對照組:指令沒有產生 junit → exit 2;指令逾時 → exit 2
RUN_SCENARIOS 環境變數可以指到別的版本。
用法:python3 -m unittest ci.test_run_scenarios
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(os.environ.get("SKILLS_ROOT", Path(__file__).resolve().parent.parent / ".agents" / "skills"))
SCRIPT = Path(os.environ.get("RUN_SCENARIOS", ROOT / "design-verify" / "scripts" / "run_scenarios.py"))

RUNNER = '''import sys
from pathlib import Path

mode, out = sys.argv[1], Path(sys.argv[2])
cases = {
    "green": ['<testcase classname="通知" name="寄信"/>', '<testcase classname="通知" name="簡訊"/>', '<testcase name="下單"/>'],
    "red": ['<testcase classname="通知" name="寄信"><failure message="x"/></testcase>',
            '<testcase classname="通知" name="簡訊"><skipped/></testcase>'],
    # 同一個 Feature File 不同 Rule 底下的同名 Scenario
    "dup-green": ['<testcase classname="房間" name="離開"/>', '<testcase classname="房間" name="離開"/>',
                  '<testcase classname="房間" name="進入"/>'],
    "dup-red": ['<testcase classname="房間" name="離開"><failure/></testcase>',
                '<testcase classname="房間" name="離開"><failure/></testcase>', '<testcase classname="房間" name="進入"/>'],
}[mode]
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text('<?xml version="1.0" encoding="UTF-8"?>\\n<testsuites><testsuite name="訂單">' + "".join(cases)
               + "</testsuite></testsuites>\\n", encoding="utf-8")
print("假的 runner 跑完", mode)
sys.exit(0 if mode.endswith("green") else 1)
'''


class RunScenarios(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        (self.repo / "runner.py").write_text(RUNNER, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def run_script(self, cmd: str, junit: str, *extra: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPT), "--repo", str(self.repo), "--cmd", cmd, "--junit", junit, *extra],
                              capture_output=True, text=True, encoding="utf-8")

    def runner(self, mode: str, out: str) -> str:
        return f'"{sys.executable}" runner.py {mode} {out}'

    def test_green_run(self):
        result = self.run_script(self.runner("green", "reports/junit.xml"), "reports/junit.xml")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        data = json.loads(result.stdout)
        self.assertTrue(data["all_green"])
        self.assertEqual(data["exit_code"], 0)
        self.assertEqual(data["counts"], {"passed": 3, "failed": 0, "skipped": 0, "error": 0, "total": 3})
        self.assertEqual([(s["feature"], s["name"]) for s in data["scenarios"]], [("通知", "寄信"), ("通知", "簡訊"), ("訂單", "下單")])
        self.assertIn("假的 runner 跑完", result.stderr)

    def test_red_run_with_baseline(self):
        green = self.run_script(self.runner("green", "reports/junit.xml"), "reports/junit.xml")
        baseline = self.repo / "baseline.json"
        baseline.write_text(green.stdout, encoding="utf-8")
        result = self.run_script(self.runner("red", "reports/junit.xml"), "reports/junit.xml", "--baseline", str(baseline))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        data = json.loads(result.stdout)
        self.assertFalse(data["all_green"])
        self.assertEqual(data["exit_code"], 1)
        self.assertEqual((data["counts"]["failed"], data["counts"]["skipped"]), (1, 1))
        self.assertEqual([(s["feature"], s["name"], s["status"]) for s in data["newly_failing"]],
                         [("通知", "寄信", "failed"), ("通知", "簡訊", "skipped"), ("訂單", "下單", "missing")])
        self.assertEqual(data["newly_failing_count"], 3)

    def test_duplicate_names_get_unique_ids(self):
        first = self.run_script(self.runner("dup-green", "reports/junit.xml"), "reports/junit.xml")
        again = self.run_script(self.runner("dup-green", "reports/junit.xml"), "reports/junit.xml")
        ids = [s["id"] for s in json.loads(first.stdout)["scenarios"]]
        self.assertEqual(ids, ["junit.xml::房間::離開", "junit.xml::房間::離開#2", "junit.xml::房間::進入"])
        self.assertEqual(ids, [s["id"] for s in json.loads(again.stdout)["scenarios"]])

    def test_duplicate_names_both_newly_failing(self):
        green = self.run_script(self.runner("dup-green", "reports/junit.xml"), "reports/junit.xml")
        baseline = self.repo / "baseline.json"
        baseline.write_text(green.stdout, encoding="utf-8")
        result = self.run_script(self.runner("dup-red", "reports/junit.xml"), "reports/junit.xml", "--baseline", str(baseline))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["newly_failing_count"], 2)
        self.assertEqual([n["id"] for n in data["newly_failing"]], ["junit.xml::房間::離開", "junit.xml::房間::離開#2"])

    def test_junit_directory_keeps_existing_files(self):
        stale = self.repo / "reports" / "TESTS-old.xml"
        stale.parent.mkdir(parents=True)
        stale.write_text('<testsuite name="舊"><testcase name="舊的"/></testsuite>', encoding="utf-8")
        result = self.run_script(self.runner("green", "reports/TESTS-new.xml"), "reports")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        data = json.loads(result.stdout)
        self.assertTrue(stale.exists())
        self.assertEqual(data["counts"]["total"], 3)
        archived = self.repo / "reports" / "archive" / "user.xml"
        archived.parent.mkdir()
        archived.write_text("<x/>", encoding="utf-8")
        again = self.run_script(self.runner("green", "reports/TESTS-new.xml"), "reports")
        self.assertEqual(again.returncode, 0, again.stdout + again.stderr)
        self.assertTrue(archived.exists())
        self.assertEqual(json.loads(again.stdout)["counts"]["total"], 3)

    def test_no_junit_exits_2(self):
        result = self.run_script(f'"{sys.executable}" -c "print(1)"', "reports/junit.xml")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("junit", result.stderr)

    def test_old_junit_is_not_reused(self):
        self.run_script(self.runner("green", "reports/junit.xml"), "reports/junit.xml")
        result = self.run_script(f'"{sys.executable}" -c "print(1)"', "reports/junit.xml")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)

    def test_timeout_exits_2(self):
        result = self.run_script(f'"{sys.executable}" -c "import time; time.sleep(30)"', "reports/junit.xml", "--timeout", "1")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("timeout", result.stderr)


if __name__ == "__main__":
    unittest.main()
