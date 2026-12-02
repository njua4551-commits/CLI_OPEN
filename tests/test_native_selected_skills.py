import hashlib
import json
import os
from pathlib import Path
import runpy
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
prepare = runpy.run_path(str(ROOT / "implementacion/native-integration/n11/snapshot.py"))["prepare"]


@unittest.skipUnless(hasattr(os, "O_PATH"), "Linux snapshot required")
class NativeSelectedSkills(unittest.TestCase):
    def test_snapshot_is_private_immutable_and_explicit(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            project = root / "project"
            private = root / "private"
            source = project / "review" / "SKILL.md"
            source.parent.mkdir(parents=True)
            private.mkdir()
            source.write_text("Selected guidance\n")
            (source.parent / "sidecar.md").write_text("not selected")
            target, evidence = prepare([source], project, private)
            self.assertEqual(target.stat().st_mode & 0o777, 0o600)
            source.write_text("Changed")
            snapshot = json.loads(target.read_text())
            self.assertEqual(snapshot["directory"], str(project))
            self.assertEqual(snapshot["skills"], [{"id": "review", "markdown": "Selected guidance\n",
                "digest": hashlib.sha256(b"Selected guidance\n").hexdigest()}])
            self.assertEqual(evidence, [{"id": "review", "digest": snapshot["skills"][0]["digest"], "bytes": 18}])
            with self.assertRaises(FileExistsError):
                prepare([source], project, private)

    def test_rejects_unapproved_scope_duplicates_and_reserved_alias(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            project = root / "project"
            private = root / "private"
            source = project / "review" / "SKILL.md"
            source.parent.mkdir(parents=True)
            private.mkdir()
            source.write_text("Guidance")
            for paths, destination in [([], private), ([source, source], private), ([source], project)]:
                with self.assertRaises(ValueError):
                    prepare(paths, project, destination)
            alias = project / "cli-open-selected-fake" / "SKILL.md"
            alias.parent.mkdir()
            alias.write_text("Guidance")
            with self.assertRaises(ValueError):
                prepare([alias], project, private)


if __name__ == "__main__":
    unittest.main()
