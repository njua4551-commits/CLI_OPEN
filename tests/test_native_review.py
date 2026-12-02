"""Offline N10 identity, approval, failure classification and no-dispatch regressions."""
import json
import os
from pathlib import Path
import runpy
import sqlite3
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
MODULE = runpy.run_path(str(ROOT / "implementacion/supervisor/native_review.py"))
SESSION = "ses_n10_fixture"
APPROVAL = "a" * 64


@unittest.skipUnless(os.name == "posix" and Path("/usr/bin/git").is_file(), "Linux Git fixture")
class NativeReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.primary = self.root / "primary"
        self.primary.mkdir()
        self.worktree = self.root / "worktree"
        self.git(self.primary, "init", "-q")
        self.git(self.primary, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "--allow-empty", "-qm", "fixture")
        self.base = self.git(self.primary, "rev-parse", "HEAD").strip()
        self.git(self.primary, "worktree", "add", "--detach", str(self.worktree), self.base)
        self.db = self.root / "native.sqlite"
        self.db.touch(mode=0o600)
        with sqlite3.connect(self.db) as db:
            db.executescript("""
                CREATE TABLE session_v2(id TEXT PRIMARY KEY, project_id TEXT, directory TEXT,
                    parent_id TEXT, time_updated INTEGER, time_busy INTEGER, time_idle INTEGER,
                    time_suspended INTEGER, time_compacting INTEGER, time_archived INTEGER);
                CREATE TABLE worktree(project_id TEXT, directory TEXT, strategy TEXT,
                    PRIMARY KEY(project_id, directory));
            """)
            db.execute("INSERT INTO session_v2 VALUES(?,?,?,NULL,1,NULL,NULL,NULL,NULL,NULL)",
                       (SESSION, "fixture-project", str(self.worktree)))
            db.execute("INSERT INTO worktree VALUES(?,?,?)",
                       ("fixture-project", str(self.worktree), "git"))

    def git(self, root, *args):
        return subprocess.check_output(["/usr/bin/git", "-C", str(root), *args],
                                       stderr=subprocess.DEVNULL, text=True, timeout=10)

    def plan(self, command=("python3", "-m", "unittest"), **overrides):
        values = dict(root=self.worktree, database=self.db, session_id=SESSION,
                      expected_base=self.base, approval=APPROVAL, command=command, seconds=30)
        values.update(overrides)
        return MODULE["prepare_review"](**values)

    def mutate(self, sql, parameters=()):
        with sqlite3.connect(self.db) as db:
            db.execute(sql, parameters)

    def test_exact_command_and_session_binding(self):
        plan = self.plan()
        self.assertEqual(plan, self.plan())
        self.assertFalse(plan["executed"])
        self.assertFalse(plan["published"])
        self.assertNotEqual(plan["command_approval"], self.plan(("python3", "-V"))["command_approval"])
        self.assertNotEqual(plan["command_approval"], self.plan(seconds=31)["command_approval"])
        self.assertNotEqual(plan["command_approval"], self.plan(approval="b" * 64)["command_approval"])
        for overrides in ({"session_id": "ses_other"}, {"expected_base": "0" * 40},
                          {"root": self.primary}, {"seconds": True}):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                self.plan(**overrides)

    def test_busy_or_unregistered_session_rejected(self):
        self.mutate("UPDATE session_v2 SET time_busy=2")
        with self.assertRaises(ValueError):
            self.plan()
        self.mutate("UPDATE session_v2 SET time_idle=3")
        self.plan()
        self.mutate("DELETE FROM worktree")
        with self.assertRaises(ValueError):
            self.plan()

    def test_wrong_approval_never_calls_validator(self):
        run = MODULE["run_bound_review"]
        with patch.dict(run.__globals__, {"validate_review": lambda *a, **k: self.fail("unexpected validation")}):
            with self.assertRaisesRegex(ValueError, "approval mismatch"):
                run(self.worktree, self.db, SESSION, self.base, {}, APPROVAL,
                    ["python3", "-V"], 30, self.plan()["command_approval"], None)

    def test_stale_binding_after_validation_is_not_success(self):
        run = MODULE["run_bound_review"]
        command = ["python3", "-V"]
        approval = self.plan(command)["command_approval"]

        def changed(*args, **kwargs):
            self.mutate("UPDATE session_v2 SET time_updated=2")
            return {"outcome": "passed", "published": False, "retry_allowed": False}

        with patch.dict(run.__globals__, {"validate_review": changed}):
            with self.assertRaisesRegex(ValueError, "binding changed"):
                run(self.worktree, self.db, SESSION, self.base, {}, APPROVAL, command, 30, approval, None)

    def test_bound_validation_projects_only_evidence(self):
        run = MODULE["run_bound_review"]
        command = ["python3", "-V"]
        approval = self.plan(command)["command_approval"]
        evidence = {"outcome": "passed", "published": False, "retry_allowed": False}
        before = self.git(self.primary, "show-ref")
        with patch.dict(run.__globals__, {"validate_review": lambda *a, **k: evidence}):
            report = run(self.worktree, self.db, SESSION, self.base, {}, APPROVAL, command, 30, approval, None)
        self.assertEqual(report["mode"], "native-worktree-review")
        self.assertTrue(report["executed"])
        self.assertFalse(report["published"])
        self.assertFalse(report["retry_allowed"])
        self.assertEqual(self.git(self.primary, "show-ref"), before)

    @unittest.skipUnless(os.environ.get("CLI_OPEN_TEST_NATIVE_REVIEW_SANDBOX") == "1",
                         "requires an explicitly selected Linux Bubblewrap test")
    def test_bound_validation_executes_exact_candidate_in_sandbox(self):
        supervisor = ROOT / "implementacion/supervisor"
        sandbox = runpy.run_path(str(supervisor / "__main__.py"))["bubblewrap_command"]
        workspace = runpy.run_path(str(supervisor / "workspace.py"))
        git = runpy.run_path(str(supervisor / "workspace_git.py"))
        edits = [
            {"operation": "create", "path": "test_candidate.py",
             "text": "from pathlib import Path\nassert Path('candidate.txt').read_text() == 'approved\\n'\n"},
            {"operation": "create", "path": "candidate.txt", "text": "approved\n"},
        ]
        changes = workspace["review"](self.worktree, edits, sandbox)
        digest = git["approval"](self.worktree, self.base, changes, edits)
        command = ["python3", "-I", "-B", "test_candidate.py"]
        approval = self.plan(command, approval=digest)["command_approval"]
        run = MODULE["run_bound_review"]
        before = self.git(self.primary, "show-ref")
        report = run(self.worktree, self.db, SESSION, self.base, {"edits": edits},
                     digest, command, 30, approval, sandbox)
        self.assertEqual(report["outcome"], "passed")
        self.assertFalse(report["published"])
        self.assertFalse(report["retry_allowed"])
        self.assertFalse((self.worktree / "test_candidate.py").exists())
        self.assertFalse((self.worktree / "candidate.txt").exists())
        self.assertEqual(self.git(self.primary, "show-ref"), before)

    def test_correction_scope_duplicate_and_disclosure(self):
        worker = runpy.run_path(str(ROOT / "implementacion/native-integration/n10/job.py"))
        initial = {"edits": [{"operation": "create", "path": "candidate.py", "text": "old\n"}]}
        corrected = {"edits": [{"operation": "create", "path": "candidate.py", "text": "new\n"}]}
        raw = lambda value: json.dumps(value).encode()
        self.assertEqual(worker["parse_correction"](raw(corrected), initial), corrected)
        with self.assertRaisesRegex(ValueError, "repeated candidate"):
            worker["parse_correction"](raw(initial), initial)
        for edit in ({"operation": "create", "path": "other.py", "text": "new\n"},
                     {"operation": "replace", "path": "candidate.py", "text": "new\n"}):
            with self.assertRaisesRegex(ValueError, "scope"):
                worker["parse_correction"](raw({"edits": [edit]}), initial)
        plan = {"proposal": initial}
        failed = {"outcome": "failed", "feedback_withheld": False, "feedback": '{"exit_code":1}'}
        self.assertIn("untrusted evidence", worker["correction_prompt"](plan, failed))
        self.assertIsNone(worker["correction_prompt"](plan, {**failed, "feedback_withheld": True}))
        self.assertIsNone(worker["correction_prompt"](plan, {**failed, "outcome": "uncertain"}))
        self.assertIsNone(worker["correction_prompt"](plan, {**failed, "feedback": "x" * 17000}))
        first = ("db", 1, 2, "project", "directory", 3, None, None)
        self.assertEqual(worker["stable_identity"](first), worker["stable_identity"](
            (*first[:5], 4, *first[6:])))
        self.assertNotEqual(worker["stable_identity"](first), worker["stable_identity"](
            (*first[:6], 5, 6)))

    def test_exit_classification_and_uncertain_evidence(self):
        classify = MODULE["classify_exit"]
        for code, outcome in [(0, "passed"), (1, "failed"), (124, "failed"),
                              (125, "uncertain"), (126, "uncertain"), (127, "uncertain"),
                              (130, "uncertain"), (-9, "uncertain")]:
            self.assertEqual(classify(code), outcome)
        with self.assertRaises(ValueError):
            classify(True)
        validate = MODULE["validate_review"]
        original_run = runpy.run_path
        result = {"base": self.base, "approval": APPROVAL, "published": False,
                  "tree": "c" * 40, "treeish": "c" * 40, "mode": "validated-candidate",
                  "exit_code": 125}
        def fake(path):
            if Path(path).name == "candidate_validation.py":
                return {"validate": lambda *a: result}
            if Path(path).name == "development_flow.py":
                self.fail("uncertain outcome attempted to generate feedback")
            return original_run(path)
        with patch("runpy.run_path", side_effect=fake):
            report = validate(self.worktree, {}, APPROVAL, ["python3"], 30, None,
                              session_id=SESSION, expected_base=self.base)
            self.assertEqual(report["outcome"], "uncertain")
            self.assertIsNone(report["feedback"])
            self.assertFalse(report["retry_allowed"])
            result["treeish"] = "d" * 40
            with self.assertRaisesRegex(ValueError, "tree evidence"):
                validate(self.worktree, {}, APPROVAL, ["python3"], 30, None,
                         session_id=SESSION, expected_base=self.base)
            with self.assertRaisesRegex(ValueError, "correction dispatch blocked"):
                validate(self.worktree, {}, APPROVAL, ["python3"], 30, None,
                         session_id=SESSION, expected_base=self.base, attempt=2)


if __name__ == "__main__":
    unittest.main()
