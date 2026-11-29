"""Offline tests for the explicit remote inference candidate."""
from contextlib import closing, nullcontext
import http.client
from pathlib import Path
import runpy
import socket
import ssl
import tempfile
import threading
import unittest
from unittest.mock import patch, Mock

ROOT = Path(__file__).resolve().parents[1]
GATEWAY = ROOT / "implementacion" / "gateway"
URL = "https://api.example.com/v1/chat/completions"
KEY = "synthetic-token-not-a-secret"


class RemoteTransportTests(unittest.TestCase):
    def setUp(self):
        self.transport = runpy.run_path(str(GATEWAY / "remote_transport.py"))

    def test_canonical_endpoint(self):
        self.assertEqual(self.transport["destination"](URL), ("api.example.com", "/v1/chat/completions"))
        self.assertEqual(self.transport["destination"]("https://openrouter.ai/api/v1/chat/completions"),
                         ("openrouter.ai", "/api/v1/chat/completions"))
        for bad in ("http://api.example.com/v1/chat/completions",
                    "https://user:password@api.example.com/v1/chat/completions",
                    URL + "?key=secret", URL + "#fragment", URL + "?",
                    "https://api.example.com:443/v1/chat/completions",
                    "https://127.0.0.1/v1/chat/completions",
                    "https://localhost/v1/chat/completions",
                    "https://api.example.com/v1/../chat/completions",
                    "https://api.example.com/v1/%2e/chat/completions",
                    "https://api.example.com/v1/\nchat/completions"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.transport["destination"](bad)

    def test_credential_validation(self):
        self.assertEqual(self.transport["credential"](KEY), KEY)
        for bad in (None, "", "short", "synthetic\r\ninjected: value", "spaces are invalid"):
            with self.assertRaises(ValueError):
                self.transport["credential"](bad)

    def test_tls_verification(self):
        with patch.object(http.client, "HTTPSConnection") as factory:
            connection, route, headers = self.transport["connection"](URL, KEY, 5)
            self.assertIs(connection, factory.return_value)
            self.assertEqual(route, "/v1/chat/completions")
            self.assertEqual(headers["Authorization"], "Bearer " + KEY)
            self.assertEqual(factory.call_args.args, ("api.example.com", 443))
            context = factory.call_args.kwargs["context"]
            self.assertTrue(context.check_hostname)
            self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)

    def test_fixed_stream_destination(self):
        gateway = runpy.run_path(str(GATEWAY / "__main__.py"))
        response = Mock(status=200)
        response.getheader.return_value = "text/event-stream"
        event = b'data: {"model":"fixture","choices":[]}\n\ndata: [DONE]\n\n'
        response.read.side_effect = [event, b""]
        connection = Mock()
        connection.getresponse.return_value.__enter__ = Mock(return_value=response)
        connection.getresponse.return_value.__exit__ = Mock(return_value=False)
        left, right = socket.socketpair()
        with closing(left), closing(right):
            connection.sock = right
            with patch.dict(gateway["complete_streaming"].__globals__,
                            {"cancel_on_disconnect": lambda *_: nullcontext(threading.Event())}):
                sink = Mock()
                outcome, usage = gateway["complete_streaming"](
                    443, "fixture", {"messages": [{"role": "user", "content": "synthetic"}], "max_tokens": 32},
                    sink, left, require_done=True,
                    remote=lambda: (connection, "/v1/chat/completions", {"Authorization": "Bearer " + KEY}))
                self.assertEqual(outcome, "complete")
                self.assertEqual(usage, (None, None))
                connection.request.assert_called_once()
                method, route, payload, headers = connection.request.call_args.args
                self.assertEqual((method, route), ("POST", "/v1/chat/completions"))
                self.assertEqual(headers["Authorization"], "Bearer " + KEY)
                self.assertNotIn(KEY.encode(), payload)
                sink.assert_called_once_with(event)
                connection.close.assert_called_once()

    def test_reject_storage_or_unbounded_stream(self):
        gateway = runpy.run_path(str(GATEWAY / "__main__.py"))
        remote = Mock()
        for request, require_done in (({"store": True, "messages": []}, True), ({"messages": []}, False)):
            with self.assertRaises(ValueError):
                gateway["complete_streaming"](443, "fixture", request, Mock(), None,
                                               require_done=require_done, remote=remote)
        remote.assert_not_called()

    def test_reject_redirect(self):
        gateway = runpy.run_path(str(GATEWAY / "__main__.py"))
        response = Mock(status=302)
        with self.assertRaises(ValueError):
            gateway["relay_stream"](response, "fixture", Mock(), threading.Event(), require_done=True)
        response.read.assert_not_called()

    def test_remote_ledger_rejects_uncertainty_and_reopen(self):
        ledger = runpy.run_path(str(GATEWAY / "task_ledger.py"))["Ledger"]
        binding = dict(source="synthetic", source_directory=[], source_version=[], source_digest="synthetic",
                       workspace_directory=[], native_database=[], policy="synthetic", scope="read:input.txt",
                       recovery_key=None, resource_mode="enforce", remote_url=URL)
        settings = (4, 1024, 128, "fixture|https|" + URL, 443)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory).resolve() / "task.sqlite"
            with ledger.open(path, "test", settings, 30, create=True, owner=("ses_test", "wrk_test"),
                             credential=b"test-credential", binding=binding) as admitted:
                operation = admitted.reserve(10, 10)
                self.assertIsNotNone(operation)
                self.assertIsNone(admitted.reserve(10, 10))
                admitted.finish(operation, "uncertain", (None, None))
                self.assertIsNone(admitted.reserve(10, 10))
            with self.assertRaises(ValueError), ledger.open(
                    path, "test", settings, 30, owner=("ses_test", "wrk_test"),
                    credential=b"other-credential", binding=binding):
                self.fail("remote restart must not be admitted")


if __name__ == "__main__":
    unittest.main()
