"""Private subprocess entry point for resource-admitted development stages."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
INPUT_LIMIT = runpy.run_path(str(HERE / "text_budgets.py"))["STAGE_INPUT"]


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ("infer", "validate", "local-run"):
        return 2
    try:
        raw = sys.stdin.buffer.read(INPUT_LIMIT + 1)
        if len(raw) > INPUT_LIMIT:
            raise ValueError("stage input too large")
        settings = json.loads(raw)
        if sys.argv[1] == "local-run":
            argv = settings["argv"]
            if (not isinstance(argv, list) or not argv or argv[0] != "run"
                    or not all(isinstance(item, str) for item in argv)
                    or "--prompt-stdin" in argv or "--remote-url" in argv
                    or any(item.startswith("--remote-url=") for item in argv)
                    or int(argv[argv.index("--seconds") + 1]) != settings["seconds"]):
                raise ValueError("invalid local stage arguments")
            supervisor = runpy.run_path(str(HERE / "__main__.py"))
            return supervisor["main"](argv, local_stage=True)
        if sys.argv[1] == "infer":
            chat = runpy.run_path(str(HERE / "chatgpt_text.py"))
            options = SimpleNamespace(command="chatgpt-propose", profile=Path(settings["profile"]),
                                      model=settings["model"], seconds=settings["seconds"],
                                      budgets=settings.get("budgets"))
            try:
                result = chat["invoke"](options, settings["prompt"])
            except chat["NativeOperationError"] as error:
                if str(error) in chat["NATIVE_DIAGNOSTICS"]:
                    print(json.dumps({"error": str(error), "dispatches": error.dispatches}, ensure_ascii=True))
                    return 1
                raise ValueError("unrecognized native diagnostic") from None
        else:
            candidate = runpy.run_path(str(HERE / "candidate_validation.py"))
            supervisor = runpy.run_path(str(HERE / "__main__.py"))
            result = candidate["validate"](Path(settings["root"]), settings["proposal"], settings["approval"],
                                           settings["argv"], settings["seconds"], supervisor["bubblewrap_command"])
        print(json.dumps(result, ensure_ascii=True))
        return 0
    except (ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError, RecursionError) as error:
        if sys.argv[1] == "validate":
            validation = runpy.run_path(str(HERE / "workspace_validation.py"))
            diagnostic = validation["validation_diagnostic"](error)
            if diagnostic:
                print(json.dumps({"validation_error": diagnostic, "timeout": isinstance(error, TimeoutError)}))
                return 1
        print("Development stage failed; no automatic retry.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
