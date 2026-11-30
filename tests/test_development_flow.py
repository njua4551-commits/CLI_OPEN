"""Portable candidate Git tree and bounded correction policy tests."""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
import runpy
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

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

    def test_invalid_correction_preserves_last_tested_candidate(self):
        proposal = runpy.run_path(str(HERE / "task_proposal.py"))
        edits = [{"operation": "replace", "path": "example.py", "text": "VALUE = 2\n"}]
        answers = iter(("first", "{malformed", "unused"))
        validation = {"tree": "candidate", "exit_code": 1, "output": "expected 3"}

        def infer(*_):
            return {"requests": 1, "answer": next(answers)}

        def review(answer, *args, **kwargs):
            if answer == "first":
                return {"approval": "reviewed", "proposal": {"edits": edits}}
            return proposal["review_answer"](answer, *args, **kwargs)

        original = runpy.run_path
        with patch.object(runpy, "run_path", side_effect=lambda path:
                          proposal if Path(path).name == "task_proposal.py" else original(path)):
            result = self.flow["develop"](self.options(attempts=3), None, infer=infer,
                                          review=review, validate=lambda *_: validation)
        self.assertEqual(result["stop_reason"], "invalid_correction")
        self.assertEqual(result["validation"], validation)
        self.assertEqual(result["requests"], 2)
        self.assertIsNone(result["attempts"][-1]["approval"])
        self.assertEqual(next(answers), "unused")
        self.assertEqual(self.source.read_text(), "VALUE = 1\n")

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
        self.assertEqual(result["stop_reason"], "tests_passed")
        self.assertEqual(result["requests"], 2)
        self.assertFalse(result["published"])
        self.assertIn("expected 3", prompts[1])
        self.assertIn("untrusted data", prompts[1])
        self.assertEqual(self.source.read_text(), "VALUE = 1\n")

    @unittest.skipUnless(sys.platform.startswith("linux") and os.geteuid() != 0,
                         "review requires unprivileged Linux")
    def test_large_synthetic_proposal_creates_multiple_files_only_in_candidate(self):
        old_source = "# fixture source\n" * 2048
        self.source.write_text(old_source)
        self.git["git"](self.root, "add", self.source.name)
        self.git["git"](self.root, "commit", "-m", "Large selected source")
        initial_head = self.git["base_commit"](self.root)
        initial_refs = self.git["git"](self.root, "show-ref")
        edits = [
            {"operation": operation, "path": name, "text": f"# {name} 雪🌋\n" * 3072}
            for operation, name in (("replace", "example.py"), ("create", "second.py"),
                                    ("create", "third.py"))
        ]
        answer = json.dumps({"edits": edits}, ensure_ascii=False)
        self.assertGreater(len(answer.encode("utf-8")), 64 * 1024)
        envelope = json.dumps({"requests": 1, "answer": answer}, ensure_ascii=True).encode("ascii")
        self.assertGreater(len(envelope), 256 * 1024)
        calls = []
        staging = []
        with tempfile.TemporaryDirectory(prefix="cli-open-editor-fixture-") as artifact_root:
            for name in ("tools/bun-linux-x64-baseline/bun",
                         "opencode/packages/cli/dist/cli-linux-x64/bin/opencode"):
                binary = Path(artifact_root) / name
                binary.parent.mkdir(parents=True, exist_ok=True)
                binary.touch()

            def infer(_, prompt):
                self.assertTrue(json.dumps(old_source) in prompt)
                calls.append(1)
                return self.flow["stage_result"](envelope, 0)

            def sandbox(_backend, _mounts, _program, *, writable_workspace):
                staging.append(writable_workspace)
                return ["synthetic-editor"]

            execute = subprocess.run

            def editor(command, **kwargs):
                if command != ["synthetic-editor"]:
                    return execute(command, **kwargs)
                for edit in json.loads(kwargs["input"]):
                    (staging[-1] / edit["path"]).write_text(edit["text"], encoding="utf-8")
                return subprocess.CompletedProcess(command, 0)

            def validate(root, proposal, approval, command, _seconds, sandbox):
                self.assertEqual(command, ["python3", "-I", "example.py"])
                changes = self.workspace["review"](root, proposal["edits"], sandbox)
                self.assertEqual(self.git["approval"](root, initial_head, changes, edits), approval)
                tree = self.git["candidate_tree"](root, initial_head, edits, changes,
                                                  self.workspace["verify_sources"])
                for edit in edits:
                    self.assertEqual(self.git["git"](root, "show", f"{tree}:{edit['path']}"),
                                     edit["text"].encode("utf-8"))
                return {"tree": tree, "exit_code": 0, "output": ""}

            with (patch.dict(os.environ, {"CLI_OPEN_ARTIFACTS": artifact_root}),
                  patch("shutil.which", return_value="/usr/bin/bwrap"),
                  patch("subprocess.run", side_effect=editor)):
                result = self.flow["develop"](self.options(attempts=1, create=["second.py", "third.py"]),
                                              sandbox, infer=infer, validate=validate)
        self.assertEqual(calls, [1])
        self.assertEqual(result["proposal"]["edits"], edits)
        self.assertEqual(result["stop_reason"], "tests_passed")
        self.assertFalse(result["published"])
        self.assertTrue(staging)
        self.assertTrue(all(not path.exists() for path in staging))
        self.assertEqual(self.source.read_text(), old_source)
        self.assertFalse((self.root / "second.py").exists())
        self.assertFalse((self.root / "third.py").exists())
        self.assertEqual(self.git["git"](self.root, "show-ref"), initial_refs)
        self.assertEqual(self.git["git"](self.root, "status", "--porcelain"), b"")

    def test_repeated_proposal_keeps_failed_validation_and_counts_dispatch(self):
        answers = iter(("first", "reordered", "unused"))
        validations = []
        edits = [{"operation": "replace", "path": "example.py", "text": "VALUE = 2\n"},
                 {"operation": "create", "path": "new.py", "text": "pass\n"}]

        def infer(*_):
            return {"requests": 1, "answer": next(answers), "usage": {"input_tokens": 12}}

        def review(answer, *_args, **_kwargs):
            return {"approval": "reviewed", "proposal": {
                "edits": edits if answer == "first" else edits[::-1]}}

        def validate(*_):
            validations.append(1)
            return {"tree": "candidate", "exit_code": 1, "output": "expected 3"}

        result = self.flow["develop"](self.options(attempts=3, create=["new.py"]), None,
                                      infer=infer, review=review, validate=validate)
        self.assertEqual(result["stop_reason"], "repeated_proposal")
        self.assertEqual(result["mode"], "failed-proposal")
        self.assertEqual(result["validation"]["tree"], "candidate")
        self.assertEqual(result["requests"], 2)
        self.assertEqual(result["attempts"][1], {
            "attempt": 2, "requests": 1, "usage": {"input_tokens": 12},
            "approval": "reviewed", "tree": None, "exit_code": None,
        })
        self.assertEqual(validations, [1])
        self.assertEqual(next(answers), "unused")
        self.assertFalse((self.root / "new.py").exists())

    def test_inference_failure_never_retried(self):
        calls = []
        def infer(*_):
            calls.append(1)
            raise OSError("synthetic provider failure")
        with self.assertRaises(OSError):
            self.flow["develop"](self.options(), None, infer=infer)
        self.assertEqual(calls, [1])

    def test_correction_timeout_returns_last_tested_candidate(self):
        edits = [{"operation": "replace", "path": "example.py", "text": "VALUE = 2\n"}]
        responses = iter(("first", None, "unused"))

        def infer(*_):
            answer = next(responses)
            if answer is None:
                raise TimeoutError("synthetic deadline")
            return {"requests": 1, "answer": answer}

        with tempfile.TemporaryDirectory() as private:
            state = Path(private).resolve() / "candidate"
            result = self.flow["develop"](self.options(attempts=3, candidate_state=state), None, infer=infer,
                                          review=lambda *_args, **_kwargs: {
                                              "approval": "reviewed", "proposal": {"edits": edits}},
                                          validate=lambda *_: {"tree": "candidate", "exit_code": 1, "output": "failed"})
            stored = state / "candidate.json"
            self.assertEqual(stored.stat().st_mode & 0o777, 0o600)
            self.assertEqual(json.loads(stored.read_text())["proposal"]["edits"], edits)
        self.assertEqual(result["stop_reason"], "correction_timeout")
        self.assertEqual(result["proposal"]["edits"], edits)
        self.assertEqual(result["requests"], 1)
        self.assertIsNone(result["attempts"][-1]["requests"])
        self.assertEqual(next(responses), "unused")

    def test_truncated_oauth_correction_preserves_last_tested_candidate(self):
        edits = [{"operation": "replace", "path": "example.py", "text": "VALUE = 2\n"}]
        calls = []
        def infer(*_):
            calls.append(1)
            if len(calls) == 1:
                return {"requests": 1, "answer": "first"}
            raise self.flow["DevelopmentDiagnostic"](
                "ChatGPT output truncated (max_output_tokens). No automatic retry.",
                dispatches=1, phase="inference")
        result = self.flow["develop"](self.options(attempts=3), None, infer=infer,
                                      review=lambda *_args, **_kwargs: {
                                          "approval": "reviewed", "proposal": {"edits": edits}},
                                      validate=lambda *_: {"tree": "candidate", "exit_code": 1, "output": "failed"})
        self.assertEqual(result["stop_reason"], "correction_output_length")
        self.assertEqual(result["proposal"]["edits"], edits)
        self.assertEqual(result["requests"], 2)
        self.assertEqual(len(calls), 2)
        self.assertFalse(result["published"])

    def test_partial_edits_and_candidate_amendment(self):
        module = runpy.run_path(str(HERE / "task_proposal.py"))
        files = {"example.py": b"VALUE = 1\n# keep\n", "other.py": b"LIMIT = 1\n"}
        binding = {name: ["version", hashlib.sha256(data).hexdigest()] for name, data in files.items()}
        edits = [{"path": name, "operation": "patch", "hunks": [{"old": text, "new": text.replace("1", "2")}]}
                 for name, text in (("example.py", "VALUE = 1"), ("other.py", "LIMIT = 1"))]
        candidate = module["expand_edits"]({"edits": edits}, files, binding, ())["edits"]
        self.assertEqual(candidate[0]["text"], "VALUE = 2\n# keep\n")
        corrected = module["expand_edits"]({"edits": [{"path": "example.py", "operation": "amend",
            "hunks": [{"old": "VALUE = 2", "new": "VALUE = 3"}]}]}, files, binding, candidate)
        self.assertEqual(corrected["edits"][0]["text"], "VALUE = 3\n# keep\n")
        self.assertEqual(corrected["edits"][1], candidate[1])
        for old in ("does not exist", " "):
            with self.subTest(old=old), self.assertRaisesRegex(ValueError, "missing or ambiguous"):
                module["expand_edits"]({"edits": [{"path": "example.py", "operation": "patch",
                    "hunks": [{"old": old, "new": "X"}]}]}, files, binding, ())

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

    def test_sensitive_feedback_rejected_before_truncation(self):
        report = {"proposal": {"edits": []}}
        with self.assertRaises(ValueError):
            self.flow["feedback_for"](report, {"exit_code": 1,
                                      "output": "-----BEGIN PRIVATE KEY-----" + "x" * 1500})
        report = {"proposal": {"edits": [{"operation": "replace", "path": "example.py",
                                         "text": "-----BEGIN PRIVATE KEY-----"}]}}
        with self.assertRaises(ValueError):
            self.flow["feedback_for"](report, {"exit_code": 1, "output": ""})

    def test_feedback_truncates_serialized_bytes_and_compacts(self):
        for text in ("x" * 3000, "x" * 4097, "é" * 1500):
            with self.subTest(length=len(text)):
                report = {"proposal": {"edits": [{"operation": "replace", "path": "example.py", "text": text}]}}
                value = self.flow["feedback_for"](report, {"exit_code": 1, "output": "é" * 1200})
                self.assertLessEqual(len(value.encode("ascii")), 4096)
                data = json.loads(value)
                self.assertGreaterEqual(len(data["output"]), 300)
                self.assertEqual(data["exit_code"], 1)
                self.assertEqual(data["previous_proposal"]["edits"][0]["path"], "example.py")
                if data.get("proposal_text_omitted"):
                    self.assertNotIn("text", data["previous_proposal"]["edits"][0])

    def test_feedback_preserves_normal_proposal(self):
        report = {"proposal": {"edits": [{"operation": "replace", "path": "example.py", "text": "x" * 3000}]}}
        value = self.flow["feedback_for"](report, {"exit_code": 1, "output": "x" * 1200})
        data = json.loads(value)
        self.assertEqual(data["previous_proposal"], report["proposal"])
        self.assertGreaterEqual(len(data["output"]), 300)
        self.assertLessEqual(len(value.encode("ascii")), 4096)

    @unittest.skipUnless(sys.platform.startswith("linux"), "real stage requires Linux")
    def test_real_stage_process_fails_safely_without_network(self):
        # A real subprocess with deliberately incomplete input, no SDK or auth.
        # Previously stage() failed with NameError before spawning the child.
        with self.assertRaisesRegex(ValueError, "development stage failed"):
            self.flow["stage"]("infer", {}, 5)

    def test_fixed_stage_diagnostics_only(self):
        chat = runpy.run_path(str(HERE / "chatgpt_text.py"))
        for message in ("ChatGPT authentication is missing. Run chatgpt-login.",
                        "ChatGPT quota or rate limit reached."):
            raw = json.dumps({"error": message}).encode()
            self.assertEqual(str(chat["native_failure"](raw)), message)
            with self.assertRaises(self.flow["DevelopmentDiagnostic"]) as error:
                self.flow["stage_result"](raw, 1)
            self.assertEqual(str(error.exception), message)
        raw = b'{"error":"synthetic private error"}'
        self.assertEqual(str(chat["native_failure"](raw)), "ChatGPT operation failed. No automatic retry.")
        with self.assertRaisesRegex(ValueError, "development stage failed"):
            self.flow["stage_result"](raw, 1)
        self.assertEqual(self.flow["stage_result"](b'{"requests":1}', 0), {"requests": 1})

    def test_missing_create_parent_rejected_before_inference(self):
        with self.assertRaisesRegex(self.flow["DevelopmentDiagnostic"], "parent directory must exist"):
            self.flow["develop"](self.options(create=["missing/new.py"]), None,
                                 infer=lambda *_: self.fail("unexpected inference"))

    def test_symlink_tree_rejected_before_inference(self):
        (self.root / "link.py").symlink_to("example.py")
        self.git["git"](self.root, "add", "link.py")
        self.git["git"](self.root, "commit", "-m", "unsupported symlink")
        with self.assertRaisesRegex(self.flow["DevelopmentDiagnostic"], "regular tracked files"):
            self.flow["develop"](self.options(), None,
                                 infer=lambda *_: self.fail("unexpected inference"))


if __name__ == "__main__":
    unittest.main()
