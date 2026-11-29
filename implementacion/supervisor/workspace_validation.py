"""Validate the pinned commit on a reviewed ref inside a disposable sandbox."""
from contextlib import ExitStack
import os
from pathlib import Path, PurePosixPath
import re
import resource
import runpy
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time

HERE = Path(__file__).resolve().parent
MAX_ARCHIVE = 32 * 1024 * 1024
MAX_LOG = 65536
WORKER = """
import os
import shutil
import sys

host_net, host_pid, *command = sys.argv[1:]
if os.readlink("/proc/self/ns/net") == host_net or os.readlink("/proc/self/ns/pid") == host_pid:
    raise SystemExit(125)
shutil.copytree("/snapshot", "/tmp/work")
os.chdir("/tmp/work")
os.execvpe(command[0], command, {"PATH": "/usr/bin:/bin", "HOME": "/tmp"})
"""


def extract_snapshot(archive, target):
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
    with ExitStack() as stack:
        governor = limits["admit"](seconds)
        stack.callback(governor.close)
        target = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="cli-open-validation-")))
        with tempfile.TemporaryFile() as archive:
            def limit_archive():
                _, hard = resource.getrlimit(resource.RLIMIT_FSIZE)
                bound = MAX_ARCHIVE if hard == resource.RLIM_INFINITY else min(hard, MAX_ARCHIVE)
                resource.setrlimit(resource.RLIMIT_FSIZE, (bound, bound))

            subprocess.run(
                [git["GIT"], "-c", "core.hooksPath=/dev/null", "-C", str(root), "archive", "--format=tar", tree],
                stdout=archive, stderr=subprocess.DEVNULL, env=git["ENV"], preexec_fn=limit_archive,
                timeout=max(0.001, deadline - time.monotonic()), check=True,
            )
            archive.seek(0)
            extract_snapshot(archive, target)
        if time.monotonic() >= deadline:
            raise TimeoutError("validation expired during snapshot preparation")
        with tempfile.TemporaryFile() as log, owner["managed"](
            sandbox(backend, [(target, "/snapshot")],
                    [sys.executable, "-I", "-B", "-c", WORKER, os.readlink("/proc/self/ns/net"),
                     os.readlink("/proc/self/ns/pid"), *command],
                    tmpfs_bytes=64 * 1024 * 1024),
            stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, env={},
        ) as child:
            while child.poll() is None:
                governor.poll()
                if time.monotonic() >= deadline:
                    raise TimeoutError("validation deadline exceeded")
                if os.fstat(log.fileno()).st_size > MAX_LOG:
                    raise ValueError("validation output exceeded its limit")
                time.sleep(0.025)
            governor.poll(force=True)
            log.seek(0)
            output = log.read(MAX_LOG + 1)
            if len(output) > MAX_LOG or time.monotonic() >= deadline:
                raise ValueError("validation exceeded its output or time limit")
            return {
                "treeish": tree, "exit_code": child.returncode,
                "output": output.decode("utf-8", errors="replace"), "resource_limits": governor.summary(),
            }
