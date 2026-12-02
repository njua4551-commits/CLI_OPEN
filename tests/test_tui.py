"""Launcher configuration tests; do not start a native TUI or use credentials."""
import json
from pathlib import Path
import runpy
import unittest
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
TUI = runpy.run_path(str(ROOT / "implementacion/supervisor/tui.py"))


class NativeTuiConfig(unittest.TestCase):
    def test_native_session_selection_arguments(self):
        select = TUI["native_session_arguments"]
        self.assertEqual(select(SimpleNamespace(), ordinary=True), [])
        self.assertEqual(select(SimpleNamespace(continue_session=True), ordinary=True), ["--continue"])
        self.assertEqual(select(SimpleNamespace(session_id="ses_fixture"), ordinary=True),
                         ["--session", "ses_fixture"])
        for opts in (SimpleNamespace(continue_session=True), SimpleNamespace(session_id="ses_fixture")):
            with self.assertRaises(ValueError):
                select(opts, ordinary=False)
        for value in ("", " ", "--prompt", "a\0b"):
            with self.assertRaises(ValueError):
                select(SimpleNamespace(session_id=value), ordinary=True)
        with self.assertRaises(ValueError):
            select(SimpleNamespace(continue_session=True, session_id="ses_fixture"), ordinary=True)

    def test_additive_native_launch_keeps_real_configuration_and_plugins(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            cfg=directory/"opencode"
            cfg.mkdir()
            (cfg/"cli.json").write_text('{"theme":{"name":"native"}, // comment\n"plugins":["existing", {"package":"file:///other","options":{"url":"https://fixture//ok"}},],}',encoding="utf-8")
            environ={"HOME":str(directory),"XDG_CONFIG_HOME":str(directory),
                     "OPENAI_API_KEY":"fixture-native","OPENCODE_CONFIG_CONTENT":'{"model":"existing/model"}',
                     "OPENCODE_CLI_CONFIG_CONTENT":'{"theme":{"mode":"dark"}}',"PATH":"/custom/bin"}
            env=TUI["native_extension_environment"](ROOT,Path("/project"),Path("/reports"),Path("/separate"),environ)
            for key,value in environ.items():
                if key!="OPENCODE_CLI_CONFIG_CONTENT":
                    self.assertEqual(env[key],value)
            overlay=json.loads(env["OPENCODE_CLI_CONFIG_CONTENT"])
            self.assertEqual(overlay["theme"],{"mode":"dark"})
            self.assertEqual(overlay["plugins"][:2],["existing",{"package":"file:///other","options":{"url":"https://fixture//ok"}}])
            self.assertTrue(overlay["plugins"][-1]["options"]["nativeExtension"])
            self.assertEqual(overlay["plugins"][-1]["options"]["updateChannel"],"pinned")
            self.assertEqual(env["OPENCODE_DISABLE_AUTOUPDATE"],"1")
            managed=TUI["native_extension_environment"](ROOT,Path("/project"),Path("/reports"),Path("/separate"),environ,managed_update=True)
            self.assertEqual(managed["CLI_OPEN_MANAGED_UPDATE"],"1")
            self.assertEqual(json.loads(managed["OPENCODE_CLI_CONFIG_CONTENT"])["plugins"][-1]["options"]["updateChannel"],"managed")
            self.assertNotIn("OPENCODE_DISABLE_MODELS_FETCH",env)
            self.assertNotIn("OPENCODE_CONFIG_PROJECT_DISABLE",env)
            self.assertNotIn("fixture-native",json.dumps(overlay))
            self.assertIn("// comment",(cfg/"cli.json").read_text())

    def test_native_overlay_plugin_precedence_and_no_duplicates(self):
        package=str(ROOT/"implementacion/tui")
        env={"HOME":"/home/operator","OPENCODE_CLI_CONFIG_CONTENT":json.dumps(
            {"plugins":["native",{"package":package,"options":{"old":True}}],"theme":{"name":"test"}})}
        result=TUI["native_extension_environment"](ROOT,Path("/project"),Path("/reports"),Path("/separate"),env)
        value=json.loads(result["OPENCODE_CLI_CONFIG_CONTENT"])
        self.assertEqual(len(value["plugins"]),2)
        self.assertEqual(value["plugins"][0],"native")
        self.assertEqual(value["theme"],{"name":"test"})
        self.assertTrue(value["plugins"][-1]["options"]["nativeExtension"])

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

    def test_pair_display_metadata_is_scope_bound_and_contains_no_credentials(self):
        args = (ROOT, Path("/project"), Path("/private-ui"), Path("/reports"),
                None, Path("/local.json"), {"HOME": "/home/operator", "OPENAI_API_KEY": "private"})
        meta = {"session": "ses_fixture", "model": "fixture", "scope": "text",
                "status": "/reports/interactive-status.json",
                "pair": {"scope": "status-only", "port": 1234}}
        env = TUI["launch_config"](*args, local_binding=(8080, "fixture"), native_session=meta)
        cfg = json.loads(env["OPENCODE_CLI_CONFIG_CONTENT"])["plugins"][0]["options"]
        self.assertEqual(cfg["nativeSession"]["pair"], meta["pair"])
        self.assertNotIn("OPENCODE_PASSWORD", env)
        self.assertNotIn("OPENAI_API_KEY", env)
        for pair in ({"scope": "admin", "port": 1234}, {"scope": "status-only", "port": True},
                     {"scope": "status-only", "port": 65536},
                     {"scope": "status-only", "port": 1234, "password": "private"}):
            with self.assertRaises(ValueError):
                TUI["launch_config"](*args, local_binding=(8080, "fixture"),
                                     native_session={**meta, "pair": pair})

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
