"""Validate the pinned commit on a reviewed ref inside a disposable sandbox."""
from collections import deque
from contextlib import ExitStack
import codecs
import hashlib
import os
from pathlib import Path, PurePosixPath
import re
import select
import runpy
import shutil
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
KIB = 1024
MIB = 1024 * KIB
IO_CHUNK = 64 * KIB
LOG_DECODE = "cli_open_validation_log"
# Remain within the raw byte allowance when a log contains malformed UTF-8.
codecs.register_error(LOG_DECODE, lambda error: ("?", error.end))
PROFILES = {
    "small": (32 * MIB, 4096, 2 * MIB, 64 * MIB, 64 * KIB),
    "normal": (64 * MIB, 16384, 4 * MIB, 128 * MIB, 128 * KIB),
    "large": (256 * MIB, 65536, 16 * MIB, 512 * MIB, 256 * KIB),
}
BUDGET_KEYS = ("snapshot_bytes", "snapshot_files", "listing_bytes", "tmpfs_bytes", "log_bytes")


class WorkspaceValidationBudget(ValueError):
    """The requested validation exceeds an operator or host resource budget."""


class WorkspaceValidationDeadline(TimeoutError):
    """The shared validation deadline expired at a known phase."""


def validation_diagnostic(error):
    """Expose only fixed budget diagnostics across separate runpy module loads."""
    name = type(error).__name__
    message = str(error)
    if name == "WorkspaceValidationBudget" and (
        message == "workspace validation has an unknown CLI_OPEN_VALIDATION_PROFILE"
        or re.fullmatch(r"workspace validation (?:" + "|".join(BUDGET_KEYS)
                        + r") budget exceeded \(\d+\)", message)
    ):
        return message
    if name == "WorkspaceValidationDeadline" and re.fullmatch(
        r"workspace validation (tree listing|blob batch|snapshot preparation|test execution) deadline exceeded",
        message,
    ):
        return message
    return None


def validation_budget(env=None):
    env = os.environ if env is None else env
    name = env.get("CLI_OPEN_VALIDATION_PROFILE", "normal")
    if name not in PROFILES:
        raise WorkspaceValidationBudget("workspace validation has an unknown CLI_OPEN_VALIDATION_PROFILE")
    return {"profile": name, **dict(zip(BUDGET_KEYS, PROFILES[name]))}


def remaining(deadline, phase):
    value = deadline - time.monotonic()
    if value <= 0:
        raise WorkspaceValidationDeadline(f"workspace validation {phase} deadline exceeded")
    return value


def check_bound(value, budget, key):
    if value > budget[key]:
        raise WorkspaceValidationBudget(f"workspace validation {key} budget exceeded ({budget[key]})")

WORKER = """
import os
import shutil
import sys

host_net, host_pid, *command = sys.argv[1:]
if os.readlink("/proc/self/ns/net") == host_net or os.readlink("/proc/self/ns/pid") == host_pid:
    raise SystemExit(125)
try:
    shutil.copytree("/snapshot", "/tmp/work")
    os.chdir("/tmp/work")
    os.execvpe(command[0], command, {"PATH": "/usr/bin:/bin", "HOME": "/tmp"})
except OSError:
    raise SystemExit(125)
"""


def extract_snapshot(archive, target):
    """Retained legacy tar parser for callers/tests; not used by tree validation."""
    import tarfile
    with tarfile.open(fileobj=archive, mode="r:") as source:
        for count, member in enumerate(source, start=1):
            path = PurePosixPath(member.name)
            if (count > 4096 or path.is_absolute() or any(part in (".git", "..") for part in path.parts)
                    or not (member.isdir() or member.isfile())):
                raise ValueError("invalid validation snapshot entry")
            destination = target / path
            if member.isdir():
                destination.mkdir(parents=True, exist_ok=True)
            else:
                destination.parent.mkdir(parents=True, exist_ok=True)
                with source.extractfile(member) as stream, destination.open("xb") as output:
                    shutil.copyfileobj(stream, output, length=65536)
                destination.chmod(0o700 if member.mode & 0o100 else 0o600)


class DeadlineReader:
    """Read a bounded pipe incrementally while enforcing the shared deadline."""

    def __init__(self, pipe, deadline, phase, poll=lambda: None, budget=None):
        self.fd = pipe.fileno()
        self.deadline = deadline
        self.phase = phase
        self.poll = poll
        self.buffer = bytearray()
        self.budget = budget
        self.bytes_read = 0

    def chunk(self, size=IO_CHUNK):
        while True:
            self.poll()
            if select.select([self.fd], [], [], min(0.1, remaining(self.deadline, self.phase)))[0]:
                data = os.read(self.fd, size)
                if self.budget is not None:
                    self.bytes_read += len(data)
                    check_bound(self.bytes_read, self.budget, "listing_bytes")
                return data

    def record(self, delimiter, limit):
        while True:
            end = self.buffer.find(delimiter)
            if end >= 0 and end < limit:
                value = bytes(self.buffer[:end])
                del self.buffer[:end + 1]
                return value
            if len(self.buffer) >= limit:
                raise ValueError(f"workspace validation malformed {self.phase} record")
            data = self.chunk()
            if not data:
                if self.buffer:
                    raise ValueError(f"workspace validation incomplete {self.phase} record")
                return None
            self.buffer.extend(data)

    def data(self, length):
        buffered = min(length, len(self.buffer))
        if buffered:
            value = bytes(self.buffer[:buffered])
            del self.buffer[:buffered]
            yield value
        while buffered < length:
            data = self.chunk(min(IO_CHUNK, length - buffered))
            if not data:
                raise ValueError(f"workspace validation incomplete {self.phase} body")
            buffered += len(data)
            yield data


def git_child(git, root, *args, stdin=subprocess.DEVNULL):
    return subprocess.Popen(
        [git["GIT"], "-C", str(root), *args], env={**git["ENV"], "GIT_NO_LAZY_FETCH": "1"},
        stdin=stdin, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    )


def stop_child(child):
    if child.poll() is None:
        child.kill()
    child.wait()


def snapshot_entries(root, tree, git, deadline, budget=None, poll=lambda: None):
    """Preflight the exact Git tree without materializing any tracked content."""
    budget = validation_budget() if budget is None else budget
    total = footprint = 0
    directories = set()
    page = os.sysconf("SC_PAGE_SIZE")
    result = []
    with git_child(git, root, "ls-tree", "-rlz", tree) as child:
        try:
            reader = DeadlineReader(child.stdout, deadline, "tree listing", poll, budget)
            while (entry := reader.record(b"\0", 8192)) is not None:
                check_bound(len(result) + 1, budget, "snapshot_files")
                metadata, name = entry.split(b"\t", 1)
                mode, kind, oid, size = metadata.split()
                if (mode not in (b"100644", b"100755") or kind != b"blob"
                        or not size.isdigit() or not git["OID"].fullmatch(oid.decode("ascii"))):
                    raise ValueError("validation supports regular tracked files only")
                path = PurePosixPath(os.fsdecode(name))
                if (len(name) > 4096 or path.is_absolute() or not path.parts or path.as_posix() != os.fsdecode(name)
                        or any(part.casefold() == ".git" or part == ".." for part in path.parts)):
                    raise ValueError("unsafe validation path")
                length = int(size)
                total += length
                check_bound(total, budget, "snapshot_bytes")
                # Budget file data in rounded pages and leave a page per path for staging.
                footprint += ((length + page - 1) // page + 1) * page
                for parent in path.parents:
                    if parent in directories:
                        break
                    directories.add(parent)
                    footprint += page
                check_bound(footprint, budget, "tmpfs_bytes")
                result.append((mode, oid, length, path))
            if child.wait(timeout=remaining(deadline, "tree listing")):
                raise ValueError("workspace validation tree listing failed")
        finally:
            stop_child(child)
    return result


def exact_snapshot(root, tree, target, git, deadline, budget=None, poll=lambda: None):
    """Materialize regular blobs from one persistent Git batch process."""
    entries = snapshot_entries(root, tree, git, deadline, budget, poll)
    if not entries:
        return {"files": 0, "bytes": 0, "git_processes": 1}
    with git_child(git, root, "cat-file", "--batch", stdin=subprocess.PIPE) as child:
        try:
            reader = DeadlineReader(child.stdout, deadline, "blob batch", poll)
            for mode, oid, length, path in entries:
                remaining(deadline, "blob batch")
                child.stdin.write(oid + b"\n")
                child.stdin.flush()
                size = str(length).encode("ascii")
                if reader.record(b"\n", 128) != oid + b" blob " + size:
                    raise ValueError("workspace validation blob identity or size changed")
                digest = (hashlib.sha1(usedforsecurity=False) if len(oid) == 40 else hashlib.sha256())
                digest.update(b"blob " + size + b"\0")
                destination = target / path
                destination.parent.mkdir(parents=True, exist_ok=True)
                with destination.open("xb") as output:
                    for chunk in reader.data(length):
                        output.write(chunk)
                        digest.update(chunk)
                if reader.record(b"\n", 1) != b"" or digest.hexdigest().encode("ascii") != oid:
                    raise ValueError("workspace validation blob framing or content changed")
                destination.chmod(0o700 if mode == b"100755" else 0o600)
            child.stdin.close()
            if reader.record(b"\n", 128) is not None or child.wait(timeout=remaining(deadline, "blob batch")):
                raise ValueError("workspace validation blob batch did not finish cleanly")
        finally:
            stop_child(child)
    return {"files": len(entries), "bytes": sum(length for _, _, length, _ in entries), "git_processes": 2}


class FailureExcerpts:
    """Keep a bounded sample of likely failure lines from the full stream."""

    pattern = re.compile(rb"\b(?:error|failed|exception|traceback|fatal|assertion)\b", re.I)

    def __init__(self):
        self.partial = b""
        self.lines = deque(maxlen=4)
        self.matches = 0

    def record(self):
        if self.pattern.search(self.partial):
            self.matches += 1
            if self.partial not in self.lines:
                self.lines.append(self.partial)
        self.partial = b""

    def push(self, chunk):
        parts = chunk.split(b"\n")
        for part in parts[:-1]:
            self.partial += part[:1024 - len(self.partial)]
            self.record()
        self.partial += parts[-1][:1024 - len(self.partial)]


def capture_output(child, deadline, budget, poll):
    reader = DeadlineReader(child.stdout, deadline, "test execution", poll)
    head = bytearray()
    tail = bytearray()
    seen = 0
    failures = FailureExcerpts()
    head_limit = budget // 4
    tail_limit = budget - head_limit
    while chunk := reader.chunk():
        failures.push(chunk)
        seen += len(chunk)
        head_bytes = min(head_limit - len(head), len(chunk))
        head.extend(chunk[:head_bytes])
        tail.extend(chunk[head_bytes:])
        if len(tail) > tail_limit:
            del tail[:-tail_limit]
    while child.poll() is None:
        poll()
        time.sleep(min(0.025, remaining(deadline, "test execution")))
    failures.record()
    omitted = seen - len(head) - len(tail)
    excerpts = []
    if omitted:
        excerpts = [line for line in failures.lines if line not in head and line not in tail]
        evidence = b""
        if excerpts:
            evidence = b"[Likely failures from earlier output]\n" + b"\n".join(excerpts) + b"\n"

        # Count the annotation itself against the retained byte budget.
        while True:
            marker = f"\n[validation output: {omitted} bytes omitted]\n".encode("ascii")
            extra = len(head) + len(marker) + len(evidence) + len(tail) - budget
            if extra <= 0:
                break
            del tail[:extra]
            omitted += extra
        output = (head.decode("utf-8", errors=LOG_DECODE) + marker.decode("ascii")
                  + evidence.decode("utf-8", errors=LOG_DECODE) + tail.decode("utf-8", errors=LOG_DECODE))
    else:
        output = (head + tail).decode("utf-8", errors=LOG_DECODE)
    return output, {"total_bytes": seen, "omitted_bytes": omitted, "retained_bytes": seen - omitted,
                    "output_bytes": len(output.encode("utf-8")), "failure_lines": failures.matches,
                    "failure_excerpts": len(excerpts)}


def validate_command(command, seconds):
    if (not isinstance(command, (tuple, list)) or not command or not 1 <= seconds <= 300
            or any(not isinstance(arg, str) or "\0" in arg for arg in command)
            or not command[0]):
        raise ValueError("invalid validation command or deadline")
    if len(command) > 64 or sum(len(arg.encode("utf-8")) for arg in command) > 8192:
        raise ValueError("validation command exceeds the argument limit")


def validate(root, digest, command, seconds, sandbox):
    if not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise ValueError("invalid review digest, command or validation deadline")
    validate_command(command, seconds)
    root = root.absolute()
    git = runpy.run_path(str(HERE / "workspace_git.py"))
    if root.resolve(strict=True) != root or git["base_commit"](root) is None:
        raise ValueError("validation requires a canonical Git repository root")
    backend = shutil.which("bwrap", path="/usr/bin:/bin")
    if not backend or os.geteuid() == 0:
        raise ValueError("validation requires unprivileged Bubblewrap")
    reviewed = "refs/heads/cli-open/review-" + digest
    commit = git["git"](root, "rev-parse", "--verify", reviewed + "^{commit}").decode("ascii").strip()
    if not git["OID"].fullmatch(commit):
        raise ValueError("invalid reviewed commit")
    result = validate_tree(root, commit, command, seconds, sandbox)
    result["commit"] = commit
    return result


def validate_tree(root, tree, command, seconds, sandbox):
    """Run the operator's fixed command on an exact Git tree, without a ref."""
    validate_command(command, seconds)
    git = runpy.run_path(str(HERE / "workspace_git.py"))
    if (root.resolve(strict=True) != root or git["base_commit"](root) is None
            or not git["OID"].fullmatch(tree)):
        raise ValueError("invalid validation tree")
    backend = shutil.which("bwrap", path="/usr/bin:/bin")
    if not backend or os.geteuid() == 0:
        raise ValueError("validation requires unprivileged Bubblewrap")
    owner = runpy.run_path(str(HERE / "task_owner.py"))
    limits = owner["RESOURCE_LIMITS"]
    deadline = time.monotonic() + seconds
    budget = validation_budget()
    with ExitStack() as stack:
        governor = limits["admit"](seconds)
        stack.callback(governor.close)
        budget["tmpfs_bytes"] = min(budget["tmpfs_bytes"], governor.budget["rss_bytes"] // 2)
        target = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="cli-open-validation-")))
        snapshot = exact_snapshot(root, tree, target, git, deadline, budget, governor.poll)
        remaining(deadline, "snapshot preparation")
        with owner["managed"](
            sandbox(backend, [(target, "/snapshot")],
                    [sys.executable, "-I", "-B", "-c", WORKER, os.readlink("/proc/self/ns/net"),
                     os.readlink("/proc/self/ns/pid"), *command],
                    tmpfs_bytes=budget["tmpfs_bytes"]),
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env={},
        ) as child:
            output, log = capture_output(child, deadline, budget["log_bytes"], governor.poll)
            governor.poll(force=True)
            remaining(deadline, "test execution")
            return {
                "treeish": tree, "exit_code": child.returncode, "output": output, "log": log,
                "snapshot": snapshot, "validation_budget": budget, "resource_limits": governor.summary(),
            }
