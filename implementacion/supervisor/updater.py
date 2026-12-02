"""B22: fixed-repository update discovery and separate candidate preparation.

No model, token, package installer, executable replacement, or auto-activation.
The active checkout and session storage are never mutated by this module.
"""
import base64
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import urllib.request
import urllib.error

REPOSITORY = "njua4551-commits/CLI_OPEN"
API = "https://api.github.com/repos/" + REPOSITORY
REMOTE = "https://github.com/" + REPOSITORY + ".git"
SHA = re.compile(r"[0-9a-f]{40}")
JOBS = {"portable", "Linux / linux", "Linux / opencode",
        "Platform policy / windows-latest", "Platform policy / macos-latest"}
MAX_RESPONSE = 2 * 1024 * 1024


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def fetch(path):
    # All paths are assembled below from fixed segments and validated IDs.
    # Anonymous HTTPS, no credential helper, proxy, redirect or remote URL input.
    opener = urllib.request.build_opener(NoRedirect(), urllib.request.ProxyHandler({}))
    request = urllib.request.Request(API + path, headers={
        "Accept": "application/vnd.github+json", "User-Agent": "CLI_OPEN-update-check",
        "X-GitHub-Api-Version": "2022-11-28",
    })
    with opener.open(request, timeout=6) as response:
        if response.status != 200 or response.geturl() != API + path:
            raise ValueError("unexpected update response")
        data = response.read(MAX_RESPONSE + 1)
    if len(data) > MAX_RESPONSE:
        raise ValueError("update response exceeds limit")
    value = json.loads(data)
    if not isinstance(value, dict):
        raise ValueError("invalid update response")
    return value


def git(root, *args, env=None, timeout=10):
    exe = shutil.which("git")
    if not exe:
        raise ValueError("Git unavailable")
    safe = env if env is not None else {
        "PATH": os.defpath, "HOME": str(Path.home()), "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull, "GIT_OPTIONAL_LOCKS": "0",
        "GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C",
    }
    result = subprocess.run([exe, "-C", str(root), "-c", "core.fsmonitor=false",
                             "-c", "core.hooksPath=" + os.devnull,
                             "-c", "credential.helper=", *args],
                            env=safe, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, timeout=timeout, check=True)
    if len(result.stdout) > MAX_RESPONSE:
        raise ValueError("oversized Git response")
    return result.stdout


def local(root):
    if Path(os.fsdecode(git(root, "rev-parse", "--show-toplevel").strip())).resolve() != root.resolve():
        raise ValueError("not the CLI_OPEN checkout root")
    head = git(root, "rev-parse", "--verify", "HEAD").decode("ascii").strip()
    if not SHA.fullmatch(head):
        raise ValueError("invalid checkout revision")
    pins = git(root, "show", head + ":implementacion/pins.json")
    clean = not git(root, "status", "--porcelain=v1", "--untracked-files=normal").strip()
    return head, pins, clean


def evaluate(head, pins, clean, get=fetch):
    if not SHA.fullmatch(head):
        raise ValueError("invalid local revision")
    report = {"repository": REPOSITORY, "current": head, "target": None,
              "status": "unavailable", "ci": "unknown", "clean": clean,
              "install": False}
    branch = get("/branches/main")
    target = branch.get("commit", {}).get("sha")
    if not isinstance(target, str) or not SHA.fullmatch(target):
        return report
    report["target"] = target
    if target == head:
        report["status"] = "current"
        return report
    if not clean:
        report["status"] = "dirty"
        return report
    comparison = get("/compare/" + head + "..." + target)
    if (comparison.get("status") != "ahead" or comparison.get("behind_by") != 0 or
            comparison.get("merge_base_commit", {}).get("sha") != head):
        report["status"] = "diverged"
        return report
    remote_pins = get("/contents/implementacion/pins.json?ref=" + target)
    if (remote_pins.get("encoding") != "base64" or not isinstance(remote_pins.get("content"), str)):
        return report
    try:
        exact = base64.b64decode(remote_pins["content"].replace("\n", ""), validate=True)
    except ValueError:
        return report
    if exact != pins:
        report["status"] = "pin-change"
        return report
    runs = get("/actions/workflows/tests.yml/runs?branch=main&event=push&head_sha=" + target + "&per_page=10")
    rows = runs.get("workflow_runs")
    if not isinstance(rows, list):
        return report
    exact = [row for row in rows if isinstance(row, dict) and row.get("head_sha") == target
             and row.get("head_branch") == "main" and row.get("event") == "push"
             and type(row.get("id")) is int and row["id"] > 0]
    if not exact:
        report.update(status="ci-pending", ci="pending")
        return report
    run = max(exact, key=lambda row: row["id"])
    if run.get("status") != "completed" or run.get("conclusion") != "success":
        state = "pending" if run.get("status") != "completed" else "failed"
        report.update(status="ci-" + state, ci=state)
        return report
    jobs = get("/actions/runs/" + str(run["id"]) + "/jobs?filter=latest&per_page=100")
    items = jobs.get("jobs")
    if (not isinstance(items, list) or jobs.get("total_count") != len(items) or
            len(items) != len(JOBS) or not all(isinstance(item, dict) for item in items) or
            {item.get("name") for item in items} != JOBS or
            any(item.get("status") != "completed" or item.get("conclusion") != "success" or
                item.get("head_sha") != target for item in items)):
        report.update(status="ci-failed", ci="failed")
        return report
    report.update(status="available", ci="success", run=run["id"])
    return report


def check(root):
    try:
        head, pins, clean = local(root)
        return evaluate(head, pins, clean)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.SubprocessError):
        return {"repository": REPOSITORY, "current": None, "target": None,
                "status": "unavailable", "ci": "unknown", "clean": False, "install": False}


def prepare(root, target):
    if not isinstance(target, str) or not SHA.fullmatch(target):
        raise ValueError("invalid exact update target")
    report = check(root)
    if report["status"] != "available" or report["target"] != target:
        raise ValueError("candidate no longer qualified; check again")
    # Separate private sibling, not the current working tree or native state.
    stage = Path(tempfile.mkdtemp(prefix="cli-open-update-" + target[:12] + "-", dir=root.parent))
    try:
        home = stage / "home"
        home.mkdir(mode=0o700)
        checkout = stage / "checkout"
        env = {"PATH": os.defpath, "HOME": str(home), "GIT_CONFIG_NOSYSTEM": "1",
               "GIT_CONFIG_GLOBAL": os.devnull, "GIT_TERMINAL_PROMPT": "0",
               "GIT_OPTIONAL_LOCKS": "0", "GIT_ALLOW_PROTOCOL": "https", "LC_ALL": "C"}
        git(stage, "clone", "--depth=1", "--single-branch", "--branch", "main",
            "--no-tags", "--no-checkout", "--", REMOTE, str(checkout), env=env, timeout=120)
        observed = git(checkout, "rev-parse", "--verify", "HEAD", env=env).decode("ascii").strip()
        if observed != target:
            raise ValueError("main moved during preparation")
        head, pins, clean = local(root)
        if head != report["current"] or not clean:
            raise ValueError("active checkout changed")
        if git(checkout, "show", target + ":implementacion/pins.json", env=env) != pins:
            raise ValueError("candidate pin mismatch")
        git(checkout, "checkout", "--detach", target, env=env, timeout=60)
        if git(checkout, "status", "--porcelain=v1", env=env).strip():
            raise ValueError("candidate checkout not clean")
        return {"repository": REPOSITORY, "status": "prepared", "current": head,
                "target": target, "ci": "success", "checkout": str(checkout),
                "install": False, "rollback": "retain and use original checkout"}
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise
