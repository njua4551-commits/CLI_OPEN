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
from contextlib import ExitStack
import math
import os
import stat
import time
from pathlib import Path
import runpy
import tempfile

HERE = Path(__file__).resolve().parent
_core = runpy.run_path(str(HERE / "task_limits.py"))
_platform = runpy.run_path(str(HERE / "platform_policy.py"))

CGROUP_ROOT = Path("/sys/fs/cgroup")
PRESSURE_ROOT = Path("/proc/pressure")
CONCURRENCY_ENV = "CLI_OPEN_TASK_CONCURRENCY"
MAX_CONCURRENCY = 4
MODES = ("off", "advisory", "enforce")


class ResourceAdmissionError(ValueError):
    """A resource rejection whose message contains only controlled text."""


class AdmissionBusy(ResourceAdmissionError):
    """Transient capacity rejection before task state or provider dispatch."""


def concurrency_limit(env=None, cpus=None):
    """Return the bounded number of concurrent supervised tasks."""
    env = os.environ if env is None else env
    cpus = _core["detect"]()["cpus"] if cpus is None else cpus
    limit = min(MAX_CONCURRENCY, max(1, cpus // 2))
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


def adaptive_limit(limit, host, observed, rss_budget):
    """Opt-in admission cap, not a native agent scheduler or a hard memory limit.

    Missing or invalid host/PSI observations conservatively permit one task.
    Keep half of available memory uncommitted by this heuristic. Thresholds
    are provisional and must be measured before making this policy a default.
    """
    try:
        cpu = float(observed["cpu"]["some"]["avg10"])
        memory = float(observed["memory"]["some"]["avg10"])
        if not all(math.isfinite(value) and 0 <= value <= 100 for value in (cpu, memory)):
            return 1
        if cpu >= 20 or memory >= 2:
            return 1
        cpus = _core["_integer"](host["cpus"])
        available = _core["_integer"](host["mem_available_bytes"])
        if cpus < 2 or available <= 0 or rss_budget <= 0:
            return 1
        return max(1, min(limit, cpus // 2, available // (2 * rss_budget)))
    except (KeyError, TypeError, ValueError, OverflowError, ZeroDivisionError):
        return 1


def cgroup(root=CGROUP_ROOT):
    """Report whether a delegated cgroup v2 hierarchy can bound this task."""
    controllers = root / "cgroup.controllers"
    try:
        available = set(controllers.read_text(encoding="ascii").split())
    except OSError:
        return {"available": False, "reason": "no cgroup v2 hierarchy", "controllers": []}
    subtree = root / "cgroup.subtree_control"
    writable = os.access(root, os.W_OK) and os.access(subtree, os.W_OK)
    required = {"cpu", "memory", "pids"}
    if not writable:
        return {"available": False, "reason": "hierarchy is not delegated to this user",
                "controllers": sorted(available)}
    if not required <= available:
        return {"available": False, "reason": "required controllers are missing",
                "controllers": sorted(available)}
    if not required <= set(subtree.read_text(encoding="ascii").split()):
        return {"available": False, "reason": "required subtree controllers are disabled",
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
        path.rmdir()
        raise
    return str(path)


def slot_directory(base=None):
    """Return the private directory that holds concurrency slots."""
    base = Path(tempfile.gettempdir()) / "cli-open-governor" if base is None else Path(base)
    base.mkdir(mode=0o700, exist_ok=True)
    info = base.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o700:
        raise ValueError("invalid governor directory")
    return base


def open_slot(path):
    fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
                or info.st_nlink != 1 or info.st_mode & 0o022):
            raise ValueError("invalid governor slot")
        return os.fdopen(fd, "r+b")
    except BaseException:
        os.close(fd)
        raise


def acquire(base, limit, *, lock_wait=0.25):
    """Count all occupied slots before admitting under the current cap."""
    with open_slot(base / "admission.lock") as admission, ExitStack() as probes:
        deadline = time.monotonic() + lock_wait
        while True:
            try:
                fcntl.flock(admission, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise AdmissionBusy("supervised task admission is busy") from None
                time.sleep(min(0.005, max(0, deadline - time.monotonic())))
        occupied = 0
        free = []
        for index in range(MAX_CONCURRENCY):
            handle = probes.enter_context(open_slot(base / f"slot-{index}.lock"))
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                occupied += 1
            else:
                free.append((index, handle))
        if occupied >= limit or not free:
            return None
        index, handle = free[0]
        # Retain the same locked file description after closing the probes.
        return index, os.fdopen(os.dup(handle.fileno()), "r+b")


class Governor:
    """Own the admitted limits and release them with the task."""

    def __init__(self, mode):
        self.mode = mode
        self.monitor = None
        self.slot = None
        self.cgroup_path = None
        self.cgroup_origin = None
        self.enforced = None
        self.closed = False
        self.next_sample = 0.0
        self.admission = None

    def observe(self, root):
        # The owner polls synchronously: no thread before Popen(preexec_fn=...)
        # and no SIGKILL of the owner that would bypass ExitStack cleanup.
        self.monitor = _core["Monitor"](root, self.budget, terminate=False)

    def poll(self, *, force=False):
        if self.monitor is None or self.closed:
            return
        now = time.monotonic()
        if not force and now < self.next_sample:
            return
        self.next_sample = now + self.monitor.interval
        violation = self.monitor.check()
        if violation is not None:
            if self.monitor.result["violation"] is None:
                self.monitor.result["violation"] = violation
            if self.mode == "enforce":
                raise ResourceAdmissionError("supervised resource budget exceeded: " + violation)

    def close(self):
        if self.closed:
            return
        self.closed = True
        try:
            if self.cgroup_path is not None:
                path = Path(self.cgroup_path)
                self.cgroup_origin.write_text(str(os.getpid()), encoding="ascii")
                path.rmdir()
                self.cgroup_path = None
        finally:
            if self.slot is not None:
                _, handle = self.slot
                self.slot = None
                handle.close()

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
            "cpu_guarantees": {"per_process_rlimit": self.mode == "enforce",
                               "hard_aggregate_rate": False,
                               "exact_aggregate_cpu": False,
                               "aggregate_monitor_sampled": self.mode == "enforce"},
            "admission": self.admission,
        }


def admit(deadline, *, mode="enforce", env=None, concurrency_base=None, root=None, wait_seconds=0):
    """Admit one supervised task within bounded host resources.

    In enforce mode admission is rejected when every concurrency slot is taken
    or the host cgroup setup fails while it was expected to be available.
    """
    if not _platform["current"]()["supervised_candidate"]:
        raise ResourceAdmissionError("Supervised resource backend unavailable for this platform")
    if mode not in MODES or not 0 <= wait_seconds <= 60:
        raise ValueError("invalid resource limit mode or admission wait")
    if wait_seconds and mode != "enforce":
        raise ValueError("admission wait requires enforced resources")
    env = os.environ if env is None else env
    governor = Governor(mode)
    governor.budget = _core["budget"](deadline, env=env)
    if mode == "off":
        return governor
    if mode == "enforce":
        base = slot_directory(concurrency_base)
        configured = concurrency_limit(env)
        adaptive = env.get("CLI_OPEN_TASK_ADAPTIVE", "0")
        if adaptive not in ("0", "1"):
            raise ValueError("CLI_OPEN_TASK_ADAPTIVE must be 0 or 1")
        started = time.monotonic()
        until = started + wait_seconds
        while True:
            limit = configured
            if adaptive == "1":
                limit = adaptive_limit(configured, _core["detect"](), pressure(), governor.budget["rss_bytes"])
            try:
                lock_wait = min(0.25, max(0, until - time.monotonic())) if wait_seconds else 0.25
                governor.slot = acquire(base, limit, lock_wait=lock_wait)
            except AdmissionBusy:
                if time.monotonic() >= until:
                    raise
            if governor.slot is not None:
                if wait_seconds and time.monotonic() > until:
                    governor.slot[1].close()
                    governor.slot = None
                    raise AdmissionBusy("supervised task admission wait expired")
                break
            remaining = until - time.monotonic()
            if remaining <= 0:
                raise AdmissionBusy("host supervised task concurrency is saturated")
            time.sleep(min(0.1, remaining))
        governor.admission = {"configured_limit": configured, "effective_limit": limit,
                              "adaptive": adaptive == "1",
                              "wait_seconds": round(time.monotonic() - started, 3)}
    root = os.getpid() if root is None else root
    try:
        governor.observe(root)
        if mode == "enforce":
            governor.enforced = _core["apply"](governor.budget, address_space=False)
            governor.enforced["concurrency"] = {"limit": limit, "slot": governor.slot[0]}
            governor.enforced["monitor"] = "sampled-owner-unwind"
            available = cgroup()
            if available["available"]:
                try:
                    membership = next(line[3:] for line in Path("/proc/self/cgroup").read_text().splitlines()
                                      if line.startswith("0::"))
                    origin = CGROUP_ROOT / membership.lstrip("/") / "cgroup.procs"
                    if not os.access(origin, os.W_OK):
                        raise PermissionError("cannot return to original cgroup")
                    governor.cgroup_origin = origin
                    governor.cgroup_path = attach(governor.budget)
                except (OSError, StopIteration):
                    governor.cgroup_path = None
                    available = {**available, "reason": "per-task cgroup attachment failed"}
            governor.enforced["cgroup"] = {**available, "attached": governor.cgroup_path is not None}
    except Exception:
        governor.close()
        raise
    return governor
