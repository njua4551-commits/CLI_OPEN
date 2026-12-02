"""Pinned SDK source checks; no SDK installation or provider required."""
import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CHECK = runpy.run_path(str(ROOT / "implementacion/supervisor/runtime_integrity.py"))["sdk_source_reason"]

@unittest.skipUnless(Path("/usr/bin/git").is_file(), "requires system git")
class RuntimeIntegrityTest(unittest.TestCase):
    def test_checkout_drift_detected(self):
        with tempfile.TemporaryDirectory() as directory:
            sdk = Path(directory).resolve()
            def git(*args):
                return subprocess.check_output(["/usr/bin/git", "-C", str(sdk), *args],
                                               stderr=subprocess.DEVNULL).decode().strip()
            git("init", "-q")
            (sdk / "bun.lock").write_text("fixture")
            (sdk / "source.ts").write_text("export const value=1")
            git("add", ".")
            git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                "commit", "-qm", "fixture")
            (sdk / "packages/sdk/node_modules/effect").mkdir(parents=True)
            pins = {"sdk_revision": git("rev-parse", "HEAD"), "sdk_lock_git_hash": git("hash-object", "bun.lock")}
            self.assertIsNone(CHECK(sdk, pins))
            (sdk / "source.ts").write_text("export const value=2")
            self.assertIsNotNone(CHECK(sdk, pins))
            git("checkout", "--", "source.ts")
            (sdk / "bun.lock").write_text("changed")
            self.assertIsNotNone(CHECK(sdk, pins))
            git("checkout", "--", "bun.lock")
            self.assertIsNotNone(CHECK(sdk, {**pins, "sdk_revision": "0" * 40}))

    def test_symlink_has_distinct_diagnostic(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            sdk = root / "real"
            (sdk / "packages/sdk/node_modules/effect").mkdir(parents=True)
            (sdk / ".git").mkdir()
            alias = root / "alias"
            alias.symlink_to(sdk, target_is_directory=True)
            self.assertIn("not canonical", CHECK(alias, {}))


class NativeRuntimeReferenceTest(unittest.TestCase):
    def test_reports_pin_not_path_version(self):
        reference = runpy.run_path(str(ROOT / "implementacion/supervisor/runtime_integrity.py"))["native_runtime_reference"]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pins = {"opencode": {"relative": "opencode/bin/opencode",
                                "url": "https://github.com/anomalyco/opencode/releases/download/v2.3.2/opencode.tar.gz"},
                    "sdk_revision": "a" * 40, "sdk_lock_git_hash": "b" * 40}
            selected = root / ".fase1/opencode/bin/opencode"
            selected.parent.mkdir(parents=True)
            selected.touch()
            other = root / "opencode"
            other.touch()
            report = reference(root, pins, other)
            self.assertEqual(report["release_tag_expected"], "v2.3.2")
            self.assertEqual(report["sdk_revision_expected"], "a" * 40)
            self.assertEqual(report["launcher_binary"], ".fase1/opencode/bin/opencode")
            self.assertEqual(report["path_binary_relation"], "different")
            self.assertFalse(report["path_binary_executed"])
            self.assertEqual(reference(root, pins, selected)["path_binary_relation"], "same")
            self.assertEqual(reference(root, pins)["path_binary_relation"], "unavailable")
            self.assertEqual(reference(root, pins, root / "missing")["path_binary_relation"], "unresolved")
