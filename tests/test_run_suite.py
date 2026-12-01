"""Deterministic checks for the existing suite's unified runner."""
import contextlib
import io
import json
from pathlib import Path
import runpy
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SUITE = runpy.run_path(str(ROOT / "tests/run-suite.py"))
RUN = SUITE["run_all"]
GLOBALS = RUN.__globals__
CLEAN = {"sha": "a" * 40, "dirty": False}


class UnifiedSuiteTests(unittest.TestCase):
    def run_fixture(self, statuses, identities):
        calls = []
        def invoke(argv, **kwargs):
            calls.append(argv[-2:])
            status = statuses[len(calls) - 1]
            if status == "timeout":
                raise subprocess.TimeoutExpired(argv, 1800)
            return SimpleNamespace(returncode=status)
        output = io.StringIO()
        with patch.dict(GLOBALS, {"checkout_identity": lambda: identities.pop(0)}):
            with patch.object(subprocess, "run", side_effect=invoke):
                with contextlib.redirect_stdout(output):
                    code = RUN()
        return code, calls, output.getvalue()

    def test_all_profiles_skip_oauth_and_report_exact_revision(self):
        code, calls, output = self.run_fixture([0, 0, 0], [CLEAN, CLEAN])
        self.assertEqual(code, 0)
        self.assertEqual(calls, [[name, "--skip-oauth"] for name in ("portable", "linux", "opencode")])
        self.assertEqual(json.loads(output)["sha"], CLEAN["sha"])
        self.assertEqual(json.loads(output)["result"], "GO")

    def test_nonzero_and_timeout_do_not_prevent_remaining_profile(self):
        code, calls, output = self.run_fixture([1, "timeout", 0], [CLEAN, CLEAN])
        self.assertEqual(code, 1)
        self.assertEqual(len(calls), 3)
        self.assertEqual(json.loads(output)["profiles"]["linux"]["status"], "timeout")
        self.assertEqual(json.loads(output)["result"], "NO-GO")

    def test_dirty_checkout_blocks_or_invalidates_report(self):
        dirty = {**CLEAN, "dirty": True}
        code, calls, _ = self.run_fixture([], [dirty])
        self.assertEqual((code, calls), (1, []))
        code, _, output = self.run_fixture([0, 0, 0], [CLEAN, dirty])
        self.assertEqual(code, 1)
        self.assertFalse(json.loads(output)["checkout_unchanged"])


if __name__ == "__main__":
    unittest.main()
