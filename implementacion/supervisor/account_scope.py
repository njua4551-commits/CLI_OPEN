"""Explicit immutable source disclosure for the ordinary account composer."""
import os
from pathlib import Path
import runpy
HERE=Path(__file__).resolve().parent

def capture(options):
    names=list(getattr(options,"native_account_include",[]))
    skills=list(getattr(options,"native_account_skill",[]))
    if (names or skills) and not getattr(options,"approve_account_context",False):
        raise ValueError("Explicit selected source disclosure approval required.")
    if len(names)>8 or len(set(names))!=len(names):
        raise ValueError("Select up to eight distinct relative source files.")
    workspace=runpy.run_path(str(HERE/"workspace.py"))
    policy=runpy.run_path(str(HERE.parent/"context_policy.py"))
    files=[]
    total=0
    root=Path(options.project).resolve(strict=True)
    fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        for name in names:
            if (not workspace["WORKER_POLICY"]["canonical_relative"](name) or
                    not workspace["NAME"].fullmatch(name) or workspace["sensitive_path"](name)):
                raise ValueError("Invalid or sensitive selected source path.")
            value=workspace["snapshot"](fd,name)
            if value is None:
                raise ValueError("Selected source file missing.")
            content=value[1]
            total+=len(content.encode("utf-8"))
            if total>16384 or "\0" in content or policy["looks_secret"](content):
                raise ValueError("Selected source exceeds disclosure budget or contains potentially sensitive text.")
            files.append({"path":name,"text":content})
    finally:
        os.close(fd)
    selected=runpy.run_path(str(HERE/"task_skills.py"))["capture"](skills)
    if sum(len(s["markdown"].encode("utf-8")) for s in selected)>8192:
        raise ValueError("Selected skills exceed disclosure budget.")
    return {"files":files,"skills":selected}
