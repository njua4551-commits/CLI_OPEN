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
import subprocess
import tempfile
import time
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
BUDGETS = runpy.run_path(str(HERE / "text_budgets.py"))


class DevelopmentDiagnostic(ValueError):
    """Fixed, non-sensitive diagnostics for the public development command."""

    def __init__(self, message, *, dispatches=None, phase=None):
        super().__init__(message)
        self.dispatches = dispatches if type(dispatches) is int and dispatches in (0, 1) else None
        self.phase = phase


def feedback_for(report, validation, *, limit=BUDGETS["FEEDBACK_BYTES"], attempts=()):
    policy = runpy.run_path(str(HERE.parent / "context_policy.py"))
    output = validation["output"]
    proposal = report["proposal"]

    def encode(value):
        return json.dumps(value, ensure_ascii=True, separators=(",", ":"))

    # Check the original disclosure, not just its shortened representation.
    if (not isinstance(output, str) or policy["looks_secret"](output)
            or policy["looks_secret"](encode(proposal))):
        raise ValueError("test feedback may contain credentials")

    tail = output[-max(1200, limit // 3):]

    def fit(previous, omitted=False):
        data = {"previous_proposal": previous, "exit_code": validation["exit_code"], "output": ""}
        if attempts:
            data["attempts"] = [{"attempt": item["attempt"], "exit_code": item["exit_code"]}
                                for item in attempts]
        if omitted:
            data["proposal_text_omitted"] = True
        if len(encode(data)) > limit:
            return None, 0
        # ASCII JSON escaping can expand Unicode, quotes and backslashes.
        low, high = 0, len(tail)
        while low < high:
            size = (low + high + 1) // 2
            data["output"] = tail[-size:] if size else ""
            if len(encode(data)) <= limit:
                low = size
            else:
                high = size - 1
        data["output"] = tail[-low:] if low else ""
        return encode(data), low

    value, useful = fit(proposal)
    if value is None or useful < min(300, len(tail)):
        changes = {change["path"]: change.get("diff", "") for change in report.get("changes", ())}
        summary = {"edits": [{"operation": edit["operation"], "path": edit["path"]}
                             for edit in proposal["edits"]]}
        value, _ = fit(summary, omitted=True)
        if value is not None:
            per_file = (limit - len(value)) // max(1, len(summary["edits"]))
            # A full log tail can fill the envelope. Reserve part of the output
            # allocation for literal context even in that case.
            per_file = max(per_file, limit // (3 * max(1, len(summary["edits"]))))
            for item, edit in zip(summary["edits"], proposal["edits"]):
                context = changes.get(edit["path"]) or edit["text"]
                field = "diff_excerpt" if changes.get(edit["path"]) else "candidate_excerpt"
                if field == "diff_excerpt":
                    # A replacement hunk can start with thousands of removed
                    # lines. Include both sides of the change in the excerpt.
                    lines = context.splitlines(keepends=True)
                    added = "".join(line for line in lines if line.startswith("+") and not line.startswith("+++ "))
                    context = added[:per_file // 2] + "\n" + context
                low, high = 0, min(len(context), per_file)
                while low < high:
                    size = (low + high + 1) // 2
                    excerpt = context[:size] if size else ""
                    if len(encode({field: excerpt})) <= per_file:
                        low = size
                    else:
                        high = size - 1
                if low:
                    item[field] = context[:low]
            contextual, useful = fit(summary, omitted=True)
            if contextual is not None and useful >= min(300, len(tail)):
                value = contextual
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
        if result == {"local_error": "deadline"}:
            raise DevelopmentDiagnostic("Supervised task deadline expired; reservation retained.", phase="local-deadline")
        if result == {"local_error": "output_length"}:
            raise DevelopmentDiagnostic("Model output truncated (output token limit); no answer or proposal accepted.",
                                        phase="local-inference")
        chat = runpy.run_path(str(HERE / "chatgpt_text.py"))
        if (isinstance(result, dict) and set(result) in ({"error"}, {"error", "dispatches"})
                and isinstance(result["error"], str) and result["error"] in chat["NATIVE_DIAGNOSTICS"]):
            raise DevelopmentDiagnostic(result["error"], dispatches=result.get("dispatches"), phase="inference")
        if (isinstance(result, dict) and set(result) == {"validation_error", "timeout"}
                and type(result["timeout"]) is bool and isinstance(result["validation_error"], str)):
            validation = runpy.run_path(str(HERE / "workspace_validation.py"))
            error_type = "WorkspaceValidationDeadline" if result["timeout"] else "WorkspaceValidationBudget"
            error = validation[error_type](result["validation_error"])
            if validation["validation_diagnostic"](error):
                raise error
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
    if not 1 <= seconds <= 600:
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


def checkpoint(directory, candidate):
    if directory is None:
        return
    payload = json.dumps(candidate, ensure_ascii=True).encode("ascii")
    if len(payload) > BUDGETS["STAGE_REPORT"]:
        raise ValueError("development candidate checkpoint exceeds its byte budget")
    with tempfile.NamedTemporaryFile(dir=directory, prefix=".candidate-", delete=False) as output:
        staging = Path(output.name)
        try:
            output.write(payload)
            output.flush()
            os.fsync(output.fileno())
            os.replace(staging, directory / "candidate.json")
        finally:
            staging.unlink(missing_ok=True)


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
    feedback_limit = getattr(options, "feedback_bytes", BUDGETS["FEEDBACK_BYTES"])
    if not 512 <= feedback_limit <= BUDGETS["MAX_FEEDBACK_BYTES"]:
        raise ValueError("Development feedback budget must be between 512 and 131072 bytes")
    native_review = review is None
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
    except (OSError, ValueError) as error:
        detail = validation["validation_diagnostic"](error)
        if detail:
            raise DevelopmentDiagnostic(detail) from None
        if not isinstance(error, ValueError):
            raise
        raise DevelopmentDiagnostic(
            "Validation requires a bounded Git tree containing only regular tracked files."
        ) from None

    def verify():
        if git["base_commit"](root) != target[2]:
            raise ValueError("development Git base changed")
        workspace["verify_sources"](root, sources)
        git["check_base"](root, target[2], base_checks)
    directory = getattr(options, "candidate_state", None)
    if directory is not None:
        directory = directory.absolute()
        if (directory.parent.resolve(strict=True) != directory.parent or directory.is_relative_to(root)
                or directory.is_relative_to(options.profile.absolute())):
            raise ValueError("candidate state must be outside the project and credential profile")
        directory.mkdir(mode=0o700)
    attempts = []
    seen = set()
    feedback = None
    last = None
    stop_reason = "attempt_budget"
    for attempt in range(1, options.attempts + 1):
        verify()
        try:
            prompt = chat["prompt_for"](options.prompt, files, feedback=feedback, create_paths=create,
                                       budget=budget, feedback_limit=feedback_limit)
        except ValueError:
            if last is None:
                raise
            stop_reason = "correction_request_budget"
            break
        # Reserve time for isolated review and validation. All model requests
        # remain single-shot, using the existing native OAuth owner.
        remaining = int(deadline - time.monotonic())
        if remaining <= options.test_seconds + 40:
            if last is not None:
                stop_reason = "development_deadline"
                break
            raise TimeoutError("development budget expired before inference")
        operation = SimpleNamespace(command="chatgpt-propose", profile=options.profile,
                                    model=options.model, budgets=budget, seconds=min(300, remaining - options.test_seconds - 40))
        try:
            result = infer(operation, prompt)
            if result.get("requests") != 1 or not isinstance(result.get("answer"), str):
                raise ValueError("inference did not complete; no automatic retry")
        except (ValueError, OSError, subprocess.SubprocessError, KeyboardInterrupt) as error:
            if last is None:
                raise
            receipt = {"attempt": attempt, "requests": None, "exit_code": None}
            if isinstance(error, DevelopmentDiagnostic) and error.phase == "inference":
                receipt.update(requests=error.dispatches, diagnostic=str(error))
            attempts.append(receipt)
            stop_reason = ("correction_cancelled" if isinstance(error, KeyboardInterrupt)
                           else "correction_timeout" if isinstance(error, TimeoutError)
                                or receipt.get("diagnostic") == "Native operation timed out. No automatic retry."
                           else "correction_output_length" if receipt.get("diagnostic") ==
                                "ChatGPT output truncated (max_output_tokens). No automatic retry."
                           else "correction_preflight_rejected" if receipt["requests"] == 0
                           else "correction_inference_failed" if receipt["requests"] == 1
                           else "correction_inference_uncertain")
            break
        verify()
        receipt = {"attempt": attempt, "requests": 1, "usage": result.get("usage")}
        if result.get("transport") is not None:
            receipt["transport"] = result["transport"]
        try:
            scope = {"create_paths": create} if create else {}
            if native_review:
                scope.update(originals=files, previous=last["proposal"]["edits"] if last else ())
            report = review(result["answer"], target, binding, sandbox, read_paths=list(files), **scope)
        except proposal["InvalidProposal"]:
            if last is None:
                raise
            attempts.append({**receipt, "approval": None, "tree": None, "exit_code": None})
            stop_reason = "invalid_correction"
            break
        except (ValueError, OSError, subprocess.SubprocessError, KeyboardInterrupt) as error:
            if last is None:
                raise
            verify()
            attempts.append({**receipt, "approval": None, "tree": None, "exit_code": None})
            stop_reason = "review_cancelled" if isinstance(error, KeyboardInterrupt) else "review_infrastructure"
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
        if last is None:
            try:
                checkpoint(directory, {**report, "validation": None})
            except (ValueError, OSError):
                last = {**report, "validation": None}
                attempts.append({**receipt, "tree": None, "exit_code": None})
                stop_reason = "candidate_checkpoint_failed"
                break
        remaining = int(deadline - time.monotonic())
        if remaining < 1:
            if last is None:
                last = {**report, "validation": None}
            attempts.append({**receipt, "tree": None, "exit_code": None})
            stop_reason = "development_deadline"
            break
        try:
            tested = validate(root, report["proposal"], report["approval"], command,
                              min(options.test_seconds, remaining), sandbox)
            if type(tested.get("exit_code")) is not int:
                raise ValueError("validation outcome uncertain; no automatic retry")
        except (ValueError, OSError, subprocess.SubprocessError, KeyboardInterrupt) as error:
            verify()
            if last is None:
                last = {**report, "validation": None}
            detail = validation["validation_diagnostic"](error)
            if detail:
                receipt["diagnostic"] = detail
            attempts.append({**receipt, "tree": None, "exit_code": None})
            stop_reason = ("validation_cancelled" if isinstance(error, KeyboardInterrupt)
                           else "validation_timeout" if isinstance(error, TimeoutError)
                           else "validation_budget" if detail
                           else "validation_infrastructure")
            break
        verify()
        attempts.append({**receipt, "tree": tested["tree"],
                         "exit_code": tested["exit_code"]})
        last = {**report, "validation": tested}
        try:
            checkpoint(directory, last)
        except (ValueError, OSError):
            stop_reason = "candidate_checkpoint_failed"
            break
        if tested["exit_code"] == 0:
            stop_reason = "tests_passed"
            break
        # A killed process, missing executable or sandbox setup failure must
        # not drive a correction. The worker's setup failure has its own code.
        if tested["exit_code"] < 1 or tested["exit_code"] >= 125:
            stop_reason = "validation_interrupted"
            break
        if attempt < options.attempts:
            try:
                feedback = feedback_for(report, tested, limit=feedback_limit, attempts=attempts)
            except ValueError:
                stop_reason = "correction_feedback_rejected"
                break
    verify()
    tested = last["validation"]
    mode = "review-only" if tested is None else "tested-proposal" if tested["exit_code"] == 0 else "failed-proposal"
    return {**last, "mode": mode,
            "attempts": attempts, "requests": sum(item["requests"] or 0 for item in attempts), "stop_reason": stop_reason,
            "snapshot_digest": manifest,
            "published": False, "native_tools": False, "strict_output_token_cap": False}
