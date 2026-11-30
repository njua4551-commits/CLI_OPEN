"""Validate a large synthetic text proposal with the pinned isolated editor."""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "implementacion/supervisor"


def synthetic_inference(prompt, answer):
    transport = (RUNTIME / "chatgpt_text_transport.mjs").as_uri()
    script = """
import { readFileSync } from "node:fs"
const { ENDPOINT, oneShot } = await import(process.argv[1])
const { prompt, answer } = JSON.parse(readFileSync(0, "utf8"))
const event = value => "data: " + JSON.stringify(value) + "\\n\\n"
const response = { id: "fixture-1", model: "fixture" }
const frames = [event({ type: "response.created", response })]
const chars = Array.from(answer)
for (let offset = 0; offset < chars.length; offset += 32) {
  frames.push(event({ type: "response.output_text.delta", delta: chars.slice(offset, offset + 32).join("") }))
}
frames.push(event({ type: "response.completed", response: {
  ...response, status: "completed", usage: { input_tokens: 1, output_tokens: 1 },
} }))
let inputBytes = 0
const gate = oneShot("fixture", prompt, Date.now() + 10000, async (_, options) => {
  inputBytes = Buffer.byteLength(options.body)
  const iterator = frames.values()
  return new Response(new ReadableStream({ pull(controller) {
    const frame = iterator.next()
    if (frame.done) controller.close()
    else controller.enqueue(new TextEncoder().encode(frame.value))
  } }), { headers: { "content-type": "text/event-stream" } })
})
const sdk = await gate.fetch(new Request(ENDPOINT, { method: "POST",
  headers: { authorization: "Bearer synthetic-fixture" },
  body: JSON.stringify({ model: "fixture", input: [{ type: "message", role: "user", content: prompt }],
    stream: true, store: false }),
}))
const replay = await sdk.text()
if (replay !== frames.join("") || !gate.state.completed) throw new Error("incomplete synthetic replay")
console.log(JSON.stringify({ requests: gate.state.requests, answer: gate.state.answer,
  transport: { inputBytes, streamBytes: Buffer.byteLength(replay), events: frames.length } }))
"""
    return subprocess.check_output(["node", "--input-type=module", "-e", script, transport],
                                   input=json.dumps({"prompt": prompt, "answer": answer}).encode(), timeout=20)


def main():
    correct = "--correct" in sys.argv[1:]
    supervisor = runpy.run_path(str(RUNTIME / "__main__.py"))
    development = runpy.run_path(str(RUNTIME / "development_flow.py"))
    git = runpy.run_path(str(RUNTIME / "workspace_git.py"))["git"]
    with tempfile.TemporaryDirectory(prefix="cli-open-multifile-fixture-") as directory:
        root = Path(directory).resolve()
        source = root / "example.py"
        original = "# fixture source\n" * 2048
        source.write_text(original, encoding="utf-8")
        git(root, "init", "-b", "fixture")
        git(root, "add", source.name)
        git(root, "commit", "-m", "Synthetic baseline")
        refs = git(root, "show-ref")
        edits = [
            {"operation": operation, "path": name, "text": f"# {name} 雪🌋\n" * 3072}
            for operation, name in (("replace", source.name), ("create", "second.py"),
                                    ("create", "third.py"))
        ]
        answer = json.dumps({"edits": edits}, ensure_ascii=False)
        answer_bytes = len(answer.encode("utf-8"))
        receipt = json.dumps({"requests": 1, "answer": answer}).encode("ascii")
        assert 64 * 1024 < answer_bytes < 256 * 1024 < len(receipt)
        calls = []
        amendment = json.dumps({"edits": [{"operation": "amend", "path": source.name,
            "hunks": [{"old": "# bad candidate marker", "new": "# good candidate marker"}]}]})
        if correct:
            edits[0]["text"] = "# good candidate marker\n" + edits[0]["text"]

        def infer(_, prompt):
            assert json.dumps(original) in prompt
            calls.append(1)
            if not correct:
                return development["stage_result"](receipt, 0)
            if len(calls) == 2:
                assert "bad candidate marker" in prompt
                answer_text = amendment
            else:
                failed = [{**edits[0], "text": edits[0]["text"].replace(
                    "# good candidate marker", "# bad candidate marker", 1)}, *edits[1:]]
                answer_text = json.dumps({"edits": failed}, ensure_ascii=False)
            stage_start = time.monotonic()
            print(f"synthetic inference {len(calls)} begin", file=sys.stderr, flush=True)
            try:
                return development["stage_result"](synthetic_inference(prompt, answer_text), 0)
            finally:
                print(f"synthetic inference {len(calls)} elapsed={time.monotonic() - stage_start:.3f}s",
                      file=sys.stderr, flush=True)

        digests = {edit["path"]: hashlib.sha256(edit["text"].encode("utf-8")).hexdigest()
                   for edit in edits}
        checks = (
            "import hashlib; from pathlib import Path\n"
            f"expected = {digests!r}\n"
            "for name, digest in expected.items():\n"
            "    assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == digest\n"
        )
        options = SimpleNamespace(
            source=root, profile=root.parent / (root.name + "-unused-profile"), model="fixture",
            prompt="Generate three synthetic files.", include=[source.name],
            create=["second.py", "third.py"], approve_chatgpt=True, accept_plan_output=True,
            approve_test_feedback=correct, attempts=2 if correct else 1, seconds=180 if correct else 110,
            test_seconds=45 if correct else 60,
            argv=["python3", "-IB", "-c", checks],
        )
        started = time.monotonic()
        report = development["develop"](options, supervisor["bubblewrap_command"], infer=infer)
        assert report["stop_reason"] == "tests_passed"
        assert report["validation"]["exit_code"] == 0
        assert calls == ([1, 1] if correct else [1])
        if correct:
            assert report["attempts"][0]["exit_code"] == 1
            assert report["attempts"][0]["transport"]["events"] > 2000
            full_correction = json.dumps({"edits": edits}, ensure_ascii=False).encode("utf-8")
            assert len(amendment.encode()) < len(full_correction)
        else:
            full_correction = None
        assert report["published"] is False
        assert git(root, "show-ref") == refs and git(root, "status", "--porcelain") == b""
        assert source.read_text(encoding="utf-8") == original
        assert all(not (root / name).exists() for name in options.create)
        print(json.dumps({"files": len(edits), "proposal_bytes": answer_bytes,
                          "child_report_bytes": len(receipt), "validation_exit": 0,
                          "published": False, "real_dispatches": 0, "synthetic_dispatches": len(calls),
                          "correction_bytes": len(amendment.encode()) if correct else None,
                          "full_correction_bytes": len(full_correction) if correct else None,
                          "transport": [item.get("transport") for item in report["attempts"]],
                          "source_unchanged": True,
                          "time_s": round(time.monotonic() - started, 3)}))


if __name__ == "__main__":
    main()
