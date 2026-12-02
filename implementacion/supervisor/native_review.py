"""N10 review evidence adapter; trusted host only, no model dispatch.

The native host must establish session/worktree identity and operator approval
before calling this adapter. It does not grant permission or create jobs.
"""
from pathlib import Path
import re
import runpy

HERE = Path(__file__).resolve().parent


def validate_review(root, proposal, approval, command, seconds, sandbox, *,
                    session_id, expected_base, attempt=1):
    """Reuse the independent candidate validator, without publishing or retrying."""
    if not isinstance(session_id, str) or not re.fullmatch(r"ses_[A-Za-z0-9_-]{1,128}", session_id):
        raise ValueError("native session identity required")
    if type(attempt) is not int or attempt != 1:
        raise ValueError("correction dispatch blocked pending N09")
    if not isinstance(expected_base, str) or not re.fullmatch(r"(?:[a-f0-9]{40}|[a-f0-9]{64})", expected_base):
        raise ValueError("expected base required")
    root = Path(root)
    git = runpy.run_path(str(HERE / "workspace_git.py"))
    if git["base_commit"](root) != expected_base:
        raise ValueError("review base changed")
    validator = runpy.run_path(str(HERE / "candidate_validation.py"))
    result = validator["validate"](root, proposal, approval, command, seconds, sandbox)
    if result["base"] != expected_base or result["approval"] != approval or result["published"] is not False:
        raise ValueError("review evidence mismatch")
    tree = result["tree"]
    if not isinstance(tree, str) or not re.fullmatch(r"(?:[a-f0-9]{40}|[a-f0-9]{64})", tree):
        raise ValueError("invalid candidate tree evidence")
    if result.get("mode") != "validated-candidate":
        raise ValueError("invalid candidate validation mode")
    code = result["exit_code"]
    if type(code) is not int:
        raise ValueError("invalid validation exit status")
    feedback = None
    if code > 0:
        # Reuse existing bounded, secret-screened feedback; never dispatch it.
        flow = runpy.run_path(str(HERE / "development_flow.py"))
        feedback = flow["feedback_for"]({"proposal": proposal}, result)
    return {
        "feedback": feedback,
        "session_id": session_id,
        "base": expected_base,
        "tree": tree,
        "approval": approval,
        "attempt": attempt,
        "outcome": "passed" if code == 0 else "failed" if code > 0 else "uncertain",
        "exit_code": code,
        "retry_allowed": False,
        "published": False,
    }
