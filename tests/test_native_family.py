"""Offline regression fixtures for the N09 family admission candidate."""
import os
from pathlib import Path
import runpy
import sqlite3
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
if os.name == "posix":
    NativeFamily = runpy.run_path(str(ROOT / "implementacion/gateway/native_family.py"))["NativeFamily"]


@unittest.skipUnless(os.name == "posix", "existing ledger requires POSIX file locks")
class NativeFamilyTest(unittest.TestCase):
    def test_family_shares_caps_and_rejects_replay(self):
        scope = "a" * 64
        target = ("fixture", "chat", "b" * 64)
        profile = dict(root="ses_root", location_digest=scope, targets=[target],
                       requests=2, input_bytes=100, output_tokens=20, effects=1, seconds=60)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "task.db"
            with NativeFamily.open(path, **profile, create=True) as family:
                def reserve(key, ancestry=("ses_root",), **change):
                    return family.reserve(ancestry, scope, **dict(
                        dict(target=target, kind="primary", attempt_key=key, size=30, tokens=10), **change))
                first = reserve("c" * 64)
                with self.assertRaisesRegex(ValueError, "unresolved"):
                    reserve("d" * 64)
                self.assertTrue(family.settle(first, validated_usage=(4, 2)))
                family.authorize(("ses_root",), scope, target)
                with self.assertRaisesRegex(ValueError, "duplicate"):
                    reserve("c" * 64)
                with self.assertRaisesRegex(ValueError, "destination"):
                    reserve("d" * 64, target=("other", "chat", "b" * 64))
                with self.assertRaisesRegex(ValueError, "scope"):
                    reserve("d" * 64, ancestry=("ses_other",))
                second = reserve("d" * 64, ancestry=("ses_root","ses_child"), kind="title")
                self.assertTrue(family.settle(second, validated_usage=(2, 1)))
                with self.assertRaisesRegex(ValueError, "exhausted"):
                    family.authorize(("ses_root",), scope, target)
                family.authorize(("ses_root",), scope)
                with self.assertRaisesRegex(ValueError, "exhausted"):
                    reserve("e" * 64)
                effect = family.reserve_effect(("ses_root",), scope, "f" * 64)
                family.settle_effect(effect, completed=True)
                with self.assertRaisesRegex(ValueError, "effect budget"):
                    family.reserve_effect(("ses_root",), scope, "e" * 64)

    def test_nested_ancestry_and_cycles(self):
        scope = "a" * 64
        target = ("fixture", "chat", "b" * 64)
        with tempfile.TemporaryDirectory() as directory:
            with NativeFamily.open(Path(directory) / "task.db", root="ses_root",
                                   location_digest=scope, targets=[target], requests=2,
                                   input_bytes=100, output_tokens=20, effects=2, seconds=60,
                                   create=True) as family:
                ancestry = ["ses_root", "ses_child", "ses_grandchild"]
                receipt = family.reserve(ancestry, scope, target=target, kind="generate",
                                         attempt_key="c" * 64, size=10, tokens=10)
                self.assertEqual(receipt[1], "ses_grandchild")
                self.assertTrue(family.settle(receipt, validated_usage=(2, 1)))
                for invalid in (["ses_root", "ses_child", "ses_root"],
                                ["ses_other", "ses_grandchild"],
                                ["ses_root", *[f"ses_{i}" for i in range(8)]]):
                    with self.assertRaisesRegex(ValueError, "scope"):
                        family.authorize(invalid, scope)
                with self.assertRaisesRegex(ValueError, "scope"):
                    family.authorize(ancestry, "d" * 64)

    def test_restart_retains_uncertain_and_profile(self):
        scope = "a" * 64
        target = ("fixture", "chat", "b" * 64)
        profile = dict(root="ses_root", location_digest=scope, targets=[target],
                       requests=3, input_bytes=100, output_tokens=30, effects=2, seconds=60)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "task.db"
            with NativeFamily.open(path, **profile, create=True) as family:
                family.reserve(("ses_root",), scope, target=target, kind="generate",
                               attempt_key="c" * 64, size=10, tokens=10)
            with NativeFamily.open(path, **profile) as family:
                with self.assertRaisesRegex(ValueError, "unresolved"):
                    family.reserve(("ses_root",), scope, target=target, kind="compaction",
                                   attempt_key="d" * 64, size=10, tokens=10)
            with self.assertRaises(ValueError):
                with NativeFamily.open(path, **dict(profile, effects=3)):
                    pass

    def test_automatic_child_admission_is_durable_and_scope_bound(self):
        scope = "a" * 64
        target = ("fixture", "chat", "b" * 64)
        profile = dict(root="ses_root", location_digest=scope, targets=[target],
                       requests=4, input_bytes=100, output_tokens=40, effects=4,
                       seconds=60, max_inflight=3, max_children=2)
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory) / "task.db"
            with NativeFamily.open(state, **profile, create=True) as family:
                with self.assertRaisesRegex(ValueError, "unregistered"):
                    family.authorize(["ses_root", "ses_unregistered"], scope)
                family.admit_child(["ses_root"], scope, "c" * 64, "ses_first", "1" * 64, ["a" * 64, "1" * 64])
                family.authorize(["ses_root", "ses_first"], scope)
                with self.assertRaisesRegex(ValueError, "scope"):
                    family.admit_child(["ses_root", "ses_first"], scope, "d" * 64, "ses_nested", "2" * 64, ["a" * 64, "2" * 64])
                with self.assertRaisesRegex(ValueError, "duplicate"):
                    family.admit_child(["ses_root"], scope, "c" * 64, "ses_second", "2" * 64, ["a" * 64, "2" * 64])
                with self.assertRaisesRegex(ValueError, "duplicate"):
                    family.admit_child(["ses_root"], scope, "d" * 64, "ses_second", "1" * 64, ["a" * 64, "2" * 64])
                with self.assertRaisesRegex(ValueError, "depth"):
                    family.authorize(["ses_root", "ses_first", "ses_nested"], scope)
            with self.assertRaisesRegex(ValueError, "profile mismatch"):
                with NativeFamily.open(state, **dict(profile, max_children=1)):
                    pass
            with NativeFamily.open(state, **profile) as family:
                with self.assertRaisesRegex(ValueError, "duplicate"):
                    family.admit_child(["ses_root"], scope, "e" * 64, "ses_duplicate", "1" * 64, ["a" * 64, "1" * 64])
                family.admit_child(["ses_root"], scope, "d" * 64, "ses_second", "2" * 64, ["a" * 64, "2" * 64])
                with self.assertRaisesRegex(ValueError, "child limit"):
                    family.admit_child(["ses_root"], scope, "e" * 64, "ses_third", "3" * 64, ["3" * 64])
                def reserve(child, key):
                    return family.reserve(["ses_root", child], scope, target=target,
                                          kind="primary", attempt_key=key * 64, size=30, tokens=10)
                first = reserve("ses_first", "e")
                second = reserve("ses_second", "f")
                family.cancel_family(["ses_root"], scope)
                with self.assertRaisesRegex(ValueError, "closed"):
                    family.authorize(["ses_root"], scope)
                self.assertTrue(family.settle(second, validated_usage=(3, 2)))
                self.assertTrue(family.settle(first, validated_usage=(4, 2)))
            with self.assertRaisesRegex(ValueError, "closed"):
                with NativeFamily.open(state, **profile):
                    pass

    def test_declared_scope_overlap_is_durable_and_siblings_are_independent(self):
        scope = "a" * 64
        target = ("fixture", "chat", "b" * 64)
        profile = dict(root="ses_root", location_digest=scope, targets=[target],
                       requests=4, input_bytes=100, output_tokens=40, effects=4,
                       seconds=60, max_inflight=3, max_children=2)
        ancestry = ["ses_root"]
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory) / "task.db"
            with NativeFamily.open(state, **profile, create=True) as family:
                for bad in (None, [], ["X" * 64], ["1" * 64] * 2, ["1" * 64] * 17):
                    with self.assertRaisesRegex(ValueError, "declared scope"):
                        family.admit_child(ancestry, scope, "c" * 64, "ses_first", "1" * 64, bad)
                family.admit_child(ancestry, scope, "c" * 64, "ses_first", "1" * 64, ["a" * 64, "1" * 64])
            with NativeFamily.open(state, **profile) as family:
                for overlap in (["a" * 64], ["a" * 64, "1" * 64], ["a" * 64, "1" * 64, "3" * 64]):
                    with self.assertRaisesRegex(ValueError, "overlapping"):
                        family.admit_child(ancestry, scope, "d" * 64, "ses_second", "2" * 64, overlap)
                family.admit_child(ancestry, scope, "d" * 64, "ses_second", "2" * 64, ["a" * 64, "2" * 64])

    def test_legacy_child_without_scope_cannot_admit_new_work(self):
        scope = "a" * 64
        target = ("fixture", "chat", "b" * 64)
        profile = dict(root="ses_root", location_digest=scope, targets=[target],
                       requests=4, input_bytes=100, output_tokens=40, effects=4,
                       seconds=60, max_inflight=3, max_children=2)
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory) / "task.db"
            with NativeFamily.open(state, **profile, create=True) as family:
                family.admit_child(["ses_root"], scope, "c" * 64, "ses_first", "1" * 64, ["1" * 64])
            # Model the prior schema with the same durable child identity.
            db = sqlite3.connect(state)
            try:
                with db:
                    db.execute("ALTER TABLE native_family_child RENAME TO scoped_child")
                    db.execute("CREATE TABLE native_family_child (child_id TEXT PRIMARY KEY, admission_key TEXT NOT NULL UNIQUE, task_digest TEXT NOT NULL UNIQUE)")
                    db.execute("INSERT INTO native_family_child SELECT child_id, admission_key, task_digest FROM scoped_child")
                    db.execute("DROP TABLE scoped_child")
            finally:
                db.close()
            with NativeFamily.open(state, **profile) as family:
                family.authorize(["ses_root", "ses_first"], scope)
                with self.assertRaisesRegex(ValueError, "legacy or invalid"):
                    family.admit_child(["ses_root"], scope, "d" * 64, "ses_second", "2" * 64, ["2" * 64])

    def test_invalid_usage_holds_reservation(self):
        scope = "a" * 64
        target = ("fixture", "chat", "b" * 64)
        with tempfile.TemporaryDirectory() as directory:
            with NativeFamily.open(Path(directory) / "task.db", root="ses_root",
                                   location_digest=scope, targets=[target], requests=3,
                                   input_bytes=100, output_tokens=30, effects=2, seconds=60,
                                   create=True) as family:
                receipt = family.reserve(("ses_root",), scope, target=target, kind="primary",
                                         attempt_key="c" * 64, size=10, tokens=10)
                self.assertFalse(family.settle(receipt, validated_usage=(2, 11)))
                with self.assertRaisesRegex(ValueError, "unresolved"):
                    family.reserve_effect(("ses_root",), scope, "d" * 64)


if __name__ == "__main__":
    unittest.main()
