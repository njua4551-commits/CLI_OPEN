"""Own a fresh native text session and its authenticated, persistent local gateway.

The upstream is a separately started loopback model; the supervisor never
starts, reconfigures or kills an unrelated model server. No remote credentials.
"""
from contextlib import closing, contextmanager
from functools import lru_cache
import base64
import http.client
import json
import os
from pathlib import Path
import re
import runpy
import secrets
import select
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent


def mobile_environment(options, stage):
    """Stage only the operator-selected TLS identity for the scoped mobile listener."""
    if not getattr(options,"native_pair_mobile",False):
        return {}
    import ipaddress
    import ssl
    import stat
    address = ipaddress.IPv4Address(getattr(options,"native_pair_bind",None))
    networks = tuple(ipaddress.IPv4Network(n) for n in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16"))
    if not any(address in n for n in networks):
        raise ValueError("Mobile pairing requires an explicit RFC1918 IPv4 address.")
    for name, target, private in (("native_pair_cert","mobile-cert.pem",False),
                                  ("native_pair_key","mobile-key.pem",True)):
        selected = getattr(options,name,None)
        if selected is None:
            raise ValueError("Mobile pairing requires a TLS certificate and private key.")
        fd = os.open(selected.expanduser(),os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        with os.fdopen(fd,"rb") as source:
            info=os.fstat(source.fileno())
            if (not stat.S_ISREG(info.st_mode) or info.st_uid!=os.geteuid() or
                    not 1<=info.st_size<=131072 or (private and (info.st_mode&0o077 or info.st_nlink!=1))):
                raise ValueError("Invalid mobile TLS file permissions or size.")
            data=source.read(131073)
            if len(data)>131072:
                raise ValueError("Oversized mobile TLS file.")
        out=os.open(stage/target,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(out,"wb") as dest:
            dest.write(data)
    context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(stage/"mobile-cert.pem",stage/"mobile-key.pem")
    return {"CLI_OPEN_INTERACTIVE_MOBILE_BIND":str(address),
            "CLI_OPEN_INTERACTIVE_MOBILE_CERT":str(stage/"mobile-cert.pem"),
            "CLI_OPEN_INTERACTIVE_MOBILE_KEY":str(stage/"mobile-key.pem")}



def wait_ready(child, seconds=15):
    end = time.monotonic() + seconds
    raw = bytearray()
    while time.monotonic() < end and child.poll() is None:
        if not select.select([child.stdout], [], [], 0.1)[0]:
            continue
        data = os.read(child.stdout.fileno(), 64)
        if not data:
            break
        raw.extend(data)
        if b"\n" in raw or len(raw) > 64:
            match = re.fullmatch(rb"LISTEN ([0-9]+)\n", raw)
            if match is not None and 1 <= int(match[1]) <= 65535:
                return int(match[1])
            break
    raise ValueError("Interactive child failed readiness; no fallback started.")


@lru_cache(maxsize=1)
def ledger_type():
    return runpy.run_path(str(HERE.parent / "gateway/task_ledger.py"))["Ledger"]


def budget_status(ledger, model, session):
    """Read-only presentation; the live ledger remains the authority."""
    with closing(sqlite3.connect(ledger.as_uri() + "?mode=ro", uri=True, timeout=0.2)) as db:
        with db:
            db.execute("BEGIN")
            limits = db.execute("SELECT request_limit,byte_limit,token_limit,expires,closed FROM task").fetchall()
            if len(limits) != 1:
                raise ValueError("Invalid interactive ledger")
            requests, size, tokens, expires, closed = limits[0]
            # Use the same accounting predicate as gateway admission.
            used, input_bytes, output_tokens = ledger_type().reserved(db)
            measured, held, pending, failed = db.execute("""
                SELECT coalesce(sum(CASE WHEN o.status='complete' AND c.operation IS NOT NULL
                           THEN o.completion_tokens ELSE 0 END),0),
                       coalesce(sum(CASE WHEN o.status!='complete' OR c.operation IS NULL
                           THEN o.output_limit ELSE 0 END),0),
                       coalesce(sum(o.status='reserved'),0),
                       coalesce(sum(o.status NOT IN ('reserved','complete')),0)
                FROM operation o LEFT JOIN interactive_completion c ON c.operation=o.id
            """).fetchone()
            last = db.execute("SELECT finish_reason FROM interactive_completion ORDER BY operation DESC LIMIT 1").fetchone()
            truncated = last == ("length",)
    state = ("expired" if time.time() >= expires else "closed" if closed else
             "blocked" if failed else "pending" if pending else
             "exhausted" if used >= requests or input_bytes >= size or output_tokens >= tokens else "active")
    return {"version": 1, "session": session, "model": model, "scope": "text",
            "state": state, "expires": expires, "requests": [used, requests],
            "input_bytes": [input_bytes, size], "output_charged": [output_tokens, tokens],
            "output_measured": measured, "output_held": held, "last_truncated": truncated}


def publish_status(ledger, target, model, session, *, closed=False):
    try:
        report = budget_status(ledger, model, session)
    except (OSError, sqlite3.Error, ValueError):
        report = {"version": 1, "session": session, "model": model, "scope": "text", "state": "unknown"}
    if closed:
        report["state"] = "closed"
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=target.parent,
                                         prefix=".interactive-status-", delete=False) as stream:
            temp = Path(stream.name)
            json.dump(report, stream, ensure_ascii=True, separators=(",", ":"))
        os.replace(temp, target)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def confirm_gateway(port, token):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
    try:
        connection.request("HEAD", "/v1/chat/completions", headers={"Authorization": "Bearer " + token})
        with connection.getresponse() as response:
            if response.status != 204:
                raise ValueError("Interactive gateway did not confirm its owned ledger.")
    finally:
        connection.close()


def confirm_native_session(port, password, session, directory, model, provider="cli-open-local"):
    """Verify the exact native HTTP session before launching the terminal."""
    auth = base64.b64encode(("opencode:" + password).encode()).decode()
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        connection.request("GET", "/api/session/" + session,
                           headers={"Authorization": "Basic " + auth})
        with connection.getresponse() as response:
            raw = response.read(131073)
            if response.status != 200 or len(raw) > 131072:
                raise ValueError("Native session was not visible before TUI startup.")
        info = json.loads(raw)["data"]
        if (info["id"] != session or info["location"]["directory"] != str(directory)
                or info["model"]["providerID"] != provider
                or info["model"]["id"] != model):
            raise ValueError("Native startup session binding mismatch.")
    finally:
        connection.close()


def native_ui_environment(env, lease):
    # The pinned TUI supports an explicit initial native route. Never launch
    # this profile on its home/new-session composer.
    return {**env, "OPENCODE_PASSWORD": lease.password,
            "OPENCODE_ROUTE": json.dumps({"type": "session", "sessionID": lease.session})}


def confirm_upstream(port, model):
    """Bounded, metadata-only readiness check. No inference or retry."""
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        connection.request("GET", "/v1/models")
        with connection.getresponse() as response:
            raw = response.read(65537)
            if response.status != 200 or len(raw) > 65536:
                raise ValueError("Local model catalog unavailable or oversized.")
        catalog = json.loads(raw)
        if not isinstance(catalog, dict) or not isinstance(catalog.get("data"), list):
            raise ValueError("Invalid local model catalog.")
        if not any(isinstance(item, dict) and item.get("id") == model for item in catalog["data"]):
            raise ValueError(f"Local server on port {port} does not advertise the selected model.")
    except (OSError, http.client.HTTPException) as exc:
        raise ValueError(f"Local model server unavailable at 127.0.0.1:{port} ({type(exc).__name__}). Start it before launching the TUI.") from None
    finally:
        connection.close()


@contextmanager
def open_session(root, home, workspace, reports, binding, options, *, project=None):
    upstream_port, model = binding
    confirm_upstream(upstream_port, model)
    seconds = getattr(options, "native_session_seconds", 300)
    requests = getattr(options, "native_session_requests", 16)
    output = getattr(options, "native_session_output_tokens", 8192)
    if type(seconds) is not int or not 1 <= seconds <= 1800:
        raise ValueError("Interactive admission lifetime must be between 1 and 1800 seconds.")
    budgets = runpy.run_path(str(HERE / "text_budgets.py"))
    budget = budgets["native_budget"](SimpleNamespace(
        budget_profile="normal", max_requests=requests, max_output_tokens=output,
        stream_bytes=1024 * 1024,
        model_context_tokens=getattr(options, "native_context_tokens", None),
        model_output_tokens=getattr(options, "native_generation_tokens", None)), user_instruction=True)
    managed = runpy.run_path(str(HERE / "task_owner.py"))["managed"]
    pins = json.loads((root / "implementacion/pins.json").read_text())
    bun = root / ".fase1" / pins["bun"]["relative"]
    sdk = root / ".fase1/opencode/packages/sdk"
    ledger = reports / "interactive.sqlite"
    status = reports / "interactive-status.json"
    identity = secrets.token_hex(16)
    session, placement = "ses_" + secrets.token_hex(16), "wrk_" + secrets.token_hex(16)
    token, password = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    stage = home / "native-host"
    stage.mkdir(mode=0o700)
    (stage / "node_modules/@opencode").mkdir(parents=True)
    for name, target in {"@opencode/sdk": sdk, "@opencode/core": sdk.parent / "core",
                         "@opencode/ai": sdk.parent / "ai", "@opencode/schema": sdk.parent / "schema",
                         "effect": sdk / "node_modules/effect"}.items():
        (stage / "node_modules" / name).symlink_to(target)
    for module in ("native_interactive.ts", "task_sdk.ts","mobile_pair.mjs","pair_scope.mjs"):
        shutil.copyfile(HERE / module, stage / module)
    clean_env = {"PATH": "/usr/bin:/bin", "HOME": str(home),
                 **{key: str(home / leaf) for key, leaf in (
                     ("XDG_CONFIG_HOME", "config"), ("XDG_DATA_HOME", "data"),
                     ("XDG_STATE_HOME", "state"), ("XDG_CACHE_HOME", "cache"))},
                 "OPENCODE_CONFIG_PROJECT_DISABLE": "true", "OPENCODE_DISABLE_CLAUDE_CODE": "true",
                 "OPENCODE_DISABLE_MODELS_FETCH": "true", "OPENCODE_DISABLE_FILEWATCHER": "true"}
    gateway_args = [sys.executable, "-I", "-B", str(root / "implementacion/gateway"),
                    "--interactive", "--listen", "0", "--port", str(upstream_port), "--model", model,
                    "--task-id", identity, "--task-state", str(ledger), "--task-owner", session, placement,
                    "--create-task", "--task-budget", *map(str, (budget["task_requests"],
                    budget["task_input_bytes"], budget["task_output_tokens"])), "--task-seconds", str(seconds)]
    gateway_env = {**clean_env, "CLI_OPEN_GATEWAY_TASK_TOKEN": token,
                   "CLI_OPEN_GATEWAY_TIMEOUT_SECONDS": str(min(seconds, 120)),
                   **{name: str(budget[key]) for key, name in budgets["GATEWAY_ENV"].items()}}
    reasoning = getattr(options, "native_reasoning", "off")
    efforts = getattr(options, "native_provider_effort", [])
    if reasoning not in ("off", "auto", "low", "medium", "high") or any(
            value not in ("low", "medium", "high") for value in efforts):
        raise ValueError("Invalid native reasoning policy.")
    if efforts and reasoning == "off":
        raise ValueError("Provider effort declaration requires native reasoning.")
    thinking = getattr(options, "native_llama_thinking", "default")
    if thinking not in ("default", "auto", "on", "off"):
        raise ValueError("Invalid llama.cpp thinking policy.")
    if thinking == "auto" and reasoning == "off":
        raise ValueError("Adaptive llama.cpp thinking requires a native reasoning mode.")
    if thinking != "default" and efforts:
        raise ValueError("Use one provider reasoning control at a time.")
    gateway_env["CLI_OPEN_INTERACTIVE_LLAMA_THINKING"] = thinking
    gateway_env["CLI_OPEN_INTERACTIVE_REASONING"] = reasoning
    gateway_env["CLI_OPEN_INTERACTIVE_PROVIDER_EFFORTS"] = ",".join(sorted(set(efforts)))
    if project is not None:
        if not project.is_dir():
            raise ValueError("Native memory requires an existing selected project.")
        state = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state").resolve()
        store = state / "cli-open/memoria"
        preferences = runpy.run_path(str(HERE / "native_memory_preference.py"))
        if preferences["resolve"](project, store, options):
            gateway_env.update(CLI_OPEN_INTERACTIVE_MEMORY_PROJECT=str(project.resolve(strict=True)),
                               CLI_OPEN_INTERACTIVE_MEMORY_STORE=str(store))
            if getattr(options, "native_memory_write", False):
                gateway_env["CLI_OPEN_INTERACTIVE_MEMORY_WRITE"] = "1"
        elif getattr(options, "native_memory_write", False):
            raise ValueError("Native memory writing requires enabled local retrieval.")
    elif any(getattr(options, flag, False) for flag in
             ("native_memory", "native_memory_persist", "no_native_memory", "native_memory_write")):
        raise ValueError("Native memory requires an explicitly selected project.")
    try:
        with managed(gateway_args, env=gateway_env, stdout=subprocess.PIPE, umask=0o077) as gateway:
            gateway_port = wait_ready(gateway)
            if gateway_port == upstream_port:
                raise ValueError("Gateway cannot own its upstream port.")
            confirm_gateway(gateway_port, token)
            host_env = {**clean_env, "CLI_OPEN_INTERACTIVE_DIRECTORY": str(workspace),
                        "CLI_OPEN_INTERACTIVE_DATABASE": str(reports / "native.sqlite"),
                        "CLI_OPEN_INTERACTIVE_SDK": str(sdk), "CLI_OPEN_INTERACTIVE_MODEL": model,
                        "CLI_OPEN_INTERACTIVE_SESSION": session, "CLI_OPEN_INTERACTIVE_WORKSPACE": placement,
                        "CLI_OPEN_INTERACTIVE_BEARER": token, "CLI_OPEN_INTERACTIVE_PASSWORD": password,
                        "CLI_OPEN_INTERACTIVE_GATEWAY": str(gateway_port),
                        "CLI_OPEN_INTERACTIVE_OUTPUT": str(budget["generation_tokens"]),
                        "CLI_OPEN_INTERACTIVE_CONTEXT": str(budget["context_tokens"]),
                        "CLI_OPEN_INTERACTIVE_PAIR_OBSERVER": "1" if getattr(options, "native_pair_observer", False) else "0",
                        "CLI_OPEN_INTERACTIVE_PAIR_SECONDS": str(seconds),
                        "CLI_OPEN_INTERACTIVE_STATUS": str(status),
                        **mobile_environment(options,stage)}
            with managed([str(bun), "--no-install", str(stage / "native_interactive.ts")],
                         graceful=True, env=host_env, cwd=workspace, stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE, umask=0o077) as host:
                host_port = wait_ready(host)
                confirm_native_session(host_port, password, session, workspace, model)
                publish_status(ledger, status, model, session)
                yield SimpleNamespace(host_port=host_port, session=session, model=model,
                    password=password, status=status, ledger=ledger, gateway=gateway, host=host,
                    managed=managed)
    finally:
        publish_status(ledger, status, model, session, closed=True)


def pair_ui_options(options, port):
    scope = ("text-session" if getattr(options, "native_pair_mobile", False) else
             "status-only" if getattr(options, "native_pair_observer", False) else None)
    return {"pair": {"scope": scope, "port": port}} if scope else {}


def launch(root, binary, home, workspace, reports, binding, options, ui_environment, *, project=None):
    with open_session(root, home, workspace, reports, binding, options, project=project) as lease:
        ui_env = ui_environment({"session": lease.session, "model": lease.model,
                                 "scope": "text", "status": str(lease.status),
                                 **pair_ui_options(options, lease.host_port)})
        # Temporary native-server lease, not a provider credential.
        ui_env = native_ui_environment(ui_env, lease)
        args = [str(binary), "--server", "http://127.0.0.1:" + str(lease.host_port),
                "--session", lease.session]
        with lease.managed(args, graceful=True, cwd=workspace, env=ui_env, umask=0o077) as tui:
            while tui.poll() is None:
                if lease.gateway.poll() is not None or lease.host.poll() is not None:
                    raise ValueError("Interactive host or gateway stopped; session closed without fallback.")
                publish_status(lease.ledger, lease.status, lease.model, lease.session)
                time.sleep(0.5)
            return tui.returncode


def validate_account_completion(report, *, require_native):
    """An existing private receipt is not automatically proof of a clean turn."""
    if (not isinstance(report, dict) or report.get("scope") != "account-text"
            or report.get("closed") is not True or report.get("blocked") is not False
            or report.get("pending") is not False
            or type(report.get("requests")) is not int or report["requests"] < 0
            or type(report.get("settledRequests")) is not int
            or report["requests"] != report["settledRequests"]
            or type(report.get("turns")) is not int or report["turns"] < 0
            or report.get("nativeConfirmationRequired") is not require_native
            or (require_native and (report.get("nativeConfirmedTurns") != report["turns"]
                                   or report.get("nativeConfirmationPending") is not False))):
        raise ValueError("Account turn completion not verified; inspect the private report. No automatic retry.")


def launch_account_read(root, binary, home, workspace, reports, profile, options, ui_environment):
    """One-turn account qualification; reuse the native host and bounded OAuth read gate."""
    account = runpy.run_path(str(HERE / "chatgpt_text.py"))
    owner = runpy.run_path(str(HERE / "task_owner.py"))
    model = options.native_account_model
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", model):
        raise ValueError("Invalid account catalog model.")
    conversation = getattr(options,"native_account_composer",False)
    requests = getattr(options,"native_session_requests",16)
    output = getattr(options,"native_session_output_tokens",8192)
    if conversation and (not 1 <= requests <= 16 or not 512 <= output <= 32768):
        raise ValueError("Account conversation requires bounded request and reported-output limits.")
    fixture = getattr(options,"native_account_fixture","read")
    questions = {"read":"Devuelve únicamente la línea que contiene el archivo input.txt.",
                 "skill":"Devuelve únicamente el identificador de validación del procedimiento de inventario.",
                 "batch":"Procesa input.txt mediante una operación por lotes de solo lectura y devuelve únicamente su línea."}
    if fixture not in questions:
        raise ValueError("Invalid synthetic account tool fixture.")
    seconds = options.native_session_seconds
    if not 1 <= seconds <= 300:
        raise ValueError("Account qualification lifetime is limited to 300 seconds.")
    catalog_options = SimpleNamespace(command="chatgpt-models", profile=profile, seconds=30)
    catalog = account["invoke"](catalog_options)
    selected = next((row for row in catalog["models"] if row.get("id") == model), None)
    if not selected or not isinstance(selected.get("upstream"), str):
        raise ValueError("Selected account catalog model is not available.")
    profile = account["validate_profile"](catalog_options)
    ledger = runpy.run_path(str(HERE.parent / "gateway/task_ledger.py"))
    ledger["validate_ancestors"](profile.parent)
    before = owner["private_info"](profile, directory=True)
    with _account_lock(profile, before):
        db = profile / "native.sqlite"
        owner["private_info"](db)
        for suffix in ("-wal", "-shm", "-journal"):
            try:
                owner["private_info"](db.with_name(db.name + suffix))
            except FileNotFoundError:
                pass
        # This qualification must never display another account session. Reuse
        # a dedicated account profile, not an ordinary OpenCode session DB.
        with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as conn:
            if any(conn.execute("SELECT 1 FROM " + table + " LIMIT 1").fetchone()
                   for table in ("session_v2","workspace","job","automation")):
                raise ValueError("Account qualification requires an empty dedicated session/workspace profile; no records were removed.")
        try:
            governor = owner["RESOURCE_LIMITS"]["admit"](seconds, mode="enforce")
        except owner["ResourceAdmissionError"] as exc:
            raise ValueError("Account qualification resource admission unavailable.") from exc
        try:
            pins = json.loads((root / "implementacion/pins.json").read_text())
            bun = root / ".fase1" / pins["bun"]["relative"]
            sdk = root / ".fase1/opencode/packages/sdk"
            stage = home / "native-account-host"
            stage.mkdir(mode=0o700)
            (stage / "node_modules/@opencode").mkdir(parents=True)
            for name, target in {"@opencode/sdk":sdk, "@opencode/core":sdk.parent/"core",
                                 "@opencode/ai":sdk.parent/"ai", "@opencode/schema":sdk.parent/"schema",
                                 "effect":sdk/"node_modules/effect"}.items():
                (stage/"node_modules"/name).symlink_to(target)
            for name in ("native_interactive.ts","task_sdk.ts","oauth_read_probe.ts","oauth_read_probe.mjs",
                         "chatgpt_text_transport.mjs","responses_tool_guard.mjs","task_request_policy.mjs","sse_frames.mjs",
                         "task_skills.ts","task_code_mode.ts","account_conversation.mjs","account_tool_turn.mjs","mobile_pair.mjs","pair_scope.mjs","account_native_binding.mjs"):
                shutil.copyfile(HERE/name,stage/name)
            scope_env = {}
            if conversation:
                scope = runpy.run_path(str(HERE/"account_scope.py"))["capture"](options)
                path = stage/"approved-scope.json"
                fd = os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
                with os.fdopen(fd,"w",encoding="utf-8") as out:
                    json.dump(scope,out,ensure_ascii=False)
                scope_env["CLI_OPEN_INTERACTIVE_ACCOUNT_SCOPE"] = str(path)
            session, placement = "ses_"+secrets.token_hex(16), "wrk_"+secrets.token_hex(16)
            password = secrets.token_urlsafe(32)
            status = reports/"account-read-status.json"
            env = {"PATH":"/usr/bin:/bin","HOME":str(home),
                   **{key:str(home/leaf) for key,leaf in (
                       ("XDG_CONFIG_HOME","config"),("XDG_DATA_HOME","data"),
                       ("XDG_STATE_HOME","state"),("XDG_CACHE_HOME","cache"))},
                   "OPENCODE_CONFIG_PROJECT_DISABLE":"true","OPENCODE_DISABLE_CLAUDE_CODE":"true",
                   "OPENCODE_DISABLE_MODELS_FETCH":"true","OPENCODE_DISABLE_FILEWATCHER":"true",
                   "CLI_OPEN_INTERACTIVE_ACCOUNT_TEST":"0" if conversation else "1",
                   "CLI_OPEN_INTERACTIVE_ACCOUNT_CHAT":"1" if conversation else "0",
                   "CLI_OPEN_INTERACTIVE_ACCOUNT_REQUESTS":str(requests),
                   "CLI_OPEN_INTERACTIVE_ACCOUNT_OUTPUT_LIMIT":str(output),
                   "CLI_OPEN_INTERACTIVE_ACCOUNT_DELEGATE":"1" if getattr(options,"native_account_delegate",False) else "0",
                   "CLI_OPEN_INTERACTIVE_ACCOUNT_FIXTURE":fixture,
                   "CLI_OPEN_INTERACTIVE_ACCOUNT_UPSTREAM":selected["upstream"],
                   "CLI_OPEN_INTERACTIVE_ACCOUNT_SECONDS":str(seconds),
                   "CLI_OPEN_INTERACTIVE_ACCOUNT_REPORTS":str(reports),
                   "CLI_OPEN_INTERACTIVE_DIRECTORY":str(workspace),
                   "CLI_OPEN_INTERACTIVE_DATABASE":str(db),"CLI_OPEN_INTERACTIVE_SDK":str(sdk),
                   "CLI_OPEN_INTERACTIVE_MODEL":model,"CLI_OPEN_INTERACTIVE_SESSION":session,
                   "CLI_OPEN_INTERACTIVE_WORKSPACE":placement,"CLI_OPEN_INTERACTIVE_PASSWORD":password,
                   "CLI_OPEN_INTERACTIVE_OUTPUT":"512","CLI_OPEN_INTERACTIVE_CONTEXT":"16000",
                   "CLI_OPEN_INTERACTIVE_PAIR_SECONDS":str(seconds),
                   **scope_env, **mobile_environment(options,stage)}
            if conversation:
                env["CLI_OPEN_ACCOUNT_CONTEXT_BRIDGE"]=str(HERE/"account_memory.py")
                if getattr(options,"native_account_memory",False):
                    state=Path(os.environ.get("XDG_STATE_HOME") or Path.home()/".local/state").resolve()
                    env.update(CLI_OPEN_INTERACTIVE_MEMORY_PROJECT=str(Path(options.project).resolve(strict=True)),
                               CLI_OPEN_INTERACTIVE_MEMORY_STORE=str(state/"cli-open/memoria"),
                               CLI_OPEN_INTERACTIVE_MEMORY_WRITE="1")
            until = time.monotonic()+seconds
            managed = owner["managed"]
            with managed([str(bun),"--no-install",str(stage/"native_interactive.ts")], graceful=True,
                         graceful_timeout=8, env=env,cwd=workspace,stdin=subprocess.PIPE,stdout=subprocess.PIPE,umask=0o077) as host:
                host_port = wait_ready(host)
                confirm_native_session(host_port,password,session,workspace,model,provider="openai")
                lease = SimpleNamespace(session=session,password=password)
                ui_env = native_ui_environment(ui_environment({"session":session,"model":model,
                       "scope":"account-text" if conversation else "account-read-test",
                       "status":str(reports/"account-live-status.json" if conversation else status),
                       **pair_ui_options(options, host_port)}),lease)
                if conversation:
                    print("Enter a normal question in the native composer. Max account requests: "+str(requests)+
                          "; reported output stop threshold: "+str(output)+" (not a hard upstream cap).",file=sys.stderr)
                else:
                    print("In the ordinary native composer type exactly: "+questions[fixture],file=sys.stderr)
                with managed([str(binary),"--server",f"http://127.0.0.1:{host_port}","--session",session],
                             graceful=True,cwd=workspace,env=ui_env,umask=0o077) as tui:
                    while tui.poll() is None:
                        if host.poll() is not None or time.monotonic()>=until:
                            raise ValueError("Account qualification ended; no fallback or retry.")
                        governor.poll()
                        time.sleep(.25)
                    result = tui.returncode
            cleanup = account["verify_probe_cleanup"](db,reports)
            print("Native account fixture cleanup: "+cleanup,file=sys.stderr)
            if cleanup != "verified-absent":
                raise ValueError("Account fixture cleanup not verified; inspect the private report before another test.")
            if not status.is_file():
                raise ValueError("Native account qualification receipt missing; inspect private reports. No automatic retry.")
            receipt = json.loads(status.read_text())
            if conversation:
                validate_account_completion(receipt, require_native=not (
                    getattr(options,"native_account_include",[]) or getattr(options,"native_account_skill",[])
                    or getattr(options,"native_account_delegate",False)))
            elif receipt.get("verified") is not True:
                raise ValueError("Native account tool qualification not verified; inspect the private report. No automatic retry.")
            return result
        finally:
            governor.close()


@contextmanager
def _account_lock(profile, before):
    import fcntl
    fd = os.open(profile, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        if not os.path.samestat(before,os.fstat(fd)):
            raise ValueError("Account profile changed.")
        try:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("Another account operation owns the profile.") from None
        yield
    finally:
        os.close(fd)
