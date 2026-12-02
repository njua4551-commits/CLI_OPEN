"""Operator-selected immutable skill snapshot for the pinned native TUI."""
import hashlib
import json
import os
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[3]


def prepare(paths, project, private):
    project = Path(project)
    if project.resolve(strict=True) != project or not project.is_dir():
        raise ValueError("N11 requires a canonical project")
    capture = runpy.run_path(str(ROOT / "implementacion/supervisor/task_skills.py"))["capture"]
    selected = capture(paths)
    if not selected:
        raise ValueError("N11 requires an explicit skill selection")
    documents = []
    total = 0
    for item in selected:
        raw = item["markdown"].encode("utf-8")
        total += len(raw)
        if total > 65536 or item["id"].startswith("cli-open-selected-"):
            raise ValueError("N11 selected skill budget or ID invalid")
        documents.append({**item, "digest": hashlib.sha256(raw).hexdigest()})
    private = Path(private).resolve(strict=True)
    if private.is_relative_to(project) or private.is_relative_to(ROOT):
        raise ValueError("N11 private snapshot must be outside project and runtime")
    target = private / "n11-skills.json"
    raw = json.dumps({"directory": str(project), "skills": documents},
                     ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)
    return target, [{"id": doc["id"], "digest": doc["digest"],
                     "bytes": len(doc["markdown"].encode("utf-8"))} for doc in documents]
