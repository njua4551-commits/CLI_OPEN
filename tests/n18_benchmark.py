"""N18/B18 matched offline comparison on the exact native pin.

The same adapter test is executed on both source trees using the same pinned
Bun, fixture model, task, schema and injected responses. No real inference.
This is adapter compatibility evidence, not a TUI or agent-quality benchmark.
"""
import json
import math
import os
from pathlib import Path
import runpy
import statistics
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CASES = {family + suffix for family in ("openai-chat", "anthropic-messages")
         for suffix in ("-text", "-tools")}
FIELDS = ("fixture_requests", "request_body_bytes", "input_tokens", "output_tokens",
          "cache_read_tokens", "cache_write_tokens", "reasoning_tokens",
          "fixture_reported_cost_usd", "verified_cost_usd", "elapsed_seconds",
          "retries", "errors_429", "uncertain_operations", "success", "incorrect_corrections")
INTEGER_FIELDS = set(FIELDS) - {"fixture_reported_cost_usd", "verified_cost_usd", "elapsed_seconds"}
REQUIRED = {"fixture_requests", "request_body_bytes", "input_tokens", "output_tokens",
            "elapsed_seconds", "retries", "errors_429", "uncertain_operations", "success"}


def validated(rows):
    out = {}
    for row in rows:
        case = row.get("case")
        if case not in CASES or case in out or set(row) != {"case", *FIELDS}:
            raise ValueError("Invalid or duplicate benchmark case")
        for key in FIELDS:
            value = row[key]
            if value is None and key not in REQUIRED:
                continue
            if (type(value) not in (int, float) or not math.isfinite(value) or value < 0
                    or (key in INTEGER_FIELDS and type(value) is not int)):
                raise ValueError("Invalid metric: " + key)
        if (row["success"] != 1 or row["fixture_requests"] != 1 or row["request_body_bytes"] < 1
                or row["input_tokens"] != 5 or row["output_tokens"] != 1
                or any(row[k] != 0 for k in ("retries", "errors_429", "uncertain_operations"))
                or row["verified_cost_usd"] is not None or row["incorrect_corrections"] is not None):
            raise ValueError("Fixture acceptance or evidence scope mismatch")
        out[case] = row
    if set(out) != CASES:
        raise ValueError("Incomplete adapter workload")
    return out


def compare(baseline, candidate):
    a = validated(baseline["n18_adapter_rows"])
    b = validated(candidate["n18_adapter_rows"])
    cases = {}
    for name in sorted(CASES):
        cases[name] = {key: {"baseline": a[name][key], "candidate": b[name][key],
                             "delta": (b[name][key] - a[name][key]
                                       if a[name][key] is not None and b[name][key] is not None else None)}
                       for key in FIELDS}
        for key in ("input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens",
                    "reasoning_tokens", "fixture_reported_cost_usd"):
            if a[name][key] != b[name][key]:
                raise ValueError("Same fixture usage changed: " + name + "/" + key)
    resources = {}
    for key in ("wall_seconds", "wait4_user_cpu_seconds", "wait4_system_cpu_seconds",
                "sampled_tree_user_cpu_seconds", "sampled_tree_system_cpu_seconds",
                "sampled_peak_tree_rss_bytes"):
        left, right = baseline[key], candidate[key]
        if any(type(v) not in (int, float) or not math.isfinite(v) or v < 0 for v in (left, right)):
            raise ValueError("Invalid resource metric: " + key)
        resources[key] = {"baseline": left, "candidate": right, "delta": right - left}
    return {"scope": "synthetic-native-adapter-only", "real_inference_requests": 0,
            "billing_verified": False, "agent_quality_verified": False,
            "usage_source": "fixed synthetic provider responses, not token savings",
            "resource_scope": "test process and sampled descendants, not hard limits",
            "cases": cases, "resources": resources}


def run_side(sdk, bun):
    measure = runpy.run_path(str(ROOT / "tests/f8-measure.py"))["measure"]
    target = sdk / "packages/ai/test/cli-open-n18-matched.test.ts"
    source = (ROOT / "tests/n18-matched.fixture.ts").read_bytes()
    # Exclusive temporary fixture; never overwrite a user or upstream file.
    with target.open("xb") as stream:
        try:
            stream.write(source)
        except BaseException:
            target.unlink()
            raise
    try:
        with tempfile.TemporaryDirectory(prefix="cli-open-n18-home-") as home:
            result = measure([str(bun), "test", "test/cli-open-n18-matched.test.ts"],
                             home, cwd=target.parent.parent, inherit_task_env=False)
        validated(result["n18_adapter_rows"])
        return result
    finally:
        if target.read_bytes() != source:
            raise ValueError("Temporary benchmark fixture changed; refusing to remove it")
        target.unlink()


def report(baseline, candidate):
    result = compare(baseline, candidate)
    runtime = runpy.run_path(str(ROOT / "implementacion/native-integration/n09/runtime.py"))
    result["sdk_revision"] = runtime["PINS"]["sdk_revision"]
    result["patch_id"] = runtime["PATCH_ID"]
    print(json.dumps(result, sort_keys=True), flush=True)
    return result


def main():
    runtime = runpy.run_path(str(ROOT / "implementacion/native-integration/n09/runtime.py"))
    runtime["check_platform"]()
    sdk, candidate, bun = (runtime[k] for k in ("SDK", "CANDIDATE", "BUN"))
    runtime["check_base"](sdk)
    git = runtime["git"]
    def clean():
        return not git(sdk, "status", "--porcelain", "--untracked-files=normal", "--ignore-submodules=none")
    if not clean():
        raise SystemExit("BLOCKED: baseline SDK must be clean")
    runtime["verify_tree"](candidate)
    # Alternate the order across two independent fresh-HOME trials.
    trials = []
    for order in (("baseline", "candidate"), ("candidate", "baseline")):
        sides = {}
        for side in order:
            sides[side] = run_side(sdk if side == "baseline" else candidate, bun)
        trials.append(report(sides["baseline"], sides["candidate"]))
        if not clean():
            raise SystemExit("BLOCKED: baseline checkout changed")
        runtime["verify_tree"](candidate)
    print(json.dumps({"benchmark":"n18-matched", "trials":len(trials),
                      "resource_paired_delta_median": {
                          key:statistics.median(t["resources"][key]["delta"] for t in trials)
                          for key in trials[0]["resources"]}}), flush=True)


if __name__ == "__main__":
    main()
