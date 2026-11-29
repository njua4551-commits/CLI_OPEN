"""Portable candidate Git tree and bounded correction policy tests."""
import hashlib
import json
from pathlib import Path
import runpy
import tempfile
import time
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "implementacion/supervisor"


class DevelopmentTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.source = self.root / "example.py"
        self.source.write_text("VALUE = 1\n")
        self.git = runpy.run_path(str(HERE / "workspace_git.py"))
        self.workspace = runpy.run_path(str(HERE / "workspace.py"))
        self.git["git"](self.root, "init", "-b", "main")
        self.git["git"](self.root, "add", "example.py")
        self.git["git"](self.root, "commit", "-m", "base")
        self.base = self.git["base_commit"](self.root)
        self.flow = runpy.run_path(str(HERE / "development_flow.py"))

    def test_candidate_tree_does_not_create_ref_or_change_index(self):
        edits = [{"operation": "replace", "path": "example.py", "text": "VALUE = 2\n"}]
        changes = [{"operation": "replace", "path": "example.py",
                    "before_version": self.workspace["signature"](self.source.stat()),
                    "before_sha256": hashlib.sha256(self.source.read_bytes()).hexdigest()}]
        tree = self.git["candidate_tree"](self.root, self.base, edits, changes,
                                          self.workspace["verify_sources"])
        self.assertEqual(self.git["git"](self.root, "show", tree + ":example.py"), b"VALUE = 2\n")
        self.assertEqual(self.git["git"](self.root, "status", "--porcelain"), b"")
        self.assertEqual(self.git["git"](self.root, "for-each-ref", "refs/heads/cli-open/"), b"")
        self.assertEqual(self.source.read_text(), "VALUE = 1\n")

    def test_exact_snapshot_ignores_git_export_attributes(self):
        self.root.joinpath(".gitattributes").write_text("example.py export-ignore\n")
        self.git["git"](self.root, "add", ".gitattributes")
        self.git["git"](self.root, "commit", "-m", "export attributes")
        validation = runpy.run_path(str(HERE / "workspace_validation.py"))
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            validation["exact_snapshot"](self.root, self.git["base_commit"](self.root), target,
                                         self.git, time.monotonic() + 10)
            self.assertEqual((target / "example.py").read_text(), "VALUE = 1\n")

    def options(self, **overrides):
        values = dict(approve_chatgpt=True, accept_plan_output=True, attempts=2,
                      approve_test_feedback=True, seconds=300, test_seconds=90,
                      model="fixture", source=self.root, profile=self.root.parent / "private-profile",
                      include=["example.py"], prompt="Set the correct value.",
                      argv=["--", "python3", "-I", "example.py"])
        values.update(overrides)
        return SimpleNamespace(**values)

    def test_no_feedback_authority_means_no_inference(self):
        with self.assertRaisesRegex(ValueError, "approval"):
            self.flow["develop"](self.options(approve_test_feedback=False), None,
                                 infer=lambda *_: self.fail("unexpected inference"))

    def test_successful_second_candidate_uses_fixed_command(self):
        prompts = []
        def infer(_, prompt):
            prompts.append(prompt)
            return {"requests": 1, "answer": str(len(prompts) + 1), "usage": None}

        def review(answer, target, binding, sandbox, *, read_paths):
            self.assertEqual(read_paths, ["example.py"])
            return {"proposal": {"edits": [{"operation": "replace", "path": "example.py",
                                             "text": "VALUE = " + answer + "\n"}]},
                    "approval": answer * 64, "base": target[2]}

        def validate(root, proposal, digest, command, seconds, sandbox):
            self.assertEqual(command, ["python3", "-I", "example.py"])
            return {"tree": digest[:40], "exit_code": 1 if digest.startswith("2") else 0,
                    "output": "expected 3"}

        result = self.flow["develop"](self.options(), None, infer=infer, review=review, validate=validate)
        self.assertEqual(result["mode"], "tested-proposal")
        self.assertEqual(result["requests"], 2)
        self.assertFalse(result["published"])
        self.assertIn("expected 3", prompts[1])
        self.assertIn("untrusted data", prompts[1])
        self.assertEqual(self.source.read_text(), "VALUE = 1\n")

    def test_inference_failure_never_retried(self):
        calls = []
        def infer(*_):
            calls.append(1)
            raise OSError("synthetic provider failure")
        with self.assertRaises(OSError):
            self.flow["develop"](self.options(), None, infer=infer)
        self.assertEqual(calls, [1])

    def test_dirty_source_rejected_before_inference(self):
        self.source.write_text("VALUE = 999\n")
        with self.assertRaises(ValueError):
            self.flow["develop"](self.options(), None, infer=lambda *_: self.fail("unexpected inference"))

    def test_new_file_scope_rejects_existing_and_outside_paths(self):
        capture = self.flow["capture_new"]
        self.assertEqual(capture(self.root, ["new_test.py"], self.workspace), {"new_test.py": [None, None]})
        for path in ("example.py", "../outside.py", ".env", "new_test.py/child.py"):
            with self.subTest(path=path), self.assertRaises((ValueError, OSError)):
                capture(self.root, [path], self.workspace)

    def test_new_file_proposal_without_authorization_fails(self):
        proposal = runpy.run_path(str(HERE / "task_proposal.py"))
        target = proposal["prepare"](self.root, self.root, project_scope=True)
        binding = {"new_test.py": [None, None]}
        answer = json.dumps({"edits": [{"operation": "create", "path": "new_test.py", "text": "pass\n"}]})
        with self.assertRaisesRegex(ValueError, "selected files"):
            proposal["review_answer"](answer, target, binding, None, read_paths=[])

    def test_sensitive_feedback_and_large_feedback_rejected(self):
        report = {"proposal": {"edits": []}}
        with self.assertRaises(ValueError):
            self.flow["feedback_for"](report, {"exit_code": 1, "output": "-----BEGIN PRIVATE KEY-----"})
        with self.assertRaises(ValueError):
            self.flow["feedback_for"]({"proposal": {"edits": [{"text": "x" * 4097}]}},
                                      {"exit_code": 1, "output": ""})


if __name__ == "__main__":
    unittest.main()
