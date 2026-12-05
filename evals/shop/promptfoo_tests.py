import json
from pathlib import Path


EVAL_DIR = Path(__file__).resolve().parent


def generate_tests(config=None):
    config = config or {}
    case_names = config.get("cases", ["iphone_new_reliable.json"])
    tests = []
    for case_name in case_names:
        case_path = EVAL_DIR / "cases" / case_name
        case = json.loads(case_path.read_text(encoding="utf-8"))
        tests.append(
            {
                "description": case["id"],
                "vars": {
                    "request": case["prompt"],
                    "case_path": f"cases/{case_name}",
                },
                "assert": [
                    {"type": "python", "value": "file://promptfoo_assert.py"}
                ],
            }
        )
    return tests
