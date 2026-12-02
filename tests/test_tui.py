"""Launcher configuration tests; do not start a native TUI or use credentials."""
import json
from pathlib import Path
import runpy
import unittest
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
TUI = runpy.run_path(str(ROOT / "implementacion/supervisor/tui.py"))


class NativeTuiConfig(unittest.TestCase):
    def test_private_config_and_no_inherited_credentials(self):
        env = TUI["launch_config"](ROOT, Path("/project"), Path("/private-ui"),
                                   Path("/reports"), Path("/oauth"), Path("/local.json"),
                                   {"HOME": "/home/operator", "TERM": "xterm",
                                    "OPENAI_API_KEY": "not-forwarded",
                                    "OPENCODE_PASSWORD": "not-forwarded"})
        self.assertEqual(env["HOME"], "/private-ui")
        self.assertEqual(env["XDG_CONFIG_HOME"], "/private-ui/config")
        self.assertNotIn("OPENAI_API_KEY", env)
        self.assertNotIn("OPENCODE_PASSWORD", env)
        options = json.loads(env["OPENCODE_CLI_CONFIG_CONTENT"])["plugins"][0]["options"]
        self.assertEqual(options["profile"], "/oauth")
        self.assertEqual(options["project"], "/project")
        self.assertEqual(options["reports"], "/reports")
        self.assertIs(options["showContextMetrics"], False)
        self.assertEqual(json.loads(env["OPENCODE_CONFIG_CONTENT"])["permissions"],
                         [{"action": "*", "resource": "*", "effect": "deny"}])

    def test_local_model_binding_is_explicit_and_not_native_provider_config(self):
        env = TUI["launch_config"](ROOT, Path("/project"), Path("/private-ui"),
                                   Path("/reports"), None, Path("/local.json"),
                                   {"HOME": "/home/operator"}, local_binding=(8080, "fixture"))
        options = json.loads(env["OPENCODE_CLI_CONFIG_CONTENT"])["plugins"][0]["options"]
        self.assertEqual((options["localPort"], options["localModel"]), (8080, "fixture"))
        self.assertNotIn("providers", json.loads(env["OPENCODE_CONFIG_CONTENT"]))
        self.assertIs(options["previewChatPage"], False)

    def test_experimental_page_requires_explicit_opt_in_config(self):
        args = (ROOT, Path("/project"), Path("/private-ui"), Path("/reports"),
                None, Path("/local.json"), {"HOME": "/home/operator"})
        for value in (False, True):
            env = TUI["launch_config"](*args, local_binding=(8080, "fixture"), preview_chat_page=value)
            config = json.loads(env["OPENCODE_CLI_CONFIG_CONTENT"])["plugins"][0]["options"]
            self.assertIs(config["previewChatPage"], value)
            self.assertEqual(json.loads(env["OPENCODE_CONFIG_CONTENT"])["permissions"],
                             [{"action": "*", "resource": "*", "effect": "deny"}])

    def test_context_metrics_are_explicit_opt_in(self):
        env = TUI["launch_config"](ROOT, Path("/project"), Path("/private-ui"),
                                   Path("/reports"), None, None,
                                   {"HOME": "/home/operator"}, show_context_metrics=True)
        options = json.loads(env["OPENCODE_CLI_CONFIG_CONTENT"])["plugins"][0]["options"]
        self.assertIs(options["showContextMetrics"], True)
        self.assertEqual(json.loads(env["OPENCODE_CONFIG_CONTENT"])["permissions"],
                         [{"action": "*", "resource": "*", "effect": "deny"}])

    def test_native_startup_route_targets_only_owned_session(self):
        native = runpy.run_path(str(ROOT / "implementacion/supervisor/native_interactive.py"))
        lease = SimpleNamespace(session="ses_fixture", password="synthetic")
        env = native["native_ui_environment"]({"HOME": "/private"}, lease)
        self.assertEqual(json.loads(env["OPENCODE_ROUTE"]), {"type": "session", "sessionID": "ses_fixture"})
        self.assertEqual(env["OPENCODE_PASSWORD"], "synthetic")

    def test_account_read_ui_never_receives_account_profile(self):
        metadata={"session":"ses_fixture","model":"fixture","scope":"account-read-test","status":"/reports/account-read-status.json"}
        args=(ROOT,Path("/project"),Path("/private-ui"),Path("/reports"),None,None,
              {"HOME":"/home/operator","OPENAI_API_KEY":"private"})
        env=TUI["launch_config"](*args,native_session=metadata)
        config=json.loads(env["OPENCODE_CLI_CONFIG_CONTENT"])["plugins"][0]["options"]
        self.assertEqual(config["nativeSession"],metadata)
        self.assertIsNone(config["profile"])
        self.assertNotIn("OPENAI_API_KEY",env)
        with self.assertRaises(ValueError):
            TUI["launch_config"](*args,local_binding=(8099,"fixture"),native_session=metadata)

    def test_account_text_ui_is_display_only(self):
        meta={"session":"ses_fixture","model":"fixture","scope":"account-text","status":"/reports/account-read-status.json"}
        args=(ROOT,Path("/project"),Path("/private-ui"),Path("/reports"),None,None,{"HOME":"/home/operator"})
        env=TUI["launch_config"](*args,native_session=meta)
        cfg=json.loads(env["OPENCODE_CLI_CONFIG_CONTENT"])["plugins"][0]["options"]
        self.assertEqual(cfg["nativeSession"],meta)
        self.assertIsNone(cfg["profile"])

    def test_native_composer_is_explicit_and_display_only(self):
        args = (ROOT, Path("/project"), Path("/private-ui"), Path("/reports"),
                None, Path("/local.json"), {"HOME": "/home/operator", "OPENAI_API_KEY": "private"})
        metadata = {"session": "ses_fixture", "model": "fixture", "scope": "text",
                    "status": "/reports/interactive-status.json"}
        env = TUI["launch_config"](*args, local_binding=(8080, "fixture"), native_session=metadata)
        config = json.loads(env["OPENCODE_CLI_CONFIG_CONTENT"])["plugins"][0]["options"]
        self.assertEqual(config["nativeSession"], metadata)
        self.assertFalse(config["previewChatPage"])
        self.assertNotIn("OPENAI_API_KEY", env)
        self.assertNotIn("OPENCODE_PASSWORD", env)
        self.assertNotIn("providers", json.loads(env["OPENCODE_CONFIG_CONTENT"]))
        with self.assertRaises(ValueError):
            TUI["launch_config"](*args, local_binding=(8080, "other"), native_session=metadata)
        with self.assertRaises(ValueError):
            TUI["launch_config"](*args, local_binding=(8080, "fixture"), native_session=metadata,
                                 preview_chat_page=True)


if __name__ == "__main__":
    unittest.main()
