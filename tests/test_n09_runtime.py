"""Offline tests for exact-source N09 preparation and private profile parsing."""
import json
import os
from pathlib import Path
import runpy
import signal
import sys
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = runpy.run_path(str(ROOT / "implementacion/native-integration/n09/runtime.py"))


@unittest.skipUnless(os.name == "posix" and Path("/usr/bin/git").exists(), "POSIX Git fixture")
class NativeRuntimeTest(unittest.TestCase):
    def test_frozen_install_exposes_pinned_bun_to_postinstall(self):
        prepare = RUNTIME["prepare"]
        with tempfile.TemporaryDirectory() as tmp:
            candidate = Path(tmp)
            bun = candidate / "tools" / "bun"
            verify = Mock()
            with patch.dict(prepare.__globals__, BUN=bun, CANDIDATE=candidate,
                            check_platform=Mock(), check_base=Mock(), git=Mock(return_value=b""),
                            verify_tree=verify), patch.object(subprocess, "run") as install:
                prepare()
                install.assert_not_called()
                verify.reset_mock()
                prepare(install_dependencies=True)
                install.assert_called_once_with(
                    [str(bun), "install", "--frozen-lockfile"], cwd=candidate,
                    env={"PATH": os.pathsep.join((str(bun.parent), "/usr/bin", "/bin")),
                         "HOME": os.environ["HOME"]},
                    check=True, timeout=600,
                )
                self.assertEqual(verify.call_count, 2)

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

    @unittest.skipUnless(sys.platform == "linux" and hasattr(os, "pidfd_open")
                         and hasattr(signal, "pidfd_send_signal"), "Linux pidfd fixture")
    def test_governed_native_deadline_reaps_owned_child(self):
        with tempfile.TemporaryDirectory() as tmp:
            pidfile = Path(tmp) / "child.pid"
            runtime_path = ROOT / "implementacion/native-integration/n09/runtime.py"
            child_code = ("import os,time,pathlib; pathlib.Path(" + repr(str(pidfile)) +
                          ").write_text(str(os.getpid())); time.sleep(30)")
            code = (
                "import os,runpy,sys\n"
                f"runtime=runpy.run_path({str(runtime_path)!r})\n"
                f"try:\n runtime['governed_run']([sys.executable,'-I','-B','-c',{child_code!r}],"
                f"cwd={tmp!r},env={{'PATH':'/usr/bin:/bin','CLI_OPEN_TASK_RSS_BYTES':'536870912'}},seconds=1)\n"
                "except ValueError as error:\n print(str(error)); sys.exit(7)\n"
            )
            result = subprocess.run([sys.executable, "-I", "-B", "-c", code],
                                    capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 7, result.stderr)
            self.assertIn("deadline reached", result.stdout)
            self.assertIn("N09 resources:", result.stderr)
            pid = int(pidfile.read_text())
            self.assertFalse(Path(f"/proc/{pid}").exists())


if __name__ == "__main__":
    unittest.main()
