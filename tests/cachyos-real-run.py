"""Opt-in supervised qualification against prepared llama.cpp and GGUF artifacts."""
import argparse
import json
import os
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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review", action="store_true", help="Qualify an isolated model edit proposal instead of the read smoke test")
    options = parser.parse_args()
    runtime, model = (fixture[name] for name in ("RUNTIME", "MODEL"))
    alias = os.environ.get("CLI_OPEN_LOCAL_MODEL_ALIAS", fixture["ALIAS"])
    if not runtime.is_file() or not model.is_file():
        raise SystemExit("BLOCKED: prepare llama-server and GGUF with CLI_OPEN_LLAMA_SERVER and CLI_OPEN_LOCAL_MODEL")
    port = fixture["free_port"]()
    with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryFile() as log:
        root = Path(directory)
        with subprocess.Popen(
            [str(runtime), "-m", str(model), "--host", "127.0.0.1", "--port", str(port),
             "--jinja", "--alias", alias, "-c", "4096", "-t", "3", "--parallel", "1",
             "--temp", "0", "--reasoning", "off", "--n-gpu-layers", "0"],
            stdout=log, stderr=log,
        ) as server:
            try:
                fixture["wait_ready"](port, server)
                check = review if options.review else read
                check(root, port, alias)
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


def read(root, port, alias):
    marker = str(secrets.randbelow(900000) + 100000)
    source = root / "fixture.txt"
    source.write_text(marker + "\n")
    state = root / "state"
    report = json.loads(subprocess.check_output(
        [str(ROOT / "bin/cli-open"), "run", str(source), "--state", str(state),
         "--port", str(port), "--model", alias, "--seconds", "240",
         "--upstream-timeout", "120", "--prompt",
         "What six-digit number is in the file? After the read succeeds, copy the number from the tool result."],
        timeout=250,
    ))
    assert report["reads"] >= 1 and marker in report["result"], "Expected the authorized read result"
    with sqlite3.connect(state / "task.sqlite") as db:
        operations = db.execute("SELECT status FROM operation ORDER BY id").fetchall()
        assert len(operations) >= 2 and all(status == "complete" for status, in operations)
    print(f"PASS supervised real-model read and accounting ({len(operations)} requests)", flush=True)
    assert marker in report["answer"], f"Missing {marker} in final answer: {report['answer'][:160]!r}"
    print("PASS supervised real-model grounded final answer", flush=True)


def review(root, port, alias):
    project = root / "project"
    project.mkdir()
    source = project / "settings.py"
    original = 'status = "draft"\nkeep = True\n'
    source.write_text(original)
    git = ["git", "-c", "user.name=CLI Open Fixture", "-c", "user.email=fixture@example.invalid",
           "-C", str(project)]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", source.name], check=True)
    subprocess.run([*git, "commit", "-qm", "Fixture"], check=True)
    state = root / "review"
    result = subprocess.run(
        [str(ROOT / "bin/cli-open"), "run", str(source), "--state", str(state),
         "--port", str(port), "--model", alias, "--seconds", "240", "--upstream-timeout", "120",
         "--propose-edit", str(project), "--structured-proposal", "--prompt",
         'Change only the value of status to "ready". Keep the other assignment. '
         'End the JSON text value with an escaped newline (\\n).'],
        capture_output=True, text=True, timeout=250,
    )
    if result.returncode:
        database = state / "native.sqlite"
        if database.is_file():
            with sqlite3.connect(database.as_uri() + "?mode=ro", uri=True) as db:
                texts = db.execute(
                    "SELECT substr(json_extract(part.value, '$.text'), 1, 256) "
                    "FROM session_message, json_each(data, '$.content') AS part "
                    "WHERE session_message.type = 'assistant' AND json_extract(part.value, '$.type') = 'text' "
                    "ORDER BY session_message.seq DESC LIMIT 2"
                ).fetchall()
                print(f"Synthetic proposal response: {texts!r}", file=sys.stderr)
        raise AssertionError(result.stderr.strip())
    report = json.loads(result.stdout)
    assert report["mode"] == "review-only" and report["approval"]
    assert report["proposal"]["edits"] == [
        {"operation": "replace", "path": source.name, "text": 'status = "ready"\nkeep = True\n'}
    ], repr(report["proposal"])
    assert source.read_text() == original
    print("PASS supervised real-model edit proposal and isolated review", flush=True)


if __name__ == "__main__":
    main()
