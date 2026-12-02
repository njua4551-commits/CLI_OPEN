import runpy
from pathlib import Path
import unittest

P=runpy.run_path(str(Path(__file__).resolve().parents[1]/"implementacion/supervisor/provider_probe.py"))

class ProviderProbe(unittest.TestCase):
    def test_http_success_is_not_tool_support(self):
        def send(port,path,body,seconds):
            return 200, {"model":"fixture","choices":[{"message":{"role":"assistant","content":"CLI_OPEN_TEXT_OK"}}]}
        report=P["inspect"](8099,"fixture",512,10,send=send)
        self.assertEqual(report["requests"],3)
        self.assertEqual(report["capabilities"]["text"]["status"],"PASS")
        self.assertEqual(report["capabilities"]["chat_tool_call"]["status"],"FAIL")
        self.assertEqual(report["capabilities"]["responses_tool_result"]["status"],"BLOCKED")
        self.assertFalse(report["authorization_granted"])

    def test_reasoning_only_and_model_mismatch_are_distinct(self):
        def send(port,path,body,seconds):
            return 200, {"model":"fixture","choices":[{"finish_reason":"length",
                "message":{"role":"assistant","content":"","reasoning_content":"private reasoning"}}]}
        report=P["inspect"](8099,"fixture",512,10,True,send)
        obs=report["capabilities"]["text"]["observation"]
        self.assertEqual(obs["outcome"],"reasoning-only-length")
        self.assertEqual(obs["content_bytes"],0)
        self.assertEqual(obs["finish_reason"],"length")
        self.assertNotIn("private reasoning",str(report))
        self.assertEqual(report["capabilities"]["text"]["status"],"FAIL")
        other=P["inspect"](8099,"fixture",512,10,send=lambda *args:(200,{"model":"other","choices":[]}))
        self.assertEqual(other["capabilities"]["text"]["contract"],"model-mismatch")

    def test_verified_roundtrip_only(self):
        def send(port,path,body,seconds):
            self.assertEqual(port,8099)
            if path==P["CHAT"]:
                messages=body["messages"]
                if messages[-1]["role"]=="tool":
                    message={"role":"assistant","content":messages[-1]["content"]}
                elif "tools" in body:
                    message={"role":"assistant","tool_calls":[{"type":"function","id":"call_1",
                             "function":{"name":"fixture_lookup","arguments":"{\"key\":\"fixture\"}"}}]}
                else:
                    message={"role":"assistant","content":"CLI_OPEN_TEXT_OK"}
                return 200,{"model":"fixture","choices":[{"message":message}]}
            if body["input"][-1].get("type")=="function_call_output":
                output=[{"type":"message","role":"assistant","content":[{"type":"output_text",
                         "text":body["input"][-1]["output"]}]}]
            else:
                output=[{"type":"function_call","call_id":"call_2","name":"fixture_lookup","arguments":"{\"key\":\"fixture\"}"}]
            return 200,{"model":"fixture","output":output}
        report=P["inspect"](8099,"fixture",512,10,True,send)
        self.assertEqual(report["requests"],7)
        for name in ("text","chat_tool_call","chat_tool_result","responses_tool_call","responses_tool_result"):
            self.assertEqual(report["capabilities"][name]["status"],"PASS")
        self.assertEqual(report["capabilities"]["thinking"]["status"],"OBSERVED")

if __name__=="__main__":
    unittest.main()
