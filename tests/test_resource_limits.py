from contextlib import ExitStack
import hashlib
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
SUPERVISOR = ROOT / "implementacion" / "supervisor"
MIB = 1024 * 1024


def module(name):
    return runpy.run_path(str(SUPERVISOR / name))


def run_python(code):
    return subprocess.run([sys.executable, "-I", "-B", "-c", code],
                          capture_output=True, text=True, timeout=60)


class TaskLimitsTest(unittest.TestCase):
    def test_budget_derives_and_clamps_from_the_host(self):
        limits = module("task_limits.py")
        values = limits["budget"](30, cpus=2, mem_available=64 * MIB, pid_max=1000, env={})
        self.assertEqual(values["cpu_seconds"], 60)
        self.assertEqual(values["rss_bytes"], 128 * MIB)
        self.assertEqual(values["processes"], 8)
        self.assertEqual(values["file_bytes"], 128 * MIB)
        overridden = limits["budget"](30, cpus=2, mem_available=64 * MIB, pid_max=1000,
                                     env={"CLI_OPEN_TASK_PROCESSES": "6"})
        self.assertEqual(overridden["processes"], 6)
        for invalid in ("0", "-1", "many"):
            with self.assertRaises(ValueError):
                limits["budget"](30, cpus=2, mem_available=MIB, pid_max=1000,
                                 env={"CLI_OPEN_TASK_PROCESSES": invalid})

    def test_apply_keeps_address_space_advisory(self):
        code = (
            "import json, resource, runpy\n"
            f"limits = runpy.run_path({str(SUPERVISOR / 'task_limits.py')!r})\n"
            "applied = limits['apply']({'cpu_seconds': 5, 'rss_bytes': %d, 'file_bytes': %d},"
            " address_space=False)\n"
            "print(json.dumps({'applied': applied, 'cpu': resource.getrlimit(resource.RLIMIT_CPU),"
            " 'as': resource.getrlimit(resource.RLIMIT_AS),"
            " 'fsize': resource.getrlimit(resource.RLIMIT_FSIZE)}))\n" % (64 * MIB, 32 * MIB)
        )
        result = run_python(code)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["cpu"], [5, 5])
        self.assertEqual(report["as"], [-1, -1])
        self.assertEqual(report["fsize"], [32 * MIB, 32 * MIB])
        self.assertFalse(report["applied"]["address_space"])
        self.assertNotIn("rss_bytes", report["applied"])

    def test_monitor_scores_a_synthetic_breach(self):
        limits = module("task_limits.py")
        # runpy returns a copy of the globals, so patch the live namespace used
        # by the monitor rather than the returned mapping.
        limits["Monitor"].check.__globals__["sample"] = (
            lambda root: {"processes": 9, "rss_bytes": 0, "cpu_seconds": 0.0})
        monitor = limits["Monitor"](os.getpid(), {"processes": 4, "rss_bytes": MIB, "cpu_seconds": 1})
        self.assertEqual(monitor.check(), "processes")
        monitor = limits["Monitor"](os.getpid(), {"processes": 4, "rss_bytes": MIB, "cpu_seconds": 1},
                                    interval=0.01, terminate=False)
        monitor.start()
        deadline = time.monotonic() + 2
        while monitor.is_alive() and time.monotonic() < deadline:
            time.sleep(0.01)
        monitor.join(timeout=1)
        self.assertFalse(monitor.is_alive())
        self.assertEqual(monitor.result["violation"], "processes")

    def test_monitor_terminates_a_real_child_on_breach(self):
        limits = module("task_limits.py")
        limits["Monitor"].check.__globals__["sample"] = (
            lambda root: {"processes": 99, "rss_bytes": 0, "cpu_seconds": 0.0})
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
        try:
            monitor = limits["Monitor"](child.pid, {"processes": 1, "rss_bytes": MIB, "cpu_seconds": 1},
                                        interval=0.02)
            monitor.start()
            self.assertIsNotNone(child.wait(timeout=5))
            monitor.stop()
            monitor.join(timeout=2)
            self.assertEqual(monitor.result["violation"], "processes")
            self.assertEqual(child.returncode, -9)
        finally:
            if child.poll() is None:
                child.kill()
                child.wait(timeout=5)


class ResourceLimitsTest(unittest.TestCase):
    def test_concurrency_slots_bound_admission(self):
        limits = module("resource_limits.py")
        with tempfile.TemporaryDirectory() as directory:
            base = limits["slot_directory"](Path(directory) / "governor")
            first = limits["acquire"](base, 2)
            second = limits["acquire"](base, 2)
            self.assertIsNotNone(first)
            self.assertIsNotNone(second)
            self.assertIsNone(limits["acquire"](base, 2))
            first[1].close()
            self.assertIsNone(limits["acquire"](base, 1))
            second[1].close()
            third = limits["acquire"](base, 2)
            self.assertIsNotNone(third)
            third[1].close()

    def test_concurrency_limit_is_bounded_and_configurable(self):
        limits = module("resource_limits.py")
        self.assertEqual(limits["concurrency_limit"](env={}, cpus=4), 2)
        self.assertEqual(limits["concurrency_limit"](env={}, cpus=16), 4)
        self.assertEqual(limits["concurrency_limit"](env={}, cpus=1), 1)
        self.assertEqual(limits["concurrency_limit"](env={"CLI_OPEN_TASK_CONCURRENCY": "3"}, cpus=2), 3)
        for invalid in ("0", "9", "two"):
            with self.assertRaises(ValueError):
                limits["concurrency_limit"](env={"CLI_OPEN_TASK_CONCURRENCY": invalid}, cpus=2)

    def test_adaptive_cap_conservative_under_pressure(self):
        limits = module("resource_limits.py")
        policy = limits["adaptive_limit"]
        host = {"cpus": 8, "mem_available_bytes": 8 * 1024 * MIB}
        psi = {"cpu": {"some": {"avg10": 1}}, "memory": {"some": {"avg10": 0}}}
        self.assertEqual(policy(4, host, psi, 1024 * MIB), 4)
        self.assertEqual(policy(4, {**host, "mem_available_bytes": 2048 * MIB}, psi, 1024 * MIB), 1)
        self.assertEqual(policy(4, host, {}, 1024 * MIB), 1)
        self.assertEqual(policy(4, host, {**psi, "cpu": {"some": {"avg10": 25}}}, 1024 * MIB), 1)
        self.assertEqual(policy(4, host, {**psi, "memory": {"some": {"avg10": float("nan")}}}, 1024 * MIB), 1)
        self.assertEqual(policy(4, host, {**psi, "memory": {"some": {"avg10": 2}}}, 1024 * MIB), 1)
        self.assertEqual(policy(4, {**host, "cpus": 1}, psi, 1024 * MIB), 1)
        self.assertEqual(policy(4, {**host, "cpus": 8.5}, psi, 1024 * MIB), 1)
        self.assertEqual(policy(4, {**host, "mem_available_bytes": float("nan")}, psi, 1024 * MIB), 1)

    def test_simultaneous_slot_acquisition(self):
        limits = module("resource_limits.py")
        with tempfile.TemporaryDirectory() as directory, ThreadPoolExecutor(8) as threads:
            base = limits["slot_directory"](directory)
            pool = list(threads.map(lambda _: limits["acquire"](base, 2), range(8)))
            held = [slot for slot in pool if slot is not None]
            try:
                self.assertEqual(sorted(index for index, _ in held), [0, 1])
            finally:
                for _, handle in held:
                    handle.close()
            index, handle = limits["acquire"](base, 2)
            with handle:
                self.assertEqual(index, 0)

    def test_slot_refuses_symlink_and_hardlink(self):
        limits = module("resource_limits.py")
        with tempfile.TemporaryDirectory() as directory:
            base = limits["slot_directory"](Path(directory) / "governor")
            outside = Path(directory) / "outside"
            outside.write_text("untouched")
            slot = base / "slot-0.lock"
            slot.symlink_to(outside)
            with self.assertRaises(OSError):
                limits["acquire"](base, 1)
            slot.unlink()
            os.link(outside, slot)
            with self.assertRaises(ValueError):
                limits["acquire"](base, 1)
            self.assertEqual(outside.read_text(), "untouched")

    def test_governor_breach_unwinds_in_owner(self):
        limits = module("resource_limits.py")
        governor = limits["Governor"]("enforce")
        governor.budget = {"processes": 4, "rss_bytes": MIB, "cpu_seconds": 1}
        governor.observe(os.getpid())
        self.assertFalse(governor.monitor.is_alive())
        governor.monitor.check = lambda: "processes"
        with self.assertRaisesRegex(ValueError, "resource budget exceeded"):
            governor.poll(force=True)
        self.assertEqual(governor.monitor.result["violation"], "processes")
        governor.close()

    def test_real_sampled_cpu_breach_reaps_managed_children(self):
        owner = module("task_owner.py")
        limits = owner["RESOURCE_LIMITS"]
        governor = limits["Governor"]("enforce")
        baseline = limits["_core"]["sample"](os.getpid())["cpu_seconds"]
        governor.budget = {"processes": 4, "rss_bytes": 1024 * MIB, "cpu_seconds": baseline + 1}
        governor.observe(os.getpid())
        with tempfile.TemporaryDirectory() as directory:
            base = limits["slot_directory"](directory)
            governor.slot = limits["acquire"](base, 1)
            worker = [sys.executable, "-I", "-B", "-c",
                      "import time\nwhile time.process_time() < 0.75: pass\ntime.sleep(20)"]
            with self.assertRaisesRegex(ValueError, "budget exceeded: cpu_seconds"):
                with owner["ExitStack"]() as stack:
                    stack.callback(governor.close)
                    children = [stack.enter_context(owner["managed"](worker)) for _ in range(2)]
                    deadline = time.monotonic() + 10
                    while time.monotonic() < deadline:
                        governor.poll(force=True)
                        time.sleep(0.025)
            self.assertTrue(all(child.returncode == -9 for child in children))
            _, handle = limits["acquire"](base, 1)
            handle.close()

    def test_cumulative_cpu_keeps_exited_processes_and_pid_reuse(self):
        limits = module("task_limits.py")
        accounting = limits["CpuAccounting"]()
        ticks = limits["TICKS"]
        self.assertEqual(accounting.update({(10, 1): ticks, (11, 1): ticks}), 2)
        self.assertEqual(accounting.update({(10, 1): 2 * ticks}), 3)
        self.assertEqual(accounting.update({(10, 1): 2 * ticks, (11, 2): ticks}), 4)

    def test_pressure_parses_synthetic_sources(self):
        limits = module("resource_limits.py")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "cpu").write_text("some avg10=1.50 avg60=2.25 avg300=3.00 total=120\n"
                                      "full avg10=0.00 avg60=0.00 avg300=0.00 total=0\n")
            (root / "memory").write_text("some avg10=4.00 avg60=0.00 avg300=0.00 total=9\n")
            observed = limits["pressure"](root)
            self.assertEqual(observed["cpu"]["some"], {"avg10": 1.5, "avg60": 2.25, "avg300": 3.0,
                                                       "total": 120})
            self.assertEqual(observed["memory"]["some"]["avg10"], 4.0)
            self.assertNotIn("io", observed)

    def test_cpu_rate_and_kernel_accounting(self):
        limits = module("resource_limits.py")
        self.assertEqual(limits["cpu_rate"]({}, 4), 200)
        self.assertEqual(limits["cpu_rate"]({}, 1), 50)
        self.assertEqual(limits["cpu_rate"]({"CLI_OPEN_TASK_CPU_PERCENT": "400"}, 2), 200)
        for bad in ("0", "401", "nan"):
            with self.assertRaises(ValueError):
                limits["cpu_rate"]({"CLI_OPEN_TASK_CPU_PERCENT": bad}, 4)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            leaf = root / "leaf"
            leaf.mkdir()
            self.assertEqual(limits["current_cgroup"](root, "/leaf"), leaf)
            with self.assertRaises(ValueError):
                limits["current_cgroup"](root, "/../leaf")
            child = Path(limits["attach"]({"processes": 8, "rss_bytes": 256 * MIB,
                                          "cpu_percent": 150}, root=leaf, pid=4242))
            self.assertEqual((child / "cpu.max").read_text(), "150000 100000")
            (child / "cpu.stat").write_text("usage_usec 1200000\nnr_throttled 4\nthrottled_usec 30000\n")
            self.assertEqual(limits["cgroup_cpu"](child), {"usage_usec": 1200000,
                "nr_throttled": 4, "throttled_usec": 30000})
            governor = limits["Governor"]("enforce")
            governor.budget = {"cpu_seconds": 1, "cpu_percent": 150}
            governor.cgroup_path = str(child)
            governor.monitor = type("Fixture", (), {"interval": 0.25,
                "check": lambda self: None, "result": {"violation": None}})()
            with self.assertRaisesRegex(limits["ResourceAdmissionError"], "cpu_seconds"):
                governor.poll(force=True)
            self.assertEqual(governor.kernel_cpu["usage_usec"], 1200000)
            self.assertTrue(governor.summary()["cpu_guarantees"]["hard_aggregate_rate"])

    def test_cgroup_reports_undelegated_and_fake_delegated_trees(self):
        limits = module("resource_limits.py")
        with tempfile.TemporaryDirectory() as directory:
            missing = limits["cgroup"](Path(directory) / "missing")
            self.assertFalse(missing["available"])
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "cgroup.controllers").write_text("cpu memory pids io\n")
            (root / "cgroup.subtree_control").write_text("cpu memory pids\n")
            report = limits["cgroup"](root)
            self.assertTrue(report["available"], report)
            path = Path(limits["attach"]({"processes": 7, "rss_bytes": 256 * MIB}, root=root, pid=4242))
            self.assertEqual((path / "pids.max").read_text(), "7")
            self.assertEqual((path / "memory.max").read_text(), str(256 * MIB))
            self.assertEqual((path / "cgroup.procs").read_text(), "4242")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "cgroup.controllers").write_text("cpu memory\n")
            (root / "cgroup.subtree_control").write_text("")
            report = limits["cgroup"](root)
            self.assertFalse(report["available"])
            self.assertIn("controllers", report["reason"])

    def test_advisory_admission_reports_observation_only(self):
        code = (
            "import json, runpy\n"
            f"limits = runpy.run_path({str(SUPERVISOR / 'resource_limits.py')!r})\n"
            "governor = limits['admit'](5, mode='advisory')\n"
            "governor.close()\n"
            "print(json.dumps(governor.summary()))\n"
        )
        result = run_python(code)
        self.assertEqual(result.returncode, 0, result.stderr)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["mode"], "advisory")
        self.assertEqual(summary["isolation"], "observe-only")
        self.assertIsNone(summary["enforced"])
        self.assertIn("peak_processes", summary["advisory"])

    def test_enforce_admission_rejects_when_slots_are_saturated(self):
        limits = module("resource_limits.py")
        env = {"CLI_OPEN_TASK_CONCURRENCY": "2"}
        with tempfile.TemporaryDirectory() as directory, ExitStack() as stack:
            base = limits["slot_directory"](directory)
            for _ in range(2):
                held = limits["acquire"](base, 2)
                self.assertIsNotNone(held)
                stack.enter_context(held[1])
            with self.assertRaises(limits["AdmissionBusy"]):
                limits["admit"](5, mode="enforce", env=env, concurrency_base=base)

    def test_bounded_wait_admits_after_slot_release(self):
        code = (
            "import json, runpy, tempfile, threading\n"
            f"limits = runpy.run_path({str(SUPERVISOR / 'resource_limits.py')!r})\n"
            "with tempfile.TemporaryDirectory() as directory:\n"
            "    base = limits['slot_directory'](directory)\n"
            "    held = limits['acquire'](base, 1)\n"
            "    timer = threading.Timer(0.2, held[1].close)\n"
            "    timer.start()\n"
            "    governor = limits['admit'](10, env={'CLI_OPEN_TASK_CONCURRENCY': '1'}, concurrency_base=base, wait_seconds=2)\n"
            "    timer.join()\n"
            "    try: print(json.dumps(governor.admission))\n"
            "    finally: governor.close()\n"
        )
        result = run_python(code)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertGreaterEqual(json.loads(result.stdout)["wait_seconds"], 0.1)

    def test_bounded_wait_expires_without_releasing_occupied_slot(self):
        limits = module("resource_limits.py")
        with tempfile.TemporaryDirectory() as directory:
            base = limits["slot_directory"](directory)
            held = limits["acquire"](base, 1)
            try:
                with self.assertRaises(limits["AdmissionBusy"]):
                    limits["admit"](5, env={"CLI_OPEN_TASK_CONCURRENCY": "1"},
                                    concurrency_base=base, wait_seconds=0.15)
                self.assertIsNone(limits["acquire"](base, 1))
            finally:
                held[1].close()

    def test_governor_sources_change_the_recovery_policy_digest(self):
        owner = module("task_owner.py")
        digest = owner["recovery_policy"](False)
        self.assertRegex(digest, r"^[0-9a-f]{64}$")
        reduced = hashlib.sha256()
        for path in owner["policy_files"](False):
            if path.name in {"resource_limits.py", "task_limits.py"}:
                continue
            reduced.update(hashlib.sha256(path.read_bytes()).digest())
        # Removing the governor sources must change the digest that binds a
        # recoverable task, so historical state from before F8.1 is rejected.
        self.assertNotEqual(reduced.hexdigest(), digest)
        self.assertNotEqual(owner["recovery_policy"](True), digest)


if __name__ == "__main__":
    unittest.main()

class InheritedResourcePolicyTest(unittest.TestCase):
    def test_inherited_soft_and_hard_limits_are_never_relaxed(self):
        code = (
            "import json, resource, runpy\n"
            f"limits = runpy.run_path({str(SUPERVISOR / 'task_limits.py')!r})\n"
            "resource.setrlimit(resource.RLIMIT_CPU, (3, 6))\n"
            "resource.setrlimit(resource.RLIMIT_FSIZE, (1048576, 2097152))\n"
            "applied = limits['apply']({'cpu_seconds': 30, 'rss_bytes': 134217728,"
            " 'file_bytes': 8388608}, address_space=False)\n"
            "print(json.dumps({'applied': applied, 'cpu': resource.getrlimit(resource.RLIMIT_CPU),"
            " 'file': resource.getrlimit(resource.RLIMIT_FSIZE)}))\n"
        )
        result = run_python(code)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["cpu"], [3, 3])
        self.assertEqual(report["file"], [1048576, 1048576])
        self.assertEqual(report["applied"]["cpu_seconds"], 3)
        self.assertEqual(report["applied"]["file_bytes"], 1048576)
