"""共用的 check_design.py(正本 shared/scripts/check_design.py)的 --verified:架構驗收 design-verify 回寫之後的模式對照表後兩欄。

  - 沒給 --verified:後兩欄是「待驗收」或憲法取代後的寫法(例如 TBD)都過
  - 給 --verified:實作數是整數、Scenario 欄按具體角色寫「<角色> <個數> 個」且項數等於實作數,或兩欄都是無抽象角色才過
  - 對照組:給 --verified 而後兩欄還是「待驗收」→ 不過;實作數寫「兩種」、Scenario 欄寫「流1」這種格式 → 不過
「修改既有設計文件時沒動到的列保留原值」這條規則(design-plan 設計文件-規範〈模式對照表後兩欄寫「待驗收」〉)需要前一版才判斷得了,
腳本只讀當下的檔,這裡不測、腳本也不檢查。
素材沿用 ci/test_check_design_zero_patterns.py 的最小設計文件。
用法:python3 -m unittest ci.test_check_design_verified
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ci.test_check_design_zero_patterns import CONTRACT, DESIGN, RECORD, SPEC, TABLE  # noqa: E402

ROOT = Path(os.environ.get("SKILLS_ROOT", Path(__file__).resolve().parent.parent / ".agents" / "skills"))
SCRIPTS = [ROOT / "design-plan" / "scripts" / "check_design.py", ROOT / "design-verify" / "scripts" / "check_design.py"]


def row(count: str, used: str) -> str:
    return f"| 狀態模式(候1) | 力1 | 001-FR-001 | {count} | {used} |\n"


class CheckDesignVerified(unittest.TestCase):
    def run_check(self, script: Path, table_row: str, verified: bool):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = root / "specs" / "plans" / "001-community-bot"
            plan.mkdir(parents=True)
            (plan / "spec.md").write_text(SPEC, encoding="utf-8")
            (root / "backend.openapi.yaml").write_text(CONTRACT, encoding="utf-8")
            (root / "backend.md").write_text(DESIGN.format(table=TABLE + table_row, records=RECORD), encoding="utf-8")
            command = [sys.executable, str(script), "--design", str(root / "backend.md"), "--spec", str(plan / "spec.md"),
                       "--contract", str(root / "backend.openapi.yaml")]
            if verified:
                command.append("--verified")
            return subprocess.run(command, capture_output=True, text=True, encoding="utf-8")

    def assert_result(self, table_row: str, verified: bool, code: int):
        for script in SCRIPTS:
            with self.subTest(script=str(script), row=table_row, verified=verified):
                result = self.run_check(script, table_row, verified)
                self.assertEqual(result.returncode, code, result.stdout + result.stderr)
                self.assertEqual(json.loads(result.stdout)["passed"], code == 0)

    def test_pending_passes_without_verified(self):
        self.assert_result(row("待驗收", "待驗收"), False, 0)

    def test_constitution_marker_passes_without_verified(self):
        self.assert_result(row("TBD", "TBD"), False, 0)

    def test_measured_values_pass_with_verified(self):
        self.assert_result(row("2", "JpegThumbnail 3 個、PngThumbnail 0 個"), True, 0)
        self.assert_result(row("無抽象角色", "無抽象角色"), True, 0)

    def test_union_format_fails_with_verified(self):
        # 對照組:舊的聯集寫法不再接受,要按具體角色分開寫
        self.assert_result(row("2", "5 個:HP與傷害.feature(3)、發動三連猜.feature(2)"), True, 1)

    def test_role_count_mismatch_fails_with_verified(self):
        self.assert_result(row("3", "JpegThumbnail 3 個、PngThumbnail 1 個"), True, 1)
        self.assert_result(row("無抽象角色", "無"), True, 1)

    def test_pending_fails_with_verified(self):
        self.assert_result(row("待驗收", "待驗收"), True, 1)
        self.assert_result(row("2", "待驗收"), True, 1)

    def test_bad_format_fails_with_verified(self):
        self.assert_result(row("兩種", "JpegThumbnail 3 個"), True, 1)
        self.assert_result(row("2", "流1"), True, 1)


if __name__ == "__main__":
    unittest.main()
