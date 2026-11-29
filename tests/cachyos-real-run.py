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
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--review", action="store_true", help="Qualify an isolated model edit proposal")
    mode.add_argument("--project", action="store_true", help="Qualify native search and reading within a project snapshot")
    mode.add_argument("--project-review", action="store_true", help="Qualify a structured two-file model proposal")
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
                if options.review or options.project_review:
                    review(root, port, alias, multiple=options.project_review)
                else:
                    (search if options.project else read)(root, port, alias)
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


def review(root, port, alias, *, multiple=False):
    project = root / "project"
    project.mkdir()
    source = project / "settings.py"
    original = 'status = "draft"\nkeep = True\n'
    source.write_text(original)
    expected = [{"operation": "replace", "path": source.name, "text": 'status = "ready"\nkeep = True\n'}]
    selected = [str(source)]
    prompt = (
        'Change only the value of status to "ready". Keep the other assignment. '
        'End the JSON text value with an escaped newline (\\n).'
    )
    if multiple:
        (project / "version.py").write_text("version = 1\n")
        expected.append({"operation": "replace", "path": "version.py", "text": "version = 2\n"})
        selected = [str(project), "--include", source.name, "--include", "version.py"]
        prompt = (
            'Read settings.py and version.py before responding. Then set status to "ready" in settings.py '
            'and version to 2 in version.py. Keep the other assignment. End both JSON text values with \\n.'
        )
    git = ["git", "-c", "user.name=CLI Open Fixture", "-c", "user.email=fixture@example.invalid",
           "-C", str(project)]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-qm", "Fixture"], check=True)
    state = root / "review"
    result = subprocess.run(
        [str(ROOT / "bin/cli-open"), "run", *selected, "--state", str(state),
         "--port", str(port), "--model", alias, "--seconds", "240", "--upstream-timeout", "120",
         "--propose-edit", str(project), "--structured-proposal", "--prompt", prompt],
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
    assert sorted(report["proposal"]["edits"], key=lambda edit: edit["path"]) == expected, repr(report["proposal"])
    assert source.read_text() == original
    if multiple:
        assert (project / "version.py").read_text() == "version = 1\n"
    print(f"PASS supervised real-model edit proposal and isolated review ({len(expected)} files)", flush=True)


def search(root, port, alias):
    marker = str(secrets.randbelow(900000) + 100000)
    (root / "notes.txt").write_text("General notes.\n")
    (root / "settings.txt").write_text("release_number = " + marker + "\n")
    state = root / "state"
    report = json.loads(subprocess.check_output(
        [str(ROOT / "bin/cli-open"), "run", str(root), "--state", str(state),
         "--include", "notes.txt", "--include", "settings.txt", "--port", str(port),
         "--model", alias, "--seconds", "240", "--upstream-timeout", "120",
         "--prompt", "Search for release_number using grep. Then use read on the matching file and report the number."],
        timeout=250,
    ))
    assert marker in report["result"] and marker in report["answer"], repr(report["answer"])
    with sqlite3.connect((state / "native.sqlite").as_uri() + "?mode=ro", uri=True) as db:
        tools = {name for name, in db.execute(
            "SELECT json_extract(part.value, '$.name') FROM session_message, json_each(data, '$.content') AS part "
            "WHERE json_extract(part.value, '$.state.status') = 'completed'"
        )}
    assert {"grep", "read"} <= tools, tools
    print("PASS supervised real-model project search, read and grounded answer")


if __name__ == "__main__":
    main()
