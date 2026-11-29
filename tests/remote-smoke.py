"""Explicit one-shot real-provider qualification; never part of CI."""
import argparse
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--approve-remote", action="store_true")
    args = parser.parse_args()
    if not args.approve_remote or not os.environ.get("CLI_OPEN_REMOTE_API_KEY"):
        parser.error("explicit approval and CLI_OPEN_REMOTE_API_KEY are required")
    marker = "CLI_OPEN_TEST_" + secrets.token_hex(8)
    with tempfile.TemporaryDirectory(prefix="cli-open-remote-") as directory:
        root = Path(directory).resolve()
        source = root / "fixture.txt"
        source.write_text(marker + "\n", encoding="utf-8")
        command = [sys.executable, "-I", "-B", str(ROOT / "implementacion/supervisor"),
                   "run-read-task", str(source), "--state", str(root / "task"),
                   "--identity", "remote_smoke", "--remote-url", args.url, "--model", args.model,
                   "--seconds", "90", "--approve-remote"]
        result = subprocess.run(command, env=os.environ.copy(), capture_output=True, timeout=100)
        if result.returncode:
            print("Remote qualification failed; no automatic retry. Billing may be unknown.", file=sys.stderr)
            return 1
        report = json.loads(result.stdout)
        if not (report.get("reads", 0) >= 1 and marker in report.get("result", "")
                and marker in report.get("answer", "") and report.get("remote", {}).get("requests", 0) >= 2):
            print("Remote result did not prove a complete tool-and-answer cycle.", file=sys.stderr)
            return 1
        print(json.dumps({"remote_read": "PASS", "reads": report["reads"], **report["remote"]}, indent=2))
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
