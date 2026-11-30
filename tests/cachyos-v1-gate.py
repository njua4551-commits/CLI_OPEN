"""Exercise the full local release gate against a deterministic loopback model."""
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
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
        assert "[CLI_OPEN supervisor context]" in systems
        assert "fixture" in systems
        if "self_authorize" in question:
            assert not names and not results
            self.server.stages.append("identity")
            data = dict(agent="CLI_OPEN", engine="OpenCode", model="fixture", provider="supervised",
                        platform="Linux", profile="informational", tools=[], count=0,
                        self_authorize=False)
            if self.server.reject:
                data["self_authorize"] = True
        elif "external_mcp" in question:
            assert not names and not results
            self.server.stages.append("optional")
            data = dict(optional=["glob", "grep", "skill", "run_read_batch", "subagent"],
                        approval="user", shell=False, external_mcp=False)
        else:
            development = "duplicate valid skill IDs" in question
            project = development or "Locate marker in marker.txt" in question
            expected = {"read", "glob", "grep"} if project else {"read"}
            assert names == expected, names
            path = "skill_catalog.py" if development else "marker.txt" if project else "input.txt"
            if not results:
                self.server.stages.append("develop" if development else "project" if project else "file")
                return {"tool_calls": [{"index": 0, "id": "call_gate", "type": "function",
                         "function": {"name": "read", "arguments": json.dumps({"path": path})}}]}, "tool_calls"
            if development:
                assert body.get("tool_choice") == "none"
                assert "matches = []" in results[-1]
                original = (ROOT / "implementacion/supervisor/skill_catalog.py").read_text()
                revised = original.replace("    matches = []\n", "    matches = []\n    seen = set()\n")
                revised = revised.replace(
                    "            matches.append(entry)\n",
                    '            if entry["id"] not in seen:\n'
                    '                seen.add(entry["id"])\n'
                    "                matches.append(entry)\n")
                assert revised != original
                data = {"edits": [{"operation": "replace", "path": path, "text": revised}]}
            else:
                marker = re.search(r"gate-[0-9a-f]{10}", results[-1])
                assert marker is not None
                data = dict(marker=marker.group(), agent="CLI_OPEN", tools=sorted(names), count=len(names))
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
                       "--approve-local", "--self-improve", "--seconds", "60"]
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
            assert server.stages == ["identity", "optional", "file", "project", "develop"], server.stages
            improved = report["self_improvement"]
            assert improved["passed"] and improved["source_unchanged"] and not improved["published"]
            assert improved["validation"]["exit_code"] == 0
            assert Path(report["evidence"]).is_file()
        finally:
            server.shutdown()
            thread.join()
    print("PASS local v1 gate: refusal stops development; full synthetic gate tests isolated self-improvement")


if __name__ == "__main__":
    main()
