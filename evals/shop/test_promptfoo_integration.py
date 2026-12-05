import json
import unittest
from pathlib import Path

from promptfoo_tests import generate_tests


EVAL_DIR = Path(__file__).resolve().parent


class ShopPromptfooTests(unittest.TestCase):
    def test_generator_reuses_existing_case_and_rubric(self) -> None:
        case_path = EVAL_DIR / "cases" / "iphone_new_reliable.json"
        case = json.loads(case_path.read_text(encoding="utf-8"))

        tests = generate_tests({"cases": ["iphone_new_reliable.json"]})

        self.assertEqual(len(tests), 1)
        self.assertEqual(tests[0]["description"], case["id"])
        self.assertEqual(tests[0]["vars"]["request"], case["prompt"])
        self.assertEqual(tests[0]["vars"]["case_path"], "cases/iphone_new_reliable.json")
        self.assertEqual(
            tests[0]["assert"],
            [{"type": "python", "value": "file://promptfoo_assert.py"}],
        )


if __name__ == "__main__":
    unittest.main()
