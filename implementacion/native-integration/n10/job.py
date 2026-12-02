"""One-shot N10 review worker. Only the trusted launcher creates its descriptor."""
import io
import json
import os
from pathlib import Path
import runpy
import signal
import stat
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
SUPERVISOR = ROOT / "implementacion/supervisor"
REVIEW = runpy.run_path(str(SUPERVISOR / "native_review.py"))
WORKSPACE = runpy.run_path(str(SUPERVISOR / "workspace.py"))
MAX_PLAN = WORKSPACE["MAX_REQUEST"] + 32768
FIELDS = {"database", "session", "base", "approval", "command", "seconds",
          "command_approval", "proposal"}


def read_private(path, limit):
    path = Path(path).absolute()
    if path.resolve(strict=True) != path:
        raise ValueError("N10 requires canonical private file")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
                or stat.S_IMODE(info.st_mode) != 0o600 or info.st_nlink != 1
                or not 2 <= info.st_size <= limit):
            raise ValueError("N10 requires owner-only bounded file")
        raw = stream.read(limit + 1)
        if len(raw) != info.st_size:
            raise ValueError("N10 private file changed")
    def unique(pairs):
        value = {}
        for key, item in pairs:
            if key in value:
                raise ValueError("N10 duplicate field")
            value[key] = item
        return value
    return path, json.loads(raw, object_pairs_hook=unique)


def write_private(path, value):
    raw = json.dumps(value, ensure_ascii=True, separators=(",", ":")).encode("ascii")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def validate_plan(value, project, session, database):
    if not isinstance(value, dict) or set(value) != FIELDS:
        raise ValueError("N10 invalid plan fields")
    if (value["session"] != session or value["database"] != database
            or not isinstance(database, str) or not Path(database).is_absolute()):
        raise ValueError("N10 must use the selected existing native database and session")
    edits = WORKSPACE["parse_request"](io.BytesIO(json.dumps(value["proposal"], ensure_ascii=True).encode("ascii")))
    if not isinstance(value["command"], list):
        raise ValueError("N10 command must be an explicit argv array")
    expected = REVIEW["prepare_review"](project, database, session, value["base"],
                                         value["approval"], value["command"], value["seconds"])
    if value["command_approval"] != expected["command_approval"]:
        raise ValueError("N10 command approval mismatch")
    return {**value, "proposal": {"edits": edits}}


def prepare_host(plan_path, project, session, database, directory, report):
    path, value = read_private(plan_path, MAX_PLAN)
    if path.is_relative_to(project) or path.is_relative_to(ROOT):
        raise ValueError("N10 plan must be outside the worktree and runtime")
    plan = validate_plan(value, project, session, database)
    import secrets
    host = directory / "n10-host.json"
    copied = directory / "n10-plan.json"
    write_private(copied, plan)
    write_private(host, {"session": session, "directory": str(project),
                         "token": secrets.token_hex(32), "python": str(Path(sys.executable).resolve()),
                         "worker": str(Path(__file__).resolve()), "plan": str(copied),
                         "report": str(report), "seconds": plan["seconds"]})
    return host


def run(host_path):
    host_path, host = read_private(host_path, 16384)
    _, plan = read_private(host["plan"], MAX_PLAN)
    root = Path(host["directory"])
    plan = validate_plan(plan, root, host["session"], plan["database"])
    sandbox = runpy.run_path(str(SUPERVISOR / "__main__.py"))["bubblewrap_command"]
    result = REVIEW["run_bound_review"](
        root, Path(plan["database"]), plan["session"], plan["base"], plan["proposal"],
        plan["approval"], plan["command"], plan["seconds"], plan["command_approval"], sandbox)
    write_private(Path(host["report"]), result)
    # Native Job receives only fixed status, never raw logs or proposal text.
    if result["outcome"] not in ("passed", "failed"):
        return 1
    print(result["outcome"], flush=True)
    return 0


def terminate(signum, _frame):
    raise SystemExit(128 + signum)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, terminate)
    try:
        if len(sys.argv) != 2:
            raise ValueError("N10 host argument required")
        raise SystemExit(run(sys.argv[1]))
    except (OSError, ValueError, subprocess.SubprocessError, RecursionError, KeyError, TypeError):
        print("N10 review rejected or uncertain", file=sys.stderr)
        raise SystemExit(1)
