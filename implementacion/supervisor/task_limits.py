"""Per-task resource admission for the supervised read task.

One admission point at the task owner applies inherited rlimits and a
task-tree monitor. The monitor enforces the shared CPU, RSS and process
budget without changing host-wide limits or unrelated processes.
"""
import math
import os
from pathlib import Path
import resource
import runpy
import signal
import threading

MIB = 1024 * 1024
DEFAULT_PROCESSES = 64
DEFAULT_FILE_BYTES = 128 * MIB
MAX_CPU_SECONDS = 3600
MAX_RSS_BYTES = 16 * 1024 * MIB
MIN_RSS_BYTES = 128 * MIB
TICKS = os.sysconf("SC_CLK_TCK")

ENVIRONMENT = {
    "cpu_seconds": "CLI_OPEN_TASK_CPU_SECONDS",
    "rss_bytes": "CLI_OPEN_TASK_RSS_BYTES",
    "processes": "CLI_OPEN_TASK_PROCESSES",
    "file_bytes": "CLI_OPEN_TASK_FILE_BYTES",
}


def _integer(value):
    if isinstance(value, bool):
        raise ValueError("boolean is not a size")
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdigit():
        return int(value)
    raise ValueError("resource limits must be positive integers")


def detect():
    """Report the host resources visible to the current task."""
    facts = runpy.run_path(str(Path(__file__).with_name("platform_policy.py")))["resource_facts"]()
    mem_available = facts["mem_available_bytes"] or 0
    try:
        pid_max = int(Path("/proc/sys/kernel/pid_max").read_text(encoding="ascii").strip())
    except (OSError, ValueError):
        pid_max = 32768
    return {"cpus": facts["cpus"], "mem_available_bytes": mem_available,
            "pid_max": pid_max}


def budget(deadline, *, cpus=None, mem_available=None, pid_max=None, env=None):
    """Derive a bounded shared budget for one supervised task."""
    host = detect()
    cpus = host["cpus"] if cpus is None else cpus
    mem_available = host["mem_available_bytes"] if mem_available is None else mem_available
    pid_max = host["pid_max"] if pid_max is None else pid_max
    env = os.environ if env is None else env
    if cpus < 1 or deadline <= 0:
        raise ValueError("invalid task budget inputs")
    values = {
        "cpu_seconds": math.ceil(deadline * min(cpus, 4)),
        "rss_bytes": max(MIN_RSS_BYTES, min(mem_available // 2 if mem_available else MIN_RSS_BYTES,
                                            MAX_RSS_BYTES)),
        "processes": min(DEFAULT_PROCESSES, max(8, pid_max // 512)),
        "file_bytes": DEFAULT_FILE_BYTES,
    }
    for key, name in ENVIRONMENT.items():
        if name not in env:
            continue
        value = _integer(env[name])
        if value <= 0:
            raise ValueError(f"{name} must be positive")
        values[key] = value
    values["cpu_seconds"] = min(values["cpu_seconds"], MAX_CPU_SECONDS)
    values["rss_bytes"] = min(max(values["rss_bytes"], MIN_RSS_BYTES), MAX_RSS_BYTES)
    values["processes"] = min(max(values["processes"], 4), 1024)
    values["file_bytes"] = min(values["file_bytes"], 4 * 1024 * MIB)
    return values


def apply(values, *, address_space=True):
    """Apply inherited rlimits at the single task admission point.

    Address-space limiting is optional: Bun reserves a large virtual mapping
    while resident memory stays bounded, so the supervisor enforces RSS from
    the sampled task tree and leaves RLIMIT_AS alone.
    """
    applied = {
        "cpu_seconds": int(values["cpu_seconds"]),
        "file_bytes": int(values["file_bytes"]),
        "address_space": bool(address_space),
    }
    def tighten(kind, requested):
        # Never relax a restriction inherited from the operator or service.
        inherited = resource.getrlimit(kind)
        effective = min([requested] + [limit for limit in inherited if limit != resource.RLIM_INFINITY])
        resource.setrlimit(kind, (effective, effective))
        return effective
    applied["cpu_seconds"] = tighten(resource.RLIMIT_CPU, applied["cpu_seconds"])
    if applied["address_space"]:
        applied["rss_bytes"] = tighten(resource.RLIMIT_AS, int(values["rss_bytes"]))
    applied["file_bytes"] = tighten(resource.RLIMIT_FSIZE, applied["file_bytes"])
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    return applied


def _stat(pid):
    try:
        raw = Path(f"/proc/{pid}/stat").read_bytes()
    except OSError:
        return None
    try:
        fields = raw.rsplit(b")", 1)[1].split()
        return {"ppid": int(fields[1]), "ticks": int(fields[11]) + int(fields[12]),
                "start": int(fields[19]), "rss_pages": max(0, int(fields[21]))}
    except (IndexError, ValueError):
        return None


def _rss(pid):
    try:
        for line in Path(f"/proc/{pid}/status").read_text(encoding="ascii").splitlines():
            if line.startswith("VmRSS:"):
                return int(line.split()[1]) * 1024
    except (OSError, IndexError, ValueError):
        pass
    return 0


def processes():
    """Return pid -> (ppid, starttime) for every visible process."""
    found = {}
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        info = _stat(int(entry.name))
        if info is not None:
            found[int(entry.name)] = (info["ppid"], info["start"], info["ticks"])
    return found


def sample(root):
    """Measure live descendants and retain process identities for cumulative CPU."""
    found = processes()
    children = {}
    for child, (parent, _, _) in found.items():
        children.setdefault(parent, []).append(child)
    members, pending = set(), [root]
    while pending:
        pid = pending.pop()
        if pid in members or pid not in found:
            continue
        members.add(pid)
        pending.extend(children.get(pid, ()))
    ticks = {}
    rss = 0
    for pid in members:
        info = _stat(pid)
        if info is None or info["start"] != found[pid][1]:
            continue
        ticks[(pid, info["start"])] = info["ticks"]
        rss += info["rss_pages"] * os.sysconf("SC_PAGE_SIZE")
    return {"processes": len(ticks), "rss_bytes": rss,
            "cpu_seconds": sum(ticks.values()) / TICKS, "cpu_ticks": ticks}


class CpuAccounting:
    """Lower bound on cumulative CPU, including previously sampled exited children."""

    def __init__(self):
        self.ticks = {}

    def update(self, ticks):
        for identity, value in ticks.items():
            self.ticks[identity] = max(self.ticks.get(identity, 0), value)
        return sum(self.ticks.values()) / TICKS


class Monitor(threading.Thread):
    """Enforce the shared task-tree budget and kill the owner on a breach."""

    def __init__(self, root, values, *, interval=0.25, on_violation=None, terminate=True):
        super().__init__(name="task-limits", daemon=True)
        self.root = root
        self.values = values
        self.interval = interval
        self.on_violation = on_violation
        self.terminate = terminate
        self.stopping = threading.Event()
        self.accounting = CpuAccounting()
        self.result = {"peak_processes": 0, "peak_rss_bytes": 0, "peak_cpu_seconds": 0.0,
                       "violation": None}

    def stop(self):
        self.stopping.set()

    def check(self):
        current = sample(self.root)
        if "cpu_ticks" in current:
            current["cpu_seconds"] = self.accounting.update(current["cpu_ticks"])
        self.result["peak_processes"] = max(self.result["peak_processes"], current["processes"])
        self.result["peak_rss_bytes"] = max(self.result["peak_rss_bytes"], current["rss_bytes"])
        self.result["peak_cpu_seconds"] = max(self.result["peak_cpu_seconds"], current["cpu_seconds"])
        if current["processes"] > self.values["processes"]:
            return "processes"
        if current["rss_bytes"] > self.values["rss_bytes"]:
            return "rss_bytes"
        if current["cpu_seconds"] > self.values["cpu_seconds"]:
            return "cpu_seconds"
        return None

    def run(self):
        while not self.stopping.wait(self.interval):
            violation = self.check()
            if violation is None:
                continue
            self.result["violation"] = violation
            if self.on_violation is not None:
                try:
                    self.on_violation(violation)
                except OSError:
                    pass
            if not self.terminate:
                # Observation mode records the breach and stops sampling.
                return
            try:
                os.kill(self.root, signal.SIGKILL)
            except OSError:
                pass
            return
