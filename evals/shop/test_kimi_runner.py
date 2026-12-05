import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from runner import run_case


class ShopKimiRunner(unittest.TestCase):
    def test_run_case_uses_kimi_for_answer_and_judge(self) -> None:
        with tempfile.TemporaryDirectory(prefix="shop-kimi-runner-test-") as temporary_dir:
            temporary_path = Path(temporary_dir)
            bin_path = temporary_path / "bin"
            bin_path.mkdir()
            kimi_path = bin_path / "kimi"
            kimi_path.write_text(
                """#!/usr/bin/env python3
import json
import sys

prompt = sys.argv[sys.argv.index("-p") + 1]
if "Candidate answer:" in prompt:
    content = json.dumps({
        "passed": True,
        "checks": [{"criterion": "Точная модель", "passed": True, "reason": "Совпадает"}],
        "summary": "Все критерии выполнены",
    }, ensure_ascii=False)
else:
    content = "Ответ Kimi"
print(json.dumps({"role": "assistant", "content": content}, ensure_ascii=False))
""",
                encoding="utf-8",
            )
            kimi_path.chmod(0o755)
            codex_path = bin_path / "codex"
            codex_path.write_text("#!/bin/bash\nexit 99\n", encoding="utf-8")
            codex_path.chmod(0o755)
            case_path = temporary_path / "case.json"
            case_path.write_text(
                json.dumps(
                    {
                        "id": "kimi-smoke",
                        "prompt": "Найди конкретный товар",
                        "rubric": ["Точная модель"],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            environment = os.environ.copy()
            environment["PATH"] = f"{bin_path}:{environment['PATH']}"

            with patch.dict(os.environ, environment, clear=True):
                result = run_case(case_path)

        self.assertEqual(result["case"], "kimi-smoke")
        self.assertEqual(result["answer"], "Ответ Kimi")
        self.assertTrue(result["verdict"]["passed"])
        self.assertEqual(result["verdict"]["summary"], "Все критерии выполнены")


if __name__ == "__main__":
    unittest.main()
