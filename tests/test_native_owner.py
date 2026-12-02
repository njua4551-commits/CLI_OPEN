"""Exercise the real private N09 owner and SQLite ledger without inference."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

OWNER = Path(__file__).resolve().parents[1] / "implementacion/gateway/native_owner.py"
SCOPE = "a" * 64
TARGET = ["fixture", "chat", "b" * 64]


@unittest.skipUnless(os.name == "posix", "existing ledger requires POSIX locking")
class NativeOwnerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.state = Path(self.tmp.name) / "family.db"
        self.profile = dict(root="ses_root", location_digest=SCOPE, targets=[TARGET],
                            requests=2, input_bytes=100, output_tokens=20,
                            effects=1, seconds=60, create=True)

    def start(self, create=True):
        child = subprocess.Popen([sys.executable, "-I", "-B", str(OWNER),
                                  "--state", str(self.state)], stdin=subprocess.PIPE,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.addCleanup(self.stop, child)
        self.assertEqual(self.call(child, 0, "open", profile=dict(self.profile, create=create)),
                         {"seq": 0, "ok": True})
        return child

    def stop(self, child):
        if child.poll() is None:
            child.kill()
        child.wait(timeout=5)
        for stream in (child.stdin, child.stdout, child.stderr):
            stream.close()

    def call(self, child, seq, op, **kwargs):
        child.stdin.write((json.dumps(dict(seq=seq, op=op, **kwargs)) + "\n").encode())
        child.stdin.flush()
        return json.loads(child.stdout.readline())

    def reserve(self, child, seq, key="c", **change):
        data = dict(ancestry=["ses_root"], location_digest=SCOPE, target=TARGET,
                    kind="primary", attempt_key=key * 64, size=30, tokens=10)
        return self.call(child, seq, "reserve_request", **dict(data, **change))

    def test_preflight_scope_and_target_are_read_only_and_fail_closed(self):
        child = self.start()
        scope = dict(ancestry=["ses_root"], location_digest=SCOPE)
        self.assertTrue(self.call(child, 1, "check_scope", **scope)["ok"])
        self.assertFalse(self.call(child, 2, "check_scope", **dict(scope, ancestry=["ses_other"]))["ok"])
        self.assertFalse(self.call(child, 3, "check_target", **scope, target=None)["ok"])
        self.assertFalse(self.call(child, 4, "check_target", **scope, target=["fixture", "other", TARGET[2]])["ok"])
        self.assertTrue(self.call(child, 5, "check_target", **scope, target=TARGET)["ok"])
        self.assertTrue(self.reserve(child, 6)["ok"])
        self.assertFalse(self.call(child, 7, "check_scope", **scope)["ok"])
        self.assertEqual(self.call(child, 8, "settle_request", receipt=6, usage=None)["error"], "uncertain")
        self.assertFalse(self.call(child, 9, "check_target", **scope, target=TARGET)["ok"])

    def test_shared_caps_and_effects(self):
        child = self.start()
        self.assertFalse(self.reserve(child, 1, target=["other", *TARGET[1:]])["ok"])
        self.assertEqual(self.reserve(child, 2)["receipt"], 2)
        self.assertFalse(self.reserve(child, 3, key="d")["ok"])
        self.assertTrue(self.call(child, 4, "settle_request", receipt=2, usage=[4, 2])["ok"])
        self.assertFalse(self.reserve(child, 5)["ok"])
        self.assertEqual(self.reserve(child, 6, key="d", kind="title",
                                      ancestry=["ses_root", "ses_child"])["receipt"], 6)
        self.assertTrue(self.call(child, 7, "settle_request", receipt=6, usage=[2, 1])["ok"])
        self.assertFalse(self.reserve(child, 8, key="e")["ok"])
        effect = dict(ancestry=["ses_root"], location_digest=SCOPE, effect_key="f" * 64)
        self.assertEqual(self.call(child, 9, "reserve_effect", **effect)["receipt"], 9)
        self.assertTrue(self.call(child, 10, "settle_effect", receipt=9, completed=True)["ok"])
        self.assertFalse(self.call(child, 11, "reserve_effect", **dict(effect, effect_key="e" * 64))["ok"])
        self.assertTrue(self.call(child, 12, "close")["ok"])
        self.assertEqual(child.wait(timeout=5), 0)

    def test_target_preflight_denies_exhausted_request_budget(self):
        self.profile["requests"] = 1
        child = self.start()
        scope = dict(ancestry=["ses_root"], location_digest=SCOPE)
        self.assertTrue(self.call(child, 1, "check_target", **scope, target=TARGET)["ok"])
        self.assertEqual(self.reserve(child, 2)["receipt"], 2)
        self.assertTrue(self.call(child, 3, "settle_request", receipt=2, usage=[4, 2])["ok"])
        self.assertEqual(self.call(child, 4, "check_target", **scope, target=TARGET),
                         {"seq": 4, "ok": False, "error": "admission_denied"})
        self.assertTrue(self.call(child, 5, "check_scope", **scope)["ok"])

    def test_eof_and_restart_fail_closed(self):
        child = self.start()
        self.assertTrue(self.reserve(child, 1)["ok"])
        child.stdin.close()
        self.assertNotEqual(child.wait(timeout=5), 0)
        reopened = self.start(create=False)
        self.assertFalse(self.reserve(reopened, 1, key="d")["ok"])

    def test_mismatched_receipt_and_restart(self):
        child = self.start()
        self.assertTrue(self.reserve(child, 1)["ok"])
        child.stdin.write(b'{"seq":2,"op":"settle_request","receipt":99,"usage":[1,1]}\n')
        child.stdin.flush()
        self.assertEqual(child.stdout.readline(), b"")
        self.assertNotEqual(child.wait(timeout=5), 0)
        reopened = self.start(create=False)
        self.assertFalse(self.reserve(reopened, 1, key="d")["ok"])

    def test_invalid_usage_blocks_future_admission(self):
        child = self.start()
        self.assertTrue(self.reserve(child, 1)["ok"])
        self.assertEqual(self.call(child, 2, "settle_request", receipt=1, usage=[1, 11])["error"],
                         "uncertain")
        self.assertFalse(self.reserve(child, 3, key="d")["ok"])

    def test_duplicate_json_key_stops_owner(self):
        child = self.start()
        child.stdin.write(b'{"seq":1,"seq":2,"op":"close"}\n')
        child.stdin.flush()
        self.assertEqual(child.stdout.readline(), b"")
        self.assertNotEqual(child.wait(timeout=5), 0)

    def test_bounded_parallel_receipts_and_aggregate_caps(self):
        self.profile.update(max_inflight=3, effects=2)
        child = self.start()
        self.assertEqual(self.reserve(child, 1)["receipt"], 1)
        self.assertEqual(self.reserve(child, 2, key="d", kind="title",
                                      ancestry=["ses_root", "ses_child"])["receipt"], 2)
        effect = dict(ancestry=["ses_root"], location_digest=SCOPE, effect_key="f" * 64)
        self.assertEqual(self.call(child, 3, "reserve_effect", **effect)["receipt"], 3)
        self.assertEqual(self.call(child, 4, "reserve_effect", **dict(effect, effect_key="e" * 64))["error"],
                         "operation_pending")
        self.assertTrue(self.call(child, 5, "settle_request", receipt=2, usage=[2, 1])["ok"])
        self.assertFalse(self.reserve(child, 6, key="e")["ok"])
        self.assertTrue(self.call(child, 7, "settle_effect", receipt=3, completed=True)["ok"])
        self.assertTrue(self.call(child, 8, "settle_request", receipt=1, usage=[3, 2])["ok"])
        self.assertTrue(self.call(child, 9, "close")["ok"])
        self.assertEqual(child.wait(timeout=5), 0)

    def test_parallel_uncertainty_blocks_new_admission_and_survives_restart(self):
        self.profile.update(max_inflight=3, effects=2)
        child = self.start()
        self.assertTrue(self.reserve(child, 1)["ok"])
        self.assertTrue(self.reserve(child, 2, key="d")["ok"])
        self.assertEqual(self.call(child, 3, "settle_request", receipt=1, usage=None)["error"],
                         "uncertain")
        effect = dict(ancestry=["ses_root"], location_digest=SCOPE, effect_key="f" * 64)
        self.assertFalse(self.call(child, 4, "reserve_effect", **effect)["ok"])
        self.assertTrue(self.call(child, 5, "settle_request", receipt=2, usage=[2, 1])["ok"])
        self.assertTrue(self.call(child, 6, "close")["ok"])
        self.assertEqual(child.wait(timeout=5), 0)
        reopened = self.start(create=False)
        self.assertFalse(self.call(reopened, 1, "reserve_effect", **effect)["ok"])

    def test_automatic_children_share_owner_and_cancellation_closes_admission(self):
        self.profile.update(max_inflight=3, max_children=2, effects=4)
        child = self.start()
        scope = dict(ancestry=["ses_root"], location_digest=SCOPE)
        self.assertFalse(self.reserve(child, 1, ancestry=["ses_root", "ses_unregistered"])["ok"])
        for seq, key, name in ((2, "a", "ses_a"), (3, "b", "ses_b")):
            self.assertTrue(self.call(child, seq, "admit_child", **scope,
                                      admission_key=key * 64, child_id=name, task_digest=key * 64,
                                      scope_chain=[key * 64])["ok"])
        self.assertFalse(self.call(child, 4, "admit_child", **scope,
                                   admission_key="c" * 64, child_id="ses_c", task_digest="c" * 64,
                                   scope_chain=["c" * 64])["ok"])
        self.assertEqual(self.reserve(child, 5, key="d", ancestry=["ses_root", "ses_a"])["receipt"], 5)
        self.assertEqual(self.reserve(child, 6, key="e", ancestry=["ses_root", "ses_b"])["receipt"], 6)
        self.assertTrue(self.call(child, 7, "cancel_family", **scope)["ok"])
        self.assertFalse(self.reserve(child, 8, key="f")["ok"])
        self.assertTrue(self.call(child, 9, "settle_request", receipt=6, usage=[2, 1])["ok"])
        self.assertTrue(self.call(child, 10, "settle_request", receipt=5, usage=[2, 1])["ok"])
        self.assertTrue(self.call(child, 11, "close")["ok"])
        self.assertEqual(child.wait(timeout=5), 0)
        reopened = subprocess.run([sys.executable, "-I", "-B", str(OWNER),
                                   "--state", str(self.state)],
                                  input=(json.dumps(dict(seq=0, op="open",
                                         profile=dict(self.profile, create=False))) + "\n").encode(),
                                  capture_output=True, timeout=5)
        self.assertNotEqual(reopened.returncode, 0)
        self.assertEqual(reopened.stdout, b"")

    def test_parallel_eof_holds_every_receipt(self):
        self.profile.update(max_inflight=3, effects=2)
        child = self.start()
        self.assertTrue(self.reserve(child, 1)["ok"])
        self.assertTrue(self.call(child, 2, "reserve_effect", ancestry=["ses_root"],
                                  location_digest=SCOPE, effect_key="f" * 64)["ok"])
        child.stdin.close()
        self.assertNotEqual(child.wait(timeout=5), 0)
        import sqlite3
        with sqlite3.connect(self.state) as db:
            self.assertEqual(db.execute("SELECT status FROM operation").fetchall(), [("uncertain",)])
            self.assertEqual(db.execute("SELECT status FROM native_family_effect").fetchall(), [("uncertain",)])


if __name__ == "__main__":
    unittest.main()
