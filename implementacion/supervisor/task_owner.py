"""Own a read-only native task using the existing gateway and sandbox."""
from contextlib import ExitStack, closing, contextmanager
import ctypes
import fcntl
import hashlib
import hmac
import json
import os
from pathlib import Path
import platform
import re
import runpy
import secrets
import select
import shutil
import signal
import sqlite3
import stat
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BUN_SHA = json.loads((HERE.parent / "pins.json").read_text(encoding="utf-8"))["bun"]["executable_sha"]
RESOURCE_LIMITS = runpy.run_path(str(HERE / "resource_limits.py"))
TEXT_BUDGETS = runpy.run_path(str(HERE / "text_budgets.py"))
CAPABILITIES = runpy.run_path(str(HERE / "capabilities.py"))
PIN_REVISION = json.loads((HERE.parent / "pins.json").read_text(encoding="utf-8"))["sdk_revision"]
ResourceAdmissionError = RESOURCE_LIMITS["ResourceAdmissionError"]


class EnvironmentUnavailable(ValueError):
    """Only fixed, non-sensitive environment diagnostics may use this type."""


class NativeOutputTruncated(EnvironmentUnavailable):
    """Fixed terminal diagnostic; partial model output cannot be reviewed."""


class NativeTaskDeadline(TimeoutError):
    """A supervisor-owned task deadline expired; its reservations remain consumed."""


@contextmanager
def managed(command, *, graceful=False, graceful_timeout=1, **options):
    parent = os.getpid()
    libc = ctypes.CDLL(None, use_errno=True)

    def bind_parent():
        if libc.prctl(1, signal.SIGKILL, 0, 0, 0) != 0 or os.getppid() != parent:
            os._exit(125)

    with subprocess.Popen(command, preexec_fn=bind_parent, **options) as child:
        try:
            yield child
        finally:
            if graceful and child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=graceful_timeout)
                except subprocess.TimeoutExpired:
                    pass
            if child.poll() is None:
                child.kill()
            child.wait(timeout=5)


def private_info(path, *, directory=False):
    info = path.lstat()
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    mode = 0o700 if directory else 0o600
    if (not kind(info.st_mode) or info.st_uid != os.geteuid()
            or stat.S_IMODE(info.st_mode) != mode or (not directory and info.st_nlink != 1)):
        raise ValueError("invalid supervised task state")
    return info


def check_recovery_shape(state, ledger):
    """Cheap read-only rejection, never authorization or a substitute for reopening."""
    private_info(state, directory=True)
    info = private_info(ledger)
    # A SQLite database requires at least its 100-byte database header.
    # Empty/short interrupted initializations cannot own a recoverable task.
    if info.st_size < 100:
        raise EnvironmentUnavailable("Incomplete supervised recovery state; no task started.")


def reopen_binding(ledger, identity, recovery_key, ledger_type, settings, seconds):
    private_info(ledger)
    # Read-only consistent snapshot, with a short busy timeout. A busy or
    # invalid database rejects; nothing is repaired, reserved or refunded.
    with closing(sqlite3.connect(ledger.as_uri() + "?mode=ro", uri=True, timeout=0.5)) as db:
        db.execute("BEGIN")
        if (db.execute("PRAGMA user_version").fetchone() != (2,)
                or db.execute("SELECT identity FROM task LIMIT 2").fetchall() != [(identity,)]):
            raise ValueError("supervised task identity mismatch")
        rows = db.execute("SELECT session, workspace, binding FROM task_owner LIMIT 2").fetchall()
        if len(rows) != 1:
            raise ValueError("invalid supervised task owner")
        session, workspace, raw = rows[0]
        if not isinstance(raw, str) or len(raw) > 8192:
            raise ValueError("invalid supervised task owner")
        saved = json.loads(raw)
        if (not isinstance(saved, dict) or not isinstance(saved.get("recovery_key"), str)
                or not hmac.compare_digest(saved["recovery_key"], recovery_key)):
            raise ValueError("supervised recovery authentication failed")
        if "prompt_sha256" in saved:
            raise EnvironmentUnavailable("Supervised user-instruction tasks require fresh state.")
        try:
            ledger_type.validate_persisted(db, identity, settings, seconds, recovery=True)
        except ValueError as error:
            # Only fixed messages from the shared ledger predicate.
            raise EnvironmentUnavailable("Recovery rejected: " + str(error)) from None
    return session, workspace, saved


def check_native_scope(database, session, workspace, directory):
    with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True, timeout=0.5)) as db:
        sessions = db.execute("""SELECT id, workspace_id, directory, parent_id, permission, fork_session_id,
                                         revert, time_archived, time_suspended
                                  FROM session_v2 LIMIT 2""").fetchall()
        workspaces = db.execute("SELECT id, provider, binding FROM workspace LIMIT 2").fetchall()
        if (len(sessions) != 1 or sessions[0][:-1] != (session, workspace, str(directory), *([None] * 5))
                or len(workspaces) != 1 or workspaces[0][:2] != (workspace, "supervised")
                or json.loads(workspaces[0][2]) != {"workspaceID": workspace}
                or db.execute("SELECT 1 FROM job LIMIT 1").fetchone()
                or db.execute("SELECT 1 FROM automation LIMIT 1").fetchone()):
            raise ValueError("supervised native session is outside the read profile")
        return sessions[0][-1] is not None


def policy_files(mcp=False):
    """Return every source file bound to the recovery policy digest."""
    files = [HERE / "task_run.ts", HERE / "task_identity.ts", HERE / "task_sdk.ts", HERE / "task_trace.ts", HERE / "task_read_worker.py",
             HERE / "task_owner.py", HERE / "workspace.py", HERE / "workspace_limits.py",
             HERE / "responses_tool_guard.mjs", HERE / "chatgpt_text_transport.mjs", HERE / "sse_frames.mjs",
             HERE / "task_tool_journal.ts",
             HERE / "resource_limits.py", HERE / "task_limits.py", HERE / "text_budgets.py",
             HERE / "platform_policy.py",
             HERE / "capabilities.py", HERE / "task_request_policy.mjs", HERE / "runtime_integrity.py",
             HERE.parent / "context_policy.py", HERE.parent / "pins.json", HERE.parent / "gateway" / "__main__.py",
             HERE.parent / "gateway" / "task_ledger.py", HERE.parent / "gateway" / "remote_transport.py",
             HERE.parent / "gateway" / "responses.py", HERE.parent / "gateway" / "strict_json.py",
             HERE / "task_proposal.py", HERE / "workspace_git.py"]
    files.extend(HERE / name for name in ("task_project.py", "task_project.ts", "task_project_worker.py", "task_read_coverage.ts",
                                          "task_delegation.ts", "task_skills.py", "task_skills.ts", "task_code_mode.ts"))
    if mcp:
        files.extend((HERE / "task_mcp.ts", HERE / "task_mcp_service.py"))
    return files


def recovery_policy(mcp=False):
    """Digest the policy-bound sources so modified code rejects old state."""
    digest = hashlib.sha256()
    for path in policy_files(mcp):
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def numeric_operator_limit(name, default, minimum, maximum):
    value = os.environ.get(name, str(default))
    if not re.fullmatch(r"[0-9]{1,5}", value) or not minimum <= int(value) <= maximum:
        raise EnvironmentUnavailable(f"supervisor/admission/{name}: expected {minimum}–{maximum}")
    return int(value)


def run(options, sandbox):
    target = None
    if getattr(options, "informational", False):
        if getattr(options, "prompt", None) is None:
            raise ValueError("informational queries require a prompt")
        if (options.include or options.propose_edit is not None or options.structured_proposal
                or options.responses or getattr(options, "skill", []) or options.code_mode
                or getattr(options, "delegation", "off") != "off" or options.synthetic_mcp
                or getattr(options, "recover", False) or options.remote_url is not None
                or options.approve_remote):
            raise ValueError("informational queries accept no file, tool, remote or recovery options")
        options.user_instruction = options.prompt
        with tempfile.TemporaryDirectory(prefix="cli-open-inform-") as directory:
            options.source = Path(directory) / "input.txt"
            options.source.write_bytes(b"")
            with ExitStack() as stack:
                report = run_owned(options, sandbox, stack)
        report["state"] = str(options.state.absolute())
        report["mode"] = "informational"
        print(json.dumps(report))
        return
    if getattr(options, "prompt", None) is not None:
        if options.include and options.remote_url is not None:
            raise ValueError("project snapshots require a local provider")
        if options.structured_proposal and (options.propose_edit is None or options.remote_url is not None):
            raise ValueError("structured proposals require a local edit proposal")
        module = runpy.run_path(str(HERE / "task_proposal.py"))
        options.user_instruction = (
            runpy.run_path(str(HERE / "task_project.py"))["project_instruction"](
                options.prompt, options.propose_edit is not None,
                structured=getattr(options, "structured_proposal", False),
            )
            if options.include else module["instruction"](options.prompt, options.propose_edit is not None)
        )
        if options.propose_edit is not None:
            target = module["prepare"](options.source, options.propose_edit, project_scope=bool(options.include))
    else:
        options.user_instruction = None
    with ExitStack() as stack:
        report = run_owned(options, sandbox, stack)
    if options.user_instruction is not None:
        binding = report.pop("_proposal_binding")
        read_paths = report.pop("_read_paths", None)
        originals = report.pop("_proposal_originals", None)
        if target is not None:
            review = module["review_answer"](report["answer"], target, binding, sandbox, read_paths=read_paths,
                                             originals=originals, answer_limit=report["inference_budget"]["answer_bytes"])
            report.update(review)
        report["state"] = str(options.state.absolute())
    print(json.dumps(report))


def read_manifest(files):
    """Describe the immutable snapshot in the pinned reader's line coordinates."""
    manifest = {}
    for name, data in files.items():
        text = data.decode("utf-8-sig")
        lines = text.split("\n")
        if lines[-1] == "":
            lines.pop()
        normalized = "\n".join(line.removesuffix("\r") for line in lines)
        manifest[name] = {"lines": len(lines), "sha256": hashlib.sha256(normalized.encode()).hexdigest()}
    return manifest


def prepare_runtime(options, stack):
    # Verify the actual pinned checkout, not an unrelated doctor invocation.
    pins = json.loads((HERE.parent / "pins.json").read_text(encoding="utf-8"))
    reason = runpy.run_path(str(HERE / "runtime_integrity.py"))["sdk_source_reason"](
        ROOT / ".fase1/opencode", pins)
    if reason is not None:
        raise EnvironmentUnavailable(reason)
    # One admission point, before any gateway or native process inherits limits.
    governor = RESOURCE_LIMITS["admit"](
        options.seconds, mode=options.resource_limits,
        wait_seconds=min(options.admission_wait, max(0, options.seconds - 1)))
    stack.callback(governor.close)
    backend = shutil.which("bwrap", path="/usr/bin:/bin")
    artifacts = ROOT / ".fase1"
    bun = artifacts / "tools/bun-linux-x64-baseline/bun"
    sdk = artifacts / "opencode/packages/sdk"
    if not backend:
        raise EnvironmentUnavailable("Bubblewrap missing from system PATH.")
    if not (sdk / "node_modules/effect").is_dir():
        raise EnvironmentUnavailable("Pinned SDK dependencies missing; run scripts/setup-cachyos.sh.")
    if not bun.is_file():
        raise EnvironmentUnavailable("Pinned Bun missing; run scripts/setup-cachyos.sh.")
    with bun.open("rb") as binary:
        if hashlib.file_digest(binary, "sha256").hexdigest() != BUN_SHA:
            raise EnvironmentUnavailable("Pinned Bun checksum mismatch; refusing execution.")
    return governor, backend, bun, sdk


def run_owned(options, sandbox, stack):
    begun = time.monotonic()
    if not runpy.run_path(str(HERE / "platform_policy.py"))["current"]()["supervised_candidate"]:
        raise EnvironmentUnavailable("Native Linux x86_64 required; WSL isolation is not qualified.")
    if os.geteuid() == 0:
        raise EnvironmentUnavailable("Run CLI_OPEN as an unprivileged user.")
    if not 1 <= options.seconds <= 300 or not 0 <= options.admission_wait <= 60:
        raise ValueError("invalid task deadline or admission wait")
    upstream_timeout = getattr(options, "upstream_timeout", 30)
    if not 1 <= upstream_timeout <= 300:
        raise ValueError("invalid provider inactivity timeout")
    instruction = getattr(options, "user_instruction", None)
    informational = getattr(options, "informational", False)
    responses = getattr(options, "responses", False)
    code_mode = getattr(options, "code_mode", False)
    if code_mode and not responses:
        raise EnvironmentUnavailable("Code Mode requires a fresh local Responses task.")
    code_output_bytes = numeric_operator_limit("CLI_OPEN_CODE_MODE_OUTPUT_BYTES", 4096, 512, 32768) if code_mode else None
    mcp_limit = getattr(options, "max_mcp_calls", None)
    if mcp_limit is not None and (not options.synthetic_mcp or not 1 <= mcp_limit <= 8):
        raise EnvironmentUnavailable("The MCP call limit requires a synthetic MCP profile and a value of 1–8.")
    skill_paths = getattr(options, "skill", [])
    if skill_paths and not responses:
        raise EnvironmentUnavailable("Local skills require a fresh local Responses task.")
    delegation = getattr(options, "delegation", "off")
    delegated = getattr(options, "delegate", [])
    search_tools = getattr(options, "search_tools", None)
    if search_tools is not None and (
        informational or instruction is None or not getattr(options, "include", []) or options.recover
        or options.remote_url is not None or options.approve_remote or options.synthetic_mcp
        or code_mode or delegation != "off" or getattr(options, "propose_edit", None) is not None
        or getattr(options, "structured_proposal", False)
    ):
        raise EnvironmentUnavailable("Search narrowing requires a fresh local selected-project read without batch, delegation, MCP or proposals.")
    observation_bytes = (numeric_operator_limit("CLI_OPEN_OBSERVATION_BYTES", 1024, 1, 16384)
                         if delegation != "off" else None)
    if (len(delegated) > 2 or any(not task.strip() or len(task.encode("utf-8")) > 2048 for task in delegated)
            or len({task.strip() for task in delegated}) != len(delegated)
            or delegation == "off" and delegated or delegation == "manual" and not delegated):
        raise EnvironmentUnavailable("Invalid delegation mode or child instructions.")
    if delegation != "off" and (
        instruction is None or options.remote_url is not None or options.approve_remote
        or options.recover or options.synthetic_mcp or options.resource_limits != "enforce"
        or responses or options.propose_edit is not None or options.structured_proposal
    ):
        raise EnvironmentUnavailable("Delegation requires a fresh enforced local Chat Completions read task.")
    max_tool_calls = getattr(options, "max_tool_calls", None)
    if max_tool_calls is not None and (not responses or not 1 <= max_tool_calls <= 32):
        raise ValueError("max-tool-calls requires a fresh local Responses task and a limit of 1-32")
    if max_tool_calls is None:
        max_tool_calls = 32
    if responses and (instruction is None or options.remote_url is not None or options.approve_remote
                      or options.recover or options.synthetic_mcp or options.resource_limits != "enforce"
                      or getattr(options, "structured_proposal", False)):
        raise EnvironmentUnavailable("Responses requires a fresh enforced local read task without structured proposals.")
    temperature = getattr(options, "local_temperature", None)
    seed = getattr(options, "local_seed", None)
    info_report = getattr(options, "json_info_report", None)
    sampling = {}
    if temperature is not None:
        if not 0 <= temperature <= 2:
            raise ValueError("local temperature must be between 0 and 2")
        sampling["temperature"] = temperature
    if seed is not None:
        if type(seed) is not int or not 0 <= seed <= 2147483647:
            raise ValueError("local seed must be between 0 and 2147483647")
        sampling["seed"] = seed
    if (sampling or info_report) and (instruction is None or options.recover or responses
            or options.remote_url is not None or options.synthetic_mcp or delegation != "off"):
        raise EnvironmentUnavailable("Explicit sampling and informational schema require a fresh local Chat Completions task.")
    if info_report and (not informational or info_report not in ("identity", "capabilities")):
        raise ValueError("Informational report schema requires the informational profile.")
    json_answer_after = getattr(options, "json_answer_after", None)
    if getattr(options, "json_read_report", False) and json_answer_after is None:
        raise EnvironmentUnavailable("Read report schema requires --json-answer-after.")
    if json_answer_after is not None:
        selected = getattr(options, "include", []) or ["input.txt"]
        if (json_answer_after not in selected or instruction is None or informational or responses
                or options.recover or options.remote_url is not None or options.synthetic_mcp
                or options.propose_edit is not None or options.structured_proposal or delegation != "off"):
            raise EnvironmentUnavailable("JSON answer requires an explicitly selected file in a fresh local read task.")
    if instruction is not None and (options.recover or options.synthetic_mcp or options.resource_limits != "enforce"):
        raise ValueError("user instruction requires fresh enforced read profile")
    try:
        budget = TEXT_BUDGETS["native_budget"](options, user_instruction=instruction is not None)
    except ValueError as error:
        raise EnvironmentUnavailable(str(error)) from None
    limits = tuple(budget[key] for key in ("task_requests", "task_input_bytes", "task_output_tokens"))
    remote_env = {}
    if options.remote_url is not None:
        if (not options.approve_remote or options.recover or options.synthetic_mcp
                or options.resource_limits != "enforce"):
            raise ValueError("remote profile requires explicit approval, fresh read and enforced resources")
        transport = runpy.run_path(str(HERE.parent / "gateway" / "remote_transport.py"))
        transport["destination"](options.remote_url)
        name = transport["KEY_ENV"]
        remote_env[name] = transport["credential"](os.environ.pop(name, None))
    elif options.approve_remote or not 1 <= options.port <= 65535:
        raise ValueError("invalid local destination or remote approval")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", options.identity):
        raise ValueError("invalid task identity")

    state = options.state.absolute()
    ledger_module = runpy.run_path(str(HERE.parent / "gateway" / "task_ledger.py"))
    ledger_module["validate_ancestors"](state.parent)
    if any(
        state.is_relative_to(Path(directory).resolve())
        for directory in ("/usr/bin", "/usr/lib", "/usr/lib64", "/lib", "/lib64", "/proc", "/dev")
    ):
        raise ValueError("trusted state must be outside the sandbox mounts")
    token = os.environ.get("CLI_OPEN_TASK_RECOVERY_TOKEN")
    if (token is not None and not re.fullmatch(r"[A-Za-z0-9_-]{32,128}", token)
            or options.recover and token is None):
        raise ValueError("invalid supervised recovery credential")
    recovery_key = hashlib.sha256(token.encode("ascii")).hexdigest() if token else None
    native_db, workspace_dir, ledger = (state / name for name in ("native.sqlite", "workspace", "task.sqlite"))
    loop_limit = getattr(options, "loop_limit", 3)
    loop_rescue = not getattr(options, "no_loop_rescue", False)
    if type(loop_limit) is not int or not 2 <= loop_limit <= 8:
        raise ValueError("invalid loop limit")
    # A missing/empty recovery state cannot authorize any work. Reject before
    # Git checkout verification, binary hashing and resource admission.
    if options.recover:
        check_recovery_shape(state, ledger)
    if options.recover:
        session, workspace, saved = reopen_binding(
            ledger, options.identity, recovery_key, ledger_module["Ledger"],
            (*limits, options.model, options.port), options.seconds)
    else:
        if os.path.lexists(state):
            raise ValueError("supervised task state already exists")
        governor, backend, bun, sdk = prepare_runtime(options, stack)
    source = options.source.absolute()
    if options.recover and saved.get("source") != str(source):
        raise ValueError("supervised source is outside the original authorization")
    includes = getattr(options, "include", [])
    project = None
    if includes:
        if not Path("/usr/bin/rg").is_file():
            raise EnvironmentUnavailable("Project search requires /usr/bin/rg.")
        project = runpy.run_path(str(HERE / "task_project.py"))
        source, source_dir, files, digest, versions = project["capture"](source, includes)
        data, version = b"", []
    else:
        if source.resolve(strict=True) != source:
            raise ValueError("authorized input must have a canonical path")
        read = runpy.run_path(str(HERE / "workspace.py"))
        if read["sensitive_path"](source.as_posix()):
            raise ValueError("sensitive source is outside the read profile")
        directory = os.open(source.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            source_dir = os.fstat(directory)
            snapshot = read["snapshot"](directory, source.name)
        finally:
            os.close(directory)
        if snapshot is None:
            raise ValueError("authorized input missing")
        version, content = snapshot
        data = content.encode()
        digest = hashlib.sha256(data).hexdigest()
    source_bytes = sum(map(len, files.values())) if project else len(data)
    skills = runpy.run_path(str(HERE / "task_skills.py"))["capture"](skill_paths) if skill_paths else []
    capability_profile = CAPABILITIES["profile_name"](
        informational=informational, responses=responses, project=bool(project), skills=skills,
        code_mode=code_mode, mcp=options.synthetic_mcp)
    allowed_tools = CAPABILITIES["authorized_tools"](
        informational=informational, project=bool(project), responses=responses, skills=skills,
        code_mode=code_mode, mcp=options.synthetic_mcp)
    allowed_tools = CAPABILITIES["restrict_project_search"](allowed_tools, search_tools)
    identity_block = CAPABILITIES["identity"](
        model=options.model, provider="supervised", engine=f"OpenCode SDK {PIN_REVISION[:7]}",
        system=platform.system(), machine=platform.machine(), profile=capability_profile,
        scope=("no file authority (informational)" if informational
               else "selected project snapshot" if project else "only input.txt"),
        tools=allowed_tools,
        budgets=(f"{budget['context_tokens']} context, {budget['generation_tokens']} output, "
                 f"{budget['task_requests']} requests, {budget['task_input_bytes']} request bytes"),
        isolation=(f"read worker in Bubblewrap; host governor {options.resource_limits}"),
    )
    if (getattr(options, "propose_edit", None) is not None and source_bytes > 4096
            and (not project or options.structured_proposal)):
        raise ValueError("replacement proposals are limited to 4096 selected input bytes")
    if not options.recover:
        state.mkdir(mode=0o700)
        descriptor = os.open(native_db, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        os.close(descriptor)
        workspace_dir.mkdir(mode=0o700)
        session, workspace = ("ses_" + secrets.token_hex(16), "wrk_" + secrets.token_hex(16))
    native_info = private_info(native_db)
    native_fd = os.open(native_db, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    stack.callback(os.close, native_fd)
    if not os.path.samestat(native_info, os.fstat(native_fd)):
        raise ValueError("supervised native database identity changed")
    fcntl.flock(native_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    info = private_info(workspace_dir, directory=True)
    mcp = options.synthetic_mcp
    policy = recovery_policy(bool(mcp))
    binding = dict(source=str(source), source_directory=[source_dir.st_dev, source_dir.st_ino],
                   source_version=version, source_digest=digest,
                   workspace_directory=[str(workspace_dir), info.st_dev, info.st_ino],
                   native_database=[str(native_db), native_info.st_dev, native_info.st_ino],
                   policy=policy, scope="project:read" if project else "read:input.txt", recovery_key=recovery_key,
                   resource_mode=options.resource_limits, inference_budget=budget,
                   loop_guard=[loop_limit, loop_rescue])
    if search_tools is not None:
        binding["allowed_tools"] = allowed_tools
    if options.remote_url is not None:
        binding["remote_url"] = options.remote_url
    if instruction is not None:
        binding["prompt_sha256"] = hashlib.sha256(instruction.encode("utf-8")).hexdigest()
    if skills:
        binding["skills_sha256"] = hashlib.sha256(json.dumps(skills, sort_keys=True).encode()).hexdigest()
    if code_mode:
        binding["read_batch"] = True
        binding["read_batch_output_bytes"] = code_output_bytes
    if delegation != "off":
        binding["delegation"] = {
            "mode": delegation,
            "instructions_sha256": hashlib.sha256(json.dumps(delegated).encode()).hexdigest(),
            "observation_bytes": observation_bytes,
        }
    if mcp:
        if mcp_limit is not None:
            binding["max_mcp_calls"] = mcp_limit
        if options.recover and saved.get("scope") != f"synthetic-mcp:{mcp}":
            raise ValueError("synthetic MCP permission changed")
        effects = state / "effects"
        receipts = effects / "effects.sqlite"
        if not options.recover:
            effects.mkdir(mode=0o700)
            fd = os.open(receipts, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            os.close(fd)
            with closing(sqlite3.connect(receipts)) as db, db:
                db.execute("""CREATE TABLE effect (
                    id TEXT PRIMARY KEY, nonce TEXT NOT NULL,
                    committed INTEGER NOT NULL CHECK(committed IN (0, 1))
                )""")
        effect_info = private_info(effects, directory=True)
        receipt_info = private_info(receipts)
        binding.update(scope=f"synthetic-mcp:{mcp}",
                       receipts=[effect_info.st_dev, effect_info.st_ino, receipt_info.st_dev, receipt_info.st_ino])
    resume = False
    if options.recover:
        # JSON arrays are persisted for the source stat tuple.
        binding["source_version"] = list(binding["source_version"])
        if saved != binding:
            raise ValueError("supervised task binding or policy changed")
        resume = check_native_scope(native_db, session, workspace, workspace_dir)
        if mcp and resume:
            receipt_fd = os.open(receipts, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            stack.callback(os.close, receipt_fd)
            if not os.path.samestat(receipt_info, os.fstat(receipt_fd)):
                raise ValueError("synthetic receipt store identity changed")
            fcntl.flock(receipt_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    if options.recover:
        # All rejection-only checks and native identity/scope checks are now
        # complete under the native owner lock. A valid recovery still must
        # verify the SDK and enter resource admission before any execution.
        governor, backend, bun, sdk = prepare_runtime(options, stack)
    bearer = secrets.token_urlsafe(32)
    stage = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="cli-open-task-", dir="/tmp")))
    if project:
        worker = project["stage_project"](stage, files, sandbox, backend, state)
    else:
        staged = stage / "input.txt"
        staged.write_bytes(data)
        worker = sandbox(backend, [(staged, "/input.txt"), (HERE / "task_read_worker.py", "/worker.py"),
                                   (HERE / "workspace_limits.py", "/workspace_limits.py")],
                         [sys.executable, "-I", "-B", "/worker.py", str(state),
                          os.readlink("/proc/self/ns/net"), os.readlink("/proc/self/ns/pid")])
    (stage / "node_modules/@opencode").mkdir(parents=True)
    for name, target in {"@opencode/sdk": sdk, "@opencode/core": sdk.parent / "core",
                         "@opencode/ai": sdk.parent / "ai",
                         "effect": sdk / "node_modules/effect"}.items():
        (stage / "node_modules" / name).symlink_to(target)
    modules = ("task_trace.ts", "task_sdk.ts", "task_run.ts", "task_identity.ts", "task_project.ts", "task_request_policy.mjs", "sse_frames.mjs")
    if responses:
        modules += ("responses_tool_guard.mjs", "chatgpt_text_transport.mjs", "task_tool_journal.ts")
    if project or getattr(options, "structured_proposal", False) or json_answer_after is not None:
        modules += ("task_read_coverage.ts",)
    if delegation != "off":
        modules += ("task_delegation.ts",)
    if skills:
        modules += ("task_skills.ts",)
    if code_mode:
        modules += ("task_code_mode.ts",)
    for module in modules:
        shutil.copyfile(HERE / module, stage / module)
    if mcp:
        shutil.copyfile(HERE / "task_mcp.ts", stage / "task_mcp.ts")
    if mcp or project:
        (stage / "node_modules/@effect").mkdir()
        (stage / "node_modules/@effect/platform-node").symlink_to(
            sdk.parent / "core/node_modules/@effect/platform-node")
    profile = {"HOME": str(state), "PATH": "/usr/bin:/bin"}
    governor.poll(force=True)
    if time.monotonic() >= begun + options.seconds:
        raise NativeTaskDeadline("task admission expired before gateway startup")
    gateway = stack.enter_context(managed(
        [sys.executable, "-I", "-B", str(HERE.parent / "gateway"), "--listen", "0",
         *(["--remote-url", options.remote_url] if options.remote_url is not None else ["--port", str(options.port)]),
         *(["--responses"] if responses else []),
         "--model", options.model, "--task-id", options.identity,
         "--task-state", str(ledger), "--task-owner", session, workspace,
         *([] if options.recover else ["--create-task"]), "--task-budget", *map(str, limits), "--task-seconds", str(options.seconds)],
        env={**profile, **remote_env, "CLI_OPEN_GATEWAY_TASK_TOKEN": bearer,
             **{name: str(budget[key]) for key, name in TEXT_BUDGETS["GATEWAY_ENV"].items()},
             "CLI_OPEN_GATEWAY_TIMEOUT_SECONDS": str(min(upstream_timeout, options.seconds)),
             "CLI_OPEN_GATEWAY_TASK_BINDING": json.dumps(binding, ensure_ascii=True)}, stdout=subprocess.PIPE,
    ))
    startup_deadline = min(begun + options.seconds, time.monotonic() + 10)
    while not select.select([gateway.stdout], [], [], 0.1)[0]:
        governor.poll()
        if gateway.poll() is not None or time.monotonic() >= startup_deadline:
            raise ValueError("gateway startup timed out")
    governor.poll(force=True)
    ready = re.fullmatch(rb"LISTEN ([0-9]+)\n", gateway.stdout.readline(64))
    if ready is None:
        raise ValueError("gateway admission failed")
    with closing(sqlite3.connect(ledger.absolute().as_uri() + "?mode=ro", uri=True)) as db:
        expires, = db.execute("SELECT expires FROM task").fetchone()
    settings = dict(session=session, workspace=workspace, directory=str(workspace_dir),
                    database=str(native_db), worker=worker, size=len(data),
                    port=int(ready[1]), model=options.model, bearer=bearer, recover=options.recover, resume=resume,
                    startupTrace=options.startup_trace, remoteRead=options.remote_url is not None,
                    responses=responses, informational=informational, budget=budget,
                    capabilities={"profile": capability_profile, "allowedTools": allowed_tools,
                                  "identity": identity_block, "singleFile": not project,
                                  "informational": informational,
                                  "loopGuard": (None if responses or options.synthetic_mcp
                                                else {"limit": loop_limit, "rescue": loop_rescue})})
    if sampling:
        settings["sampling"] = sampling
    if info_report:
        settings["infoReport"] = info_report
    if responses:
        settings["toolJournal"] = {"path": str(ledger), "maxCalls": max_tool_calls}
    if delegation != "off":
        settings["delegation"] = {"mode": delegation, "tasks": delegated, "observationBytes": observation_bytes}
    if skills:
        settings["skills"] = skills
    if code_mode:
        settings["codeMode"] = True
        settings["codeModeOutputBytes"] = code_output_bytes
    if instruction is not None:
        settings["userInstruction"] = instruction
        settings["structuredProposal"] = options.structured_proposal
    if project:
        settings["projectFiles"] = {name: len(content) for name, content in files.items()}
    if project or getattr(options, "structured_proposal", False) or json_answer_after is not None:
        settings["readManifest"] = read_manifest(files if project else {"input.txt": data})
    if json_answer_after is not None:
        settings["jsonAnswerAfter"] = json_answer_after
        settings["jsonReadReport"] = getattr(options, "json_read_report", False)
    if mcp:
        command = sandbox(backend, [(HERE / "task_mcp_service.py", "/service.py")],
                          [sys.executable, "-I", "-B", "/service.py", str(state),
                           os.readlink("/proc/self/ns/net"), os.readlink("/proc/self/ns/pid")],
                          writable_workspace=effects)
        settings["mcp"] = dict(permission=mcp, identity=options.identity, ledger=str(ledger),
                               receipts=str(receipts), command=command, maxCalls=mcp_limit or 8)
    output = stack.enter_context(tempfile.TemporaryFile())
    host = stack.enter_context(managed(
        [str(bun), "--no-install", str(stage / "task_run.ts")], env=profile,
        stdin=subprocess.PIPE, stdout=output, cwd=workspace_dir, graceful=True,
    ))
    remaining = min(begun + options.seconds - time.monotonic(), expires - time.time())
    if remaining <= 0:
        raise NativeTaskDeadline("task admission expired")
    payload = json.dumps(settings).encode()
    host.stdin.write(payload)
    host.stdin.close()
    deadline = time.monotonic() + remaining
    while host.poll() is None:
        governor.poll()
        if gateway.poll() is not None:
            raise ValueError("task gateway ended before completion")
        if time.monotonic() >= deadline:
            raise NativeTaskDeadline("task deadline expired")
        time.sleep(0.025)
    if host.returncode != 0:
        output.seek(0)
        if output.read(128).strip() == b'{"native_failure":"output_length"}':
            raise NativeOutputTruncated("Model output truncated (output token limit); no answer or proposal accepted. No automatic retry.")
        raise ValueError("native task failed")
    if time.monotonic() >= deadline:
        raise NativeTaskDeadline("task deadline expired")
    if gateway.poll() is not None:
        raise ValueError("native task failed")
    governor.poll(force=True)
    output.seek(0)
    # A complete native text page can expand up to sixfold in JSON.
    report_limit = TEXT_BUDGETS["NATIVE_REPORT"]
    raw = output.read(report_limit + 1)
    if len(raw) > report_limit:
        raise EnvironmentUnavailable(f"supervisor/native-result/report_bytes: exceeds {report_limit}")
    report = json.loads(raw)
    if options.remote_url is not None or instruction is not None:
        with closing(sqlite3.connect(ledger.as_uri() + "?mode=ro", uri=True)) as db:
            operations = db.execute("SELECT status, input_bytes, output_limit, prompt_tokens, completion_tokens FROM operation ORDER BY id").fetchall()
            closed, = db.execute("SELECT closed FROM task").fetchone()
        if closed or not operations or any(row[0] != "complete" for row in operations):
            raise ValueError("task contains incomplete provider operations")
        if instruction is not None:
            report["_proposal_binding"] = (
                versions if project else {"source_digest": binding["source_digest"], "source_version": binding["source_version"]}
            )
            if project and options.propose_edit is not None:
                report["_proposal_originals"] = files
        if responses:
            # The native host journal records verified function admission and
            # result observation; the independent gateway records dispatch.
            # Neither journal by itself proves a successful tool effect.
            with closing(sqlite3.connect(ledger.as_uri() + "?mode=ro", uri=True)) as db:
                rounds = db.execute("SELECT id, status, terminal FROM native_tool_round ORDER BY id").fetchall()
                calls = db.execute("SELECT count(*), count(result_hash), coalesce(sum(slots), 0) FROM native_tool_call").fetchone()
                policy = db.execute("SELECT max_calls FROM native_tool_policy").fetchall()
            if (policy != [(max_tool_calls,)] or len(rounds) != len(operations)
                    or rounds != [(index, "complete", int(index == len(operations)))
                                  for index in range(1, len(operations) + 1)]
                    or not 0 <= calls[0] == calls[1] <= calls[2] <= max_tool_calls):
                raise ValueError("native tool journal and provider ledger disagree")
            report["local_responses"] = {
                "tool_call_limit": max_tool_calls,
                "admitted_tool_calls": calls[0],
                "reserved_tool_slots": calls[2],
                "observed_tool_results": calls[1],
                "model": options.model, "requests": len(operations),
                "reserved_input_bytes": sum(row[1] for row in operations),
                "reserved_output_tokens": sum(row[2] for row in operations),
                "reported_prompt_tokens": sum(row[3] for row in operations) if all(row[3] is not None for row in operations) else None,
                "reported_completion_tokens": sum(row[4] for row in operations) if all(row[4] is not None for row in operations) else None,
                "account_backed": False, "billing_verified": False,
            }
        if options.remote_url is not None:
            report["remote"] = {
                "endpoint": options.remote_url, "model": options.model, "requests": len(operations),
                "reserved_input_bytes": sum(row[1] for row in operations),
                "reserved_output_tokens": sum(row[2] for row in operations),
                "reported_prompt_tokens": sum(row[3] for row in operations) if all(row[3] is not None for row in operations) else None,
                "reported_completion_tokens": sum(row[4] for row in operations) if all(row[4] is not None for row in operations) else None,
                "billing_verified": False,
            }
    # The stack releases the slot only after managed children are reaped.
    return dict(task=options.identity, session=session, workspace=workspace, expires=expires,
                resource_limits=governor.summary(), inference_budget=budget, **report)
