"""Measure fixed synthetic regressions without changing their permissions or concurrency."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import runpy
import signal
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
INTERVAL = 0.1
TIMEOUT = 75
FIXTURES = {
    "context": "tests/fase7-contexto.py",
    "review": "tests/fase5-review.py",
    "recovery": "tests/fase6-d07-restart.py",
    "production-read": "tests/d0710-task.py",
    "production-mcp": "tests/d0714-task.py",
}
NATIVE_READ_PROFILES = ("native-read", "native-named-read", "native-cancel", "native-restart")
SUPERVISED_READ_PROFILES = ("supervised-read", "supervised-cancel", "supervised-restart")
READ_PROFILES = (*NATIVE_READ_PROFILES, *SUPERVISED_READ_PROFILES)
EDIT_PROFILES = ("native-edit", "supervised-edit")


def verified_artifacts():
    suite = runpy.run_path(str(ROOT / "tests/run-suite.py"))
    paths, manifest = [], {}
    for name, expected in suite["ARTIFACTS"].items():
        path = ROOT / ".fase1" / name
        if not path.is_file():
            raise SystemExit(f"BLOCKED: missing pinned artifact: {name}")
        with path.open("rb") as artifact:
            digest = hashlib.file_digest(artifact, "sha256").hexdigest()
        official = path.name == "opencode" and digest == suite["OFFICIAL_OPENCODE_SHA"]
        if digest != expected and not official:
            raise SystemExit(f"Unexpected pinned artifact: {name}")
        paths.append(path)
        manifest[name] = {"sha256": digest, "official_release": official}
    return paths, manifest


def command(workload, batch="single", artifacts=None, trace=False):
    if workload == "context":
        return [sys.executable, "-I", "-B", FIXTURES[workload]]
    paths, _ = verified_artifacts() if artifacts is None else artifacts
    bun, opencode = paths
    backend = shutil.which("bwrap", path="/usr/bin:/bin")
    if backend is None:
        raise SystemExit("Bubblewrap is required for the OpenCode workloads")
    if workload in EDIT_PROFILES:
        return [sys.executable, "-I", "-B", FIXTURES["review"], "--benchmark", workload.removesuffix("-edit")]
    if workload in SUPERVISED_READ_PROFILES:
        return [sys.executable, "-I", "-B", "tests/f8-read-profile.py", "supervised",
                "--batch", batch,
                *(["--startup-trace"] if trace else []),
                *(["--cancel"] if workload == "supervised-cancel" else []),
                *(["--recover"] if workload == "supervised-restart" else [])]
    if workload not in ("search", *NATIVE_READ_PROFILES):
        return [sys.executable, "-I", "-B", FIXTURES[workload]]
    supervisor = runpy.run_path(str(ROOT / "implementacion/supervisor/__main__.py"))
    program = ["/usr/bin/env", "HOME=/tmp", "/fixture/bun", "/tests/fase7-contexto-selectivo.ts", "/fixture/opencode"]
    if workload in NATIVE_READ_PROFILES:
        program = [sys.executable, "-I", "-B", "/tests/f8-read-profile.py", "native", "--cli", "/fixture/opencode",
                   "--batch", batch,
                   *(["--named"] if workload != "native-read" else []),
                   *(["--cancel"] if workload == "native-cancel" else []),
                   *(["--recover"] if workload == "native-restart" else [])]
    return supervisor["bubblewrap_command"](backend, [
        (bun, "/fixture/bun"), (opencode, "/fixture/opencode"),
        (ROOT / "tests", "/tests"), (ROOT / "implementacion", "/implementacion"),
    ], program)


def process_tree(root_pid):
    table = {}
    with os.scandir("/proc") as entries:
        for entry in entries:
            if not entry.name.isdecimal():
                continue
            try:
                with open(entry.path + "/stat", "rb") as stat_file:
                    values = stat_file.read().rsplit(b")", 1)[1].split()
            except (FileNotFoundError, ProcessLookupError, PermissionError):
                continue
            if values[0] != b"Z":
                table[int(entry.name)] = (
                    int(values[1]), max(0, int(values[21])), int(values[19]), int(values[11]), int(values[12]),
                )
    seen = {root_pid} & table.keys()
    pending = list(seen)
    children = {}
    for pid, (parent, *_) in table.items():
        children.setdefault(parent, []).append(pid)
    while pending:
        for child in children.get(pending.pop(), ()):
            if child not in seen:
                seen.add(child)
                pending.append(child)
    return (
        len(seen), sum(table[pid][1] for pid in seen) * os.sysconf("SC_PAGE_SIZE"),
        {(pid, table[pid][2]): table[pid][3:] for pid in seen},
    )


def identify_process(pid):
    try:
        args = Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")
    except (FileNotFoundError, ProcessLookupError, PermissionError):
        return "other"
    if any(arg.endswith(b"/task_run.ts") for arg in args[:3]):
        return "embedded_sdk"
    for arg in args[:4]:
        if arg.endswith(b"/implementacion/supervisor"):
            return "supervisor"
        if arg.endswith(b"/implementacion/gateway"):
            return "gateway"
        if arg in (b"/fixture/opencode", b"/fixture/bun"):
            return "native_workload"
    return "other"


def measure(args, home, *, cwd=ROOT, inherit_task_env=True):
    env = {"PATH": "/usr/bin:/bin", "HOME": home}
    for name in ("CLI_OPEN_TASK_ADAPTIVE", "CLI_OPEN_TASK_CONCURRENCY", "CLI_OPEN_TASK_RSS_BYTES"):
        if inherit_task_env and name in os.environ:
            env[name] = os.environ[name]
    with tempfile.TemporaryFile() as log:
        start = time.monotonic()
        with subprocess.Popen(args, cwd=cwd, stdout=log, stderr=log, start_new_session=True,
                              env=env) as child:
            peak_count = peak_tree_rss = 0
            samples = 0
            sampling_cpu = 0.0
            observed_cpu = {}
            roles = {}
            first_seen = {}
            try:
                while True:
                    pid, status, usage = os.wait4(child.pid, os.WNOHANG)
                    if pid:
                        child.returncode = os.waitstatus_to_exitcode(status)
                        break
                    if time.monotonic() - start >= TIMEOUT:
                        raise TimeoutError("Synthetic workload exceeded its deadline")
                    sample_started_wall = time.monotonic()
                    sample_started = time.process_time()
                    count, rss, cpu = process_tree(child.pid)
                    samples += 1
                    for identity in cpu.keys() - roles.keys():
                        role = identify_process(identity[0])
                        roles[identity] = role
                        first_seen[identity] = round(sample_started_wall - start, 3)
                    observed_cpu.update(cpu)
                    peak_count = max(peak_count, count)
                    peak_tree_rss = max(peak_tree_rss, rss)
                    sampling_cpu += time.process_time() - sample_started
                    time.sleep(INTERVAL)
            finally:
                if child.returncode is None:
                    # The unreaped child still owns this process-group ID.
                    try:
                        os.killpg(child.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    child.wait(timeout=5)
        wall = time.monotonic() - start
        ticks_per_second = os.sysconf("SC_CLK_TCK")
        sampled_user = sum(usage[0] for usage in observed_cpu.values()) / ticks_per_second
        sampled_system = sum(usage[1] for usage in observed_cpu.values()) / ticks_per_second
        cpu_by_role = {}
        for identity, cpu_ticks in observed_cpu.items():
            role = roles[identity]
            cpu_by_role[role] = cpu_by_role.get(role, 0) + sum(cpu_ticks)
        role_first_seen = {}
        for identity, value in first_seen.items():
            role = roles[identity]
            role_first_seen[role] = min(role_first_seen.get(role, value), value)
        processes = [
            {"role": roles[identity], "first_seen_seconds": first_seen[identity],
             "cpu_seconds": round(sum(observed_cpu[identity]) / ticks_per_second, 3)}
            for identity in sorted(observed_cpu, key=lambda item: (first_seen[item], roles[item]))
        ]
        log.seek(0)
        output = log.read().decode(errors="replace")
        if child.returncode:
            raise SystemExit(output)
        evidence = [line for line in output.splitlines() if line.startswith("PASS")]
        tokens = [json.loads(line) for line in output.splitlines() if line.startswith('{"baselineToolBytes":')]
        restart = [json.loads(line)["restartTiming"] for line in output.splitlines()
                   if line.startswith('{"restartTiming":')]
        production = [json.loads(line) for line in output.splitlines()
                      if line.startswith(('{"production_read_restart_seconds":', '{"production_mcp_restart_seconds":'))]
        comparison = [json.loads(line) for line in output.splitlines() if line.startswith('{"read_profile":')]
        review = [json.loads(line) for line in output.splitlines() if line.startswith('{"review_profile":')]
        adapter_rows = [json.loads(line.removeprefix("N18_MATCHED ")) for line in output.splitlines()
                        if line.startswith("N18_MATCHED ")]
        return {
            **({"n18_adapter_rows": adapter_rows} if adapter_rows else {}),
            "wall_seconds": round(wall, 3),
            "wait4_user_cpu_seconds": round(usage.ru_utime, 3),
            "wait4_system_cpu_seconds": round(usage.ru_stime, 3),
            "sampled_tree_user_cpu_seconds": round(sampled_user, 3),
            "sampled_tree_system_cpu_seconds": round(sampled_system, 3),
            "sampled_cpu_percent_one_core": round(100 * (sampled_user + sampled_system) / wall, 1),
            "sampled_cpu_seconds_by_role": {role: round(ticks / ticks_per_second, 3)
                                             for role, ticks in sorted(cpu_by_role.items())},
            "sampled_first_seen_seconds_by_role": role_first_seen,
            "sampled_processes": processes,
            "wait4_peak_rss_kib": usage.ru_maxrss,
            "sampled_peak_processes": peak_count,
            "sampled_peak_tree_rss_bytes": peak_tree_rss,
            "process_tree_samples": samples,
            "sampler_cpu_seconds": round(sampling_cpu, 6),
            "tool_output_estimates": tokens,
            "restart_timing": restart,
            "production_restart_timing": production,
            "read_comparison": comparison,
            "review_comparison": review,
            "evidence": evidence,
        }


def role_summary(trials, profiles):
    """Attribute startup and recovery CPU to process roles, cold and warm."""
    def median(values):
        return round(statistics.median(values), 3)

    summary = {}
    for profile in profiles:
        phases = {}
        for label, runs in (("cold", trials[:1]), ("warm", trials[1:])):
            if not runs:
                continue
            buckets = {"startup": {}, "recovery": {}}
            for trial in runs:
                run = trial[profile]
                rows = run.get("read_comparison") or [{}]
                cut = rows[0].get("recovery_start_seconds")
                for process in run["sampled_processes"]:
                    phase = "recovery" if cut is not None and process["first_seen_seconds"] >= cut else "startup"
                    bucket = buckets[phase].setdefault(process["role"], {"cpu": [], "first": []})
                    bucket["cpu"].append(process["cpu_seconds"])
                    bucket["first"].append(process["first_seen_seconds"])
            phases[label] = {
                phase: {role: {"cpu_seconds_median": median(value["cpu"]),
                              "first_seen_seconds_median": median(value["first"]),
                              "observed_runs": len(value["cpu"])}
                        for role, value in sorted(roles.items())}
                for phase, roles in ((phase, buckets[phase]) for phase in ("startup", "recovery")) if roles
            }
        summary[profile] = phases
    return summary


TRACE_ORDER = (
    "import_start", "entry", "settings", "optional_modules_ready", "host_create_begin", "sdk_created",
    "gateway_admitted", "driver_connected", "recovery_checks_done", "barrier_open",
    "host_ready", "dispatch_begin", "dispatch_return", "first_provider", "first_read",
    "session_idle", "result_ready",
)


def host_events(events):
    """Pick the task host that produced the result and order its marks."""
    groups = {}
    for event in events:
        groups.setdefault(event["pid"], []).append(event)
    if not groups:
        return []
    chosen = max(groups.values(), key=lambda group: (
        any(event["event"] == "result_ready" for event in group), len(group)))
    return sorted(chosen, key=lambda event: event["ms"])


def trace_summary(trials, profiles):
    """Summarize the fixed SDK startup trace by stage for each profile."""
    def median(values):
        return round(statistics.median(values), 4)

    summary = {}
    for profile in profiles:
        events = []
        for trial in trials:
            rows = trial[profile].get("read_comparison") or [{}]
            events.append(host_events(rows[0].get("sdk_trace") or []))
        present = [group for group in events if group]
        if not present:
            continue
        cumulative, stages = {}, {}
        for group in present:
            marks = {}
            for event in group:
                marks.setdefault(event["event"], event["ms"])
            names = [name for name in TRACE_ORDER if name in marks]
            # Absolute marks are monotonic milliseconds since process start, so
            # the first mark also covers runtime boot and module evaluation.
            for name in names:
                cumulative.setdefault(name, []).append(marks[name] / 1000)
            for previous, name in zip(names, names[1:]):
                stages.setdefault(f"{previous}->{name}", []).append(
                    (marks[name] - marks[previous]) / 1000)
        stages = {name: median(values) for name, values in stages.items()}
        summary[profile] = {
            "observed_runs": len(present),
            "boot_seconds": median(cumulative["import_start"]) if "import_start" in cumulative else None,
            "sdk_import_seconds": stages.get("import_start->entry"),
            "cumulative_seconds": {name: median(values) for name, values in cumulative.items()},
            "stage_seconds": stages,
            "sdk_created_seconds": median(cumulative["sdk_created"]) if "sdk_created" in cumulative else None,
            "first_provider_seconds": median(cumulative["first_provider"]) if "first_provider" in cumulative else None,
            "first_read_seconds": median(cumulative["first_read"]) if "first_read" in cumulative else None,
            "result_ready_seconds": median(cumulative["result_ready"]) if "result_ready" in cumulative else None,
        }
    return summary


def summarize(results):
    metrics = (
        "wall_seconds", "wait4_user_cpu_seconds", "wait4_system_cpu_seconds",
        "sampled_cpu_percent_one_core", "sampled_peak_tree_rss_bytes",
        "sampled_peak_processes", "sampler_cpu_seconds",
    )
    summary = {}
    for metric in metrics:
        values = [result[metric] for result in results]
        summary[metric] = {
            "min": min(values), "median": statistics.median(values), "max": max(values),
        }
    return summary


def main():
    comparison = runpy.run_path(str(ROOT / "tests/f8_comparison.py"))
    pairs = comparison["PAIRS"]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workload", choices=(*FIXTURES, "search", *READ_PROFILES, *EDIT_PROFILES, *pairs))
    parser.add_argument("--runs", type=int, choices=(1, 2, 3), default=2)
    parser.add_argument("--batch", choices=("single", "serial", "parallel"), default="single")
    parser.add_argument("--home-mode", choices=("fresh", "reuse"), default="fresh",
                        help="fresh HOME per trial, or one HOME reused across trials (warm)")
    parser.add_argument("--startup-trace", action="store_true",
                        help="Collect the supervised SDK startup trace (supervised workloads only)")
    options = parser.parse_args()
    if platform.system() != "Linux":
        raise SystemExit("The current measurement harness requires Linux")
    if options.batch != "single" and options.workload not in ("native-named-read", "supervised-read", "matched-read"):
        parser.error("batch mode requires native-named-read, supervised-read or matched-read")
    if options.startup_trace and not (
            options.workload in SUPERVISED_READ_PROFILES or options.workload == "matched-read"):
        parser.error("--startup-trace requires a supervised read workload or matched-read")
    if options.workload != "context" and os.geteuid() == 0:
        raise SystemExit("BLOCKED: OpenCode measurements require an unprivileged user")
    artifacts = None if options.workload == "context" else verified_artifacts()
    if options.workload == "search" and not shutil.which("rg", path="/usr/bin:/bin"):
        raise SystemExit("BLOCKED: search measurements require ripgrep")
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, timeout=10).strip()
    dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, timeout=10))
    report = {
        "workload": options.workload, "sample_interval_seconds": INTERVAL,
        "batch": options.batch, "home_mode": options.home_mode,
        "git_head": head, "git_dirty": dirty,
        "artifacts": {} if artifacts is None else artifacts[1],
        "host": {"architecture": platform.machine(), "logical_cpus": os.cpu_count(),
                 "kernel": platform.release(), "python": platform.python_version(),
                 "affinity_cpus": len(os.sched_getaffinity(0)),
                 "ram_bytes": os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")},
        "limitations": [
            "Synthetic provider; no actual model usage or billing.",
            "Fresh temporary HOME per run; OS caches are not flushed.",
            "Sampled RSS may count shared pages and miss short-lived children.",
            "Paired deltas include differing launcher and isolation placement.",
            "Tool calls count distinct observed tool-result IDs, not native dispatches.",
            "Startup trace marks are wall-clock timestamps emitted by one task host; they include scheduling noise.",
        ],
    }
    shared_home = tempfile.mkdtemp(prefix="cli-open-measure-") if options.home_mode == "reuse" else None

    def new_home():
        return shared_home or tempfile.mkdtemp(prefix="cli-open-measure-")

    def release(home):
        if shared_home is None:
            shutil.rmtree(home, ignore_errors=True)

    try:
        if options.workload in pairs:
            commands = {name: command(name, options.batch, artifacts, options.startup_trace)
                        for name in pairs[options.workload]}
            trials, order = [], []
            for index in range(options.runs):
                trial = {}
                profiles = comparison["order_for_trial"](options.workload, index)
                order.append(profiles)
                for name in profiles:
                    home = new_home()
                    try:
                        result = measure(commands[name], home)
                    finally:
                        release(home)
                    comparison["extract"](options.workload, name, result, options.batch)
                    trial[name] = result
                trials.append(trial)
            report.update(execution_order=order, runs=trials,
                          summary=comparison["summarize_pairs"](options.workload, trials, options.batch),
                          role_summary=role_summary(trials, pairs[options.workload]),
                          startup_trace=trace_summary(trials, pairs[options.workload]))
        else:
            args = command(options.workload, options.batch, artifacts, options.startup_trace)
            results = []
            for _ in range(options.runs):
                home = new_home()
                try:
                    results.append(measure(args, home))
                finally:
                    release(home)
            paired = [{options.workload: run} for run in results]
            report.update(runs=results, summary=summarize(results),
                          role_summary=role_summary(paired, (options.workload,)),
                          startup_trace=trace_summary(paired, (options.workload,)))
        print(json.dumps(report, indent=2, allow_nan=False))
    finally:
        if shared_home is not None:
            shutil.rmtree(shared_home, ignore_errors=True)


if __name__ == "__main__":
    main()
