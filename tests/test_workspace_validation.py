"""Exercise bounded validation preparation and log capture without a provider."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import time
import unittest

HERE = Path(__file__).resolve().parents[1] / "implementacion" / "supervisor"
VALIDATION = runpy.run_path(str(HERE / "workspace_validation.py"))
GIT = runpy.run_path(str(HERE / "workspace_git.py"))


class WorkspaceValidationTests(unittest.TestCase):
    def setUp(self):
        workspace = self.enterContext(tempfile.TemporaryDirectory())
        self.root = Path(workspace) / "root"
        self.root.mkdir()
        self.target = Path(workspace) / "target"
        self.target.mkdir()
        self.git("init")

    def git(self, *args):
        return GIT["git"](self.root, *args)

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-m", "synthetic test tree")
        return self.git("rev-parse", "HEAD").decode().strip()

    def materialize(self, tree, **kwargs):
        return VALIDATION["exact_snapshot"](self.root, tree, self.target, GIT, time.monotonic() + 15, **kwargs)

    def test_large_tree_uses_a_fixed_number_of_git_processes(self):
        blob = b"from committed tree\n"
        for index in range(4100):
            (self.root / f"file-{index:04}").write_bytes(blob)
        old = self.root / "file-0000"
        old.chmod(0o755)
        tree = self.commit()
        old.write_text("dirty source")
        with self.assertRaisesRegex(ValueError, "snapshot_files"):
            self.materialize(tree, budget=VALIDATION["validation_budget"]({"CLI_OPEN_VALIDATION_PROFILE": "small"}))
        result = self.materialize(tree, budget=VALIDATION["validation_budget"]({}))
        self.assertEqual(result, {"files": 4100, "bytes": len(blob) * 4100, "git_processes": 2})
        self.assertEqual((self.target / old.name).read_bytes(), blob)
        self.assertEqual((self.target / old.name).stat().st_mode & 0o777, 0o700)
        self.assertEqual(old.read_text(), "dirty source")

    def test_exact_budget_and_one_byte_below(self):
        (self.root / "source.txt").write_bytes(b"0123456789")
        tree = self.commit()
        budget = VALIDATION["validation_budget"]({})
        budget["snapshot_bytes"] = 9
        with self.assertRaisesRegex(ValueError, "snapshot_bytes"):
            self.materialize(tree, budget=budget)
        self.assertEqual(list(self.target.iterdir()), [])
        budget["snapshot_bytes"] += 1
        self.assertEqual(self.materialize(tree, budget=budget)["bytes"], 10)

    def test_symlink_is_rejected_before_any_content_is_copied(self):
        (self.root / "a-source.txt").write_bytes(b"content")
        (self.root / "z-link").symlink_to("a-source.txt")
        with self.assertRaisesRegex(ValueError, "regular tracked files"):
            self.materialize(self.commit())
        self.assertEqual(list(self.target.iterdir()), [])

    def test_large_output_retains_failure_and_real_status(self):
        with subprocess.Popen(
            [sys.executable, "-c", "import sys; print('start'); print('x' * 1000000); print('assertion failed'); sys.exit(7)"],
            stdout=subprocess.PIPE,
        ) as child:
            output, stats = VALIDATION["capture_output"](child, time.monotonic() + 5, 65536, lambda: None)
            self.assertEqual(child.returncode, 7)
        self.assertTrue(output.startswith("start\n"))
        self.assertTrue(output.endswith("assertion failed\n"))
        self.assertEqual(stats["total_bytes"], 1000024)
        self.assertGreater(stats["omitted_bytes"], 900000)
        self.assertEqual(stats["retained_bytes"] + stats["omitted_bytes"], stats["total_bytes"])
        self.assertEqual(len(output.encode()), 65536)

    def test_retains_a_failure_from_between_large_log_sections(self):
        with subprocess.Popen(
            [sys.executable, "-c",
             "print('x' * 150000); print('ERROR: unique fixture failure'); print('z' * 150000)"],
            stdout=subprocess.PIPE,
        ) as child:
            output, stats = VALIDATION["capture_output"](child, time.monotonic() + 5, 65536, lambda: None)
        self.assertIn("ERROR: unique fixture failure", output)
        self.assertEqual(stats["failure_lines"], 1)
        self.assertEqual(stats["failure_excerpts"], 1)
        self.assertLessEqual(stats["output_bytes"], 65536)

    def test_invalid_utf8_does_not_expand_the_retained_output(self):
        with subprocess.Popen(
            [sys.executable, "-c", "import sys; sys.stdout.buffer.write(bytes([255]) * 300000)"],
            stdout=subprocess.PIPE,
        ) as child:
            output, stats = VALIDATION["capture_output"](child, time.monotonic() + 5, 65536, lambda: None)
        self.assertEqual(len(output.encode()), 65536)
        self.assertEqual(stats["output_bytes"], 65536)
        self.assertTrue(output.startswith("???"))

    def test_stalled_output_honors_deadline(self):
        with subprocess.Popen([sys.executable, "-c", "import time; time.sleep(10)"], stdout=subprocess.PIPE) as child:
            try:
                with self.assertRaisesRegex(TimeoutError, "test execution"):
                    VALIDATION["capture_output"](child, time.monotonic() + 0.1, 65536, lambda: None)
            finally:
                child.kill()


if __name__ == "__main__":
    unittest.main()
