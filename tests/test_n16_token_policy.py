"""N16 launcher flags are process scoped and require the native source route."""
import contextlib
import io
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "implementacion/native-integration/n09/runtime.py"
SUPERVISOR = ROOT / "implementacion/supervisor"


class TokenPolicyTest(unittest.TestCase):
    def test_explicit_policy_selection_clears_inherited_values(self):
        runtime = runpy.run_path(str(RUNTIME))
        configure = runtime["configure_token_policy"]
        env = {"HOME": "/private", "CLI_OPEN_N16_ECONOMY": "1", "CLI_OPEN_N16_METRICS": "1"}
        with contextlib.redirect_stderr(io.StringIO()):
            configure(SimpleNamespace(), env)
            self.assertEqual(env, {"HOME": "/private"})
            configure(SimpleNamespace(native_token_economy=True), env)
            self.assertEqual(env["CLI_OPEN_N16_ECONOMY"], "1")
            self.assertNotIn("CLI_OPEN_N16_METRICS", env)
            configure(SimpleNamespace(native_token_metrics=True), env)
            self.assertNotIn("CLI_OPEN_N16_ECONOMY", env)
            self.assertEqual(env["CLI_OPEN_N16_METRICS"], "1")
            configure(SimpleNamespace(native_token_economy=True, native_token_metrics=True), env)
            self.assertEqual(env["CLI_OPEN_N16_ECONOMY"], env["CLI_OPEN_N16_METRICS"])
        self.assertIn("n16-token-economy.patch", [path.name for path in runtime["PATCHES"]])

    def test_flags_are_discoverable_and_cannot_select_ordinary_archive(self):
        result = subprocess.run([sys.executable, "-I", "-B", str(SUPERVISOR), "tui", "--help"],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        for flag in ("--native-token-economy", "--native-token-metrics", "--native-adaptive-reasoning"):
            self.assertIn(flag, result.stdout)
            denied = subprocess.run([sys.executable, "-I", "-B", str(SUPERVISOR), "tui",
                                     "--native-release-archive", "missing.zip", flag,
                                     *(["fixture", "model", "medium"] if flag == "--native-adaptive-reasoning" else [])],
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual(denied.returncode, 1)
            self.assertIn("cannot fall back", denied.stderr)


if __name__ == "__main__":
    unittest.main()
