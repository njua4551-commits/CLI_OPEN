"""Compare validation snapshot preparation against the stabilization base.

Run from any directory with python3 -I -B tests/measure-validation.py.
Each trial uses a fresh interpreter and an empty destination. The two
implementations read the same committed tree on the same machine.
"""
from pathlib import Path
import json
import resource
import runpy
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
SUPERVISOR = ROOT / "implementacion" / "supervisor"
BASE = "8295aa4a8fc823db0f863f6d6702c90d7d547cb1"
GIT = runpy.run_path(str(SUPERVISOR / "workspace_git.py"))


def trial(module_path, repository, target, commit):
    started = time.monotonic()
    component = runpy.run_path(module_path)
    initialized = time.monotonic()
    processes = 0
    popen = subprocess.Popen

    def count_process(*args, **kwargs):
        nonlocal processes
        processes += 1
        return popen(*args, **kwargs)

    subprocess.Popen = count_process
    error = None
    try:
        component["exact_snapshot"](Path(repository), commit, Path(target), GIT, time.monotonic() + 45)
    except ValueError as failure:
        error = str(failure)
    finally:
        subprocess.Popen = popen
    return {
        "import_ms": round((initialized - started) * 1000, 2),
        "snapshot_ms": round((time.monotonic() - initialized) * 1000, 2),
        "max_self_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "max_child_rss_kib": resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
        "git_processes": processes,
        "error": error,
    }


def main():
    git = GIT["git"]
    with tempfile.TemporaryDirectory(prefix="validation-benchmark-") as directory:
        work = Path(directory)
        baseline = work / "baseline.py"
        baseline.write_bytes(subprocess.check_output(
            ["git", "show", BASE + ":implementacion/supervisor/workspace_validation.py"], cwd=ROOT, timeout=10,
        ))
        for count in (16, 1000, 4100):
            repository = work / f"repo-{count}"
            repository.mkdir()
            git(repository, "init")
            for index in range(count):
                (repository / f"item-{index}").write_bytes((str(index).encode() + b"x" * 192)[:192])
            git(repository, "add", ".")
            git(repository, "commit", "-m", "fixture")
            commit = git(repository, "rev-parse", "HEAD").decode().strip()
            implementations = (("base", baseline), ("final", SUPERVISOR / "workspace_validation.py"))
            for label, module in implementations:
                for sample in range(2):
                    with tempfile.TemporaryDirectory(dir=work) as target:
                        result = subprocess.check_output(
                            [sys.executable, "-I", "-B", __file__, str(module), str(repository), target, commit],
                            timeout=55,
                        )
                        report = {"files": count, "input_bytes": count * 192, "version": label, "sample": sample,
                                  **json.loads(result)}
                        print(json.dumps(report), flush=True)


if __name__ == "__main__":
    if len(sys.argv) == 5:
        print(json.dumps(trial(*sys.argv[1:])))
    else:
        main()
