"""Capture explicitly authorized local skill documents for one native task."""
import os
from pathlib import Path
import re
import runpy

HERE = Path(__file__).resolve().parent
MAX_SKILLS = 4
MAX_SKILL_BYTES = 4096
SKILL_BYTES_CEILING = 32768
SKILL_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")
RESERVED_IDS = {"opencode", "report"}


def capture(paths):
    if not paths:
        return []
    if len(paths) > MAX_SKILLS:
        raise ValueError("authorize at most four skills")
    supplied = os.environ.get("CLI_OPEN_SKILL_BYTES", str(MAX_SKILL_BYTES))
    if not re.fullmatch(r"[0-9]{1,5}", supplied) or not 1 <= int(supplied) <= SKILL_BYTES_CEILING:
        raise ValueError("Local skill byte budget must be between 1 and 32768")
    byte_limit = int(supplied)
    workspace = runpy.run_path(str(HERE / "workspace.py"))
    looks_secret = runpy.run_path(str(HERE.parent / "context_policy.py"))["looks_secret"]
    skills = {}
    root = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
    try:
        for selected in paths:
            path = Path(selected).absolute()
            skill_id = path.parent.name
            name = path.as_posix()[1:]
            if (path.name != "SKILL.md" or not SKILL_ID.fullmatch(skill_id)
                    or skill_id in skills or skill_id in RESERVED_IDS
                    or not workspace["WORKER_POLICY"]["canonical_relative"](name)
                    or workspace["sensitive_path"](name)):
                raise ValueError("invalid, duplicate or reserved skill selection")
            try:
                captured = workspace["snapshot"](root, name)
            except (OSError, UnicodeError):
                raise ValueError("skill must be a regular UTF-8 document with no linked path") from None
            if captured is None:
                raise ValueError("authorized skill document missing")
            version, markdown = captured
            if (version[3] > byte_limit or not markdown.strip() or "\0" in markdown
                    or looks_secret(markdown)):
                raise ValueError("skill document is empty, oversized or contains disallowed text")
            skills[skill_id] = markdown
    finally:
        os.close(root)
    return [{"id": skill_id, "markdown": markdown} for skill_id, markdown in skills.items()]
