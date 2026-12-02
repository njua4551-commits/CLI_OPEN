"""Exercise the pinned SDK admission and confined Code Mode check in a clean Linux namespace."""
import hashlib
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    backend = shutil.which("bwrap", path="/usr/bin:/bin")
    suite = runpy.run_path(str(ROOT / "tests/run-suite.py"))
    bun_name = "tools/bun-linux-x64-baseline/bun"
    bun = ROOT / ".fase1" / bun_name
    sdk_tree = ROOT / ".fase1/opencode"
    sdk = "packages/sdk"
    effect = f"{sdk}/node_modules/effect"
    if not backend or not bun.is_file() or not (sdk_tree / effect).is_dir():
        raise SystemExit("BLOCKED: Bubblewrap, pinned Bun and prepared SDK dependencies are required")
    with bun.open("rb") as binary:
        if hashlib.file_digest(binary, "sha256").hexdigest() != suite["ARTIFACTS"][bun_name]:
            raise SystemExit("BLOCKED: unexpected Bun artifact")
    supervisor = runpy.run_path(str(ROOT / "implementacion/supervisor/__main__.py"))
    with tempfile.TemporaryDirectory(prefix="cli-open-sdk-fixture-") as directory:
        stage = Path(directory)
        (stage / "node_modules/@opencode").mkdir(parents=True)
        for name, target in {
            "@opencode/sdk": sdk, "@opencode/core": "packages/core", "effect": effect,
            "@opencode/ai": "packages/ai", "@opencode/schema": "packages/schema",
        }.items():
            (stage / "node_modules" / name).symlink_to("/sdk/" + target)
        mounts = [
            (bun, "/fixture/bun"), (sdk_tree, "/sdk"), (stage, "/stage"),
            (ROOT / "tests/d079-sdk-admission.ts", "/stage/tests/d079-sdk-admission.ts"),
            (ROOT / "implementacion/supervisor/task_sdk.ts", "/stage/implementacion/supervisor/task_sdk.ts"),
            (ROOT / "implementacion/supervisor/task_identity.ts", "/stage/implementacion/supervisor/task_identity.ts"),
            (ROOT / "implementacion/supervisor/task_request_policy.mjs", "/stage/implementacion/supervisor/task_request_policy.mjs"),
            (ROOT / "implementacion/supervisor/oauth_read_probe.ts", "/stage/implementacion/supervisor/oauth_read_probe.ts"),
            (ROOT / "implementacion/supervisor/oauth_read_probe.mjs", "/stage/implementacion/supervisor/oauth_read_probe.mjs"),
            (ROOT / "implementacion/supervisor/chatgpt_text_transport.mjs", "/stage/implementacion/supervisor/chatgpt_text_transport.mjs"),
            (ROOT / "implementacion/supervisor/responses_tool_guard.mjs", "/stage/implementacion/supervisor/responses_tool_guard.mjs"),
            (ROOT / "implementacion/supervisor/sse_frames.mjs", "/stage/implementacion/supervisor/sse_frames.mjs"),
            (ROOT / "implementacion/supervisor/account_conversation.mjs", "/stage/implementacion/supervisor/account_conversation.mjs"),
            (ROOT / "implementacion/supervisor/account_tool_turn.mjs", "/stage/implementacion/supervisor/account_tool_turn.mjs"),
        ]
        for _, target in mounts[3:]:
            local = stage / Path(target).relative_to("/stage")
            local.parent.mkdir(parents=True, exist_ok=True)
            local.touch()
        command = supervisor["bubblewrap_command"](backend, mounts, [
            "/usr/bin/env", "HOME=/tmp", "/fixture/bun", "--no-install", "/stage/tests/d079-sdk-admission.ts",
        ])
        subprocess.run(command, env={}, check=True, timeout=105)


if __name__ == "__main__":
    main()
