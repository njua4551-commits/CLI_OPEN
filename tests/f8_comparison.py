"""Pure reporting helpers for the F8.0 matched synthetic workloads."""
import math
import statistics

PAIRS = {
    "matched-read": ("native-named-read", "supervised-read"),
    "matched-cancel": ("native-cancel", "supervised-cancel"),
    "matched-restart": ("native-restart", "supervised-restart"),
    "matched-edit": ("native-edit", "supervised-edit"),
}
RESOURCE_METRICS = (
    "wall_seconds", "wait4_user_cpu_seconds", "wait4_system_cpu_seconds",
    "sampled_tree_user_cpu_seconds", "sampled_tree_system_cpu_seconds",
    "sampled_peak_tree_rss_bytes", "sampled_peak_processes", "sampler_cpu_seconds",
)
REQUEST_METRICS = (
    "provider_requests", "tool_calls", "request_json_bytes",
    "request_json_token_estimate", "tool_output_token_estimate",
    "tool_schema_json_bytes", "tool_schema_json_token_estimate",
)


def order_for_trial(pair, index):
    profiles = PAIRS[pair]
    return profiles if index % 2 == 0 else profiles[::-1]


def number(record, key):
    value = record.get(key)
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError(f"Missing or invalid measurement: {key}")
    return value


def extract(pair, profile, result, batch="single"):
    """Require evidence and correct row counts before comparing measurements."""
    if profile not in PAIRS[pair]:
        raise ValueError("Profile does not belong to the matched workload")
    side = "native" if profile.startswith("native-") else "supervised"
    expected = 1 if batch == "single" else 2
    if batch not in ("single", "serial", "parallel") or (expected != 1 and pair != "matched-read"):
        raise ValueError("Batch mode is only supported for matched fresh reads")
    metrics = {key: number(result, key) for key in RESOURCE_METRICS}
    if pair == "matched-edit":
        if "PASS matched edit and JSON validation" not in result.get("evidence", []):
            raise ValueError("Missing edit validation evidence")
        rows = result.get("review_comparison", [])
        if len(rows) != 1 or rows[0].get("review_profile") != side:
            raise ValueError("Unexpected edit profile or row count")
        metrics["completion_seconds"] = number(rows[0], "completion_seconds")
        metrics["validated_output_bytes"] = number(rows[0], "validated_output_bytes")
        return metrics
    if result.get("evidence", []).count("PASS equivalent one-read workload") != expected:
        raise ValueError("Missing one-read validation evidence")
    rows = result.get("read_comparison", [])
    if len(rows) != expected or any(row.get("read_profile") != side for row in rows):
        raise ValueError("Unexpected read profile or row count")
    for row in rows:
        calls = number(row, "tool_calls")
        # A recovered turn replays the interrupted tool call, so restart may observe
        # the same read twice. Fresh, cancelled and edited workloads must not.
        if calls < 1 or (pair != "matched-restart" and calls != 1):
            raise ValueError("Each read must return exactly one observed tool result")
    for key in REQUEST_METRICS:
        metrics[key] = sum(number(row, key) for row in rows)
    for key in ("completion_seconds", "time_to_first_request_seconds"):
        metrics[key + "_per_task_median"] = statistics.median(number(row, key) for row in rows)
    if pair == "matched-cancel":
        for key in ("cancellation_exit_seconds", "cancellation_disconnect_seconds"):
            metrics[key] = number(rows[0], key)
    if pair == "matched-restart":
        metrics["recovery_seconds"] = number(rows[0], "recovery_seconds")
    return metrics


def summarize_pairs(pair, trials, batch="single"):
    """Keep raw runs; report paired deltas, not claims of causal overhead."""
    if not trials:
        raise ValueError("At least one matched trial is required")
    native, supervised = PAIRS[pair]
    extracted = []
    for trial in trials:
        if set(trial) != {native, supervised}:
            raise ValueError("Incomplete matched trial")
        a = extract(pair, native, trial[native], batch)
        b = extract(pair, supervised, trial[supervised], batch)
        if set(a) != set(b):
            raise ValueError("Mismatched metric sets")
        if pair == "matched-edit" and a["validated_output_bytes"] != b["validated_output_bytes"]:
            raise ValueError("Edit outputs differ in size")
        extracted.append((a, b))
    summary = {}
    for key in extracted[0][0]:
        a = [left[key] for left, _ in extracted]
        b = [right[key] for _, right in extracted]
        deltas = [right - left for left, right in zip(a, b)]
        ratios = [100 * (right - left) / left for left, right in zip(a, b) if left > 0]
        summary[key] = {
            "native_median": statistics.median(a),
            "supervised_median": statistics.median(b),
            "paired_delta_median": statistics.median(deltas),
            "paired_delta_min": min(deltas),
            "paired_delta_max": max(deltas),
            "paired_percent_median": statistics.median(ratios) if len(ratios) == len(a) else None,
        }
    return summary
