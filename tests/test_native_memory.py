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


    def test_reviewed_pattern_file_binding_retention_and_deletion(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            project = root / "project"
            other = root / "other"
            project.mkdir()
            other.mkdir()
            (project / "package.json").write_text('{"scripts":{"test":"fixture"}}')
            (other / "package.json").write_text("{}")
            store = root / "store"

            def invoke(command, value, scope=project, valid=True):
                result = subprocess.run(
                    [sys.executable, "-I", "-B", str(ROOT / "implementacion/memoria"),
                     "--store=" + str(store), command, "--project=" + str(scope)],
                    input=value if isinstance(value, str) else json.dumps(value),
                    text=True, capture_output=True)
                if not valid:
                    self.assertNotEqual(result.returncode, 0)
                    return
                self.assertEqual(result.returncode, 0, result.stderr)
                return json.loads(result.stdout)

            pattern = {"kind": "build-test", "text": "Fixture npm test convention",
                       "files": ["package.json"], "ttl_days": 30}
            saved = invoke("native-pattern-save", pattern)
            self.assertEqual(saved["authority"], "none")
            self.assertFalse(saved["dispatched"])
            self.assertEqual(invoke("native-pattern-save", pattern)["stored"], saved["stored"])
            self.assertEqual(invoke("native-pattern-list", "")["patterns"][0]["kind"], "build-test")
            self.assertEqual(invoke("native-prepare", "fixture npm")["entries"], 1)
            self.assertEqual(invoke("native-pattern-list", "", other)["total"], 0)
            for invalid in (
                {**pattern, "files": []}, {**pattern, "files": ["../other/package.json"]},
                {**pattern, "files": [".env"]}, {**pattern, "files": ["package.json"] * 2},
                {**pattern, "ttl_days": 91}, {**pattern, "kind": "unknown"},
                {**pattern, "text": "password=fixture-secret"}, {**pattern, "text": "https://user:pass@host"},
                {**pattern, "approval": True},
            ):
                invoke("native-pattern-save", invalid, valid=False)
            (project / "package.json").write_text('{"scripts":{"test":"changed"}}')
            self.assertTrue(invoke("native-pattern-list", "")["patterns"][0]["stale"])
            self.assertEqual(invoke("native-prepare", "fixture npm")["entries"], 0)
            self.assertEqual(invoke("native-forget", saved["stored"])["removed"], 1)
            self.assertEqual(invoke("native-pattern-list", "")["total"], 0)


if __name__ == "__main__":
    unittest.main()
