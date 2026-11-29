"""Private subprocess entry point for resource-admitted development stages."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ("infer", "validate"):
        return 2
    try:
        raw = sys.stdin.buffer.read(131073)
        if len(raw) > 131072:
            raise ValueError("stage input too large")
        settings = json.loads(raw)
        if sys.argv[1] == "infer":
            chat = runpy.run_path(str(HERE / "chatgpt_text.py"))
            options = SimpleNamespace(command="chatgpt-propose", profile=Path(settings["profile"]),
                                      model=settings["model"], seconds=settings["seconds"])
            try:
                result = chat["invoke"](options, settings["prompt"])
            except chat["NativeOperationError"] as error:
                if str(error) in chat["NATIVE_DIAGNOSTICS"]:
                    print(json.dumps({"error": str(error)}, ensure_ascii=True))
                    return 1
                raise ValueError("unrecognized native diagnostic") from None
        else:
            candidate = runpy.run_path(str(HERE / "candidate_validation.py"))
            supervisor = runpy.run_path(str(HERE / "__main__.py"))
            result = candidate["validate"](Path(settings["root"]), settings["proposal"], settings["approval"],
                                           settings["argv"], settings["seconds"], supervisor["bubblewrap_command"])
        print(json.dumps(result, ensure_ascii=True))
        return 0
    except (ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError, RecursionError):
        print("Development stage failed; no automatic retry.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
