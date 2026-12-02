"""Deterministic interactive projection, stream and ledger contracts."""
import io
import json
import os
from pathlib import Path
import runpy
import tempfile
import threading
import unittest

ROOT = Path(__file__).resolve().parents[1]
POLICY = runpy.run_path(str(ROOT / "implementacion/gateway/interactive_policy.py"))
GATEWAY = runpy.run_path(str(ROOT / "implementacion/gateway/__main__.py"))


def request(messages=None, **extra):
    return {"model": "fixture", "stream": True, "max_tokens": 512,
            "messages": messages or [{"role": "user", "content": "hello"}], **extra}


def frames(*chunks):
    return b"".join(b"data: " + json.dumps(chunk).encode() + b"\n\n" for chunk in chunks) + b"data: [DONE]\n\n"


def chunk(delta, finish=None, **extra):
    return {"id": "fixture-1", "model": "fixture",
            "choices": [{"index": 0, "delta": delta, "finish_reason": finish}], **extra}


class Response(io.BytesIO):
    status = 200
    def getheader(self, name, default=None):
        return "text/event-stream"


class InteractiveProjection(unittest.TestCase):
    def test_text_projection_drops_tools_and_preserves_latest_pairs(self):
        messages = [{"role": "system", "content": "Native instructions"}]
        for n in range(10):
            messages.extend([{"role": "user", "content": "q" + str(n)},
                             {"role": "assistant", "content": "a" + str(n)}])
        messages.append({"role": "user", "content": "latest"})
        out = POLICY["project"](request(messages, tools=[{"type": "function", "function": {"name": "read"}}],
                                         tool_choice="auto", reasoning_effort="high"), "fixture", 512)
        self.assertNotIn("tools", out)
        self.assertNotIn("reasoning_effort", out)
        self.assertEqual(out["messages"][0], messages[0])
        self.assertEqual(out["messages"][-1], messages[-1])
        self.assertIn("omitted", out["messages"][1]["content"])
        self.assertNotIn({"role": "user", "content": "q0"}, out["messages"])
        self.assertEqual(out["max_tokens"], 512)
        self.assertEqual(POLICY["project"](request([{"role":"user","content":"Explain database normalization in detail."}]), "fixture",512)["max_tokens"],512)
        self.assertEqual(out["stream_options"], {"include_usage": True})
        self.assertIs(out["store"], False)
        self.assertEqual(POLICY["project"](request([{"role":"user", "content":"x"*200}]), "fixture", 512)["max_tokens"], 512)

    def test_scope_and_model_denied(self):
        for body in (request(model="other"), request(stream=False), request(store=True),
                     request([{"role":"tool","content":"result"}]),
                     request([{"role":"assistant","content":"x","tool_calls":[{}]}])):
            with self.subTest(body=body), self.assertRaises(ValueError):
                POLICY["project"](body, "fixture", 512)

    def test_memory_is_selective_untrusted_and_not_written_into_history(self):
        body = POLICY["project"](request([{"role": "user", "content": "  database  "}]), "fixture", 512)
        envelope = {"authority": "none", "source": "project-memory",
                    "entries": [{"id": "1234567890abcdef", "text": "database choice: SQLite"},
                                {"id": "abcdef1234567890", "text": "database choice: SQLite"}]}
        out = POLICY["with_memory"](body, lambda query: envelope)
        self.assertEqual(body["messages"][-1]["content"], "  database  ")
        self.assertEqual(out["messages"][:-1], body["messages"][:-1])
        self.assertIn("authority=none", out["messages"][-1]["content"])
        self.assertEqual(out["messages"][-1]["content"].count("database choice: SQLite"), 1)
        self.assertTrue(out["messages"][-1]["content"].endswith("  database  "))
        self.assertEqual(POLICY["with_memory"](body, lambda query: None), body)
        self.assertEqual(POLICY["with_memory"](body, lambda query: {**envelope, "authority": "system"}), body)

    def test_history_keeps_relevant_old_pair_and_latest_turn(self):
        messages = []
        for n in range(12):
            question = "database engine" if n == 0 else "unrelated item " + str(n)
            messages.extend([{"role": "user", "content": question},
                             {"role": "assistant", "content": "answer " + str(n)}])
        messages.append({"role": "user", "content": "database engine?"})
        out = POLICY["project"](request(messages), "fixture", 512)
        self.assertIn(messages[0], out["messages"])
        self.assertIn(messages[1], out["messages"])
        self.assertEqual(out["messages"][-1], messages[-1])
        self.assertLessEqual(len(out["messages"]), 18)

    def test_history_byte_bound(self):
        messages = []
        for n in range(8):
            messages.extend([{"role": "user", "content": "q"*3000},
                             {"role": "assistant", "content": "a"*3000}])
        messages.append({"role": "user", "content": "latest"})
        selected = POLICY["select_history"](messages)
        self.assertEqual(selected[-1], messages[-1])
        self.assertLessEqual(sum(len(m["content"].encode()) for m in selected), POLICY["HISTORY_BYTES"])
        self.assertEqual(len(selected) % 2, 1)

    def test_project_memory_consent(self):
        from types import SimpleNamespace
        prefs = runpy.run_path(str(ROOT / "implementacion/supervisor/native_memory_preference.py"))
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            project = root / "project"
            other = root / "other"
            project.mkdir()
            other.mkdir()
            store = root / "private"
            resolve = prefs["resolve"]
            self.assertFalse(resolve(project, store, SimpleNamespace()))
            self.assertTrue(resolve(project, store, SimpleNamespace(native_memory=True)))
            self.assertFalse(resolve(project, store, SimpleNamespace()))
            self.assertTrue(resolve(project, store, SimpleNamespace(native_memory_persist=True)))
            self.assertTrue(resolve(project, store, SimpleNamespace()))
            self.assertFalse(resolve(other, store, SimpleNamespace()))
            self.assertFalse(resolve(project, store, SimpleNamespace(no_native_memory=True)))
            self.assertFalse(resolve(project, store, SimpleNamespace()))

    def test_explicit_memory_write_only_user_statement(self):
        for text, expected in (("Recuerda: database SQLite", "database SQLite"),
                               ("Remember: deployment ZAFIRO", "deployment ZAFIRO"),
                               ("tell me about database", None),
                               ("Recuerda: password example", None),
                               ("Remember: api key example", None),
                               ("Remember: first\nsecond", None)):
            self.assertEqual(POLICY["explicit_memory_statement"](request([{"role":"user","content":text}])), expected)
        self.assertIsNone(POLICY["explicit_memory_statement"](request([{"role":"assistant","content":"Remember: example"}])))

    def test_memory_write_bridge_and_dedup(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            project = root / "project"
            project.mkdir()
            env = {"CLI_OPEN_INTERACTIVE_MEMORY_PROJECT":str(project),
                   "CLI_OPEN_INTERACTIVE_MEMORY_STORE":str(root / "private")}
            with patch.dict(os.environ, env, clear=True):
                self.assertIsNone(POLICY["memory_writer"]())
                os.environ["CLI_OPEN_INTERACTIVE_MEMORY_WRITE"] = "1"
                writer = POLICY["memory_writer"]()
                self.assertFalse(writer(None))
                self.assertTrue(writer("database SQLite"))
                self.assertTrue(writer("database SQLite"))
                envelope = POLICY["memory_reader"]()("database")
                self.assertEqual(len(envelope["entries"]), 1)
                self.assertEqual(envelope["entries"][0]["text"], "database SQLite")

    def test_reasoning_is_opt_in_and_does_not_change_output_budget(self):
        for question, level in (("Define SQL", "low"), ("Audita la arquitectura", "high"),
                                ("How do indexes work?", "medium")):
            body = POLICY["project"](request([{"role":"user","content":question}], reasoning_effort="high"), "fixture", 512)
            self.assertEqual(POLICY["select_depth"](question), level)
            self.assertNotIn("reasoning_effort", body)
            self.assertEqual(POLICY["with_reasoning"](body, "off", frozenset()), body)
            guided = POLICY["with_reasoning"](body, "auto", frozenset())
            self.assertNotIn("reasoning_effort", guided)
            self.assertEqual(guided["messages"][-1], body["messages"][-1])
            self.assertEqual(guided["max_tokens"], body["max_tokens"])
            approved = POLICY["with_reasoning"](body, "auto", frozenset({level}))
            self.assertEqual(approved["reasoning_effort"], level)
            self.assertEqual(approved["max_tokens"], body["max_tokens"])

    def test_llama_thinking_is_only_trusted_projection(self):
        for text, expected in (("Define SQL", False), ("Audita la arquitectura", True)):
            body = POLICY["project"](request([{"role":"user","content":text}]), "fixture", 512)
            self.assertIsNone(POLICY["llama_thinking_value"](body, "default", "auto"))
            self.assertIs(POLICY["llama_thinking_value"](body, "auto", "auto"), expected)
            wire = json.loads(GATEWAY["serialize_request"]("fixture", body, stream=True, llama_thinking=expected))
            self.assertEqual(wire["chat_template_kwargs"], {"enable_thinking":expected})
            self.assertEqual(wire["max_tokens"], 512)
            self.assertNotIn("chat_template_kwargs", json.loads(GATEWAY["serialize_request"]("fixture",body,stream=True)))
            with self.assertRaises(ValueError):
                GATEWAY["parse_request"](json.dumps(wire).encode())

    def test_canonical_duplicate_hash(self):
        self.assertEqual(POLICY["request_key"](b'{"a":1,"b":2}'),
                         POLICY["request_key"](b'{"b":2,"a":1}'))


class InteractiveStream(unittest.TestCase):
    def relay(self, data):
        output = bytearray()
        status, usage = GATEWAY["relay_stream"](Response(data), "fixture", output.extend,
            threading.Event(), require_done=True, text_guard=POLICY["StreamGuard"]("fixture", 10))
        return status, usage, bytes(output)

    def test_complete_stream_and_usage(self):
        data = frames(chunk({"role":"assistant","content":"hello"}),
                      chunk({}, "stop"), {"id":"fixture-1","model":"fixture","choices":[],
                      "usage":{"prompt_tokens":3,"completion_tokens":2,"total_tokens":5}})
        self.assertEqual(self.relay(data), ("complete", (3,2), data))

    def test_length_is_valid_usage_but_marked_truncated(self):
        guard = POLICY["StreamGuard"]("fixture", 10)
        guard.observe(chunk({"content":"partial"}))
        guard.observe(chunk({}, "length", usage={"prompt_tokens":3,"completion_tokens":10}))
        self.assertEqual(guard.finish(),(3,10))
        self.assertEqual(guard.finish_reason,"length")

    def test_missing_usage_tool_delta_overbudget_and_frame_rejected(self):
        bad = [
            frames(chunk({"content":"partial"})),
            frames(chunk({"content":"partial"}), chunk({}, "stop")),
            frames(chunk({"tool_calls":[{}]})),
            frames(chunk({"content":"x"}), chunk({}, "stop", usage={"prompt_tokens":1,"completion_tokens":11})),
            frames(chunk({"content":"x"}), chunk({}, "stop", usage={"prompt_tokens":1,"completion_tokens":2})).replace(b"\n\ndata:", b"\ndata:", 1),
            frames(chunk({"content":"x"}), chunk({}, "stop", usage={"prompt_tokens":1,"completion_tokens":2}))[:-1],
        ]
        for data in bad:
            with self.subTest(data=data), self.assertRaises(ValueError):
                self.relay(data)


@unittest.skipUnless(os.name == "posix", "private ledger uses POSIX locks")
class InteractiveLedger(unittest.TestCase):
    def test_reservation_duplicate_and_uncertain_fail_closed(self):
        ledger = runpy.run_path(str(ROOT / "implementacion/gateway/task_ledger.py"))["Ledger"]
        def denied(field):
            raise ValueError(field)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "task.sqlite"
            with ledger.open(path, "fixture", (3, 65536, 1024, "fixture|interactive", 8080), 30,
                             create=True, owner=("ses_fixture","wrk_fixture"), credential=b"synthetic") as state:
                one = state.reserve(100, 10, request_key="a"*64, denied=denied)
                with self.assertRaisesRegex(ValueError, "unresolved_operation"):
                    state.reserve(100, 10, request_key="b"*64, denied=denied)
                with self.assertRaises(ValueError):
                    state.finish(one, "complete", (3,11), finish_reason="stop")
                with state.connection() as db:
                    self.assertEqual(state.reserved(db), (1,100,10))
                state.finish(one, "complete", (3,2), finish_reason="length")
                with state.connection() as db:
                    self.assertEqual(state.reserved(db), (1,100,2))
                    self.assertEqual(db.execute("SELECT finish_reason FROM interactive_completion").fetchone(),("length",))
                with self.assertRaisesRegex(ValueError, "duplicate_request"):
                    state.reserve(100, 10, request_key="a"*64, denied=denied)
                two = state.reserve(100, 10, request_key="b"*64, denied=denied)
                state.finish(two, "failed", (None,None))
                with self.assertRaisesRegex(ValueError, "unresolved_operation"):
                    state.reserve(100, 10, request_key="c"*64, denied=denied)
                with state.connection() as db:
                    self.assertEqual(state.reserved(db), (2,200,12))
            with self.assertRaises(ValueError):
                with ledger.open(path, "fixture", (3,65536,1024,"fixture|interactive",8080),30,
                                 owner=("ses_fixture","wrk_fixture"), credential=b"rotated"):
                    pass


if __name__ == "__main__":
    unittest.main()
