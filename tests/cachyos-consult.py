"""Exercise an informational query with no file staging, tools or read requirement."""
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
        self.server.requests += 1
        assert "tools" not in body, body.get("tools")
        systems = [message["content"] for message in body["messages"] if message["role"] == "system"]
        assert any("[CLI_OPEN supervisor context]" in content for content in systems)
        users = [message["content"] for message in body["messages"] if message["role"] == "user"]
        assert users and "What are you?" in users[-1]
        assert "The only authorized file is input.txt" not in users[-1]
        if getattr(self.server, "truncate", False):
            return {"content": "partial fixture answer"}, "length"
        return {"content": "I am CLI_OPEN's supervised local agent."}, "stop"


def main():
    with tempfile.TemporaryDirectory() as directory, ThreadingHTTPServer(("127.0.0.1", 0), Provider) as server:
        server.observed = False
        server.requests = 0
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            root = Path(directory)
            result = subprocess.run(
                [str(ROOT / "bin/cli-open"), "run", "--informational", "--state", str(root / "state"),
                 "--port", str(server.server_port), "--model", "fixture", "--seconds", "60",
                 "--prompt", "What are you?"],
                capture_output=True, text=True, timeout=90,
            )
            assert result.returncode == 0, result.stderr
            report = json.loads(result.stdout)
            assert report["reads"] == 0 and report["result"] == ""
            assert report["mode"] == "informational"
            native = report["native_capabilities"]
            assert native["requests_observed"] == 1
            assert native["last_request"]["count"] == 0
            assert native["last_request"]["exposed"] == []
            assert native["last_request"]["authorized"] == []
            assert native["registry"]["status"] in ("observed", "unavailable")
            if native["registry"]["status"] == "observed":
                assert native["registry"]["registered_count"] == len(native["registry"]["registered"])
                assert "read" in native["registry"]["registered"]
            assert "CLI_OPEN" in report["answer"]
            assert "read-not-completed" not in result.stderr
            assert report["finish_reason"] == "stop"
            with sqlite3.connect(root / "state/task.sqlite") as db:
                assert db.execute("SELECT status FROM operation").fetchall() == [("complete",)]
            server.truncate = True
            for maximum in (1, 3):
                before = server.requests
                state = root / f"cut-{maximum}"
                cut = subprocess.run(
                    [str(ROOT / "bin/cli-open"), "run", "--informational", "--state", str(state),
                     "--port", str(server.server_port), "--model", "fixture", "--seconds", "60",
                     "--prompt", "What are you?", "--max-requests", str(maximum)],
                    capture_output=True, text=True, timeout=90)
                assert cut.returncode == 1 and not cut.stdout, cut.stderr + cut.stdout
                assert "output token limit" in cut.stderr, cut.stderr
                assert "budget exhausted" not in cut.stderr, cut.stderr
                assert server.requests - before == 1
                with sqlite3.connect(state / "task.sqlite") as db:
                    assert db.execute("SELECT count(*) FROM operation").fetchone() == (1,)
        finally:
            server.shutdown()
            thread.join()
    print("PASS informational query: identity context, zero tools, zero reads and a terminal answer")


if __name__ == "__main__":
    main()
