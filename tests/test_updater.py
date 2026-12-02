"""Offline updater policy tests; no public request, clone, install or launch."""
import base64
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
UPDATER = runpy.run_path(str(ROOT / "implementacion/supervisor/updater.py"))
A = "a" * 40
B = "b" * 40
PINS = b'{"fixture":true}\n'


class UpdatePolicy(unittest.TestCase):
    def fixture(self, **overrides):
        paths = []
        jobs = [{"name": name, "status": "completed", "conclusion": "success",
                 "head_sha": B} for name in sorted(UPDATER["JOBS"])]
        responses = {
            "/branches/main": {"commit": {"sha": B}},
            "/compare/" + A + "..." + B: {"status": "ahead", "behind_by": 0,
                                           "merge_base_commit": {"sha": A}},
            "/contents/implementacion/pins.json?ref=" + B: {
                "encoding": "base64", "content": base64.b64encode(PINS).decode()},
            "/actions/workflows/tests.yml/runs?branch=main&event=push&head_sha=" + B + "&per_page=10": {
                "workflow_runs": [{"head_sha": B, "head_branch": "main", "event": "push", "id": 42,
                                   "status": "completed", "conclusion": "success"}]},
            "/actions/runs/42/jobs?filter=latest&per_page=100": {"total_count": len(jobs), "jobs": jobs},
        }
        responses.update(overrides)
        def get(path):
            paths.append(path)
            return responses[path]
        return responses, get, paths

    def test_exact_main_same_pins_and_all_jobs(self):
        _, get, paths = self.fixture()
        r = UPDATER["evaluate"](A, PINS, True, get)
        self.assertEqual((r["status"], r["target"], r["ci"]), ("available", B, "success"))
        self.assertFalse(r["install"])
        self.assertEqual(len(paths), 5)

    def test_current_dirty_diverged_and_pin_change_never_reach_jobs(self):
        for status, clean, mutate in (
            ("current", True, lambda d: d["/branches/main"]["commit"].update(sha=A)),
            ("dirty", False, lambda d: None),
            ("diverged", True, lambda d: d["/compare/" + A + "..." + B].update(status="diverged")),
            ("pin-change", True, lambda d: d["/contents/implementacion/pins.json?ref=" + B].update(content="e30=")),
        ):
            responses, get, paths = self.fixture()
            mutate(responses)
            r = UPDATER["evaluate"](A, PINS, clean, get)
            self.assertEqual(r["status"], status)
            self.assertFalse(any("/actions/" in p for p in paths))

    def test_pending_failed_missing_or_wrong_sha_jobs_not_available(self):
        key = "/actions/workflows/tests.yml/runs?branch=main&event=push&head_sha=" + B + "&per_page=10"
        jobs = "/actions/runs/42/jobs?filter=latest&per_page=100"
        for mutate, expected in (
            (lambda d: d[key]["workflow_runs"].clear(), "ci-pending"),
            (lambda d: d[key]["workflow_runs"][0].update(status="in_progress"), "ci-pending"),
            (lambda d: d[key]["workflow_runs"][0].update(conclusion="failure"), "ci-failed"),
            (lambda d: d[jobs]["jobs"][0].update(head_sha=A), "ci-failed"),
            (lambda d: d[jobs]["jobs"][0].update(conclusion="cancelled"), "ci-failed"),
            (lambda d: d[jobs]["jobs"].pop(), "ci-failed"),
        ):
            responses, get, _ = self.fixture()
            mutate(responses)
            self.assertEqual(UPDATER["evaluate"](A, PINS, True, get)["status"], expected)

    def test_prepare_denies_unreviewed_exact_target_without_clone(self):
        with patch.dict(UPDATER["prepare"].__globals__, {
            "check": lambda root: {"status": "ci-pending", "target": B},
        }):
            with self.assertRaises(ValueError):
                UPDATER["prepare"](ROOT, B)
        with self.assertRaises(ValueError):
            UPDATER["prepare"](ROOT, "--upload-pack=bad")

