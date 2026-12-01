"""Deterministic capability inventory and supervisor identity.

This module is presentation only. It never grants a permission: the pinned
OpenCode permission rules and the supervisor remain the execution authority.
"""

import json

MAX_IDENTITY_BYTES = 1600
OPTIONAL_CAPABILITY_IDS = ("glob", "grep", "skill", "run_read_batch", "subagent")
MAX_FIELD = 96

# Implemented in the pinned engine but outside every supervised profile.
DISABLED_TOOLS = (
    "shell", "edit", "write", "patch", "todowrite", "question",
    "webfetch", "websearch", "experimental_image_generate",
)

OPERATOR_ONLY = (
    ("model and route", "select the local port, alias, budget profile and deadlines"),
    ("file scope", "authorize the source, --include files and proposal root"),
    ("publication", "approve and publish reviewed Git changes"),
    ("remote inference", "approve destination, credential, budget and disclosure"),
    ("memory", "store, select and inject context envelopes"),
    ("skills and catalog", "select skill documents and query the public catalog"),
    ("elevation", "operate Polkit, UAC or macOS authorization outside the model"),
)


def _field(value):
    text = str(value).replace("\r", " ").replace("\n", " ").strip()
    text = "".join(character for character in text if character >= " " and character != "\x7f")
    return text[:MAX_FIELD]


def _enabled(value):
    return value if isinstance(value, str) else ("on" if value else "off")


def profile_name(*, informational=False, responses=False, project=False, skills=(), code_mode=False, mcp=None):
    if informational:
        return "informational"
    if responses:
        return "responses"
    if project:
        return "project-read"
    return "file-read"


def authorized_tools(*, informational=False, project=False, responses=False, skills=(), code_mode=False, mcp=None):
    """Return the names the provider may see for this profile, in stable order."""
    if informational:
        return []
    names = ["glob", "grep", "read"] if project else ["read"]
    if responses and skills:
        names.append("skill")
    if responses and code_mode:
        names.append("run_read_batch")
    # The only MCP tool in scope is the fixed synthetic append probe. External
    # MCP tools stay unverified and are never announced by this registry.
    if mcp == "allow":
        names.append("probe_append")
    return names


def restrict_project_search(tools, selection):
    """Narrow a fresh project's native read profile; never add authority."""
    if selection is None:
        return list(tools)
    search = {"none": (), "glob": ("glob",), "grep": ("grep",), "both": ("glob", "grep")}
    if selection not in search or "read" not in tools:
        raise ValueError("invalid project search selection")
    return [name for name in tools if name not in ("glob", "grep") or name in search[selection]]


def oauth_guidance_catalog():
    """Existing OAuth routes only; not a tool registry or an execution grant."""
    return {
        "selected-files": "Operator selects project files and approves disclosure and one additional text request; supervisor supplies bounded snapshots, not native tool calls.",
        "reviewed-development": "Operator separately starts chatgpt-develop with selected files, budget and fixed validator; reviewed proposal, isolated validation, no automatic publication.",
    }


def discovery_requirements():
    rows = {row["name"]: row["detail"] for row in inventory()}
    return {
        "local_profiles": {
            "read": {"profile": "file-read/project-read", "requires": rows["read"], "executor": "native OpenCode"},
            "glob": {"profile": "project-read", "requires": rows["glob"], "executor": "native OpenCode"},
            "grep": {"profile": "project-read", "requires": rows["grep"], "executor": "native OpenCode"},
            "skill": {"profile": "local Responses", "requires": rows["skill"], "executor": "native OpenCode"},
            "run_read_batch": {"profile": "local Responses Code Mode", "requires": rows["run_read_batch"], "executor": "bounded native Code Mode"},
            "subagent": {"profile": "local delegated read", "requires": rows["subagent"], "executor": "supervisor via native child sessions"},
        },
        "oauth_routes": oauth_guidance_catalog(),
        "approval": "Operator grants scope and disclosure; supervisor enforces. None of these are callable tools in OAuth text.",
        "mcp": rows["mcp"],
        "unqualified": "Native OAuth tool sessions, external MCP, shell/write/patch tool execution and privilege broker.",
    }


def inventory(*, informational=False, project=False, responses=False, skills=(), code_mode=False, mcp=None):
    """Describe every relevant capability without implying execution authority."""
    tools = authorized_tools(informational=informational, project=project, responses=responses,
                             skills=skills, code_mode=code_mode, mcp=mcp)
    rows = [
        {"name": "read", "status": "available" if "read" in tools else "indirect",
         "detail": "read the authorized source snapshot"},
        {"name": "glob", "status": "available" if "glob" in tools else "conditional",
         "detail": "project snapshots only; requires --include"},
        {"name": "grep", "status": "available" if "grep" in tools else "conditional",
         "detail": "project snapshots only; requires --include"},
        {"name": "skill", "status": "available" if "skill" in tools else "denied",
         "detail": "local Responses tasks with an explicitly selected skill document"},
        {"name": "run_read_batch", "status": "available" if "run_read_batch" in tools else "conditional",
         "detail": "local Responses Code Mode only"},
        {"name": "mcp", "status": "available" if mcp == "allow" else "denied" if mcp == "deny" else "unverified",
         "detail": "only the fixed synthetic append probe; external MCP is unqualified"},
        {"name": "subagent", "status": "indirect",
         "detail": "supervisor-run child read sessions; not a model tool"},
    ]
    for name in DISABLED_TOOLS:
        rows.append({"name": name, "status": "disabled",
                     "detail": "registered in OpenCode, outside the supervised profile"})
    rows.extend((
        {"name": "memory", "status": "operator",
         "detail": "project memory and context envelopes are injected by the operator"},
        {"name": "guided_profile_selection", "status": "indirect",
         "detail": "TUI can request user approval for a fresh local read-only profile"},
        {"name": "native_registry_observation", "status": "indirect",
         "detail": "Private SDK registry and actual provider exposure recorded per fresh task; no execution grant"},
        {"name": "capability_activation", "status": "not-implemented",
         "detail": "the model cannot activate, disable or widen capabilities"},
        {"name": "privilege_broker", "status": "not-implemented",
         "detail": "OS administrative elevation remains with the user"},
    ))
    return rows


def identity(*, model, provider, engine, system, machine, profile, scope,
             tools, budgets, isolation, memory="none in this task", text_only=False):
    """Render compact supervisor-owned descriptive metadata, not authority.

    Local tasks use a system message. The OAuth text bridge carries this
    description as part of its single input, not a privileged system message.
    Neither rendering grants permissions or contains private paths or credentials.
    """
    if text_only and tools:
        raise ValueError("text-only identity cannot advertise tools")
    if text_only:
        architecture = (
            "Route: OAuth text bridge via OpenCode SDK; provider runs inference. Gateway mediates other profiles, not this route.",
            "Current callable tools: 0. Native registry size: unknown (not observed in this text profile).",
            "Optional capability IDs in OTHER approved profiles: " + json.dumps(OPTIONAL_CAPABILITY_IDS),
            "Other profiles: read snapshots; glob/grep project search; skill: selected doc in local Responses; run_read_batch: local Responses Code Mode; subagent: indirect read worker.",
            "MCP: fixed synthetic probe only; external MCP unqualified.",
            "Operator may select another profile, public skill lookup or OAuth proposal/correction (local validation and review).",
            "Not implemented: model-controlled capability activation and privilege broker.",
        )
    else:
        architecture = (
            "Architecture: CLI_OPEN supervisor enforces scope/budgets; OpenCode runs tools; Gateway mediates inference.",
            "Project memory: operator-selected stored facts or bounded text history; not model weights.",
            "Optional capability IDs in OTHER approved profiles: " + json.dumps(OPTIONAL_CAPABILITY_IDS),
            "Optional does not mean callable now. glob/grep: project search; skill/run_read_batch: local Responses; subagent: indirect read-only worker.",
            "The guided TUI can request a fresh approved profile. External MCP is unverified; shell/write are not authorized; no web, network or arbitrary program access.",
            "Not implemented: model-controlled capability activation and privilege broker.",
        )
    authority = (
        ("Authority: operator approves disclosure, OAuth plan use and scope; supervisor enforces.",
         "Model may recommend, never grant, widen or activate capabilities. Never claim unavailable tools.")
        if text_only else
        ("Authority: user/operator approves; supervisor enforces. The model may recommend, never authorize.",
         "You cannot grant, widen, activate or bypass a capability. If a capability is missing,",
         "explain what you need; a new authorized task may be required. Never claim an unavailable tool.")
    )
    visible = ", ".join(_field(name) for name in tools) or "none"
    block = "\n".join((
        "[CLI_OPEN supervisor context]",
        "Agent ID: CLI_OPEN",
        f"Engine: {_field(engine)}",
        f"Model: {_field(model)}",
        f"Provider: {_field(provider)}",
        f"Host: {_field(system)} {_field(machine)}. Profile: {_field(profile)}.",
        f"Authorized scope: {_field(scope)}.",
        f"Tools exposed by the supervisor: {visible}.",
        f"Budgets: {_field(budgets)}.",
        f"Isolation: {_field(isolation)}.",
        f"Memory: {_field(memory)}.",
        *architecture,
        *authority,
    ))
    if len(block.encode("utf-8")) > MAX_IDENTITY_BYTES:
        raise ValueError("supervisor/identity: exceeds the compact identity budget")
    return block
