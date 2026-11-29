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
