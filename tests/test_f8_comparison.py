import runpy
from pathlib import Path
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("f8_comparison.py")))


def read_result(side, value=10, rows=1):
    result = {key: value for key in helpers["RESOURCE_METRICS"]}
    row = {key: value for key in helpers["REQUEST_METRICS"]}
    row.update(read_profile=side, tool_calls=1, completion_seconds=value, time_to_first_request_seconds=value)
    result.update(evidence=["PASS equivalent one-read workload"] * rows,
                  read_comparison=[dict(row) for _ in range(rows)])
    return result


class MatchedComparisonTests(unittest.TestCase):
    def test_alternates_order(self):
        order = helpers["order_for_trial"]
        self.assertEqual(order("matched-read", 0), ("native-named-read", "supervised-read"))
        self.assertEqual(order("matched-read", 1), ("supervised-read", "native-named-read"))

    def test_paired_deltas_and_request_totals(self):
        a, b = helpers["PAIRS"]["matched-read"]
        trials = [{a: read_result("native", 10, 2), b: read_result("supervised", 15, 2)},
                  {a: read_result("native", 20, 2), b: read_result("supervised", 20, 2)}]
        summary = helpers["summarize_pairs"]("matched-read", trials, "serial")
        self.assertEqual(summary["wall_seconds"]["paired_percent_median"], 25)
        self.assertEqual(summary["provider_requests"]["paired_delta_median"], 5)
        self.assertEqual(summary["tool_calls"]["paired_delta_median"], 0)

    def test_rejects_missing_evidence_and_wrong_profile(self):
        extract = helpers["extract"]
        result = read_result("native")
        result["evidence"] = []
        with self.assertRaises(ValueError):
            extract("matched-read", "native-named-read", result)
        with self.assertRaises(ValueError):
            extract("matched-read", "supervised-read", read_result("native"))

    def test_rejects_nonfinite_and_incomplete_pair(self):
        result = read_result("native", float("nan"))
        with self.assertRaises(ValueError):
            helpers["extract"]("matched-read", "native-named-read", result)
        with self.assertRaises(ValueError):
            helpers["summarize_pairs"]("matched-read", [{"native-named-read": read_result("native")}])

    def test_zero_baseline_has_no_percentage(self):
        a, b = helpers["PAIRS"]["matched-read"]
        summary = helpers["summarize_pairs"]("matched-read", [{a: read_result("native", 0), b: read_result("supervised", 1)}])
        self.assertIsNone(summary["wall_seconds"]["paired_percent_median"])

    def test_cancellation_requires_both_lifecycle_metrics(self):
        result = read_result("native")
        result["read_comparison"][0]["cancellation_exit_seconds"] = 0.2
        with self.assertRaises(ValueError):
            helpers["extract"]("matched-cancel", "native-cancel", result)
        result["read_comparison"][0]["cancellation_disconnect_seconds"] = 0.1
        metrics = helpers["extract"]("matched-cancel", "native-cancel", result)
        self.assertEqual(metrics["cancellation_disconnect_seconds"], 0.1)

    def test_restart_accepts_replayed_tool_result(self):
        row = read_result("native", 10, 1)["read_comparison"][0]
        row.update(tool_calls=2, recovery_seconds=1)
        result = {key: 10 for key in helpers["RESOURCE_METRICS"]}
        result.update(evidence=["PASS equivalent one-read workload"], read_comparison=[row])
        metrics = helpers["extract"]("matched-restart", "native-restart", result)
        self.assertEqual(metrics["tool_calls"], 2)

    def test_edit_sizes_must_match(self):
        a, b = helpers["PAIRS"]["matched-edit"]
        def result(side, size):
            return {**{key: 1 for key in helpers["RESOURCE_METRICS"]},
                    "evidence": ["PASS matched edit and JSON validation"],
                    "review_comparison": [{"review_profile": side, "completion_seconds": 1,
                                           "validated_output_bytes": size}]}
        with self.assertRaises(ValueError):
            helpers["summarize_pairs"]("matched-edit", [{a: result("native", 1), b: result("supervised", 2)}])


if __name__ == "__main__":
    unittest.main()
