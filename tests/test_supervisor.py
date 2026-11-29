import json
import os
import platform
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SUPERVISOR = ROOT / "implementacion" / "supervisor"


class SupervisorTest(unittest.TestCase):
    def run_supervisor(self, *args, cwd=None, env=None):
        return subprocess.run(
            [sys.executable, "-B", str(SUPERVISOR), *args],
            cwd=cwd,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_doctor_reports_effective_environment(self):
        result = self.run_supervisor("doctor")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["profile"], "PLAN")
        self.assertTrue(report["system"])
        self.assertTrue(report["architecture"])
        self.assertFalse(report["isolation"]["verified"])
        self.assertEqual(report["capabilities"], {"execute": False, "write": False, "remote": False})

    def test_doctor_check_does_not_grant_capabilities(self):
        result = self.run_supervisor("doctor", "--check")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertIn("namespace_probe", report["checks"])
        self.assertIsInstance(report["checks"]["ready_for_integration_tests"], bool)
        self.assertEqual(len(report["checks"]["artifacts"]), 2)
        self.assertEqual(report["capabilities"], {"execute": False, "write": False, "remote": False})
        self.assertFalse(report["isolation"]["verified"])

    @unittest.skipUnless(platform.system() == "Linux", "checkout launcher targets Linux")
    def test_checkout_launcher(self):
        result = subprocess.run([str(ROOT / "bin/cli-open"), "doctor"],
                                cwd="/tmp", capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["profile"], "PLAN")

    def test_doctor_require_ready_status_matches_report(self):
        result = self.run_supervisor("doctor", "--require-ready")
        report = json.loads(result.stdout)
        self.assertEqual(result.returncode, 0 if report["checks"]["ready_for_integration_tests"] else 1)

    def test_invalid_local_provider_profiles_fail_before_creating_task_state(self):
        with tempfile.TemporaryDirectory() as directory:
            profile = Path(directory) / "provider.json"
            state = Path(directory) / "state"
            for raw in (
                '{"port":8080,"model":"fixture","remote_url":"https://example.invalid"}',
                '{"port":8080,"port":8081,"model":"fixture"}',
                '{"port":true,"model":"fixture"}',
                '{"port":8080,"model":"invalid model"}',
                " " * 2049,
            ):
                with self.subTest(raw=raw[:80]):
                    profile.write_text(raw)
                    result = self.run_supervisor(
                        "run", "missing.txt", "--prompt", "Read.", "--state", str(state),
                        "--local-profile", str(profile),
                    )
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertIn("Local provider", result.stderr)
                    self.assertFalse(state.exists())

    def test_catalog_lookup_only_returns_bounded_discovery_metadata(self):
        discover = runpy.run_path(str(SUPERVISOR / "skill_catalog.py"))["discover"]
        item = {"id": "example/skills/demo", "name": "demo", "source": "example/skills", "scripts": ["ignored"]}
        result = subprocess.CompletedProcess([], 0, json.dumps({"skills": [item] * 12}).encode(), b"")
        with patch("subprocess.run", return_value=result) as fetch:
            self.assertEqual(discover(None), {"catalog": "https://skills.sh"})
            with self.assertRaises(ValueError):
                discover("./private/path")
            fetch.assert_not_called()
            matches = discover("Python tests")["skills"]
        self.assertEqual(len(matches), 10)
        self.assertEqual(set(matches[0]), {"id", "name", "source"})
        self.assertEqual(fetch.call_args.args[0][-1], "https://skills.sh/api/search?q=Python+tests&limit=10")
        self.assertEqual(fetch.call_args.kwargs["env"], {"PATH": "/usr/bin:/bin"})

    def test_context_paths_share_one_cumulative_budget(self):
        entry = {"id": "0123456789abcdef", "text": "Keep this memory entry."}
        paths = [f"src/fixture{index:02}.py" for index in range(60)]
        envelope = {"authority": "none", "source": "project-memory", "paths": paths, "entries": [entry]}
        result = self.run_supervisor("inject-context", "--prompt", "Inspect.",
                                     "--envelope", json.dumps(envelope), "--max-context-bytes", "256")
        self.assertEqual(result.returncode, 0, result.stderr)
        encoded = next(line for line in result.stdout.splitlines() if line.startswith("{"))
        valid = json.loads(encoded)
        self.assertLessEqual(len(encoded.encode()) + 1, 256)
        self.assertGreater(len(valid["paths"]), 1)
        self.assertEqual(valid["paths"], paths[:len(valid["paths"])])
        self.assertEqual(valid["entries"], [entry])

    @unittest.skipUnless(platform.system() == "Linux", "Bubblewrap detection is Linux-specific")
    def test_missing_backend_keeps_plan_without_access(self):
        result = self.run_supervisor("doctor", env={**os.environ, "PATH": ""})
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["profile"], "PLAN")
        self.assertEqual(report["isolation"], {"bubblewrap_on_path": False, "verified": False})
        self.assertFalse(report["capabilities"]["write"])
        self.assertFalse(report["capabilities"]["execute"])

    def test_plan_denies_command_execution_and_writes(self):
        with tempfile.TemporaryDirectory() as workdir:
            marker = Path(workdir) / "marker"
            payload = "from pathlib import Path; Path('marker').touch()"
            for args in (
                ("execute", sys.executable, "-c", payload),
                ("write", "marker", "contents"),
                ("plan", "--execute", payload),
                ("plan", "diag"),
                ("plan", "qualify-linux"),
                ("workspace",),
            ):
                result = self.run_supervisor(*args, cwd=workdir)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertFalse(marker.exists())
            result = self.run_supervisor("plan", cwd=workdir)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("PLAN active", result.stdout)
            self.assertEqual(list(Path(workdir).iterdir()), [])

    def test_inject_context_enforces_zero_authority(self):
        valid_envelope = {
            "authority": "none",
            "source": "project-memory",
            "entries": [{"id": "abcdef0123456789", "text": "Valid memory item"}],
        }
        res = self.run_supervisor("inject-context", "--prompt", "Analyze repo",
                                  "--envelope", json.dumps(valid_envelope))
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("[UNTRUSTED_PROJECT_MEMORY_CONTEXT authority=none]", res.stdout)
        self.assertIn("Analyze repo", res.stdout)
        self.assertIn("Valid memory item", res.stdout)

        # Rejection of non-none authority
        invalid_envelope = {
            "authority": "root",
            "source": "project-memory",
            "entries": [],
        }
        res_bad = self.run_supervisor("inject-context", "--prompt", "Test",
                                      "--envelope", json.dumps(invalid_envelope))
        self.assertEqual(res_bad.returncode, 1)
        self.assertIn("no authority", res_bad.stderr)

    def test_inject_context_applies_encoded_budget_and_deduplicates(self):
        envelope = {
            "authority": "none",
            "source": "project-memory",
            "entries": [
                {"id": "0" * 16, "text": "雪" * 100},
                {"id": "1" * 16, "text": "Keep this"},
                {"id": "2" * 16, "text": "Keep this"},
                {"id": "1" * 16, "text": "Duplicate id"},
                {"id": "3" * 16, "text": "Second item"},
            ],
        }
        args = ("inject-context", "--prompt", "Analyze repo", "--envelope", json.dumps(envelope))
        result = self.run_supervisor(*args, "--max-context-bytes", "180")
        self.assertEqual(result.returncode, 0, result.stderr)
        serialized = next(line for line in result.stdout.splitlines() if line.startswith("{"))
        self.assertLessEqual(len(serialized.encode()) + 1, 180)
        self.assertEqual(json.loads(serialized)["entries"], [envelope["entries"][1], envelope["entries"][4]])
        self.assertEqual(self.run_supervisor(*args, "--max-context-bytes", "127").returncode, 1)


if __name__ == "__main__":
    unittest.main()
