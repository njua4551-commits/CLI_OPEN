"""Streaming, stateless Responses subset for the authenticated loopback profile."""
from pathlib import Path
import runpy
import re

load_json = runpy.run_path(str(Path(__file__).with_name("strict_json.py")))["load"]

FIELDS = {
    "model", "input", "instructions", "tools", "tool_choice", "store", "stream",
    "max_output_tokens", "parallel_tool_calls", "temperature", "top_p", "text", "reasoning", "prompt_cache_key", "include",
}
ITEM_TYPES = {"message", "function_call", "function_call_output", "reasoning", "additional_tools"}
SUMMARY_EVENTS = {
    "response.reasoning_summary_part.added": "part",
    "response.reasoning_summary_part.done": "part",
    "response.reasoning_summary_text.delta": "delta",
    "response.reasoning_summary_text.done": "text",
}
EVENT_TYPES = {
    "response.created", "response.in_progress", "response.output_item.added",
    "response.output_item.done", "response.content_part.added", "response.content_part.done",
    "response.output_text.delta", "response.output_text.done",
    "response.function_call_arguments.delta", "response.function_call_arguments.done",
    "response.completed", "response.incomplete", "response.failed", "error",
} | SUMMARY_EVENTS.keys()
TERMINAL_ERRORS = {"response.incomplete", "response.failed", "error"}


class OutputLength(ValueError):
    """A verified provider incomplete event reports max_output_tokens."""


ITEM_FIELDS = {
    "message": {"type", "role", "content", "id", "status", "phase"},
    "function_call": {"type", "id", "call_id", "name", "arguments", "namespace"},
    "function_call_output": {"type", "call_id", "output"},
    "reasoning": {"type", "id", "summary", "encrypted_content"},
    "additional_tools": {"type", "role", "tools"},
}


def text_content(content):
    return isinstance(content, str) or isinstance(content, list) and all(
        isinstance(part, dict) and part.get("type") in ("input_text", "output_text")
        and isinstance(part.get("text"), str) for part in content
    )


MAX_TOOL_DECLARATIONS = 64
TOOL_NAME = re.compile(r"[A-Za-z0-9_.-]{1,128}")


def tool_layout(tools):
    """Validate the local function-only subset of native Responses layouts.

    Return declaration identities, counting leaves rather than envelopes.
    This is protocol admission, NOT execution authorization. The native
    supervisor remains responsible for every tool permission and effect.
    """
    if not isinstance(tools, list) or len(tools) > MAX_TOOL_DECLARATIONS:
        raise ValueError("invalid Responses tools")
    identities = set()
    count = 0

    def function(tool, namespace=None):
        nonlocal count
        if (not isinstance(tool, dict) or tool.get("type") != "function"
                or not isinstance(tool.get("name"), str)
                or (namespace is not None and not TOOL_NAME.fullmatch(tool["name"]))):
            raise ValueError("only function tools are supported")
        identity = (namespace, tool["name"])
        if identity in identities:
            raise ValueError("duplicate Responses tool declaration")
        identities.add(identity)
        count += 1
        if count > MAX_TOOL_DECLARATIONS:
            raise ValueError("too many Responses tool declarations")

    namespaces = set()
    for tool in tools:
        if isinstance(tool, dict) and tool.get("type") == "namespace":
            name = tool.get("name")
            children = tool.get("tools")
            if (set(tool) != {"type", "name", "description", "tools"}
                    or not isinstance(name, str) or not TOOL_NAME.fullmatch(name)
                    or name in namespaces or not isinstance(tool.get("description"), str)
                    or not isinstance(children, list) or not 1 <= len(children) <= MAX_TOOL_DECLARATIONS):
                raise ValueError("invalid Responses tool namespace")
            namespaces.add(name)
            for child in children:
                function(child, name)
        else:
            function(tool)
    return identities, count


def parse(raw, model, max_tokens, *, max_items=128, budget_rejected=ValueError):
    body = load_json(raw)
    if not isinstance(body, dict) or body.keys() - FIELDS or body.get("model") != model:
        raise ValueError("unsupported Responses request")
    if body.get("stream") is not True or body.get("store", False) is not False:
        raise ValueError("Responses requires streaming without server storage")
    cache_key = body.get("prompt_cache_key", "")
    included = body.get("include", [])
    if not isinstance(cache_key, str) or len(cache_key) > 256 or not isinstance(included, list) or any(
        entry != "reasoning.encrypted_content" for entry in included
    ):
        raise ValueError("unsupported Responses cache or include option")
    if not isinstance(body.get("instructions", ""), str) or type(body.get("parallel_tool_calls", False)) is not bool:
        raise ValueError("invalid Responses options")
    choice = body.get("tool_choice", "auto")
    if choice not in ("auto", "none", "required") and (
        not isinstance(choice, dict) or set(choice) not in ({"type", "name"}, {"type", "name", "namespace"})
        or choice["type"] != "function" or not isinstance(choice["name"], str)
        or ("namespace" in choice and (not isinstance(choice["namespace"], str)
                                      or not TOOL_NAME.fullmatch(choice["namespace"])))
    ):
        raise ValueError("unsupported Responses tool choice")
    for field, keys in (("text", {"verbosity"}), ("reasoning", {"effort", "summary"})):
        value = body.get(field, {})
        if not isinstance(value, dict) or value.keys() - keys or not all(isinstance(v, str) for v in value.values()):
            raise ValueError("unsupported Responses generation option")
    for field, maximum in (("temperature", 2), ("top_p", 1)):
        if field in body and (type(body[field]) not in (int, float) or not 0 <= body[field] <= maximum):
            raise ValueError("invalid Responses sampling")
    tokens = body.get("max_output_tokens", max_tokens)
    if type(tokens) is not int or tokens < 1:
        raise ValueError("invalid Responses output limit")
    if tokens > max_tokens:
        raise budget_rejected("generation_tokens")
    items = body.get("input")
    tools = body.get("tools", [])
    if not isinstance(items, list) or not items or not isinstance(tools, list) or len(tools) > 64:
        raise ValueError("invalid Responses input or tools")
    if len(items) > max_items:
        raise budget_rejected("history_items")
    declared, declarations = tool_layout(tools)
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get("type"), str) or item["type"] not in ITEM_TYPES:
            raise ValueError("unsupported Responses input item")
        if item.keys() - ITEM_FIELDS[item["type"]]:
            raise ValueError("unsupported Responses input fields")
        if item["type"].startswith("function_call") and not isinstance(item.get("call_id"), str):
            raise ValueError("invalid function call identifier")
        if item["type"] == "message":
            if item.get("role") not in ("system", "developer", "user", "assistant"):
                raise ValueError("invalid Responses message role")
            if not text_content(item.get("content")):
                raise ValueError("only text message content is supported")
        elif item["type"] == "additional_tools":
            if item.get("role") != "developer" or not item.get("tools"):
                raise ValueError("invalid Responses tool update")
            new, count = tool_layout(item["tools"])
            declarations += count
            if declarations > MAX_TOOL_DECLARATIONS:
                raise ValueError("too many Responses tool declarations")
            # Native in-place additions may redefine an earlier declaration.
            # Count every declaration against the same bounded request limit.
            declared.update(new)
        elif item["type"] == "function_call_output" and not text_content(item.get("output")):
            raise ValueError("only text tool results are supported")
        elif item["type"] == "function_call" and not all(isinstance(item.get(key), str)
                                                         for key in ("name", "arguments")):
            raise ValueError("invalid function call")
    if isinstance(choice, dict) and "namespace" in choice and (choice["namespace"], choice["name"]) not in declared:
        raise ValueError("unknown Responses named tool choice")
    body["store"] = False
    body["max_output_tokens"] = tokens
    return body


def check_summary(event, kind):
    field = SUMMARY_EVENTS[kind]
    indices = {"output_index", "summary_index", "sequence_number"}
    required = indices | {"type", "item_id", field}
    allowed = required | ({"status"} if kind == "response.reasoning_summary_part.done" else set())
    if (required - event.keys() or event.keys() - allowed
            or not isinstance(event["item_id"], str) or not event["item_id"]
            or any(type(event[key]) is not int or event[key] < 0 for key in indices)
            or ("status" in event and event["status"] != "incomplete")):
        raise ValueError("invalid Responses reasoning summary event")
    value = event[field]
    if field == "part":
        if (not isinstance(value, dict) or value.keys() != {"type", "text"}
                or value["type"] != "summary_text" or not isinstance(value["text"], str)):
            raise ValueError("invalid Responses reasoning summary part")
    elif not isinstance(value, str):
        raise ValueError("invalid Responses reasoning summary text")


def relay(response, model, sink, cancelled, max_bytes, check_usage, *, max_event_bytes=2 * 1024 * 1024,
          max_events=131_072, budget_rejected=ValueError):
    media_type = response.getheader("Content-Type", "").partition(";")[0].strip().lower()
    if response.status != 200 or media_type != "text/event-stream":
        raise ValueError("upstream rejected Responses stream")
    frame = []
    total = frame_bytes = events = 0
    identifier = None
    complete = None
    sentinel = False
    while not cancelled.is_set():
        line = response.readline(min(max_bytes - total, max_event_bytes - frame_bytes) + 1)
        if not line:
            break
        total += len(line)
        if total > max_bytes:
            raise budget_rejected("stream_bytes")
        frame_bytes += len(line)
        if frame_bytes > max_event_bytes:
            raise budget_rejected("event_bytes")
        frame.append(line)
        if line not in (b"\n", b"\r\n"):
            continue
        fields = [part.rstrip(b"\r\n") for part in frame]
        frame_bytes = 0
        data = [part[5:].lstrip() for part in fields if part.startswith(b"data:")]
        if not data:
            frame.clear()
            continue
        events += 1
        if events > max_events:
            raise budget_rejected("max_events")
        if complete is not None:
            if data != [b"[DONE]"] or sentinel:
                raise ValueError("unexpected event after Responses completion")
            sentinel = True
            frame.clear()
            continue
        event = load_json(b"\n".join(data))
        kind = event.get("type") if isinstance(event, dict) else None
        names = [part[6:].strip() for part in fields if part.startswith(b"event:")]
        if not isinstance(kind, str) or kind not in EVENT_TYPES or names not in ([], [kind.encode("ascii")]):
            raise ValueError("invalid Responses event")
        if kind in SUMMARY_EVENTS:
            check_summary(event, kind)
        if kind in TERMINAL_ERRORS:
            end = event.get("response")
            if (kind == "response.incomplete" and identifier is not None and isinstance(end, dict)
                    and end.get("id") == identifier and end.get("model") == model
                    and end.get("status") == "incomplete"
                    and isinstance(end.get("incomplete_details"), dict)
                    and end["incomplete_details"].get("reason") == "max_output_tokens"):
                raise OutputLength("Responses output token limit")
            raise ValueError("Responses upstream did not complete")
        if kind == "response.created":
            header = event.get("response")
            if (identifier is not None or not isinstance(header, dict)
                    or header.get("model") != model or not isinstance(header.get("id"), str)):
                raise ValueError("invalid Responses identity")
            identifier = header["id"]
        if identifier is None:
            raise ValueError("Responses stream missing creation event")
        if kind == "response.completed":
            final = event.get("response")
            if (not isinstance(final, dict) or final.get("id") != identifier or final.get("model") != model
                    or final.get("status") != "completed"):
                raise ValueError("invalid Responses completion")
            usage = final.get("usage")
            if usage is not None:
                check_usage(usage)
            counts = (usage.get("input_tokens"), usage.get("output_tokens")) if usage else (None, None)
            complete = (b"".join(frame),
                        counts if all(type(n) is int and 0 <= n < 2**31 for n in counts) else (None, None))
        else:
            sink(b"".join(frame))
        frame.clear()
    if cancelled.is_set():
        return "cancelled", (None, None)
    if frame or complete is None:
        raise ValueError("truncated Responses stream")
    sink(complete[0])
    return "complete", complete[1]
