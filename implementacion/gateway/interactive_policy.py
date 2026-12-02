"""Text-only interactive policy; native sessions own history, the ledger owns usage."""
import hashlib
import json

HISTORY_PAIRS = 8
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
    omitted = regular and len(history) > 2 * HISTORY_PAIRS + 1
    if omitted:
        history = history[-(2 * HISTORY_PAIRS + 1):]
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
