"""Regression: the persisted task binding must accept only a fresh narrowed read profile."""
import json
import os
from pathlib import Path
import runpy
import sqlite3
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(os.name == "posix", "private POSIX task ledger")
class NarrowedBindingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.ledger = runpy.run_path(str(ROOT / "implementacion/gateway/task_ledger.py"))["Ledger"]
        self.binding = dict(source="/fixture/project", source_directory=[1, 2],
                            source_version="fixture", source_digest="a" * 64,
                            workspace_directory=["/fixture/workspace", 1, 3],
                            native_database=["/fixture/native.sqlite", 1, 4],
                            policy="b" * 64, scope="project:read", recovery_key="fixture",
                            resource_mode="enforce", prompt_sha256="c" * 64)

    def open(self, path, binding, *, create=True, model="fixture"):
        return self.ledger.open(path, "fixture", (4, 131072, 4096, model, 8099), 60,
                                create=create, owner=("ses_fixture", "wrk_fixture"),
                                credential=b"fixture", binding=binding)

    def test_accepted_subsets_are_persisted_without_widening(self):
        for index, tools in enumerate((["read"], ["glob", "read"], ["grep", "read"],
                                      ["glob", "grep", "read"])):
            path = self.root / f"task-{index}.sqlite"
            binding = dict(self.binding, allowed_tools=tools)
            with self.open(path, binding):
                with sqlite3.connect(path) as db:
                    observed = json.loads(db.execute("SELECT binding FROM task_owner").fetchone()[0])
                    self.assertEqual(observed, binding)
            with self.assertRaisesRegex(ValueError, "fresh user-instruction|narrowed project"):
                with self.open(path, binding, create=False):
                    self.fail("narrowed binding must not recover")

    def test_unknown_duplicate_and_out_of_scope_tools_fail_before_creation(self):
        cases = (
            {"allowed_tools": ["read", "shell"]},
            {"allowed_tools": ["read", "read"]},
            {"allowed_tools": ["grep"]},
            {"allowed_tools": "read"},
            {"allowed_tools": ["read", "skill"]},
            {"allowed_tools": ["read"], "scope": "read:input.txt"},
            {"allowed_tools": ["read"], "resource_mode": "advisory"},
            {"allowed_tools": ["read"], "remote_url": "https://example.invalid"},
            {"allowed_tools": ["read"], "read_batch": True},
            {"allowed_tools": ["read"], "delegation": {"mode": "auto", "instructions_sha256": "d" * 64}},
        )
        for index, changed in enumerate(cases):
            with self.subTest(changed=changed):
                path = self.root / f"denied-{index}.sqlite"
                with self.assertRaises(ValueError):
                    with self.open(path, {**self.binding, **changed}):
                        self.fail("invalid binding admitted")
                self.assertFalse(path.exists())

    def test_selected_responses_skill_can_remain_in_narrowed_profile(self):
        path = self.root / "skill.sqlite"
        binding = dict(self.binding, allowed_tools=["read", "skill"], skills_sha256="d" * 64)
        with self.open(path, binding, model="fixture|responses"):
            with sqlite3.connect(path) as db:
                self.assertEqual(json.loads(db.execute("SELECT binding FROM task_owner").fetchone()[0]), binding)


if __name__ == "__main__":
    unittest.main()
