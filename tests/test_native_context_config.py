"""Read-only native context configuration fragment tests."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class NativeContextConfigTest(unittest.TestCase):
    def test_fragment_is_additive_and_economy_is_opt_in(self):
        def invoke(*options):
            result = subprocess.run(
                [sys.executable, "-I", "-B", str(ROOT / "implementacion/supervisor"),
                 "native-context-config", *options],
                check=True, capture_output=True, text=True)
            return json.loads(result.stdout)

        normal = invoke()
        self.assertNotIn("compaction", normal)
        self.assertEqual(normal["plugins"][0]["options"], {"optimize": True, "metrics": False})
        self.assertTrue((Path(normal["plugins"][0]["package"]) / "server.ts").is_file())
        economy = invoke("--metrics", "--economy-compaction")
        self.assertEqual(economy["compaction"], {"background": False})
        self.assertTrue(economy["plugins"][0]["options"]["metrics"])


if __name__ == "__main__":
    unittest.main()
