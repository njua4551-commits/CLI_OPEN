"""Bounded admission and resource observation for one supervised task.

The supervisor calls `admit` once, before it starts the gateway and the native
host. Enforcement uses inherited rlimits, a sampled task-tree monitor and a
bounded number of concurrent supervised tasks. A delegated cgroup v2 hierarchy
is used when the current user can create and join one; otherwise the module
reports that cgroup limits are unavailable and keeps the portable path.

Advisory observations (sampled peaks and PSI pressure) are reported separately
from the limits that are actually enforced. The module never requires root and
never changes host-wide settings or unrelated processes.
"""
import fcntl
import os
from pathlib import Path
import runpy
import shutil
import tempfile

HERE = Path(__file__).resolve().parent
_core = runpy.run_path(str(HERE / "task_limits.py"))

CGROUP_ROOT = Path("/sys/fs/cgroup")
PRESSURE_ROOT = Path("/proc/pressure")
CONCURRENCY_ENV = "CLI_OPEN_TASK_CONCURRENCY"
MAX_CONCURRENCY = 4
MODES = ("off", "advisory", "enforce")


def concurrency_limit(env=None, cpus=None):
    """Return the bounded number of concurrent supervised tasks."""
    env = os.environ if env is None else env
    cpus = len(os.sched_getaffinity(0)) if cpus is None else cpus
    limit = min(MAX_CONCURRENCY, max(2, cpus // 2))
    if CONCURRENCY_ENV in env:
        raw = env[CONCURRENCY_ENV]
        if not raw.isdigit():
            raise ValueError(f"{CONCURRENCY_ENV} must be a positive integer")
        limit = int(raw)
        if not 1 <= limit <= MAX_CONCURRENCY:
            raise ValueError(f"{CONCURRENCY_ENV} must be between 1 and {MAX_CONCURRENCY}")
    return limit


def pressure(root=PRESSURE_ROOT):
    """Read Linux PSI pressure, returning only the resources present."""
    observed = {}
    for resource in ("cpu", "memory", "io"):
        try:
            lines = (root / resource).read_text(encoding="ascii").splitlines()
        except OSError:
            continue
        entry = {}
        for line in lines:
            fields = line.split()
            if not fields:
                continue
            values = {}
            for field in fields[1:]:
                key, _, value = field.partition("=")
                try:
                    values[key] = int(value) if key == "total" else round(float(value), 2)
                except ValueError:
                    values = {}
                    break
            if values:
                entry[fields[0]] = values
        if entry:
            observed[resource] = entry
    return observed


def cgroup(root=CGROUP_ROOT):
    """Report whether a delegated cgroup v2 hierarchy can bound this task."""
    controllers = root / "cgroup.controllers"
    subtree = root / "cgroup.subtree_control"
    try:
        available = set(controllers.read_text(encoding="ascii").split())
    except OSError:
        return {"available": False, "reason": "no cgroup v2 hierarchy", "controllers": []}
    writable = os.access(root, os.W_OK) and os.access(subtree, os.W_OK)
    required = {"cpu", "memory", "pids"}
    if not writable:
        return {"available": False, "reason": "hierarchy is not delegated to this user",
                "controllers": sorted(available)}
    if not required <= available:
        return {"available": False, "reason": "required controllers are missing",
                "controllers": sorted(available)}
    return {"available": True, "reason": None, "controllers": sorted(available)}


def attach(values, root=CGROUP_ROOT, pid=None):
    """Join a fresh per-task cgroup and apply its enforced limits."""
    pid = os.getpid() if pid is None else pid
    path = root / f"cli-open-task-{pid}"
    path.mkdir(mode=0o700)
    try:
        (path / "pids.max").write_text(str(int(values["processes"])), encoding="ascii")
        (path / "memory.max").write_text(str(int(values["rss_bytes"])), encoding="ascii")
        (path / "cpu.max").write_text("max 100000", encoding="ascii")
        (path / "cgroup.procs").write_text(str(pid), encoding="ascii")
    except OSError:
        shutil.rmtree(path, ignore_errors=True)
        raise
    return str(path)


def slot_directory(base=None):
    """Return the private directory that holds concurrency slots."""
    base = Path(tempfile.gettempdir()) / "cli-open-governor" if base is None else Path(base)
    base.mkdir(mode=0o700, exist_ok=True)
    info = base.stat()
    if info.st_uid != os.geteuid() or info.st_mode & 0o077:
        raise ValueError("invalid governor directory")
    return base


def acquire(base, limit):
    """Take one non-blocking concurrency slot, or report saturation."""
    for index in range(limit):
        handle = open(base / f"slot-{index}.lock", "a+b")
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            handle.close()
            continue
        return index, handle
    return None


class Governor:
    """Own the admitted limits and release them with the task."""

    def __init__(self, mode):
        self.mode = mode
        self.monitor = None
        self.slot = None
        self.cgroup_path = None
        self.enforced = None
        self.closed = False

    def observe(self, root):
        self.monitor = _core["Monitor"](
            root, self.budget, terminate=self.mode == "enforce",
        )
        self.monitor.start()

    def close(self):
        if self.closed:
            return
        self.closed = True
        if self.monitor is not None:
            self.monitor.stop()
            self.monitor.join(timeout=2)
        if self.slot is not None:
            index, handle = self.slot
            self.slot = None
            try:
                fcntl.flock(handle, fcntl.LOCK_UN)
            finally:
                handle.close()
        if self.cgroup_path is not None:
            path, self.cgroup_path = Path(self.cgroup_path), None
            try:
                path.rmdir()
            except OSError:
                # The caller still holds the cgroup; leave it visible rather
                # than forcing a host-wide change.
                pass

    def advisory(self):
        if self.mode == "off" or self.monitor is None:
            return None
        result = dict(self.monitor.result)
        result["pressure"] = pressure()
        return result

    def summary(self):
        if self.mode == "off":
            return {"mode": self.mode, "isolation": "none", "enforced": None, "advisory": None}
        if self.cgroup_path:
            isolation = "cgroup-v2+monitor"
        elif self.mode == "enforce":
            isolation = "rlimits+monitor"
        else:
            isolation = "observe-only"
        return {
            "mode": self.mode,
            "isolation": isolation,
            "budget": self.budget,
            "enforced": self.enforced,
            "cgroup": self.cgroup_path,
            "advisory": self.advisory(),
        }


def admit(deadline, *, mode="enforce", env=None, concurrency_base=None, root=None):
    """Admit one supervised task within bounded host resources.

    In enforce mode admission is rejected when every concurrency slot is taken
    or the host cgroup setup fails while it was expected to be available.
    """
    if mode not in MODES:
        raise ValueError("invalid resource limit mode")
    env = os.environ if env is None else env
    governor = Governor(mode)
    governor.budget = _core["budget"](deadline, env=env)
    if mode == "off":
        return governor
    if mode == "enforce":
        base = slot_directory(concurrency_base)
        limit = concurrency_limit(env)
        governor.slot = acquire(base, limit)
        if governor.slot is None:
            raise ValueError("host supervised task concurrency is saturated")
    root = os.getpid() if root is None else root
    try:
        governor.observe(root)
        if mode == "enforce":
            governor.enforced = _core["apply"](governor.budget, address_space=False)
            governor.enforced["concurrency"] = {"limit": limit, "slot": governor.slot[0]}
            governor.enforced["monitor"] = "terminate"
            available = cgroup()
            if available["available"]:
                try:
                    governor.cgroup_path = attach(governor.budget)
                except OSError:
                    governor.cgroup_path = None
            governor.enforced["cgroup"] = available
    except Exception:
        governor.close()
        raise
    return governor
