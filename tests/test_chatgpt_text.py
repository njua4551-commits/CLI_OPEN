"""Offline tests for ChatGPT proposal preparation and refusal."""
import json
from pathlib import Path
import runpy
import sqlite3
import tempfile
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ChatGPTTextTests(unittest.TestCase):
    def setUp(self):
        self.module = runpy.run_path(str(ROOT / "implementacion/supervisor/chatgpt_text.py"))

    def test_probe_requires_explicit_approvals_and_disjoint_state(self):
        options = SimpleNamespace(model="fixture", profile=Path("/tmp/probe-account"),
                                  state=Path("/tmp/probe-evidence"), approve_chatgpt=True,
                                  accept_plan_output=True, approve_native_probe=False)
        with self.assertRaises(ValueError):
            self.module["probe_preflight"](options)
        options.approve_native_probe = True
        self.assertEqual(self.module["probe_preflight"](options), options.state)
        options.state = options.profile / "state"
        with self.assertRaises(ValueError):
            self.module["probe_preflight"](options)

    @unittest.skipUnless(hasattr(__import__("os"), "O_NOFOLLOW"), "POSIX private owner record")
    def test_probe_cleanup_checks_only_generated_resource_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            db = root / "native.sqlite"
            own = {"sessionID": "ses_" + "a" * 32, "workspaceID": "wrk_" + "b" * 32}
            with sqlite3.connect(db) as connection:
                connection.execute("CREATE TABLE session_v2 (id TEXT PRIMARY KEY)")
                connection.execute("CREATE TABLE workspace (id TEXT PRIMARY KEY)")
                connection.execute("INSERT INTO session_v2 VALUES (?)", ("ses_" + "c" * 32,))
                connection.execute("INSERT INTO workspace VALUES (?)", ("wrk_" + "d" * 32,))
            check = self.module["verify_probe_cleanup"]
            self.assertEqual(check(db, root), "unverified")
            owner = root / "probe-owner.json"
            owner.write_text(json.dumps(own))
            owner.chmod(0o600)
            self.assertEqual(check(db, root), "verified-absent")
            with sqlite3.connect(db) as connection:
                connection.execute("INSERT INTO session_v2 VALUES (?)", (own["sessionID"],))
            self.assertEqual(check(db, root), "remaining")
            with sqlite3.connect(db) as connection:
                self.assertEqual(connection.execute("SELECT count(*) FROM session_v2").fetchone()[0], 2)
            owner.chmod(0o644)
            self.assertEqual(check(db, root), "unverified")

    def test_probe_report_requires_two_verified_rounds_and_one_read(self):
        round = {"status":200,"validation":"complete","replay":"complete","receivedBytes":100,"replayedBytes":100}
        report = {"mode":"native-oauth-read-probe","account_backed":True,"native_session":True,
                  "synthetic_only":True,"marker_verified":True,"strict_output_token_cap":False,
                  "cleanup":"complete","requests":2,"tool_calls":1,"native_reads":1,
                  "native_snapshot":["read"],"exposed":[["read"],[]],"rounds":[round,round],
                  "usage":{"input":20,"output":10}}
        self.assertEqual(self.module["validate_probe"](report),report)
        for changed in ({"requests":1},{"account_backed":False},{"tool_calls":2},{"cleanup":"pending"},
                        {"native_snapshot":["read","shell"]},{"rounds":[round,{**round,"replay":"failed"}]}):
            with self.assertRaises(ValueError):
                self.module["validate_probe"]({**report,**changed})

    def test_only_selected_content(self):
        result = self.module["prompt_for"]("Preserve the constant.", {"a.py": b"MAX_FILE = 10\n"})
        self.assertIn("MAX_FILE = 10", result)
        self.assertIn("a.py", result)
        self.assertIn("untrusted data", result)

    def test_prompt_and_source_limits(self):
        for prompt, files in (("x" * 4097, {"a": b"x"}),
                              ("change", {"a": b"x" * (128 * 1024 + 1)}),
                              ("change", {"a": b"-----BEGIN PRIVATE KEY-----"})):
            with self.assertRaises(ValueError):
                self.module["prompt_for"](prompt, files)

    def test_partial_edits_allow_source_larger_than_answer_budget(self):
        budget = self.module["BUDGETS"]["selected"](SimpleNamespace(answer_bytes=8192))
        self.assertIn('"operation":"patch"', self.module["prompt_for"](
            "change", {"a.py": b"\\ " * 5000}, budget=budget))
        self.assertIn("雪", self.module["prompt_for"]("change", {"a.py": ("雪" * 6000).encode()}))

    def test_encoded_request_budget_checked_before_inference(self):
        budget = self.module["BUDGETS"]["selected"](SimpleNamespace(request_bytes=8192))
        with self.assertRaisesRegex(ValueError, "serialized text request budget"):
            self.module["prompt_for"]("change", {"a.py": b"\\ " * 2000}, budget=budget)

    def test_native_dispatch_count_is_strict_and_legacy_unknown(self):
        message = "Another ChatGPT operation is using this profile."
        for count, expected in ((0, 0), (1, 1), (True, None), (2, None), ("0", None)):
            error = self.module["native_failure"](json.dumps({"error": message, "dispatches": count}).encode())
            self.assertEqual(error.dispatches, expected)
        error = self.module["native_failure"](json.dumps({"error": message}).encode())
        self.assertIsNone(error.dispatches)

    def test_oauth_identity_distinguishes_actual_text_scope(self):
        options = SimpleNamespace(model="fixture", seconds=240)
        budget = self.module["BUDGETS"]["selected"]()
        pins = {"sdk_revision": "abcdef123456"}
        prompt = self.module["identity_prompt"](options, "Nine questions", budget, pins)
        for value in ("Agent ID: CLI_OPEN", "Provider: chatgpt-oauth", "Profile: oauth-text",
                      "Tools exposed by the supervisor: none", "no direct file access",
                      "1 request", "240s deadline", "no hard output token cap", "Native registry size: unknown",
                      "not observed in this text profile", "Current callable tools: 0",
                      "Gateway mediates other profiles, not this route", "provider runs inference",
                      "stateless bridge; supplied context/history only", "OAuth plan use",
                      "Optional capability IDs in OTHER approved profiles", "skill: selected doc in local Responses",
                      "run_read_batch: local Responses Code Mode", "MCP: fixed synthetic probe only",
                      "OAuth proposal/correction (local validation and review)",
                      "Not implemented: model-controlled capability activation"):
            self.assertIn(value, prompt)
        self.assertNotIn("65 tools", prompt)
        self.assertEqual(prompt.count("[CLI_OPEN supervisor context]"), 1)
        self.assertTrue(prompt.endswith("Nine questions"))
        line = next(line for line in prompt.splitlines()
                    if line.startswith("Optional capability IDs in OTHER approved profiles: "))
        self.assertEqual(json.loads(line.split(": ", 1)[1]),
                         ["glob", "grep", "skill", "run_read_batch", "subagent"])

    def test_full_discovery_adds_profile_requirements_only_on_request(self):
        budget = self.module["BUDGETS"]["selected"]()
        pins = {"sdk_revision": "abcdef123456"}
        options = SimpleNamespace(model="fixture", seconds=240)
        plain = self.module["identity_prompt"](options, "Question", budget, pins)
        options.discover_capabilities = True
        scoped = self.module["identity_prompt"](options, "Question", budget, pins)
        self.assertNotIn("Supervisor profile requirements", plain)
        self.assertIn("Supervisor profile requirements", scoped)
        self.assertIn("--include", scoped)
        self.assertIn("bounded native Code Mode", scoped)
        self.assertIn("supervisor via native child sessions", scoped)
        self.assertEqual(scoped.count("[CLI_OPEN supervisor context]"), 1)

    def test_oauth_identity_is_bounded_with_long_model_and_maximum_request_budget(self):
        budget = self.module["BUDGETS"]["selected"](SimpleNamespace(request_bytes=1048576))
        options = SimpleNamespace(model="m" * 96, seconds=300)
        prompt = self.module["identity_prompt"](options, "Question", budget, {"sdk_revision": "abcdef123456"})
        block = prompt.split("\n[end CLI_OPEN supervisor context]", 1)[0]
        self.assertLessEqual(len(block.encode()), 1600)
        self.assertIn("1048576 request bytes", block)
        self.assertIn("300s deadline; no hard output token cap", block)

    def test_oauth_identity_counts_against_existing_wire_budget(self):
        budget = self.module["BUDGETS"]["selected"](SimpleNamespace(request_bytes=4096))
        with self.assertRaises(ValueError):
            self.module["identity_prompt"](SimpleNamespace(model="fixture", seconds=90), "x" * 1800,
                                           budget, {"sdk_revision": "abcdef123456"})

    def test_native_discovery_does_not_grant_tools(self):
        report = {"source": "clean-native-sdk-session", "status": "observed",
                  "registered": ["read"], "registered_count": 1,
                  "native_snapshot": ["read"], "native_snapshot_count": 1,
                  "exposed": [], "callable": [], "discovery_inference_requests": 0}
        self.assertEqual(self.module["validate_discovery"](report), report)
        for changed in ({"callable": ["read"]}, {"registered_count": 65},
                        {"registered": ["read", "read"]}, {"registered": ["private/path"]},
                        {"discovery_inference_requests": 1}, {"status": "unavailable"}):
            with self.assertRaises(ValueError):
                self.module["validate_discovery"]({**report, **changed})

    def test_requires_both_approvals_before_access(self):
        for approval, output in ((False, False), (True, False), (False, True)):
            options = SimpleNamespace(approve_chatgpt=approval, accept_plan_output=output)
            with self.assertRaises(ValueError):
                self.module["propose"](options, None)


if __name__ == "__main__":
    unittest.main()

    def test_native_success_requires_complete_byte_identical_replay(self):
        verified = self.module["verified_transport"]
        transport = {"completionSeen": True, "validation": "complete", "replay": "complete",
                     "receivedBytes": 128, "replayedBytes": 128}
        self.assertTrue(verified({"requests": 1, "transport": transport}))
        for key, value in (("completionSeen", False), ("replay", "failed"), ("replayedBytes", 127)):
            self.assertFalse(verified({"requests": 1, "transport": {**transport, key: value}}))
        self.assertFalse(verified({"requests": True, "transport": transport}))
