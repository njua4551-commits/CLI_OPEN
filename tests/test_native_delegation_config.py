"""Read-only native delegation configuration regression."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class NativeDelegationConfigTest(unittest.TestCase):
    def test_manual_off_and_auto_pending(self):
        def invoke(mode):
            result = subprocess.run(
                [sys.executable, "-I", "-B", str(ROOT / "implementacion/supervisor"),
                 "native-delegation-config", "--mode", mode],
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)["plugins"][0]

        for mode in ("off", "manual", "auto"):
            plugin = invoke(mode)
            self.assertEqual(plugin["options"], {"enabled": True, "mode": mode})
            self.assertTrue((Path(plugin["package"]) / "server.ts").is_file())


if __name__ == "__main__":
    unittest.main()
