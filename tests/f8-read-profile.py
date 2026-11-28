"""Compare the same deterministic one-read turn in OpenCode and CLI_OPEN."""
import argparse
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from threading import Thread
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


def estimate(value):
    return (len(value.encode("utf-16-le")) // 2 + 2) // 4


def native(root, port, cli):
    profile = {
        "model": "fixture/fixture",
        "permissions": [{"action": "*", "resource": "*", "effect": "deny"},
                        {"action": "read", "resource": "input.txt", "effect": "allow"}],
        "providers": {"fixture": {"package": "@opencode/ai/providers/openai-compatible",
            "settings": {"baseURL": f"http://127.0.0.1:{port}/v1", "apiKey": "synthetic"},
            "models": {"fixture": {"capabilities": {"tools": True}, "limit": {"context": 16000, "output": 256}}},
        }},
    }
    return [cli, "--standalone", "run", "--model", "fixture/fixture", "--format", "json", PROMPT], {
        "PATH": "/usr/bin:/bin", "HOME": str(root), "OPENCODE_DB": str(root / "native.sqlite"),
        "OPENCODE_CONFIG_CONTENT": json.dumps(profile), "OPENCODE_DISABLE_MODELS_FETCH": "true",
        "OPENCODE_CONFIG_PROJECT_DISABLE": "true", "OPENCODE_DISABLE_FILEWATCHER": "true",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=("native", "supervised"))
    parser.add_argument("--cli")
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
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            if options.profile == "native":
                command, env = native(root, server.server_port, options.cli)
            else:
                env = {"PATH": "/usr/bin:/bin", "HOME": str(root)}
                command = [sys.executable, "-I", "-B", str(ROOT / "implementacion/supervisor"),
                           "run-read-task", str(source), "--state", str(root / "task"), "--identity", "read_measure",
                           "--port", str(server.server_port), "--model", "fixture"]
            start = time.monotonic()
            result = subprocess.check_output(command, cwd=workspace, env=env, timeout=40)
            elapsed = time.monotonic() - start
            assert MARKER.encode() in result and server.observed and len(server.results) == 1
            print(json.dumps({"read_profile": options.profile, "time_to_first_request_seconds":
                              round(server.requests[0][0] - start, 3), "completion_seconds": round(elapsed, 3),
                              "provider_requests": len(server.requests), "tool_calls": len(server.results),
                              "request_json_bytes": sum(row[1] for row in server.requests),
                              "request_json_token_estimate": sum(row[2] for row in server.requests),
                              "tool_output_token_estimate": sum(map(estimate, server.results.values())),
                              "actual_usage": None}))
        finally:
            server.shutdown()
            worker.join()
    print("PASS equivalent one-read workload")


if __name__ == "__main__":
    main()
