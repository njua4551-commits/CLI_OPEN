"""Compare the same deterministic one-read turn in OpenCode and CLI_OPEN."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import runpy
import secrets
import signal
import socket
import sqlite3
import subprocess
import sys
import tempfile
from threading import Event, Thread
import time

ROOT = Path(__file__).resolve().parents[1]
fixture = runpy.run_path(str(ROOT / "tests/d0710-task.py"))
processes = runpy.run_path(str(ROOT / "tests/fase6-d07-restart.py"))
MARKER = fixture["MARKER"]
PROMPT = "Read input.txt and report the contents."


class MeteredProvider(fixture["Provider"]):
    def do_POST(self):
        super().do_POST()
        if self.server.interrupt and self.server.waiting.is_set():
            self.server.reply_sent.set()

    def observe_request(self, raw, body):
        tools = body.get("tools") or []
        schemas = json.dumps(tools, ensure_ascii=False, separators=(",", ":")) if tools else ""
        self.server.requests.append((time.monotonic(), len(raw), estimate(raw.decode()),
                                     len(schemas.encode("utf-8")), estimate(schemas)))
        for message in body["messages"]:
            if message["role"] == "tool":
                self.server.results[message["tool_call_id"]] = message["content"]

    def next_chunk(self, body):
        if self.server.interrupt and any(message["role"] == "tool" for message in body["messages"]):
            self.server.waiting.set()
            assert self.server.release_reply.wait(15)
            return {"content": "Read confirmed."}, "stop"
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


def trace_events(stderr):
    """Extract the supervisor's fixed startup trace lines from captured stderr."""
    events = []
    for line in stderr.decode(errors="replace").splitlines():
        if not line.startswith("CLI_OPEN_SDK_TRACE "):
            continue
        payload = json.loads(line.removeprefix("CLI_OPEN_SDK_TRACE "))
        assert set(payload) == {"event", "pid", "ms"}, "unexpected startup trace fields"
        events.append(payload)
    return events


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


def query(path, statement):
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        return db.execute(statement).fetchone()


def recover_read(options, command, env, root, workspace, server, trial_start):
    wait = processes["wait_until"]
    native_profile = options.profile == "native"
    state = root if native_profile else root / "task"
    database = state / "native.sqlite"
    server.interrupt = True
    with subprocess.Popen(command, cwd=workspace, env=env, stdout=subprocess.DEVNULL) as owner:
        try:
            assert server.waiting.wait(25), "provider did not receive the original read result"
            assert query(database, "SELECT time_suspended IS NOT NULL FROM session_v2") == (1,)
            tracked = processes["descendants"](owner.pid)
            marker = b"serve\0--stdio\0" if native_profile else b"/task_run.ts\0"
            hosts = [pid for pid in tracked if marker in Path(f"/proc/{pid}/cmdline").read_bytes()]
            assert len(hosts) == 1
            host = hosts[0]
            handle = os.pidfd_open(host)
            try:
                assert processes["processes"]()[host][1] == tracked[host]
                signal.pidfd_send_signal(handle, signal.SIGSTOP)
                wait(lambda: processes["processes"]()[host][2] == "T", 3, "native host did not stop")
                server.release_reply.set()
                assert server.reply_sent.wait(5), "provider did not send the held response"
                if not native_profile:
                    wait(lambda: query(state / "task.sqlite",
                                       "SELECT NOT EXISTS(SELECT 1 FROM operation WHERE status != 'complete')") == (1,),
                         5, "gateway did not finish the original operation")
                if native_profile:
                    signal.pidfd_send_signal(handle, signal.SIGKILL)
                owner.send_signal(signal.SIGKILL if native_profile else signal.SIGTERM)
                owner.wait(timeout=5)
            finally:
                current = processes["processes"]().get(host)
                if current and current[1] == tracked[host] and current[2] == "T":
                    signal.pidfd_send_signal(handle, signal.SIGCONT)
                os.close(handle)
        finally:
            server.release_reply.set()
            if owner.poll() is None:
                owner.kill()
    recovery_stderr = b""
    supervisor_limits = None
    identity, suspended = query(database, "SELECT id, time_suspended IS NOT NULL FROM session_v2")
    assert suspended
    server.interrupt = False
    original_requests = len(server.requests)
    started = time.monotonic()
    if native_profile:
        # Restart continuity belongs to the managed server, not to the foreground
        # `serve` command, so recover through the service mode on a free port.
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            free_port = probe.getsockname()[1]
        recovery_command = [options.cli, "serve", "--service", "--hostname", "127.0.0.1",
                            "--port", str(free_port)]
        with subprocess.Popen(recovery_command, cwd=workspace, env={**env, "OPENCODE_PASSWORD": "synthetic"},
                              stdout=subprocess.DEVNULL) as recovery:
            try:
                wait(lambda: query(database, "SELECT time_suspended, idle_outcome FROM session_v2")
                     == (None, "succeeded"), 25, "native restart did not complete")
            finally:
                recovery.terminate()
                try:
                    recovery.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    recovery.kill()
    else:
        completed = subprocess.run([*command, "--recover"], cwd=workspace, env=env, timeout=35,
                                   capture_output=True)
        assert completed.returncode == 0, completed.stderr.decode(errors="replace")
        report = json.loads(completed.stdout)
        recovery_stderr = completed.stderr
        supervisor_limits = report.get("resource_limits")
        assert MARKER in report["result"]
    assert query(database, "SELECT id, time_suspended, idle_outcome FROM session_v2") == (identity, None, "succeeded")
    assert len(server.requests) > original_requests, "restart did not continue the original turn"
    return {"recovery_seconds": round(time.monotonic() - started, 3),
            "recovery_start_seconds": round(started - trial_start, 3),
            "sdk_trace": trace_events(recovery_stderr),
            "resource_limits": supervisor_limits}


def trial(options):
    with tempfile.TemporaryDirectory() as directory, ThreadingHTTPServer(("127.0.0.1", 0), MeteredProvider) as server:
        root = Path(directory)
        workspace = root / "workspace"
        workspace.mkdir()
        source = workspace / "input.txt"
        source.write_text(MARKER + "\n")
        server.requests, server.results, server.stall, server.observed = [], {}, False, False
        server.cancel = options.cancel
        server.interrupt = False
        server.waiting, server.disconnected = Event(), Event()
        server.release_reply, server.reply_sent = Event(), Event()
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            if options.profile == "native":
                command, env = native(root, server.server_port, options.cli, options.named)
            else:
                env = {"PATH": "/usr/bin:/bin", "HOME": str(root),
                       "CLI_OPEN_TASK_RECOVERY_TOKEN": secrets.token_urlsafe(32)}
                for name in ("CLI_OPEN_TASK_ADAPTIVE", "CLI_OPEN_TASK_CONCURRENCY",
                             "CLI_OPEN_TASK_RSS_BYTES"):
                    if name in os.environ:
                        env[name] = os.environ[name]
                command = [sys.executable, "-I", "-B", str(ROOT / "implementacion/supervisor"),
                           "run-read-task", str(source), "--state", str(root / "task"), "--identity", "read_measure",
                           "--port", str(server.server_port), "--model", "fixture"]
                if options.startup_trace:
                    command.append("--startup-trace")
                if options.admission_wait:
                    command.extend(("--admission-wait", str(options.admission_wait)))
            start = time.monotonic()
            cancellation = {}
            trace = []
            resource_limits = None
            if options.recover:
                cancellation = recover_read(options, command, env, root, workspace, server, start)
            elif options.cancel:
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
                completed = subprocess.run(command, cwd=workspace, env=env, timeout=40, capture_output=True)
                if (options.batch == "parallel" and env.get("CLI_OPEN_TASK_ADAPTIVE") == "1"
                        and completed.returncode == 1 and not completed.stdout
                        and completed.stderr.strip() == b"host supervised task concurrency is saturated"):
                    assert not server.requests
                    print(json.dumps({"read_profile": options.profile, "admission_rejected": True,
                                      "completion_seconds": round(time.monotonic() - start, 3),
                                      "provider_requests": 0}))
                    return
                assert completed.returncode == 0, completed.stderr.decode(errors="replace")
                result = completed.stdout
                trace = trace_events(completed.stderr)
                if options.profile == "supervised":
                    try:
                        supervisor_report = json.loads(result)
                    except ValueError as error:
                        raise AssertionError(f"unexpected supervisor output: {result!r}") from error
                    resource_limits = supervisor_report.get("resource_limits")
                assert MARKER.encode() in result and server.observed
            elapsed = time.monotonic() - start
            # Recovery replays the interrupted turn, so the same read can be observed
            # again after the restart. Keep the strict single-result check elsewhere.
            if options.recover:
                assert server.results and all(MARKER in value for value in server.results.values())
            else:
                assert len(server.results) == 1 and MARKER in next(iter(server.results.values()))
            print(json.dumps({"read_profile": options.profile, "time_to_first_request_seconds":
                              round(server.requests[0][0] - start, 3), "completion_seconds": round(elapsed, 3),
                              "provider_requests": len(server.requests), "tool_calls": len(server.results),
                              "request_json_bytes": sum(row[1] for row in server.requests),
                              "request_json_token_estimate": sum(row[2] for row in server.requests),
                              "tool_schema_json_bytes": sum(row[3] for row in server.requests),
                              "tool_schema_json_token_estimate": sum(row[4] for row in server.requests),
                              "tool_output_token_estimate": sum(map(estimate, server.results.values())),
                              "actual_usage": None, "sdk_trace": trace or cancellation.pop("sdk_trace", []),
                              "resource_limits": cancellation.pop("resource_limits", resource_limits),
                              **cancellation}))
        finally:
            server.shutdown()
            worker.join()
    print("PASS equivalent one-read workload")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=("native", "supervised"))
    parser.add_argument("--cli")
    interruption = parser.add_mutually_exclusive_group()
    interruption.add_argument("--cancel", action="store_true")
    interruption.add_argument("--recover", action="store_true")
    parser.add_argument("--named", action="store_true", help="Use the same local title as the supervised profile")
    parser.add_argument("--batch", choices=("single", "serial", "parallel"), default="single")
    parser.add_argument("--startup-trace", action="store_true",
                        help="Request the supervisor's fixed SDK startup trace")
    parser.add_argument("--admission-wait", type=int, choices=range(61), default=0,
                        help="Bounded wait for supervised admission")
    options = parser.parse_args()
    if options.admission_wait and (options.profile != "supervised" or options.cancel or options.recover):
        parser.error("admission wait is for fresh supervised tasks")
    if options.profile == "native" and not options.cli:
        parser.error("native requires the pinned CLI path")
    if options.profile == "native" and options.startup_trace:
        parser.error("startup tracing applies to the supervised profile")
    if options.batch != "single" and (options.cancel or options.recover):
        parser.error("batch measurement requires fresh reads")
    MeteredProvider.authorization = "Bearer synthetic" if options.profile == "native" else None
    if options.batch == "parallel":
        with ThreadPoolExecutor(max_workers=2) as workers:
            results = [workers.submit(trial, options) for _ in range(2)]
            for result in results:
                result.result()
    else:
        for _ in range(2 if options.batch == "serial" else 1):
            trial(options)


if __name__ == "__main__":
    main()
