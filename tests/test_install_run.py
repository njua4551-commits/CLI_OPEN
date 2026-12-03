"""Offline installer regressions: no network, package installation or inference."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
INSTALLER = ROOT / "install/CLI_OPEN-linux-x86_64.run"
REVISION = "d449f6af6b4ef1a067321ba50c290f1a3ee0aba1"


@unittest.skipUnless(shutil.which("bash"), "Bash not available")
class InstallerTests(unittest.TestCase):
    def run_installer(self, *args, env=None):
        return subprocess.run(["bash", str(INSTALLER), *args], env=env,
                              capture_output=True, text=True, timeout=15)

    def test_syntax_and_metadata(self):
        result = subprocess.run(["bash", "-n", str(INSTALLER)], capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.run_installer("--version").stdout.strip(), REVISION)
        self.assertIn("native linux", self.run_installer("--help").stdout.lower())
        self.assertEqual(self.run_installer("--unknown").returncode, 2)

    @unittest.skipUnless(os.name == "posix" and shutil.which("uname"), "POSIX required")
    def test_conflicting_command_is_preserved_before_download(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            fake = home / "fake"
            fake.mkdir()
            for name, script in {"id": "echo 1000", "uname": 'case "$1" in -s) echo Linux;; -m) echo x86_64;; -r) echo fixture;; esac'}.items():
                executable = fake / name
                executable.write_text("#!/bin/sh\n" + script + "\n")
                executable.chmod(0o700)
            link = home / ".local/bin/cliopen"
            link.parent.mkdir(parents=True)
            link.write_text("existing command")
            env = {**os.environ, "HOME": str(home), "PATH": str(fake) + os.pathsep + os.environ["PATH"]}
            env.pop("WSL_DISTRO_NAME", None)
            env.pop("WSL_INTEROP", None)
            result = self.run_installer(env=env)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Existing command will not be replaced", result.stderr)
            self.assertEqual(link.read_text(), "existing command")
            self.assertFalse((home / ".local/opt/CLI_OPEN").exists())


if __name__ == "__main__":
    unittest.main()
