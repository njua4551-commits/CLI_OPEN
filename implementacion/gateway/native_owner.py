"""Private stdio owner for the existing N09 family ledger.

Only a trusted native host may start this process and supply verified scope,
wire identity and terminal evidence. No network listener, model-facing tool,
credentials or prompt data are accepted here. Live receipts are bounded by the ledger.
"""
import argparse
import json
from pathlib import Path
import runpy
import sys

NativeFamily = runpy.run_path(str(Path(__file__).with_name("native_family.py")))["NativeFamily"]
MAX_FRAME = 16384
PROFILE = {"root", "location_digest", "targets", "requests", "input_bytes",
           "output_tokens", "effects", "seconds", "create"}


class ProtocolError(Exception):
    pass


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ProtocolError("duplicate field")
        result[key] = value
    return result


def read_frame(source):
    data = source.readline(MAX_FRAME + 1)
    if not data:
        return None
    if len(data) > MAX_FRAME or not data.endswith(b"\n"):
        raise ProtocolError("invalid frame")
    try:
        result = json.loads(data.decode("utf-8"), object_pairs_hook=unique_object,
                            parse_constant=lambda _: (_ for _ in ()).throw(ProtocolError("constant")))
    except (UnicodeError, ValueError, RecursionError) as error:
        raise ProtocolError("invalid JSON") from error
    if not isinstance(result, dict):
        raise ProtocolError("invalid message")
    return result


def fields(message, expected):
    if set(message) != {"seq", "op", *expected}:
        raise ProtocolError("invalid fields")


def reply(output, seq, **value):
    output.write((json.dumps({"seq": seq, **value}, separators=(",", ":")) + "\n").encode())
    output.flush()


def serve(family, source, output):
    seq = 1
    active = {}
    try:
        while True:
            message = read_frame(source)
            if message is None:
                return 1 if active else 0
            if type(message.get("seq")) is not int or message["seq"] != seq:
                raise ProtocolError("invalid sequence")
            op = message.get("op")
            if op in ("check_scope", "check_target"):
                expected = {"ancestry", "location_digest"}
                if op == "check_target":
                    expected.add("target")
                fields(message, expected)
                try:
                    family.authorize(message["ancestry"], message["location_digest"],
                                     message.get("target"))
                    if op == "check_target" and message["target"] is None:
                        raise ValueError("missing destination")
                except ValueError:
                    reply(output, seq, ok=False, error="admission_denied")
                else:
                    reply(output, seq, ok=True)
            elif op in ("admit_child", "cancel_family"):
                expected = {"ancestry", "location_digest"}
                if op == "admit_child":
                    expected |= {"admission_key", "child_id", "task_digest", "scope_chain"}
                fields(message, expected)
                try:
                    if op == "admit_child":
                        family.admit_child(message["ancestry"], message["location_digest"],
                                           message["admission_key"], message["child_id"], message["task_digest"],
                                           message["scope_chain"])
                    else:
                        family.cancel_family(message["ancestry"], message["location_digest"])
                except ValueError:
                    reply(output, seq, ok=False, error="admission_denied")
                else:
                    reply(output, seq, ok=True)
            elif op == "reserve_request":
                fields(message, {"ancestry", "location_digest", "target", "kind",
                                 "attempt_key", "size", "tokens"})
                if len(active) >= family.ledger.native_inflight:
                    reply(output, seq, ok=False, error="operation_pending")
                else:
                    try:
                        receipt = family.reserve(
                            message["ancestry"], message["location_digest"],
                            target=message["target"], kind=message["kind"],
                            attempt_key=message["attempt_key"], size=message["size"],
                            tokens=message["tokens"])
                    except ValueError:
                        reply(output, seq, ok=False, error="admission_denied")
                    else:
                        active[seq] = ("request", receipt)
                        reply(output, seq, ok=True, receipt=seq)
            elif op == "reserve_effect":
                fields(message, {"ancestry", "location_digest", "effect_key"})
                if len(active) >= family.ledger.native_inflight:
                    reply(output, seq, ok=False, error="operation_pending")
                else:
                    try:
                        receipt = family.reserve_effect(
                            message["ancestry"], message["location_digest"], message["effect_key"])
                    except ValueError:
                        reply(output, seq, ok=False, error="admission_denied")
                    else:
                        active[seq] = ("effect", receipt)
                        reply(output, seq, ok=True, receipt=seq)
            elif op in ("settle_request", "settle_effect"):
                field = "usage" if op == "settle_request" else "completed"
                fields(message, {"receipt", field})
                key = message["receipt"]
                if type(key) is not int or key not in active or active[key][0] != op.removeprefix("settle_"):
                    raise ProtocolError("receipt mismatch")
                receipt = active[key][1]
                if op == "settle_request":
                    valid = family.settle(receipt, validated_usage=message["usage"])
                else:
                    if type(message["completed"]) is not bool:
                        raise ProtocolError("invalid effect evidence")
                    valid = message["completed"]
                    family.settle_effect(receipt, completed=valid)
                del active[key]
                if valid:
                    reply(output, seq, ok=True)
                else:
                    reply(output, seq, ok=False, error="uncertain")
            elif op == "close":
                fields(message, set())
                if active:
                    raise ProtocolError("operation pending on close")
                reply(output, seq, ok=True)
                return 0
            else:
                raise ProtocolError("unknown operation")
            seq += 1
    finally:
        # EOF, broken pipe, malformed or mismatched evidence: hold the cap.
        # If cleanup itself fails, reopening the existing ledger marks the
        # still-reserved row uncertain. Never create a replacement ledger.
        for kind, receipt in active.values():
            try:
                if kind == "request":
                    family.settle(receipt, validated_usage=None)
                else:
                    family.settle_effect(receipt, completed=False)
            except Exception:
                # Reopening marks any remaining reserved row uncertain.
                continue


def run(state, source, output):
    message = read_frame(source)
    if message is None:
        raise ProtocolError("missing open")
    fields(message, {"profile"})
    profile = message["profile"]
    if (type(message["seq"]) is not int or message["seq"] != 0
            or message["op"] != "open" or not isinstance(profile, dict)
            or not PROFILE <= set(profile) <= PROFILE | {"max_inflight", "max_children"}
            or type(profile["create"]) is not bool):
        raise ProtocolError("invalid open")
    with NativeFamily.open(state, **profile) as family:
        reply(output, 0, ok=True)
        return serve(family, source, output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, required=True)
    args = parser.parse_args()
    try:
        if not args.state.is_absolute():
            raise ProtocolError("absolute state path required")
        return run(args.state, sys.stdin.buffer, sys.stdout.buffer)
    except Exception:
        # Exceptions may carry paths or untrusted data; do not emit them.
        print("N09 private owner stopped; admission unavailable", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
