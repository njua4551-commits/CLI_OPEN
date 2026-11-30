"""Pure admission and wire-boundary checks for the supervised budget contract."""

import json
from pathlib import Path
import runpy
from types import SimpleNamespace
import unittest


ROOT = Path(__file__).resolve().parents[1] / "implementacion"
BUDGETS = runpy.run_path(str(ROOT / "supervisor/text_budgets.py"))
GATEWAY = runpy.run_path(str(ROOT / "gateway/__main__.py"))
RESPONSES = runpy.run_path(str(ROOT / "gateway/responses.py"))


class NativeBudgets(unittest.TestCase):
    def select(self, **options):
        return BUDGETS["native_budget"](SimpleNamespace(**options), user_instruction=True)

    def test_profiles_are_bounded_by_model_and_task(self):
        normal = self.select()
        self.assertEqual(normal["model_limits"], "legacy-fallback")
        self.assertEqual(normal["generation_tokens"], 512)
        selected = self.select(budget_profile="extended", model_context_tokens=65_536,
                               model_output_tokens=8192, generation_tokens=4096,
                               max_output_tokens=4096, request_bytes=1024 * 1024, max_input_bytes=65_536)
        self.assertEqual(selected["model_limits"], "operator")
        self.assertEqual(selected["context_tokens"], 65_536)
        self.assertEqual(selected["generation_tokens"], 4096)
        self.assertEqual(selected["task_output_tokens"], 4096)
        self.assertEqual(selected["request_bytes"], 65_536)
        self.assertEqual(selected["stream_bytes"], 64 * 1024 * 1024)
        with self.assertRaisesRegex(ValueError, "model-budget"):
            self.select(budget_profile="extended")
        with self.assertRaisesRegex(ValueError, "model-budget"):
            self.select(model_context_tokens=512, model_output_tokens=512)
        with self.assertRaisesRegex(ValueError, "generation_tokens"):
            self.select(generation_tokens=513)
        with self.assertRaisesRegex(ValueError, "generation_tokens"):
            self.select(max_output_tokens=511)

    def test_responses_history_and_generation_limits_are_independent(self):
        body = {"model": "fixture", "stream": True, "max_output_tokens": 1024,
                "input": [{"type": "message", "role": "user", "content": "á😀"}] * 200}

        def parse():
            return RESPONSES["parse"](json.dumps(body).encode(), "fixture", 1024, max_items=200)

        self.assertEqual(parse()["max_output_tokens"], 1024)
        body["input"].append(body["input"][0])
        with self.assertRaisesRegex(ValueError, "history_items"):
            parse()
        body["input"].pop()
        body["max_output_tokens"] += 1
        with self.assertRaisesRegex(ValueError, "generation_tokens"):
            parse()

    def test_cumulative_wire_bytes_count_each_replayed_history(self):
        model = "fixture"
        request = {"model": model, "max_tokens": 512,
                   "messages": [{"role": "user", "content": "á😀" * 20}]}
        serialize = GATEWAY["serialize_request"]
        body = serialize(model, request, stream=True)
        self.assertIn("á😀".encode(), body)
        self.assertEqual(json.loads(body)["messages"], request["messages"])
        budget = GATEWAY["TaskBudget"]("x" * 32, 3, 2 * len(body), 3 * 512)
        self.assertIsNotNone(budget.reserve(len(body), 512))
        with self.assertRaisesRegex(ValueError, "task_input_bytes"):
            budget.reserve(len(body) + 1, 512)
        self.assertIsNotNone(budget.reserve(len(body), 512))
        with self.assertRaisesRegex(ValueError, "task_input_bytes"):
            budget.reserve(len(body), 512)


if __name__ == "__main__":
    unittest.main()
