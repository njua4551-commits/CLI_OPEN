import { test } from "node:test"
import assert from "node:assert/strict"
import { createHash } from "node:crypto"
import { mkdtemp, readdir, readlink, rm } from "node:fs/promises"
import { tmpdir } from "node:os"
import { join } from "node:path"
import { setTimeout as wait } from "node:timers/promises"
import { ENDPOINT, normalizeBody, oneShot, validateStream } from "../implementacion/supervisor/chatgpt_text_transport.mjs"
const model = "fixture"
const prompt = "selected source"
const body = { model, input: [{ type: "message", role: "user", content: [{ type: "input_text", text: prompt }] }],
  store: false, stream: true, max_output_tokens: 512 }
const request = (payload = body, url = ENDPOINT) => new Request(url, { method: "POST",
  headers: { authorization: "Bearer synthetic-not-a-credential" }, body: JSON.stringify(payload) })
const event = value => "data: " + JSON.stringify(value) + "\n\n"
const created = event({ type: "response.created", response: { id: "r1", model } })
const completed = event({ type: "response.completed", response: { id: "r1", model, status: "completed",
  usage: { input_tokens: 10, output_tokens: 2 } } })
const delta = text => event({ type: "response.output_text.delta", delta: text })
const stream = created + delta("answer") + completed
const KiB = 1024
const MiB = 1024 * KiB
const answerBudget = 256 * KiB
test("public payload removes native output cap and excludes tools", () => {
  assert.deepEqual(normalizeBody(body, model, prompt), { model, input: [{ role: "user", content: prompt }], store: false, stream: true })
  for (const extra of [{ model: "other" }, { store: true }, { tools: [{ type: "function" }] },
    { input: [{ type: "message", role: "user", content: "changed" }] }]) {
    assert.throws(() => normalizeBody({ ...body, ...extra }, model, prompt))
  }
})
test("terminal event, exact identity, usage and bounded answer", () => {
  assert.deepEqual(validateStream(stream, model), { usage: { input: 10, output: 2 }, answer: "answer" })
  for (const bad of [stream.replace("response.completed", "response.incomplete"),
    stream.replace('"id":"r1","model":"fixture","status"', '"id":"other","model":"fixture","status"'),
    created + delta("x".repeat(answerBudget + 1)) + completed]) {
    assert.throws(() => validateStream(bad, model))
  }
})
test("single approved network dispatch, no redirects and no fallback", async () => {
  let calls = 0
  const gate = oneShot(model, prompt, Date.now() + 5000, async (url, options) => {
    calls++
    assert.equal(url, ENDPOINT)
    assert.equal(options.redirect, "error")
    assert.equal(options.headers.get("authorization"), "Bearer synthetic-not-a-credential")
    assert.equal(JSON.parse(options.body).max_output_tokens, undefined)
    return new Response(stream, { headers: { "content-type": "text/event-stream" } })
  })
  await assert.rejects(gate.fetch(request(body, "https://other.example/responses")))
  await assert.rejects(gate.fetch(request({ ...body, store: true })))
  assert.equal(calls, 0)
  const response = await gate.fetch(request())
  assert.equal(await response.text(), stream)
  await assert.rejects(gate.fetch(request()))
  assert.equal(calls, 1)
  assert.equal(gate.state.completed, true)
})
test("uncertain failure never retries", async () => {
  let calls = 0
  const gate = oneShot(model, prompt, Date.now() + 5000, async () => {
    calls++
    return new Response("synthetic limit", { status: 429 })
  })
  await assert.rejects(gate.fetch(request()))
  await assert.rejects(gate.fetch(request()))
  assert.equal(calls, 1)
  assert.equal(gate.state.status, 429)
  assert.equal(gate.state.completed, false)
})
test("expiry and invalid streams fail closed", async () => {
  const expired = oneShot(model, prompt, Date.now() - 1, async () => assert.fail("unexpected dispatch"))
  await assert.rejects(expired.fetch(request()))
  const gate = oneShot(model, prompt, Date.now() + 5000, async () =>
    new Response(event({ type: "response.created", response: { id: "r1", model } })))
  await assert.rejects(gate.fetch(request()))
  assert.equal(gate.state.completed, false)
})

test("oversized request rejected before dispatch with safe stage", async () => {
  const largePrompt = "x".repeat(512)
  const payload = { ...body, input: [{ type: "message", role: "user", content: largePrompt }] }
  const gate = oneShot(model, largePrompt, Date.now() + 5000, async () => assert.fail("unexpected dispatch"),
    { requestBytes: 256 })
  await assert.rejects(gate.fetch(request(payload)))
  assert.equal(gate.state.phase, "request-validation")
  assert.equal(gate.state.requests, 0)
})
test("provider rejection retains dispatch stage without storing error content", async () => {
  const gate = oneShot(model, prompt, Date.now() + 5000, async () => new Response("private error", { status: 403 }))
  await assert.rejects(gate.fetch(request()))
  assert.equal(gate.state.phase, "provider-dispatch")
  assert.equal(gate.state.status, 403)
  assert.equal(gate.state.answer, null)
})
test("concurrent valid requests dispatch exactly once", async () => {
  let calls = 0
  const gate = oneShot(model, prompt, Date.now() + 5000, async () => {
    calls++
    return new Response(stream, { headers: { "content-type": "text/event-stream" } })
  })
  const results = await Promise.allSettled([gate.fetch(request()), gate.fetch(request())])
  assert.equal(results.filter(result => result.status === "fulfilled").length, 1)
  assert.equal(calls, 1)
})

test("concurrent near-cap requests each account only their own bytes", async () => {
  let calls = 0
  const largePrompt = "x".repeat(400)
  const payload = { ...body, input: [{ type: "message", role: "user", content: largePrompt }] }
  const outboundBytes = Buffer.byteLength(JSON.stringify(normalizeBody(payload, model, largePrompt)))
  const gate = oneShot(model, largePrompt, Date.now() + 5000, async () => {
    calls++
    return new Response(stream)
  }, { requestBytes: Buffer.byteLength(JSON.stringify(payload)) })
  const outcomes = await Promise.allSettled([gate.fetch(request(payload)), gate.fetch(request(payload))])
  const passed = outcomes.filter(result => result.status === "fulfilled")
  assert.equal(passed.length, 1)
  assert.equal(await passed[0].value.text(), stream)
  assert.equal(calls, 1)
  assert.equal(gate.state.metrics.requestBytes, outboundBytes)
})
test("caller cancellation closes a stalled response reader", async () => {
  const controller = new AbortController()
  let started
  const reading = new Promise(resolve => { started = resolve })
  let cancelled = false
  const gate = oneShot(model, prompt, Date.now() + 5000, async () =>
    new Response(new ReadableStream({
      pull() { started() },
      cancel() { cancelled = true },
    }), { headers: { "content-type": "text/event-stream" } }))
  const attempted = gate.fetch(request(), { signal: controller.signal })
  await reading
  controller.abort()
  await assert.rejects(attempted)
  assert.equal(cancelled, true)
  assert.equal(gate.state.requests, 1)
  assert.equal(gate.state.completed, false)
  assert.equal(gate.state.streamCheck, "stream-cancelled")
})


test("local discovery probes neither dispatch nor alter diagnostic state", async () => {
  let sends = 0
  const gate = oneShot(model, prompt, Date.now() + 5000, async () => {
    sends++
    return new Response(stream, { headers: { "content-type": "text/event-stream" } })
  })
  for (const url of ["http://localhost:1234/v1/models", "http://localhost:11434/api/tags",
    "http://127.0.0.1:8000/v1/models"]) {
    await assert.rejects(gate.fetch(url))
    assert.equal(gate.state.phase, "not-called")
    assert.equal(gate.state.requests, 0)
  }
  assert.equal(await (await gate.fetch(request())).text(), stream)
  assert.equal(sends, 1)
  assert.equal(gate.state.requests, 1)
  assert.equal(gate.state.phase, "completed")
  await assert.rejects(gate.fetch("http://localhost:1234/v1/models"))
  assert.equal(gate.state.phase, "completed")
})

test("OpenCode recording accepts its documented snapshot and rejects other identities", async t => {
  const { readFileSync } = await import("node:fs")
  const slug = "gpt-5.5"
  const snapshot = "gpt-5.5-2026-04-23"
  const excerpt = stream.replaceAll('"model":"fixture"', '"model":"' + snapshot + '"')
  assert.equal(validateStream(excerpt + "data: [DONE]\n\n", slug).answer, "answer")
  assert.throws(() => validateStream(excerpt.replaceAll(snapshot, "gpt-5.5-2026-04-24"), slug),
    { message: "created-model-mismatch" })
  assert.throws(() => validateStream(excerpt.replace(snapshot + '","status', slug + '","status'), slug),
    { message: "completed-model-mismatch" })

  const path = new URL("../.fase1/opencode/packages/ai/test/fixtures/recordings/openai-responses/openai-responses-gpt-5-5-reasoning.json", import.meta.url)
  await t.test("replay complete upstream recording when the pinned checkout is installed", t => {
    let fixture
    try { fixture = JSON.parse(readFileSync(path, "utf8")) }
    catch (error) {
      if (error.code === "ENOENT") return t.skip("pinned OpenCode checkout unavailable")
      throw error
    }
    const recorded = fixture.interactions[0].response.body
    assert.ok(validateStream(recorded, slug).answer.trim())
  })
})

test("resolved Fast request preserves priority and requires its upstream slug", () => {
  const upstream = "gpt-5.6-luna"
  const fast = { ...body, model: upstream, service_tier: "priority" }
  assert.equal(normalizeBody(fast, upstream, prompt).service_tier, "priority")
  assert.throws(() => normalizeBody({ ...fast, model: upstream + "-fast" }, upstream, prompt))
})

test("HTTP 200 stream diagnostics contain only fixed failure codes", async () => {
  const gate = oneShot(model, prompt, Date.now() + 5000, async () =>
    new Response(stream.replace('"model":"fixture"', '"model":"private unexpected value"'),
      { headers: { "content-type": "text/event-stream" } }))
  await assert.rejects(gate.fetch(request()), { message: "created-model-mismatch" })
  assert.equal(gate.state.streamCheck, "created-model-mismatch")
  assert.equal(gate.state.status, 200)
  assert.equal(gate.state.requests, 1)
  assert.equal(gate.state.answer, null)
})

test("stream is judged by its body, and the media type is recorded for diagnostics", async () => {
  for (const [headers, expected] of [[{ "content-type": "application/json; charset=utf-8" }, "application/json"],
                                    [{}, "absent"],
                                    [{ "content-type": "text/event-stream; charset=utf-8" }, "text/event-stream"]]) {
    const gate = oneShot(model, prompt, Date.now() + 5000, async () => new Response(new TextEncoder().encode(stream), { headers }))
    const response = await gate.fetch(request())
    assert.equal(await response.text(), stream)
    assert.equal(gate.state.contentType, expected)
    assert.equal(gate.state.completed, true)
  }
  const bad = oneShot(model, prompt, Date.now() + 5000, async () =>
    new Response('{"id":"r1","status":"completed"}', { headers: { "content-type": "application/json" } }))
  await assert.rejects(bad.fetch(request()))
  assert.equal(bad.state.contentType, "application/json")
  assert.equal(bad.state.completed, false)
  assert.equal(bad.state.phase, "stream-sse")
})


test("text profile rejects tool schemas and follow-up tool results before dispatch", async () => {
  const gate = oneShot(model, prompt, Date.now() + 5000, async () => assert.fail("unexpected dispatch"))
  for (const payload of [
    { ...body, tools: [{ type: "function", name: "read" }] },
    { ...body, tool_choice: "required" },
    { ...body, input: [...body.input, { type: "function_call_output", call_id: "fixture", output: "synthetic" }] },
  ]) {
    await assert.rejects(gate.fetch(request(payload)))
    assert.equal(gate.state.requests, 0)
  }
})

test("text profile rejects tool output even if a text answer is present", async () => {
  const created = event({ type: "response.created", response: { id: "r1", model } })
  const tail = stream.slice(created.length)
  for (const [extra, code] of [
    [{ type: "response.function_call_arguments.delta", delta: "{}" }, "unsupported-tool-event"],
    [{ type: "response.function_call_arguments.done", arguments: "{}" }, "unsupported-tool-event"],
    [{ type: "response.custom_tool_call_input.delta", delta: "fixture" }, "unsupported-tool-event"],
    [{ type: "response.output_item.added", item: { type: "function_call", name: "read" } }, "unsupported-output-item"],
    [{ type: "response.output_item.done", item: { type: "function_call", name: "read" } }, "unsupported-output-item"],
  ]) {
    const gate = oneShot(model, prompt, Date.now() + 5000, async () =>
      new Response(created + event(extra) + tail))
    await assert.rejects(gate.fetch(request()), { message: code })
    assert.equal(gate.state.requests, 1)
    assert.equal(gate.state.completed, false)
    assert.equal(gate.state.answer, null)
  }
  const terminal = stream.replace('"status":"completed"', '"status":"completed","output":[{"type":"function_call"}]')
  assert.throws(() => validateStream(terminal, model), { message: "unsupported-completed-output" })
})


test("incremental SSE validates split UTF-8 and CRLF frames before replay", async () => {
  const source = stream.replace('"delta":"answer"', '"delta":"雪🌋"').replaceAll("\n", "\r\n")
  const encoded = new TextEncoder().encode(source)
  let offset = 0
  const gate = oneShot(model, prompt, Date.now() + 5000, async () =>
    new Response(new ReadableStream({
      pull(controller) {
        if (offset === encoded.length) controller.close()
        else controller.enqueue(encoded.slice(offset, ++offset))
      },
    })))
  assert.equal(await (await gate.fetch(request())).text(), source)
  assert.equal(gate.state.answer, "雪🌋")
  assert.equal(gate.state.metrics.completionSeen, true)
  assert.equal(gate.state.metrics.lastEvent, "response.completed")
  assert.equal(gate.state.metrics.validation, "complete")
  assert.equal(gate.state.metrics.replay, "complete")
  assert.equal(gate.state.metrics.replayedBytes, encoded.byteLength)
  assert.ok(gate.state.metrics.stageMs["stream-utf8"] >= 0)
})

test("oversized answer cancels a still-open stream before completion", async () => {
  const encoder = new TextEncoder()
  let sent = false, cancelled = false
  const gate = oneShot(model, prompt, Date.now() + 5000, async () =>
    new Response(new ReadableStream({
      pull(controller) {
        if (sent) return
        sent = true
        controller.enqueue(encoder.encode(created + delta("x".repeat(answerBudget + 1))))
      },
      cancel() { cancelled = true },
    })))
  await assert.rejects(gate.fetch(request()), { message: "answer-too-large" })
  assert.equal(cancelled, true)
  assert.equal(gate.state.completed, false)
  assert.equal(gate.state.requests, 1)
})

test("incremental SSE still rejects events after completion and malformed final UTF-8", async () => {
  const encoder = new TextEncoder()
  for (const [body, code] of [
    [encoder.encode(stream + event({ type: "response.output_text.delta", delta: "late" })), "event-after-completion"],
    [new Uint8Array([...encoder.encode(stream), 0xc3]), "invalid-stream-encoding"],
    [encoder.encode(stream.slice(0, -1)), "unterminated-event"],
  ]) {
    const gate = oneShot(model, prompt, Date.now() + 5000, async () => new Response(body))
    await assert.rejects(gate.fetch(request()), { message: code })
    assert.equal(gate.state.streamCheck, code)
    assert.equal(gate.state.completed, false)
    assert.equal(gate.state.answer, null)
    assert.equal(gate.state.requests, 1)
  }
})

test("closed admission cannot dispatch after a zero-dispatch diagnostic", async () => {
  const gate = oneShot(model, prompt, Date.now() + 5000, async () => assert.fail("late dispatch"))
  gate.close()
  await assert.rejects(gate.fetch(request()))
  assert.equal(gate.state.requests, 0)
})

async function spoolFor(t) {
  const directory = await mkdtemp(join(tmpdir(), "cli-open-text-test-"))
  t.after(() => rm(directory, { recursive: true, force: true }))
  return directory
}

function* measuredFrames(total) {
  // Reasoning metadata can be much larger than the final answer. Use bounded
  // frames and stream the fixture so the test itself avoids a full-size buffer.
  const reasoning = text => event({ type: "response.reasoning_summary_text.delta", delta: text })
  const prefix = created + delta("answer")
  const frameBytes = 16 * KiB
  const metadataBytes = total - prefix.length - completed.length
  const emptySize = reasoning("").length
  const frame = reasoning("r".repeat(frameBytes - emptySize))
  const fullFrames = Math.floor((metadataBytes - emptySize) / frameBytes)
  yield prefix
  for (let index = 0; index < fullFrames; index++) yield frame
  yield reasoning("r".repeat(metadataBytes - fullFrames * frameBytes - emptySize))
  yield completed
}

test("validated SSE replays byte-identically at 256 KiB, 1 MiB, 4 MiB and 16 MiB", async t => {
  for (const size of [256 * KiB, MiB, 4 * MiB, 16 * MiB]) {
    await t.test(`${size} bytes`, async t => {
      const spoolDirectory = await spoolFor(t)
      const fixture = measuredFrames(size)
      const expected = createHash("sha256")
      const encoder = new TextEncoder()
      let sent = 0
      const gate = oneShot(model, prompt, Date.now() + 15000, async () => new Response(new ReadableStream({
        pull(controller) {
          const next = fixture.next()
          if (next.done) return controller.close()
          const chunk = encoder.encode(next.value)
          expected.update(chunk)
          sent += chunk.length
          controller.enqueue(chunk)
        },
      })), { spoolDirectory })
      const response = await gate.fetch(request())
      assert.equal(gate.state.completed, true)
      assert.equal(gate.state.answer, "answer")
      assert.deepEqual(gate.state.usage, { input: 10, output: 2 })
      const actual = createHash("sha256")
      let received = 0
      for await (const chunk of response.body) {
        actual.update(chunk)
        received += chunk.length
      }
      assert.equal(sent, size)
      assert.equal(received, size)
      assert.equal(actual.digest("hex"), expected.digest("hex"))
      assert.equal(gate.state.metrics.receivedBytes, size)
      assert.equal(gate.state.metrics.textBytes, 6)
      assert.ok(gate.state.metrics.events > 3)
      assert.ok(gate.state.metrics.elapsedMs >= 0)
      assert.ok(gate.state.metrics.rssBytes > 0)
      assert.ok(gate.state.metrics.peakRssBytes >= gate.state.metrics.rssBytes)
      t.diagnostic(JSON.stringify(gate.state.metrics))
      assert.deepEqual(await readdir(spoolDirectory), [])
    })
  }
})

test("256 KiB of UTF-8 answer survives many small deltas and replay", async t => {
  const spoolDirectory = await spoolFor(t)
  const block = "🌋".repeat(512)
  const count = answerBudget / Buffer.byteLength(block)
  const source = created + delta(block).repeat(count) + completed
  const gate = oneShot(model, prompt, Date.now() + 5000, async () => new Response(source), { spoolDirectory })
  const response = await gate.fetch(request())
  assert.equal(await response.text(), source)
  assert.equal(gate.state.answer, block.repeat(count))
  assert.equal(gate.state.metrics.textBytes, answerBudget)
  assert.equal(gate.state.metrics.events, count + 2)
  assert.deepEqual(await readdir(spoolDirectory), [])
})

test("an escaped surrogate pair split between text events counts as four bytes", async () => {
  const source = created + delta("\ud83c") + delta("\udf0b") + completed
  const gate = oneShot(model, prompt, Date.now() + 5000, async () => new Response(source), { answerBytes: 4 })
  assert.equal(await (await gate.fetch(request())).text(), source)
  assert.equal(gate.state.answer, "🌋")
  assert.equal(gate.state.metrics.textBytes, 4)
})

test("custom stream bound cancels upstream and discards an otherwise valid prefix", async t => {
  const spoolDirectory = await spoolFor(t)
  const limit = 128 * KiB
  const fixture = measuredFrames(limit + 1)
  const encoder = new TextEncoder()
  let cancelled = false
  const gate = oneShot(model, prompt, Date.now() + 5000, async () => new Response(new ReadableStream({
    pull(controller) {
      const next = fixture.next()
      if (!next.done) controller.enqueue(encoder.encode(next.value))
    },
    cancel() { cancelled = true },
  })), { streamBytes: limit, spoolDirectory })
  await assert.rejects(gate.fetch(request()))
  assert.equal(gate.state.metrics.receivedBytes, limit + 1)
  assert.equal(gate.state.streamCheck, "response-too-large")
  assert.equal(gate.state.completed, false)
  assert.equal(gate.state.answer, null)
  assert.equal(cancelled, true)
  assert.deepEqual(await readdir(spoolDirectory), [])
})

test("abandoned replay releases its spool when the response body is cancelled", async t => {
  const spoolDirectory = await spoolFor(t)
  const size = 4 * MiB
  const encoder = new TextEncoder()
  const fixture = measuredFrames(size)
  const gate = oneShot(model, prompt, Date.now() + 5000, async () => new Response(new ReadableStream({
    pull(controller) {
      const next = fixture.next()
      if (next.done) return controller.close()
      controller.enqueue(encoder.encode(next.value))
    },
  })), { spoolDirectory })
  const response = await gate.fetch(request())
  assert.equal(gate.state.completed, true)
  async function openSpools() {
    const entries = await readdir("/proc/self/fd")
    const targets = await Promise.all(entries.map(entry => readlink("/proc/self/fd/" + entry).catch(error => {
      if (error.code !== "ENOENT") throw error
      return ""
    })))
    return targets.filter(target => target.startsWith(spoolDirectory + "/"))
  }
  if (process.platform === "linux") assert.equal((await openSpools()).length, 1)
  await response.body.cancel()
  assert.equal(gate.state.phase, "stream-replay")
  assert.equal(gate.state.streamCheck, "sdk-replay-cancelled")
  assert.equal(gate.state.metrics.replay, "failed")
  if (process.platform === "linux") {
    for (let attempt = 0; attempt < 10 && (await openSpools()).length; attempt++) await wait(10)
    assert.deepEqual(await openSpools(), [])
  }
  assert.deepEqual(await readdir(spoolDirectory), [])
})

test("event length and count limits reject separately from overall stream size", async t => {
  const spoolDirectory = await spoolFor(t)
  const oversizedFrame = created + delta("x".repeat(KiB)) + completed
  for (const [source, budget, reason] of [
    [oversizedFrame, { eventBytes: 512 }, "event-too-large"],
    [stream, { maxEvents: 2 }, "too-many-events"],
  ]) {
    const gate = oneShot(model, prompt, Date.now() + 5000, async () => new Response(source),
      { ...budget, spoolDirectory })
    await assert.rejects(gate.fetch(request()), { message: reason })
    assert.equal(gate.state.completed, false)
    assert.equal(gate.state.answer, null)
    assert.equal(gate.state.requests, 1)
    assert.equal(gate.state.streamCheck, reason)
    assert.deepEqual(await readdir(spoolDirectory), [])
  }
})

test("private spool open failure cancels the response without releasing a partial answer", async t => {
  const spoolDirectory = join(await spoolFor(t), "missing")
  let cancelled = false
  const gate = oneShot(model, prompt, Date.now() + 5000, async () => new Response(new ReadableStream({
    cancel() { cancelled = true },
  })), { spoolDirectory })
  await assert.rejects(gate.fetch(request()), { message: "spool-open-failed" })
  assert.equal(cancelled, true)
  assert.equal(gate.state.streamCheck, "spool-open-failed")
  assert.equal(gate.state.completed, false)
  assert.equal(gate.state.answer, null)
})

test("verified incomplete max_output_tokens has a distinct terminal diagnostic", () => {
  const incomplete = event({type:"response.incomplete", response:{id:"r1", model, status:"incomplete",
    incomplete_details:{reason:"max_output_tokens"}}})
  assert.throws(() => validateStream(created + delta("partial") + incomplete, model), /output-length/)
  assert.throws(() => validateStream(created + incomplete.replace('"r1"', '"wrong"'), model), /response-incomplete/)
})

test("provider interruption after 560 events preserves the primary read failure", async () => {
  const encoder = new TextEncoder()
  const created = stream.slice(0, stream.indexOf("\n\n") + 2)
  const delta = 'data: {"type":"response.output_text.delta","delta":"á"}\n\n'
  let sent = false
  const source = new ReadableStream({
    pull(controller) {
      if (sent) throw new Error("synthetic private network details")
      sent = true
      controller.enqueue(encoder.encode(created + delta.repeat(559)))
    },
  }, { highWaterMark: 0 })
  const gate = oneShot(model, prompt, Date.now() + 5000, async () => new Response(source))
  await assert.rejects(gate.fetch(request()))
  assert.equal(gate.state.requests, 1)
  assert.equal(gate.state.status, 200)
  assert.equal(gate.state.phase, "stream-reading")
  assert.equal(gate.state.streamCheck, "stream-read-failed")
  assert.equal(gate.state.metrics.events, 560)
  assert.equal(gate.state.metrics.lastEvent, "response.output_text.delta")
  assert.equal(gate.state.metrics.completionSeen, false)
  assert.equal(gate.state.metrics.validation, "failed")
  assert.equal(gate.state.answer, null)
})

test("separate transport failures retain bounded diagnostics", async t => {
  const cases = [
    ["provider-dispatch", "provider-dispatch-failed", async () => { throw new Error("offline") }],
    ["stream-finalization", "missing-completed", async () => new Response(stream.split("\n\n")[0] + "\n\n")],
    ["stream-utf8", "invalid-stream-encoding", async () => new Response(Uint8Array.of(255, 10, 10))],
    ["stream-sse", "invalid-event-json", async () => new Response("data: {\n\n")],
    ["stream-spool-write", "spool-write-failed", async () => new Response(stream),
      { spoolWrite() { throw new Error("disk full") } }],
  ]
  for (const [phase, check, send, options] of cases) {
    await t.test(check, async () => {
      const gate = oneShot(model, prompt, Date.now() + 5000, send, options)
      await assert.rejects(gate.fetch(request()))
      assert.equal(gate.state.phase, phase)
      assert.equal(gate.state.streamCheck, check)
      assert.equal(gate.state.answer, null)
      assert.equal(gate.state.requests, 1)
    })
  }
})

test("spool read failure during SDK replay stays distinct from provider reading", async () => {
  const gate = oneShot(model, prompt, Date.now() + 5000, async () => new Response(stream),
    { spoolRead() { throw new Error("synthetic IO failure") } })
  const response = await gate.fetch(request())
  await assert.rejects(response.text())
  assert.equal(gate.state.phase, "stream-spool-read")
  assert.equal(gate.state.streamCheck, "spool-read-failed")
  assert.equal(gate.state.metrics.validation, "complete")
  assert.equal(gate.state.metrics.completionSeen, true)
  assert.equal(gate.state.metrics.replay, "failed")
})

test("deadline interrupts a stalled provider stream with a distinct code", async () => {
  const keepAlive = setInterval(() => {}, 50)
  try {
    const gate = oneShot(model, prompt, Date.now() + 150,
      async () => new Response(new ReadableStream({ pull() {} })))
    await assert.rejects(gate.fetch(request()))
    assert.equal(gate.state.phase, "stream-reading")
    assert.equal(gate.state.streamCheck, "stream-deadline")
    assert.equal(gate.state.requests, 1)
  } finally {
    clearInterval(keepAlive)
  }
})
