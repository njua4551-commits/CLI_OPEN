"""Expose the PLAN profile and inspect the current runtime."""
import argparse
import ctypes
import hashlib
import json
import os
import platform
import runpy
import shutil
import signal
import secrets
import tempfile
import sqlite3
import subprocess
import sys
from pathlib import Path

USER_PROMPT_BYTES = runpy.run_path(str(Path(__file__).with_name("text_budgets.py")))["USER_PROMPT_BYTES"]
PLATFORM_POLICY = runpy.run_path(str(Path(__file__).with_name("platform_policy.py")))


def elevated(system):
    if system == "Windows":
        try:
            return bool(ctypes.windll.shell32.IsUserAnAdmin())
        except (AttributeError, OSError):
            return None
    return os.geteuid() == 0 if hasattr(os, "geteuid") else None


def check_runtime():
    """Read-only, fixed diagnostics; never grant an execution capability."""
    project = Path(__file__).resolve().parents[2]
    pins = json.loads((project / "implementacion/pins.json").read_text(encoding="utf-8"))
    expected_artifacts = {
        pins["bun"]["relative"]: {pins["bun"]["executable_sha"]},
        pins["opencode"]["relative"]: {pins["opencode"]["executable_sha"], pins["opencode_local_sha"]},
    }
    artifacts = {}
    for relative, expected in expected_artifacts.items():
        path = project / ".fase1" / relative
        try:
            if path.is_symlink() or not path.is_file():
                raise ValueError("missing or unsafe artifact")
            with path.open("rb") as binary:
                digest = hashlib.file_digest(binary, "sha256").hexdigest()
            valid = digest in expected and os.access(path, os.X_OK)
            artifacts[relative] = {"verified": valid, "sha256": digest}
        except (OSError, ValueError):
            artifacts[relative] = {"verified": False, "sha256": None}
    integrity = runpy.run_path(str(Path(__file__).with_name("runtime_integrity.py")))
    sdk_reason = integrity["sdk_source_reason"](project / ".fase1/opencode", pins)
    sdk_ready = sdk_reason is None
    result = {"artifacts": artifacts, "sdk_source_verified": sdk_ready, "sdk_reason": sdk_reason,
              "namespace_probe": {"passed": False, "reason": "unsupported host"},
              "user_namespaces": None, "apparmor_userns_restricted": None,
              "cgroup": None, "ready_for_integration_tests": False}
    if not PLATFORM_POLICY["current"]()["supervised_candidate"]:
        result["namespace_probe"]["reason"] = "supervised isolation not qualified for this platform"
        return result
    for key, filename in (("user_namespaces", "/proc/sys/user/max_user_namespaces"),
                          ("apparmor_userns_restricted", "/proc/sys/kernel/apparmor_restrict_unprivileged_userns")):
        try:
            result[key] = int(Path(filename).read_text().strip())
        except (OSError, ValueError):
            pass
    if elevated("Linux"):
        result["namespace_probe"]["reason"] = "unprivileged user required"
        return result
    backend = shutil.which("bwrap", path="/usr/bin:/bin")
    if not backend:
        result["namespace_probe"]["reason"] = "Bubblewrap missing from system PATH"
        return result
    try:
        version = subprocess.check_output([backend, "--version"], env={}, stderr=subprocess.DEVNULL, timeout=5)
        result["bubblewrap_version"] = version.decode("ascii", errors="replace").strip()[:80]
        # Same namespace construction as the worker, but no user files or model.
        subprocess.run(bubblewrap_command(backend, [], ["/usr/bin/true"]),
                       env={}, check=True, timeout=10, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        result["namespace_probe"] = {"passed": True, "reason": None}
    except (OSError, subprocess.SubprocessError):
        result["namespace_probe"]["reason"] = "namespace probe failed; check kernel and local security policy"
    try:
        governor = runpy.run_path(str(Path(__file__).with_name("resource_limits.py")))
        node = governor["current_cgroup"]()
        result["cgroup"] = governor["cgroup"](node)
        result["cgroup"]["cpu_rate_candidate_percent"] = governor["cpu_rate"](os.environ,
            governor["_core"]["detect"]()["cpus"])
        result["cgroup"]["attached"] = False
    except (OSError, ValueError, StopIteration):
        pass
    result["ready_for_integration_tests"] = (result["namespace_probe"]["passed"] and sdk_ready
                                            and all(row["verified"] for row in artifacts.values())
                                            and bool(shutil.which("rg", path="/usr/bin:/bin")))
    return result


def doctor():
    system = platform.system()
    release = platform.release()
    host = PLATFORM_POLICY["current"]()
    wsl = host["wsl"]
    backend = shutil.which("bwrap") is not None if system == "Linux" else None
    shell = os.environ.get("SHELL") or os.environ.get("ComSpec")
    project = Path(__file__).resolve().parents[2]
    artifacts = Path(os.environ.get("CLI_OPEN_ARTIFACTS", str(project / ".fase1")))
    pins = json.loads((project / "implementacion/pins.json").read_text(encoding="utf-8"))
    integrity = runpy.run_path(str(Path(__file__).with_name("runtime_integrity.py")))
    reference = integrity["native_runtime_reference"](project, pins, shutil.which("opencode"))
    policy_report = PLATFORM_POLICY["policy_report"](project, host)
    if not host["supervised_candidate"]:
        asset = PLATFORM_POLICY["release_asset"](host)
        reference.update(launcher_binary=None, path_binary_relation="not-used",
                         launcher_archive=(PLATFORM_POLICY["archive_path"](project, asset)
                                           .relative_to(project).as_posix() if asset else None))
    return {
        "native_runtime_reference": reference,
        "platform_policy": policy_report,
        "profile": "PLAN",
        "system": system,
        "release": release,
        "architecture": platform.machine(),
        "shell": shell.replace("\\", "/").rsplit("/", 1)[-1] if shell else None,
        "wsl": wsl,
        "elevated": elevated(system),
        "runtime": {
            "python": platform.python_version(),
            "python_3_11_or_later": sys.version_info >= (3, 11),
            "git_on_path": shutil.which("git") is not None,
            "node_on_path": shutil.which("node") is not None,
            "ripgrep_on_path": shutil.which("rg") is not None,
            "prepared_bun": (artifacts / "tools/bun-linux-x64-baseline/bun").is_file(),
            "prepared_opencode": (artifacts / "opencode/packages/cli/dist/cli-linux-x64/bin/opencode").is_file(),
            "prepared_sdk": (artifacts / "opencode/packages/sdk/node_modules/effect").is_dir(),
        },
        "isolation": {"bubblewrap_on_path": backend, "verified": False},
        "native_integration": {
            "supervised_platform": "linux-x86_64" if host["supervised_candidate"] and elevated(system) is False else "unsupported",
            "platform_qualification_required": True,
            "pair_device": "native-upstream-only",
            "supervised_pair_device": False,
            "remote_connection_started": False,
            "native_composer_supervised": False,
            "native_composer_candidate": "opt-in-local-text; synthetic and prior operator real-turn evidence; current runtime qualification required",
        },
        "capabilities": {"execute": False, "write": False, "remote": False},
    }


def bubblewrap_command(backend, mounts, program, *, writable_workspace=None, tmpfs_bytes=None):
    command = [
        backend, "--die-with-parent", "--new-session", "--unshare-user", "--unshare-pid",
        "--unshare-ipc", "--unshare-net", "--unshare-uts", "--disable-userns",
        "--dev", "/dev", "--proc", "/proc",
    ]
    if tmpfs_bytes is not None:
        command.extend(["--size", str(tmpfs_bytes)])
    command.extend(["--tmpfs", "/tmp", "--clearenv", "--setenv", "PATH", "/usr/bin:/bin"])
    for directory in ("/usr/bin", "/usr/lib", "/usr/lib64", "/lib", "/lib64"):
        if Path(directory).is_dir():
            command.extend(["--ro-bind", directory, directory])
    command.extend(["--symlink", "usr/bin", "/bin"])
    for source, destination in mounts:
        command.extend(["--ro-bind", str(source), destination])
    if writable_workspace is not None:
        command.extend(["--bind", str(writable_workspace), "/work"])
    directory = "/work" if writable_workspace is not None else "/tmp"
    return command + ["--chdir", directory, "--", *program]


def qualify_linux():
    """Exercise the fixed synthetic session through the supervisor's Linux boundary."""
    try:
        if not PLATFORM_POLICY["current"]()["supervised_candidate"] or elevated(platform.system()) is not False:
            raise ValueError("unsupported qualification environment")
        backend = shutil.which("bwrap", path="/usr/bin:/bin")
        if not backend:
            raise FileNotFoundError("Bubblewrap")
        project = Path(__file__).resolve().parents[2]
        artifacts = project / ".fase1"
        mounts = (
            (artifacts / "tools/bun-linux-x64-baseline/bun", "/fixture/bun"),
            (artifacts / "opencode/packages/cli/dist/cli-linux-x64/bin/opencode", "/fixture/opencode"),
            (project / "tests/fase1-loopback.ts", "/fixture/loopback.ts"),
            (project / "implementacion", "/implementacion"),
        )
        if not all(source.exists() for source, _ in mounts):
            raise FileNotFoundError("qualification artifacts")
        command = bubblewrap_command(backend, mounts, [
            "/fixture/bun", "/fixture/loopback.ts", "/fixture/opencode",
            "/implementacion/supervisor", "--qualification",
        ])
        subprocess.run(command, env={}, check=True, timeout=45)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        print(f"Linux isolation could not be verified ({type(error).__name__}). PLAN and DIAG remain available.",
              file=sys.stderr)
        return 1
    return 0


def main(argv=None, *, local_stage=False):
    parser = argparse.ArgumentParser(
        description="CLI_OPEN supervisor. PLAN displays the active profile without host tools.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    diagnosis = commands.add_parser("doctor", help="Inspeccionar el entorno efectivo")
    diagnosis.add_argument("--check", action="store_true", help="Verify pinned artifacts and run a fixed namespace probe")
    diagnosis.add_argument("--require-ready", action="store_true", help="Perform checks and exit nonzero if integration prerequisites are missing")
    commands.add_parser("plan", help="Mostrar capacidades del perfil activo")
    commands.add_parser("update-check", help="Read-only CLI_OPEN main revision and exact CI check")
    update = commands.add_parser("update-prepare", help="Prepare a separate reviewed CLI_OPEN checkout; never install")
    update.add_argument("--sha", required=True)
    update.add_argument("--approve", action="store_true", required=True)
    delegation_config = commands.add_parser("native-delegation-config", help="Print opt-in native delegation policy; never edit config")
    delegation_config.add_argument("--mode", choices=("off", "manual", "auto"), default="manual",
                                   help="Auto remains blocked until shared N09 admission is integrated")
    reasoning_config = commands.add_parser("native-reasoning-config", help="Print opt-in native adaptive reasoning config; never edit config")
    reasoning_config.add_argument("--provider", required=True)
    reasoning_config.add_argument("--model", required=True)
    reasoning_config.add_argument("--max-effort", choices=("low", "medium", "high"), default="medium")
    reasoning_config.add_argument("--metrics", action="store_true")
    context_config = commands.add_parser("native-context-config", help="Print an opt-in native context config fragment; never edit config")
    context_config.add_argument("--metrics", action="store_true", help="Enable numeric-only native hook debug metrics")
    context_config.add_argument("--economy-compaction", action="store_true",
                                help="Disable speculative background compaction; leave native automatic compaction unchanged")
    capabilities = commands.add_parser("capabilities", help="List the supervised capability boundary without inference")
    capabilities.add_argument("--profile", choices=("file-read", "project-read", "responses", "informational"),
                              default="file-read")
    n09 = commands.add_parser("n09-prepare", help="Prepare the separate exact-pin N09 source candidate")
    n09.add_argument("--install-dependencies", action="store_true", help="Explicitly install frozen upstream dependencies")
    tui = commands.add_parser("tui", help="Experimental native OpenCode TUI control center")
    tui.add_argument("--project", type=Path, default=Path.cwd())
    tui.add_argument("--native-release-archive", type=Path,
                     help="Use the matching checksum-pinned upstream release in ordinary native mode only")
    resume = tui.add_mutually_exclusive_group()
    resume.add_argument("-c", "--continue", dest="continue_session", action="store_true", help="Continue the last native OpenCode session")
    resume.add_argument("-s", "--session", dest="session_id", help="Native session ID (OpenCode may create it if absent)")
    tui.add_argument("--profile", type=Path, help="Existing private ChatGPT OAuth profile")
    tui.add_argument("--local-profile", type=Path, help="Existing loopback provider JSON profile")
    tui_mode = tui.add_mutually_exclusive_group()
    tui_mode.add_argument("--preview-chat-page", action="store_true", help="Opt in to the experimental local conversation page; original OpenCode UI is the default")
    tui_mode.add_argument("--native-composer", action="store_true", help="Experimental guarded native text composer; requires a fixed local profile")
    tui_mode.add_argument("--native-budget-profile", type=Path, help="Opt in to the N09 private native budget candidate")
    tui.add_argument("--native-review-plan", type=Path, help="Explicit owner-only N10 one-shot review plan; requires --native-budget-profile")
    tui.add_argument("--native-selected-skill", type=Path, action="append", default=[], metavar="SKILL.md",
                     help="Snapshot an explicitly selected skill into the native registry")
    tui.add_argument("--native-code-mode", action="store_true", help="Use the prepared native source runtime with progressive MCP discovery")
    tui.add_argument("--native-token-economy", action="store_true",
                     help="Use native source context deduplication and suppress speculative background compaction")
    tui.add_argument("--native-token-metrics", action="store_true",
                     help="Observe numeric native context, body/frame bytes and terminal usage; no inference added")
    tui.add_argument("--native-resource-governor", action="store_true",
                     help="Opt into adaptive Linux resource admission for the ordinary source TUI (one-hour lifetime)")
    tui.add_argument("--native-adaptive-reasoning", nargs=3, metavar=("PROVIDER", "MODEL", "MAX_EFFORT"),
                     help="Opt in to native adaptive reasoning for an exact provider/model; low, medium or high")
    tui.add_argument("--approve-native-skills", action="store_true",
                     help="Approve disclosure of selected skill content when explicitly activated")
    tui_mode.add_argument("--native-only", action="store_true",
                          help="Launch pinned OpenCode unchanged, without CLI_OPEN extensions")
    tui_mode.add_argument("--account-menu", action="store_true",
                          help="Open the original TUI with supervised account connection and model selection")
    tui_mode.add_argument("--native-account-composer", action="store_true",
                          help="Experimental ordinary multi-turn ChatGPT text composer")
    tui_mode.add_argument("--native-account-read-test", action="store_true",
                          help="One-turn native ChatGPT composer qualification with a synthetic read")
    tui.add_argument("--native-account-include", action="append", default=[], metavar="RELATIVE_FILE")
    tui.add_argument("--native-account-skill", action="append", default=[], type=Path, metavar="SKILL.md")
    tui.add_argument("--native-account-memory", action="store_true",
                     help="Authorize selective project memory disclosure to the account provider for this session")
    tui.add_argument("--approve-account-context", action="store_true",
                     help="Authorize disclosure of specifically selected immutable file and skill snapshots")
    tui.add_argument("--native-account-delegate", action="store_true",
                     help="Permit automatic bounded independent text workers, sharing account dispatch budget")
    tui.add_argument("--native-account-model", help="Exact connected ChatGPT catalog model ID")
    tui.add_argument("--native-account-fixture", choices=("read","skill","batch"), default="read",
                     help="One synthetic native tool qualification per account session")
    tui.add_argument("--approve-chatgpt", action="store_true", help="Authorize the synthetic account tool qualification")
    tui.add_argument("--accept-plan-output", action="store_true", help="Acknowledge no strict upstream output-token cap")
    tui.add_argument("--native-session-seconds", type=int, default=300, help="Native candidate admission lifetime (default 300, maximum 1800 seconds)")
    tui.add_argument("--native-session-requests", type=int, default=16, help="Cumulative model dispatch limit")
    tui.add_argument("--native-session-output-tokens", type=int, default=8192, help="Cumulative output budget (reported completed usage plus unresolved reservations)")
    memory_mode = tui.add_mutually_exclusive_group()
    memory_mode.add_argument("--native-memory", action="store_true", help="Opt in to selective memory for this session")
    memory_mode.add_argument("--native-memory-persist", action="store_true", help="Remember local retrieval consent for this project")
    memory_mode.add_argument("--no-native-memory", action="store_true", help="Disable retrieval and revoke saved project consent")
    tui.add_argument("--native-memory-write", action="store_true", help="Save explicit Remember:/Recuerda: statements after a validated local response")
    tui.add_argument("--native-pair-observer", action="store_true", help="Enable experimental loopback-only paired status observer; no remote tunnel or device control")
    tui.add_argument("--native-pair-mobile", action="store_true", help="Explicitly authorize paired browser text chat on a private LAN TLS listener")
    tui.add_argument("--native-pair-bind", help="Explicit private IPv4 address of this PC; no wildcard")
    tui.add_argument("--native-pair-cert", type=Path, help="TLS certificate already trusted by the mobile device")
    tui.add_argument("--native-pair-key", type=Path, help="Owner-only TLS private key")
    tui.add_argument("--native-llama-thinking", choices=("default", "auto", "on", "off"), default="default",
                     help="Opt-in llama.cpp template thinking control; verify the local template first")
    tui.add_argument("--native-reasoning", choices=("off", "auto", "low", "medium", "high"), default="off",
                     help="Optional adaptive local response-depth guidance; no extra model requests")
    tui.add_argument("--native-provider-effort", action="append", choices=("low", "medium", "high"), default=[],
                     help="Declare an independently verified supported local reasoning_effort value (repeatable)")
    tui.add_argument("--native-context-tokens", type=int, help="Operator-declared local model context window")
    tui.add_argument("--native-generation-tokens", type=int, help="Operator-declared local model output ceiling")
    tui.add_argument("--show-context-metrics", action="store_true", help="Show optional context diagnostics in this TUI session")
    chat_login = commands.add_parser("chatgpt-login", help="Connect a dedicated native ChatGPT OAuth profile")
    chat_login.add_argument("--profile", type=Path, required=True)
    chat_login.add_argument("--seconds", type=int, default=300)
    chat_check = commands.add_parser("chatgpt-check", help="Check native SDK OAuth method without sign-in or inference")
    chat_check.add_argument("--profile", type=Path, required=True)
    chat_check.add_argument("--seconds", type=int, default=30)
    chat_models = commands.add_parser("chatgpt-models", help="Show the connected profile's pinned SDK model catalog without inference")
    chat_models.add_argument("--profile", type=Path, required=True)
    chat_models.add_argument("--seconds", type=int, default=30)
    chat_discover = commands.add_parser("chatgpt-capabilities", help="Observe a clean native SDK registry without account inference")
    chat_discover.add_argument("--profile", type=Path, required=True, help="Existing private profile; not opened by discovery")
    chat_discover.add_argument("--seconds", type=int, default=60)
    read_probe = commands.add_parser("chatgpt-read-probe", help="Experimental native OAuth session; one synthetic read only")
    read_probe.add_argument("--profile", type=Path, required=True)
    read_probe.add_argument("--model", required=True)
    read_probe.add_argument("--state", type=Path, required=True, help="New private evidence directory outside checkout and profile")
    read_probe.add_argument("--seconds", type=int, default=240)
    read_probe.add_argument("--approve-chatgpt", action="store_true", required=True)
    read_probe.add_argument("--accept-plan-output", action="store_true", required=True)
    read_probe.add_argument("--approve-native-probe", action="store_true", required=True,
                            help="Authorize at most two account requests; synthetic memory file only")
    chat_propose = commands.add_parser("chatgpt-propose", help="Prepare a reviewed proposal with one native ChatGPT text request")
    chat_propose.add_argument("source", type=Path)
    chat_propose.add_argument("--profile", type=Path, required=True)
    chat_propose.add_argument("--include", action="append", required=True)
    chat_propose.add_argument("--prompt", required=True)
    chat_propose.add_argument("--model", required=True)
    chat_propose.add_argument("--seconds", type=int, default=180)
    chat_propose.add_argument("--approve-chatgpt", action="store_true",
                              help="Authorize disclosure of selected source and use of eligible ChatGPT plan quota")
    chat_propose.add_argument("--accept-plan-output", action="store_true",
                              help="Accept that plan usage has no strict upstream output-token cap")
    ask = commands.add_parser("chatgpt-ask", help="One approved text question, optionally with selected source")
    chat = commands.add_parser("chatgpt-chat", help="One approved turn in a bounded local text conversation")
    for command in (ask, chat):
        command.add_argument("--profile", type=Path, required=True)
        command.add_argument("--model", required=True)
        question_input = command.add_mutually_exclusive_group(required=True)
        question_input.add_argument("--prompt")
        question_input.add_argument("--prompt-stdin", action="store_true")
        command.add_argument("--seconds", type=int, default=90)
        command.add_argument("--approve-chatgpt", action="store_true")
        command.add_argument("--accept-plan-output", action="store_true")
    ask.add_argument("--source", type=Path)
    ask.add_argument("--include", action="append", default=[])
    ask_mode = ask.add_mutually_exclusive_group()
    ask_mode.add_argument("--discover-capabilities", action="store_true",
                          help="Include observed clean native registry names; no tools or selected files")
    ask_mode.add_argument("--guided", action="store_true",
                          help="Answer or recommend an existing OAuth workflow; no automatic execution")
    chat.add_argument("--state", type=Path, required=True, help="Dedicated private conversation directory")
    chat.add_argument("--new-session", action="store_true")
    chat.add_argument("--max-requests", type=int, help="Required on creation; immutable lifetime request budget")
    history_choice = chat.add_mutually_exclusive_group()
    history_choice.add_argument("--approve-history", action="store_true", help="Approve resending bounded previous turns")
    history_choice.add_argument("--without-history", action="store_true", help="Omit previous text for this turn")
    chat_status = commands.add_parser("chatgpt-chat-status", help="Inspect private conversation counters without inference")
    chat_status.add_argument("--profile", type=Path, required=True)
    chat_status.add_argument("--model", required=True)
    chat_status.add_argument("--state", type=Path, required=True)
    chat_status.set_defaults(new_session=False, max_requests=None)
    chat_resolve = commands.add_parser("chatgpt-chat-resolve", help="Acknowledge an uncertain reservation without refund or inference")
    chat_resolve.add_argument("--profile", type=Path, required=True)
    chat_resolve.add_argument("--model", required=True)
    chat_resolve.add_argument("--state", type=Path, required=True)
    chat_resolve.add_argument("--confirm-consumed", action="store_true", required=True)
    chat_resolve.set_defaults(new_session=False, max_requests=None)
    chat_revoke = commands.add_parser("chatgpt-chat-revoke", help="Clear carried text without inference or refund")
    chat_revoke.add_argument("--profile", type=Path, required=True)
    chat_revoke.add_argument("--model", required=True)
    chat_revoke.add_argument("--state", type=Path, required=True)
    chat_revoke.add_argument("--confirm-revoke", action="store_true", required=True)
    chat_revoke.set_defaults(new_session=False, max_requests=None)
    commands.add_parser("diag", help="Start the read-only MCP broker over stdio")
    commands.add_parser("qualify-linux", help="Qualify isolation with a fixed synthetic session")
    review = commands.add_parser("review-workspace", help="Review a disposable copy with explicit changes")
    review.add_argument("source", type=Path)
    apply = commands.add_parser("apply-workspace", help="Publish an approved review to a separate Git branch")
    apply.add_argument("source", type=Path)
    apply.add_argument("--approve", required=True)
    candidate = commands.add_parser("validate-proposal", help="Test a reviewed proposal before creating any Git ref")
    candidate.add_argument("--seconds", type=int, default=90)
    candidate.add_argument("--approve", required=True, metavar="REVIEW_DIGEST")
    candidate.add_argument("source", type=Path)
    candidate.add_argument("argv", nargs=argparse.REMAINDER, help="Operator-selected command after the project root")
    native_review = commands.add_parser("native-review", help="Plan or validate an approved proposal for a saved native Git worktree")
    native_review.add_argument("--database", type=Path, required=True)
    native_review.add_argument("--session", required=True)
    native_review.add_argument("--base", required=True)
    native_review.add_argument("--approve", required=True, metavar="REVIEW_DIGEST")
    native_review.add_argument("--seconds", type=int, default=90)
    review_mode = native_review.add_mutually_exclusive_group(required=True)
    review_mode.add_argument("--plan", action="store_true")
    review_mode.add_argument("--approve-command", metavar="COMMAND_DIGEST")
    native_review.add_argument("source", type=Path)
    native_review.add_argument("argv", nargs=argparse.REMAINDER, help="Operator-selected command after the worktree root")
    develop = commands.add_parser("chatgpt-develop", help="Bounded ChatGPT proposal, test and correction without publication")
    develop.add_argument("--profile", required=True, type=Path)
    develop.add_argument("--include", required=True, action="append")
    develop.add_argument("--create", action="append", default=[],
                         help="Authorize a specific absent file in an existing project directory")
    develop.add_argument("--model", required=True)
    development_prompt = develop.add_mutually_exclusive_group(required=True)
    development_prompt.add_argument("--prompt")
    development_prompt.add_argument("--prompt-stdin", action="store_true", help="Read the bounded instruction from stdin")
    develop.add_argument("--approve-chatgpt", action="store_true")
    develop.add_argument("--accept-plan-output", action="store_true")
    develop.add_argument("--approve-test-feedback", action="store_true",
                         help="Authorize sending bounded failed test output and previous proposal to ChatGPT")
    develop.add_argument("--attempts", type=int, default=1, choices=(1, 2, 3))
    develop.add_argument("--seconds", type=int, default=300)
    develop.add_argument("--test-seconds", type=int, default=90)
    develop.add_argument("source", type=Path)
    develop.add_argument("argv", nargs=argparse.REMAINDER, help="Operator-selected command after the project root")
    local_develop = commands.add_parser("local-develop", help="Local reviewed proposal and isolated fixed unittest; no publication")
    local_develop.add_argument("--local-profile", required=True, type=Path)
    local_develop.add_argument("--include", required=True, action="append")
    local_develop.add_argument("--test-module", required=True)
    local_develop.add_argument("--approve-local", action="store_true")
    local_develop.add_argument("--state", required=True, type=Path, help="New private state outside the target project")
    local_prompt = local_develop.add_mutually_exclusive_group(required=True)
    local_prompt.add_argument("--prompt")
    local_prompt.add_argument("--prompt-stdin", action="store_true")
    local_develop.add_argument("--seconds", type=int, default=240)
    local_develop.add_argument("--test-seconds", type=int, default=90)
    local_develop.add_argument("--attempts", type=int, choices=(1,), default=1,
                               help="Local development is single-attempt; use chatgpt-develop for correction")
    local_develop.add_argument("--model-context-tokens", type=int, default=8192)
    local_develop.add_argument("--model-output-tokens", type=int, default=768)
    local_develop.add_argument("source", type=Path)
    qualify = commands.add_parser("qualify-v1", help="Opt-in local identity, capability and grounded read acceptance gate")
    qualify.add_argument("--local-profile", required=True, type=Path)
    qualify.add_argument("--approve-local", action="store_true")
    qualify.add_argument("--diagnostic-only", action="store_true",
                         help="Evaluate independent local controls once; never qualify or dispatch OAuth development")
    qualify.add_argument("--self-improve", action="store_true", help="After local gates pass, use the existing ChatGPT OAuth development route")
    qualify.add_argument("--profile", type=Path, help="Existing private ChatGPT OAuth profile")
    qualify.add_argument("--chatgpt-model", help="Exact ChatGPT catalog model")
    qualify.add_argument("--approve-chatgpt", action="store_true")
    qualify.add_argument("--accept-plan-output", action="store_true")
    qualify.add_argument("--approve-test-feedback", action="store_true")
    qualify.add_argument("--oauth-attempts", type=int, choices=(1, 2, 3), default=1)
    qualify.add_argument("--seconds", type=int, default=240, help="Deadline for each model task")
    qualify.add_argument("--upstream-timeout", type=int, default=120,
                         help="Explicit per-request provider timeout (1–300 seconds; within task deadline)")
    qualify.add_argument("--model-context-tokens", type=int, default=8192)
    qualify.add_argument("--model-output-tokens", type=int, default=768)
    qualify.add_argument("--local-seed", type=int, default=42,
                         help="Requested local seed for the deterministic qualification protocol")
    local_chat = commands.add_parser("local-chat", help="Bounded persistent local conversation over supervised tasks")
    local_chat.add_argument("--local-profile", required=True, type=Path)
    local_chat.add_argument("--state", required=True, type=Path)
    local_chat.add_argument("--new-session", action="store_true")
    local_chat.add_argument("--max-requests", type=int)
    local_chat.add_argument("--approve-local", action="store_true")
    local_chat.add_argument("--approve-history", action="store_true")
    local_chat.add_argument("--guided", action="store_true", help="Answer or request selected files; first turn is tool-free")
    local_chat.add_argument("--expected-local-port", type=int, help="Bind turn to launcher-observed port")
    local_chat.add_argument("--expected-local-model", help="Bind turn to launcher-observed model")
    local_chat.add_argument("--without-history", action="store_true",
                            help="Explicitly omit prior text for this turn without deleting it")
    local_chat.add_argument("--source", type=Path)
    local_chat.add_argument("--include", action="append", default=[])
    local_chat.add_argument("--search-tools", choices=("none", "glob", "grep", "both"),
                            help="Narrow this selected-file turn's search tools")
    local_chat.add_argument("--responses", action="store_true")
    local_chat.add_argument("--code-mode", action="store_true")
    local_chat.add_argument("--skill", type=Path, action="append", default=[])
    local_chat.add_argument("--delegate", action="append", default=[], help="Explicitly approved read-only worker instruction (up to two)")
    local_chat.add_argument("--seconds", type=int, default=240)
    local_chat.add_argument("--model-context-tokens", type=int, default=8192)
    local_chat.add_argument("--model-output-tokens", type=int, default=768)
    local_chat_prompt = local_chat.add_mutually_exclusive_group(required=True)
    local_chat_prompt.add_argument("--prompt")
    local_chat_prompt.add_argument("--prompt-stdin", action="store_true")
    local_revoke = commands.add_parser("local-chat-revoke", help="Clear carried context without inference; future file scopes need approval")
    local_revoke.add_argument("--local-profile", required=True, type=Path)
    local_revoke.add_argument("--state", required=True, type=Path)
    local_revoke.add_argument("--confirm-revoke", action="store_true")
    for name in ("local-chat-status", "local-chat-resolve"):
        recovery = commands.add_parser(name, help="Inspect or acknowledge a local reservation without inference")
        recovery.add_argument("--local-profile", required=True, type=Path)
        recovery.add_argument("--state", required=True, type=Path)
        if name == "local-chat-resolve":
            recovery.add_argument("--confirm-consumed", action="store_true")
    validate = commands.add_parser("validate-review", help="Run an operator-selected command on an isolated reviewed commit")
    validate.add_argument("--seconds", type=int, default=45)
    validate.add_argument("--approve", required=True, metavar="REVIEW_DIGEST")
    validate.add_argument("source", type=Path)
    validate.add_argument("argv", nargs=argparse.REMAINDER, help="Command and arguments after the repository root")
    task = commands.add_parser("run-read-task", help="Run or reopen a read-only native task with a local provider")
    task.add_argument("source", type=Path)
    task.add_argument("--state", type=Path, required=True)
    task.add_argument("--identity", required=True)
    destination = task.add_mutually_exclusive_group(required=True)
    destination.add_argument("--port", type=int)
    destination.add_argument("--remote-url", help="Fixed HTTPS Chat Completions endpoint")
    task.add_argument("--approve-remote", action="store_true",
                      help="Authorize sending this input and task context to the selected provider and possible charges")
    task.add_argument("--model", required=True)
    task.add_argument("--seconds", type=int, default=45)
    task.add_argument("--admission-wait", type=int, default=0,
                      help="Wait up to this many seconds for a free resource slot (0–60, within task deadline)")
    task.add_argument("--startup-trace", action="store_true",
                      help="Emit fixed SDK startup timing events on stderr (no task content)")
    task.add_argument("--recover", action="store_true",
                      help="Reopen an eligible task using CLI_OPEN_TASK_RECOVERY_TOKEN")
    task.add_argument("--synthetic-mcp", choices=("allow", "deny"),
                      help="Enable the fixed local MCP receipt probe with the selected native permission")
    task.add_argument("--max-mcp-calls", type=int, metavar="COUNT",
                      help="Lifetime synthetic MCP effects (1–8, default 8)")
    task.add_argument("--resource-limits", choices=("off", "advisory", "enforce"), default="enforce",
                      help="Bounded resource admission for the supervised task")
    run = commands.add_parser("run", help="Read authorized files or prepare a reviewed single-file replacement")
    run.add_argument("source", type=Path, nargs="?")
    run.add_argument("--informational", action="store_true",
                     help="Answer an identity, capability or diagnostic question without file access")
    run.add_argument("--include", action="append", default=[], metavar="RELATIVE_FILE",
                     help="Use source as the project root and select a local read-only snapshot file")
    run.add_argument("--search-tools", choices=("none", "glob", "grep", "both"),
                     help="Narrow fresh local project reads; read remains available; no scope expansion")
    prompt = run.add_mutually_exclusive_group(required=True)
    prompt.add_argument("--prompt", help="User instruction; do not include secrets")
    prompt.add_argument("--prompt-stdin", action="store_true", help="Read a bounded user instruction from stdin")
    run.add_argument("--state", type=Path, help="New private task directory; defaults to a private directory under /tmp")
    run.add_argument("--propose-edit", type=Path, metavar="PROJECT_ROOT",
                     help="Review a model-proposed replacement in this Git project, without publishing")
    run.add_argument("--structured-proposal", action="store_true",
                     help="Use a JSON schema for the final proposal with a compatible local provider")
    run.add_argument("--json-answer-after", metavar="RELATIVE_FILE",
                     help="Request a JSON object only after verified delivery of this authorized file; local Chat Completions only")
    run.add_argument("--json-read-report", action="store_true",
                     help="Use the exact read report schema with --json-answer-after")
    run.add_argument("--json-info-report", choices=("identity", "capabilities"),
                     help="Type-only JSON schema for a fresh local informational report")
    run.add_argument("--local-temperature", type=float,
                     help="Explicit sampling temperature for a fresh local Chat Completions task")
    run.add_argument("--local-seed", type=int,
                     help="Explicit sampling seed for a fresh local Chat Completions task")
    run.add_argument("--responses", action="store_true",
                     help="Experimental fresh local Responses function-tool task (no OAuth or remote endpoint)")
    run.add_argument("--delegation", choices=("off", "manual", "auto"), default="off",
                     help="Use bounded native child sessions for operator-supplied read tasks")
    run.add_argument("--delegate", action="append", default=[], metavar="INSTRUCTION",
                     help="Authorize a read-only child instruction (up to two)")
    run.add_argument("--skill", type=Path, action="append", default=[], metavar="SKILL.md",
                     help="Authorize a local skill for a fresh local Responses task (repeatable)")
    run.add_argument("--code-mode", action="store_true",
                     help="Authorize bounded native read batches in a fresh local Responses task")
    target = run.add_mutually_exclusive_group(required=True)
    target.add_argument("--port", type=int)
    target.add_argument("--remote-url")
    target.add_argument("--local-profile", type=Path, help="JSON file containing the local port and model ID")
    run.add_argument("--approve-remote", action="store_true",
                     help="Authorize sending the instruction and selected file to the exact provider and possible charges")
    run.add_argument("--model", help="Exact model ID for --port or --remote-url")
    run.add_argument("--seconds", type=int, default=90)
    run.add_argument("--upstream-timeout", type=int, default=30, metavar="SECONDS",
                     help="Maximum provider inactivity, bounded by the overall task deadline")
    run.add_argument("--max-tool-calls", type=int, metavar="COUNT",
                     help="Lifetime call slots for local Responses (1–32, default 32, three slots per read batch)")
    run.add_argument("--admission-wait", type=int, default=15)
    run.add_argument("--startup-trace", action="store_true")
    run.set_defaults(recover=False, synthetic_mcp=None, resource_limits="enforce")
    probe_local = commands.add_parser("provider-probe", help="Bounded loopback-only synthetic capability checks, not tool authorization")
    probe_local.add_argument("--local-profile", type=Path, required=True)
    probe_local.add_argument("--approve-local", action="store_true", required=True)
    probe_local.add_argument("--llama-thinking", action="store_true", help="Also compare the llama.cpp template thinking switch")
    probe_local.add_argument("--output-tokens", type=int, default=1024)
    probe_local.add_argument("--seconds", type=int, default=120, help="Per-request timeout; no retries")
    find = commands.add_parser("find-skills", help="Discover skills in Vercel's public catalog")
    find.add_argument("query", nargs="?", help="Public topic to send to skills.sh")
    inject = commands.add_parser("inject-context", help="Incorporar sobre de memoria como datos no confiables")
    inject.add_argument("--prompt", required=True, help="Prompt del usuario")
    inject.add_argument("--envelope", required=True, help="Sobre JSON de contexto emitido por memoria context")
    inject.add_argument("--max-context-bytes", type=int, help="Presupuesto del sobre de memoria, 128–98304 bytes")
    text_budgets = runpy.run_path(str(Path(__file__).with_name("text_budgets.py")))
    develop.add_argument("--feedback-bytes", type=int, default=text_budgets["FEEDBACK_BYTES"],
                         help="Maximum serialized correction feedback with explicit disclosure approval")
    develop.add_argument("--candidate-state", type=Path,
                         help="Create a private directory outside the project for the last verified candidate")
    for command in (run, task):
        text_budgets["add_native_arguments"](command)
        command.add_argument("--loop-limit", type=int, default=3, metavar="COUNT",
                             help="Consecutive identical tool calls before the final-answer guard (2-8)")
        command.add_argument("--no-loop-rescue", action="store_true",
                             help="Fail on a detected tool loop instead of reserving one textual answer")
    for command in (chat_propose, ask, chat, develop):
        text_budgets["add_arguments"](command, source=command is not chat)
    options = parser.parse_args(argv)
    if options.command in ("update-check", "update-prepare"):
        updater = runpy.run_path(str(Path(__file__).with_name("updater.py")))
        root = Path(__file__).resolve().parents[2]
        try:
            result = (updater["check"](root) if options.command == "update-check"
                      else updater["prepare"](root, options.sha))
            print(json.dumps(result, ensure_ascii=True))
            return 0
        except (ValueError, OSError, subprocess.SubprocessError):
            print("CLI_OPEN update unavailable; active checkout unchanged.", file=sys.stderr)
            return 1
    host = PLATFORM_POLICY["current"]()
    if options.command == "tui" and (not host["supervised_candidate"] or
                                      options.native_release_archive is not None):
        if (not PLATFORM_POLICY["ordinary_options"](options, parser.parse_args(["tui"])) or
                any(name in os.environ for name in
                    ("CLI_OPEN_N09_PROFILE", "CLI_OPEN_N10_HOST", "CLI_OPEN_N11_SNAPSHOT",
                     "CLI_OPEN_N16_ECONOMY", "CLI_OPEN_N16_METRICS"))):
            print("BLOCKED: supervised or extension options cannot fall back to ordinary native mode.",
                  file=sys.stderr)
            return 1
        if elevated(platform.system()) is not False:
            print("BLOCKED: ordinary native release requires a non-elevated operator.", file=sys.stderr)
            return 1
        if not (sys.stdin.isatty() and sys.stdout.isatty()):
            print("Native release requires an interactive terminal.", file=sys.stderr)
            return 1
        try:
            native = runpy.run_path(str(Path(__file__).with_name("tui.py")))
            session_args = native["native_session_arguments"](options, ordinary=True)
            print("Ordinary upstream OpenCode: native permissions and settings only; no CLI_OPEN supervised guarantees.",
                  file=sys.stderr)
            return PLATFORM_POLICY["launch_native"](Path(__file__).resolve().parents[2],
                                                     options, session_args, host=host)
        except (ValueError, OSError, subprocess.SubprocessError) as error:
            print(str(error), file=sys.stderr)
            return 1
    if not host["supervised_candidate"] and options.command not in PLATFORM_POLICY["PORTABLE_COMMANDS"]:
        print("BLOCKED: this CLI_OPEN operation requires qualified Linux isolation; PLAN and doctor remain available.",
              file=sys.stderr)
        return 1
    if options.command == "doctor":
        report = doctor()
        if options.check or options.require_ready:
            report["checks"] = check_runtime()
        print(json.dumps(report, ensure_ascii=True, indent=2))
        if options.require_ready and not report["checks"]["ready_for_integration_tests"]:
            return 1
    elif options.command == "native-delegation-config":
        package = Path(__file__).resolve().parents[1] / "native-integration/delegation-policy"
        fragment = {"plugins": [{"package": str(package), "options": {
            "enabled": True, "mode": options.mode}}]}
        print(json.dumps(fragment, ensure_ascii=True, indent=2))
    elif options.command == "native-reasoning-config":
        for value in (options.provider, options.model):
            if not value.strip() or len(value) > 256 or any(ord(char) < 32 for char in value):
                parser.error("invalid native provider or model ID")
        package = Path(__file__).resolve().parents[1] / "native-integration/adaptive-reasoning"
        fragment = {"plugins": [{"package": str(package), "options": {
            "enabled": True, "metrics": options.metrics, "models": [{
                "providerID": options.provider, "modelID": options.model,
                "maxEffort": options.max_effort}]}}]}
        print(json.dumps(fragment, ensure_ascii=True, indent=2))
    elif options.command == "native-context-config":
        package = Path(__file__).resolve().parents[1] / "native-integration/context-policy"
        fragment = {"plugins": [{"package": str(package), "options": {
            "optimize": True, "metrics": options.metrics}}]}
        if options.economy_compaction:
            fragment["compaction"] = {"background": False}
        print(json.dumps(fragment, ensure_ascii=True, indent=2))
    elif options.command == "n09-prepare":
        try:
            runpy.run_path(str(Path(__file__).resolve().parents[1] / "native-integration/n09/runtime.py"))["prepare"](install_dependencies=options.install_dependencies)
            return 0
        except (OSError, ValueError, subprocess.SubprocessError):
            print("BLOCKED: N09 candidate preparation failed; original engine unchanged", file=sys.stderr)
            return 1
    elif options.command == "tui":
        try:
            return runpy.run_path(str(Path(__file__).with_name("tui.py")))["launch"](options, check_runtime)
        except (ValueError, OSError, subprocess.SubprocessError) as error:
            print(str(error), file=sys.stderr)
            return 1
    elif options.command == "qualify-linux":
        return qualify_linux()
    elif options.command == "capabilities":
        module = runpy.run_path(str(Path(__file__).with_name("capabilities.py")))
        project = options.profile == "project-read"
        responses = options.profile == "responses"
        informational = options.profile == "informational"
        rows = module["inventory"](informational=informational, project=project, responses=responses)
        print(json.dumps({"profile": options.profile,
                          "authorized": module["authorized_tools"](informational=informational,
                                                                    project=project, responses=responses),
                          "inventory": rows,
                          "source": "profile-template",
                          "note": "Not a live native inventory. Successful supervised tasks report native_capabilities with registry and provider exposure; no execution grant."},
                         indent=2))
    elif options.command == "provider-probe":
        try:
            module = runpy.run_path(str(Path(__file__).with_name("provider_probe.py")))
            print(json.dumps(module["run"](options), indent=2))
        except (ValueError, OSError) as error:
            print("Local provider probe rejected: " + str(error), file=sys.stderr)
            return 1
    elif options.command == "find-skills":
        catalog = runpy.run_path(str(Path(__file__).with_name("skill_catalog.py")))
        try:
            print(json.dumps(catalog["discover"](options.query)))
        except (OSError, subprocess.SubprocessError):
            print("Skills catalog lookup failed or curl is unavailable.", file=sys.stderr)
            return 1
        except ValueError as error:
            print(error, file=sys.stderr)
            return 1
    elif options.command in ("chatgpt-login", "chatgpt-propose", "chatgpt-check", "chatgpt-models", "chatgpt-capabilities", "chatgpt-read-probe"):
        module = runpy.run_path(str(Path(__file__).with_name("chatgpt_text.py")))
        try:
            result = (module["propose"](options, bubblewrap_command) if options.command == "chatgpt-propose"
                      else module["invoke"](options))
        except module["NativeOperationError"] as error:
            print(error, file=sys.stderr)
            return 1
        except KeyboardInterrupt:
            print("ChatGPT operation cancelled. No automatic retry.", file=sys.stderr)
            return 130
        except (ValueError, OSError, sqlite3.Error, subprocess.SubprocessError):
            print("ChatGPT native text operation rejected or failed; no automatic retry.", file=sys.stderr)
            return 1
        print(json.dumps(result))
    elif options.command in ("chatgpt-ask", "chatgpt-chat", "chatgpt-chat-status", "chatgpt-chat-resolve", "chatgpt-chat-revoke"):
        module = runpy.run_path(str(Path(__file__).with_name("chatgpt_chat.py")))
        try:
            if getattr(options, "prompt_stdin", False):
                raw = sys.stdin.buffer.read(USER_PROMPT_BYTES + 1)
                if len(raw) > USER_PROMPT_BYTES:
                    raise module["ChatDiagnostic"]("Prompt exceeds byte budget; no request sent.")
                options.prompt = raw.decode("utf-8")
            operation = {"chatgpt-ask": "ask", "chatgpt-chat": "chat", "chatgpt-chat-status": "status",
                         "chatgpt-chat-resolve": "resolve_pending", "chatgpt-chat-revoke": "revoke"}[options.command]
            result = module[operation](options)
        except module["ChatDiagnostic"] as error:
            print(error, file=sys.stderr)
            return 1
        except KeyboardInterrupt:
            print("Chat cancelled; no automatic retry.", file=sys.stderr)
            return 130
        except (ValueError, OSError, sqlite3.Error, subprocess.SubprocessError, RecursionError):
            print("Chat rejected or stopped; no automatic retry.", file=sys.stderr)
            return 1
        print(json.dumps(result, ensure_ascii=True))
    elif options.command in ("run-read-task", "run"):
        if options.command == "run":
            if options.informational and options.source is not None:
                run.error("--informational does not accept a source")
            if not options.informational and options.source is None:
                run.error("source is required unless --informational is set")
            if options.local_profile is not None:
                if options.model is not None or options.approve_remote:
                    run.error("--local-profile supplies the model and requires local execution")
                local_profile = runpy.run_path(str(Path(__file__).with_name("local_profile.py")))
                try:
                    options.port, options.model = local_profile["load"](options.local_profile)
                except local_profile["InvalidProfile"] as error:
                    run.error(str(error))
            elif options.model is None:
                run.error("--model is required with --port or --remote-url")
        owner = runpy.run_path(str(Path(__file__).with_name("task_owner.py")))
        try:
            if options.command == "run":
                if options.prompt_stdin:
                    raw = sys.stdin.buffer.read(USER_PROMPT_BYTES + 1)
                    if len(raw) > USER_PROMPT_BYTES:
                        raise ValueError("user instruction too large")
                    options.prompt = raw.decode("utf-8")
                options.identity = "run_" + secrets.token_hex(16)
                if options.state is None:
                    options.state = Path(tempfile.mkdtemp(prefix="cli-open-run-", dir="/tmp")) / "task"
                    print("Private task state: " + str(options.state), file=sys.stderr)
            owner["run"](options, bubblewrap_command)
        except owner["NativeOutputTruncated"] as error:
            if local_stage:
                print(json.dumps({"local_error": "output_length"}))
            print(error, file=sys.stderr)
            return 1
        except owner["NativeTaskDeadline"]:
            if local_stage:
                print(json.dumps({"local_error": "deadline"}))
            print("Supervised task deadline expired. No automatic retry; inspect private state.", file=sys.stderr)
            return 1
        except (owner["ResourceAdmissionError"], owner["EnvironmentUnavailable"]) as error:
            print(error, file=sys.stderr)
            return 1
        except (ValueError, OSError, sqlite3.Error, subprocess.SubprocessError):
            print("Supervised read task rejected or failed.", file=sys.stderr)
            return 1
    elif options.command in ("local-chat", "local-chat-revoke", "local-chat-status", "local-chat-resolve"):
        local = runpy.run_path(str(Path(__file__).with_name("local_chat.py")))
        try:
            if options.command == "local-chat":
                if options.prompt_stdin:
                    raw = sys.stdin.buffer.read(USER_PROMPT_BYTES + 1)
                    if len(raw) > USER_PROMPT_BYTES:
                        raise ValueError("local instruction too large")
                    options.prompt = raw.decode("utf-8")
                dispatch = runpy.run_path(str(Path(__file__).with_name("local_acceptance.py")))["dispatch_supervised"]
                result = local["chat"](options, lambda argv: dispatch(argv, main))
            else:
                operation = {"local-chat-revoke": "revoke", "local-chat-status": "status",
                             "local-chat-resolve": "resolve_pending"}[options.command]
                result = local[operation](options)
        except local["STORE"]["ChatDiagnostic"] as error:
            print(error, file=sys.stderr)
            return 1
        except KeyboardInterrupt:
            return 130
        except (ValueError, OSError, sqlite3.Error, subprocess.SubprocessError, RecursionError):
            print("Local conversation stopped or rejected; inspect private state. No automatic retry.", file=sys.stderr)
            return 1
        print(json.dumps(result, ensure_ascii=True))
    elif options.command in ("local-develop", "qualify-v1"):
        module = runpy.run_path(str(Path(__file__).with_name("local_acceptance.py")))
        try:
            if options.command == "local-develop":
                if options.prompt_stdin:
                    raw = sys.stdin.buffer.read(USER_PROMPT_BYTES + 1)
                    if len(raw) > USER_PROMPT_BYTES:
                        raise ValueError("local instruction exceeds 4096 bytes")
                    options.prompt = raw.decode("utf-8")
                result = module["develop"](options, lambda argv: module["dispatch_supervised"](argv, main),
                                           bubblewrap_command)
            else:
                result = module["qualify"](options, lambda argv: module["dispatch_supervised"](argv, main),
                                           bubblewrap_command)
        except KeyboardInterrupt:
            print("Local qualification cancelled; no publication.", file=sys.stderr)
            return 130
        except (ValueError, OSError, sqlite3.Error, subprocess.SubprocessError, RecursionError):
            print("Local qualification stopped; no automatic retry or publication.", file=sys.stderr)
            return 1
        print(json.dumps(result, ensure_ascii=True))
        return 0 if result["passed"] else 1
    elif options.command == "native-review":
        module = runpy.run_path(str(Path(__file__).with_name("native_review.py")))
        command = options.argv[1:] if options.argv[:1] == ["--"] else options.argv
        try:
            if options.plan:
                result = module["prepare_review"](options.source, options.database, options.session,
                                                  options.base, options.approve, command, options.seconds)
            else:
                workspace = runpy.run_path(str(Path(__file__).with_name("workspace.py")))
                edits = workspace["parse_request"](sys.stdin.buffer)
                result = module["run_bound_review"](
                    options.source, options.database, options.session, options.base, {"edits": edits},
                    options.approve, command, options.seconds, options.approve_command, bubblewrap_command)
        except KeyboardInterrupt:
            print("Native review cancelled. No automatic retry or publication.", file=sys.stderr)
            return 130
        except (OSError, ValueError, sqlite3.Error, subprocess.SubprocessError, RecursionError):
            print("Native review rejected or uncertain. Check the saved session, worktree, approvals and sandbox.",
                  file=sys.stderr)
            return 1
        print(json.dumps(result, ensure_ascii=True))
        return 0 if options.plan or result["outcome"] == "passed" else 1
    elif options.command in ("validate-proposal", "chatgpt-develop"):
        development = runpy.run_path(str(Path(__file__).with_name("development_flow.py")))
        try:
            if options.command == "validate-proposal":
                workspace = runpy.run_path(str(Path(__file__).with_name("workspace.py")))
                edits = workspace["parse_request"](sys.stdin.buffer)
                command = options.argv[1:] if options.argv[:1] == ["--"] else options.argv
                module = runpy.run_path(str(Path(__file__).with_name("candidate_validation.py")))
                result = module["validate"](options.source, {"edits": edits}, options.approve,
                                            command, options.seconds, bubblewrap_command)
            else:
                if options.prompt_stdin:
                    raw = sys.stdin.buffer.read(USER_PROMPT_BYTES + 1)
                    if len(raw) > USER_PROMPT_BYTES:
                        raise ValueError("user instruction too large")
                    options.prompt = raw.decode("utf-8")
                result = development["develop"](options, bubblewrap_command)
        except development["DevelopmentDiagnostic"] as error:
            print(error, file=sys.stderr)
            return 1
        except KeyboardInterrupt:
            print("Development cancelled. No automatic retry or publication.", file=sys.stderr)
            return 130
        except (OSError, ValueError, sqlite3.Error, subprocess.SubprocessError, RecursionError) as error:
            validation = runpy.run_path(str(Path(__file__).with_name("workspace_validation.py")))
            print(validation["validation_diagnostic"](error)
                  or "Development or candidate validation stopped. No automatic retry or publication.", file=sys.stderr)
            return 1
        print(json.dumps(result))
        if result.get("stop_reason", "").endswith("_cancelled"):
            return 130
        if result.get("exit_code", (result.get("validation") or {}).get("exit_code", 1)):
            return 1
    elif options.command == "validate-review":
        validation = runpy.run_path(str(Path(__file__).with_name("workspace_validation.py")))
        command = options.argv[1:] if options.argv[:1] == ["--"] else options.argv
        try:
            result = validation["validate"](options.source, options.approve, command,
                                            options.seconds, bubblewrap_command)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            print(validation["validation_diagnostic"](error) or "Reviewed validation failed.", file=sys.stderr)
            return 1
        print(json.dumps(result))
        if result["exit_code"]:
            return 1
    elif options.command in ("review-workspace", "apply-workspace"):
        workspace = runpy.run_path(str(Path(__file__).with_name("workspace.py")))
        git_workspace = runpy.run_path(str(Path(__file__).with_name("workspace_git.py")))
        try:
            source = options.source.absolute()
            edits = workspace["parse_request"](sys.stdin.buffer)
            base = git_workspace["base_commit"](source)
            changes = workspace["review"](source, edits, bubblewrap_command)
            if git_workspace["base_commit"](source) != base:
                raise workspace["SourceChanged"]("Git base changed")
            digest = git_workspace["approval"](source, base, changes, edits)
            report = {
                "mode": "review-only", "base": base, "approval": digest,
                "changes": [{key: value for key, value in change.items() if key != "before_version"}
                            for change in changes],
            }
            if options.command == "apply-workspace":
                if not base or options.approve != digest:
                    raise workspace["SourceChanged"]("missing Git base or approval mismatch")
                reference, commit, already_published = git_workspace["publish"](
                    source, base, edits, changes, digest, workspace["verify_sources"],
                )
                report = {
                    "mode": "already-published" if already_published else "published-review",
                    "reference": reference, "commit": commit,
                }
        except git_workspace["PublicationConflict"] as error:
            print(str(error), file=sys.stderr)
            return 1
        except workspace["SourceChanged"]:
            print("Review rejected because the original changed during the operation.", file=sys.stderr)
            return 1
        except (workspace["IsolatedEditFailed"], subprocess.SubprocessError):
            print("Isolated editing or validation failed. The copy was discarded.", file=sys.stderr)
            return 1
        except (ValueError, OSError, RecursionError):
            print("Review rejected due to invalid input, an invalid source, or unavailable isolation.", file=sys.stderr)
            return 1
        print(json.dumps(report))
    elif options.command == "diag":
        broker = Path(__file__).resolve().parent.parent / "broker"
        return subprocess.run([sys.executable, "-I", "-B", str(broker)], env={}, check=False).returncode
    elif options.command == "inject-context":
        context_mod = runpy.run_path(str(Path(__file__).with_name("context.py")))
        try:
            if len(options.envelope.encode("utf-8")) > 112 * 1024:
                raise ValueError("context envelope input exceeds 112 KiB")
            envelope_data = json.loads(options.envelope)
            budget = options.max_context_bytes
            if budget is None:
                budget = context_mod["DEFAULT_CONTEXT_BYTES"]
            # Render and measure the same validated memory envelope once.
            prompt, meas = context_mod["prepare_context"](options.prompt, envelope_data, budget)
            print(prompt)
            print(
                f"[R3.1 local-prompt] user={meas['component_bytes']['user_prompt']}b ",
                f"wrapper={meas['component_bytes']['wrapper']}b memory={meas['component_bytes']['memory']}b total={meas['component_bytes']['total']}b",
                file=sys.stderr,
            )
        except (ValueError, RecursionError) as exc:
            print(f"Context envelope rejected: {exc}", file=sys.stderr)
            return 1
    else:
        print("PLAN active. Execution, writes, and remote inference are disabled.")
    return 0


def terminate(signum, _frame):
    # Unwind the active subprocess and disposable workspace on service stop.
    raise SystemExit(128 + signum)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, terminate)
    raise SystemExit(main())
