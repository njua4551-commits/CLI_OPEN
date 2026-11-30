"""Exercise the public run command through the supervised SDK and review flow."""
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
MARKER = fixture["MARKER"]
PROMPT = "Replace the marker with the word revised."


class Provider(fixture["Provider"]):
    def next_chunk(self, body):
        systems = [message["content"] for message in body["messages"] if message["role"] == "system"]
        assert any("[CLI_OPEN supervisor context]" in content for content in systems)
        names = [tool["function"]["name"] for tool in body.get("tools", [])]
        assert names == ["read"], names
        scoped = body["tools"][0]["function"]
        assert "input.txt" in scoped["description"]
        assert scoped["parameters"]["properties"]["path"]["enum"] == ["input.txt"]
        update = super().next_chunk(body)
        if self.server.observed:
            assert body["tool_choice"] == "none"
            assert body["response_format"]["json_schema"]["schema"]["required"] == ["text"]
            if self.server.change_source:
                self.server.source.write_text("Changed during inference.\n")
            return {"content": json.dumps({"text": "revised\n"})}, "stop"
        assert PROMPT in body["messages"][-1]["content"]
        assert "response_format" not in body
        return update


def main():
    with tempfile.TemporaryDirectory() as directory, ThreadingHTTPServer(("127.0.0.1", 0), Provider) as server:
        root = Path(directory)
        project = root / "project"
        project.mkdir()
        source = project / "source.txt"
        source.write_text(MARKER + "\n")

        def git(*args):
            return subprocess.check_output(
                ["git", "-c", "user.name=CLI Open Fixture", "-c", "user.email=fixture@example.invalid",
                 "-C", str(project), *args], text=True,
            ).strip()

        git("init", "-q")
        git("add", source.name)
        git("commit", "-qm", "Fixture")
        base = git("rev-parse", "HEAD")
        server.source = source
        server.stall = False
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            launch = [str(ROOT / "bin/cli-open")]
            profile = root / "provider.json"
            profile.write_text(json.dumps({"port": server.server_port, "model": "fixture"}))
            command = [*launch, "run", str(source), "--prompt-stdin", "--model", "fixture",
                       "--port", str(server.server_port), "--propose-edit", str(project), "--structured-proposal",
                       "--max-requests", "2", "--max-input-bytes", "32000",
                       "--max-output-tokens", "1024"]

            def run(name, *args):
                server.observed = False
                return subprocess.run(
                    [*args, "--state", str(root / name)], input=PROMPT, text=True,
                    capture_output=True, timeout=60,
                )

            server.change_source = False
            configured = command.copy()
            target = configured.index("--model")
            configured[target:target + 4] = ["--local-profile", str(profile)]
            result = run("review", *configured)
            assert result.returncode == 0, result.stderr
            report = json.loads(result.stdout)
            assert server.observed and report["reads"] == 1 and report["mode"] == "review-only"
            assert report["base"] == base and source.read_text() == MARKER + "\n"
            assert git("for-each-ref", "refs/heads/cli-open") == ""
            with sqlite3.connect(root / "review/task.sqlite") as db:
                assert db.execute("SELECT request_limit, byte_limit, token_limit FROM task").fetchone() == (
                    2, 32000, 1024)
                assert db.execute("SELECT status FROM operation ORDER BY id").fetchall() == [
                    ("complete",), ("complete",)]

            apply = [*launch, "apply-workspace", str(project), "--approve"]
            proposal = json.dumps(report["proposal"])
            rejected = subprocess.run([*apply, "0" * 64], input=proposal, text=True, capture_output=True, timeout=30)
            assert rejected.returncode == 1 and not rejected.stdout
            applied = subprocess.run([*apply, report["approval"]], input=proposal, text=True,
                                     capture_output=True, timeout=30)
            assert applied.returncode == 0, applied.stderr
            commit = json.loads(applied.stdout)["commit"]
            assert git("show", f"{commit}:{source.name}") == "revised"
            assert git("rev-parse", "HEAD") == base and source.read_text() == MARKER + "\n"

            exhausted = command.copy()
            exhausted[exhausted.index("--max-requests") + 1] = "1"
            result = run("exhausted", *exhausted)
            assert result.returncode == 1 and not result.stdout and not server.observed
            assert "Supervised task budget exhausted." in result.stderr
            with sqlite3.connect(root / "exhausted/task.sqlite") as db:
                assert db.execute("SELECT status FROM operation").fetchall() == [("complete",)]

            server.change_source = True
            result = run("stale", *command)
            assert result.returncode == 1 and not result.stdout and server.observed
            assert source.read_text() == "Changed during inference.\n"
        finally:
            server.shutdown()
            thread.join()
    print("PASS supervised run: user instruction, durable budgets, reviewed publication and stale source rejection")


if __name__ == "__main__":
    main()
