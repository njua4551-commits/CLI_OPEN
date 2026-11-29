import { test } from "node:test"
import assert from "node:assert/strict"
import { ENDPOINT, normalizeBody, oneShot, validateStream } from "../implementacion/supervisor/chatgpt_text_transport.mjs"
const model = "fixture"
const prompt = "selected source"
const body = { model, input: [{ type: "message", role: "user", content: [{ type: "input_text", text: prompt }] }],
  store: false, stream: true, max_output_tokens: 512 }
const request = (payload = body, url = ENDPOINT) => new Request(url, { method: "POST",
  headers: { authorization: "Bearer synthetic-not-a-credential" }, body: JSON.stringify(payload) })
const event = value => "data: " + JSON.stringify(value) + "\n\n"
const stream = event({ type: "response.created", response: { id: "r1", model } }) +
  event({ type: "response.output_text.delta", delta: "answer" }) +
  event({ type: "response.completed", response: { id: "r1", model, status: "completed",
    usage: { input_tokens: 10, output_tokens: 2 } } })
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
    stream.replace('"delta":"answer"', '"delta":"' + "x".repeat(8193) + '"')]) {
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
  const gate = oneShot(model, prompt, Date.now() + 5000, async () => assert.fail("unexpected dispatch"))
  await assert.rejects(gate.fetch(request({ ...body, padding: "x".repeat(32768) })))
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
  await gate.fetch(request())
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
  assert.equal(bad.state.phase, "stream-validation")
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
})

test("oversized answer cancels a still-open stream before completion", async () => {
  const encoder = new TextEncoder()
  let sent = false, cancelled = false
  const gate = oneShot(model, prompt, Date.now() + 5000, async () =>
    new Response(new ReadableStream({
      pull(controller) {
        if (sent) return
        sent = true
        controller.enqueue(encoder.encode(event({ type: "response.created", response: { id: "r1", model } })
          + event({ type: "response.output_text.delta", delta: "x".repeat(8193) })))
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
