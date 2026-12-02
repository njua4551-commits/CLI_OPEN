"""Offline tests for exact-source N09 preparation and private profile parsing."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = runpy.run_path(str(ROOT / "implementacion/native-integration/n09/runtime.py"))


@unittest.skipUnless(os.name == "posix" and Path("/usr/bin/git").exists(), "POSIX Git fixture")
class NativeRuntimeTest(unittest.TestCase):
    def test_expected_tree_rejects_other_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            sdk = root / "sdk"
            sdk.mkdir()
            def git(*args):
                return subprocess.check_output(["/usr/bin/git", "-C", str(sdk), *args],
                                               stderr=subprocess.DEVNULL).decode().strip()
            git("init")
            git("config", "user.name", "Fixture")
            git("config", "user.email", "fixture@example.invalid")
            (sdk / "bun.lock").write_text("locked\n")
            (sdk / "source.ts").write_text("original\n")
            git("add", ".")
            git("commit", "-m", "fixture")
            pins = {"sdk_revision": git("rev-parse", "HEAD"),
                    "sdk_lock_git_hash": git("hash-object", "bun.lock")}
            patch = root / "test.patch"
            patch.write_text("diff --git a/source.ts b/source.ts\n--- a/source.ts\n+++ b/source.ts\n"
                             "@@ -1 +1 @@\n-original\n+changed\n")
            git("apply", str(patch))
            RUNTIME["verify_tree"](sdk, pins, (patch,))
            (sdk / "source.ts").write_text("unexpected\n")
            with self.assertRaises((ValueError, subprocess.SubprocessError)):
                RUNTIME["verify_tree"](sdk, pins, (patch,))
            (sdk / "source.ts").write_text("changed\n")
            (sdk / "untracked.ts").write_text("unexpected\n")
            with self.assertRaises(ValueError):
                RUNTIME["verify_tree"](sdk, pins, (patch,))

    def test_private_profile_rejects_broad_access_and_duplicate_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp).resolve() / "profile.json"
            path.write_text(json.dumps({"state": "/private/state.db", "profile": {"root": "ses_fixture"}}))
            path.chmod(0o600)
            _, result = RUNTIME["read_profile"](path)
            self.assertEqual(result["profile"]["root"], "ses_fixture")
            path.chmod(0o644)
            with self.assertRaises(ValueError):
                RUNTIME["read_profile"](path)
            path.chmod(0o600)
            path.write_text('{"state":"a","state":"b","profile":{}}')
            with self.assertRaises(ValueError):
                RUNTIME["read_profile"](path)


if __name__ == "__main__":
    unittest.main()
