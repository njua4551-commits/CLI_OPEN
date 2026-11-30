"""Bounded proposal/test/correction loop over the existing ChatGPT text bridge.

No arbitrary model-selected commands, live repository writes, skill installation,
credential handling, automatic publication, or retry after uncertain inference.
Only a definite nonzero exit from the operator's validation command can lead
to a new explicitly authorized inference request.
"""
import hashlib
import json
import os
from functools import partial
from pathlib import Path
import re
import runpy
import sys
import tempfile
import time
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
BUDGETS = runpy.run_path(str(HERE / "text_budgets.py"))


class DevelopmentDiagnostic(ValueError):
    """Fixed, non-sensitive diagnostics for the public development command."""


def feedback_for(report, validation):
    policy = runpy.run_path(str(HERE.parent / "context_policy.py"))
    output = validation["output"]
    proposal = report["proposal"]

    def encode(value):
        return json.dumps(value, ensure_ascii=True, separators=(",", ":"))

    # Check the original disclosure, not just its shortened representation.
    if (not isinstance(output, str) or policy["looks_secret"](output)
            or policy["looks_secret"](encode(proposal))):
        raise ValueError("test feedback may contain credentials")

    tail = output[-1200:]

    def fit(previous, omitted=False):
        data = {"previous_proposal": previous, "exit_code": validation["exit_code"], "output": ""}
        if omitted:
            data["proposal_text_omitted"] = True
        if len(encode(data).encode("ascii")) > BUDGETS["FEEDBACK_BYTES"]:
            return None, 0
        # ASCII JSON escaping can expand Unicode, quotes and backslashes.
        low, high = 0, len(tail)
        while low < high:
            size = (low + high + 1) // 2
            data["output"] = tail[-size:] if size else ""
            if len(encode(data).encode("ascii")) <= BUDGETS["FEEDBACK_BYTES"]:
                low = size
            else:
                high = size - 1
        data["output"] = tail[-low:] if low else ""
        return encode(data), low

    value, useful = fit(proposal)
    if value is None or useful < min(300, len(tail)):
        summary = {"edits": [{"operation": edit["operation"], "path": edit["path"]}
                             for edit in proposal["edits"]]}
        value, _ = fit(summary, omitted=True)
    if value is None or policy["looks_secret"](value):
        raise ValueError("feedback exceeds its disclosure budget")
    return value


def stage_result(raw, returncode):
    if len(raw) > BUDGETS["STAGE_REPORT"]:
        raise ValueError("development stage result exceeds limit")
    if returncode:
        try:
            result = json.loads(raw)
        except (ValueError, UnicodeError, RecursionError):
            result = None
        chat = runpy.run_path(str(HERE / "chatgpt_text.py"))
        if (isinstance(result, dict) and set(result) == {"error"}
                and isinstance(result["error"], str) and result["error"] in chat["NATIVE_DIAGNOSTICS"]):
            raise DevelopmentDiagnostic(result["error"])
        raise ValueError("development stage failed; no automatic retry")
    result = json.loads(raw)
    if not isinstance(result, dict) or "error" in result:
        raise ValueError("invalid development stage result")
    return result


def stage(operation, settings, seconds):
    """Use a fresh child for each resource-admitted stage.

    The existing governor sets inherited hard rlimits. Reapplying it inside
    the development coordinator could permanently narrow later stages.
    """
    if not 1 <= seconds <= 300:
        raise ValueError("invalid stage deadline")
    owner = runpy.run_path(str(HERE / "task_owner.py"))
    limit = BUDGETS["STAGE_REPORT"]
    payload = json.dumps(settings, ensure_ascii=False).encode("utf-8")
    if len(payload) > BUDGETS["STAGE_INPUT"]:
        raise ValueError("development stage input exceeds its limit")
    with tempfile.TemporaryFile() as settings_file, tempfile.TemporaryFile() as output:
        settings_file.write(payload)
        settings_file.seek(0)
        with owner["managed"](
            [sys.executable, "-I", "-B", str(HERE / "development_stage.py"), operation],
            env=os.environ.copy(), stdin=settings_file, stdout=output,
        ) as child:
            deadline = time.monotonic() + seconds + 2
            while child.poll() is None:
                if os.fstat(output.fileno()).st_size > limit:
                    raise ValueError("development stage result exceeds its limit")
                if time.monotonic() >= deadline:
                    raise TimeoutError("development stage deadline exceeded")
                time.sleep(0.025)
            output.seek(0)
            return stage_result(output.read(limit + 1), child.returncode)


def infer_stage(options, prompt):
    return stage("infer", {"profile": str(options.profile), "model": options.model,
                          "seconds": options.seconds, "prompt": prompt, "budgets": options.budgets}, options.seconds)


def validation_stage(root, proposal, digest, command, seconds, sandbox):
    return stage("validate", {"root": str(root), "proposal": proposal, "approval": digest,
                              "argv": command, "seconds": seconds}, seconds)


def capture_new(root, names, workspace):
    """Reserve absent paths whose existing parent chain is within the repo."""
    if len(set(names)) != len(names):
        raise ValueError("duplicate new-file path")
    policy = workspace["WORKER_POLICY"]["canonical_relative"]
    if any(not policy(name) or not workspace["NAME"].fullmatch(name)
           or workspace["sensitive_path"](str(root / name)) for name in names):
        raise ValueError("invalid new-file path")
    directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for name in names:
            try:
                existing = workspace["snapshot"](directory, name)
            except FileNotFoundError:
                raise DevelopmentDiagnostic("The parent directory must exist.") from None
            if existing is not None:
                raise ValueError("new-file path already exists")
    finally:
        os.close(directory)
    return {name: [None, None] for name in names}


def develop(options, sandbox, *, infer=None, review=None, validate=None):
    if not options.approve_chatgpt or not options.accept_plan_output:
        raise ValueError("explicit ChatGPT disclosure and plan approval required")
    if not 1 <= options.attempts <= 3 or not 60 <= options.seconds <= 600:
        raise ValueError("invalid development budget")
    if options.attempts > 1 and not options.approve_test_feedback:
        raise ValueError("additional attempts require approval to disclose bounded test output")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", options.model):
        raise ValueError("use an exact native model slug")
    command = options.argv[1:] if options.argv[:1] == ["--"] else options.argv
    validation = runpy.run_path(str(HERE / "workspace_validation.py"))
    validation["validate_command"](command, options.test_seconds)
    if options.test_seconds < 15:
        raise ValueError("candidate validation needs at least 15 seconds")
    root = options.source.absolute()
    if options.profile.absolute().is_relative_to(root):
        raise ValueError("credential profile must remain outside the target repository")
    chat = runpy.run_path(str(HERE / "chatgpt_text.py"))
    proposal = runpy.run_path(str(HERE / "task_proposal.py"))
    project = runpy.run_path(str(HERE / "task_project.py"))
    git = runpy.run_path(str(HERE / "workspace_git.py"))
    workspace = runpy.run_path(str(HERE / "workspace.py"))
    infer = infer_stage if infer is None else infer
    budget = BUDGETS["selected"](options)
    if review is None:
        review = partial(proposal["review_answer"], answer_limit=budget["answer_bytes"])
    validate = validation_stage if validate is None else validate
    deadline = time.monotonic() + options.seconds
    target = proposal["prepare"](root, root, project_scope=True)
    create = getattr(options, "create", [])
    if len(options.include) + len(create) > 8 or set(create) & set(options.include):
        raise ValueError("select at most eight distinct existing and new paths")
    _, _, files, _, binding = project["capture"](root, options.include, byte_limit=budget["source_bytes"])
    binding.update(capture_new(root, create, workspace))
    manifest = hashlib.sha256(json.dumps(binding, sort_keys=True).encode("ascii")).hexdigest()
    sources = [{"path": name, "before_version": version, "before_sha256": digest}
               for name, (version, digest) in binding.items()]
    # Fail on dirty/untracked selected files before consuming model quota.
    base_checks = [{**item, "operation": "create" if item["path"] in create else "replace"} for item in sources]
    git["check_base"](root, target[2], base_checks)
    # Reject incompatible Git trees before paying for any inference.
    try:
        validation["snapshot_entries"](root, target[2], git,
                                       min(deadline, time.monotonic() + options.test_seconds))
    except ValueError:
        raise DevelopmentDiagnostic(
            "Validation requires a bounded Git tree containing only regular tracked files."
        ) from None

    def verify():
        if git["base_commit"](root) != target[2]:
            raise ValueError("development Git base changed")
        workspace["verify_sources"](root, sources)
        git["check_base"](root, target[2], base_checks)
    attempts = []
    seen = set()
    feedback = None
    last = None
    stop_reason = "attempt_budget"
    for attempt in range(1, options.attempts + 1):
        verify()
        prompt = chat["prompt_for"](options.prompt, files, feedback=feedback, create_paths=create, budget=budget)
        # Reserve time for isolated review and validation. All model requests
        # remain single-shot, using the existing native OAuth owner.
        remaining = int(deadline - time.monotonic())
        if remaining <= options.test_seconds + 40:
            raise TimeoutError("development budget expired before inference")
        operation = SimpleNamespace(command="chatgpt-propose", profile=options.profile,
                                    model=options.model, budgets=budget, seconds=min(300, remaining - options.test_seconds - 40))
        result = infer(operation, prompt)
        if result.get("requests") != 1 or not isinstance(result.get("answer"), str):
            raise ValueError("inference did not complete; no automatic retry")
        verify()
        receipt = {"attempt": attempt, "requests": 1, "usage": result.get("usage")}
        if result.get("transport") is not None:
            receipt["transport"] = result["transport"]
        try:
            report = review(result["answer"], target, binding, sandbox, read_paths=list(files),
                            **({"create_paths": create} if create else {}))
        except proposal["InvalidProposal"]:
            if last is None:
                raise
            attempts.append({**receipt, "approval": None, "tree": None, "exit_code": None})
            stop_reason = "invalid_correction"
            break
        identity = hashlib.sha256(json.dumps(
            sorted(report["proposal"]["edits"], key=lambda edit: edit["path"]),
            sort_keys=True).encode("ascii")).hexdigest()
        receipt["approval"] = report["approval"]
        if identity in seen:
            attempts.append({**receipt, "tree": None, "exit_code": None})
            stop_reason = "repeated_proposal"
            break
        seen.add(identity)
        remaining = int(deadline - time.monotonic())
        if remaining < 1:
            raise TimeoutError("development budget expired before tests")
        tested = validate(root, report["proposal"], report["approval"], command,
                          min(options.test_seconds, remaining), sandbox)
        verify()
        if time.monotonic() >= deadline:
            raise TimeoutError("development deadline exceeded")
        if type(tested.get("exit_code")) is not int:
            raise ValueError("validation outcome uncertain; no automatic retry")
        attempts.append({**receipt, "tree": tested["tree"],
                         "exit_code": tested["exit_code"]})
        last = {**report, "validation": tested}
        if tested["exit_code"] == 0:
            stop_reason = "tests_passed"
            break
        # A killed process, missing executable or sandbox setup failure must
        # not drive a correction. The worker's setup failure has its own code.
        if tested["exit_code"] < 1 or tested["exit_code"] >= 125:
            stop_reason = "validation_interrupted"
            break
        if attempt < options.attempts:
            feedback = feedback_for(report, tested)
    return {**last, "mode": "tested-proposal" if last["validation"]["exit_code"] == 0 else "failed-proposal",
            "attempts": attempts, "requests": len(attempts), "stop_reason": stop_reason,
            "snapshot_digest": manifest,
            "published": False, "native_tools": False, "strict_output_token_cap": False}
