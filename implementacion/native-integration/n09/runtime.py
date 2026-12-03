"""Explicit N09 source-runtime candidate; never replace the official pinned binary.

The Git index used to derive the expected patched tree is private and temporary.
This checks project-owned source and the upstream lock, not arbitrary changes in
installed/ignored dependencies or a compromised local operating system.
"""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import platform
import runpy
import signal
import stat
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[3]
PINS = json.loads((ROOT / "implementacion/pins.json").read_text(encoding="utf-8"))
PATCHES = tuple(ROOT / "implementacion/native-integration" / name for name in (
    "n09-tool-admission.patch", "n09-wire-admission.patch", "n09-host-admission.patch", "n10-native-review.patch", "n11-selected-skills.patch", "codemode-catalog.patch", "codemode-execution.patch", "n12-mcp-discovery.patch", "n16-token-economy.patch", "n18-compatibility.patch", "n04-memory-request.patch"))
SDK = ROOT / ".fase1/opencode"
# Keep previous worktrees intact; every source patch revision has its own verified tree.
PATCH_ID = hashlib.sha256(b"".join(hashlib.sha256(p.read_bytes()).digest() for p in PATCHES)).hexdigest()
CANDIDATE = ROOT / ".fase1" / ("opencode-n09-" + PATCH_ID[:16])
BUN = ROOT / ".fase1" / PINS["bun"]["relative"]
GIT_ENV = {"PATH": "/usr/bin:/bin", "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_OPTIONAL_LOCKS": "0"}


def git(sdk, *args, env=None):
    return subprocess.check_output(
        ["/usr/bin/git", "-c", "core.hooksPath=/dev/null", "-C", str(sdk), *map(str, args)],
        env=GIT_ENV if env is None else env, stderr=subprocess.DEVNULL, timeout=60).strip()


def check_base(sdk, pins=PINS):
    if sdk.resolve(strict=True) != sdk.absolute() or not (sdk / ".git").exists():
        raise ValueError("N09 requires a canonical Git checkout")
    if (git(sdk, "rev-parse", "--show-toplevel") != os.fsencode(sdk)
            or git(sdk, "rev-parse", "HEAD") != pins["sdk_revision"].encode()
            or git(sdk, "hash-object", "bun.lock") != pins["sdk_lock_git_hash"].encode()):
        raise ValueError("N09 source revision or lock differs from the pinned engine")


def verify_tree(sdk, pins=PINS, patches=PATCHES):
    """Compare every non-ignored source path with the exact base plus patches."""
    sdk = Path(sdk)
    check_base(sdk, pins)
    with tempfile.TemporaryDirectory(prefix="cli-open-n09-index-") as temporary:
        env = dict(GIT_ENV, GIT_INDEX_FILE=str(Path(temporary) / "index"))
        git(sdk, "read-tree", pins["sdk_revision"], env=env)
        git(sdk, "apply", "--cached", "--check", *patches, env=env)
        git(sdk, "apply", "--cached", *patches, env=env)
        # Refresh actual stat metadata against expected blob content.
        git(sdk, "update-index", "--refresh", env=env)
        git(sdk, "diff-files", "--quiet", "--ignore-submodules=none", env=env)
        if git(sdk, "ls-files", "--others", "--exclude-standard", env=env):
            raise ValueError("N09 candidate contains unexpected source files")


def check_platform():
    host = runpy.run_path(str(ROOT / "implementacion/supervisor/platform_policy.py"))["current"]()
    if not host["supervised_candidate"] or os.geteuid() == 0:
        raise ValueError("N09 candidate requires unprivileged native Linux x86_64; WSL is not qualified")
    if BUN.resolve(strict=True) != BUN or not BUN.is_file():
        raise ValueError("N09 requires checksum-pinned Bun")
    with BUN.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != PINS["bun"]["executable_sha"]:
            raise ValueError("N09 requires checksum-pinned Bun")


def prepare(*, install_dependencies=False):
    check_platform()
    check_base(SDK)
    if git(SDK, "status", "--porcelain", "--untracked-files=no", "--ignore-submodules=none"):
        raise ValueError("Keep the original pinned checkout clean before N09 preparation")
    if not CANDIDATE.exists():
        git(SDK, "worktree", "add", "--detach", CANDIDATE, PINS["sdk_revision"])
        git(CANDIDATE, "apply", "--check", *PATCHES)
        git(CANDIDATE, "apply", *PATCHES)
    verify_tree(CANDIDATE)
    if install_dependencies:
        # Explicit operator action, no credentials passed to the installer by this wrapper.
        env = {"PATH": os.pathsep.join((str(BUN.parent), "/usr/bin", "/bin")),
               "HOME": os.environ["HOME"]}
        subprocess.run([str(BUN), "install", "--frozen-lockfile"], cwd=CANDIDATE,
                       env=env, check=True, timeout=600)
        verify_tree(CANDIDATE)
    print("N09 patched source verified; original pinned engine unchanged: " + CANDIDATE.name)


def read_profile(path):
    path = Path(path).expanduser().absolute()
    if path.resolve(strict=True) != path:
        raise ValueError("N09 profile path must be canonical")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
                or stat.S_IMODE(info.st_mode) != 0o600 or info.st_nlink != 1
                or not 2 <= info.st_size <= 16384):
            raise ValueError("N09 requires an owner-only regular profile file")
        data = stream.read(16385)
        if len(data) != info.st_size:
            raise ValueError("N09 profile changed during read")
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("N09 duplicate profile field")
            result[key] = value
        return result
    value = json.loads(data, object_pairs_hook=unique)
    if not isinstance(value, dict) or set(value) != {"state", "profile"} or not isinstance(value["profile"], dict):
        raise ValueError("N09 profile requires exactly state and profile")
    return path, value



def governed_run(command, *, cwd, env, seconds, governor_module=None, owner_module=None):
    """Use the existing host admission and inherited limits for the entire native tree.

    Keep the original foreground terminal. A Linux child subreaper lets the owner
    reap native server/worker descendants after their parent exits. The existing
    governor's sampled accounting is not a hard aggregate CPU guarantee.
    """
    if type(seconds) is not int or not 1 <= seconds <= 86400:
        raise ValueError("N09 requires a bounded session lifetime")
    if governor_module is None:
        governor_module = runpy.run_path(str(ROOT / "implementacion/supervisor/resource_limits.py"))
    if owner_module is None:
        owner_module = runpy.run_path(str(ROOT / "implementacion/supervisor/task_owner.py"))
    if not hasattr(os, "pidfd_open") or not hasattr(signal, "pidfd_send_signal"):
        raise ValueError("N09 requires PID identity-safe process cleanup")
    libc = ctypes.CDLL(None, use_errno=True)
    # PR_SET_CHILD_SUBREAPER: this private CLI supervisor, not the caller's shell.
    if libc.prctl(36, 1, 0, 0, 0) != 0:
        raise ValueError("N09 could not establish child ownership")
    governor = governor_module["admit"](seconds, mode="enforce", env=env)
    core = governor_module["_core"]
    deadline = time.monotonic() + seconds

    def terminate_owned():
        # pidfds prevent signaling unrelated processes after PID reuse. The
        # subreaper keeps orphaned descendants attached to this owner.
        until = time.monotonic() + 3
        while True:
            snapshot = core["sample"](os.getpid())["cpu_ticks"]
            descendants = [(pid, start) for pid, start in snapshot if pid != os.getpid()]
            if not descendants:
                return
            for pid, start in descendants:
                try:
                    fd = os.pidfd_open(pid)
                    try:
                        info = core["_stat"](pid)
                        if info is not None and info["start"] == start:
                            signal.pidfd_send_signal(fd, signal.SIGKILL)
                    finally:
                        os.close(fd)
                except ProcessLookupError:
                    continue
            while True:
                try:
                    reaped, _ = os.waitpid(-1, os.WNOHANG)
                except ChildProcessError:
                    break
                if reaped == 0:
                    break
            if time.monotonic() >= until:
                raise ValueError("N09 could not confirm cleanup of owned descendants")
            time.sleep(0.025)

    try:
        with owner_module["managed"](command, cwd=cwd, env=env, graceful=True) as child:
            while child.poll() is None:
                if time.monotonic() >= deadline:
                    raise ValueError("N09 session deadline reached")
                governor.poll()
                time.sleep(0.05)
            governor.poll(force=True)
            return child.returncode
    finally:
        try:
            terminate_owned()
        finally:
            summary = governor.summary()
            governor.close()
            # Only numeric/resource evidence; never print provider URLs or prompt data.
            print("N09 resources: " + json.dumps({
                "mode": summary["mode"],
                "isolation": summary["isolation"],
                "cpu_guarantees": summary["cpu_guarantees"],
                "admission": summary.get("admission"),
                "enforced": summary.get("enforced"),
                "advisory": summary["advisory"],
            }, ensure_ascii=True), file=sys.stderr)


def configure_token_policy(options, env):
    """Owner-selected, process-scoped N16 mode; never edit user config."""
    for flag, name in (("native_token_economy", "CLI_OPEN_N16_ECONOMY"),
                       ("native_token_metrics", "CLI_OPEN_N16_METRICS")):
        env.pop(name, None)
        if getattr(options, flag, False) is True:
            env[name] = "1"
    if env.get("CLI_OPEN_N16_ECONOMY") == "1":
        print("N16: conservative native context economy; foreground compaction stays native.", file=sys.stderr)
    if env.get("CLI_OPEN_N16_METRICS") == "1":
        print("N16: numeric native diagnostics; byte estimates, terminal usage and billing are distinct.", file=sys.stderr)


def launch(options, project):
    check_platform()
    verify_tree(CANDIDATE)
    if not (CANDIDATE / "node_modules").is_dir():
        raise ValueError("Prepare the candidate with n09-prepare --install-dependencies first")
    profile_path, value = read_profile(options.native_budget_profile)
    if not isinstance(value["state"], str):
        raise ValueError("N09 state must be a path string")
    state = Path(value["state"])
    if not state.is_absolute() or state.resolve() != state or not state.parent.is_dir():
        raise ValueError("N09 state must be a canonical absolute path in an existing private directory")
    project = Path(project)
    if any(p.is_relative_to(project) or p.is_relative_to(ROOT) for p in (state, profile_path)):
        raise ValueError("N09 state and profile must be outside the project and runtime checkout")
    root = value["profile"].get("root")
    if not isinstance(root, str) or options.session_id != root or options.continue_session:
        raise ValueError("Select the exact authorized existing session with --session")
    # The native server receives only this private host file. The paths to the
    # owner and adapter are derived from the trusted CLI_OPEN checkout.
    with tempfile.TemporaryDirectory(prefix="cli-open-n09-host-") as directory:
        host = Path(directory) / "host.json"
        config = dict(value, python=str(Path(sys.executable).resolve(strict=True)),
                      client=str(ROOT / "implementacion/native-integration/n09/owner.mjs"),
                      script=str(ROOT / "implementacion/gateway/native_owner.py"))
        fd = os.open(host, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(config, stream, separators=(",", ":"))
        env = dict(os.environ, CLI_OPEN_N09_PROFILE=str(host))
        env.pop("CLI_OPEN_N10_HOST", None)
        env.pop("CLI_OPEN_N11_SNAPSHOT", None)
        env.pop("CLI_OPEN_N04_HOST", None)
        configure_token_policy(options, env)
        add_selected_skills(options, project, Path(directory), env)
        if getattr(options, "native_review_plan", None) is not None:
            database = env.get("OPENCODE_DB")
            if not database or not Path(database).is_absolute():
                raise ValueError("N10 requires OPENCODE_DB to name the existing native database explicitly")
            review = runpy.run_path(str(ROOT / "implementacion/native-integration/n10/job.py"))
            reports = Path(tempfile.mkdtemp(prefix="cli-open-n10-report-")).resolve()
            if reports.is_relative_to(project) or reports.is_relative_to(ROOT):
                reports.rmdir()
                raise ValueError("N10 evidence must remain outside project and runtime")
            try:
                review_host = review["prepare_host"](options.native_review_plan, project, root, database,
                                                     Path(directory), reports / "review.json",
                                                     budget_profile=value["profile"])
            except BaseException:
                reports.rmdir()
                raise
            env["CLI_OPEN_N10_HOST"] = str(review_host)
            print("N10 private evidence: " + str(reports / "review.json"), file=sys.stderr)
        # No attach, daemon fallback, or unsupervised replacement. The native
        # CLI launches its own stdio server with the owner installed.
        entry = CANDIDATE / "packages/cli/src/index.ts"
        return governed_run([str(BUN), "--preload", "@opentui/solid/preload",
                             str(entry), "--standalone", "--session", root, str(project)],
                            cwd=CANDIDATE / "packages/cli", env=env,
                            seconds=value["profile"].get("seconds"))


def add_selected_skills(options, project, directory, env):
    paths = getattr(options, "native_selected_skill", [])
    if not paths:
        return
    if not getattr(options, "approve_native_skills", False):
        raise ValueError("N11 selected skills require explicit context disclosure approval")
    module = runpy.run_path(str(ROOT / "implementacion/native-integration/n11/snapshot.py"))
    snapshot, evidence = module["prepare"](paths, project, directory)
    env["CLI_OPEN_N11_SNAPSHOT"] = str(snapshot)
    print("N11 approved skill digests: " + json.dumps(evidence, ensure_ascii=True), file=sys.stderr)


def launch_selected(options, project, *, settings=None):
    """Ordinary native source TUI, independent of the N09 budget owner."""
    check_platform()
    if not CANDIDATE.is_dir() or not (CANDIDATE / "node_modules").is_dir():
        raise ValueError("Integrated TUI candidate is not prepared. Run bin/cli-open n09-prepare --install-dependencies once; --native-only explicitly opens the original engine.")
    verify_tree(CANDIDATE)
    session_args = runpy.run_path(str(ROOT / "implementacion/supervisor/tui.py"))["native_session_arguments"]
    args = session_args(options, ordinary=True)
    print("Native source TUI: progressive Code Mode; ordinary native permissions, not an N09 budget.", file=sys.stderr)
    with tempfile.TemporaryDirectory(prefix="cli-open-n11-host-") as directory:
        env = dict(os.environ)
        for name in ("CLI_OPEN_N09_PROFILE", "CLI_OPEN_N10_HOST", "CLI_OPEN_N11_SNAPSHOT", "CLI_OPEN_N04_HOST"):
            env.pop(name, None)
        configure_token_policy(options, env)
        add_selected_skills(options, project, Path(directory), env)
        if settings is not None:
            if getattr(options, "native_selected_skill", []) or getattr(options, "native_budget_profile", None):
                raise ValueError("Settings restart cannot inherit a scoped source or budget.")
            reports, profile, policy, account_limits = settings
            # A grant lasts only for this ordinary source TUI lifetime.
            # Never inherit it from the environment or expose credentials.
            home = Path(env["HOME"]).resolve()
            state = Path(env.get("XDG_STATE_HOME") or home / ".local/state").resolve()
            consent = Path(directory) / "memory-consent"
            memory_store = state / "cli-open/memoria"
            project_path = Path(project).resolve()
            if not any(p.is_relative_to(project_path) or p.is_relative_to(ROOT)
                       for p in (consent, memory_store)):
                consent.mkdir(mode=0o700)
                env["CLI_OPEN_N04_HOST"] = json.dumps({
                    "project": str(project_path), "consent": str(consent),
                    "store": str(memory_store), "home": str(home),
                    "python": str(Path(sys.executable).resolve(strict=True)),
                    "script": str(ROOT / "implementacion/memoria"),
                }, separators=(",", ":"))
            else:
                print("N04 automatic memory unavailable: state must be outside the project/runtime.", file=sys.stderr)
            overlay = runpy.run_path(str(ROOT / "implementacion/supervisor/tui.py"))["native_extension_environment"]
            env = overlay(ROOT, project, reports, profile, env,
                          show_context_metrics=getattr(options, "show_context_metrics", False),
                          native_policy=policy, account_limits=account_limits, managed_update=True)
        entry = CANDIDATE / "packages/cli/src/index.ts"
        if getattr(options, "native_resource_governor", False) is True:
            # Rlimits are irreversible for a process. Put the existing governor
            # in a dedicated child so Settings can restart the original UI.
            env["CLI_OPEN_TASK_ADAPTIVE"] = "1"
            return subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve()),
                                   "--ordinary-governed", str(project), *args],
                                  cwd=CANDIDATE / "packages/cli", env=env, check=False).returncode
        return subprocess.run([str(BUN), "--preload", "@opentui/solid/preload", str(entry),
                               "--standalone", *args, str(project)],
                              cwd=CANDIDATE / "packages/cli", env=env, check=False).returncode


def ordinary_governed(project, args):
    check_platform()
    verify_tree(CANDIDATE)
    project = Path(project).resolve(strict=True)
    if not project.is_dir() or not (CANDIDATE / "node_modules").is_dir():
        raise ValueError("N15 native candidate or project unavailable")
    if args not in ([], ["--continue"]) and not (len(args) == 2 and args[0] == "--session"
            and isinstance(args[1], str) and args[1].startswith("ses_") and len(args[1]) <= 132):
        raise ValueError("invalid ordinary native session selection")
    if any(name in os.environ for name in ("CLI_OPEN_N09_PROFILE", "CLI_OPEN_N10_HOST", "CLI_OPEN_N11_SNAPSHOT")):
        raise ValueError("N15 cannot replace a scoped native launch")
    env = dict(os.environ, CLI_OPEN_TASK_ADAPTIVE="1")
    return governed_run([str(BUN), "--preload", "@opentui/solid/preload",
                         str(CANDIDATE / "packages/cli/src/index.ts"), "--standalone",
                         *args, str(project)], cwd=CANDIDATE / "packages/cli", env=env, seconds=3600)


if __name__ == "__main__":
    try:
        if len(sys.argv) < 3 or sys.argv[1] != "--ordinary-governed":
            raise ValueError("invalid resource worker invocation")
        raise SystemExit(ordinary_governed(sys.argv[2], sys.argv[3:]))
    except KeyboardInterrupt:
        raise SystemExit(130)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        print("N15 resource launch rejected: " + str(error), file=sys.stderr)
        raise SystemExit(1)
