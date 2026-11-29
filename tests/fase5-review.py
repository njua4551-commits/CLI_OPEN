"""Exercise the supervisor review flow against real Bubblewrap."""
import argparse
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
SUPERVISOR = ROOT / "implementacion" / "supervisor"


def run(source, edits, approve=None):
    command = ["review-workspace", str(source)] if approve is None else [
        "apply-workspace", str(source), "--approve", approve,
    ]
    return subprocess.run(
        [sys.executable, "-I", "-B", str(SUPERVISOR), *command],
        input=json.dumps({"edits": edits}).encode(), capture_output=True, timeout=45, check=False,
    )


def git(source, *args):
    return subprocess.run(
        ["git", "-C", str(source), *args], capture_output=True, timeout=10, check=True,
    ).stdout.decode().strip()


def benchmark(profile):
    with tempfile.TemporaryDirectory(prefix="cli-open-review-compare-") as temporary:
        source = Path(temporary)
        before, after = b'{"value":"before"}\n', b'{"value":"after"}\n'
        target = source / "notes.json"
        target.write_bytes(before)
        edits = [{"operation": "replace", "path": target.name, "text": after.decode()}]
        if profile == "native":
            sandbox = runpy.run_path(str(SUPERVISOR / "__main__.py"))["bubblewrap_command"]
            artifacts = ROOT / ".fase1"
            mounts = [
                (SUPERVISOR / "workspace_worker.py", "/worker.py"),
                (SUPERVISOR / "workspace_limits.py", "/workspace_limits.py"),
                (SUPERVISOR / "workspace_opencode.ts", "/fixture/editor.ts"),
                (artifacts / "tools/bun-linux-x64-baseline/bun", "/fixture/bun"),
                (artifacts / "opencode/packages/cli/dist/cli-linux-x64/bin/opencode", "/fixture/opencode"),
            ]
            command = sandbox(shutil.which("bwrap", path="/usr/bin:/bin"), mounts,
                              ["/fixture/bun", "/fixture/editor.ts"], writable_workspace=source)
            start = time.monotonic()
            subprocess.run(command, input=json.dumps(edits).encode(), env={}, check=True, timeout=35)
            assert target.read_bytes() == after
        else:
            start = time.monotonic()
            result = run(source, edits)
            assert result.returncode == 0, result.stderr
            report = json.loads(result.stdout)
            change, = report["changes"]
            assert change["path"] == target.name and change["operation"] == "replace"
            assert "-" + before.decode() + "+" + after.decode() in change["diff"]
            assert target.read_bytes() == before
        print(json.dumps({"review_profile": profile, "completion_seconds": round(time.monotonic() - start, 3),
                          "validated_output_bytes": len(after)}))
    print("PASS matched edit and JSON validation")


def main():
    with tempfile.TemporaryDirectory(prefix="cli-open-original-") as original:
        source = Path(original)
        (source / "notes.txt").write_text("before\n")
        git(source, "init", "-b", "main")
        git(source, "add", "notes.txt")
        git(source, "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost",
            "commit", "-m", "fixture base")
        base = git(source, "rev-parse", "HEAD")
        edits = [
            {"operation": "replace", "path": "notes.txt", "text": "after\n"},
            {"operation": "create", "path": "data.json", "text": '{"synthetic":true}\n'},
        ]
        result = run(source, edits)
        assert result.returncode == 0, result.stderr
        report = json.loads(result.stdout)
        assert report["mode"] == "review-only"
        by_path = {entry["path"]: entry for entry in report["changes"]}
        assert "-before\n+after\n" in by_path["notes.txt"]["diff"]
        assert '--- /dev/null\n' in by_path["data.json"]["diff"]

        assert report["base"] == base
        approval = report["approval"]
        (source / "notes.txt").write_text("concurrent\n")
        rejected = run(source, edits, approval)
        assert rejected.returncode == 1 and not rejected.stdout
        assert git(source, "for-each-ref", "refs/heads/cli-open/") == ""
        assert (source / "notes.txt").read_text() == "concurrent\n"
        (source / "notes.txt").write_text("before\n")
        assert run(source, edits, approval).returncode == 1
        refreshed = run(source, edits)
        assert refreshed.returncode == 0, refreshed.stderr
        refreshed_approval = json.loads(refreshed.stdout)["approval"]
        assert refreshed_approval != approval
        approval = refreshed_approval
        applied = run(source, edits, approval)
        assert applied.returncode == 0, applied.stderr
        published = json.loads(applied.stdout)
        assert published["mode"] == "published-review"
        reference = published["reference"]
        assert git(source, "show", f"{reference}:notes.txt") == "after"
        assert git(source, "show", f"{reference}:data.json") == '{"synthetic":true}'
        assert git(source, "rev-parse", "HEAD") == base
        repeated = run(source, edits, approval)
        assert repeated.returncode == 0, repeated.stderr
        assert json.loads(repeated.stdout) == {**published, "mode": "already-published"}
        assert git(source, "rev-parse", reference) == published["commit"]

        edits[1]["text"] = "{invalid\n"
        rejected = run(source, edits)
        assert rejected.returncode == 1, rejected.stderr
        assert not rejected.stdout
        assert b"The copy was discarded." in rejected.stderr
        assert (source / "notes.txt").read_text() == "before\n"
        assert sorted(path.name for path in source.iterdir()) == [".git", "notes.txt"]
        nested = source / "nested"
        nested.mkdir()
        (nested / "large.txt").write_text("before\n")
        large = [
            {"operation": "replace", "path": "nested/large.txt", "text": "x" * (200 * 1024)},
            {"operation": "create", "path": "created.txt", "text": "y" * 262144},
        ]
        result = run(source, large)
        assert result.returncode == 0, result.stderr
        by_path = {entry["path"]: entry for entry in json.loads(result.stdout)["changes"]}
        assert set(by_path) == {"nested/large.txt", "created.txt"}
        assert "+x" in by_path["nested/large.txt"]["diff"] and "+y" in by_path["created.txt"]["diff"]
        assert (nested / "large.txt").read_text() == "before\n" and not (source / "created.txt").exists()
        print("PASS native edit, large create and replace, reviewed Git publication, concurrent rejection and discard")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", choices=("native", "supervised"))
    options = parser.parse_args()
    if options.benchmark:
        benchmark(options.benchmark)
    else:
        main()
