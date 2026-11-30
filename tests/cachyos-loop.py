"""Exercise the bounded final-answer guard against a deterministic looping provider."""
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import runpy
import sqlite3
import subprocess
import tempfile
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
fixture = runpy.run_path(str(ROOT / "tests/d0710-task.py"))


class Provider(fixture["Provider"]):
    def next_chunk(self, body):
        if body.get("tools"):
            assert [tool["function"]["name"] for tool in body["tools"]] == ["read"]
            return {"tool_calls": [{"index": 0, "id": "call_loop",
                "type": "function", "function": {"name": "read", "arguments": '{"path":"input.txt"}'}}]}, "tool_calls"
        return {"content": "Final answer after the guard."}, "stop"


def main():
    with tempfile.TemporaryDirectory() as directory, ThreadingHTTPServer(("127.0.0.1", 0), Provider) as server:
        server.observed = False
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            root = Path(directory)
            source = root / "source.txt"
            source.write_text("fixture marker\n")
            result = subprocess.run(
                [str(ROOT / "bin/cli-open"), "run", str(source), "--state", str(root / "state"),
                 "--port", str(server.server_port), "--model", "fixture", "--seconds", "90",
                 "--loop-limit", "3", "--max-requests", "8", "--max-output-tokens", "4096",
                 "--prompt", "Read the file and reply."],
                capture_output=True, text=True, timeout=90,
            )
            assert result.returncode == 0, result.stderr
            report = json.loads(result.stdout)
            assert report["reads"] == 3, report
            native = report["native_capabilities"]
            assert native["requests_observed"] == 4
            assert native["first_request"]["exposed"] == ["read"]
            assert native["last_request"]["exposed"] == []
            assert "Final answer after the guard." in report["answer"]
            assert "Native execution guard: reserving a final textual answer" in result.stderr
            with sqlite3.connect(root / "state/task.sqlite") as db:
                operations = db.execute("SELECT status FROM operation ORDER BY id").fetchall()
                assert len(operations) == 4, operations
                assert all(status == "complete" for status, in operations)
        finally:
            server.shutdown()
            thread.join()
    print("PASS bounded tool-loop guard: repeated reads, one textual rescue and a terminal answer")


if __name__ == "__main__":
    main()
