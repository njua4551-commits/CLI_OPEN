import assert from "node:assert/strict"
import { test } from "node:test"
import { inspectRequest, planBody, verifyToolStream, localToolGuard, scopeNativeTools } from "../implementacion/supervisor/responses_tool_guard.mjs"

const allowed = new Set(["read", "glob", "grep"])
const read = { type: "function", name: "read", parameters: { type: "object" } }
const message = { type: "message", role: "user", content: "Read the selected file." }
const base = { model: "fixture", store: false, stream: true, input: [message], tools: [read], max_output_tokens: 512 }
const call = { type: "function_call", id: "fc_read", call_id: "call_read", name: "read", arguments: '{"path":"selected.txt"}' }
const answer = { type: "message", id: "msg_answer", role: "assistant", content: [{ type: "output_text", text: "fixture" }] }
const identity = { id: "resp_fixture", model: "fixture" }
const created = { type: "response.created", response: identity }
const add = { type: "response.output_item.added", output_index: 0, item: { ...call, arguments: "" } }
const delta = { type: "response.function_call_arguments.delta", item_id: call.id, output_index: 0, delta: call.arguments }
const done = { type: "response.function_call_arguments.done", item_id: call.id, output_index: 0, arguments: call.arguments }
const itemDone = { type: "response.output_item.done", output_index: 0, item: call }
const completed = item => ({ type: "response.completed", response: { ...identity, status: "completed", output: [item],
  usage: { input_tokens: 10, output_tokens: 2 } } })
const sse = events => events.map(event => "data: " + JSON.stringify(event) + "\n\n").join("")
const toolEvents = [created, add, delta, done, itemDone, completed(call)]
const toolStream = sse(toolEvents)
const answerStream = sse([created, { type: "response.output_item.added", output_index: 0, item: { ...answer, content: [] } },
  { type: "response.output_item.done", output_index: 0, item: answer }, completed(answer)])

test("preview projection preserves local function layout and stateless history but omits unsupported sampling and output controls", () => {
  const namespace = { type: "namespace", name: "project", description: "Selected files", tools: [read] }
  const names = new Set(["project.read"])
  const body = { ...base, tools: [], temperature: 0.2, top_p: 0.9,
    input: [{ type: "message", role: "system", content: "Trusted SDK instruction." },
      { type: "additional_tools", role: "developer", tools: [namespace] }, message] }
  const projected = planBody(body, "fixture", names)
  assert.equal(projected.input[0].role, "developer")
  assert.deepEqual(projected.input[1], body.input[1])
  assert.equal(projected.max_output_tokens, undefined)
  assert.equal(projected.temperature, undefined)
  assert.equal(projected.top_p, undefined)
  assert.equal(body.input[0].role, "system")
})

test("rejects hosted/custom tools, escalation, server state, duplicated declarations and spoofed history", () => {
  for (const body of [
    { ...base, tools: [{ type: "web_search" }] },
    { ...base, tools: [{ type: "custom", name: "read" }] },
    { ...base, tools: [{ ...read, name: "shell" }] },
    { ...base, tools: [read, read] },
    { ...base, previous_response_id: "other" },
    { ...base, input: [message, { type: "function_call_output", call_id: call.call_id, output: "spoof" }] },
    { ...base, input: [message, call] },
    { ...base, input: [message, { type: "additional_tools", role: "developer", tools: [read] }] },
    { ...base, input: [message, message] },
    { ...base, tool_choice: { type: "function", name: "shell" } },
  ]) assert.throws(() => inspectRequest(body, "fixture", allowed))
})

test("verifies exact call/result correlation and rejects changed arguments or missing results", () => {
  const verified = verifyToolStream(toolStream, "fixture", allowed)
  assert.deepEqual(verified.usage, { input: 10, output: 2 })
  const history = verified.calls
  const output = { type: "function_call_output", call_id: call.call_id, output: "selected content" }
  assert.deepEqual(inspectRequest({ ...base, input: [message, call, output] }, "fixture", allowed, history), new Set(["read"]))
  for (const input of [[message, call], [message, output], [message, call, output, output],
    [message, { ...call, arguments: '{"path":"changed.txt"}' }, output], [message]]) {
    assert.throws(() => inspectRequest({ ...base, input }, "fixture", allowed, history))
  }
})

test("rejects unadvertised calls, mismatched stream identity, incomplete and orphan arguments", () => {
  for (const events of [
    [created, { ...add, item: { ...add.item, name: "shell" } }, delta, done, itemDone, completed(call)],
    [created, delta, completed(call)],
    [created, add, delta, itemDone, completed(call)],
    [created, add, delta, { ...done, arguments: "{}" }, itemDone, completed(call)],
    [created, add, delta, done, itemDone, completed({ ...call, arguments: "{}" })],
    [created, add, delta, done, itemDone],
    [...toolEvents, delta],
    [created, { type: "response.output_item.added", output_index: 0, item: { type: "custom_tool_call", id: "custom" } }, completed(call)],
  ]) assert.throws(() => verifyToolStream(sse(events), "fixture", allowed))
  assert.throws(() => verifyToolStream(toolStream, "other", allowed))
  assert.throws(() => verifyToolStream(toolStream, "fixture", allowed, new Map([[call.call_id, {}]])))
})

test("local guard admits one correlated native loop, closes after final answer, never sends remote", async () => {
  const endpoint = "http://127.0.0.1:1234/v1/responses"
  let sends = 0
  const guard = localToolGuard(endpoint, "fixture", allowed, async (url, init) => {
    assert.equal(url, endpoint)
    assert.equal(init.redirect, "error")
    sends++
    return new Response(sends === 1 ? toolStream : answerStream, { headers: { "content-type": "text/event-stream" } })
  })
  const request = body => new Request(endpoint, { method: "POST", body: JSON.stringify(body) })
  assert.equal(await (await guard(request(base))).text(), toolStream)
  const result = { type: "function_call_output", call_id: call.call_id, output: "content" }
  assert.equal(await (await guard(request({ ...base, input: [message, call, result] }))).text(), answerStream)
  await assert.rejects(guard(request(base)))
  assert.equal(sends, 2)
  assert.throws(() => localToolGuard("https://api.openai.com/v1/responses", "fixture", allowed))
})

test("malformed provider stream closes admission and never retries", async () => {
  const endpoint = "http://127.0.0.1:1234/v1/responses"
  let sends = 0
  const guard = localToolGuard(endpoint, "fixture", allowed, async () => {
    sends++
    return new Response(sse([created, add]), { headers: { "content-type": "text/event-stream" } })
  })
  const request = () => new Request(endpoint, { method: "POST", body: JSON.stringify(base) })
  await assert.rejects(guard(request()))
  await assert.rejects(guard(request()))
  assert.equal(sends, 1)
})


test("native omitted store defaults to false; explicit storage is never allowed", async () => {
  const { store, ...native } = base
  assert.deepEqual(inspectRequest(native, "fixture", allowed), new Set(["read"]))
  assert.equal(planBody(native, "fixture", allowed).store, false)
  for (const store of [true, null, "false"]) assert.throws(() => inspectRequest({ ...base, store }, "fixture", allowed))
  const endpoint = "http://127.0.0.1:1234/v1/responses"
  let sends = 0
  const guard = localToolGuard(endpoint, "fixture", allowed, async (_url, init) => {
    sends++
    assert.equal(JSON.parse(init.body).store, false)
    return new Response(answerStream, { headers: { "content-type": "text/event-stream" } })
  })
  await guard(new Request(endpoint, { method: "POST", body: JSON.stringify(native) }))
  assert.equal(sends, 1)
})

test("contract failure reports a fixed stage and check without tool data and closes before dispatch", async () => {
  const endpoint = "http://127.0.0.1:1234/v1/responses"
  const reports = []
  let sends = 0
  const guard = localToolGuard(endpoint, "fixture", allowed, async () => { sends++; throw Error("unexpected") },
    (stage, check) => reports.push([stage, check]))
  const body = { ...base, store: true, input: [{ ...message, content: "private fixture marker" }] }
  await assert.rejects(guard(new Request(endpoint, { method: "POST", body: JSON.stringify(body) })))
  assert.deepEqual(reports, [["request-validation", "request-store"]])
  await assert.rejects(guard(new Request(endpoint, { method: "POST", body: JSON.stringify(base) })))
  assert.equal(sends, 0)
})

test("cancelled response never commits calls for native execution", async () => {
  const endpoint = "http://127.0.0.1:1234/v1/responses"
  const controller = new AbortController()
  let admitted = 0, completed = 0
  const guard = localToolGuard(endpoint, "fixture", allowed, async () => {
    controller.abort()
    return new Response(toolStream, { headers: { "content-type": "text/event-stream" } })
  }, () => {}, {
    begin() { admitted++; return 1 },
    finish() { completed++ },
  })
  await assert.rejects(guard(new Request(endpoint, { method: "POST",
    body: JSON.stringify(base), signal: controller.signal })))
  assert.equal(admitted, 1)
  assert.equal(completed, 0)
})


test("SDK catalog is projected onto the read-only profile before dispatch", async () => {
  const extra = { ...read, name: "sdk_extra", description: "unselected native function" }
  const ns = { type: "namespace", name: "other", description: "unselected namespace", tools: [read] }
  const native = { ...base, tools: [read, extra, ns] }
  assert.throws(() => inspectRequest(native, "fixture", allowed))
  assert.deepEqual(scopeNativeTools(native, allowed), base)
  assert.deepEqual(native.tools, [read, extra, ns])
  const endpoint = "http://127.0.0.1:1234/v1/responses"
  let sends = 0
  const guard = localToolGuard(endpoint, "fixture", allowed, async (_url, init) => {
    sends++
    assert.deepEqual(JSON.parse(init.body), base)
    return new Response(answerStream, { headers: { "content-type": "text/event-stream" } })
  })
  await guard(new Request(endpoint, { method: "POST", body: JSON.stringify(native) }))
  assert.equal(sends, 1)
})

test("catalog projection preserves scope for in-place updates and rejects malformed unselected declarations", () => {
  const extra = { ...read, name: "sdk_extra" }
  const update = { type: "additional_tools", role: "developer", tools: [extra, { ...read, name: "glob" }] }
  const scoped = scopeNativeTools({ ...base, input: [message, update] }, allowed)
  assert.deepEqual(scoped.input[1].tools, [{ ...read, name: "glob" }])
  assert.deepEqual(inspectRequest(scoped, "fixture", allowed), new Set(["read", "glob"]))
  for (const tools of [[read, { type: "web_search" }], [read, { ...extra, strict: "false" }],
    [read, extra, extra], [read, { ...extra, parameters: null }], null]) {
    assert.throws(() => scopeNativeTools({ ...base, tools }, allowed))
  }
  const choice = { type: "function", name: extra.name }
  assert.throws(() => inspectRequest(scopeNativeTools({ ...base, tools: [read, extra], tool_choice: choice }, allowed), "fixture", allowed))
  assert.throws(() => scopeNativeTools({ ...base, tools: [extra], tool_choice: "required" }, allowed))
})

test("a function removed from the SDK catalog cannot be executed via provider output", async () => {
  const endpoint = "http://127.0.0.1:1234/v1/responses"
  const extra = { ...read, name: "sdk_extra" }
  const unexpected = { ...call, name: extra.name }
  const stream = sse([created, { ...add, item: { ...unexpected, arguments: "" } },
    delta, done, { ...itemDone, item: unexpected }, completed(unexpected)])
  let sends = 0
  const guard = localToolGuard(endpoint, "fixture", allowed, async (_url, init) => {
    sends++
    assert.deepEqual(JSON.parse(init.body).tools, [read])
    return new Response(stream, { headers: { "content-type": "text/event-stream" } })
  })
  const request = () => new Request(endpoint, { method: "POST", body: JSON.stringify({ ...base, tools: [read, extra] }) })
  await assert.rejects(guard(request()))
  await assert.rejects(guard(request()))
  assert.equal(sends, 1)
})


test("journal admission precedes dispatch and completed calls are persisted before the SDK sees SSE", async () => {
  const endpoint = "http://127.0.0.1:1234/v1/responses"
  const order = []
  const guard = localToolGuard(endpoint, "fixture", allowed, async () => {
    order.push("send")
    return new Response(toolStream, { headers: { "content-type": "text/event-stream" } })
  }, () => {}, {
    begin(body) { assert.equal(body.store, false); order.push("reserve"); return 1 },
    finish(id, verified) {
      assert.equal(id, 1)
      assert.equal(verified.calls.size, 1)
      order.push("commit")
      throw Error("simulated durable write failure")
    },
  })
  const request = () => new Request(endpoint, { method: "POST", body: JSON.stringify(base) })
  await assert.rejects(guard(request()))
  assert.deepEqual(order, ["reserve", "send", "commit"])
  await assert.rejects(guard(request()))
  assert.deepEqual(order, ["reserve", "send", "commit"])
})

test("failed durable admission prevents any provider dispatch", async () => {
  const endpoint = "http://127.0.0.1:1234/v1/responses"
  let sends = 0
  const guard = localToolGuard(endpoint, "fixture", allowed, async () => { sends++; throw Error("unexpected") },
    () => {}, { begin() { throw Error("state unavailable") }, finish() { throw Error("unexpected") } })
  await assert.rejects(guard(new Request(endpoint, { method: "POST", body: JSON.stringify(base) })))
  assert.equal(sends, 0)
})

test("guard spools thousands of fragmented Unicode events and applies independent boundaries", async () => {
  const endpoint = "http://127.0.0.1:1234/v1/responses"
  const chunk = 'á😀\\"\n'
  const text = chunk.repeat(4000)
  const large = { ...answer, content: [{ type: "output_text", text }] }
  const events = [created, { type: "response.output_item.added", output_index: 0, item: { ...large, content: [] } },
    ...Array.from({ length: 4000 }, () => ({ type: "response.output_text.delta", delta: chunk })),
    { type: "response.output_item.done", output_index: 0, item: large }, completed(large)]
  const wire = Buffer.from(sse(events).replaceAll("\n", "\r\n"))
  assert(wire.byteLength > 256 * 1024)
  function response() {
    let offset = 0
    return new Response(new ReadableStream({ pull(controller) {
      if (offset === wire.length) return controller.close()
      const part = wire.subarray(offset, offset + 997)
      offset += part.length
      controller.enqueue(part)
    } }), { headers: { "content-type": "text/event-stream" } })
  }
  const makeRequest = body => new Request(endpoint, { method: "POST", body: JSON.stringify(body) })
  const budget = { stream_bytes: wire.length, answer_bytes: Buffer.byteLength(text),
    max_events: events.length, generation_tokens: 512 }
  let commits = 0
  const reports = []
  const journal = { begin() { return 1 }, finish() { commits++ } }
  for (const field of [null, "stream_bytes", "answer_bytes", "max_events"]) {
    const limit = field ? { ...budget, [field]: budget[field] - 1 } : budget
    const guard = localToolGuard(endpoint, "fixture", allowed, async () => response(),
      (stage, check) => reports.push([stage, check]), journal, limit)
    if (field) {
      await assert.rejects(guard(makeRequest(base)))
      assert.equal(reports.at(-1)[1], field)
    } else {
      assert.deepEqual(Buffer.from(await (await guard(makeRequest(base))).arrayBuffer()), wire)
    }
  }
  assert.equal(commits, 1)
  const admission = localToolGuard(endpoint, "fixture", allowed, async () => assert.fail("generation exceeded"),
    (_, check) => reports.push(check), journal, budget)
  await assert.rejects(admission(makeRequest({ ...base, max_output_tokens: 513 })))
  assert.equal(reports.at(-1), "generation_tokens")
})

test("gateway output-length error closes the native guard without accepting partial tools", async () => {
  const endpoint = "http://127.0.0.1:1234/v1/responses"
  const checks = []
  let sends = 0
  const guard = localToolGuard(endpoint, "fixture", allowed, async () => {
    sends++
    return new Response(sse([created, {type:"error", code:"output_length", message:"Responses output token limit"}]),
      {headers: {"content-type":"text/event-stream"}})
  }, (stage, check) => checks.push(check))
  const request = () => new Request(endpoint, {method:"POST", body:JSON.stringify(base)})
  await assert.rejects(guard(request()))
  await assert.rejects(guard(request()))
  assert.equal(sends, 1)
  assert(checks.includes("output_length"))
})

test("final Responses identity and reported projection match the guarded wire body", async () => {
  const endpoint = "http://127.0.0.1:1234/v1/responses"
  const marker = "[CLI_OPEN supervisor context]"
  const end = "[end CLI_OPEN supervisor context]"
  const profileIdentity = marker + "\nAgent ID: CLI_OPEN\nTools exposed by the supervisor: read, shell."
  const stale = profileIdentity + "\nExposed tool count: 2.\n" + end
  const original = {...base, tool_choice: "none",
    tools: [read, {...read, name:"shell"}],
    input: [{type:"message", role:"developer", content:"Trusted native instructions.\n"+stale},
      {...message, content:stale}]}
  let projection, reserved, sends = 0
  const guard = localToolGuard(endpoint, "fixture", allowed, async (_url, init) => {
    sends++
    const wire = JSON.parse(init.body)
    assert.deepEqual(wire, projection)
    assert.deepEqual(wire, reserved)
    assert.deepEqual(wire.tools, [read])
    assert.equal(wire.input[0].content.split(marker).length - 1, 1)
    assert.match(wire.input[0].content, /Tools exposed by the supervisor: read\./)
    assert.match(wire.input[0].content, /Callable tools in this request: none\./)
    assert.doesNotMatch(wire.input[0].content, /shell/)
    assert.equal(wire.input[1].content, stale)
    return new Response(answerStream, {headers:{"content-type":"text/event-stream"}})
  }, () => {}, {
    begin(body) { reserved = body; return 1 },
    finish() {},
  }, {}, {
    identity: profileIdentity,
    onProjection(body) { projection = body },
  })
  const result = await guard(new Request(endpoint, {method:"POST", body:JSON.stringify(original)}))
  assert.equal(await result.text(), answerStream)
  assert.equal(sends, 1)
})

test("strict wire selector preserves authorized namespace and in-place definitions", async () => {
  const endpoint = "http://127.0.0.1:1234/v1/responses"
  const ns = {type:"namespace",name:"project",description:"Fixture",tools:[read,{...read,name:"hidden"}]}
  const update = {type:"additional_tools",role:"developer",tools:[{...read,name:"glob"},{...read,name:"hidden"}]}
  const profileIdentity = "[CLI_OPEN supervisor context]\nAgent ID: CLI_OPEN\nTools exposed by the supervisor: none."
  const stale = profileIdentity.replace("none.","glob, project.read.") + "\nExposed tool count: 2.\n[end CLI_OPEN supervisor context]"
  const original = {...base,tools:[ns],input:[{type:"message",role:"developer",content:"Base\n"+stale},message,update],tool_choice:"none"}
  let sends = 0
  const guard = localToolGuard(endpoint,"fixture",["project.read","glob"],async (_url,init)=>{
    sends++
    const wire = JSON.parse(init.body)
    assert.deepEqual(wire.tools,[{...ns,tools:[read]}])
    assert.deepEqual(wire.input[2],{...update,tools:[{...read,name:"glob"}]})
    assert.equal(wire.input[0].content.split("[CLI_OPEN supervisor context]").length-1,1)
    assert.match(wire.input[0].content,/glob, project\.read/)
    assert.match(wire.input[0].content,/Callable tools in this request: none/)
    return new Response(answerStream,{headers:{"content-type":"text/event-stream"}})
  },()=>{},undefined,{}, {identity:profileIdentity})
  const result = await guard(new Request(endpoint,{method:"POST",body:JSON.stringify(original)}))
  assert.equal(await result.text(),answerStream)
  assert.equal(sends,1)
})
