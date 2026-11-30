"""Qualify the existing isolated native read task through local Responses SSE.

No OAuth, remote provider, credentials, or generated execution authority.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sqlite3
import subprocess
import tempfile
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
MARKER = "native-responses-selected-marker"
DECOY = "unselected-private-fixture"


def frame(event):
    return b"data: " + json.dumps(event).encode("utf-8") + b"\n\n"


class Provider(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            self.respond()
        except Exception as error:
            self.server.failures.append(str(error))
            raise

    def respond(self):
        assert self.path == "/v1/responses"
        assert self.headers.get("Authorization") is None
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert body["model"] == "fixture" and body["store"] is False and body["stream"] is True
        assert 1 <= body["max_output_tokens"] <= 512
        assert DECOY not in json.dumps(body)
        self.server.requests.append(body)
        declarations = list(body.get("tools", []))
        declarations += [tool for item in body["input"] if item["type"] == "additional_tools"
                         for tool in item["tools"]]
        leaves = [leaf for tool in declarations for leaf in
                  (tool["tools"] if tool["type"] == "namespace" else [tool])]
        names = {tool["name"] for tool in leaves}
        assert "read" in names and names <= {"read", "glob", "grep"}
        assert all(tool["type"] == "function" for tool in leaves)
        results = [item for item in body["input"] if item["type"] == "function_call_output"]
        identity = {"id": "resp_" + str(len(self.server.requests)), "model": "fixture", "output": []}
        events = [{"type": "response.created", "response": identity}]
        if not results:
            assert MARKER not in json.dumps(body)
            item = {"type": "function_call", "id": "fc_denied", "call_id": "call_denied",
                    "name": "read", "arguments": json.dumps({"path": "outside.txt"})}
        elif len(results) == 1:
            assert results[0]["call_id"] == "call_denied"
            assert MARKER not in json.dumps(results)
            item = {"type": "function_call", "id": "fc_allowed", "call_id": "call_allowed",
                    "name": "read", "arguments": json.dumps({"path": "selected.txt"})}
        else:
            assert len(results) == 2
            assert results[-1]["call_id"] == "call_allowed"
            assert MARKER in json.dumps(results[-1])
            item = {"type": "message", "id": "msg_final", "role": "assistant",
                    "content": [{"type": "output_text", "text": MARKER, "annotations": []}]}
        if item["type"] == "function_call":
            events.extend([
                {"type": "response.output_item.added", "output_index": 0, "item": {**item, "arguments": ""}},
                {"type": "response.function_call_arguments.delta", "item_id": item["id"],
                 "output_index": 0, "delta": item["arguments"]},
                {"type": "response.function_call_arguments.done", "item_id": item["id"],
                 "output_index": 0, "arguments": item["arguments"]},
                {"type": "response.output_item.done", "output_index": 0, "item": item},
            ])
        else:
            events.extend([
                {"type": "response.output_item.added", "output_index": 0, "item": {**item, "content": []}},
                {"type": "response.output_text.delta", "item_id": item["id"], "output_index": 0,
                 "content_index": 0, "delta": MARKER},
                {"type": "response.output_item.done", "output_index": 0, "item": item},
            ])
        events.append({"type": "response.completed", "response": {
            **identity, "status": "completed", "output": [item],
            "usage": {"input_tokens": 13, "output_tokens": 7, "total_tokens": 20},
        }})
        data = b"".join(map(frame, events))
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *_):
        pass


def main():
    with tempfile.TemporaryDirectory() as directory, ThreadingHTTPServer(("127.0.0.1", 0), Provider) as server:
        root = Path(directory).resolve()
        project, state = root / "project", root / "task"
        project.mkdir()
        (project / "selected.txt").write_text(MARKER + "\n")
        (project / "outside.txt").write_text(DECOY + "\n")
        server.requests, server.failures = [], []
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        command = [str(ROOT / "bin/cli-open"), "run", str(project), "--include", "selected.txt",
                   "--port", str(server.server_port), "--model", "fixture", "--responses",
                   "--prompt", "Read the selected file and report its marker.", "--state", str(state),
                   "--max-requests", "3", "--seconds", "90"]
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=100)
            assert result.returncode == 0, (result.stderr, server.failures, len(server.requests))
            report = json.loads(result.stdout)
            assert report["reads"] == 1 and report["answer"] == MARKER
            assert len(server.requests) == 3 and not server.failures
            assert report["local_responses"]["requests"] == 3
            assert report["local_responses"]["reported_prompt_tokens"] == 39
            assert report["local_responses"]["reported_completion_tokens"] == 21
            assert report["local_responses"]["account_backed"] is False
            assert report["local_responses"]["tool_call_limit"] == 32
            assert report["local_responses"]["admitted_tool_calls"] == 2
            assert report["local_responses"]["observed_tool_results"] == 2
            with sqlite3.connect(state / "task.sqlite") as db:
                assert db.execute("SELECT model FROM task").fetchone() == ("fixture|responses",)
                assert db.execute("SELECT status FROM operation ORDER BY id").fetchall() == [("complete",)] * 3
                assert db.execute("SELECT status, terminal FROM native_tool_round ORDER BY id").fetchall() == [
                    ("complete", 0), ("complete", 0), ("complete", 1)]
                rows = db.execute("SELECT call_hash, args_hash, result_hash FROM native_tool_call").fetchall()
                assert len(rows) == 2 and all(len(value) == 64 for row in rows for value in row)
                assert MARKER.encode() not in (state / "task.sqlite").read_bytes()
            assert (project / "selected.txt").read_text() == MARKER + "\n"
            assert (project / "outside.txt").read_text() == DECOY + "\n"
            bad_state = root / "bad"
            bad = subprocess.run([*command[:3], "--include", "selected.txt",
                                  "--remote-url", "https://example.invalid/v1/chat/completions",
                                  "--approve-remote", "--responses", "--model", "fixture",
                                  "--prompt", "fixture", "--state", str(bad_state)],
                                 capture_output=True, text=True, timeout=10)
            assert bad.returncode != 0 and not bad_state.exists()
            assert len(server.requests) == 3
            # Exhaustion occurs before the second tool call reaches the SDK,
            # even though its provider round has already consumed budget.
            server.requests.clear()
            limited_state = root / "limited"
            limited_command = list(command)
            limited_command[limited_command.index("--state") + 1] = str(limited_state)
            limited = subprocess.run([*limited_command, "--max-tool-calls", "1"],
                                     capture_output=True, text=True, timeout=100)
            assert limited.returncode != 0 and len(server.requests) == 2, (
                limited.stderr, server.failures, len(server.requests))
            assert "journal-completion" in limited.stderr
            with sqlite3.connect(limited_state / "task.sqlite") as db:
                assert db.execute("SELECT status, terminal FROM native_tool_round ORDER BY id").fetchall() == [
                    ("complete", 0), ("pending", 0)]
                assert db.execute("SELECT count(*), count(result_hash) FROM native_tool_call").fetchone() == (1, 1)
            assert (project / "selected.txt").read_text() == MARKER + "\n"
            assert (project / "outside.txt").read_text() == DECOY + "\n"
        finally:
            server.shutdown()
            thread.join()
    print("PASS local Responses native read: denied and allowed paths, call correlation, durable usage, no remote access")


if __name__ == "__main__":
    main()
