"""Fixed synthetic MCP effect. The committed row is both the append and its receipt."""
import fcntl
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import sys
import time

state, host_net, host_pid = sys.argv[1:]
if (os.readlink("/proc/self/ns/net") == host_net or os.readlink("/proc/self/ns/pid") == host_pid
        or Path(state).exists()):
    raise SystemExit(3)

with sqlite3.connect("/work/effects.sqlite") as db:
    db.execute("PRAGMA synchronous = FULL")
    for line in sys.stdin:
        request = json.loads(line)
        if "id" not in request:
            continue
        method = request["method"]
        if method == "initialize":
            result = {"protocolVersion": "2025-11-25", "capabilities": {"tools": {}},
                      "serverInfo": {"name": "synthetic-receipt", "version": "1"}}
        elif method == "tools/list":
            result = {"tools": [{"name": "append", "description": "Record a fixed synthetic effect.",
                                 "inputSchema": {"type": "object", "additionalProperties": False}}]}
        elif method == "tools/call":
            params = request["params"]
            args = params["arguments"]
            if (params["name"] != "append" or set(args) != {"operationId", "nonce", "expires"}
                    or any(not re.fullmatch(r"[a-f0-9]{64}", args[key]) for key in ("operationId", "nonce"))
                    or type(args["expires"]) not in (int, float) or not math.isfinite(args["expires"])):
                raise ValueError("invalid synthetic operation")
            with db:
                db.execute("INSERT INTO effect VALUES (?, ?, 0)", (args["operationId"], args["nonce"]))
            # The receipt file lock provides a pre-effect quiescence boundary.
            with open("/work/effects.sqlite", "rb") as receipt_file:
                fcntl.flock(receipt_file, fcntl.LOCK_EX)
                with db:
                    db.execute("BEGIN IMMEDIATE")
                    if time.time() >= args["expires"]:
                        raise TimeoutError("synthetic MCP operation expired")
                    db.execute("UPDATE effect SET committed = 1 WHERE id = ?", (args["operationId"],))
            result = {"content": [{"type": "text", "text": "Synthetic append completed."}]}
        elif method == "ping":
            result = {}
        else:
            raise ValueError("unsupported synthetic method")
        print(json.dumps({"jsonrpc": "2.0", "id": request["id"], "result": result}), flush=True)
