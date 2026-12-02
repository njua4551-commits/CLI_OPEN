import copy
from pathlib import Path
import runpy
import unittest

m = runpy.run_path(str(Path(__file__).with_name("n18_benchmark.py")))


def side():
    rows = []
    for case in sorted(m["CASES"]):
        row = dict.fromkeys(m["FIELDS"])
        row.update(case=case, fixture_requests=1, request_body_bytes=100, input_tokens=5,
                   output_tokens=1, elapsed_seconds=0.1, retries=0, errors_429=0,
                   uncertain_operations=0, success=1)
        rows.append(row)
    return {"n18_adapter_rows": rows, **dict.fromkeys(
        ("wall_seconds", "wait4_user_cpu_seconds", "wait4_system_cpu_seconds",
         "sampled_tree_user_cpu_seconds", "sampled_tree_system_cpu_seconds",
         "sampled_peak_tree_rss_bytes"), 1)}


class MatchedNativeTests(unittest.TestCase):
    def test_deltas_and_unknowns(self):
        a, b = side(), side()
        b["n18_adapter_rows"][0]["request_body_bytes"] = 75
        result = m["compare"](a, b)
        row = result["cases"][b["n18_adapter_rows"][0]["case"]]
        self.assertEqual(row["request_body_bytes"]["delta"], -25)
        self.assertIsNone(row["cache_read_tokens"]["delta"])
        self.assertFalse(result["billing_verified"])
        self.assertEqual(result["real_inference_requests"], 0)

    def test_incomplete_duplicate_and_nonfinite(self):
        a = side()
        for bad in (a["n18_adapter_rows"][:-1], a["n18_adapter_rows"] + a["n18_adapter_rows"][:1]):
            with self.assertRaises(ValueError):
                m["validated"](bad)
        a["n18_adapter_rows"][0]["elapsed_seconds"] = float("nan")
        with self.assertRaises(ValueError):
            m["validated"](a["n18_adapter_rows"])

    def test_usage_mismatch_and_false_evidence(self):
        a = side()
        for field, value in (("reasoning_tokens", 1), ("verified_cost_usd", 0),
                             ("incorrect_corrections", 0), ("success", 0), ("retries", 1)):
            b = copy.deepcopy(a)
            b["n18_adapter_rows"][0][field] = value
            with self.assertRaises(ValueError):
                m["compare"](a, b)

    def test_known_zero_is_not_missing(self):
        a, b = side(), side()
        for s in (a, b):
            s["n18_adapter_rows"][0]["cache_read_tokens"] = 0
        row = m["compare"](a, b)["cases"][a["n18_adapter_rows"][0]["case"]]
        self.assertEqual(row["cache_read_tokens"]["delta"], 0)


if __name__ == "__main__":
    unittest.main()
