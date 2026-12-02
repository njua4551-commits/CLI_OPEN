"""Pinned native composer -> real local gateway -> deterministic fake upstream.

No actual model, account credentials, terminal rendering or external network.
"""
import base64
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from urllib.parse import urlencode
from pathlib import Path
import runpy
import tempfile
import threading
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
NATIVE = runpy.run_path(str(ROOT / "implementacion/supervisor/native_interactive.py"))
MODEL = "fixture"
MARKER = "CLI_OPEN_SYNTHETIC_NATIVE_ANSWER"
seen = []


class Upstream(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/v1/models":
            self.send_error(404)
            return
        data = json.dumps({"data":[{"id":MODEL}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        seen.append((self.path, body))
        if len(seen) > 1:
            self.send_error(503)
            return
        common = {"id":"chatcmpl-fixture", "object":"chat.completion.chunk", "created":1, "model":MODEL}
        chunks = [{**common,"choices":[{"index":0,"delta":{"role":"assistant","content":MARKER},
                                      "finish_reason":None}]},
                  {**common,"choices":[{"index":0,"delta":{},"finish_reason":"stop"}]},
                  {**common,"choices":[],"usage":{"prompt_tokens":12,"completion_tokens":4,"total_tokens":16}}]
        data = b"".join(b"data: "+json.dumps(c).encode()+b"\n\n" for c in chunks)+b"data: [DONE]\n\n"
        self.send_response(200)
        self.send_header("Content-Type","text/event-stream")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *_):
        pass


def call(lease, method, path, body=None, *, authorized=True, viewer=None):
    connection = http.client.HTTPConnection("127.0.0.1", lease.host_port, timeout=25)
    headers = {"Content-Type":"application/json"}
    if viewer is not None or authorized:
        credential = viewer if viewer is not None else lease.password
        headers["Authorization"] = "Basic "+base64.b64encode(("opencode:"+credential).encode()).decode()
    try:
        connection.request(method,path,None if body is None else json.dumps(body),headers)
        with connection.getresponse() as response:
            return response.status,response.read(2*1024*1024)
    finally:
        connection.close()


def main():
    upstream=ThreadingHTTPServer(("127.0.0.1",0),Upstream)
    worker=threading.Thread(target=upstream.serve_forever,daemon=True)
    worker.start()
    try:
        with tempfile.TemporaryDirectory(prefix="cli-open-native-fixture-") as tmp:
            root=Path(tmp)
            home=root/"home"; home.mkdir(mode=0o700)
            workspace=home/"workspace"; workspace.mkdir(mode=0o700)
            reports=root/"reports"; reports.mkdir(mode=0o700)
            opts=SimpleNamespace(native_session_seconds=90,native_session_requests=4,native_session_output_tokens=2048,native_pair_observer=True)
            with NATIVE["open_session"](ROOT,home,workspace,reports,(upstream.server_port,MODEL),opts) as lease:
                route="/api/session/"+lease.session
                assert call(lease,"GET","/api/info",authorized=False)[0]==401
                # Native single-use pairing code; the observer receives only a
                # short-lived status scope, never the owner password or history.
                assert call(lease,"POST","/api/pair",{},authorized=False)[0]==403
                code,data=call(lease,"POST","/api/pair",{})
                assert code==200,(code,data[:100])
                pair=json.loads(data)
                assert 0 < pair["expires_in"] <= 60
                connect="/auth/connect/"+pair["code"]
                code,data=call(lease,"GET",connect,authorized=False)
                assert code==200,code
                viewer=json.loads(data)
                assert viewer["scope"]=="status-only" and viewer["token"]!=lease.password
                assert call(lease,"GET",connect,authorized=False)[0]==401
                token=viewer["token"]
                code,data=call(lease,"GET","/api/cli-open/pair/status",viewer=token)
                status=json.loads(data)
                assert code==200 and status["scope"]=="status-only" and status["active"] is False
                assert status["paired"] is True and status["pending"] is False and status["state"]=="paired"
                assert 0 < status["device_expires_in"] <= status["expires_in"] <= 90
                assert status["code_expires_in"]==0
                assert set(status)=={"scope","active","paired","pending","state","expires_in",
                                     "code_expires_in","device_expires_in"}
                assert call(lease,"GET",route+"/message",viewer=token)[0]==401
                assert call(lease,"POST",route+"/prompt",{"text":"not admitted"},viewer=token)[0]==401
                assert call(lease,"POST","/api/cli-open/pair/revoke",{},viewer=token)[0]==403
                assert call(lease,"POST","/api/cli-open/pair/revoke",{})[0]==200
                assert call(lease,"GET","/api/cli-open/pair/status",viewer=token)[0]==401
                # An unredeemed old code cannot survive a subsequent issue;
                # revocation also invalidates a code before redemption.
                code,data=call(lease,"POST","/api/pair",{})
                assert code==200
                old=json.loads(data)["code"]
                code,data=call(lease,"POST","/api/pair",{})
                assert code==200
                fresh=json.loads(data)["code"]
                assert old!=fresh
                assert call(lease,"GET","/auth/connect/"+old,authorized=False)[0]==401
                assert call(lease,"POST","/api/cli-open/pair/revoke",{})[0]==200
                assert call(lease,"GET","/auth/connect/"+fresh,authorized=False)[0]==401
                assert not seen
                # Exercise the native UI bootstrap reads, not just prompt POST.
                code,data=call(lease,"GET",route)
                assert code==200 and json.loads(data)["data"]["id"]==lease.session,(code,data[:500])
                query=urlencode({"directory":str(workspace),"parentID":"null","archived":"false","limit":"1","order":"desc"})
                code,data=call(lease,"GET","/api/session?"+query)
                assert code==200 and [x["id"] for x in json.loads(data)["data"]]==[lease.session],(code,data[:500])
                for endpoint in ("/api/vcs","/api/config","/api/integration","/api/mcp",
                                 "/api/mcp/resource","/api/reference","/api/form"):
                    code,data=call(lease,"GET",endpoint+"?"+urlencode({"location[directory]":str(workspace)}))
                    assert code==200,(endpoint,code,data[:500])
                code,data=call(lease,"GET","/api/experimental/migration/v1")
                assert code==200 and json.loads(data)["status"]=="completed",(code,data[:500])
                assert call(lease,"POST","/api/experimental/migration/v1",{})[0]==403
                assert call(lease,"GET","/api/session?directory=%2Fetc")[0]==403
                for method,path,body in [
                    ("POST",route+"/shell",{"command":"fixture"}),
                    ("POST",route+"/command",{"name":"fixture","text":"x"}),
                    ("POST",route+"/synthetic",{"text":"x"}),
                    ("POST",route+"/fork",{}),
                    ("POST","/api/session",{}),
                    ("PATCH",route,{"permissions":[]}),
                    ("GET","/api/model?location%5Bdirectory%5D=%2Fetc",None),
                    ("POST","/api/session/ses_foreign/prompt",{"text":"x"}),
                ]:
                    assert call(lease,method,path,body)[0]==403,(method,path)
                assert call(lease,"POST",route+"/model",{"model":{"providerID":"cli-open-local","id":"other"}})[0]>=400
                assert not seen
                code,data=call(lease,"POST",route+"/prompt",{"text":"Return the synthetic marker."})
                assert code==200,(code,data[:500])
                code,data=call(lease,"POST","/api/experimental/session/"+lease.session+"/wait",{})
                assert code==200 or code==204,(code,data[:500])
                code,data=call(lease,"GET",route+"/message")
                assert code==200 and MARKER.encode() in data,(code,data[:500])
                assert len(seen)==1,len(seen)
                path,body=seen[0]
                assert path=="/v1/chat/completions" and body["model"]==MODEL
                assert not body.get("tools") and body["stream_options"]=={"include_usage":True}
                assert "CLI_OPEN supervisor" in json.dumps(body["messages"])
                state=NATIVE["budget_status"](lease.ledger,MODEL,lease.session)
                assert state["requests"]==[1,4] and state["state"]=="active",state
                assert state["output_charged"]==[4,2048] and state["output_measured"]==4 and state["output_held"]==0,state
                assert state["last_truncated"] is False and body["max_tokens"]==512,state
                # A retryable HTTP failure must end the turn, not schedule retries.
                code,data=call(lease,"POST",route+"/prompt",{"text":"Second synthetic request."})
                assert code==200,(code,data[:500])
                code,data=call(lease,"POST","/api/experimental/session/"+lease.session+"/wait",{})
                assert code in (200,204),(code,data[:500])
                code,data=call(lease,"GET",route+"/message")
                assert code==200 and len(seen)==2,(code,len(seen))
                state=NATIVE["budget_status"](lease.ledger,MODEL,lease.session)
                assert state["requests"]==[2,4] and state["state"]=="blocked",state
                assert state["output_charged"]==[516,2048] and state["output_held"]==512,state
            assert json.loads((reports/"interactive-status.json").read_text())["state"]=="closed"
        print("PASS native composer API -> authenticated persistent text gateway -> verified synthetic response; denied alternate routes")
    finally:
        upstream.shutdown()
        upstream.server_close()
        worker.join(2)


if __name__=="__main__":
    main()
