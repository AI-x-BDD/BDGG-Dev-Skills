"""implement 的 plan_scope.py、check_regression.py、check_deleted_rules.py 讀 tasks.md〈端點〉表的方式。

〈端點〉表下方的 `### 依賴矩陣` 也是表格,第一欄是消費端的 Feature File;讀〈端點〉表時要在下一個 `#` 開頭的標題停下,
只收第一欄是 `E<數字>…` 或以「跨端點」開頭的列。夾具是 ch5-1a2b 005 真實 tasks.md 的 `## 端點` 到 `## 影響` 之前那一段
(ci/fixtures/005/tasks.md),三支腳本都要只讀出 frontend、backend、acceptance 3 列;沒有依賴矩陣的舊格式當對照組,也是 3 列。
用法:python3 -m unittest ci.test_endpoint_table(需要 gherkin-official;沒有時整組跳過)
"""

import importlib.util
import os
import unittest
from pathlib import Path

try:
    import gherkin  # noqa: F401
    HAS_GHERKIN = True
except ImportError:
    HAS_GHERKIN = False

ROOT = Path(os.environ.get("SKILLS_ROOT", Path(__file__).resolve().parent.parent / ".agents" / "skills"))
SCRIPTS = ROOT / "implement" / "scripts"
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "005" / "tasks.md"
FOLDERS = ["frontend", "backend", "acceptance"]
IMPACT_TAIL = ("## 影響\n\n| 被波及的 Feature File | 來自哪一列變更 | 類別 | 意思會變的 Rule | 去處 |\n|---|---|---|---|---|\n"
               "| `features/backend/HP與傷害.feature` | `features/backend/dsl.md` § 句型「甲」 | 跟著改實作 | — | Phase 7 |\n")


def load(name: str):
    spec = importlib.util.spec_from_file_location(f"w1a_{name}", SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def endpoint_section() -> str:
    """005 tasks.md 的 `## 端點` 到 `## 影響` 之前那一段。"""
    text = FIXTURE.read_text(encoding="utf-8")
    start = text.index("## 端點\n")
    return text[start:text.index("## 影響\n", start)]


def with_support(section: str) -> str:
    """把〈端點〉表加上第 5 欄「測試支援資料夾」(依賴矩陣不動):前端 `frontend/`、後端兩個資料夾、跨端點寫「無」。"""
    cells = {"| Endpoint ": " 測試支援資料夾 |", "|---|---|": "---|", "| E1 ": " `frontend/` |", "| E2 ": " `backend/tests/`、`./backend/conftest` |",
             "| 跨端點 ": " 無(和前端共用) |"}
    end = section.index("### 依賴矩陣")
    lines = section[:end].splitlines()
    for i, line in enumerate(lines):
        for head, extra in cells.items():
            if line.startswith(head) and not (head == "|---|---|" and line.count("|") != 5):
                lines[i] = line + extra
                break
    return "\n".join(lines) + "\n" + section[end:]


@unittest.skipUnless(HAS_GHERKIN, "沒裝 gherkin-official")
class EndpointTableTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.plan_scope = load("plan_scope")
        cls.check_regression = load("check_regression")
        cls.check_deleted_rules = load("check_deleted_rules")

    def variants(self) -> dict[str, str]:
        section = endpoint_section()
        self.assertIn("### 依賴矩陣", section, "夾具要含依賴矩陣,才測得到它")
        old = section[:section.index("### 依賴矩陣")]
        return {"有依賴矩陣(005)": section + IMPACT_TAIL, "沒有依賴矩陣(舊格式)": old + IMPACT_TAIL,
                "加上測試支援資料夾": with_support(section) + IMPACT_TAIL}

    def test_support_folders(self) -> None:
        """「測試支援資料夾」那一欄進段檔的 support_folders;005 的舊 tasks.md 沒有這一欄,是空的 list(check_evidence 當成沒寫明)。"""
        old = self.plan_scope.parse_endpoints(endpoint_section() + IMPACT_TAIL)
        self.assertEqual([r["support_folders"] for r in old.values()], [[], [], []])
        new = self.plan_scope.parse_endpoints(with_support(endpoint_section()) + IMPACT_TAIL)
        self.assertEqual([r["support_folders"] for r in new.values()], [["frontend/"], ["backend/tests/", "backend/conftest/"], []])

    def test_plan_scope(self) -> None:
        for name, text in self.variants().items():
            with self.subTest(name):
                rows = self.plan_scope.parse_endpoints(text)
                self.assertEqual([r["folder"].rstrip("/") for r in rows.values()], FOLDERS)
                self.assertEqual(list(rows), ["E1", "E2", "跨端點"])
                self.assertEqual(rows["E2"]["regression_command"], "cd backend && uv run behave")
                self.assertIsNone(rows["跨端點"]["regression_command"])

    def test_check_regression(self) -> None:
        for name, text in self.variants().items():
            with self.subTest(name):
                rows = self.check_regression.parse_endpoints(text)
                self.assertEqual([r["folder"] for r in rows], FOLDERS)
                self.assertEqual([r["command"] for r in rows],
                                 ["cd frontend && npx bddgen && npx playwright test", "cd backend && uv run behave", None])

    def test_check_deleted_rules(self) -> None:
        for name, text in self.variants().items():
            with self.subTest(name):
                runners = self.check_deleted_rules.folder_runners(text)
                self.assertEqual(list(runners), FOLDERS)
                self.assertTrue(runners["backend"].endswith("../specs/truth/features/backend"))


if __name__ == "__main__":
    unittest.main()
