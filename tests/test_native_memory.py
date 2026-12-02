"""Native memory local command regressions; no provider calls."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class NativeMemoryTest(unittest.TestCase):
    def test_save_select_forget_and_project_scope(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            project = root / "project"
            other = root / "other"
            project.mkdir()
            other.mkdir()
            store = root / "store"

            def invoke(command, text, scope=project):
                result = subprocess.run(
                    [sys.executable, "-I", "-B", str(ROOT / "implementacion/memoria"),
                     "--store=" + str(store), command, "--project=" + str(scope)],
                    input=text, text=True, capture_output=True, check=True)
                return json.loads(result.stdout)

            entry = invoke("native-save", "Fixture alpha preference")
            self.assertEqual(invoke("native-save", "Fixture alpha preference")["stored"], entry["stored"])
            draft = invoke("native-prepare", "alpha")
            self.assertEqual(draft["entries"], 1)
            self.assertIn("Fixture alpha preference", draft["draft"])
            self.assertEqual(draft["authority"], "none")
            self.assertFalse(draft["dispatched"])
            self.assertEqual(invoke("native-prepare", "alpha", other)["entries"], 0)
            self.assertEqual(invoke("native-forget", entry["stored"])["removed"], 1)
            self.assertEqual(invoke("native-prepare", "alpha")["entries"], 0)


if __name__ == "__main__":
    unittest.main()
