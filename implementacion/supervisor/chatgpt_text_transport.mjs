// One explicitly approved text generation. Native OpenCode owns OAuth.
// This is not the general tool/session gateway and never receives a raw token
// from the caller. The native provider attaches authentication to its Request.
export const ENDPOINT = "https://api.openai.com/v1/responses"
const MAX_REQUEST = 32768
const MAX_RESPONSE = 262144
const MAX_ANSWER = 8192
const bytes = new TextEncoder()

// OpenCode's pinned Responses recording associates this published snapshot
// with the requested slug. Other response identifiers require their own evidence.
const responseSnapshots = new Map([["gpt-5.5", "gpt-5.5-2026-04-23"]])

class StreamRejection extends Error {}

function rejectStream(check) { throw new StreamRejection(check) }

function fail() { throw new Error("ChatGPT text transport rejected") }

export function normalizeBody(body, model, prompt) {
  if (!body || typeof body !== "object" || Array.isArray(body) || body.model !== model) fail()
  if (body.store !== false && body.store !== undefined || body.stream !== true) fail()
  if (body.tools !== undefined && (!Array.isArray(body.tools) || body.tools.length)) fail()
  if (body.tool_choice !== undefined && body.tool_choice !== "none" && body.tool_choice !== "auto") fail()
  if (!Array.isArray(body.input) || body.input.length !== 1) fail()
  const item = body.input[0]
  if (!item || item.type !== "message" || item.role !== "user") fail()
  const content = item.content
  let text
  if (typeof content === "string") text = content
  else if (Array.isArray(content) && content.every(p => p?.type === "input_text" && typeof p.text === "string")) {
    text = content.map(p => p.text).join("")
  } else fail()
  if (text !== prompt || body.instructions) fail()
  // Construct the documented minimal public Responses request. Do not pass
  // arbitrary native options, hosted tools, server-side conversation state,
  // or unsupported generation controls to the plan-usage endpoint.
  return { model, input: [{ role: "user", content: text }], store: false, stream: true,
    ...(body.service_tier === "priority" ? { service_tier: "priority" } : {}) }
}

function streamValidator(model) {
  let id, responseModel, completed = false, sentinel = false, usage = null, answer = ""
  function accept(frame) {
    const data = frame.split(/\r?\n/).filter(line => line.startsWith("data:"))
      .map(line => line.slice(5).trimStart()).join("\n")
    if (!data || data === "null") return
    if (data === "[DONE]") {
      if (!completed || sentinel) rejectStream("unexpected-sentinel")
      sentinel = true
      return
    }
    if (completed) rejectStream("event-after-completion")
    let event
    try { event = JSON.parse(data) } catch { rejectStream("invalid-event-json") }
    if (typeof event?.type !== "string") rejectStream("invalid-event-type")
    if (event.type === "error") rejectStream("provider-error-event")
    if (event.type === "response.failed") rejectStream("response-failed")
    if (event.type === "response.incomplete") rejectStream("response-incomplete")
    // Tool argument events are not legal in this text-only profile, even
    // when a malformed stream omits the corresponding output-item event.
    if (event.type.startsWith("response.function_call_arguments.") ||
        event.type.startsWith("response.custom_tool_call_input.")) {
      rejectStream("unsupported-tool-event")
    }
    if (event.type === "response.created") {
      if (id) rejectStream("duplicate-created")
      if (typeof event.response?.id !== "string" || !event.response.id) rejectStream("missing-response-id")
      responseModel = event.response.model
      if (typeof responseModel !== "string" ||
          (responseModel !== model && responseModel !== responseSnapshots.get(model))) {
        rejectStream("created-model-mismatch")
      }
      id = event.response.id
    }
    if (!id) rejectStream("event-before-created")
    if (event.response?.id !== undefined && event.response.id !== id) rejectStream("response-id-mismatch")
    if (event.type === "response.output_item.added" || event.type === "response.output_item.done") {
      if (!["message", "reasoning"].includes(event.item?.type)) rejectStream("unsupported-output-item")
    }
    if (event.type === "response.output_text.delta") {
      if (typeof event.delta !== "string") rejectStream("invalid-text-delta")
      answer += event.delta
      if (bytes.encode(answer).length > MAX_ANSWER) rejectStream("answer-too-large")
    }
    if (event.type === "response.completed") {
      const end = event.response
      if (end?.id !== id) rejectStream("completed-response-id-mismatch")
      if (end.model !== responseModel) rejectStream("completed-model-mismatch")
      if (end.status !== "completed") rejectStream("invalid-completed-status")
      if (!answer.trim()) rejectStream("empty-answer")
      if (Array.isArray(end.output) && end.output.some(item => !["message", "reasoning"].includes(item?.type))) {
        rejectStream("unsupported-completed-output")
      }
      const counts = end.usage
      if (counts && Number.isSafeInteger(counts.input_tokens) && counts.input_tokens >= 0 &&
          Number.isSafeInteger(counts.output_tokens) && counts.output_tokens >= 0) {
        usage = { input: counts.input_tokens, output: counts.output_tokens }
      }
      completed = true
    }
  }
  function finish() {
    if (!completed) rejectStream("missing-completed")
    return { usage, answer }
  }
  return { accept, finish }
}

export function validateStream(raw, model) {
  const validator = streamValidator(model)
  for (const frame of raw.split(/\r?\n\r?\n/)) validator.accept(frame)
  return validator.finish()
}

export function oneShot(model, prompt, deadlineMs, send = globalThis.fetch) {
  const state = { requests: 0, completed: false, usage: null, status: null, answer: null,
    phase: "not-called", networkFailure: false, streamCheck: null, contentType: null }
  let closed = false
  const fetch = async (input, init) => {
    if (closed || state.requests !== 0) fail()
    const request = new Request(input, init)
    // Reject all non-provider URLs, including local discovery probes, without
    // changing the diagnostic state or sending any network request.
    if (request.url !== ENDPOINT) fail()
    state.phase = "request-validation"
    if (request.method !== "POST") fail()
    if (!request.headers.get("authorization")?.startsWith("Bearer ")) fail()
    // The native provider is configured with the public base URL, which
    // disables automatic compression at this pinned revision.
    if (request.headers.has("content-encoding")) fail()
    // Enforce the size while consuming the Request, not after buffering it.
    if (!request.body) fail()
    const inputReader = request.body.getReader()
    let inputSize = 0
    const inputChunks = []
    try {
      for (;;) {
        const part = await inputReader.read()
        if (part.done) break
        inputSize += part.value.byteLength
        if (inputSize > MAX_REQUEST) fail()
        inputChunks.push(part.value)
      }
    } finally {
      await inputReader.cancel().catch(() => {})
      inputReader.releaseLock()
    }
    const inputData = new Uint8Array(inputSize)
    let inputOffset = 0
    for (const chunk of inputChunks) { inputData.set(chunk, inputOffset); inputOffset += chunk.byteLength }
    const raw = new TextDecoder("utf-8", { fatal: true }).decode(inputData)
    const body = JSON.stringify(normalizeBody(JSON.parse(raw), model, prompt))
    if (bytes.encode(body).length > MAX_REQUEST) fail()
    const remaining = deadlineMs - Date.now()
    if (remaining <= 0 || request.signal.aborted) fail()
    // Reserve synchronously before any asynchronous network operation.
    if (closed || state.requests !== 0) fail()
    state.requests++
    state.phase = "provider-dispatch"
    const headers = new Headers(request.headers)
    headers.delete("content-length")
    headers.set("content-type", "application/json")
    headers.set("accept", "text/event-stream")
    const signal = AbortSignal.any([request.signal, AbortSignal.timeout(remaining)])
    let response
    try {
      response = await send(ENDPOINT, { method: "POST", headers, body, redirect: "error", signal })
    } catch (error) {
      state.networkFailure = !signal.aborted
      throw error
    }
    state.status = response.status
    if (!response.ok) {
      await response.body?.cancel()
      fail()
    }
    // Record a bounded media type. The size limit and SSE validator decide
    // whether the body can be passed to the SDK.
    const type = response.headers.get("content-type")?.split(";")[0].trim().toLowerCase() ?? ""
    state.contentType = !type ? "absent"
      : /^[a-z0-9][a-z0-9.+-]{0,40}\/[a-z0-9][a-z0-9.+-]{0,40}$/.test(type) ? type : "invalid"
    if (!response.body) {
      state.phase = "stream-validation"
      state.streamCheck = "missing-response-body"
      fail()
    }
    state.phase = "stream-reading"
    const reader = response.body.getReader()
    const cancel = () => { void reader.cancel().catch(() => {}) }
    signal.addEventListener("abort", cancel, { once: true })
    const chunks = []
    let size = 0, pending = ""
    const decoder = new TextDecoder("utf-8", { fatal: true })
    const validator = streamValidator(model)
    let report
    function validateChunk(chunk, final = false) {
      try {
        pending += decoder.decode(chunk, { stream: !final })
        // Split only complete SSE frames, retaining a partial UTF-8/CRLF frame.
        const frames = pending.split(/\r?\n\r?\n/)
        pending = frames.pop()
        for (const frame of frames) validator.accept(frame)
        if (final) {
          validator.accept(pending)
          report = validator.finish()
        }
      } catch (error) {
        state.phase = "stream-validation"
        state.streamCheck = error instanceof StreamRejection ? error.message : "invalid-stream-encoding"
        // Expose the fixed transport diagnostic, not a runtime-specific decoder error.
        if (error instanceof StreamRejection) throw error
        rejectStream(state.streamCheck)
      }
    }
    try {
      for (;;) {
        signal.throwIfAborted()
        const part = await reader.read()
        signal.throwIfAborted()
        if (part.done) break
        size += part.value.byteLength
        if (size > MAX_RESPONSE) {
          state.streamCheck = "response-too-large"
          fail()
        }
        chunks.push(part.value)
        validateChunk(part.value)
      }
      validateChunk(undefined, true)
    } finally {
      signal.removeEventListener("abort", cancel)
      await reader.cancel().catch(() => {})
      reader.releaseLock()
    }
    const data = new Uint8Array(size)
    let offset = 0
    for (const chunk of chunks) { data.set(chunk, offset); offset += chunk.byteLength }
    state.completed = true
    state.phase = "completed"
    state.usage = report.usage
    state.answer = report.answer
    // Only a verified terminal stream is returned to native generation.
    return new Response(data, { status: 200, headers: { "content-type": "text/event-stream" } })
  }
  return { state, fetch, close() { closed = true } }
}
