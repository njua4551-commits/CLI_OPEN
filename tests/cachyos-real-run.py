"""Opt-in supervised qualification against prepared llama.cpp and GGUF artifacts."""
import json
from pathlib import Path
import runpy
import secrets
import sqlite3
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
fixture = runpy.run_path(str(ROOT / "tests/fase6-modelo-local.py"))


def main():
    runtime, model, alias = (fixture[name] for name in ("RUNTIME", "MODEL", "ALIAS"))
    if not runtime.is_file() or not model.is_file():
        raise SystemExit("BLOCKED: prepare llama-server and GGUF with CLI_OPEN_LLAMA_SERVER and CLI_OPEN_LOCAL_MODEL")
    port = fixture["free_port"]()
    with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryFile() as log:
        root = Path(directory)
        marker = "marker-" + secrets.token_hex(4)
        source = root / "fixture.txt"
        source.write_text(marker + "\n")
        with subprocess.Popen(
            [str(runtime), "-m", str(model), "--host", "127.0.0.1", "--port", str(port),
             "--jinja", "--alias", alias, "-c", "4096", "-t", "3", "--parallel", "1",
             "--temp", "0", "--n-gpu-layers", "0"],
            stdout=log, stderr=log,
        ) as server:
            try:
                fixture["wait_ready"](port, server)
                state = root / "state"
                report = json.loads(subprocess.check_output(
                    [str(ROOT / "bin/cli-open"), "run", str(source), "--state", str(state),
                     "--port", str(port), "--model", alias, "--seconds", "180",
                     "--upstream-timeout", "90", "--prompt",
                     "Read input.txt and answer with the exact marker contained in the file."],
                    timeout=190,
                ))
                assert report["reads"] >= 1 and marker in report["result"] and marker in report["answer"], (
                    "Expected the final answer to contain the marker returned by the tool"
                )
                with sqlite3.connect(state / "task.sqlite") as db:
                    operations = db.execute("SELECT status FROM operation ORDER BY id").fetchall()
                    assert len(operations) >= 2 and all(status == "complete" for status, in operations)
                    print(f"PASS supervised real-model read and final answer ({len(operations)} requests)")
            except (AssertionError, subprocess.SubprocessError):
                log.seek(max(0, log.seek(0, 2) - 4096))
                print(log.read().decode("utf-8", errors="replace"), file=sys.stderr)
                raise
            finally:
                server.terminate()
                try:
                    server.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait()


if __name__ == "__main__":
    main()
