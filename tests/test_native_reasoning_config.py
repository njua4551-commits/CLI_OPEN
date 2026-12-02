"""Read-only native reasoning config fragment regression."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class NativeReasoningConfigTest(unittest.TestCase):
    def test_explicit_model_and_cap(self):
        result = subprocess.run(
            [sys.executable, "-I", "-B", str(ROOT / "implementacion/supervisor"),
             "native-reasoning-config", "--provider=fixture", "--model=example/model"],
            check=True, capture_output=True, text=True)
        plugin = json.loads(result.stdout)["plugins"][0]
        self.assertTrue((Path(plugin["package"]) / "server.ts").is_file())
        self.assertEqual(plugin["options"]["models"], [
            {"providerID": "fixture", "modelID": "example/model", "maxEffort": "medium"}])
        self.assertFalse(plugin["options"]["metrics"])


if __name__ == "__main__":
    unittest.main()
