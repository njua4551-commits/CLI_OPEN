"""Byte budgets for the text bridge and its local JSON process envelopes."""

import json

KIB = 1024
MIB = 1024 * KIB
# Keep stdout bounds distinct from decoded text. JSON escaping can take six
# bytes per input byte, and a review can carry a diff as well as replacements.
NATIVE_REPORT = 2 * MIB
STAGE_REPORT = 8 * MIB
STAGE_INPUT = 8 * MIB
# Distinct semantic limits, even when their initial values coincide.
USER_PROMPT_BYTES = 4 * KIB
QUALIFICATION_ANSWER_BYTES = 4 * KIB
NATIVE_DIAGNOSTIC_BYTES = 4 * KIB
FEEDBACK_BYTES = 4 * KIB
MAX_FEEDBACK_BYTES = 128 * KIB

LIMITS = {
    "request_bytes": (256 * KIB, MIB),
    "stream_bytes": (16 * MIB, 64 * MIB),
    "answer_bytes": (256 * KIB, 256 * KIB),
    "event_bytes": (2 * MIB, 2 * MIB),
    "max_events": (131072, 131072),
    "source_bytes": (128 * KIB, 128 * KIB),
}


def selected(options=None):
    budget = {}
    supplied = getattr(options, "budgets", None)
    for name, (default, ceiling) in LIMITS.items():
        value = supplied.get(name, default) if supplied is not None else getattr(options, name, default)
        if type(value) is not int or not 1 <= value <= ceiling:
            raise ValueError(f"Text budget {name} must be between 1 and {ceiling}")
        budget[name] = value
    return budget


def add_arguments(parser, *, source):
    for name, (default, ceiling) in LIMITS.items():
        if name == "source_bytes" and not source:
            continue
        parser.add_argument("--" + name.replace("_", "-"), type=int, default=default,
                            help=f"Local text budget (default {default}, maximum {ceiling})")


def check_prompt(prompt, budget):
    # Allow the pinned SDK envelope and keep the same request limit on both
    # sides of the bridge. The fetch gate checks the actual wire bytes.
    encoded = json.dumps(prompt, ensure_ascii=False).encode("utf-8")
    if len(encoded) + 2048 > budget["request_bytes"]:
        raise ValueError("Selected content exceeds the serialized text request budget")


# Native task limits are local operational policy. A profile can only lower
# the model limits explicitly declared by the operator. The legacy SDK values
# are retained as unverified fallback policy for existing model configurations.
NATIVE_LIMITS = {
    "request_bytes": (1024, LIMITS["request_bytes"][1]),
    "response_bytes": (1024, MIB),
    "stream_bytes": (1024, LIMITS["stream_bytes"][1]),
    "history_items": (1, 256),
    "generation_tokens": (1, 256_000),
    "context_tokens": (2, 2 * MIB),
    "task_requests": (1, 64),
    "task_input_bytes": (1024, 64 * MIB),
    "task_output_tokens": (1, 64 * 256_000),
}

NATIVE_PROFILES = {
    "small": (128 * KIB, 64 * KIB, 256 * KIB, 24, 256, 16_000, 8, 128 * KIB, 4096),
    "normal": (256 * KIB, 256 * KIB, 16 * MIB, 128, 8192, 128_000, 16, 2 * MIB, 131_072),
    "extended": (MIB, MIB, 64 * MIB, 256, 256_000, 2 * MIB, 64, 32 * MIB, 4 * MIB),
}

NATIVE_OPTIONS = {
    "request_bytes": "request_bytes", "response_bytes": "response_bytes", "stream_bytes": "stream_bytes",
    "history_items": "max_history_items", "generation_tokens": "generation_tokens",
    "task_requests": "max_requests", "task_input_bytes": "max_input_bytes",
    "task_output_tokens": "max_output_tokens",
}

GATEWAY_ENV = {
    "request_bytes": "CLI_OPEN_GATEWAY_MAX_REQUEST", "response_bytes": "CLI_OPEN_GATEWAY_MAX_RESPONSE",
    "stream_bytes": "CLI_OPEN_GATEWAY_MAX_STREAM", "history_items": "CLI_OPEN_GATEWAY_MAX_MESSAGES",
    "generation_tokens": "CLI_OPEN_GATEWAY_MAX_TOKENS",
}


def add_native_arguments(parser):
    parser.add_argument("--budget-profile", choices=NATIVE_PROFILES, default="normal")
    for field, flag in NATIVE_OPTIONS.items():
        minimum, maximum = NATIVE_LIMITS[field]
        parser.add_argument("--" + flag.replace("_", "-"), type=int, metavar="LIMIT",
                            help=f"Native {field.replace('_', ' ')} override ({minimum}–{maximum})")
    parser.add_argument("--model-context-tokens", type=int, help="Operator-declared provider model context window")
    parser.add_argument("--model-output-tokens", type=int, help="Operator-declared provider model output ceiling")


def native_budget(options, *, user_instruction):
    profile = getattr(options, "budget_profile", "normal")
    budget = dict(zip(NATIVE_LIMITS, NATIVE_PROFILES[profile]))
    model_context = getattr(options, "model_context_tokens", None)
    model_output = getattr(options, "model_output_tokens", None)
    explicit = model_context is not None or model_output is not None
    if (explicit and (type(model_context) is not int or type(model_output) is not int
                     or not 2 <= model_context < 2**31 or not 1 <= model_output < model_context)
            or not explicit and profile == "extended"):
        raise ValueError("supervisor/model-budget: provide compatible model context and output ceilings")
    if not explicit:
        model_context, model_output = 16_000, 512 if user_instruction else 256
    context = min(budget["context_tokens"], model_context)
    budget["context_tokens"] = context
    budget["generation_tokens"] = min(budget["generation_tokens"], model_output, context - 1)
    for field, name in NATIVE_OPTIONS.items():
        value = getattr(options, name, None)
        if value is not None:
            budget[field] = value
    for field, (minimum, maximum) in NATIVE_LIMITS.items():
        if type(budget[field]) is not int or not minimum <= budget[field] <= maximum:
            raise ValueError(f"supervisor/{field}: expected {minimum}–{maximum}")
    if budget["generation_tokens"] > model_output or budget["generation_tokens"] >= context:
        raise ValueError("supervisor/generation_tokens: exceeds model output or context ceiling")
    if budget["generation_tokens"] > budget["task_output_tokens"]:
        raise ValueError("supervisor/generation_tokens: exceeds the cumulative task output budget")
    # A request that consumes the entire task input budget can be sent once.
    budget["request_bytes"] = min(budget["request_bytes"], budget["task_input_bytes"])
    for field in ("answer_bytes", "event_bytes", "max_events"):
        budget[field] = LIMITS[field][0]
    return {"profile": profile, "model_limits": "operator" if explicit else "legacy-fallback", **budget}
