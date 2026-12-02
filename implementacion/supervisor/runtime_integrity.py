"""Read-only verification of the pinned SDK source used by the supervisor.

This detects ordinary checkout drift, not a compromised local Git installation
or arbitrary changes in untracked installed dependencies.
"""
import os
from pathlib import Path
import subprocess


def sdk_source_reason(sdk, pins):
    sdk = Path(sdk)
    if not (sdk / "packages/sdk/node_modules/effect").is_dir():
        return "Pinned SDK dependencies missing; run scripts/setup-cachyos.sh."
    if not (sdk / ".git").exists():
        return "SDK Git metadata missing; restore the pinned checkout."
    env = {"PATH": "/usr/bin:/bin", "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_OPTIONAL_LOCKS": "0"}
    try:
        if sdk.resolve() != sdk.absolute():
            return "Pinned SDK checkout path is not canonical (symbolic link or path alias); use a verified real checkout."
        def git(*args):
            return subprocess.check_output(["/usr/bin/git", "-C", str(sdk), *args],
                                           env=env, stderr=subprocess.DEVNULL, timeout=10).strip()
        if (git("rev-parse", "--show-toplevel") == os.fsencode(sdk.resolve())
                and git("rev-parse", "HEAD") == pins["sdk_revision"].encode("ascii")
                and git("hash-object", "bun.lock") == pins["sdk_lock_git_hash"].encode("ascii")
                and not git("status", "--porcelain", "--untracked-files=no", "--ignore-submodules=none")):
            return None
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return "SDK revision, lockfile or tracked source mismatch; repair the pinned checkout before running."


def native_runtime_reference(root, pins, path_binary=None):
    """Describe the launch target without executing the PATH binary or probing providers."""
    root = Path(root)
    relative = Path(".fase1") / pins["opencode"]["relative"]
    selected = root / relative
    relation = "unavailable"
    if path_binary is not None:
        try:
            relation = "same" if Path(path_binary).resolve(strict=True) == selected.resolve(strict=True) else "different"
        except (OSError, RuntimeError):
            relation = "unresolved"
    release = pins["opencode"]["url"].split("/releases/download/", 1)
    return {
        "release_tag_expected": release[1].split("/", 1)[0] if len(release) == 2 else None,
        "sdk_revision_expected": pins["sdk_revision"],
        "sdk_lock_git_hash_expected": pins["sdk_lock_git_hash"],
        "launcher_binary": relative.as_posix(),
        "path_binary_relation": relation,
        "path_binary_executed": False,
    }
