"""R3.1 synthetic comparative benchmarks: short/long conversations, tools, ES/EN.

Measures assembled local prompts; injected sizes are scenario assumptions, not provider request bytes.
Zero real inference. No private content retained in reports (sizes/counts only).
"""
import json
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
context = runpy.run_path(str(ROOT / "implementacion/supervisor/context.py"))
measure = context["measure_context_components"]
validate = context["validate_envelope"]

SHORT_EN = "Preserve the constant MAX_FILE = 10 in input.txt."
LONG_EN = " ".join(["Preserve the constant MAX_FILE = 10 in input.txt."] * 40)
SHORT_ES = "Preserva el constante MAX_FILE = 10 en input.txt."
LONG_ES = " ".join(["Preserva el constante MAX_FILE = 10 en input.txt."] * 40)

ENVELOPE_EMPTY = {"authority": "none", "source": "project-memory", "entries": [], "paths": []}
ENVELOPE_POPULATED = {
    "authority": "none", "source": "project-memory",
    "entries": [
        {"id": "a" * 16, "text": "project fact: input.txt holds MAX_FILE = 10"},
        {"id": "b" * 16, "text": "constraint: do not modify files outside input.txt"},
    ],
    "paths": ["input.txt", "src/constants.py"],
}
IDENTITY_BYTES = 125
TOOLS_READ_BYTES = 114
TOOLS_GLOB_GREP_READ_BYTES = 512


def run_case(name, prompt, envelope, identity_bytes, tools_bytes):
    result = measure(prompt, envelope, identity_bytes=identity_bytes, tools_bytes=tools_bytes)
    return {
        "case": name,
        "prompt_bytes": len(prompt.encode("utf-8")),
        "envelope_entries": len(envelope.get("entries", [])),
        "measurement_scope": result["measurement_scope"],
        "injected_bytes": result["injected_bytes"],
        "component_bytes": result["component_bytes"],
        "estimated_tokens": result["estimated_tokens"],
        "budget_utilization": result["budget_utilization"],
    }


CASES = [
    ("short-en-empty-no-tools", SHORT_EN, ENVELOPE_EMPTY, 0, 0),
    ("short-en-populated-read", SHORT_EN, ENVELOPE_POPULATED, IDENTITY_BYTES, TOOLS_READ_BYTES),
    ("short-en-populated-read-grep", SHORT_EN, ENVELOPE_POPULATED, IDENTITY_BYTES, TOOLS_GLOB_GREP_READ_BYTES),
    ("long-en-empty-no-tools", LONG_EN, ENVELOPE_EMPTY, 0, 0),
    ("long-en-populated-read", LONG_EN, ENVELOPE_POPULATED, IDENTITY_BYTES, TOOLS_READ_BYTES),
    ("short-es-empty-no-tools", SHORT_ES, ENVELOPE_EMPTY, 0, 0),
    ("short-es-populated-read", SHORT_ES, ENVELOPE_POPULATED, IDENTITY_BYTES, TOOLS_READ_BYTES),
    ("long-es-populated-read", LONG_ES, ENVELOPE_POPULATED, IDENTITY_BYTES, TOOLS_READ_BYTES),
]

if __name__ == "__main__":
    results = [run_case(*case) for case in CASES]
    print(json.dumps({"benchmark": "r3.1-context-components", "cases": results}, indent=2))
