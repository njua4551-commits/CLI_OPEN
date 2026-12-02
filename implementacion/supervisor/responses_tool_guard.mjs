// Protocol qualification for the fresh native read-only SDK profile.
// No token extraction, provider registration, network destination selection,
// tool execution, or OAuth admission is implemented here. The existing owner
// and ledger retain permission, isolation, dispatch and budget authority.
import { frameReader, StreamRejection, textByteCounter } from "./sse_frames.mjs"
import { renderResponseIdentity, requestToolNames, scopeRead } from "./task_request_policy.mjs"

const defaults = { request_bytes: 128 * 1024, stream_bytes: 16 * 1024 * 1024, history_items: 128,
  generation_tokens: 512, event_bytes: 2 * 1024 * 1024, max_events: 131072, answer_bytes: 256 * 1024 }
const byteLength = value => Buffer.byteLength(value, "utf8")
const MAX_CALLS = 32
const MAX_ARGUMENTS = 8192
const SMALL_STREAM = 64 * 1024
export class ContractRejected extends Error {}
const fail = (check = "invalid-contract") => { throw new ContractRejected(check) }
const object = value => value !== null && typeof value === "object" && !Array.isArray(value)
const text = value => typeof value === "string"
const identity = value => typeof value === "string" && /^[A-Za-z0-9_.:-]{1,128}$/.test(value)
const allowedFields = (value, fields) => object(value) && Object.keys(value).every(key => fields.includes(key))
const keyOf = item => item.namespace ? item.namespace + "." + item.name : item.name

function argumentsFor(value) {
  if (!text(value) || byteLength(value) > MAX_ARGUMENTS) fail()
  let parsed
  try { parsed = JSON.parse(value) } catch { fail() }
  if (!object(parsed)) fail()
  return parsed
}

function equal(a, b) {
  if (a === b) return true
  if (Array.isArray(a) || Array.isArray(b))
    return Array.isArray(a) && Array.isArray(b) && a.length === b.length && a.every((x, i) => equal(x, b[i]))
  return object(a) && object(b) && Object.keys(a).length === Object.keys(b).length &&
    Object.keys(a).every(k => Object.hasOwn(b, k) && equal(a[k], b[k]))
}

function layout(tools, allowed, declared, inPlace, count, select = false) {
  if (!Array.isArray(tools) || tools.length > 64) fail("tool-layout-size")
  const batch = new Set(), namespaces = new Set(), scoped = []
  function leaf(tool, namespace) {
    if (!allowedFields(tool, ["type", "name", "description", "parameters", "strict"]) ||
        tool.type !== "function" || !identity(tool.name) ||
        (tool.description !== undefined && !text(tool.description)) ||
        (tool.parameters !== undefined && !object(tool.parameters)) ||
        (tool.strict !== undefined && typeof tool.strict !== "boolean")) fail("tool-layout-shape")
    const key = namespace ? namespace + "." + tool.name : tool.name
    if (batch.has(key) || ++count.value > 64) fail("tool-layout-duplicate-or-limit")
    // A native in-place declaration can redefine only an earlier in-place
    // declaration. It cannot silently replace a top-level definition.
    if (declared.has(key) && (!inPlace || declared.get(key) !== "in-place")) fail("tool-layout-redefinition")
    declared.set(key, inPlace ? "in-place" : "top")
    batch.add(key)
    if (!allowed.has(key)) {
      if (!select) fail("tool-layout-scope")
      return false
    }
    return true
  }
  for (const tool of tools) {
    if (tool?.type === "namespace") {
      if (!allowedFields(tool, ["type", "name", "description", "tools"]) ||
          !identity(tool.name) || namespaces.has(tool.name) || !text(tool.description) ||
          !Array.isArray(tool.tools) || !tool.tools.length || tool.tools.length > 64) fail("tool-layout-namespace")
      namespaces.add(tool.name)
      const children = tool.tools.filter(child => leaf(child, tool.name))
      if (children.length) scoped.push({ ...tool, tools: children })
    } else if (leaf(tool)) scoped.push(tool)
  }
  return scoped
}

// The trusted SDK can advertise extra native functions independently of the
// supervisor's read profile. Project its declarations onto the fixed host
// allowlist BEFORE sending anything. Malformed/hosted/custom definitions,
// duplicate identities and excessive catalogs still fail, even if unselected.
// The subsequent strict request and stream validators see only the projection.
export function scopeNativeTools(body, allowed) {
  if (!object(body) || !Array.isArray(body.input) || body.input.length < 1 || body.input.length > 128)
    fail("request-size")
  const declared = new Map(), count = { value: 0 }
  const tools = layout(body.tools === undefined ? [] : body.tools, allowed, declared, false, count, true)
  const input = []
  for (const item of body.input) {
    if (item?.type !== "additional_tools") {
      input.push(item)
      continue
    }
    if (!allowedFields(item, ["type", "role", "tools"]) || item.role !== "developer" || !item.tools?.length)
      fail("request-tool-update")
    const selected = layout(item.tools, allowed, declared, true, count, true)
    if (selected.length) input.push({ ...item, tools: selected })
  }
  // Required choice cannot be satisfied by a removed definition.
  if (body.tool_choice === "required" && !tools.length &&
      !input.some(item => item?.type === "additional_tools")) fail("request-tool-choice")
  return { ...body, ...(body.tools === undefined ? {} : { tools }), input }
}

function messageContent(value) {
  return text(value) || Array.isArray(value) && value.every(part =>
    allowedFields(part, ["type", "text", "annotations"]) &&
    ["input_text", "output_text"].includes(part.type) && text(part.text))
}

const requestFields = ["model", "input", "instructions", "tools", "tool_choice", "store", "stream",
  "max_output_tokens", "parallel_tool_calls", "temperature", "top_p", "text", "reasoning", "prompt_cache_key",
  "include", "service_tier"]

// Verify the SDK's exact stateless conversation, including the calls previously
// issued by verified responses and their corresponding native tool results.
// This is independent of the workspace's resource/path permission checks.
export function inspectRequest(body, model, allowed, history = new Map(), budget = defaults) {
  if (!allowedFields(body, requestFields)) fail("request-fields")
  if (body.model !== model || body.stream !== true) fail("request-model-or-stream")
  // The existing gateway explicitly defaults an omitted store field to false.
  // Accept that same native SDK shape, never an explicit true/null value.
  if (body.store !== undefined && body.store !== false) fail("request-store")
  if (!Array.isArray(body.input) || body.input.length < 1) fail("request-input")
  if (body.input.length > budget.history_items) fail("history_items")
  if (byteLength(JSON.stringify(body)) > budget.request_bytes) fail("request_bytes")
  const tokens = body.max_output_tokens === undefined ? budget.generation_tokens : body.max_output_tokens
  if (!Number.isSafeInteger(tokens) || tokens < 1 || tokens > budget.generation_tokens) fail("generation_tokens")
  const declared = new Map(), count = { value: 0 }
  layout(body.tools === undefined ? [] : body.tools, allowed, declared, false, count)
  const seenCalls = new Set(), seenResults = new Set()
  let users = 0
  for (const item of body.input) {
    if (!object(item)) fail()
    if (item.type === "additional_tools") {
      if (!allowedFields(item, ["type", "role", "tools"]) || item.role !== "developer" || !item.tools?.length) fail()
      layout(item.tools, allowed, declared, true, count)
    } else if (item.type === "message") {
      if (!allowedFields(item, ["type", "role", "content", "id", "status", "phase"]) ||
          !["system", "developer", "user", "assistant"].includes(item.role) ||
          !messageContent(item.content)) fail("request-message")
      if (item.role === "user") users++
    } else if (item.type === "function_call") {
      if (!allowedFields(item, ["type", "id", "call_id", "name", "namespace", "arguments", "status"]) ||
          !identity(item.call_id) || !identity(item.name) ||
          (item.namespace !== undefined && !identity(item.namespace)) ||
          seenCalls.has(item.call_id) || !history.has(item.call_id)) fail("request-call-identity")
      const prior = history.get(item.call_id)
      if (prior.name !== keyOf(item) || !equal(prior.args, argumentsFor(item.arguments))) fail("request-call-arguments")
      seenCalls.add(item.call_id)
    } else if (item.type === "function_call_output") {
      if (!allowedFields(item, ["type", "call_id", "output", "id", "status"]) ||
          !seenCalls.has(item.call_id) || seenResults.has(item.call_id) || !messageContent(item.output)) fail("request-call-result")
      seenResults.add(item.call_id)
    } else if (item.type === "reasoning") {
      if (!allowedFields(item, ["type", "id", "summary", "encrypted_content", "status"]) ||
          (item.encrypted_content !== undefined && item.encrypted_content !== null && !text(item.encrypted_content))) fail("request-reasoning")
    } else fail("request-item")
  }
  if (users !== 1) fail("request-user-count")
  if (seenCalls.size !== history.size || seenResults.size !== history.size) fail("request-history")
  const choice = body.tool_choice ?? "auto"
  if (!["auto", "none", "required"].includes(choice) &&
      (!allowedFields(choice, ["type", "name", "namespace"]) || choice.type !== "function" ||
       !declared.has(keyOf(choice)))) fail("request-tool-choice")
  return new Set(choice === "none" ? [] : typeof choice === "object" ? [keyOf(choice)] : declared.keys())
}

// Pure preview request projection. Not connected to a real account. Do not
// forward this to a provider until durable admission, auth and live model
// eligibility have been qualified. The preview does not accept max_output_tokens.
export function planBody(body, model, allowed, history = new Map()) {
  inspectRequest(body, model, allowed, history)
  const result = {
    model, input: body.input.map(item => item.type === "message" && item.role === "system"
      ? { ...item, role: "developer" } : item), store: false, stream: true,
  }
  for (const field of ["instructions", "tools", "tool_choice", "parallel_tool_calls", "text",
    "reasoning", "prompt_cache_key", "include", "service_tier"])
    if (body[field] !== undefined) result[field] = body[field]
  return result
}

// Verify the complete bounded stream before native SDK tool dispatch. Compare
// added/delta/done and final items; reject unadvertised, duplicate, orphan or
// mismatched calls. A failure never authorizes a new local request.
function toolStreamValidator(model, advertised, previous, budget, generationTokens, observation) {
  let id, responseModel, complete = false, sentinel = false, usage = null
  let events = 0, answerBytes = 0
  const countText = textByteCounter()
  const active = new Map(), finished = new Map(), calls = new Map()
  const passive = new Set(["response.in_progress", "response.content_part.added", "response.content_part.done",
    "response.output_text.delta", "response.output_text.done", "response.reasoning_summary_part.added",
    "response.reasoning_summary_part.done", "response.reasoning_summary_text.delta", "response.reasoning_summary_text.done"])
  function checkCall(item) {
    if (!identity(item.id) || !identity(item.call_id) || !identity(item.name) ||
        (item.namespace !== undefined && !identity(item.namespace)) ||
        !advertised.has(keyOf(item)) || previous.has(item.call_id)) fail()
  }
  function accept(frame) {
    const lines = frame.split(/\r?\n/)
    const payload = lines.filter(line => line.startsWith("data:")).map(line => line.slice(5).trimStart()).join("\n")
    if (!payload) return
    if (++events > budget.max_events) fail("max_events")
    if (observation) observation.events = events
    if (payload === "[DONE]") {
      if (!complete || sentinel) fail()
      sentinel = true
      return
    }
    if (complete) fail()
    let event
    try { event = JSON.parse(payload) } catch { fail("invalid-event-json") }
    if (!object(event)) fail("invalid-event-object")
    if (observation) {
      // Fixed event classes only: never record raw provider strings or data.
      observation.lastEvent = passive.has(event.type) || [
        "response.created", "response.completed", "response.failed", "response.incomplete", "error",
        "response.output_item.added", "response.output_item.done",
        "response.function_call_arguments.delta", "response.function_call_arguments.done",
      ].includes(event.type) ? event.type : "other"
      if (event.type === "response.completed") observation.completionSeen = true
    }
    const names = lines.filter(line => line.startsWith("event:")).map(line => line.slice(6).trim())
    if (names.length && (names.length !== 1 || names[0] !== event.type)) fail()
    if (event.type === "response.created") {
      if (id || !identity(event.response?.id)) fail("created-response-identity")
      responseModel=event.response.model
      if (typeof responseModel!=="string" ||
          (responseModel!==model && responseModel!==budget.responseSnapshot)) fail("created-model-mismatch")
      id = event.response.id
      return
    }
    if (!id || (event.response?.id !== undefined && event.response.id !== id)) fail()
    // The gateway emits this terminal diagnostic after matching the upstream identity.
    if (event.type === "error" && event.code === "output_length") fail("output_length")
    if (event.type === "response.output_item.added" || event.type === "response.output_item.done") {
      const item = event.item
      if (!object(item) || !["function_call", "message", "reasoning"].includes(item.type) ||
          !identity(item.id) || !Number.isSafeInteger(event.output_index) || event.output_index < 0 ||
          event.output_index >= MAX_CALLS) fail()
      const index = event.output_index
      if (event.type.endsWith(".added")) {
        if (active.has(index) || finished.has(index) || [...active.values()].some(v => v.item.id === item.id) ||
            [...finished.values()].some(v => v.id === item.id)) fail()
        if (item.type === "function_call") {
          checkCall(item)
          if (item.arguments !== "" || [...active.values()].some(v => v.item.call_id === item.call_id) ||
              calls.has(item.call_id)) fail()
        }
        active.set(index, { item, delta: "", argsDone: false })
      } else {
        const entry = active.get(index)
        if (!entry || entry.item.id !== item.id || entry.item.type !== item.type) fail()
        if (item.type === "function_call") {
          checkCall(item)
          if (item.call_id !== entry.item.call_id || keyOf(item) !== keyOf(entry.item) ||
              !entry.argsDone || item.arguments !== entry.delta || calls.has(item.call_id)) fail()
          calls.set(item.call_id, { name: keyOf(item), args: argumentsFor(item.arguments) })
          if (calls.size + previous.size > MAX_CALLS) fail()
        }
        if (item.type === "message") {
          if (!Array.isArray(item.content)) fail()
          for (const part of item.content) {
            if (part?.type !== "output_text") continue
            if (!text(part.text)) fail()
            answerBytes += byteLength(part.text)
            if (answerBytes > budget.answer_bytes) fail("answer_bytes")
          }
        }
        active.delete(index)
        finished.set(index, item)
      }
    } else if (event.type === "response.function_call_arguments.delta" ||
               event.type === "response.function_call_arguments.done") {
      const entry = active.get(event.output_index)
      if (!entry || entry.item.type !== "function_call" || entry.item.id !== event.item_id || entry.argsDone) fail()
      if (event.type.endsWith(".delta")) {
        if (typeof event.delta !== "string") fail()
        entry.delta += event.delta
        if (byteLength(entry.delta) > MAX_ARGUMENTS) fail()
      } else {
        if (event.arguments !== entry.delta) fail()
        argumentsFor(entry.delta)
        entry.argsDone = true
      }
    } else if (event.type === "response.completed") {
      const response = event.response
      if (response?.id !== id || response.model !== responseModel || response.status !== "completed" ||
          active.size || !Array.isArray(response.output) || response.output.length !== finished.size ||
          response.output.some((item, index) => !equal(item, finished.get(index)))) fail()
      if (response.usage !== undefined) {
        const { input_tokens: input, output_tokens: output } = response.usage
        if (![input, output].every(n => Number.isSafeInteger(n) && n >= 0)) fail()
        if (output > generationTokens) fail("generation_tokens")
        usage = { input, output }
      }
      complete = true
    } else if (event.type === "response.output_text.delta") {
      if (!text(event.delta)) fail()
      if (countText(event.delta) > budget.answer_bytes) fail("answer_bytes")
    } else if (!passive.has(event.type)) fail("unsupported-event")
  }
  return { accept, finish() {
    if (!complete || !finished.size) fail("stream-incomplete")
    return { calls, usage, output: [...finished.values()] }
  } }
}

export function verifyToolStream(raw, model, advertised, previous = new Map(), overrides = {}, observation) {
  const budget = { ...defaults, ...overrides }
  if (!text(raw) || byteLength(raw) > budget.stream_bytes) fail("stream_bytes")
  const reader = frameReader(toolStreamValidator(model, advertised, previous, budget, budget.generation_tokens, observation),
    budget.event_bytes)
  reader.push(Buffer.from(raw))
  return reader.finish()
}

async function boundedBody(body, limit, signal) {
  if (!body) fail()
  const reader = body.getReader(), decoder = new TextDecoder("utf-8", { fatal: true })
  let size = 0, raw = ""
  const cancel = () => { void reader.cancel().catch(() => {}) }
  signal?.addEventListener("abort", cancel, { once: true })
  try {
    for (;;) {
      signal?.throwIfAborted()
      const part = await reader.read()
      signal?.throwIfAborted()
      if (part.done) break
      size += part.value.byteLength
      if (size > limit) fail("request_bytes")
      raw += decoder.decode(part.value, { stream: true })
    }
    return raw + decoder.decode()
  } finally {
    signal?.removeEventListener("abort", cancel)
    await reader.cancel().catch(() => {})
    reader.releaseLock()
  }
}

// Local-only integration: the existing authenticated gateway owns the durable
// reservations. The guard cannot route to an account endpoint or retry.
export function localToolGuard(endpoint, model, names, send = globalThis.fetch, report = () => {}, journal = undefined,
  overrides = {}, profile = undefined) {
  const url = new URL(endpoint)
  if (url.protocol !== "http:" || url.hostname !== "127.0.0.1" ||
      url.pathname !== "/v1/responses" || !url.port || url.search || url.hash || url.username || url.password) fail()
  const allowed = new Set(names), history = new Map()
  const budget = { ...defaults, ...overrides }
  let busy = false, closed = false
  return async request => {
    if (closed || busy || request.url !== endpoint || request.method !== "POST") fail()
    busy = true
    let stage = "request-read"
    let fd, reader, cancel, replay, spool
    try {
      const raw = await boundedBody(request.body, budget.request_bytes, request.signal)
      stage = "request-json"
      const native = JSON.parse(raw)
      stage = "request-tool-selection"
      const body = scopeRead(scopeNativeTools(native, allowed), profile?.singleFile === true)
      stage = "request-validation"
      const advertised = inspectRequest(body, model, allowed, history, budget)
      // Match the gateway's documented default without forwarding arbitrary
      // provider-specific preview controls to the local provider.
      const projected = profile ? renderResponseIdentity(body, profile.identity, requestToolNames(body), [...advertised]) : body
      // Revalidate the identity-bearing request before journal admission.
      if (profile) inspectRequest(projected, model, allowed, history, budget)
      const outgoing = { ...projected, store: false, max_output_tokens: body.max_output_tokens ?? budget.generation_tokens }
      const payload = JSON.stringify(outgoing)
      if (byteLength(payload) > budget.request_bytes) fail("request_bytes")
      const headers = new Headers(request.headers)
      headers.delete("content-length")
      stage = "journal-admission"
      request.signal.throwIfAborted()
      const round = journal?.begin(outgoing, payload)
      stage = "gateway-dispatch"
      profile?.onProjection?.(outgoing)
      const response = await send(endpoint, { method: "POST", headers, body: payload,
        redirect: "error", signal: request.signal })
      stage = "gateway-response"
      if (response.status !== 200 || response.headers.get("content-type")?.split(";")[0].trim().toLowerCase() !== "text/event-stream") {
        // Preserve gateway HTTP budget denial for the existing SDK adapter.
        if (response.status === 429 || response.headers.has("X-CLI-Open-Budget")) { closed = true; return response }
        await response.body?.cancel().catch(() => {})
        fail()
      }
      stage = "stream-read"
      if (!response.body) fail()
      reader = response.body.getReader()
      cancel = () => { void reader.cancel().catch(() => {}) }
      request.signal.addEventListener("abort", cancel, { once: true })
      let bytes = 0
      let small = Buffer.allocUnsafe(Math.min(SMALL_STREAM, budget.stream_bytes))
      const frames = frameReader(toolStreamValidator(model, advertised, history, budget, outgoing.max_output_tokens),
        budget.event_bytes)
      for (;;) {
        request.signal.throwIfAborted()
        const part = await reader.read()
        request.signal.throwIfAborted()
        if (part.done) break
        const nextBytes = bytes + part.value.byteLength
        if (nextBytes > budget.stream_bytes) fail("stream_bytes")
        stage = "stream-validation"
        frames.push(part.value)
        if (small && nextBytes <= small.length) small.set(part.value, bytes)
        else {
          stage = "stream-spool"
          if (small) {
            spool = await import("./chatgpt_text_transport.mjs")
            request.signal.throwIfAborted()
            fd = spool.privateSpool()
            spool.writeSpool(fd, small.subarray(0, bytes))
            small = undefined
          }
          spool.writeSpool(fd, part.value)
        }
        bytes = nextBytes
        stage = "stream-read"
      }
      stage = "stream-validation"
      const verified = frames.finish()
      stage = "journal-completion"
      request.signal.throwIfAborted()
      journal?.finish(round, verified)
      for (const [id, call] of verified.calls) history.set(id, call)
      if (!verified.calls.size) closed = true
      if (!small) {
        replay = spool.replaySpool(fd, bytes, request.signal, { set streamCheck(check) { report("stream-replay", check) } })
        fd = undefined
      }
      return new Response(small ? small.subarray(0, bytes) : replay,
        { status: 200, headers: { "content-type": "text/event-stream" } })
    } catch (error) {
      closed = true
      // Fixed stage/check only. Never disclose request bodies, tool contents,
      // provider headers, error strings from the SDK, or credentials.
      if (replay) void replay.cancel().catch(() => {})
      report(stage, error instanceof ContractRejected || error instanceof StreamRejection ? error.message : "operation-failed")
      throw new Error("Native Responses tool contract rejected")
    } finally {
      if (fd !== undefined) spool.closeSpool(fd)
      if (reader) {
        request.signal.removeEventListener("abort", cancel)
        cancel()
        reader.releaseLock()
      }
      busy = false
    }
  }
}
