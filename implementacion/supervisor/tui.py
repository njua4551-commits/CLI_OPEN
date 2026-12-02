"""Launch the pinned native OpenCode TUI with a project-owned operator plugin.

The default preview remains unchanged. The explicit native-composer candidate
attaches to a private supervised local SDK host; it does not import provider
credentials or project configuration into the UI client.
"""
import json
import os
from pathlib import Path
import platform
import runpy
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def launch_config(root, project, home, reports, profile, local_profile, environ, *, show_context_metrics=False, local_binding=None, preview_chat_page=False, native_session=None, account_launcher=False):
    """Use explicit paths and a private native UI configuration."""
    options = {
        "runtime": str(root), "project": str(project),
        "reports": str(reports), "home": str(Path(environ["HOME"]).resolve()),
        "memoryState": str(Path(environ.get("XDG_STATE_HOME") or
                                Path(environ["HOME"]) / ".local/state").resolve()),
        "profile": str(profile) if profile else None,
        "localProfile": str(local_profile) if local_profile else None,
        "showContextMetrics": show_context_metrics is True,
        "localPort": local_binding[0] if local_binding else None,
        "localModel": local_binding[1] if local_binding else None,
        "previewChatPage": preview_chat_page is True,
    }
    if account_launcher:
        if not profile or local_profile or native_session or preview_chat_page:
            raise ValueError("Account launcher requires a dedicated OAuth profile.")
        options["accountLauncher"] = True
    if native_session is not None:
        required = {"session", "model", "scope", "status"}
        if not required <= set(native_session) <= required | {"pair"}:
            raise ValueError("Invalid native session display metadata.")
        if "pair" in native_session:
            pair = native_session["pair"]
            allowed_scope = ("status-only", "text-session") if native_session["scope"] == "text" else (
                ("text-session",) if native_session["scope"] == "account-text" else ())
            if (not isinstance(pair, dict) or set(pair) != {"scope", "port"}
                    or pair["scope"] not in allowed_scope or type(pair["port"]) is not int
                    or not 1 <= pair["port"] <= 65535):
                raise ValueError("Invalid native pairing display scope.")
        if native_session["scope"] == "text":
            if preview_chat_page or not local_binding or profile is not None or native_session.get("model") != local_binding[1]:
                raise ValueError("Native text composer requires one fixed local profile.")
        elif native_session["scope"] in ("account-read-test","account-text"):
            # Only display metadata. No account DB path, local provider, or other
            # account actions are forwarded into the UI process.
            if preview_chat_page or local_binding or profile is not None or local_profile is not None:
                raise ValueError("Account qualification UI requires an isolated display profile.")
        else:
            raise ValueError("Invalid native session display scope.")
        options["nativeSession"] = native_session
    env = {
        "PATH": "/usr/bin:/bin", "HOME": str(home),
        **{key: str(home / leaf) for key, leaf in (
            ("XDG_CONFIG_HOME", "config"), ("XDG_DATA_HOME", "data"),
            ("XDG_STATE_HOME", "state"), ("XDG_CACHE_HOME", "cache"))},
        "OPENCODE_CLIENT": "CLI_OPEN",
        "OPENCODE_CONFIG_PROJECT_DISABLE": "true",
        "OPENCODE_DISABLE_CLAUDE_CODE": "true",
        "OPENCODE_DISABLE_MODELS_FETCH": "true",
        "OPENCODE_DISABLE_FILEWATCHER": "true",
        "OPENCODE_CONFIG_CONTENT": json.dumps({
            "permissions": [{"action": "*", "resource": "*", "effect": "deny"}],
            "snapshots": False,
        }),
        "OPENCODE_CLI_CONFIG_CONTENT": json.dumps({
            "plugins": [{"package": str(root / "implementacion/tui"), "options": options}],
        }),
    }
    for key in ("TERM", "COLORTERM", "LANG", "LC_ALL", "LC_CTYPE"):
        if key in environ:
            env[key] = environ[key]
    return env


def parse_cli_jsonc(source):
    """Preserve strings, strip JSONC comments and trailing commas only."""
    import re
    tokens = re.compile(r'"(?:\\.|[^"\\])*"|//[^\r\n]*|/\*[\s\S]*?\*/|,|\s+|.', re.S)
    values = []
    for token in tokens.finditer(source):
        value = token.group()
        if value.startswith(("//", "/*")):
            values.append(" ")
        else:
            values.append(value)
    for i, value in enumerate(values):
        if value == ",":
            following = next((v for v in values[i+1:] if not v.isspace()), "")
            if following in ("}", "]"):
                values[i] = ""
    result = json.loads("".join(values))
    if not isinstance(result, dict):
        raise ValueError("Native CLI configuration must be an object.")
    return result


def native_extension_environment(root, project, reports, profile, environ, *, show_context_metrics=False,
                                 native_policy=None, account_limits=None, managed_update=False):
    """An additive native client overlay, not an isolated supervised host.

    Inherit the operator's normal OpenCode configuration, provider credentials,
    project, plugins and native permissions. Never copy those into the
    supervised host or its reports. The separate supervisor actions remain
    explicitly authorized and independently isolated.
    """
    env = dict(environ)
    # The official release is channel "latest"; source execution defaults to
    # "local". Use the same native storage namespace for ordinary CLI_OPEN
    # launches, honoring any explicit operator channel.
    env.setdefault("OPENCODE_TUI_CHANNEL", "latest")
    # Pinned binary respects this for background checks, not its manual dialog.
    env["OPENCODE_DISABLE_AUTOUPDATE"] = "1"
    env.pop("CLI_OPEN_MANAGED_UPDATE", None)
    if managed_update:
        env["CLI_OPEN_MANAGED_UPDATE"] = "1"
    home = Path(env["HOME"]).resolve()
    config_dir = Path(env.get("OPENCODE_CONFIG_DIR") or
                      (Path(env.get("XDG_CONFIG_HOME") or home/".config")/"opencode"))
    config = config_dir/"cli.json"
    overlay = parse_cli_jsonc(env.get("OPENCODE_CLI_CONFIG_CONTENT") or "{}")
    if "plugins" in overlay:
        plugins = overlay["plugins"]
    elif config.is_file():
        plugins = parse_cli_jsonc(config.read_text(encoding="utf-8")).get("plugins", [])
    else:
        plugins = []
    if not isinstance(plugins, list):
        raise ValueError("Native plugins must be an array; use tui --native-only to open the original configuration.")
    package = str(root/"implementacion/tui")
    # Preserve every unrelated plugin directive and the user's config overlay.
    plugins = [value for value in plugins if value != package and
               not (isinstance(value,dict) and value.get("package")==package)]
    overlay["plugins"] = [*plugins, {"package":package, "options":{
        "runtime":str(root),"project":str(project),"reports":str(reports),"home":str(home),
        "memoryState":str(Path(env.get("XDG_STATE_HOME") or home/".local/state").resolve()),
        "profile":str(profile),"localProfile":None,"nativeExtension":True,
        "updateChannel":"managed" if managed_update else "pinned",
        "showContextMetrics":show_context_metrics is True}}]
    if native_policy is not None:
        overlay["plugins"][-1]["options"]["nativePolicy"] = native_policy
        if "reasoning" in native_policy:
            env = native_reasoning_environment(root, env, native_policy)
    if "CLI_OPEN_N04_HOST" in env and native_policy is not None:
        # Only launch_selected creates this value. Original-runtime launches clear it.
        overlay["plugins"][-1]["options"]["memoryConsentDir"] = json.loads(env["CLI_OPEN_N04_HOST"])["consent"]
    if account_limits is not None:
        overlay["plugins"][-1]["options"]["accountLimits"] = account_limits
    env["OPENCODE_CLI_CONFIG_CONTENT"] = json.dumps(overlay,ensure_ascii=False)
    return env


def native_session_arguments(options, *, ordinary):
    """Delegate session selection to the pinned OpenCode root command."""
    resume = getattr(options, "continue_session", False)
    session = getattr(options, "session_id", None)
    if resume and session is not None:
        raise ValueError("Choose either --continue or --session.")
    if session is not None and (not isinstance(session, str) or not session.strip()
                                or session.startswith("-") or "\0" in session
                                or len(session) > 256):
        raise ValueError("Invalid native session ID.")
    if (resume or session is not None) and not ordinary:
        raise ValueError("Native session selection is available only in ordinary OpenCode mode.")
    return ["--continue"] if resume else ["--session", session] if session is not None else []


def launch(options, check_runtime):
    host = runpy.run_path(str(Path(__file__).with_name("platform_policy.py")))["current"]()
    if not host["supervised_candidate"] or os.geteuid() == 0:
        raise ValueError("TUI preview requires unprivileged native Linux x86_64; WSL is not qualified.")
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        raise ValueError("TUI preview requires an interactive terminal.")
    project = options.project.resolve(strict=True)
    if not project.is_dir():
        raise ValueError("Select an existing project directory.")
    profile = options.profile.expanduser().resolve() if options.profile else None
    account_launcher = getattr(options,"account_menu",False)
    if account_launcher:
        if options.local_profile:
            raise ValueError("Account menu is separate from local provider mode.")
        profile = profile or (Path.home()/".cli-open-chatgpt").resolve()
    local_profile = options.local_profile.expanduser().resolve(strict=True) if options.local_profile else None
    if local_profile is not None and not local_profile.is_file():
        raise ValueError("Select a local provider profile JSON file.")
    local_binding = (runpy.run_path(str(Path(__file__).with_name("local_profile.py")))["load"](local_profile)
                     if local_profile else None)
    preview_chat_page = getattr(options, "preview_chat_page", False)
    native_composer = getattr(options, "native_composer", False)
    account_chat = getattr(options, "native_account_composer", False)
    account_test = getattr(options, "native_account_read_test", False)
    mobile = getattr(options,"native_pair_mobile",False)
    if mobile and not (native_composer or account_chat):
        raise ValueError("Mobile pairing requires a native text composer, not a synthetic fixture.")
    if not mobile and any(getattr(options,k,None) is not None for k in
                          ("native_pair_bind","native_pair_cert","native_pair_key")):
        raise ValueError("Mobile TLS settings require explicit mobile pairing consent.")
    if mobile and getattr(options,"native_pair_observer",False):
        raise ValueError("Select one pairing scope at a time.")
    if (getattr(options,"native_account_include",[]) or getattr(options,"native_account_skill",[]) or
            getattr(options,"approve_account_context",False) or
            getattr(options,"native_account_memory",False)) and not account_chat:
        raise ValueError("Account context selection requires ordinary account composer.")
    if getattr(options,"native_account_delegate",False) and not account_chat:
        raise ValueError("Automatic account delegation requires --native-account-composer.")
    if account_chat and getattr(options,"native_account_fixture","read") != "read":
        raise ValueError("Synthetic fixture selection is not a conversation option.")
    if account_test or account_chat:
        if (profile is None or local_profile is not None or not getattr(options, "native_account_model", None)
                or not getattr(options, "approve_chatgpt", False) or not getattr(options, "accept_plan_output", False)):
            raise ValueError("Account read test requires a dedicated OAuth profile, exact model and explicit plan-use approval; no local provider.")
    elif (getattr(options, "native_account_model", None) or getattr(options, "approve_chatgpt", False)
          or getattr(options, "accept_plan_output", False) or getattr(options, "native_account_fixture", "read") != "read"):
        raise ValueError("Account options require a native account mode.")
    if (any(getattr(options, flag, False) for flag in
            ("native_memory", "native_memory_persist", "no_native_memory", "native_memory_write"))
            or any(getattr(options, flag, None) is not None for flag in
                   ("native_context_tokens", "native_generation_tokens"))
            or getattr(options, "native_reasoning", "off") != "off"
            or getattr(options, "native_llama_thinking", "default") != "default"
            or getattr(options, "native_provider_effort", [])
            or getattr(options, "native_pair_observer", False)) and not native_composer:
        raise ValueError("Native memory and model limits require --native-composer.")
    if native_composer and (not local_binding or preview_chat_page or profile is not None):
        raise ValueError("The native composer candidate requires --local-profile, without an account profile or parallel chat page.")
    if preview_chat_page and not local_binding:
        raise ValueError("The experimental chat page requires --local-profile.")
    selected_skills = getattr(options, "native_selected_skill", [])
    if bool(selected_skills) != bool(getattr(options, "approve_native_skills", False)):
        raise ValueError("N11 requires selected skill documents and explicit disclosure approval")
    if os.environ.get("CLI_OPEN_N11_SNAPSHOT") is not None:
        raise ValueError("N11 snapshot must be created by the trusted launcher")
    token_policy = bool(getattr(options, "native_token_economy", False) or
                        getattr(options, "native_token_metrics", False))
    if any(name in os.environ for name in ("CLI_OPEN_N16_ECONOMY", "CLI_OPEN_N16_METRICS")) and not token_policy:
        raise ValueError("Select N16 token policy explicitly using the native source TUI flags.")
    adaptive = native_policy_selection(options).get("reasoning")
    if adaptive and (selected_skills or getattr(options, "native_budget_profile", None) is not None):
        raise ValueError("N06 automatic reasoning currently requires ordinary native source mode, not a scoped/guarded launch.")
    resource_governor = getattr(options, "native_resource_governor", False)
    if resource_governor and (selected_skills or getattr(options, "native_budget_profile", None)):
        raise ValueError("N15 ordinary resource selection cannot alter an already scoped launch.")
    source_candidate = bool(selected_skills or getattr(options, "native_code_mode", False) or token_policy or adaptive or resource_governor)
    if source_candidate and (profile or local_profile or account_launcher or account_chat or account_test
                            or native_composer or preview_chat_page or getattr(options, "native_only", False)):
        raise ValueError("N06/N11/N12/N16 require the native source TUI")
    if source_candidate and getattr(options, "native_budget_profile", None) is None:
        if (getattr(options, "native_review_plan", None) is not None or os.environ.get("CLI_OPEN_N09_PROFILE") is not None
                or os.environ.get("CLI_OPEN_N10_HOST") is not None):
            raise ValueError("N09/N10 cannot fall back to the unbound N11 TUI")
        if selected_skills:
            # Do not restart a source selection that carries approved documents.
            return runpy.run_path(str(ROOT / "implementacion/native-integration/n09/runtime.py"))["launch_selected"](options, project)
        reports = Path(tempfile.mkdtemp(prefix="cli-open-tui-reports-", dir="/tmp")).resolve()
        if reports.is_relative_to(project) or reports.is_relative_to(ROOT):
            reports.rmdir()
            raise ValueError("Private reports must be outside the project and runtime.")
        pins = json.loads((ROOT / "implementacion/pins.json").read_text())
        binary = ROOT / ".fase1" / pins["opencode"]["relative"]
        try:
            return account_menu(options, check_runtime, binary, project,
                                (Path.home()/".cli-open-chatgpt").resolve(), None, None, reports, native=True)
        finally:
            print("CLI_OPEN reports: " + str(reports), file=sys.stderr)
    if (getattr(options, "native_review_plan", None) is not None
            and getattr(options, "native_budget_profile", None) is None):
        raise ValueError("N10 review plan requires the private native budget candidate")
    if os.environ.get("CLI_OPEN_N10_HOST") is not None:
        raise ValueError("N10 host descriptor must be created by the trusted launcher")
    if getattr(options, "native_budget_profile", None) is not None:
        if profile or local_profile or account_launcher or account_chat or account_test or native_composer or preview_chat_page:
            raise ValueError("N09 candidate cannot be combined with another supervised mode")
        return runpy.run_path(str(ROOT / "implementacion/native-integration/n09/runtime.py"))["launch"](options, project)
    if os.environ.get("CLI_OPEN_N09_PROFILE") is not None:
        raise ValueError("Use --native-budget-profile; ordinary pinned engine has no N09 host binding")
    native_only = getattr(options,"native_only",False)
    native_default = not (account_launcher or account_chat or account_test or native_composer or
                          preview_chat_page or local_profile or profile)
    if native_only and not native_default:
        raise ValueError("--native-only cannot be combined with a supervised provider profile.")
    session_args = native_session_arguments(options, ordinary=native_default)
    checks = check_runtime()
    if not checks["ready_for_integration_tests"]:
        raise ValueError("Pinned runtime is not ready; run doctor --require-ready.")
    pins = json.loads((ROOT / "implementacion/pins.json").read_text())
    binary = ROOT / ".fase1" / pins["opencode"]["relative"]
    if not os.environ.get("HOME"):
        raise ValueError("HOME is required.")
    if native_only:
        return subprocess.run([str(binary), *session_args],cwd=project,env=dict(os.environ),check=False).returncode
    reports = Path(tempfile.mkdtemp(prefix="cli-open-tui-reports-", dir="/tmp"))
    if reports.is_relative_to(project) or (profile and reports.is_relative_to(profile)):
        reports.rmdir()
        raise ValueError("Private report directory must be outside the project and OAuth profile.")
    if native_default:
        print("Original OpenCode TUI: normal providers, sessions, project and permissions; integrated CLI_OPEN source by default.",file=sys.stderr)
        print("Ordinary native turns use OpenCode's own policies, not CLI_OPEN supervised budgets.",file=sys.stderr)
        try:
            return account_menu(options,check_runtime,binary,project,
                                (Path.home()/".cli-open-chatgpt").resolve(),None,None,reports,native=True)
        finally:
            print("CLI_OPEN reports: "+str(reports),file=sys.stderr)
    print("CLI_OPEN native TUI preview. Open /cli-open or Ctrl+P > CLI_OPEN control center.",
          file=sys.stderr)
    if account_chat:
        print("Native ChatGPT conversation: bounded account usage; only explicitly selected immutable files/skills. Independent text workers: "+
              ("auto" if options.native_account_delegate else "off"),file=sys.stderr)
    elif account_test:
        print("Native ChatGPT qualification: one synthetic tool, at most two account requests; no project disclosure.", file=sys.stderr)
    elif native_composer:
        print("Experimental native composer: fixed local text model " + local_binding[1], file=sys.stderr)
        print("Native text history is stored in the private reports directory. The session is bounded; no file or remote access.", file=sys.stderr)
    elif preview_chat_page:
        print("Experimental supervised chat page: " + local_binding[1], file=sys.stderr)
    else:
        print("Original OpenCode interface. CLI_OPEN supervisor actions remain in the control center.", file=sys.stderr)
        if local_binding:
            print("Configured supervised local model: " + local_binding[1], file=sys.stderr)
    if not native_composer and not account_test and not account_chat:
        print("The default native composer is NOT a supervised CLI_OPEN session.", file=sys.stderr)
    else:
        print("Candidate native session: not yet qualified for production. No automatic fallback.", file=sys.stderr)
    print("No account credentials are imported into the UI host.", file=sys.stderr)
    print("Private reports remain at " + str(reports), file=sys.stderr)
    try:
        with tempfile.TemporaryDirectory(prefix="cli-open-tui-host-", dir="/tmp") as temp:
            home = Path(temp)
            workspace = home / "workspace"
            workspace.mkdir(mode=0o700)
            if account_test or account_chat:
                native = runpy.run_path(str(Path(__file__).with_name("native_interactive.py")))
                return native["launch_account_read"](ROOT, binary, home, workspace, reports, profile, options,
                    lambda session: launch_config(ROOT, project, home, reports, None, None, os.environ,
                        native_session=session))
            if native_composer:
                native = runpy.run_path(str(Path(__file__).with_name("native_interactive.py")))
                return native["launch"](ROOT, binary, home, workspace, reports, local_binding, options,
                    lambda session: launch_config(ROOT, project, home, reports, profile, local_profile, os.environ,
                        show_context_metrics=getattr(options, "show_context_metrics", False),
                        local_binding=local_binding, native_session=session), project=project)
            if account_launcher:
                return account_menu(options,check_runtime,binary,project,profile,home,workspace,reports)
            env = launch_config(ROOT, project, home, reports, profile, local_profile, os.environ,
                                show_context_metrics=getattr(options, "show_context_metrics", False),
                                local_binding=local_binding, preview_chat_page=preview_chat_page)
            return subprocess.run([str(binary), "--standalone"], cwd=workspace, env=env,
                                  check=False).returncode
    finally:
        print("CLI_OPEN reports: " + str(reports), file=sys.stderr)


def validate_reasoning_selection(value):
    import re
    keys = {"providerID", "modelID", "maxEffort"}
    if (not isinstance(value, dict) or set(value) != keys or
            any(not isinstance(value[key], str) or
                not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:/@+\-]{0,255}", value[key])
                for key in ("providerID", "modelID")) or
            value["maxEffort"] not in ("low", "medium", "high")):
        raise ValueError("Invalid N06 exact provider/model/effort selection.")
    return dict(value)


def native_reasoning_environment(root, environ, policy):
    """Append an explicitly selected plugin through native virtual config.

    Native ConfigPluginSource combines entries across config documents.
    Keep other directives and existing provider configuration untouched.
    Never write config, credentials, or reasoning preferences into the project.
    """
    env = dict(environ)
    selected = validate_reasoning_selection(policy["reasoning"])
    overlay = parse_cli_jsonc(env.get("OPENCODE_CONFIG_CONTENT") or "{}")
    plugins = overlay.get("plugins", [])
    if not isinstance(plugins, list):
        raise ValueError("Native server plugin directives must be an array.")
    package = str(root / "implementacion/native-integration/adaptive-reasoning")
    # Replace only this exact launcher-managed target within the inherited
    # virtual document. Other user-managed plugins/config sources stay native.
    plugins = [value for value in plugins if value != package and
               not (isinstance(value, dict) and value.get("package") == package)]
    overlay["plugins"] = [*plugins, {"package": package, "options": {
        "enabled": True, "models": [selected], "metrics": policy.get("tokenMetrics") is True}}]
    env["OPENCODE_CONFIG_CONTENT"] = json.dumps(overlay, ensure_ascii=False)
    return env


def native_policy_selection(options):
    policy = {"economy": getattr(options, "native_token_economy", False) is True,
              "tokenMetrics": getattr(options, "native_token_metrics", False) is True,
              "sourceDiscovery": getattr(options, "native_code_mode", False) is True}
    if getattr(options, "native_resource_governor", False) is True:
        policy["resourceGovernor"] = True
    selected = getattr(options, "native_adaptive_reasoning", None)
    if selected is not None:
        if not isinstance(selected, (tuple, list)) or len(selected) != 3:
            raise ValueError("Invalid N06 reasoning selection.")
        policy["reasoning"] = validate_reasoning_selection(dict(zip(
            ("providerID", "modelID", "maxEffort"), selected)))
    return policy


def apply_native_policy(options, data):
    """Only an ordinary native launcher can call this after an explicit handoff."""
    from types import SimpleNamespace
    keys = {"action", "economy", "tokenMetrics", "sourceDiscovery", "approved"}
    if (not isinstance(data, dict) or not keys <= set(data) <= keys | {"reasoning", "resourceGovernor"} or
            ("resourceGovernor" in data and type(data["resourceGovernor"]) is not bool) or
            data["action"] != "native-policy" or data["approved"] is not True or
            any(type(data[k]) is not bool for k in keys - {"action"})):
        raise ValueError("Invalid native policy selection.")
    reasoning = validate_reasoning_selection(data["reasoning"]) if "reasoning" in data else None
    if (getattr(options, "native_budget_profile", None) or getattr(options, "native_review_plan", None)
            or getattr(options, "native_selected_skill", []) or getattr(options, "native_account_composer", False)
            or getattr(options, "native_composer", False) or getattr(options, "local_profile", None)
            or getattr(options, "profile", None) or getattr(options, "account_menu", False)
            or getattr(options, "native_only", False) or getattr(options, "native_release_archive", None)):
        raise ValueError("Native policy restart cannot change an authorized or isolated session.")
    selected = SimpleNamespace(**vars(options))
    selected.native_token_economy = data["economy"]
    selected.native_token_metrics = data["tokenMetrics"]
    selected.native_code_mode = data["sourceDiscovery"]
    selected.native_resource_governor = data.get("resourceGovernor", False)
    selected.native_adaptive_reasoning = [reasoning[key] for key in ("providerID", "modelID", "maxEffort")] if reasoning else None
    # Never replay a startup-selected session on a policy change.
    selected.continue_session = False
    selected.session_id = None
    return selected


def restore_native_policy(options, project, environ):
    """Read only the pinned native UI's explicitly applied launch preferences.

    Native storage remains the sole writer. Never restore scopes, consent,
    credentials, review plans or N09 admissions. Explicit launch choices win.
    """
    import re
    import stat
    if any(native_policy_selection(options).values()):
        return options
    if (any(getattr(options, flag, None) for flag in (
            "native_only", "native_release_archive", "native_budget_profile", "native_review_plan",
            "native_selected_skill", "native_account_composer", "native_composer",
            "local_profile", "profile", "account_menu", "preview_chat_page"))
            or any(name in environ for name in ("CLI_OPEN_N09_PROFILE", "CLI_OPEN_N10_HOST",
                                                "CLI_OPEN_N11_SNAPSHOT", "CLI_OPEN_N04_HOST"))):
        return options
    channel = environ.get("OPENCODE_TUI_CHANNEL", "latest")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", channel):
        return options
    home = environ.get("HOME")
    if not home or not Path(home).is_absolute():
        return options
    state = Path(environ.get("XDG_STATE_HOME") or Path(home) / ".local/state")
    if not state.is_absolute():
        return options
    file = state / "opencode" / channel / "tui/plugin.cli-open.control-center.preferences-v1.json"
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate native preference field")
            result[key] = value
        return result
    try:
        parent = file.parent.resolve(strict=True)
        if parent != file.parent or parent.is_relative_to(Path(project).resolve()) or parent.is_relative_to(ROOT):
            return options
        info = parent.stat()
        if info.st_uid != os.geteuid() or info.st_mode & 0o022:
            return options
        fd = os.open(file, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
                    or info.st_nlink != 1 or info.st_mode & 0o022 or not 2 <= info.st_size <= 16384):
                return options
            raw = stream.read(16385)
            if len(raw) != info.st_size:
                return options
        value = json.loads(raw, object_pairs_hook=unique)
        if not isinstance(value, dict) or value.get("restoreOnLaunch") is not True:
            return options
        policy = value.get("approvedPolicy")
        if (not isinstance(policy, dict) or "action" in policy or "approved" in policy):
            return options
        selected = apply_native_policy(options, {**policy, "action": "native-policy", "approved": True})
        # These are the operator's fresh launch arguments, not a replay.
        selected.continue_session = getattr(options, "continue_session", False)
        selected.session_id = getattr(options, "session_id", None)
        return selected
    except (OSError, ValueError, TypeError, RecursionError):
        # Corrupt or unavailable preferences never grant capabilities.
        return options


def initial_native_policy(options, project, environ):
    """Plain ordinary TUI starts with integrated native capabilities.

    Explicit launch options and previously approved saved policy (including
    all-off) take precedence. This selects a source candidate, not a grant.
    Never restore or create a guarded profile, consent, credentials or plan.
    """
    restored = restore_native_policy(options, project, environ)
    if restored is not options or any(native_policy_selection(options).values()):
        return restored
    if (any(getattr(options, flag, None) for flag in (
            "native_only", "native_release_archive", "native_budget_profile", "native_review_plan",
            "native_selected_skill", "native_account_composer", "native_account_read_test",
            "native_composer", "local_profile", "profile", "account_menu", "preview_chat_page"))
            or any(name in environ for name in ("CLI_OPEN_N09_PROFILE", "CLI_OPEN_N10_HOST",
                                                "CLI_OPEN_N11_SNAPSHOT", "CLI_OPEN_N04_HOST"))):
        return options
    selected = apply_native_policy(options, {"action": "native-policy", "approved": True,
                  "economy": True, "tokenMetrics": False, "sourceDiscovery": True})
    selected.continue_session = getattr(options, "continue_session", False)
    selected.session_id = getattr(options, "session_id", None)
    return selected


def guarded_policy_selection(options, data):
    """Translate a one-shot ordinary UI handoff into the existing N09 launch."""
    import re
    fields = {"action", "session", "budgetProfile", "reviewPlan", "approved"}
    if (not isinstance(data, dict) or set(data) != fields or data["action"] != "guarded-native"
            or data["approved"] is not True or not isinstance(data["session"], str)
            or not re.fullmatch(r"ses_[A-Za-z0-9_-]{1,128}", data["session"])):
        raise ValueError("Invalid guarded native handoff.")
    for key in ("budgetProfile", "reviewPlan"):
        value = data[key]
        if value is None and key == "reviewPlan":
            continue
        if (not isinstance(value, str) or not 1 <= len(value) <= 4096
                or "\0" in value or not Path(value).is_absolute()):
            raise ValueError("Guarded handoff requires explicit absolute private profile paths.")
    selected = apply_native_policy(options, {"action": "native-policy", "approved": True,
                  "economy": False, "tokenMetrics": False, "sourceDiscovery": False})
    selected.native_budget_profile = Path(data["budgetProfile"])
    selected.native_review_plan = Path(data["reviewPlan"]) if data["reviewPlan"] is not None else None
    selected.session_id = data["session"]
    # Existing N09/N10 launch checks exact profile, project, session, target,
    # permissions, private plan and budget; no new profile or grant is minted.
    return selected


def account_limit_ceiling(options):
    defaults = (("requests", "native_session_requests", 1, 8, 8),
                ("seconds", "native_session_seconds", 1, 300, 300),
                ("output", "native_session_output_tokens", 512, 32768, 8192))
    result = {}
    for key, name, low, high, fallback in defaults:
        value = getattr(options, name, fallback)
        if type(value) is not int or value < low:
            raise ValueError("Invalid supervised account launcher limit.")
        result[key] = min(value, high)
    return result


def approved_account_limits(options, data):
    ceiling = account_limit_ceiling(options)
    if "limits" not in data:
        return ceiling
    limits = data["limits"]
    if not isinstance(limits, dict) or set(limits) != set(ceiling):
        raise ValueError("Invalid account limit selection.")
    for key, low in (("requests", 1), ("seconds", 1), ("output", 512)):
        if type(limits[key]) is not int or not low <= limits[key] <= ceiling[key]:
            raise ValueError("Account selection exceeds launcher bounds.")
    return limits


def account_menu(options,check_runtime,binary,project,profile,home,workspace,reports,*,native=False):
    """An operator-only TUI handoff; OAuth stays in the existing owner."""
    import re
    import stat
    from types import SimpleNamespace
    handoff=reports/"account-launch.json"
    auth=runpy.run_path(str(Path(__file__).with_name("chatgpt_text.py")))
    def read_handoff():
        try:
            fd=os.open(handoff,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        except FileNotFoundError:
            return None
        with os.fdopen(fd,"rb") as source:
            info=os.fstat(source.fileno())
            if (not stat.S_ISREG(info.st_mode) or info.st_uid!=os.geteuid()
                    or info.st_nlink!=1 or info.st_mode&0o077 or not 1<=info.st_size<=16384):
                raise ValueError("Invalid account menu handoff.")
            def unique(pairs):
                result = {}
                for key, value in pairs:
                    if key in result:
                        raise ValueError("Duplicate menu handoff field.")
                    result[key] = value
                return result
            data=json.loads(source.read(16385), object_pairs_hook=unique)
        handoff.unlink()
        return data
    # No silent login or inference. The launcher may reopen after explicit
    # login; a normal TUI exit exits the supervisor.
    current = SimpleNamespace(**vars(options))
    if native:
        selected = initial_native_policy(current, project, os.environ)
        if selected is not current:
            print("CLI_OPEN: selected ordinary integrated runtime policy (defaults or approved preferences).", file=sys.stderr)
        current = selected
    for index in range(4):
        if native:
            policy = native_policy_selection(current)
            if index:
                current.continue_session = False
                current.session_id = None
            if any(policy.values()):
                runtime = runpy.run_path(str(ROOT / "implementacion/native-integration/n09/runtime.py"))
                code = runtime["launch_selected"](current, project, settings=(reports, profile, policy, account_limit_ceiling(options)))
            else:
                if not check_runtime()["ready_for_integration_tests"]:
                    raise ValueError("Pinned runtime is not ready; no automatic fallback.")
                original_env = dict(os.environ)
                original_env.pop("CLI_OPEN_N04_HOST", None)
                env=native_extension_environment(ROOT,project,reports,profile,original_env,
                    show_context_metrics=getattr(current,"show_context_metrics",False),
                    native_policy=policy, account_limits=account_limit_ceiling(options))
                args = native_session_arguments(current, ordinary=True)
                code=subprocess.run([str(binary), *args],cwd=project,env=env,check=False).returncode
        else:
            env=launch_config(ROOT,project,home,reports,profile,None,os.environ,account_launcher=True)
            code=subprocess.run([str(binary),"--standalone"],cwd=workspace,env=env,check=False).returncode
        if code:
            return code
        data=read_handoff()
        if data is None:
            return 0
        if isinstance(data, dict) and data.get("action") == "native-policy":
            if not native:
                raise ValueError("Runtime policy changes require the ordinary native launcher.")
            current = apply_native_policy(current, data)
            continue
        if isinstance(data, dict) and data.get("action") == "guarded-native":
            if not native:
                raise ValueError("Guarded native selection requires the ordinary native launcher.")
            return launch(guarded_policy_selection(current, data), check_runtime)
        if data=={"action":"login"}:
            try:
                auth["invoke"](SimpleNamespace(command="chatgpt-login",profile=profile,seconds=300))
            except (ValueError,OSError) as error:
                print(str(error),file=sys.stderr)
            continue
        fields = {"action","model","files","skills","memory","delegate","approved"}
        if (not isinstance(data,dict) or set(data) not in (fields, fields | {"limits"})
                or data["action"]!="start" or data["approved"] is not True or
                not isinstance(data["model"],str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}",data["model"])
                or not isinstance(data["files"],list) or len(data["files"])>8
                or any(not isinstance(x,str) or len(x)>240 for x in data["files"])
                or not isinstance(data["skills"],list) or len(data["skills"])>4
                or any(not isinstance(x,str) or len(x)>4096 or not Path(x).is_absolute() for x in data["skills"])
                or type(data["memory"]) is not bool or type(data["delegate"]) is not bool):
            raise ValueError("Invalid account model/scope selection.")
        # The native launcher independently checks model catalog, private
        # profile, source paths and resources before admitting any request.
        limits = approved_account_limits(options, data)
        selected=SimpleNamespace(**vars(options))
        # A separate supervised account session cannot inherit a source policy route.
        selected.native_token_economy = False
        selected.native_token_metrics = False
        selected.native_code_mode = False
        selected.native_adaptive_reasoning = None
        selected.native_resource_governor = False
        selected.account_menu=False
        selected.continue_session=False
        selected.session_id=None
        selected.native_account_composer=True
        selected.native_account_model=data["model"]
        selected.profile=profile
        selected.native_account_include=data["files"]
        selected.native_account_skill=[Path(x) for x in data["skills"]]
        selected.native_account_memory=data["memory"]
        selected.native_account_delegate=data["delegate"]
        selected.approve_account_context=bool(data["files"] or data["skills"])
        selected.approve_chatgpt=True
        selected.accept_plan_output=True
        selected.native_session_requests=limits["requests"]
        selected.native_session_seconds=limits["seconds"]
        selected.native_session_output_tokens=limits["output"]
        return launch(selected,check_runtime)
    raise ValueError("Account menu restart limit reached.")
