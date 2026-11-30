"""Byte budgets for the text bridge and its local JSON process envelopes."""

import json

KIB = 1024
MIB = 1024 * KIB
# Keep stdout bounds distinct from decoded text. JSON escaping can take six
# bytes per input byte, and a review can carry a diff as well as replacements.
NATIVE_REPORT = 2 * MIB
STAGE_REPORT = 8 * MIB
STAGE_INPUT = 8 * MIB
FEEDBACK_BYTES = 4 * KIB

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
