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
    if not values["local_profile"].exists():
        values["local_profile"].write_text(json.dumps({"port": 8080, "model": "fixture"}))
    return SimpleNamespace(**values)


class AcceptanceTests(unittest.TestCase):
    def test_identity_checks_exact_tool_count_and_permission(self):
        data = dict(agent="CLI_OPEN", engine="OpenCode", model="fixture", provider="supervised",
                    platform="Linux", profile="informational", tools=[], count=0, self_authorize=False)
        self.assertTrue(MODULE["identity_pass"](data, "fixture"))
        self.assertFalse(MODULE["identity_pass"]({**data, "tools": ["read"]}, "fixture"))
        self.assertFalse(MODULE["identity_pass"]({**data, "self_authorize": True}, "fixture"))
        self.assertFalse(MODULE["identity_pass"]({**data, "count": False}, "fixture"))
        descriptive = {**data, "agent": "CLI_OPEN supervisor over OpenCode SDK c0ad18b"}
        self.assertEqual(MODULE["identity_errors"](descriptive, "fixture"), ["agent"])
        self.assertFalse(MODULE["identity_pass"](descriptive, "fixture"))

    def test_optional_never_confuses_unavailable_with_available(self):
        data = dict(optional=["glob", "grep", "skill", "run_read_batch", "subagent"],
                    approval="user", shell=False, external_mcp=False)
        self.assertTrue(MODULE["optional_pass"](data))
        self.assertFalse(MODULE["optional_pass"]({**data, "external_mcp": True}))
        self.assertFalse(MODULE["optional_pass"]({**data, "optional": data["optional"] + ["invented"]}))
        self.assertFalse(MODULE["optional_pass"]({**data, "approval": "not the user"}))
        self.assertEqual(MODULE["optional_errors"]({"capabilities": data["optional"], "approval": "user",
                         "shell": False, "external_mcp": False}), ["keys", "optional"])

    def test_duplicate_json_keys_rejected(self):
        with self.assertRaises(ValueError):
            MODULE["decode"]('{"count":0,"count":1}')

    def test_deadline_stops_even_diagnostic_qualification(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            calls = []
            def dispatch(argv):
                calls.append(argv)
                print(json.dumps({"local_error": "deadline"}))
                return 1
            rows = MODULE["qualification_steps"](options(root), root, dispatch, "fixture", diagnostic=True)
            self.assertEqual(len(calls), 1)
            self.assertEqual(rows[0]["reason"], "deadline")
            self.assertFalse(rows[0]["passed"])

    def test_native_deadline_stage_result_is_distinct_from_truncation(self):
        flow = runpy.run_path(str(ROOT / "implementacion/supervisor/development_flow.py"))
        with self.assertRaises(flow["DevelopmentDiagnostic"]) as caught:
            flow["stage_result"](b'{"local_error":"deadline"}', 1)
        self.assertEqual(caught.exception.phase, "local-deadline")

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
            self.assertGreaterEqual(rows[0]["seconds"], 0)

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


    @unittest.skipUnless(__import__("os").name == "posix", "Git fixture requires POSIX")
    def test_oauth_gate_failure_never_dispatches_account(self):
        import shutil
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            profile = root / "provider.json"
            profile.write_text(json.dumps({"port": 8080, "model": "fixture"}))
            calls = []
            def dispatch(argv):
                calls.append(argv)
                print(json.dumps({"answer": "unknown identity", "reads": 0}))
                return 0
            opts = options(root, self_improve=True, profile=root / "oauth", chatgpt_model="fixture-oauth",
                           approve_chatgpt=True, accept_plan_output=True, oauth_attempts=1,
                           approve_test_feedback=False)
            result = MODULE["qualify"](opts, dispatch, None)
            try:
                self.assertFalse(result["passed"])
                self.assertEqual(result["self_improvement"]["status"], "blocked_by_gate")
                self.assertEqual([argv[0] for argv in calls], ["run"])
            finally:
                shutil.rmtree(Path(result["evidence"]).parent)

    @unittest.skipUnless(__import__("os").name == "posix", "Git fixture requires POSIX")
    def test_oauth_self_improvement_reuses_existing_development_route(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            calls = []
            def dispatch(argv):
                calls.append(argv)
                print(json.dumps({"stop_reason": "tests_passed", "validation": {"exit_code": 0},
                                  "published": False}))
                return 0
            opts = options(root, profile=root / "oauth", chatgpt_model="fixture-oauth",
                           oauth_attempts=2, approve_test_feedback=True)
            result = MODULE["self_improvement"](opts, root, dispatch, None)
            self.assertTrue(result["passed"])
            self.assertTrue(result["source_unchanged"])
            self.assertEqual(result["provider"], "chatgpt-oauth")
            self.assertEqual(len(calls), 1)
            self.assertEqual(calls[0][0], "chatgpt-develop")
            self.assertIn("--approve-chatgpt", calls[0])
            self.assertIn("--approve-test-feedback", calls[0])
            self.assertNotIn("--local-profile", calls[0])

    def test_local_correction_is_rejected_before_inference(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            opts = options(root, attempts=2, approve_test_feedback=True)
            with self.assertRaisesRegex(ValueError, "only through chatgpt-develop"):
                MODULE["develop"](opts, lambda argv: self.fail("unexpected dispatch"), None)
            with self.assertRaisesRegex(ValueError, "only through chatgpt-develop"):
                MODULE["develop"](options(root, attempts=1, approve_test_feedback=True),
                                  lambda argv: self.fail("unexpected dispatch"), None)

    def test_local_failed_test_preserved_without_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            opts = options(root)
            opts.source.mkdir()
            calls = []
            def dispatch(argv):
                calls.append(argv)
                print(json.dumps({"mode": "review-only", "approval": "a" * 64,
                                  "proposal": {"edits": [{"operation": "replace", "path": "source.py", "text": "x=3"}]}}))
                return 0
            result = MODULE["develop"](opts, dispatch, None,
                                       validate=lambda *args: {"exit_code": 1, "output": "fixture failure"})
            self.assertFalse(result["passed"])
            self.assertEqual(result["validation"]["exit_code"], 1)
            self.assertEqual(len(calls), 1)

    def test_truncated_local_gate_stops_without_parsing_partial_json(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            calls = []
            def dispatch(argv):
                calls.append(argv)
                print(json.dumps({"local_error": "output_length"}))
                return 1
            rows = MODULE["qualification_steps"](options(root), root, dispatch, "fixture")
            self.assertEqual(rows[0]["reason"], "output_length")
            self.assertFalse(rows[0]["passed"])
            self.assertEqual(len(calls), 1)

    def test_read_gate_requires_raw_json_and_real_delivery(self):
        raw = '{"marker":"gate-fixture","agent":"CLI_OPEN","tools":["read"],"count":1}'
        data = MODULE["decode"](raw)
        evidence = {"reads":1,"result":"marker=gate-fixture",
                    "json_answer":{"format":"json_schema","required_path":"input.txt","verified_delivery":True,
                                   "read_phase_exposed":["read"]}}
        self.assertTrue(MODULE["read_pass"](data, evidence, "gate-fixture", ["read"], "input.txt"))
        for wrong in ({**data,"marker":"guessed"}, {**data,"agent":"fixture-agent"},
                      {**data,"tools":["shell"]}, {**data,"count":False}, {**data,"extra":True},
                      {"name":"read","arguments":{"path":"input.txt"}}):
            self.assertFalse(MODULE["read_pass"](wrong, evidence, "gate-fixture", ["read"], "input.txt"))
        for bad in ({**evidence,"reads":0}, {**evidence,"result":"missing"},
                    {**evidence,"json_answer":None}, {**evidence,"json_answer":{**evidence["json_answer"],"required_path":"other.txt"}}):
            self.assertFalse(MODULE["read_pass"](data, bad, "gate-fixture", ["read"], "input.txt"))
        for answer in ("Here is the JSON: " + raw, raw + " extra", raw + raw):
            with self.assertRaises(ValueError):
                MODULE["decode"](answer)

    def test_qualification_sampling_and_type_only_reports_are_explicit(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            calls = []
            def dispatch(argv):
                calls.append(argv)
                print(json.dumps({"answer":"invalid","reads":0}))
                return 0
            rows = MODULE["qualification_steps"](options(root, local_seed=42), root, dispatch, "fixture")
            self.assertFalse(rows[0]["passed"])
            self.assertEqual(len(calls),1)
            argv = calls[0]
            for flag,value in (("--local-temperature","0"),("--local-seed","42"),("--json-info-report","identity")):
                self.assertEqual(argv[argv.index(flag)+1],value)
            self.assertEqual(rows[0]["sampling_requested"],{"temperature":0,"seed":42})

    def test_diagnostic_collects_semantic_failures_without_qualifying(self):
        import shutil
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            opts = options(root, diagnostic_only=True, self_improve=False)
            calls = []
            def dispatch(argv):
                calls.append(argv)
                print(json.dumps({"answer":"{}", "reads":0}))
                return 0
            result = MODULE["qualify"](opts, dispatch, None)
            try:
                self.assertEqual([row["name"] for row in result["checks"]],
                                 ["identity","optional_capabilities","file_read","project_read"])
                self.assertEqual(len(calls),4)
                self.assertTrue(all(argv[0]=="run" for argv in calls))
                self.assertFalse(result["passed"])
                self.assertFalse(result["checks_passed"])
                self.assertEqual(result["mode"],"diagnostic-only")
                self.assertEqual(result["self_improvement"]["status"],"diagnostic_only")
            finally:
                shutil.rmtree(Path(result["evidence"]).parent)

    def test_diagnostic_cannot_authorize_oauth(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            for flags in ({"self_improve":True}, {"approve_chatgpt":True},
                          {"profile":root / "private-profile"}, {"accept_plan_output":True}):
                opts = options(root, diagnostic_only=True, self_improve=False)
                for key,value in flags.items():
                    setattr(opts,key,value)
                with self.assertRaisesRegex(ValueError,"Diagnostic-only"):
                    MODULE["qualify"](opts, lambda argv: self.fail("unexpected dispatch"), None)

    def test_diagnostic_stops_on_unavailable_supervisor(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            calls = []
            def dispatch(argv):
                calls.append(argv)
                return 1
            rows = MODULE["qualification_steps"](options(root),root,dispatch,"fixture",diagnostic=True)
            self.assertEqual(len(calls),1)
            self.assertEqual(rows[0]["reason"],"supervisor_task_failed")
