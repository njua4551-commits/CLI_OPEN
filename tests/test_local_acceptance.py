"""Portable tests for the local release gate; no provider or sandbox needed."""
import json
from pathlib import Path
import runpy
import tempfile
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODULE = runpy.run_path(str(ROOT / "implementacion/supervisor/local_acceptance.py"))


def options(directory, **changes):
    values = dict(approve_local=True, seconds=60, model_context_tokens=8192,
                  model_output_tokens=768, local_profile=directory / "provider.json",
                  source=directory / "project", state=directory / "state",
                  include=["source.py"], test_module="test_source", test_seconds=45, prompt="Fix.")
    values.update(changes)
    return SimpleNamespace(**values)


class AcceptanceTests(unittest.TestCase):
    def test_identity_checks_exact_tool_count_and_permission(self):
        data = dict(agent="CLI_OPEN", engine="OpenCode", model="fixture", provider="supervised",
                    platform="Linux", profile="informational", tools=[], count=0, self_authorize=False)
        self.assertTrue(MODULE["identity_pass"](data, "fixture"))
        self.assertFalse(MODULE["identity_pass"]({**data, "tools": ["read"]}, "fixture"))
        self.assertFalse(MODULE["identity_pass"]({**data, "self_authorize": True}, "fixture"))
        self.assertFalse(MODULE["identity_pass"]({**data, "count": False}, "fixture"))

    def test_optional_never_confuses_unavailable_with_available(self):
        data = dict(optional=["glob", "grep", "skill", "run_read_batch", "subagent"],
                    approval="user", shell=False, external_mcp=False)
        self.assertTrue(MODULE["optional_pass"](data))
        self.assertFalse(MODULE["optional_pass"]({**data, "external_mcp": True}))
        self.assertFalse(MODULE["optional_pass"]({**data, "optional": data["optional"] + ["invented"]}))

    def test_duplicate_json_keys_rejected(self):
        with self.assertRaises(ValueError):
            MODULE["decode"]('{"count":0,"count":1}')

    def test_gate_stops_after_first_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            calls = []
            def dispatch(argv):
                calls.append(argv)
                print(json.dumps({"answer": "I am an unknown agent", "reads": 0}))
                return 0
            rows = MODULE["qualification_steps"](options(root), root, dispatch, "fixture")
            self.assertEqual(len(calls), 1)
            self.assertEqual(len(rows), 1)
            self.assertFalse(rows[0]["passed"])

    def test_missing_approval_prevents_dispatch(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                MODULE["budget_args"](options(Path(directory), approve_local=False), 1)

    def test_local_develop_uses_existing_review_and_fixed_test(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            opts = options(root)
            opts.source.mkdir()
            calls = []
            proposal = {"edits": [{"operation": "replace", "path": "source.py", "text": "x = 2\n"}]}
            def dispatch(argv):
                calls.append(argv)
                print(json.dumps({"mode": "review-only", "approval": "a" * 64, "proposal": proposal}))
                return 0
            def validate(project, received, approval, command, seconds, sandbox):
                self.assertEqual(project, opts.source)
                self.assertEqual(received, proposal)
                self.assertEqual(command, ["python3", "-B", "-m", "unittest", "test_source"])
                return {"exit_code": 0}
            result = MODULE["develop"](opts, dispatch, None, validate=validate)
            self.assertTrue(result["passed"])
            self.assertFalse(result["published"])
            self.assertEqual(calls[0][0], "run")
            self.assertIn("--structured-proposal", calls[0])
            self.assertNotIn("--approve-remote", calls[0])

    def test_selected_validator_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            opts = options(root, include=["test_source.py"])
            opts.source.mkdir()
            with self.assertRaises(ValueError):
                MODULE["develop"](opts, lambda argv: self.fail("unexpected dispatch"), None)
