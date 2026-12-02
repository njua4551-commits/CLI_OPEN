"""N14 private completion receipts: observed transport is not native confirmation."""
from pathlib import Path
import runpy
import unittest

validate = runpy.run_path(str(Path(__file__).resolve().parents[1] /
    "implementacion/supervisor/native_interactive.py"))["validate_account_completion"]

class NativeAccountCompletionTests(unittest.TestCase):
    def test_confirmed_native_text(self):
        report = dict(scope="account-text", closed=True, blocked=False, pending=False,
                      requests=2, settledRequests=2, turns=2,
                      nativeConfirmationRequired=True, nativeConfirmedTurns=2,
                      nativeConfirmationPending=False)
        validate(report, require_native=True)
        for changes in (dict(blocked=True), dict(pending=True), dict(settledRequests=1),
                        dict(nativeConfirmedTurns=1), dict(nativeConfirmationPending=True),
                        dict(nativeConfirmationRequired=False), dict(requests=True)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate({**report, **changes}, require_native=True)

    def test_existing_specialized_tool_route_does_not_claim_native_text_confirmation(self):
        report = dict(scope="account-text", closed=True, blocked=False, pending=False,
                      requests=2, settledRequests=2, turns=1,
                      nativeConfirmationRequired=False, nativeConfirmedTurns=0,
                      nativeConfirmationPending=False)
        validate(report, require_native=False)
        with self.assertRaises(ValueError):
            validate(report, require_native=True)
