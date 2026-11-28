"""Compare the same deterministic one-read turn in OpenCode and CLI_OPEN."""
import argparse
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import runpy
import socket
import subprocess
import sys
import tempfile
from threading import Event, Thread
import time

ROOT = Path(__file__).resolve().parents[1]
fixture = runpy.run_path(str(ROOT / "tests/d0710-task.py"))
MARKER = fixture["MARKER"]
PROMPT = "Read input.txt and report the contents."


class MeteredProvider(fixture["Provider"]):
    def observe_request(self, raw, body):
        self.server.requests.append((time.monotonic(), len(raw), estimate(raw.decode())))
        for message in body["messages"]:
            if message["role"] == "tool":
                self.server.results[message["tool_call_id"]] = message["content"]

    def next_chunk(self, body):
        if self.server.cancel and any(message["role"] == "tool" for message in body["messages"]):
            self.server.waiting.set()
            self.connection.settimeout(8)
            try:
                assert self.connection.recv(1, socket.MSG_PEEK) == b""
            except ConnectionResetError:
                pass
            self.server.disconnected_at = time.monotonic()
            self.server.disconnected.set()
            return None
        return super().next_chunk(body)


def estimate(value):
    return (len(value.encode("utf-16-le")) // 2 + 2) // 4


def native(root, port, cli, named):
    profile = {
        "model": "fixture/fixture",
        "permissions": [{"action": "*", "resource": "*", "effect": "deny"},
                        {"action": "read", "resource": "input.txt", "effect": "allow"}],
        "providers": {"fixture": {"package": "@opencode/ai/providers/openai-compatible",
            "settings": {"baseURL": f"http://127.0.0.1:{port}/v1", "apiKey": "synthetic"},
            "models": {"fixture": {"capabilities": {"tools": True}, "limit": {"context": 16000, "output": 256}}},
        }},
    }
    title = ["--title", "Supervised file read"] if named else []
    return [cli, "--standalone", "run", "--model", "fixture/fixture", "--format", "json", *title, PROMPT], {
        "PATH": "/usr/bin:/bin", "HOME": str(root), "OPENCODE_DB": str(root / "native.sqlite"),
        "OPENCODE_CONFIG_CONTENT": json.dumps(profile), "OPENCODE_DISABLE_MODELS_FETCH": "true",
        "OPENCODE_CONFIG_PROJECT_DISABLE": "true", "OPENCODE_DISABLE_FILEWATCHER": "true",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=("native", "supervised"))
    parser.add_argument("--cli")
    parser.add_argument("--cancel", action="store_true")
    parser.add_argument("--named", action="store_true", help="Use the same local title as the supervised profile")
    options = parser.parse_args()
    if options.profile == "native" and not options.cli:
        parser.error("native requires the pinned CLI path")
    MeteredProvider.authorization = "Bearer synthetic" if options.profile == "native" else None
    with tempfile.TemporaryDirectory() as directory, ThreadingHTTPServer(("127.0.0.1", 0), MeteredProvider) as server:
        root = Path(directory)
        workspace = root / "workspace"
        workspace.mkdir()
        source = workspace / "input.txt"
        source.write_text(MARKER + "\n")
        server.requests, server.results, server.stall, server.observed = [], {}, False, False
        server.cancel = options.cancel
        server.waiting, server.disconnected = Event(), Event()
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            if options.profile == "native":
                command, env = native(root, server.server_port, options.cli, options.named)
            else:
                env = {"PATH": "/usr/bin:/bin", "HOME": str(root)}
                command = [sys.executable, "-I", "-B", str(ROOT / "implementacion/supervisor"),
                           "run-read-task", str(source), "--state", str(root / "task"), "--identity", "read_measure",
                           "--port", str(server.server_port), "--model", "fixture"]
            start = time.monotonic()
            cancellation = {}
            if options.cancel:
                with subprocess.Popen(command, cwd=workspace, env=env, stdout=subprocess.DEVNULL) as child:
                    try:
                        assert server.waiting.wait(25), "provider did not receive the read result"
                        stopped = time.monotonic()
                        child.terminate()
                        assert child.wait(timeout=5) != 0
                        exited = time.monotonic()
                        assert server.disconnected.wait(3), "upstream connection survived cancellation"
                    finally:
                        if child.poll() is None:
                            child.kill()
                cancellation = {"cancellation_exit_seconds": round(exited - stopped, 3),
                                "cancellation_disconnect_seconds": round(server.disconnected_at - stopped, 3)}
            else:
                result = subprocess.check_output(command, cwd=workspace, env=env, timeout=40)
                assert MARKER.encode() in result and server.observed
            elapsed = time.monotonic() - start
            assert len(server.results) == 1 and MARKER in next(iter(server.results.values()))
            print(json.dumps({"read_profile": options.profile, "time_to_first_request_seconds":
                              round(server.requests[0][0] - start, 3), "completion_seconds": round(elapsed, 3),
                              "provider_requests": len(server.requests), "tool_calls": len(server.results),
                              "request_json_bytes": sum(row[1] for row in server.requests),
                              "request_json_token_estimate": sum(row[2] for row in server.requests),
                              "tool_output_token_estimate": sum(map(estimate, server.results.values())),
                              "actual_usage": None, **cancellation}))
        finally:
            server.shutdown()
            worker.join()
    print("PASS equivalent one-read workload")


if __name__ == "__main__":
    main()
