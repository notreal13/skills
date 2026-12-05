import json
from pathlib import Path

from runner import judge_answer


EVAL_DIR = Path(__file__).resolve().parent


def get_assert(output, context):
    case_path = EVAL_DIR / context["vars"]["case_path"]
    case = json.loads(case_path.read_text(encoding="utf-8"))
    verdict = judge_answer(case, output)
    return {
        "pass": verdict["passed"],
        "score": 1 if verdict["passed"] else 0,
        "reason": json.dumps(verdict, ensure_ascii=False),
    }
