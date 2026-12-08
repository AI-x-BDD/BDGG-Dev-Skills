"""system-analysis 的 check_plan.py〈「待決問題」表的編號與步驟都存在〉:「提出的步驟」欄收哪些寫法。

005 的 dsl-refine 提出了 Q10–Q12,舊版只收 S<步驟>、tasks、testplan、implement T<編號>,只好寫成 S2 繞過去。
這裡只核對待決問題表那一列的正規式:dsl-refine、tasks、testplan、S2、implement T005、implement T122b 要收;
bare implement、dsl-refined、specify、空白不收。CHECK_PLAN 環境變數可以指到別的版本(例如改前的版本當對照組)。
用法:python3 -m unittest ci.test_check_plan_questions
"""

import importlib.util
import os
import unittest
from pathlib import Path

ROOT = Path(os.environ.get("SKILLS_ROOT", Path(__file__).resolve().parent.parent / ".agents" / "skills"))
SCRIPT = Path(os.environ.get("CHECK_PLAN", ROOT / "system-analysis" / "scripts" / "check_plan.py"))


def load():
    spec = importlib.util.spec_from_file_location("check_plan_under_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def row(step: str) -> str:
    return f"| Q12 | {step} | 整個檔 DELETE 時判讀表對不上:(a)修腳本(先採用)(b)不改 | — | (a) |"


class QuestionStepTest(unittest.TestCase):
    def setUp(self) -> None:
        self.pattern = load().QUESTION_ROW

    def test_accepted_steps(self) -> None:
        for step in ("dsl-refine", "tasks", "testplan", "S2", "implement T005", "implement T122b"):
            with self.subTest(step=step):
                self.assertIsNotNone(self.pattern.match(row(step)))

    def test_rejected_steps(self) -> None:
        for step in ("implement", "dsl-refined", "specify", ""):
            with self.subTest(step=step):
                self.assertIsNone(self.pattern.match(row(step)))


if __name__ == "__main__":
    unittest.main()
