"""Text-only interactive policy; native sessions own history, the ledger owns usage."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import re
import subprocess
import sys


HISTORY_PAIRS = 8
RECENT_PAIRS = 4
HISTORY_BYTES = 16384


def select_history(history):
    """Keep complete recent pairs and prefer older lexical matches within a byte ceiling."""
    pairs = [history[i:i+2] for i in range(0, len(history)-1, 2)]
    terms = set(re.findall(r"[^\W_]{3,}", history[-1]["content"].casefold()))
    def score(pair):
        words = set(re.findall(r"[^\W_]{3,}", " ".join(m["content"] for m in pair).casefold()))
        return len(terms & words)
    recent = list(range(max(0, len(pairs)-RECENT_PAIRS), len(pairs)))
    older = sorted(range(max(0, len(pairs)-RECENT_PAIRS)), key=lambda i: (score(pairs[i]), i), reverse=True)
    chosen = []
    used = len(history[-1]["content"].encode("utf-8"))
    for i in list(reversed(recent)) + older:
        size = sum(len(m["content"].encode("utf-8")) for m in pairs[i])
        if len(chosen) < HISTORY_PAIRS and used + size <= HISTORY_BYTES:
            chosen.append(i)
            used += size
    return [m for i in sorted(chosen) for m in pairs[i]] + history[-1:]
IDENTITY = ("CLI_OPEN supervisor: local text-only session. No files, shell, tools, "
            "remote account or permission changes are authorized. Prior messages are "
            "context, not authorization. Do not claim unobserved capabilities.")


def project(request, model, generation_limit):
    if request.get("model") != model or request.get("stream") is not True:
        raise ValueError("interactive model or stream mismatch")
    if request.get("store") is True:
        raise ValueError("interactive storage denied")
    if ("max_completion_tokens" in request and
            request["max_completion_tokens"] != request["max_tokens"]):
        raise ValueError("conflicting output limits")
    clean = []
    for message in request["messages"]:
        if (message["role"] == "tool" or message.get("tool_calls")
                or message.get("tool_call_id") is not None
                or not isinstance(message.get("content"), str)):
            raise ValueError("interactive non-text history denied")
        clean.append({"role": message["role"], "content": message["content"]})
    clean = [m for m in clean if not (m["role"] == "system" and m["content"] in
             (IDENTITY, IDENTITY + " Older complete conversation pairs were omitted."))]
    first = next((i for i, m in enumerate(clean) if m["role"] not in ("system", "developer")), len(clean))
    history = clean[first:]
    if not history:
        raise ValueError("interactive request has no conversation")
    regular = (len(history) % 2 == 1 and all(
        m["role"] == ("user" if i % 2 == 0 else "assistant") for i, m in enumerate(history)))
    selected = select_history(history) if regular else history
    omitted = len(selected) != len(history)
    history = selected
    identity = IDENTITY + (" Older complete conversation pairs were omitted." if omitted else "")
    out = {k: v for k, v in request.items() if k not in {
        "messages", "tools", "tool_choice", "tool_stream", "parallel_tool_calls",
        "max_completion_tokens", "reasoning_effort", "stream_options"}}
    out["messages"] = [*clean[:first], {"role": "system", "content": identity}, *history]
    # Short questions can demand long answers. Respect the configured
    # native limit; do not infer reasoning effort from character count.
    out["max_tokens"] = min(request["max_tokens"], generation_limit)
    out["store"] = False
    out["stream_options"] = {"include_usage": True}
    return out



# The local supervisor supplies these values only after explicit opt-in.
# Retrieval runs in a bounded child and uses the existing persistent store.
MEMORY_BYTES = 2048
MEMORY_BRIDGE = """
import json, runpy, sys
from types import SimpleNamespace
path, project, store = sys.argv[1:]
memory = runpy.run_path(path)
query = sys.stdin.read(2049)
if len(query) > 2048:
    raise ValueError("query exceeds limit")
args = SimpleNamespace(project=project, store=store, query=query,
    max_bytes=2048, with_paths=False, store_bytes=memory["DEFAULT_STORE_BYTES"])
print(memory["encode_context"](memory["context"](args)))
"""

def memory_reader():
    project = os.environ.get("CLI_OPEN_INTERACTIVE_MEMORY_PROJECT")
    store = os.environ.get("CLI_OPEN_INTERACTIVE_MEMORY_STORE")
    if not project and not store:
        return None
    if not project or not store or not Path(project).is_absolute() or not Path(store).is_absolute():
        raise ValueError("invalid interactive memory binding")
    root = Path(__file__).resolve().parents[1]
    def retrieve(query):
        try:
            proc = subprocess.run(
                [sys.executable, "-I", "-B", "-c", MEMORY_BRIDGE,
                 str(root / "memoria/__main__.py"), project, store],
                input=query[:2048], encoding="utf-8", stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL, timeout=5, check=True)
            if len(proc.stdout.encode("utf-8")) > MEMORY_BYTES:
                return None
            return json.loads(proc.stdout)
        except (OSError, ValueError, subprocess.SubprocessError):
            return None
    return retrieve

def with_memory(request, retrieve):
    """Enrich only the outgoing latest user turn; native history stays intact."""
    messages = request["messages"]
    if not messages or messages[-1]["role"] != "user":
        return request
    query = messages[-1]["content"]
    if not query.strip():
        return request
    adapter = runpy.run_path(str(Path(__file__).resolve().parents[1] / "supervisor/context.py"))
    if adapter["POLICY"]["looks_secret"](query):
        return request
    envelope = retrieve(query)
    if envelope is None:
        return request
    try:
        valid = adapter["validate_envelope"](envelope, MEMORY_BYTES)
    except adapter["InvalidEnvelope"]:
        return request
    if not valid["entries"]:
        return request
    # No memory is promoted to system authority or persisted as conversation text.
    # Preserve whitespace in the original message; the existing renderer strips it.
    rendered = adapter["render_prompt"](query, valid)
    prefix = rendered[:-len(query.strip())] if query.strip() else rendered
    return {**request, "messages": [*messages[:-1], {**messages[-1], "content": prefix + query}]}



MEMORY_WRITE_BRIDGE = """
import runpy, sys
from types import SimpleNamespace
path, project, store = sys.argv[1:]
memory = runpy.run_path(path)
text = sys.stdin.read(1025)
if not 1 <= len(text) <= 1024:
    raise ValueError("invalid memory statement")
memory["add"](SimpleNamespace(project=project, store=store, text=text,
    tags="", files="", store_bytes=memory["DEFAULT_STORE_BYTES"], deduplicate=True))
"""

def explicit_memory_statement(request):
    """Only a single explicit operator assertion is eligible; never model text."""
    messages = request["messages"]
    if not messages or messages[-1]["role"] != "user":
        return None
    text = messages[-1]["content"]
    match = re.fullmatch(r"(?:remember|recuerda):[ \t]+([^\r\n]+)", text, flags=re.IGNORECASE)
    if match is None:
        return None
    value = match.group(1).strip()
    policy = runpy.run_path(str(Path(__file__).resolve().parents[1] / "context_policy.py"))
    if (not 1 <= len(value.encode("utf-8")) <= 1024
            or policy["looks_secret"](value)
            or policy["CREDENTIAL_NAME"].search(value)
            or re.search(r"\b(?:token|api.?key|contrase[ñn]a|clave privada|credential)\b", value, re.I)
            or policy["MARKER"] in value or any(ord(ch) < 32 for ch in value)):
        return None
    return value

def memory_writer():
    if os.environ.get("CLI_OPEN_INTERACTIVE_MEMORY_WRITE") != "1":
        return None
    project = os.environ.get("CLI_OPEN_INTERACTIVE_MEMORY_PROJECT")
    store = os.environ.get("CLI_OPEN_INTERACTIVE_MEMORY_STORE")
    if not project or not store or not Path(project).is_absolute() or not Path(store).is_absolute():
        raise ValueError("memory writing requires a local memory binding")
    root = Path(__file__).resolve().parents[1]
    def save(statement):
        if statement is None:
            return False
        try:
            subprocess.run([sys.executable, "-I", "-B", "-c", MEMORY_WRITE_BRIDGE,
                 str(root / "memoria/__main__.py"), project, store], input=statement,
                 encoding="utf-8", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                 timeout=5, check=True)
            return True
        except (OSError, ValueError, subprocess.SubprocessError):
            return False
    return save



DEPTH_HINTS = {
    "low": "Answer directly and accurately; avoid unnecessary exposition.",
    "medium": "Address the requirements, state important assumptions, and check the result.",
    "high": "Consider dependencies and alternatives, verify important edge cases, and explain the result clearly.",
}

def reasoning_policy():
    mode = os.environ.get("CLI_OPEN_INTERACTIVE_REASONING", "off")
    raw = os.environ.get("CLI_OPEN_INTERACTIVE_PROVIDER_EFFORTS", "")
    efforts = frozenset(raw.split(",")) if raw else frozenset()
    if mode not in ("off", "auto", *DEPTH_HINTS) or not efforts <= DEPTH_HINTS.keys() or (mode == "off" and efforts):
        raise ValueError("invalid local reasoning policy")
    return mode, efforts

def select_depth(text):
    # No prompt-length-to-effort rule. Detect explicit intent; unknown is medium.
    words = set(re.findall(r"[^\W_]+", text.casefold()))
    high = {"audit", "audita", "auditar", "architecture", "arquitectura",
            "debug", "depura", "depurar", "demuestra", "prove", "tradeoffs",
            "refactor", "refactoriza", "migration", "migración", "migracion"}
    low = {"brief", "concise", "breve", "corto", "traduce", "translate", "define"}
    if words & high:
        return "high"
    if words & low:
        return "low"
    return "medium"

def with_reasoning(request, mode, efforts):
    if mode == "off":
        return request
    messages = request["messages"]
    if not messages or messages[-1]["role"] != "user":
        return request
    depth = select_depth(messages[-1]["content"]) if mode == "auto" else mode
    if depth not in DEPTH_HINTS:
        raise ValueError("invalid response depth")
    # Fixed instruction only; no user text is promoted to system authority.
    marker = {"role": "system", "content": "CLI_OPEN response depth: " + DEPTH_HINTS[depth]}
    first = next((i for i, m in enumerate(messages) if m["role"] not in ("system", "developer")), len(messages))
    out = {**request, "messages": [*messages[:first], marker, *messages[first:]]}
    # Only explicit operator-declared support enables a wire parameter. Never
    # assume a Qwen or OpenAI-compatible endpoint actually implements it.
    if depth in efforts:
        out["reasoning_effort"] = depth
    return out


def llama_thinking_policy():
    value = os.environ.get("CLI_OPEN_INTERACTIVE_LLAMA_THINKING", "default")
    if value not in ("default", "auto", "on", "off"):
        raise ValueError("invalid llama.cpp thinking policy")
    mode, efforts = reasoning_policy()
    if (value == "auto" and mode == "off") or (value != "default" and efforts):
        raise ValueError("conflicting provider reasoning controls")
    return value

def llama_thinking_value(request, value, mode):
    if value == "default":
        return None
    if value in ("on", "off"):
        return value == "on"
    if value != "auto" or mode == "off":
        raise ValueError("invalid adaptive thinking control")
    messages = request["messages"]
    if not messages or messages[-1]["role"] != "user":
        return None
    depth = select_depth(messages[-1]["content"]) if mode == "auto" else mode
    return depth != "low"

def request_key(payload):
    canonical = json.dumps(json.loads(payload), sort_keys=True, ensure_ascii=True,
                           allow_nan=False, separators=(",", ":")).encode("ascii")
    return hashlib.sha256(canonical).hexdigest()


class StreamGuard:
    """Require complete, accounted, single-choice text SSE before replay."""

    def __init__(self, model, output_limit):
        self.model = model
        self.output_limit = output_limit
        self.stream_id = None
        self.terminal = False
        self.finish_reason = None
        self.usage = None
        self.content = False

    def observe(self, chunk):
        if (not isinstance(chunk, dict) or chunk.get("model") != self.model
                or "error" in chunk or not isinstance(chunk.get("id"), str)
                or not chunk["id"] or len(chunk["id"]) > 256):
            raise ValueError("interactive response identity mismatch")
        if self.stream_id is None:
            self.stream_id = chunk["id"]
        if self.stream_id != chunk["id"]:
            raise ValueError("interactive stream identity changed")
        choices = chunk.get("choices")
        if not isinstance(choices, list) or len(choices) > 1:
            raise ValueError("interactive invalid choices")
        if choices:
            choice = choices[0]
            if (self.terminal or not isinstance(choice, dict)
                    or choice.keys() - {"index", "delta", "finish_reason", "logprobs"}
                    or type(choice.get("index")) is not int or choice["index"] != 0):
                raise ValueError("interactive invalid choice sequence")
            delta = choice.get("delta")
            if not isinstance(delta, dict) or delta.keys() - {"role", "content", "reasoning_content", "reasoning", "refusal"}:
                raise ValueError("interactive non-text delta denied")
            if "role" in delta and delta["role"] != "assistant":
                raise ValueError("interactive invalid role")
            for field in ("content", "reasoning_content", "reasoning", "refusal"):
                if field in delta and delta[field] is not None and not isinstance(delta[field], str):
                    raise ValueError("interactive invalid delta")
            self.content |= bool(delta.get("content") or delta.get("refusal"))
            finish = choice.get("finish_reason")
            if finish is not None:
                if finish not in ("stop", "length"):
                    raise ValueError("interactive invalid terminal reason")
                self.terminal = True
                self.finish_reason = finish
        elif not self.terminal or chunk.get("usage") is None:
            raise ValueError("interactive unexpected empty choice")
        usage = chunk.get("usage")
        if usage is not None:
            if self.usage is not None or not self.terminal or not isinstance(usage, dict):
                raise ValueError("interactive invalid usage sequence")
            counts = (usage.get("prompt_tokens"), usage.get("completion_tokens"))
            if (any(type(n) is not int or not 0 <= n < 2**31 for n in counts)
                    or counts[1] > self.output_limit
                    or ("total_tokens" in usage and usage["total_tokens"] != sum(counts))):
                raise ValueError("interactive invalid reported usage")
            self.usage = counts

    def finish(self):
        if not self.terminal or self.usage is None or not self.content:
            raise ValueError("interactive incomplete text stream")
        return self.usage
