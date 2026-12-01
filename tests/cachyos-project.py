"""Exercise native glob, grep and read against an explicit project snapshot."""
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import runpy
import subprocess
import tempfile
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
provider = runpy.run_path(str(ROOT / "tests/d0710-task.py"))["Provider"]
MARKER = "scoped-project-result"
OVERVIEW = "Overview.\nSecond page 雪.\n"


class Provider(provider):
    def next_chunk(self, body):
        results = [item["content"] for item in body["messages"] if item["role"] == "tool"]
        catalog = {item["function"]["name"] for item in body["tools"]}
        assert "outside-decoy" not in json.dumps(body)
        if self.server.narrow:
            assert catalog == {"read"}, catalog
            if results:
                assert MARKER in results[0]
                return {"content": MARKER}, "stop"
            return self.call(results, [("read", {"path": "nested/allowed.txt"})])
        assert {"glob", "grep", "read"} <= catalog and not {"shell", "write", "execute"} & catalog
        sequence = [
            ("glob", {"pattern": "**/*.txt"}),
            ("grep", {"pattern": "project-result", "literal": True}),
            ("read", {"path": "outside.txt"}),
            ("read", {"path": "nested/allowed.txt"}),
        ]
        if self.server.proposal:
            sequence = [
                ("read", {"path": "overview.txt", "offset": 1, "limit": 1}),
                ("read", {"path": "nested/allowed.txt"}),
                ("read", {"path": "overview.txt", "offset": 2, "limit": 1}),
            ]
            if len(results) == 2:
                assert MARKER in results[1] and body.get("tool_choice") != "none"
                assert "Continue reading with offset: 2" in results[0]
            if len(results) == 3:
                assert "Second page 雪." in results[2] and body["tool_choice"] == "none"
                proposed = [
                    {"operation": "replace", "path": "overview.txt", "text": "Updated overview.\n"},
                    {"operation": "replace", "path": "nested/allowed.txt", "text": "Updated marker.\n"},
                ]
                return {"content": json.dumps({"edits": proposed})}, "stop"
            return self.call(results, sequence)
        if results:
            assert "nested/allowed.txt" in results[0] and "outside.txt" not in results[0]
        if len(results) >= 2:
            assert MARKER in results[1]
        if len(results) == 4:
            assert MARKER in results[-1]
            return {"content": MARKER}, "stop"
        return self.call(results, sequence)

    @staticmethod
    def call(results, sequence):
        name, arguments = sequence[len(results)]
        return {"tool_calls": [{"index": 0, "id": f"call_{len(results)}", "type": "function",
                                "function": {"name": name, "arguments": json.dumps(arguments)}}]}, "tool_calls"


def main():
    with tempfile.TemporaryDirectory() as directory, ThreadingHTTPServer(("127.0.0.1", 0), Provider) as server:
        root = Path(directory)
        project = root / "project"
        (project / "nested").mkdir(parents=True)
        (project / "nested/allowed.txt").write_text(MARKER + "\n")
        (project / "overview.txt").write_text(OVERVIEW)
        (project / "outside.txt").write_text("outside-decoy\n")
        server.proposal = False
        server.narrow = False
        launch = str(ROOT / "bin/cli-open")
        run = [launch, "run", str(project), "--include", "overview.txt", "--include", "nested/allowed.txt",
               "--port", str(server.server_port), "--model", "fixture"]
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            result = subprocess.run(
                [*run, "--state", str(root / "state"), "--prompt", "Find the project marker."],
                capture_output=True, text=True, timeout=95,
            )
            assert result.returncode == 0, result.stderr
            report = json.loads(result.stdout)
            assert report["reads"] == 1 and report["answer"] == MARKER
            native = report["native_capabilities"]
            assert native["first_request"]["exposed"] == ["glob", "grep", "read"]
            assert native["registry"]["status"] in ("observed", "unavailable")
            if native["registry"]["status"] == "observed":
                assert {"glob", "grep", "read"} <= set(native["registry"]["registered"])
            server.narrow = True
            narrow = subprocess.run(
                [*run, "--state", str(root / "narrow"), "--search-tools", "none",
                 "--prompt", "Read the known selected marker file."],
                capture_output=True, text=True, timeout=95,
            )
            assert narrow.returncode == 0, narrow.stderr
            report = json.loads(narrow.stdout)
            assert report["answer"] == MARKER and report["reads"] == 1
            import sqlite3
            with sqlite3.connect(root / "narrow" / "task.sqlite") as db:
                binding = json.loads(db.execute("SELECT binding FROM task_owner").fetchone()[0])
                assert binding["allowed_tools"] == ["read"]
            native = report["native_capabilities"]
            assert native["first_request"]["exposed"] == native["first_request"]["callable"] == ["read"]
            if native["registry"]["status"] == "observed":
                assert not {"glob", "grep"} & set(native["registry"]["snapshot"])
            server.narrow = False
            git = ["git", "-c", "user.name=CLI Open Fixture", "-c", "user.email=fixture@example.invalid",
                   "-C", str(project)]
            for args in (["init", "-q"], ["add", "."], ["commit", "-qm", "Fixture"]):
                subprocess.run([*git, *args], check=True, timeout=10)
            server.proposal = True
            result = subprocess.run(
                [*run, "--state", str(root / "review"), "--prompt", "Update both selected files.",
                 "--propose-edit", str(project), "--structured-proposal"],
                capture_output=True, text=True, timeout=95,
            )
            assert result.returncode == 0, result.stderr
            report = json.loads(result.stdout)
            assert report["reads"] == 3 and len(report["changes"]) == 2
            assert report["native_capabilities"]["last_request"]["callable"] == []
            assert (project / "overview.txt").read_text() == OVERVIEW
            candidate = subprocess.run(
                [launch, "validate-proposal", "--approve", report["approval"], str(project), "--",
                 "python3", "-I", "-c",
                 "from pathlib import Path; assert Path('overview.txt').read_text() == 'Updated overview.\\n'; "
                 "Path('generated.txt').write_text('isolated')"],
                input=json.dumps(report["proposal"]), capture_output=True, text=True, timeout=100,
            )
            assert candidate.returncode == 0, candidate.stderr
            candidate_report = json.loads(candidate.stdout)
            assert candidate_report["exit_code"] == 0 and not candidate_report["published"]
            assert not (project / "generated.txt").exists()
            assert subprocess.check_output([*git, "for-each-ref", "refs/heads/cli-open/"]) == b""
            assert subprocess.check_output([*git, "status", "--porcelain"]) == b""
            applied = subprocess.run(
                [launch, "apply-workspace", str(project), "--approve", report["approval"]],
                input=json.dumps(report["proposal"]), capture_output=True, text=True, timeout=45,
            )
            assert applied.returncode == 0, applied.stderr
            commit = json.loads(applied.stdout)["commit"]
            assert subprocess.check_output([*git, "rev-parse", commit + "^{tree}"]).decode().strip() == candidate_report["tree"]
            assert subprocess.check_output([*git, "show", f"{commit}:overview.txt"]) == b"Updated overview.\n"
            assert subprocess.check_output([*git, "show", f"{commit}:nested/allowed.txt"]) == b"Updated marker.\n"
            assert (project / "nested/allowed.txt").read_text() == MARKER + "\n"
            validate = [launch, "validate-review", "--approve", report["approval"]]
            host_only = root / "host-only.txt"
            host_only.write_text("private synthetic file")
            check = (
                "import pathlib,sys; "
                "assert pathlib.Path('overview.txt').read_text() == 'Updated overview.\\n'; "
                "assert not pathlib.Path(sys.argv[1]).exists(); "
                "pathlib.Path('built.txt').write_text('isolated fixture'); "
                "print('x' * 200000); print('reviewed validation passed')"
            )
            checked = subprocess.run([*validate, str(project), "--", "python3", "-I", "-c", check, str(host_only)],
                                     capture_output=True, text=True, timeout=55)
            assert checked.returncode == 0, checked.stderr
            validation = json.loads(checked.stdout)
            assert validation["commit"] == commit and "reviewed validation passed" in validation["output"]
            assert validation["log"]["omitted_bytes"] > 0 and validation["exit_code"] == 0
            assert not (project / "built.txt").exists()
            timed = subprocess.run([*validate, "--seconds", "1", str(project), "--", "sleep", "10"],
                                   capture_output=True, text=True, timeout=8)
            assert timed.returncode == 1 and not timed.stdout
        finally:
            server.shutdown()
            thread.join()
    print("PASS scoped project task: native search and read, two-file publication and bounded reviewed validation")


if __name__ == "__main__":
    main()
