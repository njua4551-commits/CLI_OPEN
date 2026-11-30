"""Check local skill snapshot selection without starting OpenCode."""
import os
from pathlib import Path
import runpy
import tempfile
import unittest


MODULE = Path(__file__).resolve().parents[1] / "implementacion/supervisor/task_skills.py"
CAPTURE = runpy.run_path(str(MODULE))["capture"]


@unittest.skipUnless(hasattr(os, "O_PATH"), "Linux snapshot required")
class LocalSkillSelection(unittest.TestCase):
    def test_only_explicit_document_is_captured(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            selected = root / "selected" / "SKILL.md"
            selected.parent.mkdir()
            selected.write_text("Approved guidance\n", encoding="utf-8")
            (selected.parent / "sidecar.md").write_text("Unselected sidecar", encoding="utf-8")
            self.assertEqual(CAPTURE([selected]), [{"id": "selected", "markdown": "Approved guidance\n"}])
            with self.assertRaises(ValueError):
                CAPTURE([selected, selected])

    def test_linked_paths_and_non_text_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            target = root / "selected" / "SKILL.md"
            target.parent.mkdir()
            target.write_text("Approved text", encoding="utf-8")
            linked = root / "linked"
            linked.symlink_to(target.parent, target_is_directory=True)
            with self.assertRaises(ValueError):
                CAPTURE([linked / "SKILL.md"])
            linked.unlink()
            linked.mkdir()
            (linked / "SKILL.md").symlink_to(target)
            with self.assertRaises(ValueError):
                CAPTURE([linked / "SKILL.md"])
            for data in (b"\xff", b"\x00", b"A" * 4097):
                with self.subTest(length=len(data)), self.assertRaises(ValueError):
                    target.write_bytes(data)
                    CAPTURE([target])


if __name__ == "__main__":
    unittest.main()
