"""Validate the Responses summary subset before relaying upstream events."""
from contextlib import closing, contextmanager
import hashlib
import http.client
import io
import json
from pathlib import Path
import runpy
import sqlite3
import tempfile
import threading
import unittest
from unittest.mock import patch

GATEWAY = Path(__file__).resolve().parents[1] / "implementacion/gateway"
RESPONSES = runpy.run_path(str(GATEWAY / "responses.py"))


class Stream(io.BytesIO):
    status = 200
    content_type = "text/event-stream"

    def getheader(self, _name, _default=None):
        return self.content_type


def encode(event):
    return b"data: " + json.dumps(event).encode() + b"\n\n"


def summary(kind, value):
    return dict(type="response.reasoning_summary_" + kind, item_id="rs_fixture",
                output_index=0, summary_index=0, sequence_number=1, **value)


class ResponsesTest(unittest.TestCase):
    def test_output_length_requires_established_response_identity(self):
        identity = dict(id="fixture", model="fixture")
        created = encode(dict(type="response.created", response=identity))
        incomplete = {**identity, "status": "incomplete",
                      "incomplete_details": {"reason": "max_output_tokens"}}
        for end, error in ((incomplete, RESPONSES["OutputLength"]),
                           ({**incomplete, "id": "wrong"}, ValueError),
                           ({**incomplete, "incomplete_details": {"reason": "content_filter"}}, ValueError)):
            output = []
            with self.assertRaises(error) as raised:
                RESPONSES["relay"](Stream(created + encode(dict(type="response.incomplete", response=end))),
                                   "fixture", output.append, threading.Event(), 8192, None)
            self.assertIs(type(raised.exception), error)
            self.assertEqual(output, [created])

    def test_gateway_reserves_only_the_pending_journal_payload(self):
        ledger = runpy.run_path(str(GATEWAY / "task_ledger.py"))["Ledger"]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "task.sqlite"
            with ledger.open(path, "fixture", (3, 4096, 512, "fixture|responses", 12345), 30,
                             create=True) as task, closing(sqlite3.connect(path)) as db:
                db.execute("CREATE TABLE native_tool_round (id INTEGER, status TEXT, request_hash TEXT)")
                body = b'{"input":[]}'
                digest = hashlib.sha256(body).hexdigest()
                self.assertIsNone(task.reserve(len(body), 8, responses_body=body))
                db.execute("INSERT INTO native_tool_round VALUES (1, 'pending', ?)", (digest,))
                db.commit()
                self.assertIsNone(task.reserve(len(body), 8, responses_body=body.replace(b"[", b"{")))
                self.assertEqual(task.reserve(len(body), 8, responses_body=body), 1)
                self.assertIsNone(task.reserve(len(body), 8, responses_body=body))
                self.assertEqual(db.execute("SELECT id, status FROM operation").fetchall(), [(1, "reserved")])

    def test_media_type_is_case_insensitive_and_model_remains_exact(self):
        identity = dict(id="fixture", model="fixture")
        data = encode(dict(type="response.created", response=identity))
        data += encode(dict(type="response.completed", response={**identity, "status": "completed"}))
        for media_type, model, error in (
            ("TEXT/Event-Stream; charset=utf-8", "fixture", None),
            ("text/plain", "fixture", "upstream rejected Responses stream"),
            ("text/event-stream", "fixture-2026-01-01", "invalid Responses identity"),
        ):
            with self.subTest(media_type=media_type, model=model):
                stream = Stream(data)
                stream.content_type = media_type
                output = []
                args = (stream, model, output.append, threading.Event(), 8192, None)
                if error:
                    with self.assertRaisesRegex(ValueError, error):
                        RESPONSES["relay"](*args)
                    self.assertEqual(output, [])
                else:
                    self.assertEqual(RESPONSES["relay"](*args), ("complete", (None, None)))
                    self.assertEqual(b"".join(output), data)

    def test_disconnect_during_upstream_read_preserves_cancelled_outcome(self):
        complete = runpy.run_path(str(GATEWAY / "__main__.py"))["complete_streaming"]
        disconnected = threading.Event()

        @contextmanager
        def watch(_downstream, _upstream):
            yield disconnected

        with (patch.dict(complete.__globals__, {"cancel_on_disconnect": watch}),
              patch.object(http.client, "HTTPConnection") as connection):
            connection.return_value.getresponse.side_effect = http.client.IncompleteRead(b"")
            request = {"model": "fixture"}
            with self.assertRaises(http.client.IncompleteRead):
                complete(1, "fixture", request, lambda _: None, None, responses=RESPONSES)
            disconnected.set()
            self.assertEqual(
                complete(1, "fixture", request, lambda _: None, None, responses=RESPONSES),
                ("cancelled", (None, None)),
            )

    def test_supported_summary_payloads_and_unknown_events(self):
        identity = dict(id="fixture", model="fixture")
        created = encode(dict(type="response.created", response=identity))
        completed = encode(dict(type="response.completed", response={**identity, "status": "completed"}))
        part = {"part": {"type": "summary_text", "text": "synthetic"}}
        events = [
            summary("part.added", part), summary("text.delta", {"delta": "synthetic"}),
            summary("text.done", {"text": "synthetic"}), summary("part.done", part),
        ]
        data = created + b"".join(map(encode, events)) + completed
        output = []
        result = RESPONSES["relay"](Stream(data), "fixture", output.append, threading.Event(), 8192, None)
        self.assertEqual(result, ("complete", (None, None)))
        self.assertEqual(b"".join(output), data)
        for event in (
            summary("part.added", {"part": {"type": "unknown", "text": "synthetic"}}),
            summary("text.delta", {"delta": 4}),
            {**events[-1], "summary_index": True},
            {**events[-1], "type": "response.reasoning_summary_other"},
        ):
            with self.subTest(event=event):
                output = []
                data = created + encode(event) + completed
                with self.assertRaises(ValueError):
                    RESPONSES["relay"](Stream(data), "fixture", output.append, threading.Event(), 8192, None)
                self.assertEqual(output, [created])

    def test_native_namespace_and_in_place_function_layouts(self):
        tool = {"type": "function", "name": "read", "parameters": {"type": "object"}}
        namespace = {"type": "namespace", "name": "project", "description": "Selected files",
                     "tools": [tool]}
        question = {"type": "message", "role": "user", "content": "Read fixture"}
        update = {"type": "additional_tools", "role": "developer", "tools": [namespace]}
        choice = {"type": "function", "name": "read", "namespace": "project"}
        base = {"model": "fixture", "stream": True, "store": False, "tool_choice": choice}
        for fields in ({"tools": [namespace], "input": [question]},
                       {"input": [update, question, update]}):
            with self.subTest(fields=fields):
                body = {**base, **fields}
                admitted = RESPONSES["parse"](json.dumps(body).encode(), "fixture", 64)
                self.assertEqual(admitted, {**body, "max_output_tokens": 64})

    def test_native_layout_rejects_unsupported_capabilities_and_expansion(self):
        leaf = {"type": "function", "name": "read"}
        ns = {"type": "namespace", "name": "project", "description": "Fixture", "tools": [leaf]}
        message = {"type": "message", "role": "user", "content": "fixture"}
        update = {"type": "additional_tools", "role": "developer", "tools": [ns]}
        base = {"model": "fixture", "stream": True, "input": [message]}
        for fields in (
            {"tools": [{**ns, "tools": [{"type": "web_search"}]}]},
            {"tools": [{**ns, "tools": [{"type": "custom", "name": "run"}]}]},
            {"tools": [{**ns, "tools": [ns]}]},
            {"tools": [{**ns, "tools": [leaf, leaf]}]},
            {"tools": [ns, ns]},
            {"tools": [{**ns, "name": ""}]},
            {"input": [{**update, "role": "user"}, message]},
            {"input": [{**update, "tools": []}, message]},
            {"input": [update] * 65 + [message]},
            {"tools": [ns], "tool_choice": {"type": "function", "name": "missing", "namespace": "project"}},
        ):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                RESPONSES["parse"](json.dumps({**base, **fields}).encode(), "fixture", 64)


    def test_rejects_nonfinite_nested_in_responses_request(self):
        base = b'{"model":"fixture","stream":true,"input":[{"type":"message","role":"user","content":"x"}],'
        for token in (b"NaN", b"Infinity", b"1e999"):
            body = base + b'"tools":[{"type":"function","name":"x","parameters":{"extra":[' + token + b']}}]}'
            with self.subTest(token=token), self.assertRaises(ValueError):
                RESPONSES["parse"](body, "fixture", 10)


if __name__ == "__main__":
    unittest.main()
