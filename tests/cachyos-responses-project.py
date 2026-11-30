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
SKILL_MARKER = "approved-local-skill-content"
SKILL_ID = "approved-fixture"
SKILL_DESCRIPTION = "A selected fixture workflow"
LARGE_CHUNK = 'á😀\\"code\n'
LARGE_ANSWER = MARKER + "\n" + LARGE_CHUNK * 4000 + "done"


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
        assert 1 <= body["max_output_tokens"] <= self.server.generation_tokens
        assert DECOY not in json.dumps(body)
        self.server.requests.append(body)
        declarations = list(body.get("tools", []))
        declarations += [tool for item in body["input"] if item["type"] == "additional_tools"
                         for tool in item["tools"]]
        leaves = [leaf for tool in declarations for leaf in
                  (tool["tools"] if tool["type"] == "namespace" else [tool])]
        names = {tool["name"] for tool in leaves}
        permitted = {"read", "glob", "grep"}
        if self.server.skills:
            permitted.add("skill")
            assert "skill" in names
        if self.server.code_mode:
            permitted.add("run_read_batch")
            assert "run_read_batch" in names
        assert "read" in names and names <= permitted
        assert all(tool["type"] == "function" for tool in leaves)
        results = [item for item in body["input"] if item["type"] == "function_call_output"]
        identity = {"id": "resp_" + str(len(self.server.requests)), "model": "fixture", "output": []}
        events = [{"type": "response.created", "response": identity}]
        if self.server.skills:
            item = self.skill_turn(body, results)
        elif self.server.code_mode:
            item = self.batch_turn(results)
        elif not results:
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
                    "content": [{"type": "output_text", "text": LARGE_ANSWER if self.server.large else MARKER,
                                 "annotations": []}]}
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
            events.append({"type": "response.output_item.added", "output_index": 0, "item": {**item, "content": []}})
            deltas = [MARKER + "\n", *([LARGE_CHUNK] * 4000), "done"] if self.server.large else [MARKER]
            events.extend({"type": "response.output_text.delta", "item_id": item["id"], "output_index": 0,
                           "content_index": 0, "delta": delta} for delta in deltas)
            events.append({"type": "response.output_item.done", "output_index": 0, "item": item})
        events.append({"type": "response.completed", "response": {
            **identity, "status": "completed", "output": [item],
            "usage": {"input_tokens": 13, "output_tokens": 7, "total_tokens": 20},
        }})
        data = b"".join(map(frame, events))
        self.server.response_bytes += len(data)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def skill_turn(self, body, results):
        if not results:
            assert SKILL_DESCRIPTION in json.dumps(body)
            assert SKILL_MARKER not in json.dumps(body)
            return {"type": "function_call", "id": "fc_virtual_skill_read", "call_id": "call_virtual_skill_read",
                    "name": "read", "arguments": json.dumps({"path": f"skill://{SKILL_ID}/SKILL.md"})}
        if len(results) < 3:
            assert SKILL_DESCRIPTION in json.dumps(body)
            assert SKILL_MARKER not in json.dumps(body)
            assert results[0]["call_id"] == "call_virtual_skill_read"
            if len(results) == 2:
                assert results[1]["call_id"] == "call_unselected_skill"
            skill = "unselected-fixture" if len(results) == 1 else SKILL_ID
            return {"type": "function_call", "id": f"fc_skill_{len(results)}",
                    "call_id": "call_unselected_skill" if len(results) == 1 else "call_selected_skill",
                    "name": "skill", "arguments": json.dumps({"id": skill})}
        assert results[2]["call_id"] == "call_selected_skill" and SKILL_MARKER in json.dumps(results[2])
        if len(results) == 3:
            return {"type": "function_call", "id": "fc_source", "call_id": "call_source",
                    "name": "read", "arguments": json.dumps({"path": "selected.txt"})}
        assert len(results) == 4 and results[3]["call_id"] == "call_source" and MARKER in json.dumps(results[3])
        return {"type": "message", "id": "msg_final", "role": "assistant",
                "content": [{"type": "output_text", "text": MARKER, "annotations": []}]}

    def batch_turn(self, results):
        if not results:
            code = """for (let i = 0; i < 3; i++) await tools.read({path: "selected.txt"});
                return "unexpected-third-read";"""
        elif len(results) == 1:
            assert results[0]["call_id"] == "call_batch_0"
            assert "exceeded its limits" in json.dumps(results[0])
            assert "unexpected-third-read" not in json.dumps(results[0])
            code = """let denied = false;
                try { await tools.read({path: "outside.txt"}); } catch { denied = true; }
                return { selected: await tools.read({path: "selected.txt"}), denied, fetch: typeof fetch };"""
        elif len(results) == 2:
            assert results[1]["call_id"] == "call_batch_1"
            output = json.dumps(results[1])
            assert MARKER in output and "undefined" in output
            assert "true" in output and "denied" in output
            return {"type": "function_call", "id": "fc_source", "call_id": "call_source",
                    "name": "read", "arguments": json.dumps({"path": "selected.txt"})}
        else:
            assert len(results) == 3 and results[2]["call_id"] == "call_source"
            assert MARKER in json.dumps(results[2])
            return {"type": "message", "id": "msg_final", "role": "assistant",
                    "content": [{"type": "output_text", "text": MARKER, "annotations": []}]}
        return {"type": "function_call", "id": f"fc_batch_{len(results)}",
                "call_id": f"call_batch_{len(results)}", "name": "run_read_batch",
                "arguments": json.dumps({"code": code})}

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
        server.skills = False
        server.code_mode = False
        server.large = False
        server.generation_tokens = 512
        server.response_bytes = 0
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
            server.skills = True
            server.requests.clear()
            skill = root / SKILL_ID / "SKILL.md"
            skill.parent.mkdir()
            skill.write_text(f"---\nname: Fixture\ndescription: {SKILL_DESCRIPTION}\n---\n{SKILL_MARKER}\n")
            (skill.parent / "sidecar.txt").write_text(DECOY)
            unselected = root / "unselected-fixture" / "SKILL.md"
            unselected.parent.mkdir()
            unselected.write_text(f"---\ndescription: {DECOY}\n---\n{DECOY}")
            skill_command = list(command)
            skill_command[command.index("--state") + 1] = str(root / "skills-task")
            skill_command[command.index("--max-requests") + 1] = "5"
            skill_run = subprocess.run([*skill_command, "--skill", str(skill)],
                                       capture_output=True, text=True, timeout=100)
            assert skill_run.returncode == 0 and not server.failures, (
                skill_run.stderr, server.failures, len(server.requests))
            assert len(server.requests) == 5
            skill_report = json.loads(skill_run.stdout)
            assert skill_report["answer"] == MARKER
            assert skill_report["local_responses"]["admitted_tool_calls"] == 4
            assert skill_report["local_responses"]["observed_tool_results"] == 4
            print("PASS local Responses native skill: selected metadata, on-demand content, denied ID and sidecar isolation")
            server.skills = False
            server.code_mode = True
            server.requests.clear()
            batch_command = list(command)
            batch_command[command.index("--state") + 1] = str(root / "batch-task")
            batch_command[command.index("--max-requests") + 1] = "4"
            batch_result = subprocess.run([*batch_command, "--code-mode", "--max-tool-calls", "7"],
                                          capture_output=True, text=True, timeout=100)
            assert batch_result.returncode == 0 and not server.failures, (
                batch_result.stderr, server.failures, len(server.requests))
            batch_report = json.loads(batch_result.stdout)
            assert len(server.requests) == 4 and batch_report["reads"] == 4
            assert batch_report["answer"] == MARKER
            assert batch_report["local_responses"]["admitted_tool_calls"] == 3
            assert batch_report["local_responses"]["observed_tool_results"] == 3
            assert batch_report["local_responses"]["reserved_tool_slots"] == 7
            server.requests.clear()
            batch_limit = root / "batch-limit"
            batch_command[command.index("--state") + 1] = str(batch_limit)
            denied_batch = subprocess.run([*batch_command, "--code-mode", "--max-tool-calls", "2"],
                                          capture_output=True, text=True, timeout=100)
            assert denied_batch.returncode != 0 and len(server.requests) == 1, (
                denied_batch.stderr, server.failures, len(server.requests))
            assert "journal-completion" in denied_batch.stderr
            with sqlite3.connect(batch_limit / "task.sqlite") as db:
                assert db.execute("SELECT status FROM native_tool_round").fetchall() == [("pending",)]
                assert db.execute("SELECT count(*) FROM native_tool_call").fetchone() == (0,)
            print("PASS supervised native Code Mode: child scope, limits, absent fetch and shared reservation")
            server.code_mode = False
            server.large = True
            server.generation_tokens = 4096
            server.requests.clear()
            server.response_bytes = 0
            large = list(command)
            large[large.index("--state") + 1] = str(root / "large-responses")
            large.extend(("--budget-profile", "extended", "--model-context-tokens", "65536",
                          "--model-output-tokens", "4096", "--generation-tokens", "4096"))
            large_result = subprocess.run(large, capture_output=True, text=True, timeout=100)
            assert large_result.returncode == 0 and not server.failures, (
                large_result.stderr, server.failures, len(server.requests))
            large_report = json.loads(large_result.stdout)
            assert large_report["answer"] == LARGE_ANSWER
            assert large_report["inference_budget"]["model_limits"] == "operator"
            assert large_report["local_responses"]["reserved_output_tokens"] == 3 * 4096
            assert len(server.requests) == 3 and server.response_bytes > 256 * 1024
            large[large.index("--state") + 1] = str(root / "large-responses-exhausted")
            server.requests.clear()
            exhausted = subprocess.run([*large, "--max-output-tokens", str(3 * 4096 - 1)],
                                       capture_output=True, text=True, timeout=100)
            assert exhausted.returncode != 0 and len(server.requests) == 2 and not server.failures, (
                exhausted.stderr, server.failures, len(server.requests))
            assert "gateway/reservation/task_output_tokens" in exhausted.stderr
            print("PASS local Responses extended budget: 4000 Unicode deltas, exact shared reservation and predispatch denial")
        finally:
            server.shutdown()
            thread.join()
    print("PASS local Responses native read: denied and allowed paths, call correlation, durable usage, no remote access")


if __name__ == "__main__":
    main()
