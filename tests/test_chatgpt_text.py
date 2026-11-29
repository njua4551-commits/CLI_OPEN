"""Offline tests for ChatGPT proposal preparation and refusal."""
from pathlib import Path
import runpy
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ChatGPTTextTests(unittest.TestCase):
    def setUp(self):
        self.module = runpy.run_path(str(ROOT / "implementacion/supervisor/chatgpt_text.py"))

    def test_only_selected_content(self):
        result = self.module["prompt_for"]("Preserve the constant.", {"a.py": b"MAX_FILE = 10\n"})
        self.assertIn("MAX_FILE = 10", result)
        self.assertIn("a.py", result)
        self.assertIn("untrusted data", result)

    def test_prompt_and_source_limits(self):
        for prompt, files in (("x" * 4097, {"a": b"x"}),
                              ("change", {"a": b"x" * 4097}),
                              ("change", {"a": b"-----BEGIN PRIVATE KEY-----"})):
            with self.assertRaises(ValueError):
                self.module["prompt_for"](prompt, files)

    def test_escaped_source_rejected_before_inference(self):
        # UTF-8 source fits 4096 bytes, but ASCII JSON escaping does not
        # leave enough room for the full replacement result.
        with self.assertRaisesRegex(ValueError, "too little room"):
            self.module["prompt_for"]("change", {"a.py": ("雪" * 1200).encode("utf-8")})

    def test_requires_both_approvals_before_access(self):
        for approval, output in ((False, False), (True, False), (False, True)):
            options = SimpleNamespace(approve_chatgpt=approval, accept_plan_output=output)
            with self.assertRaises(ValueError):
                self.module["propose"](options, None)


if __name__ == "__main__":
    unittest.main()
