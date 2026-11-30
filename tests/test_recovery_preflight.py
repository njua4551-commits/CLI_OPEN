"""Incomplete recovery is rejected before SDK verification or resource admission."""
from contextlib import ExitStack
import os
from pathlib import Path
import runpy
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(os.name == "posix" and getattr(os, "geteuid", lambda: 0)() != 0,
                     "unprivileged POSIX task state required")
class RecoveryPreflightTests(unittest.TestCase):
    def test_empty_or_short_ledger_rejected_before_expensive_setup(self):
        owner = runpy.run_path(str(ROOT / "implementacion/supervisor/task_owner.py"))
        run = owner["run_owned"]
        globals_ = run.__globals__
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            source = root / "source.txt"
            source.write_text("fixture")
            state = root / "state"
            state.mkdir(mode=0o700)
            ledger = state / "task.sqlite"
            options = SimpleNamespace(
                seconds=75, admission_wait=0, synthetic_mcp=None, remote_url=None,
                approve_remote=False, port=8080, identity="fixture", state=state,
                recover=True, resource_limits="enforce", source=source)
            budget = {"task_requests": 3, "task_input_bytes": 4096, "task_output_tokens": 512}
            original = runpy.run_path
            def load(path, *args, **kwargs):
                if Path(path).name == "runtime_integrity.py":
                    self.fail("invalid state reached SDK preflight")
                return original(path, *args, **kwargs)
            for content in (b"", b"not a database"):
                ledger.write_bytes(content)
                ledger.chmod(0o600)
                with patch.dict(os.environ, {"CLI_OPEN_TASK_RECOVERY_TOKEN": "a" * 32}), \
                     patch.object(globals_["platform"], "system", return_value="Linux"), \
                     patch.object(globals_["platform"], "machine", return_value="x86_64"), \
                     patch.dict(globals_["TEXT_BUDGETS"], {"native_budget": lambda *a, **k: budget}), \
                     patch.dict(globals_["RESOURCE_LIMITS"], {"admit": lambda *a, **k: self.fail("invalid state admitted")}), \
                     patch.object(runpy, "run_path", side_effect=load), ExitStack() as stack:
                    with self.assertRaisesRegex(owner["EnvironmentUnavailable"], "Incomplete supervised recovery state"):
                        run(options, lambda *a, **k: self.fail("sandbox called"), stack)
                self.assertEqual(ledger.read_bytes(), content)
                self.assertEqual(list(state.iterdir()), [ledger])
