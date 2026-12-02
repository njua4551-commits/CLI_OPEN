"""N17 native settings host boundary, without network, models, or real terminal."""
import json
from pathlib import Path
import runpy
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
TUI = runpy.run_path(str(ROOT / "implementacion/supervisor/tui.py"))


def request(economy=False, tokenMetrics=False, sourceDiscovery=False):
    return {"action": "native-policy", "economy": economy, "tokenMetrics": tokenMetrics,
            "sourceDiscovery": sourceDiscovery, "approved": True}


class NativeSettingsTest(unittest.TestCase):
    def test_policy_selection_only_changes_fixed_flags_and_never_replays_session(self):
        options = SimpleNamespace(continue_session=True, session_id="ses_old", native_session_requests=4)
        select = TUI["apply_native_policy"]
        selected = select(options, request(economy=True, tokenMetrics=True))
        self.assertEqual(TUI["native_policy_selection"](selected),
                         {"economy": True, "tokenMetrics": True, "sourceDiscovery": False})
        self.assertFalse(selected.continue_session)
        self.assertIsNone(selected.session_id)
        self.assertEqual(selected.native_session_requests, 4)
        self.assertTrue(options.continue_session)
        self.assertFalse(any(TUI["native_policy_selection"](select(selected, request())).values()))
        for bad in ({**request(), "approved": False}, {**request(), "economy": 1},
                    {**request(), "model": "other"}, {**request(), "sourceDiscovery": "on"}):
            with self.assertRaises(ValueError):
                select(options, bad)
        for scope in ({"native_budget_profile": Path("budget")}, {"native_review_plan": Path("review")},
                      {"native_selected_skill": ["skill"]}, {"native_account_composer": True},
                      {"native_composer": True}, {"local_profile": "local"}, {"native_only": True}):
            with self.assertRaises(ValueError):
                select(SimpleNamespace(**scope), request(economy=True))

    def test_resource_governor_selection_is_explicit_and_scope_safe(self):
        options = SimpleNamespace(continue_session=True, session_id="ses_old")
        select = TUI["apply_native_policy"]
        enabled = select(options, {**request(), "resourceGovernor": True})
        self.assertTrue(TUI["native_policy_selection"](enabled)["resourceGovernor"])
        self.assertIsNone(enabled.session_id)
        self.assertNotIn("resourceGovernor", TUI["native_policy_selection"](select(enabled, request())))
        with self.assertRaises(ValueError):
            select(options, {**request(), "resourceGovernor": 1})
        with self.assertRaises(ValueError):
            select(SimpleNamespace(native_budget_profile=Path("profile")),
                   {**request(), "resourceGovernor": True})

    def test_reasoning_selection_activates_only_exact_native_plugin(self):
        selection = {"providerID": "fixture", "modelID": "example/model", "maxEffort": "medium"}
        options = SimpleNamespace(continue_session=True, session_id="ses_old")
        selected = TUI["apply_native_policy"](options, {**request(tokenMetrics=True), "reasoning": selection})
        policy = TUI["native_policy_selection"](selected)
        self.assertEqual(policy["reasoning"], selection)
        original = {"OPENCODE_CONFIG_CONTENT": '{"plugins":["other-plugin"],"provider":{"fixture":{}}}'}
        env = TUI["native_reasoning_environment"](ROOT, original, policy)
        overlay = json.loads(env["OPENCODE_CONFIG_CONTENT"])
        self.assertEqual(overlay["plugins"][0], "other-plugin")
        self.assertEqual(overlay["provider"], {"fixture": {}})
        self.assertEqual(overlay["plugins"][-1]["options"], {
            "enabled": True, "models": [selection], "metrics": True})
        self.assertEqual(len(json.loads(TUI["native_reasoning_environment"](ROOT, env, policy)
                                      ["OPENCODE_CONFIG_CONTENT"])["plugins"]), 2)
        self.assertEqual(json.loads(original["OPENCODE_CONFIG_CONTENT"])["plugins"], ["other-plugin"])
        self.assertIsNone(selected.session_id)
        self.assertNotIn("reasoning", TUI["native_policy_selection"](
            TUI["apply_native_policy"](selected, request())))
        for bad in ({**selection, "maxEffort": "unlimited"}, {**selection, "modelID": "bad model"},
                    {**selection, "providerID": True}, {**selection, "url": "https://other.test"}):
            with self.assertRaises(ValueError):
                TUI["apply_native_policy"](options, {**request(), "reasoning": bad})

    def test_restore_only_explicitly_applied_ordinary_policy(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            project = root / "project"
            project.mkdir()
            path = root / "state/opencode/latest/tui/plugin.cli-open.control-center.preferences-v1.json"
            path.parent.mkdir(parents=True)
            env = {"HOME": folder, "XDG_STATE_HOME": str(root / "state")}
            options = SimpleNamespace(session_id="ses_fixture", continue_session=False)
            restore = TUI["restore_native_policy"]
            def save(value):
                path.write_text(json.dumps(value))
            policy = {"economy": True, "tokenMetrics": False, "sourceDiscovery": True}
            save({"economy": True, "restoreOnLaunch": True})
            self.assertIs(restore(options, project, env), options)
            save({"restoreOnLaunch": True, "approvedPolicy": policy, "economy": False})
            selected = restore(options, project, env)
            self.assertEqual(TUI["native_policy_selection"](selected), policy)
            self.assertEqual(selected.session_id, "ses_fixture")
            self.assertIs(restore(options, project, dict(env, OPENCODE_TUI_CHANNEL="other")), options)
            explicit = SimpleNamespace(native_token_metrics=True)
            self.assertIs(restore(explicit, project, env), explicit)
            scoped = SimpleNamespace(native_budget_profile=Path("private"))
            self.assertIs(restore(scoped, project, env), scoped)
            save({"restoreOnLaunch": True, "approvedPolicy": {**policy, "budgetProfile": "/private"}})
            self.assertIs(restore(options, project, env), options)
            save({"restoreOnLaunch": False, "approvedPolicy": policy})
            self.assertIs(restore(options, project, env), options)
            save({"restoreOnLaunch": True, "approvedPolicy": policy})
            path.chmod(0o666)
            self.assertIs(restore(options, project, env), options)

    def test_initial_ordinary_policy_enables_integrated_features_without_grants(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            project = root / "project"
            project.mkdir()
            env = {"HOME": folder, "XDG_STATE_HOME": str(root / "state")}
            options = SimpleNamespace(session_id="ses_fixture", continue_session=False)
            select = TUI["initial_native_policy"]
            selected = select(options, project, env)
            self.assertEqual(TUI["native_policy_selection"](selected),
                             {"economy": True, "tokenMetrics": False, "sourceDiscovery": True})
            self.assertEqual(selected.session_id, "ses_fixture")
            for key in ("native_budget_profile", "native_review_plan", "native_selected_skill",
                        "native_account_memory", "native_account_delegate", "native_pair_mobile"):
                self.assertFalse(getattr(selected, key, None))
            self.assertIsNone(selected.native_adaptive_reasoning)
            explicit = SimpleNamespace(native_token_metrics=True)
            self.assertIs(select(explicit, project, env), explicit)
            for scope in ({"native_only": True}, {"native_budget_profile": Path("profile")},
                          {"native_account_read_test": True}, {"local_profile": Path("local")}):
                scoped = SimpleNamespace(**scope)
                self.assertIs(select(scoped, project, env), scoped)
            path = root / "state/opencode/latest/tui/plugin.cli-open.control-center.preferences-v1.json"
            path.parent.mkdir(parents=True)
            off = {"economy": False, "tokenMetrics": False, "sourceDiscovery": False}
            path.write_text(json.dumps({"restoreOnLaunch": True, "approvedPolicy": off}))
            restored = select(options, project, env)
            self.assertEqual(TUI["native_policy_selection"](restored), off)
            self.assertEqual(restored.session_id, "ses_fixture")
            self.assertIs(select(options, project, dict(env, CLI_OPEN_N09_PROFILE="private")), options)

    def test_guarded_selection_does_not_restore_or_mint_authority(self):
        options = SimpleNamespace(native_token_economy=True, native_resource_governor=True)
        data = {"action": "guarded-native", "session": "ses_fixture", "budgetProfile": "/private/profile.json",
                "reviewPlan": "/private/review.json", "approved": True}
        select = TUI["guarded_policy_selection"]
        selected = select(options, data)
        self.assertEqual(selected.session_id, "ses_fixture")
        self.assertEqual(selected.native_budget_profile, Path("/private/profile.json"))
        self.assertEqual(selected.native_review_plan, Path("/private/review.json"))
        self.assertFalse(any(TUI["native_policy_selection"](selected).values()))
        for bad in ({**data, "approved": False}, {**data, "budgetProfile": "relative"},
                    {**data, "session": "--continue"}, {**data, "max_children": 3}):
            with self.assertRaises(ValueError):
                select(options, bad)
        with self.assertRaises(ValueError):
            select(SimpleNamespace(native_budget_profile=Path("/other")), data)

    def test_account_settings_cannot_increase_operator_bound_or_forge_types(self):
        options = SimpleNamespace(native_session_requests=4, native_session_seconds=200,
                                  native_session_output_tokens=4096)
        validate = TUI["approved_account_limits"]
        self.assertEqual(validate(options, {}), {"requests": 4, "seconds": 200, "output": 4096})
        self.assertEqual(validate(options, {"limits": {"requests": 2, "seconds": 100, "output": 1024}}),
                         {"requests": 2, "seconds": 100, "output": 1024})
        for limits in ({"requests": 5, "seconds": 100, "output": 1024},
                       {"requests": True, "seconds": 100, "output": 1024},
                       {"requests": 2, "seconds": 201, "output": 1024},
                       {"requests": 2, "seconds": 100, "output": 4097},
                       {"requests": 2, "seconds": 100, "output": 511},
                       {"requests": 2, "seconds": 100, "output": 1024, "permission": True}):
            with self.assertRaises(ValueError):
                validate(options, {"limits": limits})

    def test_native_launcher_handoff_applies_and_disables_source_route(self):
        import os
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            reports = root / "reports"
            reports.mkdir(mode=0o700)
            path = reports / "account-launch.json"
            options = SimpleNamespace(continue_session=False, session_id="ses_fixture")
            calls = []

            def handoff(value):
                fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                with os.fdopen(fd, "w") as stream:
                    json.dump(value, stream)

            def original(argv, **kwargs):
                data = json.loads(kwargs["env"]["OPENCODE_CLI_CONFIG_CONTENT"])
                config = data["plugins"][-1]["options"]
                calls.append(("original", argv[1:], config["nativePolicy"]))
                if len(calls) == 2:
                    handoff(request(economy=True))
                return SimpleNamespace(returncode=0)

            def source(selected, project, *, settings):
                calls.append(("source", TUI["native_session_arguments"](selected, ordinary=True), settings[2]))
                self.assertEqual(settings[0], reports)
                if len(calls) == 1:
                    handoff(request())
                return 0

            def load(path):
                if path.endswith("/runtime.py"):
                    return {"launch_selected": source}
                if path.endswith("/chatgpt_text.py"):
                    return {"invoke": lambda *args: self.fail("unexpected account call")}
                self.fail("unexpected module load: " + path)

            with patch("runpy.run_path", side_effect=load), patch("subprocess.run", side_effect=original), \
                    patch.dict(os.environ, {"HOME": folder, "OPENCODE_CLI_CONFIG_CONTENT": "{}"}, clear=True):
                result = TUI["account_menu"](options, lambda: {"ready_for_integration_tests": True},
                    root / "opencode", root / "project", root / "profile", None, None, reports, native=True)
            self.assertEqual(result, 0)
            self.assertEqual(calls, [
                ("source", ["--session", "ses_fixture"], {"economy": True, "tokenMetrics": False, "sourceDiscovery": True}),
                ("original", [], {"economy": False, "tokenMetrics": False, "sourceDiscovery": False}),
                ("source", [], {"economy": True, "tokenMetrics": False, "sourceDiscovery": False}),
            ])
            self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
