"""Bounded local memory/depth adapter for the explicitly authorized account session."""
import json
from pathlib import Path
import runpy
import sys

def main():
    if len(sys.argv)!=2 or sys.argv[1] not in ("context","save"):
        raise ValueError("Invalid account context operation.")
    raw=sys.stdin.buffer.read(4097)
    if not 1<=len(raw)<=4096:
        raise ValueError("Invalid context query.")
    query=raw.decode("utf-8")
    policy=runpy.run_path(str(Path(__file__).resolve().parents[1]/"gateway/interactive_policy.py"))
    request={"messages":[{"role":"user","content":query}]}
    if sys.argv[1]=="save":
        writer=policy["memory_writer"]()
        return {"saved":bool(writer and writer(policy["explicit_memory_statement"](request)))}
    reader=policy["memory_reader"]()
    enriched=policy["with_memory"](request,reader) if reader else request
    return {"text":enriched["messages"][-1]["content"],"memory":bool(reader),
            "depth":policy["select_depth"](query)}

if __name__=="__main__":
    print(json.dumps(main(),ensure_ascii=False))
