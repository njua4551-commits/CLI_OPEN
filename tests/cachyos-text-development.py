"""Validate a large synthetic text proposal with the pinned isolated editor."""
import hashlib
import json
from pathlib import Path
import runpy
import tempfile
import time
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "implementacion/supervisor"


def main():
    supervisor = runpy.run_path(str(RUNTIME / "__main__.py"))
    development = runpy.run_path(str(RUNTIME / "development_flow.py"))
    git = runpy.run_path(str(RUNTIME / "workspace_git.py"))["git"]
    with tempfile.TemporaryDirectory(prefix="cli-open-multifile-fixture-") as directory:
        root = Path(directory).resolve()
        source = root / "example.py"
        original = "# fixture source\n" * 2048
        source.write_text(original, encoding="utf-8")
        git(root, "init", "-b", "fixture")
        git(root, "add", source.name)
        git(root, "commit", "-m", "Synthetic baseline")
        refs = git(root, "show-ref")
        edits = [
            {"operation": operation, "path": name, "text": f"# {name} 雪🌋\n" * 3072}
            for operation, name in (("replace", source.name), ("create", "second.py"),
                                    ("create", "third.py"))
        ]
        answer = json.dumps({"edits": edits}, ensure_ascii=False)
        answer_bytes = len(answer.encode("utf-8"))
        receipt = json.dumps({"requests": 1, "answer": answer}).encode("ascii")
        assert 64 * 1024 < answer_bytes < 256 * 1024 < len(receipt)
        calls = []

        def infer(_, prompt):
            assert json.dumps(original) in prompt
            calls.append(1)
            return development["stage_result"](receipt, 0)

        digests = {edit["path"]: hashlib.sha256(edit["text"].encode("utf-8")).hexdigest()
                   for edit in edits}
        checks = (
            "import hashlib; from pathlib import Path\n"
            f"expected = {digests!r}\n"
            "for name, digest in expected.items():\n"
            "    assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == digest\n"
        )
        options = SimpleNamespace(
            source=root, profile=root.parent / (root.name + "-unused-profile"), model="fixture",
            prompt="Generate three synthetic files.", include=[source.name],
            create=["second.py", "third.py"], approve_chatgpt=True, accept_plan_output=True,
            approve_test_feedback=False, attempts=1, seconds=110, test_seconds=60,
            argv=["python3", "-IB", "-c", checks],
        )
        started = time.monotonic()
        report = development["develop"](options, supervisor["bubblewrap_command"], infer=infer)
        assert report["stop_reason"] == "tests_passed"
        assert report["validation"]["exit_code"] == 0
        assert calls == [1]
        assert report["published"] is False
        assert git(root, "show-ref") == refs and git(root, "status", "--porcelain") == b""
        assert source.read_text(encoding="utf-8") == original
        assert all(not (root / name).exists() for name in options.create)
        print(json.dumps({"files": len(edits), "proposal_bytes": answer_bytes,
                          "child_report_bytes": len(receipt), "validation_exit": 0,
                          "published": False, "real_dispatches": 0, "synthetic_dispatches": 1,
                          "source_unchanged": True,
                          "time_s": round(time.monotonic() - started, 3)}))


if __name__ == "__main__":
    main()
