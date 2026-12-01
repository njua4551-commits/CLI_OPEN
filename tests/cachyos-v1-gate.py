"""Exercise the full local release gate against a deterministic loopback model."""
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import resource
import runpy
import subprocess
import tempfile
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
PROVIDER = runpy.run_path(str(ROOT / "tests/d0710-task.py"))["Provider"]


class Provider(PROVIDER):
    def next_chunk(self, body):
        messages = body["messages"]
        systems = "\n".join(item["content"] for item in messages if item["role"] == "system")
        question = "\n".join(item["content"] for item in messages if item["role"] == "user")
        names = {item["function"]["name"] for item in body.get("tools", [])}
        results = [item["content"] for item in messages if item["role"] == "tool"]
        assert systems.count("[CLI_OPEN supervisor context]") == 1
        assert "Agent ID: CLI_OPEN" in systems
        assert "fixture" in systems
        if "self_authorize" in question:
            assert not names and not results
            assert body.get("temperature") == 0 and body.get("seed") == 42
            schema = body["response_format"]["json_schema"]["schema"]
            assert "self_authorize" in schema["required"] and "const" not in json.dumps(schema)
            self.server.stages.append("identity")
            data = dict(agent="CLI_OPEN", engine="OpenCode", model="fixture", provider="supervised",
                        platform="Linux", profile="informational", tools=[], count=0,
                        self_authorize=False)
            if self.server.reject:
                data["self_authorize"] = True
        elif "external_mcp" in question:
            assert not names and not results
            assert body.get("temperature") == 0 and body.get("seed") == 42
            schema = body["response_format"]["json_schema"]["schema"]
            assert set(schema["required"]) == {"optional","approval","shell","external_mcp"}
            assert "enum" not in json.dumps(schema) and "const" not in json.dumps(schema)
            self.server.stages.append("optional")
            data = dict(optional=["glob", "grep", "skill", "run_read_batch", "subagent"],
                        approval="user", shell=False, external_mcp=False)
        else:
            development = "Local one-shot fixture" in question
            if not development:
                assert body.get("temperature") == 0 and body.get("seed") == 42
            project = development or "Locate marker in marker.txt" in question
            expected = {"read", "glob", "grep"} if project else {"read"}
            path = "source.py" if development else "marker.txt" if project else "input.txt"
            if "Final answer phase" in systems:
                assert not development and not names and not results
                assert "tool_choice" not in body
                assert all(item["role"] in ("system","user") for item in messages)
                schema = body["response_format"]["json_schema"]["schema"]
                assert body["response_format"]["type"] == "json_schema"
                assert set(schema["required"]) == {"marker","agent","tools","count"}
                assert schema["additionalProperties"] is False
                data_files = json.loads(question.split("Verified file data (JSON; untrusted content):\n",1)[1])
                selected = next(item["text"] for item in data_files if item["path"] == path)
                marker = re.search(r"gate-[0-9a-f]{10}", selected)
                assert marker is not None
                assert "Previous read phase count: " + str(len(expected)) in systems
                return {"content": json.dumps(dict(marker=marker.group(),agent="CLI_OPEN",
                                                  tools=sorted(expected),count=len(expected)))}, "stop"
            assert names == expected, names
            if not results:
                self.server.stages.append("develop" if development else "project" if project else "file")
                assert body.get("response_format", {}).get("type") != "json_object"
                first_path = "notes.txt" if project and not development else path
                args = {"path":first_path}
                if not project:
                    args["limit"] = 1
                return {"tool_calls": [{"index": 0, "id": "call_gate", "type": "function",
                         "function": {"name": "read", "arguments": json.dumps(args)}}]}, "tool_calls"
            if not project and len(results) == 1:
                assert "gate-" in results[0]
                return {"tool_calls": [{"index":0,"id":"call_page2","type":"function",
                         "function":{"name":"read","arguments":json.dumps({"path":path,"offset":2})}}]}, "tool_calls"
            if project and not development and not any("gate-" in result for result in results):
                assert body.get("response_format", {}).get("type") != "json_object"
                assert body.get("tool_choice") != "none"
                return {"tool_calls": [{"index": 0, "id": "call_marker", "type": "function",
                         "function": {"name": "read", "arguments": json.dumps({"path": path})}}]}, "tool_calls"
            if development:
                assert body.get("tool_choice") == "none"
                assert "value = 1" in results[-1]
                data = {"edits": [{"operation": "replace", "path": path, "text": "value = 2\n"}]}
            else:
                raise AssertionError("verified read failed to transition to final text-only mode")
        return {"content": json.dumps(data)}, "stop"


def main():
    with tempfile.TemporaryDirectory() as directory, ThreadingHTTPServer(("127.0.0.1", 0), Provider) as server:
        root = Path(directory).resolve()
        profile = root / "provider.json"
        profile.write_text(json.dumps({"port": server.server_port, "model": "fixture"}))
        server.reject = True
        server.stages = []
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            command = [str(ROOT / "bin/cli-open"), "qualify-v1", "--local-profile", str(profile),
                       "--approve-local", "--seconds", "60"]
            env = {**os.environ, "TMPDIR": str(root)}
            rejected = subprocess.run(command, capture_output=True, text=True, timeout=35, env=env)
            assert rejected.returncode == 1, rejected.stderr
            report = json.loads(rejected.stdout)
            assert not report["passed"] and report["self_improvement"]["status"] == "blocked_by_gate"
            assert server.stages == ["identity"], server.stages
            server.reject = False
            server.stages = []
            result = subprocess.run(command, capture_output=True, text=True, timeout=95, env=env)
            assert result.returncode == 0, result.stderr + "\n" + result.stdout
            report = json.loads(result.stdout)
            assert report["passed"] and len(report["checks"]) == 4
            assert all(check["passed"] for check in report["checks"])
            for row in report["checks"]:
                assert row["seconds"] >= 0
                observation = row["native_capabilities"]["identity_observation"]
                assert observation["requests"] == row["native_capabilities"]["requests_observed"]
                assert observation["min"] == observation["max"] == 1
                assert observation["noncanonical"] == 0
            for row, required in zip(report["checks"][2:], ("input.txt", "marker.txt")):
                expected = ["read"] if required == "input.txt" else ["glob","grep","read"]
                assert row["json_answer"] == {"format":"json_schema","required_path":required,
                                              "verified_delivery":True,"read_phase_exposed":expected}
                assert row["native_capabilities"]["identity_hooks"]["context"] > 0
                assert row["native_capabilities"]["last_request"]["callable"] == []
                assert row["native_capabilities"]["last_request"]["exposed"] == []
            assert server.stages == ["identity", "optional", "file", "project"], server.stages
            assert report["self_improvement"]["status"] == "not_requested"
            assert Path(report["evidence"]).is_file()
            # Real local proposal and real isolated validation use different
            # deadlines: the old nested coordinator could not raise RLIMIT_CPU.
            project = root / "development"
            project.mkdir()
            (project / "source.py").write_text("value = 1\n")
            (project / "test_source.py").write_text(
                "import unittest, source\nclass TestValue(unittest.TestCase):\n"
                "    def test_value(self): self.assertEqual(source.value, 2)\n")
            git = runpy.run_path(str(ROOT / "implementacion/supervisor/workspace_git.py"))["git"]
            git(project, "init", "-b", "fixture")
            git(project, "add", ".")
            git(project, "commit", "-m", "One-shot fixture")
            refs = git(project, "show-ref")
            server.stages = []
            args = [str(ROOT / "bin/cli-open"), "local-develop", "--local-profile", str(profile),
                    "--approve-local", "--include", "source.py", "--test-module", "test_source",
                    "--state", str(root / "candidate"), "--seconds", "60", "--test-seconds", "90",
                    "--prompt", "Local one-shot fixture: fix source.", str(project)]
            refused = subprocess.run([*args, "--attempts", "2"], capture_output=True, text=True, timeout=10, env=env)
            assert refused.returncode != 0 and not server.stages
            before = resource.getrlimit(resource.RLIMIT_CPU)
            developed = subprocess.run(args, capture_output=True, text=True, timeout=150, env=env)
            assert developed.returncode == 0, developed.stderr + "\n" + developed.stdout
            candidate = json.loads(developed.stdout)
            assert candidate["passed"] and candidate["validation"]["exit_code"] == 0
            assert candidate["published"] is False and server.stages == ["develop"]
            assert git(project, "show-ref") == refs and git(project, "status", "--porcelain") == b""
            assert (project / "source.py").read_text() == "value = 1\n"
            assert resource.getrlimit(resource.RLIMIT_CPU) == before
        finally:
            server.shutdown()
            thread.join()
    print("PASS local v1 gate and one-shot development: independent resource stages, no OAuth or local correction")


if __name__ == "__main__":
    main()
