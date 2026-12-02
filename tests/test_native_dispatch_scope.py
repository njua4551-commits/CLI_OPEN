"""Offline regression of the trusted N09 scope adapter; no provider I/O."""
import runpy
from pathlib import Path
import unittest
from unittest.mock import Mock

NativeFamily = runpy.run_path(str(Path(__file__).resolve().parents[1] /
    "implementacion/gateway/native_family.py"))["NativeFamily"]


class NativeDispatchTest(unittest.TestCase):
    def setUp(self):
        self.ledger = Mock()
        self.ledger.native_reserve.return_value = 1
        self.ledger.native_settle.side_effect = lambda *args: args[-1] is not None
        self.target = ("provider", "model", "a" * 64)
        self.family = NativeFamily(self.ledger, "ses_root", "b" * 64, {self.target}, 2)

    def dispatch(self):
        return self.family.dispatch(["ses_root"], "b" * 64, target=self.target,
            kind="primary", attempt_key="c" * 64, size=10, tokens=20)

    def test_snapshot(self):
        with self.dispatch() as terminal:
            usage = [3, 4]
            terminal(usage)
            usage[1] = 99
        self.assertEqual(self.ledger.native_settle.call_args.args[-1], (3, 4))

    def test_missing_terminal(self):
        with self.assertRaises(ValueError):
            with self.dispatch():
                pass
        self.assertIsNone(self.ledger.native_settle.call_args.args[-1])

    def test_caught_duplicate(self):
        with self.assertRaises(ValueError):
            with self.dispatch() as terminal:
                terminal([3, 4])
                with self.assertRaises(ValueError):
                    terminal([3, 4])
        self.assertIsNone(self.ledger.native_settle.call_args.args[-1])

    def test_exception(self):
        with self.assertRaises(RuntimeError):
            with self.dispatch():
                raise RuntimeError("synthetic cancellation")
        self.assertIsNone(self.ledger.native_settle.call_args.args[-1])


if __name__ == "__main__":
    unittest.main()
