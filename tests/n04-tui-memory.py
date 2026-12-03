"""Real native TUI/loopback-provider acceptance for memory and local reviews.

Run only against a disposable, prepared exact patched source tree:
python3 -I -B tests/n04-tui-memory.py BUN PATCHED_SDK
No real credentials, network provider, operator configuration or memory.
"""
import base64
import codecs
import errno
import fcntl
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import pty
import re
import selectors
import signal
import struct
import subprocess
import sys
import tempfile
import termios
import threading
import time
import unicodedata
import urllib.request
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parents[1]
SESSION = "ses_n04_fixture"
TITLE = "N04 composer fixture"
QUESTION = "consulta la memoria del proyecto: como compilar el proyecto"
NOTE = "compilar el proyecto requiere N04_PRIVATE_FIXTURE_823"
MARKER = "N04 synthetic answer"
LOCK = threading.Lock()



class TerminalScreen:
    """Small VT screen for the pinned OpenTUI differential renderer, not a TUI mock.

    Maintain cells across reads and input events; cursor-addressed updates can
    omit unchanged letters. Observe only completed synchronized frames.
    """
    csi = re.compile(r"\x1b\[([0-?]*)([ -/]*)([@-~])")

    def __init__(self, rows=45, cols=150):
        self.rows, self.cols = rows, cols
        self.decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
        self.pending = ""
        self.synchronized = False
        self.clear()
        self.saved = (0, 0)

    def clear(self):
        self.cells = [[" "] * self.cols for _ in range(self.rows)]
        self.y = self.x = 0

    def text(self):
        return "\n".join("".join(row).rstrip() for row in self.cells)

    def visible(self, value):
        return not self.synchronized and " ".join(value.split()) in " ".join(self.text().split())

    def move(self, y, x):
        self.y = max(0, min(self.rows - 1, y))
        self.x = max(0, min(self.cols - 1, x))

    def linefeed(self):
        if self.y == self.rows - 1:
            self.cells.pop(0)
            self.cells.append([" "] * self.cols)
        else:
            self.y += 1

    def control(self, raw, intermediate, cmd):
        if raw.startswith("?"):
            modes = raw[1:].split(";")
            if cmd in ("h", "l"):
                if "1049" in modes or "1047" in modes:
                    self.clear()
                if "2026" in modes:
                    self.synchronized = cmd == "h"
            return
        if intermediate or raw.startswith((">", "=", "<")):
            return
        try:
            args = [int(v or 0) for v in raw.split(";")]
        except ValueError:
            return
        n = args[0] or 1
        if cmd in ("H", "f"):
            self.move(n - 1, (args[1] or 1) - 1 if len(args) > 1 else 0)
        elif cmd == "A":
            self.move(self.y - n, self.x)
        elif cmd in ("B", "e"):
            self.move(self.y + n, self.x)
        elif cmd in ("C", "a"):
            self.move(self.y, self.x + n)
        elif cmd == "D":
            self.move(self.y, self.x - n)
        elif cmd in ("G", "\x60"):
            self.move(self.y, n - 1)
        elif cmd == "d":
            self.move(n - 1, self.x)
        elif cmd == "E":
            self.move(self.y + n, 0)
        elif cmd == "F":
            self.move(self.y - n, 0)
        elif cmd == "J":
            mode = args[0]
            if mode == 2:
                self.cells = [[" "] * self.cols for _ in range(self.rows)]
            elif mode == 0:
                self.cells[self.y][self.x:] = [" "] * (self.cols - self.x)
                for y in range(self.y + 1, self.rows):
                    self.cells[y] = [" "] * self.cols
            elif mode == 1:
                for y in range(self.y):
                    self.cells[y] = [" "] * self.cols
                self.cells[self.y][:self.x + 1] = [" "] * (self.x + 1)
        elif cmd == "K":
            mode = args[0]
            left, right = ((self.x, self.cols) if mode == 0 else
                           (0, self.x + 1) if mode == 1 else (0, self.cols))
            self.cells[self.y][left:right] = [" "] * (right - left)
        elif cmd == "X":
            end = min(self.cols, self.x + n)
            self.cells[self.y][self.x:end] = [" "] * (end - self.x)
        elif cmd == "s":
            self.saved = (self.y, self.x)
        elif cmd == "u":
            self.move(*self.saved)
        # SGR (colors/styles) and terminal mode queries do not write cells.

    def feed(self, data):
        s = self.pending + self.decoder.decode(data)
        i = 0
        while i < len(s):
            ch = s[i]
            if ch == "\x1b":
                if i + 1 == len(s):
                    break
                prefix = s[i + 1]
                if prefix == "[":
                    m = self.csi.match(s, i)
                    if not m:
                        break
                    self.control(*m.groups())
                    i = m.end()
                    continue
                if prefix in ("]", "P", "_", "^", "X"):
                    # OSC and other control strings terminate with ST (OSC also BEL).
                    match = re.search(r"\x1b\\|\x07", s[i + 2:])
                    if not match:
                        break
                    i += 2 + match.end()
                    continue
                if prefix in ("(", ")", "*", "+"):
                    if i + 2 == len(s):
                        break
                    i += 3
                    continue
                if prefix == "7":
                    self.saved = (self.y, self.x)
                elif prefix == "8":
                    self.move(*self.saved)
                elif prefix == "c":
                    self.clear()
                i += 2
                continue
            i += 1
            if ch == "\r":
                self.x = 0
            elif ch == "\n":
                self.linefeed()
            elif ch == "\b":
                self.x = max(0, self.x - 1)
            elif ch == "\t":
                self.x = min(self.cols - 1, (self.x // 8 + 1) * 8)
            elif ord(ch) >= 32 and ord(ch) != 127:
                if unicodedata.combining(ch):
                    continue
                width = 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
                if self.x + width > self.cols:
                    self.x = 0
                    self.linefeed()
                self.cells[self.y][self.x] = ch
                if width == 2:
                    self.cells[self.y][self.x + 1] = " "
                self.x += width
        self.pending = s[i:]


def screen_self_test():
    screen = TerminalScreen()
    # Reproduce the exact shape of the hosted run's differential title:
    # the renderer kept unchanged cells at columns 54, 68 and 69.
    screen.feed(b"\x1b[13;54He\x1b[13;68Hte")
    screen.feed(b"\x1b[?2026h\x1b[13;50H\x1b[1mProj\x1b[0m\x1b[13;55Hct pattern ca")
    assert not screen.visible("Project pattern category")
    screen.feed(b"\x1b[13;70Hgo")
    screen.feed(b"ry\x1b[?2026")
    assert not screen.visible("Project pattern category")
    screen.feed(b"l")
    assert screen.visible("Project pattern category"), repr(screen.text())
    # Closing the dialog must remove its previous title, not retain stale text.
    screen.feed(b"\x1b[13;46H\x1b[0K")
    assert not screen.visible("Project pattern category")
    screen.feed(b"\x1b[39;6Hmuestra el detalle de calidad")
    assert screen.visible("muestra el detalle de calidad")
    screen.feed(b"\x1b[39;6H\x1b[0K")
    assert not screen.visible("muestra el detalle de calidad")
    screen.feed(b"\x1b[1;1H\x1b]0;fixture\x07")
    screen.feed("é".encode()[:1])
    screen.feed("é".encode()[1:])
    assert screen.visible("é")
    print("PASS differential PTY screen, fragmented CSI/UTF-8 and erased text")


def main(bun, sdk):
    requests = []

    class Provider(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass

        def do_POST(self):
            if self.path != "/v1/chat/completions":
                self.send_error(404)
                return
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 2_000_000:
                self.send_error(400)
                return
            body = json.loads(self.rfile.read(size))
            if body.get("model") != "synthetic":
                self.send_error(400)
                return
            with LOCK:
                requests.append(body)
            def chunk(delta, finish):
                return {"id": "fixture", "object": "chat.completion.chunk", "created": 1,
                        "model": "synthetic", "choices": [{"index": 0, "delta": delta, "finish_reason": finish}]}
            payload = "".join("data: " + json.dumps(x) + "\n\n" for x in (
                chunk({"role": "assistant", "content": MARKER}, None), chunk({}, "stop"),
                {"id": "fixture", "object": "chat.completion.chunk", "created": 1, "model": "synthetic",
                 "choices": [], "usage": {"prompt_tokens": 25, "completion_tokens": 3, "total_tokens": 28}},
            )) + "data: [DONE]\n\n"
            data = payload.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    with ThreadingHTTPServer(("127.0.0.1", 0), Provider) as provider:
        threading.Thread(target=provider.serve_forever, daemon=True).start()
        try:
            with tempfile.TemporaryDirectory(prefix="n04-real-tui-") as temporary:
                home = Path(temporary).resolve()
                project = home / "project"
                consent = home / "consent"
                reports = home / "reports"
                config = home / "config"
                for directory in (project, consent, reports, config):
                    directory.mkdir(mode=0o700)
                (project / "README.md").write_text("Disposable pattern evidence.\n", encoding="utf-8")
                state = home / "state"
                state.mkdir(mode=0o700)
                store = state / "cli-open" / "memoria"
                base = f"http://127.0.0.1:{provider.server_port}/v1"
                env = {"PATH": "/usr/bin:/bin", "HOME": str(home), "CI": "true",
                       "TERM": "xterm-256color", "XDG_STATE_HOME": str(state),
                       "XDG_CONFIG_HOME": str(config), "XDG_DATA_HOME": str(home / "data"),
                       "XDG_CACHE_HOME": str(home / "cache"), "OPENCODE_CONFIG_DIR": str(config),
                       "OPENCODE_CONFIG_PROJECT_DISABLE": "1", "OPENCODE_DISABLE_MODELS_FETCH": "1",
                       "OPENCODE_DISABLE_FILEWATCHER": "1", "OPENCODE_DISABLE_FFF": "1",
                       "OPENCODE_DISABLE_AUTOUPDATE": "1", "OPENCODE_PASSWORD": "fixture-only",
                       "OPENCODE_CONFIG_CONTENT": json.dumps({"providers": {"fixture": {
                           "package": "@opencode/ai/providers/openai-compatible",
                           "settings": {"baseURL": base, "apiKey": "fixture-only"},
                           "models": {"synthetic": {"capabilities": {"tools": True}}}}}}),
                       "CLI_OPEN_N04_HOST": json.dumps({"project": str(project), "consent": str(consent),
                           "store": str(store), "home": str(home), "python": str(Path(sys.executable).resolve()),
                           "script": str(ROOT / "implementacion/memoria")}),
                       "OPENCODE_CLI_CONFIG_CONTENT": json.dumps({"plugins": [{
                           "package": str(ROOT / "implementacion/tui"), "options": {
                               "nativeExtension": True, "nativePolicy": {"sourceDiscovery": True},
                               "runtime": str(ROOT), "project": str(project), "reports": str(reports),
                               "home": str(home), "memoryState": str(state), "memoryConsentDir": str(consent)}}]})}
                memory = [sys.executable, "-I", "-B", str(ROOT / "implementacion/memoria"), "--store", str(store)]
                subprocess.run(memory + ["add", "--project", str(project), "--text", NOTE], env=env, check=True,
                               capture_output=True, timeout=15)
                def active():
                    result = subprocess.run(memory + ["native-consent-status", "--project", str(project),
                                            "--consent-dir", str(consent)], input=json.dumps({"session": SESSION}),
                                            env=env, capture_output=True, text=True, check=True, timeout=15)
                    return json.loads(result.stdout)["active"]
                def patterns():
                    result = subprocess.run(memory + ["native-pattern-list", "--project", str(project)],
                                            env=env, capture_output=True, text=True, check=True, timeout=15)
                    data = json.loads(result.stdout)
                    assert data["authority"] == "none" and data["dispatched"] is False
                    return data["patterns"]
                entry = [str(bun), "--preload", "@opentui/solid/preload", str(sdk / "packages/cli/src/index.ts")]
                cwd = sdk / "packages/cli"
                # Create an existing root session through the real native API,
                # then stop the setup server before opening the normal private TUI.
                with tempfile.TemporaryFile() as log, subprocess.Popen(
                    entry + ["serve", "--stdio", "--port", "0"], cwd=cwd, env=env,
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log, start_new_session=True,
                ) as setup:
                    try:
                        with selectors.DefaultSelector() as selector:
                            selector.register(setup.stdout, selectors.EVENT_READ)
                            if not selector.select(45):
                                raise AssertionError("native setup server readiness timed out")
                        ready = json.loads(setup.stdout.readline())
                        if not ready["url"].startswith("http://127.0.0.1:"):
                            raise AssertionError("setup server not loopback")
                        headers = {"authorization": "Basic " + base64.b64encode(b"opencode:fixture-only").decode(),
                                   "content-type": "application/json"}
                        request = urllib.request.Request(ready["url"].rstrip("/") + "/api/session", method="POST",
                            headers=headers, data=json.dumps({"id": SESSION, "title": TITLE,
                                "location": {"directory": str(project)},
                                "model": {"providerID": "fixture", "id": "synthetic"}}).encode())
                        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                        with opener.open(request, timeout=15) as response:
                            assert json.load(response)["data"]["id"] == SESSION
                        # Verify the same real server route before driving the terminal.
                        def preview(directory):
                            query = urlencode({"location[directory]": str(project),
                                               "projectDirectory": str(directory),
                                               "providerID": "fixture", "id": "synthetic"})
                            endpoint = ready["url"].rstrip("/") + "/api/model/memory-target?" + query
                            with opener.open(urllib.request.Request(endpoint, headers=headers), timeout=15) as response:
                                return json.load(response)
                        target = preview(project)
                        assert target["location"]["directory"] == str(project), "preview resolved another location"
                        assert target["data"] == base + "/chat/completions", "native model target preview rejected synthetic provider"
                        assert preview(home)["data"] is None, "preview accepted a mismatched project"
                        with LOCK:
                            assert not requests, "preview dispatched inference"
                        setup.stdin.close()
                        assert setup.wait(timeout=15) == 0
                    finally:
                        if setup.poll() is None:
                            os.killpg(setup.pid, signal.SIGKILL)
                            setup.wait(timeout=5)
                pid, terminal = pty.fork()
                if pid == 0:
                    os.chdir(cwd)
                    os.execve(str(bun), entry + ["--standalone", "--session", SESSION, str(project)], env)
                output = bytearray()
                screen = TerminalScreen()
                exit_status = None
                try:
                    fcntl.ioctl(terminal, termios.TIOCSWINSZ, struct.pack("HHHH", 45, 150, 0, 0))
                    with selectors.DefaultSelector() as selector:
                        selector.register(terminal, selectors.EVENT_READ)
                        def pump(timeout=0.1):
                            if selector.select(timeout):
                                try:
                                    chunk = os.read(terminal, 32768)
                                except OSError as error:
                                    if error.errno == errno.EIO:
                                        raise AssertionError("native TUI exited unexpectedly") from error
                                    raise
                                if not chunk:
                                    raise AssertionError("native TUI closed")
                                output.extend(chunk)
                                del output[:-131072]
                                screen.feed(chunk)
                        def wait(predicate, label, seconds=30):
                            deadline = time.monotonic() + seconds
                            while not predicate():
                                if time.monotonic() >= deadline:
                                    raise AssertionError("TUI timeout: " + label)
                                pump()
                        def visible(value):
                            return screen.visible(value)
                        def settle(seconds=0.25):
                            # The pinned native dialog refocuses the composer on a timer.
                            # Drain pending frames before sending another independent key.
                            until = time.monotonic() + seconds
                            while time.monotonic() < until:
                                pump(min(0.05, max(0, until - time.monotonic())))
                        def send(data):
                            settle()
                            os.write(terminal, data)
                        def cancel_select(draft, dialog_title, label):
                            # Native Dialog layer has an explicit Escape close action;
                            # avoid batching a navigation escape sequence with Return.
                            send(b"\x1b")
                            wait(lambda: visible(draft) and not visible(dialog_title), label)
                            settle()
                        def deny_confirmation(draft, label):
                            send(b"\x1b[D")
                            send(b"\r")
                            wait(lambda: visible(draft) and not visible("Authorize CLI_OPEN action"), label)
                            settle()
                        def count():
                            with LOCK:
                                return len(requests)
                        def snapshot():
                            with LOCK:
                                return list(requests)
                        wait(lambda: visible(TITLE) and visible("synthetic"), "root session and selected model", 45)
                        before = count()
                        assert not active()
                        send(QUESTION.encode() + b"\r")
                        wait(lambda: visible("Include relevant project path hints?"), "read request opened select")
                        assert count() == before and not active()
                        send(b"\r")
                        wait(lambda: visible("Authorize CLI_OPEN action"), "native confirmation")
                        assert count() == before and not active()
                        deny_confirmation(QUESTION, "cancel retained original composer")
                        assert count() == before and not active()
                        send(b"\r")  # Retry retained draft, no retyping.
                        wait(lambda: visible("Include relevant project path hints?"), "retained draft reopened select")
                        send(b"\r")
                        wait(lambda: visible("Authorize CLI_OPEN action"), "second confirmation")
                        assert count() == before and not active()
                        send(b"\r")
                        wait(lambda: count() > before, "approved original request reached loopback", 45)
                        wait(lambda: visible(MARKER), "native response rendered", 45)
                        assert active()
                        sent = [body for body in snapshot()[before:] if QUESTION in json.dumps(body, ensure_ascii=False)]
                        assert len(sent) == 1, "original request duplicated or absent"
                        assert "N04_PRIVATE_FIXTURE_823" in json.dumps(sent[0]), "authorized context absent from wire"
                        # Let the native terminal completion event settle before the next action.
                        deadline = time.monotonic() + 1
                        while time.monotonic() < deadline:
                            pump()
                        send("revoca la memoria del proyecto".encode() + b"\r")
                        wait(lambda: visible("Authorize CLI_OPEN action"), "revoke confirmation")
                        send(b"\r")
                        wait(lambda: visible("Automatic memory consent"), "revocation result")
                        assert not active()
                        send(b"\r")  # close local result
                        wait(lambda: not visible("Automatic memory consent") and not screen.synchronized, "revocation alert closed")
                        before = count()
                        before_answers = screen.text().count(MARKER)
                        send(b"explica como compilar el proyecto otra vez\r")
                        wait(lambda: count() > before, "ordinary prompt after revoke", 45)
                        wait(lambda: not screen.synchronized and screen.text().count(MARKER) > before_answers, "second response rendered", 45)
                        assert all("N04_PRIVATE_FIXTURE_823" not in json.dumps(x) for x in snapshot()[before:])
                        print("PASS N04 real composer consent, one original wire request and active revocation", flush=True)
                        # Local review actions enter through the same real composer.
                        # No synthetic-provider call is allowed for either local action.
                        deadline = time.monotonic() + 1
                        while time.monotonic() < deadline:
                            pump()
                        before = count()
                        quality = "muestra el detalle de calidad"
                        send(quality.encode() + b"\r")
                        wait(lambda: visible("Native quality evidence"), "quality selection")
                        cancel_select(quality, "Native quality evidence", "quality cancellation retained draft")
                        assert count() == before
                        send(b"\r")
                        wait(lambda: visible("Native quality evidence"), "quality retry")
                        assert count() == before
                        send(b"\r")
                        wait(lambda: visible("No eligible current native task evidence.") or visible("Observed mutations:"),
                             "quality detail result")
                        assert count() == before
                        send(b"\r")  # close local alert
                        wait(lambda: not visible("Native quality evidence") and not screen.synchronized, "quality alert closed")
                        settle()
                        print("PASS real composer quality cancel, retry and local detail without dispatch", flush=True)
                        pattern = "revisa un patron del proyecto"
                        initial_patterns = patterns()
                        send(pattern.encode() + b"\r")
                        wait(lambda: visible("Review a local pattern before saving"), "pattern review selection")
                        cancel_select(pattern, "Review a local pattern before saving", "pattern cancellation retained draft")
                        assert count() == before and patterns() == initial_patterns
                        send(b"\r")
                        wait(lambda: visible("Review a local pattern before saving"), "pattern retry")
                        def stage_pattern():
                            send(b"\r")
                            wait(lambda: visible("Project pattern category"), "pattern category")
                            send(b"\r")
                            wait(lambda: visible("Review and edit the pattern"), "reviewed note")
                            send(b"Fixture convention\r")
                            wait(lambda: visible("Evidence files"), "file-bound evidence")
                            send(b"README.md\r")
                            wait(lambda: visible("Pattern retention"), "pattern retention")
                            send(b"\r")
                            wait(lambda: visible("Authorize CLI_OPEN action"), "separate persistence confirmation")
                            assert count() == before and patterns() == initial_patterns
                        stage_pattern()
                        deny_confirmation(pattern, "save denial retained draft")
                        assert count() == before and patterns() == initial_patterns
                        send(b"\r")
                        wait(lambda: visible("Review a local pattern before saving"), "pattern retry after denial")
                        stage_pattern()
                        send(b"\r")
                        wait(lambda: visible("Stored entry ID:"), "pattern saved locally")
                        saved = patterns()
                        assert count() == before and len(saved) == len(initial_patterns) + 1
                        assert any(row["text"] == "Project pattern (convention, operator reviewed): Fixture convention" and row["kind"] == "convention"
                                   and row["file_count"] == 1 and not row["stale"] for row in saved)
                        send(b"\r")
                        wait(lambda: not visible("Local project pattern") and not screen.synchronized, "pattern alert closed")
                        settle()
                        print("PASS real composer pattern cancel, denial and confirmed local persistence", flush=True)
                        send(b"\x04")
                        deadline = time.monotonic() + 15
                        while time.monotonic() < deadline:
                            waited, status = os.waitpid(pid, os.WNOHANG)
                            if waited:
                                exit_status = os.waitstatus_to_exitcode(status)
                                break
                            time.sleep(0.05)
                        assert exit_status == 0, "native TUI did not exit normally"
                    print("PASS real N04 TUI Enter, cancellation/draft, approval, single wire request, revocation, local quality and pattern review")
                except BaseException:
                    sys.stderr.write("\nFinal reconstructed terminal screen:\n" + screen.text() + "\n")
                    sys.stderr.flush()
                    sys.stderr.buffer.write(output[-16000:])
                    raise
                finally:
                    if exit_status is None:
                        try:
                            os.killpg(pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                        os.waitpid(pid, 0)
                    os.close(terminal)
        finally:
            provider.shutdown()


if __name__ == "__main__":
    if sys.argv[1:] == ["--screen-self-test"]:
        screen_self_test()
        sys.exit(0)
    screen_self_test()
    if len(sys.argv) != 3:
        raise SystemExit("usage: n04-tui-memory.py BUN PATCHED_SDK")
    main(*(Path(value).resolve(strict=True) for value in sys.argv[1:]))
