"""Revalidate a proposal and test its exact prospective tree before publication."""
import io
import json
from pathlib import Path
import re
import runpy
import time

HERE = Path(__file__).resolve().parent


def validate(root, proposal, approval, command, seconds, sandbox):
    if not isinstance(approval, str) or not re.fullmatch(r"[a-f0-9]{64}", approval):
        raise ValueError("candidate approval digest required")
    validation = runpy.run_path(str(HERE / "workspace_validation.py"))
    validation["validate_command"](command, seconds)
    workspace = runpy.run_path(str(HERE / "workspace.py"))
    git = runpy.run_path(str(HERE / "workspace_git.py"))
    root = root.absolute()
    if root.resolve(strict=True) != root:
        raise ValueError("candidate root must be canonical")
    started = time.monotonic()
    edits = workspace["parse_request"](io.BytesIO(json.dumps(proposal).encode("ascii")))
    base = git["base_commit"](root)
    if base is None:
        raise ValueError("candidate must have a Git base")
    changes = workspace["review"](root, edits, sandbox)
    if git["approval"](root, base, changes, edits) != approval:
        raise ValueError("candidate approval mismatch")
    tree = git["candidate_tree"](root, base, edits, changes, workspace["verify_sources"])
    remaining = int(seconds - (time.monotonic() - started))
    if remaining < 1:
        raise TimeoutError("candidate deadline expired before validation")
    result = validation["validate_tree"](root, tree, command, remaining, sandbox)
    if git["base_commit"](root) != base:
        raise ValueError("base changed during candidate validation")
    git["check_base"](root, base, changes)
    workspace["verify_sources"](root, changes)
    return {**result, "base": base, "approval": approval, "published": False,
            "tree": tree, "mode": "validated-candidate"}
