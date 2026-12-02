"""Hosted, synthetic startup of the real patched CLI's private stdio server."""
import base64
import json
import os
from pathlib import Path
import selectors
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]


def main():
    bun, sdk = map(Path, sys.argv[1:])
    with tempfile.TemporaryDirectory(prefix="n09-cli-fixture-") as directory:
        home = Path(directory).resolve()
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
                process.stdin.close()
                if process.wait(timeout=15) != 0:
                    raise AssertionError("N09 private server did not close normally")
                print("PASS N09 patched CLI source startup, private owner, denied unscoped dispatch and EOF shutdown")
            except BaseException:
                log.seek(0)
                sys.stderr.write(log.read(20000).decode("utf-8", errors="replace"))
                raise
            finally:
                if process.poll() is None:
                    import signal
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait(timeout=5)


if __name__ == "__main__":
    main()
