"""Private project-scoped consent for local native memory retrieval."""
import os
from pathlib import Path
import runpy

MEMORY = runpy.run_path(str(Path(__file__).resolve().parents[1] / "memoria/__main__.py"))

def resolve(project, store, options):
    enable = getattr(options, "native_memory_persist", False)
    disable = getattr(options, "no_native_memory", False)
    once = getattr(options, "native_memory", False)
    if sum(map(bool, (enable, disable, once))) > 1:
        raise ValueError("Conflicting local memory consent options.")
    if once:
        return True
    if not enable and not store.exists():
        return False
    name = MEMORY["project_key"](project.resolve(strict=True)) + ".native-retrieval"
    with MEMORY["private_directory"](store) as directory:
        if disable:
            try:
                os.unlink(name, dir_fd=directory)
            except FileNotFoundError:
                pass
            return False
        if enable:
            try:
                fd = MEMORY["private_file"](directory, name, os.O_WRONLY | os.O_CREAT | os.O_EXCL)
            except FileExistsError:
                pass
            else:
                os.close(fd)
        try:
            fd = MEMORY["private_file"](directory, name, os.O_RDONLY)
        except FileNotFoundError:
            return False
        try:
            return os.fstat(fd).st_size == 0
        finally:
            os.close(fd)
