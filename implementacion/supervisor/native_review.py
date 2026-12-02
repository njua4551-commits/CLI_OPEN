"""N10 operator-bound review of a saved native session's registered Git worktree.

Native metadata is a read-only identity check, never authority to execute.
The independent candidate sandbox remains the only validation executor.
No model dispatch, publication, job scheduling or automatic correction.
"""
from contextlib import closing
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import runpy
import sqlite3
import stat

HERE = Path(__file__).resolve().parent
SESSION = re.compile(r"ses_[A-Za-z0-9_-]{1,128}")
OID = re.compile(r"(?:[a-f0-9]{40}|[a-f0-9]{64})")
DIGEST = re.compile(r"[a-f0-9]{64}")


def canonical(path):
    path = Path(path).absolute()
    if path.resolve(strict=True) != path:
        raise ValueError("N10 requires a canonical path")
    return path


def database_identity(path):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
            or info.st_mode & 0o022 or info.st_nlink != 1):
        raise ValueError("N10 requires a trusted local native database")
    return info.st_dev, info.st_ino


def native_identity(database, root, session_id):
    """Read only the pinned session_v2/worktree identity; no transcript or credentials."""
    if not isinstance(session_id, str) or not SESSION.fullmatch(session_id):
        raise ValueError("native session identity required")
    database = canonical(database)
    identity = database_identity(database)
    with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True, timeout=2)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("BEGIN")
        row = db.execute(
            """SELECT s.project_id, s.directory, s.parent_id, s.time_updated,
                      s.time_busy, s.time_idle, s.time_suspended, s.time_compacting,
                      s.time_archived, w.strategy
               FROM session_v2 AS s
               JOIN worktree AS w ON w.project_id = s.project_id AND w.directory = s.directory
               WHERE s.id = ?""", (session_id,)).fetchone()
    if database_identity(database) != identity:
        raise ValueError("native database replaced during identity check")
    if row is None:
        raise ValueError("native session has no registered worktree")
    project, directory, parent, updated, busy, idle, suspended, compacting, archived, strategy = row
    if (not isinstance(project, str) or not project or directory != str(root)
            or parent is not None or strategy != "git" or archived is not None
            or suspended is not None or compacting is not None
            or (busy is not None and (idle is None or busy >= idle))):
        raise ValueError("N10 requires an idle saved root session in its registered Git worktree")
    return (str(database), *identity, project, directory, updated, busy, idle)


def prepare_review(root, database, session_id, expected_base, approval, command, seconds):
    """Bind an explicit operator-selected command to session, worktree and review."""
    if not isinstance(expected_base, str) or not OID.fullmatch(expected_base):
        raise ValueError("expected base required")
    if not isinstance(approval, str) or not DIGEST.fullmatch(approval):
        raise ValueError("candidate approval digest required")
    if type(seconds) is not int:
        raise ValueError("integer deadline required")
    validation = runpy.run_path(str(HERE / "workspace_validation.py"))
    validation["validate_command"](command, seconds)
    root = canonical(root)
    git = runpy.run_path(str(HERE / "workspace_git.py"))
    if git["base_commit"](root) != expected_base:
        raise ValueError("review base changed")
    dirs = git["git"](root, "rev-parse", "--path-format=absolute",
                       "--git-dir", "--git-common-dir").splitlines()
    if len(dirs) != 2 or Path(os.fsdecode(dirs[0])).resolve() == Path(os.fsdecode(dirs[1])).resolve():
        raise ValueError("N10 requires a linked Git worktree, not the primary checkout")
    identity = native_identity(database, root, session_id)
    data = ["CLI_OPEN_N10_review_v1", session_id, identity, expected_base,
            approval, list(command), seconds]
    digest = hashlib.sha256(json.dumps(data, ensure_ascii=True, separators=(",", ":")).encode("ascii")).hexdigest()
    return {"session_id": session_id, "base": expected_base, "approval": approval,
            "command_approval": digest, "published": False, "retry_allowed": False,
            "mode": "native-review-plan", "executed": False}


def classify_exit(code):
    if type(code) is not int:
        raise ValueError("invalid validation exit status")
    # 125 is the independent worker's own sandbox/startup failure. 126/127
    # indicate command launch failure; signals and other high codes are not
    # sufficiently definite evidence for correction.
    return "passed" if code == 0 else "failed" if 1 <= code <= 124 else "uncertain"


def validate_review(root, proposal, approval, command, seconds, sandbox, *,
                    session_id, expected_base, attempt=1):
    """Reuse the independent candidate validator, without publishing or retrying."""
    if not isinstance(session_id, str) or not SESSION.fullmatch(session_id):
        raise ValueError("native session identity required")
    if type(attempt) is not int or attempt != 1:
        raise ValueError("correction dispatch blocked pending N09")
    if not isinstance(expected_base, str) or not OID.fullmatch(expected_base):
        raise ValueError("expected base required")
    root = canonical(root)
    git = runpy.run_path(str(HERE / "workspace_git.py"))
    if git["base_commit"](root) != expected_base:
        raise ValueError("review base changed")
    validator = runpy.run_path(str(HERE / "candidate_validation.py"))
    result = validator["validate"](root, proposal, approval, command, seconds, sandbox)
    if (result["base"] != expected_base or result["approval"] != approval
            or result["published"] is not False or git["base_commit"](root) != expected_base):
        raise ValueError("review evidence mismatch")
    tree = result["tree"]
    if not isinstance(tree, str) or not OID.fullmatch(tree) or result.get("treeish") != tree:
        raise ValueError("invalid candidate tree evidence")
    if result.get("mode") != "validated-candidate":
        raise ValueError("invalid candidate validation mode")
    code = result["exit_code"]
    outcome = classify_exit(code)
    feedback = None
    withheld = False
    if outcome == "failed":
        # Existing bounded secret-screened feedback, local evidence only.
        flow = runpy.run_path(str(HERE / "development_flow.py"))
        try:
            feedback = flow["feedback_for"]({"proposal": proposal}, result)
        except ValueError:
            withheld = True
    return {
        "feedback": feedback, "feedback_authority": "none", "feedback_withheld": withheld,
        "session_id": session_id, "base": expected_base, "tree": tree,
        "approval": approval, "attempt": attempt, "outcome": outcome, "exit_code": code,
        "retry_allowed": False, "published": False,
    }


def run_bound_review(root, database, session_id, expected_base, proposal, approval,
                     command, seconds, command_approval, sandbox):
    """Operator-only entry point. Check the exact binding before and after validation."""
    plan = prepare_review(root, database, session_id, expected_base, approval, command, seconds)
    if (not isinstance(command_approval, str) or not DIGEST.fullmatch(command_approval)
            or not hmac.compare_digest(plan["command_approval"], command_approval)):
        raise ValueError("N10 command approval mismatch")
    result = validate_review(root, proposal, approval, command, seconds, sandbox,
                             session_id=session_id, expected_base=expected_base)
    if prepare_review(root, database, session_id, expected_base, approval, command, seconds) != plan:
        raise ValueError("N10 session, worktree or command binding changed during validation")
    return {**result, "command_approval": command_approval,
            "mode": "native-worktree-review", "executed": True}
