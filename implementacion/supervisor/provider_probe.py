"""Explicit bounded synthetic loopback protocol probe; no host tools or credentials."""
import http.client
import json
from pathlib import Path
import runpy
import secrets

HERE = Path(__file__).resolve().parent
MAX_BODY = 512 * 1024
CHAT = "/v1/chat/completions"
RESPONSES = "/v1/responses"
TOOL = {"name":"fixture_lookup","description":"Return an opaque test marker for the fixed fixture key.",
        "parameters":{"type":"object","properties":{"key":{"type":"string","enum":["fixture"]}},
                      "required":["key"],"additionalProperties":False}}
QUESTION = "Call fixture_lookup exactly once with key fixture. After the tool returns, reply with its exact marker and nothing else."
TEXT_QUESTION = "Reply exactly with CLI_OPEN_TEXT_OK and nothing else."

def post(port, path, body, seconds):
    if path not in (CHAT, RESPONSES):
        raise ValueError("invalid fixture route")
    data = json.dumps(body, ensure_ascii=True, allow_nan=False).encode("ascii")
    if len(data) > 16384:
        raise ValueError("fixture request too large")
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=seconds)
    try:
        connection.request("POST",path,data,{"Content-Type":"application/json","Connection":"close"})
        with connection.getresponse() as response:
            if not 200 <= response.status < 300:
                return response.status, None
            raw = response.read(MAX_BODY+1)
            if len(raw) > MAX_BODY:
                return response.status, None
            value = json.loads(raw)
            return response.status, value if isinstance(value,dict) else None
    except (OSError, http.client.HTTPException, ValueError, RecursionError):
        return None, None
    finally:
        connection.close()

def chat_message(value):
    choices = value.get("choices") if isinstance(value,dict) else None
    if not isinstance(choices,list) or len(choices)!=1 or not isinstance(choices[0],dict):
        return {}
    message = choices[0].get("message")
    return message if isinstance(message,dict) and message.get("role")=="assistant" else {}

def chat_observation(value):
    """Fixed metadata only; reasoning text is neither printed nor a final answer."""
    message = chat_message(value)
    choices = value.get("choices") if isinstance(value,dict) else None
    choice = choices[0] if isinstance(choices,list) and len(choices)==1 and isinstance(choices[0],dict) else {}
    content = message.get("content")
    reasoning = message.get("reasoning_content") or message.get("reasoning") or ""
    finish = choice.get("finish_reason")
    final_bytes = len(content.encode("utf-8")) if isinstance(content,str) else None
    reasoning_bytes = len(reasoning.encode("utf-8")) if isinstance(reasoning,str) else None
    if not message:
        outcome = "invalid-message"
    elif not final_bytes and reasoning_bytes:
        outcome = "reasoning-only-length" if finish=="length" else "reasoning-only"
    elif not final_bytes:
        outcome = "no-final-text"
    else:
        outcome = "final-text-present"
    return {"valid_response":bool(message),"content_bytes":final_bytes,"reasoning_bytes":reasoning_bytes,
            "finish_reason":finish if finish in ("stop","length","tool_calls","content_filter") else "unknown",
            "outcome":outcome}

def result_text(value):
    items = value.get("output") if isinstance(value,dict) else None
    if not isinstance(items,list):
        return ""
    parts = []
    for item in items:
        if isinstance(item,dict) and item.get("type")=="message" and item.get("role")=="assistant":
            for part in item.get("content",[]) if isinstance(item.get("content"),list) else []:
                if isinstance(part,dict) and part.get("type")=="output_text" and isinstance(part.get("text"),str):
                    parts.append(part["text"])
    return "".join(parts)

def valid_arguments(raw):
    try:
        return isinstance(raw,str) and len(raw)<=256 and json.loads(raw)=={"key":"fixture"}
    except (ValueError,RecursionError):
        return False

def valid_id(value):
    return isinstance(value,str) and 0<len(value)<=256 and all(ch.isascii() and (ch.isalnum() or ch in "_-") for ch in value)

def inspect(port, model, tokens, seconds, compare_thinking=False, send=post):
    calls = 0
    last_contract = "not-started"
    def request(path, body):
        nonlocal calls, last_contract
        calls += 1
        if calls > 7:
            raise ValueError("fixture request ceiling")
        status, value = send(port,path,body,seconds)
        if not isinstance(value,dict):
            last_contract = "missing-json"
            return status,None
        if value.get("model")!=model:
            last_contract = "model-mismatch" if isinstance(value.get("model"),str) else "missing-model"
            return status,None
        last_contract = "matched-model"
        return status,value
    def verdict(status, ok, detail):
        return {"status":"PASS" if ok else ("BLOCKED" if status is None or not 200<=status<300 else "FAIL"),
                "http":status,"detail":detail,"contract":last_contract}
    def chat(messages, **extra):
        return request(CHAT,{"model":model,"messages":messages,"stream":False,
                            "max_tokens":tokens,"temperature":0,**extra})
    def responses(items, **extra):
        return request(RESPONSES,{"model":model,"input":items,"stream":False,"store":False,
                                "max_output_tokens":tokens,**extra})
    user = [{"role":"user","content":TEXT_QUESTION}]
    status,value=chat(user)
    report={"text":verdict(status,chat_message(value).get("content","").strip()=="CLI_OPEN_TEXT_OK"
                           if isinstance(chat_message(value).get("content"),str) else False,"exact text marker")}
    report["text"]["observation"] = chat_observation(value)
    messages=[{"role":"user","content":QUESTION}]
    tool=[{"type":"function","function":TOOL}]
    status,value=chat(messages,tools=tool,tool_choice="auto",parallel_tool_calls=False)
    message=chat_message(value)
    found=message.get("tool_calls")
    call=found[0] if isinstance(found,list) and len(found)==1 and isinstance(found[0],dict) else {}
    fn=call.get("function") if isinstance(call.get("function"),dict) else {}
    good=call.get("type")=="function" and valid_id(call.get("id")) and fn.get("name")==TOOL["name"] and valid_arguments(fn.get("arguments"))
    report["chat_tool_call"]=verdict(status,good,"one structured synthetic function call; no textual emulation")
    report["chat_tool_call"]["observation"]=chat_observation(value)
    report["chat_tool_result"]={"status":"BLOCKED","detail":"no verified call"}
    if good:
        marker="fixture-"+secrets.token_hex(12)
        assistant={"role":"assistant","content":None,"tool_calls":[{"id":call["id"],"type":"function",
                   "function":{"name":TOOL["name"],"arguments":fn["arguments"]}}]}
        status,value=chat([*messages,assistant,{"role":"tool","tool_call_id":call["id"],"content":marker}],
                          tools=tool,tool_choice="none")
        report["chat_tool_result"]=verdict(status,chat_message(value).get("content")==marker,"opaque marker returned exactly")
    response_tools=[{"type":"function",**TOOL}]
    status,value=responses(messages,tools=response_tools,tool_choice="auto",parallel_tool_calls=False)
    items=value.get("output") if isinstance(value,dict) else None
    found=[x for x in items if isinstance(x,dict) and x.get("type")=="function_call"] if isinstance(items,list) else []
    call=found[0] if len(found)==1 else {}
    good=valid_id(call.get("call_id")) and call.get("name")==TOOL["name"] and valid_arguments(call.get("arguments"))
    report["responses_tool_call"]=verdict(status,good,"HTTP success alone is insufficient")
    report["responses_tool_result"]={"status":"BLOCKED","detail":"no verified call"}
    if good:
        marker="fixture-"+secrets.token_hex(12)
        prior=[x for x in items if isinstance(x,dict) and x.get("type") in ("function_call","reasoning")]
        status,value=responses([*messages,*prior,{"type":"function_call_output","call_id":call["call_id"],"output":marker}],
                               tools=response_tools,tool_choice="none")
        report["responses_tool_result"]=verdict(status,result_text(value).strip()==marker,"opaque marker returned exactly")
    if compare_thinking:
        observations={}
        for enabled in (False,True):
            status,value=chat(user,chat_template_kwargs={"enable_thinking":enabled})
            message=chat_message(value)
            observations[str(enabled).lower()]={"http":status,"contract":last_contract,**chat_observation(value),
                "exact_text":message.get("content")=="CLI_OPEN_TEXT_OK"}
        report["thinking"]={"status":"OBSERVED","observations":observations,
                            "detail":"A single comparison is not proof of template or internal reasoning behavior."}
    return {"model":model,"scope":"synthetic-loopback-only","requests":calls,"request_ceiling":7,
            "max_output_requested_per_request":tokens,"upstream_cap_verified":False,"capabilities":report,
            "authorization_granted":False}

def run(options):
    if not options.approve_local or not 1<=options.output_tokens<=2048 or not 1<=options.seconds<=300:
        raise ValueError("explicit local approval and bounded probe limits required")
    port,model=runpy.run_path(str(HERE/"local_profile.py"))["load"](options.local_profile)
    return inspect(port,model,options.output_tokens,options.seconds,options.llama_thinking)
