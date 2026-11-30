"""Exercise the native synthetic MCP receipt profile via the production supervisor."""
from contextlib import closing, contextmanager
import fcntl
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import runpy
import secrets
import signal
import sqlite3
import subprocess
import sys
import tempfile
from threading import Event, Thread
import time

ROOT = Path(__file__).resolve().parents[1]
read_fixture = runpy.run_path(str(ROOT / "tests/d0710-task.py"))
processes = runpy.run_path(str(ROOT / "tests/fase6-d07-restart.py"))
MARKER = read_fixture["MARKER"]


class Provider(read_fixture["Provider"]):
    def next_chunk(self, body):
        self.server.requests += 1
        results = [message["content"] for message in body["messages"] if message["role"] == "tool"]
        calls = sum("Synthetic append completed." in entry for entry in results)
        tools = {item["function"]["name"] for item in body.get("tools", [])}
        if not tools or calls >= self.server.calls or any("probe_append" in result for result in results):
            return {"content": "Fixture complete."}, "stop"
        if results:
            assert MARKER in results[0]
        name = "read" if not results else "probe_append"
        if name == "probe_append" and self.server.denied and len(results) >= 2:
            return {"content": "Denial observed."}, "stop"
        args = {"path": "input.txt"} if name == "read" else self.server.args
        if name == "probe_append" and self.server.hold_dispatch:
            self.server.before_dispatch.set()
            assert self.server.release_dispatch.wait(15)
        call = {"index": 0, "id": "call_" + str(len(results)), "type": "function",
                "function": {"name": name, "arguments": json.dumps(args)}}
        return {"tool_calls": [call, {**call, "index": 1}]
                if name == "probe_append" and self.server.duplicate else [call]}, "tool_calls"


def rows(path, statement):
    with closing(sqlite3.connect(path, timeout=0.1)) as db:
        return db.execute(statement).fetchall()


def checked_interrupt(command, env, state, after_effect, server):
    ledger = state / "task.sqlite"
    effects = state / "effects/effects.sqlite"
    wait = processes["wait_until"]
    server.hold_dispatch = True
    server.before_dispatch.clear()
    server.release_dispatch.clear()
    with subprocess.Popen(command, stdout=subprocess.PIPE, env=env) as supervisor:
        try:
            assert server.before_dispatch.wait(20), "provider did not reach MCP dispatch"
            with effects.open("rb") as receipt_file:
                fcntl.flock(receipt_file, fcntl.LOCK_EX)
                server.release_dispatch.set()

                def staged():
                    try:
                        return rows(effects, "SELECT committed FROM effect") == [(0,)]
                    except sqlite3.OperationalError:
                        return False

                wait(staged, 20, "isolated service did not reach the pre-effect lock")
                tracked = processes["descendants"](supervisor.pid)
                hosts = [pid for pid in tracked if b"/task_run.ts" in Path(f"/proc/{pid}/cmdline").read_bytes()]
                assert len(hosts) == 1 and len(tracked) >= 4, tracked
                with closing_fd(os.pidfd_open(hosts[0])) as process:
                    assert processes["processes"]()[hosts[0]][1] == tracked[hosts[0]]
                    signal.pidfd_send_signal(process, signal.SIGSTOP)
                wait(lambda: processes["processes"]()[hosts[0]][2] == "T", 3, "native host did not stop")
                original = rows(ledger, "SELECT * FROM operation ORDER BY id")
                task = rows(ledger, "SELECT * FROM task")
                assert original and all(row[3] == "complete" for row in original), original
                pending = rows(ledger, "SELECT id, nonce, status FROM mcp_operation")
                assert len(pending) == 1 and pending[0][2] == "pending", pending
                competitor = subprocess.run([*command, "--recover"], env=env, capture_output=True, timeout=5)
                assert competitor.returncode == 1 and not competitor.stdout
                if after_effect:
                    fcntl.flock(receipt_file, fcntl.LOCK_UN)
                    wait(lambda: rows(effects, "SELECT committed FROM effect") == [(1,)],
                         5, "service did not commit the effect")
                    assert rows(ledger, "SELECT id, nonce, status FROM mcp_operation") == pending
                supervisor.send_signal(signal.SIGTERM)
                assert supervisor.wait(timeout=5) == 143 and not supervisor.stdout.read()

                def cleaned():
                    current = processes["processes"]()
                    return all(pid not in current or current[pid][1] != started or current[pid][2] == "Z"
                               for pid, started in tracked.items())

                wait(cleaned, 5, "managed processes survived the supervisor")
        finally:
            server.hold_dispatch = False
            server.release_dispatch.set()
            if supervisor.poll() is None:
                supervisor.kill()
    assert rows(effects, "SELECT committed FROM effect") == [(int(after_effect),)]
    return pending, original, task


@contextmanager
def closing_fd(fd):
    try:
        yield fd
    finally:
        os.close(fd)


def main():
    with tempfile.TemporaryDirectory() as directory, ThreadingHTTPServer(("127.0.0.1", 0), Provider) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        server.calls, server.duplicate = 2, False
        server.hold_dispatch = False
        server.before_dispatch, server.release_dispatch = Event(), Event()
        server.requests = 0
        server.args = {}
        try:
            root = Path(directory)
            source = root / "source.txt"
            source.write_text(MARKER + "\n")
            env = {"PATH": "/usr/bin:/bin", "CLI_OPEN_TASK_RECOVERY_TOKEN": secrets.token_urlsafe(32)}

            def command(label, permission="allow"):
                return [sys.executable, "-I", "-B", str(ROOT / "implementacion/supervisor"),
                        "run-read-task", str(source), "--state", str(root / label), "--identity", label,
                        "--port", str(server.server_port), "--model", "fixture", "--seconds", "75",
                        "--synthetic-mcp", permission]

            for label in ("allow", "deny", "forged", "limited"):
                server.denied = label == "deny"
                server.args = {"operationId": "0" * 64, "nonce": "0" * 64} if label == "forged" else {}
                run = command(label, "deny" if server.denied else "allow")
                if label == "limited":
                    run += ["--max-mcp-calls", "1"]
                completed = subprocess.run(run, timeout=55, env=env, capture_output=True)
                if label == "limited":
                    assert completed.returncode == 1 and not completed.stdout, (completed.stdout, completed.stderr)
                else:
                    assert completed.returncode == 0, completed.stderr
                    report = json.loads(completed.stdout)
                    assert report["reads"] == 1 and MARKER in report["result"]
                operations = rows(root / label / "task.sqlite",
                                  "SELECT id, nonce, status FROM mcp_operation ORDER BY id")
                effects = rows(root / label / "effects/effects.sqlite", "SELECT id, nonce FROM effect ORDER BY id")
                if server.denied:
                    assert operations == effects == []
                else:
                    assert len(operations) == (1 if label == "limited" else 2), rows(root / label / "native.sqlite", """
                        SELECT json_extract(part.value, '$.name'), json_extract(part.value, '$.state')
                        FROM session_message, json_each(data, '$.content') AS part
                        WHERE json_extract(part.value, '$.type') = 'tool'
                    """)
                    assert [(operation, nonce, "complete") for operation, nonce in effects] == operations
                    assert all(operation != "0" * 64 and nonce != "0" * 64 for operation, nonce in effects)

            server.calls, server.denied, server.args = 1, False, {}
            server.duplicate = True
            repeated = subprocess.run(command("repeat"), env=env, capture_output=True, timeout=55)
            repeated_ops = rows(root / "repeat/task.sqlite", "SELECT call, authorization FROM mcp_operation")
            repeated_effects = rows(root / "repeat/effects/effects.sqlite", "SELECT committed FROM effect")
            assert repeated_ops in ([], [("call_1", "allow")]) and len(repeated_effects) <= len(repeated_ops)
            assert repeated.returncode == 1 or repeated_effects == [(1,)]
            server.duplicate = False
            for after_effect in (False, True):
                label = "after-effect" if after_effect else "before-effect"
                state = root / label
                ledger = state / "task.sqlite"
                native = state / "native.sqlite"
                effects = state / "effects/effects.sqlite"
                run = [*command(label), "--max-mcp-calls", "2"]
                pending, original, task = checked_interrupt(run, env, state, after_effect, server)
                recover = [*run, "--recover"]

                def reject(candidate=recover):
                    requests = server.requests
                    result = subprocess.run(candidate, env=env, capture_output=True, timeout=12)
                    assert result.returncode == 1 and not result.stdout
                    assert server.requests == requests
                    assert rows(ledger, "SELECT * FROM operation ORDER BY id") == original
                    assert rows(ledger, "SELECT id, nonce, status FROM mcp_operation") == pending
                    assert rows(native, "SELECT time_suspended IS NOT NULL FROM session_v2") == [(1,)]

                if not after_effect:
                    reject()
                    continue
                with closing(sqlite3.connect(effects)) as db, db:
                    db.execute("UPDATE effect SET nonce = ?", ("0" * 64,))
                reject()
                with closing(sqlite3.connect(effects)) as db, db:
                    db.execute("UPDATE effect SET nonce = ?", (pending[0][1],))
                denied = recover.copy()
                denied[denied.index("--synthetic-mcp") + 1] = "deny"
                reject(denied)
                changed_cap = recover.copy()
                changed_cap[changed_cap.index("--max-mcp-calls") + 1] = "3"
                reject(changed_cap)
                with closing(sqlite3.connect(native)) as db, db:
                    db.execute("UPDATE session_v2 SET permission = ?", (json.dumps(
                        [{"action": "probe_append", "resource": "*", "effect": "deny"}]),))
                reject()
                with closing(sqlite3.connect(native)) as db, db:
                    db.execute("UPDATE session_v2 SET permission = NULL")
                with closing(sqlite3.connect(ledger)) as db, db:
                    db.execute("UPDATE task SET started = started - 300, expires = expires - 300")
                reject()
                with closing(sqlite3.connect(ledger)) as db, db:
                    db.execute("UPDATE task SET started = ?, expires = ?", task[0][-3:-1])
                    db.executemany("INSERT INTO operation (input_bytes, output_limit, status) VALUES (1, 1, 'complete')",
                                   [()] * (task[0][1] - len(original)))
                exhausted = rows(ledger, "SELECT * FROM operation ORDER BY id")
                requests = server.requests
                blocked = subprocess.run(recover, env=env, capture_output=True, timeout=12)
                assert blocked.returncode == 1 and not blocked.stdout and server.requests == requests
                assert rows(ledger, "SELECT * FROM operation ORDER BY id") == exhausted
                assert rows(ledger, "SELECT id, nonce, status FROM mcp_operation") == pending
                with closing(sqlite3.connect(ledger)) as db, db:
                    db.execute("DELETE FROM operation WHERE id > ?", (original[-1][0],))
                started = time.monotonic()
                resumed = json.loads(subprocess.check_output(recover, env=env, timeout=40))
                print(json.dumps({"production_mcp_restart_seconds": round(time.monotonic() - started, 3)}))
                assert resumed["expires"] == task[0][-2] and MARKER in resumed["result"]
                assert rows(ledger, "SELECT * FROM task") == task
                assert rows(ledger, "SELECT * FROM operation ORDER BY id")[:len(original)] == original
                assert rows(ledger, "SELECT id, nonce, status FROM mcp_operation") == [
                    (pending[0][0], pending[0][1], "complete"),
                ]
                assert rows(effects, "SELECT id, nonce, committed FROM effect") == [(pending[0][0], pending[0][1], 1)]
        finally:
            server.shutdown()
            thread.join()
    print("PASS production MCP: native grants, receipt isolation, interruption, admission and reconciliation")


if __name__ == "__main__":
    main()
