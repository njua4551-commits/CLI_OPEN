"""Offline regressions for the bounded text conversation; no provider access."""
import json
import os
from pathlib import Path
import runpy
import stat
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
        with self.assertRaises(FileExistsError):
            self.module["chat"](self.opts(max_requests=12), self.infer)
        self.assertEqual(len(self.calls), 1)

    def test_source_secret_and_oversized_snapshot_rejected_before_dispatch(self):
        source = self.root / "project"
        source.mkdir()
        for name, data in (("large.py", "x" * 4097), ("private.py", "-----BEGIN PRIVATE KEY-----")):
            (source / name).write_text(data)
            with self.assertRaises(ValueError):
                self.module["ask"](self.opts(source=source, include=[name]), self.infer)
        self.assertEqual(self.calls, [])
