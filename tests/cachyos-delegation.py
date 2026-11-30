"""Qualify bounded native worker sessions with a synthetic Chat Completions provider."""
import argparse
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import runpy
import secrets
import signal
import sqlite3
import subprocess
import tempfile
from threading import Event, Thread

ROOT = Path(__file__).resolve().parents[1]
BaseProvider = runpy.run_path(str(ROOT / "tests/d0710-task.py"))["Provider"]
CHILD_ONE = "Read the first selected fixture."
CHILD_TWO = "Read the second selected fixture."
PARENT = "Verify the selected fixture."
FIRST = "scoped-delegation-first"
SECOND = "scoped-delegation-second"
DECOY = "hidden-delegation-fixture"
LONG_ANSWER = FIRST + " " + "🌿" * 300


class Provider(BaseProvider):
    def observe_request(self, raw, body):
        self.server.requests.append(body)

    def next_chunk(self, body):
        try:
            return self.respond(body)
        except AssertionError as error:
            self.server.failures.append(str(error))
            raise

    def respond(self, body):
        assert self.headers.get("Authorization") is None
        assert body["model"] == "fixture" and body["stream"] is True
        assert DECOY not in json.dumps(body)
        messages = body["messages"]
        prompt = next(item["content"] for item in messages if item["role"] == "user")
        tools = {item["function"]["name"] for item in body["tools"]}
        assert tools == {"read", "glob", "grep", "skill"}, tools
        results = [item["content"] for item in messages if item["role"] == "tool"]
        if prompt == CHILD_ONE:
            path, marker, answer = "first.txt", FIRST, LONG_ANSWER
            if not self.server.limited:
                if not results:
                    return self.call("skill", {"id": "unselected-fixture"}, "fixture_skill")
                assert "Unable to load skill unselected-fixture" in results.pop(0)
        elif prompt == CHILD_TWO:
            path, marker, answer = "second.txt", SECOND, SECOND
        else:
            assert PARENT in prompt, repr(prompt[:180])
            assert "untrusted reference data" in prompt and "[observation truncated]" in prompt
            assert FIRST in prompt and SECOND in prompt and LONG_ANSWER not in prompt
            path, marker, answer = "first.txt", FIRST, "Verified " + FIRST
        if self.server.limited:
            assert prompt == CHILD_ONE and not results
            path = "outside.txt"
        if results:
            assert len(results) == 1 and marker in results[0]
            return {"content": answer}, "stop"
        return self.call("read", {"path": path}, "fixture_read")

    @staticmethod
    def call(name, arguments, identity):
        return {"tool_calls": [{"index": 0, "type": "function", "id": identity,
                                "function": {"name": name, "arguments": json.dumps(arguments)}}]}, "tool_calls"


class StallingProvider(Provider):
    def next_chunk(self, body):
        prompt = next(item["content"] for item in body["messages"] if item["role"] == "user")
        assert prompt == CHILD_ONE
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        self.wfile.write(b": waiting for cancellation\n\n")
        self.wfile.flush()
        self.connection.settimeout(10)
        self.server.dispatched.set()
        try:
            if not self.connection.recv(1):
                self.server.disconnected.set()
        except ConnectionResetError:
            self.server.disconnected.set()
        return None


def reject_recovery(state, source, server, env):
    with sqlite3.connect(state / "task.sqlite") as db:
        (identity,) = db.execute("SELECT identity FROM task").fetchone()
    rejected = subprocess.run(
        [str(ROOT / "bin/cli-open"), "run-read-task", str(source), "--recover",
         "--state", str(state), "--identity", identity, "--port", str(server.server_port), "--model", "fixture"],
        env=env, capture_output=True, timeout=10,
    )
    assert rejected.returncode == 1 and not rejected.stdout
    assert b"user-instruction tasks require fresh state" in rejected.stderr


def verify_cancellation(run, root, source, server, env):
    state = root / "cancelled"
    command = [*run, "--state", str(state), "--delegation", "manual", "--delegate", CHILD_ONE]
    with subprocess.Popen(command, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as supervisor:
        try:
            assert server.dispatched.wait(45), "delegated worker did not reach the provider"
            with sqlite3.connect(state / "task.sqlite") as db:
                pending = db.execute("SELECT id, input_bytes, output_limit, status FROM operation").fetchall()
            assert len(pending) == 1 and pending[0][3] == "reserved", pending
            supervisor.send_signal(signal.SIGTERM)
            output, error = supervisor.communicate(timeout=8)
            assert supervisor.returncode == 143 and not output, error
            assert server.disconnected.wait(5), "provider socket remained open after cancellation"
        finally:
            if supervisor.poll() is None:
                supervisor.kill()
    with sqlite3.connect(state / "task.sqlite") as db:
        stopped = db.execute("SELECT id, input_bytes, output_limit, status FROM operation").fetchall()
    assert len(stopped) == 1 and stopped[0][:3] == pending[0][:3], stopped
    assert stopped[0][3] in {"reserved", "cancelled", "failed"}, stopped
    reject_recovery(state, source, server, env)
    assert len(server.requests) == 1
    with sqlite3.connect(state / "task.sqlite") as db:
        assert db.execute("SELECT id, input_bytes, output_limit, status FROM operation").fetchall() == stopped


def main(cancel=False):
    provider = StallingProvider if cancel else Provider
    with tempfile.TemporaryDirectory() as directory, ThreadingHTTPServer(("127.0.0.1", 0), provider) as server:
        root = Path(directory)
        project = root / "project"
        project.mkdir()
        files = {"first.txt": FIRST, "second.txt": SECOND, "outside.txt": DECOY}
        for name, content in files.items():
            (project / name).write_text(content)
        server.requests, server.failures, server.limited = [], [], False
        server.dispatched, server.disconnected = Event(), Event()
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        run = [str(ROOT / "bin/cli-open"), "run", str(project), "--include", "first.txt", "--include", "second.txt",
               "--port", str(server.server_port), "--model", "fixture", "--prompt", PARENT]
        env = {**os.environ, "CLI_OPEN_TASK_RECOVERY_TOKEN": secrets.token_urlsafe(32)}
        try:
            if cancel:
                verify_cancellation(run, root, project / "first.txt", server, env)
                assert {path.name: path.read_text() for path in project.iterdir()} == files
                print("PASS native delegation cancellation: provider disconnected, reservation retained, no primary dispatch or replay")
                return
            state = root / "auto"
            completed = subprocess.run(
                [*run, "--state", str(state), "--delegation", "auto", "--delegate", CHILD_ONE,
                 "--delegate", CHILD_TWO, "--max-requests", "7"],
                env=env, capture_output=True, text=True, timeout=95,
            )
            assert completed.returncode == 0, (completed.stderr, server.failures, len(server.requests))
            report = json.loads(completed.stdout)
            assert report["answer"] == "Verified " + FIRST
            assert report["delegation"] == {"mode": "auto", "completed": 2}
            assert len(server.requests) == 7 and not server.failures
            with sqlite3.connect(state / "task.sqlite") as db:
                assert db.execute("SELECT status FROM operation ORDER BY id").fetchall() == [("complete",)] * 7
                assert db.execute("SELECT session, workspace FROM task_owner").fetchone() == (
                    report["session"], report["workspace"],
                )
            with sqlite3.connect(state / "native.sqlite") as db:
                assert db.execute("SELECT workspace_id, metadata FROM session_v2 WHERE id <> ?",
                                  (report["session"],)).fetchall() == [
                    (report["workspace"], json.dumps({"supervisedParent": report["session"]}, separators=(",", ":")))
                ] * 2

            server.requests.clear()
            server.limited = True
            limited_state = root / "limited"
            denied = subprocess.run(
                [*run, "--state", str(limited_state), "--delegation", "manual", "--delegate", CHILD_ONE,
                 "--max-requests", "1"],
                env=env, capture_output=True, text=True, timeout=95,
            )
            assert denied.returncode != 0 and "budget exhausted" in denied.stderr.lower(), denied.stderr
            assert len(server.requests) == 1 and not server.failures
            with sqlite3.connect(limited_state / "task.sqlite") as db:
                assert db.execute("SELECT status FROM operation").fetchall() == [("complete",)]
            reject_recovery(limited_state, project / "first.txt", server, env)
            assert len(server.requests) == 1
            assert {path.name: path.read_text() for path in project.iterdir()} == files
        finally:
            server.shutdown()
            thread.join()
    print("PASS native delegation: two worker sessions, bounded observations, shared budget and fail-closed restart")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cancel", action="store_true", help="run only the active-worker cancellation fixture")
    main(parser.parse_args().cancel)
