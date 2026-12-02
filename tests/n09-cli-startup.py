"""Offline startup checks for the patched native stdio server and governed TUI."""
import argparse
import base64
from contextlib import closing
import errno
import fcntl
import hashlib
import json
import os
from pathlib import Path
import pty
import selectors
import signal
import sqlite3
import struct
import subprocess
import sys
import tempfile
import termios
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]


def server_startup(bun, sdk, home, project):
    host = home / "host.json"
    state = home / "family.db"
    profile = {"root": "ses_fixture", "location_digest": "a" * 64,
               "targets": [["fixture", "chat", "b" * 64]], "requests": 2,
               "input_bytes": 4096, "output_tokens": 128, "effects": 4,
               "seconds": 60, "create": True, "max_inflight": 4}
    descriptor = {"python": str(Path(sys.executable).resolve()),
                  "client": str(ROOT / "implementacion/native-integration/n09/owner.mjs"),
                  "script": str(ROOT / "implementacion/gateway/native_owner.py"),
                  "state": str(state), "profile": profile}
    fd = os.open(host, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as stream:
        json.dump(descriptor, stream)
    password = "fixture-only"
    env = {"PATH": "/usr/bin:/bin", "HOME": str(home), "CI": "true",
           "XDG_CONFIG_HOME": str(home / "config"), "XDG_DATA_HOME": str(home / "data"),
           "XDG_CACHE_HOME": str(home / "cache"), "OPENCODE_CONFIG_DIR": str(home / "config"),
           "OPENCODE_CONFIG_PROJECT_DISABLE": "1", "OPENCODE_DISABLE_MODELS_FETCH": "1",
           "OPENCODE_DISABLE_FILEWATCHER": "1", "OPENCODE_DISABLE_FFF": "1",
           "OPENCODE_PASSWORD": password, "CLI_OPEN_N09_PROFILE": str(host)}
    (home / "config").mkdir()
    args = [str(bun), "--preload", "@opentui/solid/preload",
            str(sdk / "packages/cli/src/index.ts"), "serve", "--stdio", "--port", "0"]
    with tempfile.TemporaryFile() as log, subprocess.Popen(
        args, cwd=sdk / "packages/cli", env=env, stdin=subprocess.PIPE,
        stdout=subprocess.PIPE, stderr=log, start_new_session=True,
    ) as process:
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(process.stdout, selectors.EVENT_READ)
                if not selector.select(45):
                    raise AssertionError("N09 private source CLI did not report readiness")
                ready = json.loads(process.stdout.readline())
            url = urlsplit(ready["url"])
            if url.scheme != "http" or url.hostname != "127.0.0.1" or not url.port:
                raise AssertionError("N09 source CLI did not bind a private loopback server")
            if not state.is_file():
                raise AssertionError("N09 source CLI did not open durable owner")
            headers = {"authorization": "Basic " + base64.b64encode(
                ("opencode:" + password).encode()).decode(),
                "content-type": "application/json"}
            req = urllib.request.Request(ready["url"].rstrip("/") + "/api/experimental/generate/text",
                                         data=b'{"prompt":"synthetic fixture"}',
                                         headers=headers, method="POST")
            # Only private loopback, with no credentials or configured real provider.
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            try:
                with opener.open(req, timeout=10) as response:
                    raise AssertionError(f"N09 unscoped provider call accepted: {response.status}")
            except urllib.error.HTTPError as error:
                if error.code != 503:
                    raise
            request = urllib.request.Request(ready["url"].rstrip("/") + "/api/session",
                data=json.dumps({"id": "ses_fixture", "location": {"directory": str(project)},
                                 "title": "N09 session fixture"}).encode(), headers=headers, method="POST")
            with opener.open(request, timeout=10) as response:
                session = json.load(response)["data"]
            process.stdin.close()
            if process.wait(timeout=15) != 0:
                raise AssertionError("N09 private server did not close normally")
            print("PASS N09 patched CLI source startup, private owner, denied unscoped dispatch and EOF shutdown")
            return session
        except BaseException:
            log.seek(0)
            sys.stderr.write(log.read(20000).decode("utf-8", errors="replace"))
            raise
        finally:
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait(timeout=5)


def tui_startup(bun, sdk):
    with tempfile.TemporaryDirectory(prefix="n09-tui-fixture-") as directory:
        home = Path(directory).resolve()
        project = home / "project"
        project.mkdir()
        config = home / "config"
        session = server_startup(bun, sdk, home, project)
        location = session["location"]
        scope = [session["projectID"], location["directory"], location.get("workspaceID"), session.get("subpath")]
        location_digest = hashlib.sha256(json.dumps(scope, separators=(",", ":")).encode()).hexdigest()
        profile_path = home / "profile.json"
        state = home / "tui.db"
        profile_path.touch(mode=0o600)
        profile = {
            "state": str(state),
            "profile": {"root": session["id"], "location_digest": location_digest,
                        "targets": [["fixture", "chat", "b" * 64]], "requests": 2,
                        "input_bytes": 4096, "output_tokens": 128, "effects": 4,
                        "seconds": 60, "create": True},
        }
        profile_path.write_text(json.dumps(profile))
        env = {"PATH": "/usr/bin:/bin", "HOME": str(home), "CI": "true",
               "XDG_CONFIG_HOME": str(config), "XDG_DATA_HOME": str(home / "data"),
               "XDG_CACHE_HOME": str(home / "cache"), "OPENCODE_CONFIG_DIR": str(config),
               "OPENCODE_CONFIG_PROJECT_DISABLE": "1", "OPENCODE_DISABLE_MODELS_FETCH": "1",
               "OPENCODE_DISABLE_AUTOUPDATE": "1", "OPENCODE_DISABLE_FILEWATCHER": "1",
               "OPENCODE_DISABLE_FFF": "1", "TERM": "xterm-256color"}
        pid, terminal = pty.fork()
        if pid == 0:
            os.chdir(ROOT)
            os.execve(sys.executable, [sys.executable, "-I", "-B", __file__, "--tui-child",
                                      str(bun), str(sdk), str(profile_path), str(project), session["id"]], env)
        output = bytearray()
        exit_status = None
        try:
            fcntl.ioctl(terminal, termios.TIOCSWINSZ, struct.pack("HHHH", 36, 120, 0, 0))
            with selectors.DefaultSelector() as selector:
                selector.register(terminal, selectors.EVENT_READ)
                deadline = time.monotonic() + 45
                sent_exit = False
                while selector.select(max(0, deadline - time.monotonic())):
                    try:
                        chunk = os.read(terminal, 32768)
                    except OSError as error:
                        if error.errno != errno.EIO:
                            raise
                        break
                    if not chunk:
                        break
                    output.extend(chunk)
                    del output[:-65536]
                    if not sent_exit and state.is_file() and b"N09 session fixture" in output:
                        os.write(terminal, b"\x04")
                        sent_exit = True
                    if time.monotonic() >= deadline:
                        break
            while time.monotonic() < deadline:
                waited, status = os.waitpid(pid, os.WNOHANG)
                if waited:
                    exit_status = os.waitstatus_to_exitcode(status)
                    break
                time.sleep(0.02)
            if not sent_exit or exit_status != 0:
                raise AssertionError("N09 governed TUI did not render and exit successfully")
            if b"N09 resources:" not in output:
                raise AssertionError("N09 governed TUI did not report cleanup")
            with state.open("rb") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                with closing(sqlite3.connect(state.as_uri() + "?mode=ro", uri=True)) as db:
                    for table in ("native_family_request", "native_family_effect"):
                        if db.execute(f"SELECT 1 FROM {table} LIMIT 1").fetchone():
                            raise AssertionError("N09 TUI startup or exit consumed a reservation")
            print("PASS N09 governed native TUI render, zero reservations, released owner and terminal exit")
        except BaseException:
            sys.stderr.buffer.write(output[-12000:])
            raise
        finally:
            if exit_status is None:
                try:
                    os.killpg(pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                os.waitpid(pid, 0)
            os.close(terminal)


        missing = "ses_missing"
        profile["state"] = str(home / "missing.db")
        profile["profile"]["root"] = missing
        profile_path.write_text(json.dumps(profile))
        result = subprocess.run([sys.executable, "-I", "-B", __file__, "--tui-child", str(bun),
                                 str(sdk), str(profile_path), str(project), missing], env=env,
                                stdin=subprocess.DEVNULL, capture_output=True, timeout=35)
        if result.returncode == 0 or b"N09 requires an explicit existing root session" not in result.stderr:
            raise AssertionError("N09 did not reject the missing root: " +
                                 result.stderr[-4000:].decode(errors="replace"))
        print("PASS N09 refuses a missing root before opening the TUI")


def tui_child(bun, sdk, profile_path, project, session_id):
    import runpy

    runtime = runpy.run_path(str(ROOT / "implementacion/native-integration/n09/runtime.py"))
    launch = runtime["launch"]
    launch.__globals__.update(BUN=bun, CANDIDATE=sdk)
    return launch(argparse.Namespace(native_budget_profile=profile_path, session_id=session_id,
                                     continue_session=False), project)


if __name__ == "__main__":
    if sys.argv[1] == "--tui-child":
        sys.exit(tui_child(*map(Path, sys.argv[2:6]), sys.argv[6]))
    bun, sdk = map(Path, sys.argv[1:])
    tui_startup(bun, sdk)
