"""Offline regressions for the bounded text conversation; no provider access."""
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import sys
from unittest.mock import patch
import tempfile
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(os.name == "posix", "private conversation state requires POSIX")
class ChatTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.module = runpy.run_path(str(ROOT / "implementacion/supervisor/chatgpt_chat.py"))
        self.calls = []

    def opts(self, **changes):
        values = dict(profile=self.root / "profile", model="fixture", prompt="Remember blue.",
                      seconds=30, approve_chatgpt=True, accept_plan_output=True,
                      state=self.root / "conversation", new_session=True, max_requests=2,
                      approve_history=False, source=None, include=[])
        values.update(changes)
        return SimpleNamespace(**values)

    def infer(self, options, prompt):
        self.calls.append((options, prompt))
        return {"answer": "The value is blue.", "requests": 1, "usage": {"input": 20, "output": 5}}

    def resume(self, **changes):
        return self.opts(**dict(new_session=False, max_requests=None, approve_history=True,
                                prompt="What was the value?") | changes)

    def test_stateless_ask_has_no_native_tools_or_state(self):
        result = self.module["ask"](self.opts(), self.infer)
        self.assertEqual(result["answer"], "The value is blue.")
        self.assertFalse(result["native_tools"])
        self.assertFalse(result["native_session"])
        self.assertEqual(len(self.calls), 1)
        self.assertFalse(self.opts().state.exists())

    def test_discovery_ask_requires_observed_report_and_keeps_tools_disabled(self):
        options = self.opts(discover_capabilities=True)
        observed = {"source": "clean-native-sdk-session", "status": "observed",
                    "registered": ["grep", "read"], "registered_count": 2,
                    "native_snapshot": [], "native_snapshot_count": 0,
                    "exposed": [], "callable": [], "discovery_inference_requests": 0}

        def infer(native, prompt):
            self.assertTrue(native.discover_capabilities)
            result = self.infer(native, prompt)
            return {**result, "native_discovery": observed}
        result = self.module["ask"](options, infer)
        self.assertEqual(result["mode"], "text-ask-discovery")
        self.assertEqual(result["native_discovery"], observed)
        self.assertFalse(result["native_tools"])
        self.assertFalse(result["native_session"])
        self.assertEqual(len(self.calls), 1)
        with self.assertRaises(ValueError):
            self.module["ask"](options, self.infer)
        with self.assertRaises(ValueError):
            self.module["ask"](self.opts(discover_capabilities=True, approve_chatgpt=False), infer)
        with self.assertRaises(ValueError):
            self.module["ask"](self.opts(discover_capabilities=True, source=self.root, include=["file"]), infer)
        self.assertEqual(len(self.calls), 2)

    def test_guided_single_request_is_inert_and_compact(self):
        options = self.opts(guided=True)
        def infer(native, prompt):
            self.calls.append((native, prompt))
            self.assertFalse(native.discover_capabilities)
            self.assertIn("selected-files", prompt)
            self.assertNotIn("browser_navigate", prompt)
            return {"answer": '{"kind":"request","capability":"selected-files","reason":"Need code"}', "requests": 1}
        result = self.module["ask"](options, infer)
        self.assertEqual(result["guidance"]["capability"], "selected-files")
        self.assertTrue(result["requires_operator_approval"])
        self.assertFalse(result["action_executed"])
        self.assertFalse(result["native_tools"])
        self.assertEqual(len(self.calls), 1)
        self.assertFalse(self.opts().state.exists())
        for extra in ({"source": self.root, "include": ["a.py"]},
                      {"approve_chatgpt": False}, {"discover_capabilities": True}):
            with self.assertRaises(ValueError):
                self.module["ask"](self.opts(guided=True, **extra), infer)
        self.assertEqual(len(self.calls), 1)

    def test_guidance_answers_or_rejects_untrusted_action_fields(self):
        catalog = {"selected-files": "read-only"}
        parse = self.module["parse_guidance"]
        self.assertEqual(parse('{"kind":"answer","text":"OK"}', catalog)["text"], "OK")
        for answer in ('{"kind":"request","capability":"shell","reason":"run"}',
                       '{"kind":"request","capability":"selected-files","reason":"read","path":"outside"}',
                       '{"kind":"request","capability":"selected-files","reason":"read","approved":true}',
                       '{"kind":"request","capability":"shell","capability":"selected-files","reason":"x"}'):
            with self.assertRaises(ValueError):
                parse(answer, catalog)
        result = self.module["ask"](self.opts(guided=True), self.infer)
        self.assertEqual(result["guidance"], {"kind": "invalid"})
        self.assertFalse(result["action_executed"])
        self.assertEqual(result["requests"], 1)

    def test_guidance_rejects_sensitive_or_path_like_reason_without_echo(self):
        for reason in ("/private/example", "src/main.py", "../outside", "C:\\Users\\fixture",
                       "file:///fixture", "api_key=fixturesecret123", "bad\nreason", "bad\u202ereason"):
            def infer(native, prompt):
                self.calls.append((native, prompt))
                return {"answer": json.dumps({"kind": "request", "capability": "selected-files",
                                             "reason": reason}), "requests": 1}
            result = self.module["ask"](self.opts(guided=True), infer)
            self.assertEqual(result["guidance"], {"kind": "invalid"})
            self.assertNotIn(reason, result["answer"])
            self.assertFalse(result["action_executed"])
            self.assertFalse(result["requires_operator_approval"])
        self.assertEqual(len(self.calls), 8)

    def test_approved_selected_source_only(self):
        source = self.root / "project"
        source.mkdir()
        (source / "example.py").write_text("VALUE = 42\n")
        (source / "other.py").write_text("UNSELECTED\n")
        result = self.module["ask"](self.opts(source=source, include=["example.py"]), self.infer)
        self.assertEqual(result["selected_files"], ["example.py"])
        self.assertIn("VALUE = 42", self.calls[0][1])
        self.assertNotIn("UNSELECTED", self.calls[0][1])

    def test_state_survives_separate_module_load_and_budget_is_durable(self):
        first = self.module["chat"](self.opts(), self.infer)
        self.assertEqual(first["reserved_requests"], 1)
        self.assertEqual(stat.S_IMODE(self.opts().state.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE((self.opts().state / "conversation.json").stat().st_mode), 0o600)
        reopened = runpy.run_path(str(ROOT / "implementacion/supervisor/chatgpt_chat.py"))
        second = reopened["chat"](self.resume(), self.infer)
        self.assertEqual(second["history_pairs_sent"], 1)
        self.assertIn("Remember blue.", self.calls[1][1])
        self.assertIn("The value is blue.", self.calls[1][1])
        self.assertEqual(second["reserved_requests"], 2)
        with self.assertRaisesRegex(ValueError, "budget exhausted"):
            reopened["chat"](self.resume(), self.infer)
        self.assertEqual(len(self.calls), 2)

    def test_history_requires_explicit_approval_and_model_binding(self):
        self.module["chat"](self.opts(), self.infer)
        for options in (self.resume(approve_history=False), self.resume(model="other"),
                        self.resume(profile=self.root / "other-profile"), self.resume(max_requests=12)):
            with self.assertRaises(ValueError):
                self.module["chat"](options, self.infer)
        self.assertEqual(len(self.calls), 1)

    def test_uncertain_request_cannot_be_retried_after_restart(self):
        def uncertain(*args):
            data = json.loads((self.opts().state / "conversation.json").read_text())
            self.assertEqual(data["reserved"], 1)
            self.assertTrue(data["pending"])
            raise OSError("synthetic interrupted inference")
        with self.assertRaises(OSError):
            self.module["chat"](self.opts(), uncertain)
        with self.assertRaisesRegex(ValueError, "uncertain"):
            self.module["chat"](self.resume(), self.infer)
        self.assertEqual(self.calls, [])

    def test_approval_and_secret_checks_precede_state_creation(self):
        for options in (self.opts(approve_chatgpt=False), self.opts(accept_plan_output=False),
                        self.opts(prompt="-----BEGIN PRIVATE KEY-----")):
            with self.assertRaises(ValueError):
                self.module["chat"](options, self.infer)
        self.assertFalse(self.opts().state.exists())
        self.assertEqual(self.calls, [])

    def test_state_rejects_symlinks_and_nonprivate_permissions(self):
        self.module["chat"](self.opts(), self.infer)
        path = self.opts().state / "conversation.json"
        path.chmod(0o644)
        with self.assertRaises(ValueError):
            self.module["chat"](self.resume(), self.infer)
        path.unlink()
        target = self.root / "other.json"
        target.write_text("{}")
        path.symlink_to(target)
        with self.assertRaises(OSError):
            self.module["chat"](self.resume(), self.infer)
        self.assertEqual(len(self.calls), 1)

    def test_history_keeps_complete_recent_pairs_under_serialized_budget(self):
        history = [{"user": "old", "assistant": "x" * 8150},
                   {"user": "latest", "assistant": "blue"}]
        prompt, included = self.module["prompt_for"]("current?", history)
        self.assertEqual(included, 1)
        self.assertNotIn('"old"', prompt)
        self.assertIn("latest", prompt)

    def test_history_selects_relevant_older_turns_without_extra_inference(self):
        with patch.dict(os.environ, {"CLI_OPEN_CHAT_HISTORY_PROFILE": "normal"}):
            self.module["chat"](self.opts(max_requests=18, prompt="Protocol contract"), self.infer)
            for index in range(6):
                self.module["chat"](self.resume(prompt=f"Separate topic {index}."),
                                    lambda *_: {"requests": 1, "answer": "x" * 6000})
            result = self.module["chat"](self.resume(prompt="Explain the protocol contract."), self.infer)
        data = json.loads(self.calls[-1][1].split("\n", 1)[1])
        self.assertTrue(any(pair["user"] == "Protocol contract" for pair in data["history"]))
        self.assertEqual(result["reserved_requests"], 8)
        self.assertEqual(result["history_budget"]["history_bytes"], 32768)
        self.assertGreater(result["history_pairs_sent"], 4)
        self.assertGreater(result["history_pairs_omitted"], 0)
        self.assertEqual(result["history_pairs_evicted"], 0)
        self.assertEqual(result["request_limit"], 18)
        # A lower current disclosure profile does not invalidate the saved reservation budget.
        self.assertEqual(self.module["status"](self.resume())["request_limit"], 18)

    def test_invalid_reply_leaves_pending_reservation(self):
        with self.assertRaises(ValueError):
            self.module["chat"](self.opts(), lambda *_: {"answer": "bad", "requests": True})
        with self.assertRaisesRegex(ValueError, "uncertain"):
            self.module["chat"](self.resume(), self.infer)

    def test_active_owner_rejects_second_invocation(self):
        with self.module["locked_state"](self.opts()):
            with self.assertRaisesRegex(ValueError, "active owner"):
                with self.module["locked_state"](self.resume()):
                    self.fail("second owner admitted")
        self.assertEqual(self.calls, [])

    def test_status_is_read_only_and_does_not_disclose_transcript(self):
        self.module["chat"](self.opts(), self.infer)
        path = self.opts().state / "conversation.json"
        before = path.read_bytes()
        result = self.module["status"](self.resume(approve_chatgpt=False, approve_history=False))
        self.assertTrue(result["can_continue"])
        self.assertEqual(result["remaining_reservations"], 1)
        self.assertEqual(result["inference_requests"], 0)
        self.assertNotIn("blue", json.dumps(result))
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(len(self.calls), 1)

    def test_status_reports_uncertain_without_reopening_budget(self):
        def interrupted(*_):
            raise OSError("synthetic interruption")
        with self.assertRaises(OSError):
            self.module["chat"](self.opts(), interrupted)
        result = self.module["status"](self.resume())
        self.assertTrue(result["pending"])
        self.assertFalse(result["can_continue"])
        self.assertEqual(result["reserved_requests"], 1)
        self.assertEqual(result["inference_requests"], 0)

    def test_existing_state_cannot_be_reinitialized(self):
        self.module["chat"](self.opts(), self.infer)
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.module["chat"](self.opts(max_requests=12), self.infer)
        self.assertEqual(len(self.calls), 1)

    def test_source_secret_and_oversized_snapshot_rejected_before_dispatch(self):
        source = self.root / "project"
        source.mkdir()
        for name, data in (("large.py", "x" * (128 * 1024 + 1)), ("private.py", "-----BEGIN PRIVATE KEY-----")):
            (source / name).write_text(data)
            with self.assertRaises(ValueError):
                self.module["ask"](self.opts(source=source, include=[name]), self.infer)
        self.assertEqual(self.calls, [])

    def test_full_answer_returned_separately_from_bounded_history(self):
        answer = "雪" * (256 * 1024 // 3)
        def infer(*_):
            return {"answer": answer, "requests": 1}
        result = self.module["chat"](self.opts(), infer)
        self.assertEqual(result["answer"], answer)
        pair, disposition = self.module["history_pair"]("question", answer)
        self.assertEqual(disposition, "truncated")
        self.assertLessEqual(len(self.module["encode"]([pair]).encode()), 8192)

    def test_verified_zero_dispatch_releases_reservation(self):
        error = self.module["CHAT"]["NativeOperationError"]
        def refused(*_):
            raise error("Another ChatGPT operation is using this profile.", dispatches=0)
        with self.assertRaisesRegex(ValueError, "reservation released"):
            self.module["chat"](self.opts(), refused)
        result = self.module["status"](self.resume())
        self.assertEqual(result["reserved_requests"], 0)
        self.assertTrue(result["can_continue"])
        self.module["chat"](self.resume(), self.infer)

    def test_unknown_native_error_stays_pending_and_acknowledgment_never_refunds(self):
        error = self.module["CHAT"]["NativeOperationError"]
        def refused(*_):
            raise error("Another ChatGPT operation is using this profile.")
        with self.assertRaises(ValueError):
            self.module["chat"](self.opts(), refused)
        with self.assertRaises(ValueError):
            self.module["resolve_pending"](self.resume(confirm_consumed=False))
        result = self.module["resolve_pending"](self.resume(confirm_consumed=True))
        self.assertEqual(result["reserved_requests"], 1)
        self.assertEqual(result["inference_requests"], 0)
        self.assertTrue(result["can_continue"])
        self.assertEqual(self.module["chat"](self.resume(), self.infer)["reserved_requests"], 2)

    def test_return_verified_response_but_withhold_potential_secret_from_history(self):
        answer = "A PEM header is -----BEGIN PRIVATE KEY-----."
        result = self.module["chat"](self.opts(), lambda *_: {"requests": 1, "answer": answer})
        self.assertEqual(result["answer"], answer)
        self.assertEqual(result["history_content"], "withheld")
        self.assertTrue(result["history_persisted"])
        path = self.opts().state / "conversation.json"
        self.assertNotIn("PRIVATE KEY", path.read_text())
        self.module["chat"](self.resume(), self.infer)
        self.assertNotIn("PRIVATE KEY", self.calls[-1][1])

    def test_final_save_failure_delivers_answer_and_requires_state_check(self):
        globals_ = self.module["chat"].__globals__
        real_save = globals_["save_state"]
        def save(fd, data):
            if data["history"]:
                raise OSError("synthetic full disk")
            real_save(fd, data)
        with patch.dict(globals_, {"save_state": save}):
            result = self.module["chat"](self.opts(), self.infer)
        self.assertEqual(result["answer"], "The value is blue.")
        self.assertFalse(result["history_persisted"])
        self.assertTrue(result["state_check_required"])
        self.assertTrue(self.module["status"](self.resume())["pending"])

    def test_multibyte_history_is_retained_and_long_pair_truncated(self):
        answer = "雪" * 2700
        result = self.module["chat"](self.opts(prompt="question " + "é" * 1500),
                                     lambda *_: {"requests": 1, "answer": answer})
        self.assertEqual(result["answer"], answer)
        self.assertEqual(result["history_content"], "truncated")
        next_result = self.module["chat"](self.resume(), self.infer)
        self.assertEqual(next_result["history_pairs_sent"], 1)
        self.assertIn("雪", self.calls[-1][1])

    def test_legacy_oversize_history_refused_before_reservation(self):
        with self.assertRaisesRegex(ValueError, "Previous context does not fit"):
            self.module["prompt_for"]("current?", [{"user": "x", "assistant": "a" * 8192}])

    def test_corrupt_state_rejected(self):
        self.module["chat"](self.opts(), self.infer)
        path = self.opts().state / "conversation.json"
        data = json.loads(path.read_text())
        data["reserved"] = 99
        path.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            self.module["chat"](self.resume(), self.infer)
        self.assertEqual(len(self.calls), 1)

    def test_failed_reservation_does_not_dispatch(self):
        globals_ = self.module["chat"].__globals__
        real_save = globals_["save_state"]
        def save(fd, data):
            if data["pending"]:
                raise OSError("synthetic full disk")
            real_save(fd, data)
        with patch.dict(globals_, {"save_state": save}):
            with self.assertRaises(OSError):
                self.module["chat"](self.opts(), self.infer)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.module["status"](self.resume())["reserved_requests"], 0)

    def test_withheld_answer_and_heavily_escaped_question_fit_history(self):
        question = "\\" * 4096
        answer = "-----BEGIN PRIVATE KEY-----"
        pair, content = self.module["history_pair"](question, answer)
        self.assertEqual(content, "withheld")
        self.assertEqual(pair["assistant"], "[withheld from history]")
        self.assertLessEqual(len(self.module["encode"]([pair]).encode("utf-8")), 8192)
        _, included = self.module["prompt_for"]("next", [pair])
        self.assertEqual(included, 1)

    def test_cli_status_and_real_process_lock_without_inference(self):
        self.module["chat"](self.opts(), self.infer)
        options = self.resume()
        command = [sys.executable, "-I", "-B", str(ROOT / "implementacion/supervisor"),
                   "chatgpt-chat-status", "--profile", str(options.profile),
                   "--state", str(options.state), "--model", options.model]
        result = subprocess.run(command, capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["reserved_requests"], 1)
        with self.module["locked_state"](options):
            result = subprocess.run(command, capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 1)
            self.assertIn("active owner", result.stderr)
        self.assertEqual(len(self.calls), 1)

    def test_cli_stdin_limits_before_creating_state(self):
        options = self.opts()
        result = subprocess.run([sys.executable, "-I", "-B", str(ROOT / "implementacion/supervisor"),
                                 "chatgpt-chat", "--profile", str(options.profile), "--state", str(options.state),
                                 "--model", options.model, "--new-session", "--max-requests", "2",
                                 "--prompt-stdin", "--approve-chatgpt", "--accept-plan-output"],
                                input="x" * 4097, capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 1)
        self.assertIn("no request sent", result.stderr)
        self.assertFalse(options.state.exists())

    def test_orphan_cleanup_only_removes_owned_private_staging_file(self):
        self.module["chat"](self.opts(), self.infer)
        directory = self.opts().state
        orphan = directory / (".conversation-" + "a" * 32)
        orphan.write_text("old synthetic state")
        orphan.chmod(0o600)
        target = self.root / "keep.txt"
        target.write_text("keep")
        link = directory / (".conversation-" + "b" * 32)
        link.symlink_to(target)
        self.module["chat"](self.resume(), self.infer)
        self.assertFalse(orphan.exists())
        self.assertTrue(link.is_symlink())
        self.assertEqual(target.read_text(), "keep")

    def test_additional_outbound_heuristics(self):
        for value in ("password=synthetic-secret-value", "https://fixture:synthetic@example.invalid",
                      "eyJ" + "a" * 9 + "." + "b" * 9 + "." + "c" * 9):
            with self.assertRaises(ValueError):
                self.module["ask"](self.opts(prompt=value), self.infer)
        self.assertEqual(self.calls, [])

    def test_history_free_turn_omits_previous_text_without_refund(self):
        self.module["chat"](self.opts(), self.infer)
        result = self.module["chat"](self.resume(approve_history=False, without_history=True), self.infer)
        self.assertEqual(result["history_pairs_sent"], 0)
        self.assertEqual(result["history_pairs_omitted"], 1)
        self.assertNotIn("Remember blue.", self.calls[-1][1])
        self.assertEqual(result["reserved_requests"], 2)
        self.assertEqual(result["history_pairs_saved"], 2)

    def test_conflicting_history_flags_reject_before_state_creation(self):
        with self.assertRaises(ValueError):
            self.module["chat"](self.opts(approve_history=True, without_history=True), self.infer)
        self.assertFalse(self.opts().state.exists())
        self.assertEqual(self.calls, [])

    def test_revoke_preserves_pending_reservation(self):
        self.module["chat"](self.opts(), self.infer)
        with self.assertRaises(OSError):
            self.module["chat"](self.resume(), lambda *_: (_ for _ in ()).throw(OSError("fixture")))
        result = self.module["revoke"](self.resume(confirm_revoke=True))
        self.assertTrue(result["pending"])
        self.assertEqual(result["reserved_requests"], 2)
        self.assertEqual(self.module["status"](self.resume())["history_pairs_saved"], 0)
        self.assertEqual(len(self.calls), 1)
        with self.assertRaises(ValueError):
            self.module["chat"](self.resume(approve_history=False, without_history=True), self.infer)
