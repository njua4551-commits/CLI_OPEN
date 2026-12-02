"""N15 policy regressions. No model, login, network, or real release launch."""
from contextlib import contextmanager
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import runpy
import stat
import subprocess
import sys
import tarfile
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SUPERVISOR = ROOT / "implementacion" / "supervisor"
POLICY = runpy.run_path(str(SUPERVISOR / "platform_policy.py"))


def fixture_asset(path, member):
    return (path.name, path.stat().st_size,
            hashlib.sha256(path.read_bytes()).hexdigest(), member)


class PlatformPolicyTests(unittest.TestCase):
    def test_platform_selection_and_no_supervision_by_detection(self):
        cases = (
            ("Linux", "x86_64", "6.12", {}, "linux", "x86_64", True),
            ("Linux", "aarch64", "6.12", {}, "linux", "arm64", False),
            ("Linux", "x86_64", "5.15.90-microsoft-standard-WSL2", {}, "wsl", "x86_64", False),
            ("Linux", "x86_64", "6.12", {"WSL_INTEROP": "present"}, "wsl", "x86_64", False),
            ("Windows", "AMD64", "10", {}, "windows", "x86_64", False),
            ("Windows", "ARM64", "10", {}, "windows", "arm64", False),
            ("Darwin", "arm64", "24.0", {}, "macos", "arm64", False),
            ("Darwin", "x86_64", "24.0", {}, "macos", "x86_64", False),
            ("FreeBSD", "x86_64", "14", {}, "unknown", "x86_64", False),
        )
        for system, machine, release, env, family, arch, supervised in cases:
            with self.subTest(system=system, machine=machine, release=release, env=env):
                result = POLICY["classify"](system, machine, release, env)
                self.assertEqual(result["family"], family)
                self.assertEqual(result["architecture"], arch)
                self.assertIs(result["supervised_candidate"], supervised)
                asset = POLICY["release_asset"](result)
                if family == "unknown":
                    self.assertIsNone(asset)
                else:
                    self.assertEqual(len(asset[2]), 64)
                    self.assertEqual(asset[3], "opencode.exe" if family == "windows" else "opencode")
        pinned = json.loads((ROOT / "implementacion/pins.json").read_text())
        self.assertEqual(POLICY["REVISION"], pinned["sdk_revision"])
        linux = POLICY["ASSETS"][("linux", "x86_64")]
        self.assertEqual(linux[1:3], (pinned["opencode"]["archive_size"], pinned["opencode"]["archive_sha"]))

    def test_effective_linux_cgroup_capacity_walks_ancestors(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            child = root / "user" / "task"
            child.mkdir(parents=True)
            for node, cpu, limit, used in (
                (root, "max 100000", "max", "0"),
                (child.parent, "200000 100000", "1000", "700"),
                (child, "100000 100000", "800", "200"),
            ):
                (node / "cpu.max").write_text(cpu, encoding="ascii")
                (node / "memory.max").write_text(limit, encoding="ascii")
                (node / "memory.current").write_text(used, encoding="ascii")
            self.assertEqual(POLICY["linux_capacity"](8, 2000, root=root, membership="/user/task"), (1, 300))
            self.assertEqual(POLICY["linux_capacity"](8, 100, root=root, membership="/user/task"), (1, 100))
            self.assertEqual(POLICY["linux_capacity"](8, None, root=root, membership="/user/task"), (1, 300))
            self.assertEqual(POLICY["linux_capacity"](8, 2000, root=root, membership="/../outside"), (8, 2000))

    def test_no_supervised_option_may_fall_back_to_ordinary(self):
        defaults = SimpleNamespace(command="tui", project=ROOT, session_id=None,
                                   native_only=False, native_release_archive=None,
                                   native_budget_profile=None, native_selected_skill=[],
                                   native_account_composer=False, native_code_mode=False)
        for change in ({"native_budget_profile": Path("budget.json")}, {"native_selected_skill": ["skill.md"]},
                       {"native_account_composer": True}, {"native_code_mode": True}, {"unknown_option": True}):
            self.assertFalse(POLICY["ordinary_options"](SimpleNamespace(**{**vars(defaults), **change}), defaults))
        self.assertTrue(POLICY["ordinary_options"](SimpleNamespace(**{
            **vars(defaults), "native_only": True, "native_release_archive": Path("release.zip"),
            "session_id": "ses_fixture"}), defaults))

    def test_diagnostics_and_blocking_on_actual_host(self):
        result = subprocess.run([sys.executable, "-I", "-B", str(SUPERVISOR), "doctor", "--check"],
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        host = report["platform_policy"]
        self.assertEqual(host["family"], POLICY["current"]()["family"])
        self.assertEqual(host["resources"]["limits_enforced"], False)
        self.assertGreaterEqual(host["resources"]["cpus"], 1)
        self.assertFalse(report["isolation"]["verified"])
        if not host["supervised_candidate"]:
            self.assertFalse(report["checks"]["ready_for_integration_tests"])
            for args in (("n09-prepare",), ("tui", "--native-budget-profile", "missing.json"),
                         ("tui", "--native-code-mode"), ("qualify-linux",)):
                denied = subprocess.run([sys.executable, "-I", "-B", str(SUPERVISOR), *args],
                                        capture_output=True, text=True, timeout=15)
                self.assertEqual(denied.returncode, 1, denied.stderr)
                self.assertIn("BLOCKED", denied.stderr)

    @unittest.skipUnless(platform.system() == "Linux", "WSL hint is a Linux restriction")
    def test_wsl_hint_rejects_supervised_operations_before_runtime(self):
        env = dict(os.environ, WSL_DISTRO_NAME="synthetic")
        result = subprocess.run([sys.executable, "-I", "-B", str(SUPERVISOR),
                                 "tui", "--native-code-mode"],
                                env=env, capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 1)
        self.assertIn("cannot fall back", result.stderr)


class NativeArchiveTests(unittest.TestCase):
    def test_extract_only_exact_fixed_member_and_reject_digest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "fixture.zip"
            with zipfile.ZipFile(archive, "w") as package:
                package.writestr("opencode.exe", b"fixture executable")
                package.writestr("../not-extracted.txt", b"not extracted")
            asset = fixture_asset(archive, "opencode.exe")
            with POLICY["verified_native_binary"](archive, asset) as binary:
                self.assertEqual(binary.name, "opencode.exe")
                self.assertEqual(binary.read_bytes(), b"fixture executable")
                self.assertFalse((binary.parent.parent / "not-extracted.txt").exists())
                self.assertFalse((binary.parent / "archive").exists())
            self.assertFalse(binary.exists())
            archive.write_bytes(archive.read_bytes() + b"tampered")
            with self.assertRaises(ValueError), POLICY["verified_native_binary"](archive, asset):
                self.fail("mismatched archive was accepted")

    def test_zip_symlink_and_tar_nonregular_member_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "link.zip"
            info = zipfile.ZipInfo("opencode")
            info.create_system = 3
            info.external_attr = (stat.S_IFLNK | 0o777) << 16
            with zipfile.ZipFile(archive, "w") as package:
                package.writestr(info, "another-file")
            with self.assertRaises(ValueError), POLICY["verified_native_binary"](archive, fixture_asset(archive, "opencode")):
                self.fail("zip symlink was accepted")
            archive = root / "fixture.tar.gz"
            with tarfile.open(archive, "w:gz") as package:
                info = tarfile.TarInfo("opencode")
                info.type = tarfile.SYMTYPE
                info.linkname = "other"
                package.addfile(info)
            with self.assertRaises(ValueError), POLICY["verified_native_binary"](archive, fixture_asset(archive, "opencode")):
                self.fail("tar symlink was accepted")

    def test_regular_tar_and_direct_argv_without_shell(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "fixture.tar.gz"
            payload = b"harmless synthetic bytes"
            with tarfile.open(archive, "w:gz") as package:
                info = tarfile.TarInfo("opencode")
                info.size = len(payload)
                package.addfile(info, io.BytesIO(payload))
            asset = fixture_asset(archive, "opencode")
            with POLICY["verified_native_binary"](archive, asset) as binary:
                self.assertEqual(binary.read_bytes(), payload)
            options = SimpleNamespace(project=root, native_release_archive=archive)
            host = POLICY["classify"]("Darwin", "arm64", "24", {})
            launch = POLICY["launch_native"]
            def completed(argv, **kwargs):
                self.assertTrue(Path(argv[0]).is_absolute())
                self.assertEqual(Path(argv[0]).read_bytes(), payload)
                self.assertEqual(argv[1:], ["--session", "ses_fixture"])
                self.assertEqual(kwargs["cwd"], root.resolve())
                self.assertIs(kwargs["shell"], False)
                return subprocess.CompletedProcess(argv, 0)
            with patch.dict(launch.__globals__, {"release_asset": lambda _: asset}), patch("subprocess.run", side_effect=completed):
                self.assertEqual(launch(root, options, ["--session", "ses_fixture"], host=host), 0)


if __name__ == "__main__":
    unittest.main()
