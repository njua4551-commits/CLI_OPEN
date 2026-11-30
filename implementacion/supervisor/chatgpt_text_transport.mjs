// One explicitly approved text generation. Native OpenCode owns OAuth.
// This is not the general tool/session gateway and never receives a raw token
// from the caller. The native provider attaches authentication to its Request.
import { randomUUID } from "node:crypto"
import { closeSync, openSync, readSync, unlinkSync, writeSync } from "node:fs"
import { tmpdir } from "node:os"
import { join } from "node:path"

export const ENDPOINT = "https://api.openai.com/v1/responses"
const KiB = 1024
const MiB = KiB * KiB
const defaults = { requestBytes: 256 * KiB, streamBytes: 16 * MiB,
  answerBytes: 256 * KiB, eventBytes: 2 * MiB, maxEvents: 131072 }
const ceilings = { ...defaults, requestBytes: MiB, streamBytes: 64 * MiB }

function limits(options) {
  const result = {}
  for (const [name, fallback] of Object.entries(defaults)) {
    const value = options[name] ?? fallback
    if (!Number.isSafeInteger(value) || value < 1 || value > ceilings[name]) {
      throw new RangeError("Invalid ChatGPT transport budget: " + name)
    }
    result[name] = value
  }
  return result
}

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

function streamValidator(model, budget, metrics) {
  let id, responseModel, completed = false, sentinel = false, usage = null
  let trailingHigh = false
  const deltas = []
  function accept(frame) {
    const data = frame.split(/\r?\n/).filter(line => line.startsWith("data:"))
      .map(line => line.slice(5).trimStart()).join("\n")
    if (!data) return
    if (++metrics.events > budget.maxEvents) rejectStream("too-many-events")
    if (data === "null") return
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
      const delta = event.delta
      if (!delta.length) return
      const first = delta.charCodeAt(0), last = delta.charCodeAt(delta.length - 1)
      // JSON escapes can split a surrogate pair between separate text deltas.
      metrics.textBytes += Buffer.byteLength(delta) - (trailingHigh && first >= 0xdc00 && first <= 0xdfff ? 2 : 0)
      trailingHigh = last >= 0xd800 && last <= 0xdbff
      if (metrics.textBytes > budget.answerBytes) rejectStream("answer-too-large")
      deltas.push(delta)
    }
    if (event.type === "response.completed") {
      const end = event.response
      if (end?.id !== id) rejectStream("completed-response-id-mismatch")
      if (end.model !== responseModel) rejectStream("completed-model-mismatch")
      if (end.status !== "completed") rejectStream("invalid-completed-status")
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
    const answer = deltas.join("")
    if (!answer.trim()) rejectStream("empty-answer")
    return { usage, answer }
  }
  return { accept, finish }
}

// A bounded frame buffer avoids rescanning incomplete events and defers UTF-8
// decoding until a frame is complete. It handles both LF and CRLF byte by byte.
function frameReader(validator, maximum) {
  let buffer = Buffer.allocUnsafe(Math.min(maximum, 4096))
  let used = 0, lineBytes = 0, previous = -1
  const decoder = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true })
  function append(chunk) {
    const target = used + chunk.byteLength
    if (target > maximum) rejectStream("event-too-large")
    if (target > buffer.length) {
      const grown = Buffer.allocUnsafe(Math.min(maximum, Math.max(target, buffer.length * 2)))
      buffer.copy(grown, 0, 0, used)
      buffer = grown
    }
    buffer.set(chunk, used)
    used = target
  }
  return {
    push(chunk) {
      let start = 0
      for (let index = 0; index < chunk.byteLength; index++) {
        const byte = chunk[index]
        if (byte === 10) {
          if (lineBytes === 0 || (lineBytes === 1 && previous === 13)) {
            append(chunk.subarray(start, index + 1))
            try { validator.accept(decoder.decode(buffer.subarray(0, used))) }
            catch (error) {
              if (error instanceof StreamRejection) throw error
              rejectStream("invalid-stream-encoding")
            }
            used = 0
            start = index + 1
          }
          lineBytes = 0
        } else lineBytes++
        previous = byte
      }
      append(chunk.subarray(start))
    },
    finish() {
      if (used) {
        try { decoder.decode(buffer.subarray(0, used)) }
        catch { rejectStream("invalid-stream-encoding") }
        rejectStream("unterminated-event")
      }
      return validator.finish()
    },
  }
}

function metricsForOperation(streamLimitBytes = 0) {
  return { requestBytes: 0, receivedBytes: 0, textBytes: 0, events: 0,
    elapsedMs: 0, rssBytes: 0, peakRssBytes: 0, streamLimitBytes }
}

export function validateStream(raw, model, options = {}) {
  const budget = limits(options)
  if (Buffer.byteLength(raw) > budget.streamBytes) rejectStream("response-too-large")
  const reader = frameReader(streamValidator(model, budget, metricsForOperation()), budget.eventBytes)
  reader.push(Buffer.from(raw))
  return reader.finish()
}

function privateSpool(directory) {
  // On Linux the file is anonymous after unlink and disappears even on SIGKILL.
  const path = join(directory, "cli-open-sse-" + randomUUID())
  const fd = openSync(path, "wx+", 0o600)
  try { unlinkSync(path) }
  catch (error) { closeSync(fd); throw error }
  return fd
}

function replaySpool(fd, size, signal, state) {
  let offset = 0, closed = false, abort
  function close() {
    if (closed) return
    closed = true
    signal.removeEventListener("abort", abort)
    closeSync(fd)
  }
  const body = new ReadableStream({
    start(controller) {
      abort = () => {
        state.streamCheck = interruption(signal, "replay")
        close()
        controller.error(signal.reason)
      }
      if (signal.aborted) abort()
      else signal.addEventListener("abort", abort, { once: true })
    },
    pull(controller) {
      try {
        const chunk = Buffer.allocUnsafe(Math.min(64 * KiB, size - offset))
        const length = readSync(fd, chunk, 0, chunk.byteLength, offset)
        if (length <= 0) rejectStream("spool-replay-incomplete")
        offset += length
        controller.enqueue(chunk.subarray(0, length))
        if (offset === size) {
          close()
          controller.close()
        }
      } catch (error) {
        state.streamCheck = error instanceof StreamRejection ? error.message : "spool-replay-failed"
        close()
        controller.error(error)
      }
    },
    cancel: close,
  }, { highWaterMark: 0 })
  return body
}

function interruption(signal, phase) {
  return phase + (signal.reason?.name === "TimeoutError" ? "-deadline" : "-cancelled")
}

export function oneShot(model, prompt, deadlineMs, send = globalThis.fetch, options = {}) {
  const budget = limits(options)
  const metrics = metricsForOperation(budget.streamBytes)
  const state = { requests: 0, completed: false, usage: null, status: null, answer: null,
    phase: "not-called", networkFailure: false, streamCheck: null, contentType: null, metrics }
  const cancelled = new AbortController()
  function sample(started) {
    metrics.elapsedMs = Math.round(performance.now() - started)
    metrics.rssBytes = process.memoryUsage.rss()
    metrics.peakRssBytes = process.resourceUsage().maxRSS * 1024
  }
  const fetch = async (input, init) => {
    if (cancelled.signal.aborted || state.requests !== 0) fail()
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
    const remaining = deadlineMs - Date.now()
    if (remaining <= 0 || request.signal.aborted) fail()
    const signal = AbortSignal.any([request.signal, cancelled.signal, AbortSignal.timeout(remaining)])
    const started = performance.now()
    const inputReader = request.body.getReader()
    const inputCancel = () => { void inputReader.cancel().catch(() => {}) }
    signal.addEventListener("abort", inputCancel, { once: true })
    const requestDecoder = new TextDecoder("utf-8", { fatal: true })
    let raw = "", inputSize = 0
    try {
      for (;;) {
        signal.throwIfAborted()
        const part = await inputReader.read()
        signal.throwIfAborted()
        if (part.done) break
        inputSize += part.value.byteLength
        if (inputSize > budget.requestBytes) rejectStream("request-too-large")
        raw += requestDecoder.decode(part.value, { stream: true })
      }
      raw += requestDecoder.decode()
    } catch (error) {
      if (!state.requests) {
        metrics.requestBytes = inputSize
        state.streamCheck = error instanceof StreamRejection ? error.message : "request-reading-interrupted"
        sample(started)
      }
      throw error
    } finally {
      signal.removeEventListener("abort", inputCancel)
      inputCancel()
      inputReader.releaseLock()
    }
    if (cancelled.signal.aborted || state.requests !== 0) fail()
    metrics.requestBytes = inputSize
    sample(started)
    let body
    try { body = JSON.stringify(normalizeBody(JSON.parse(raw), model, prompt)) }
    catch (error) { state.streamCheck = "invalid-request-body"; throw error }
    raw = ""
    metrics.requestBytes = Buffer.byteLength(body)
    if (metrics.requestBytes > budget.requestBytes) {
      state.streamCheck = "request-too-large"
      fail()
    }
    signal.throwIfAborted()
    // Reserve synchronously before any asynchronous network operation.
    if (cancelled.signal.aborted || state.requests !== 0) fail()
    state.requests++
    state.phase = "provider-dispatch"
    const headers = new Headers(request.headers)
    headers.delete("content-length")
    headers.set("content-type", "application/json")
    headers.set("accept", "text/event-stream")
    let response
    try {
      response = await send(ENDPOINT, { method: "POST", headers, body, redirect: "error", signal })
    } catch (error) {
      state.networkFailure = !signal.aborted
      state.streamCheck = signal.aborted ? interruption(signal, "request") : "provider-dispatch-failed"
      sample(started)
      throw error
    }
    sample(started)
    state.status = response.status
    if (!response.ok) {
      state.streamCheck = "provider-http-rejected"
      void response.body?.cancel().catch(() => {})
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
    const frames = frameReader(streamValidator(model, budget, metrics), budget.eventBytes)
    let fd, replay
    try {
      try { fd = privateSpool(options.spoolDirectory ?? tmpdir()) }
      catch { rejectStream("spool-open-failed") }
      for (;;) {
        signal.throwIfAborted()
        const part = await reader.read()
        signal.throwIfAborted()
        if (part.done) break
        metrics.receivedBytes += part.value.byteLength
        if (metrics.receivedBytes > budget.streamBytes) rejectStream("response-too-large")
        frames.push(part.value)
        try {
          let written = 0
          while (written < part.value.byteLength) {
            const count = writeSync(fd, part.value, written, part.value.byteLength - written)
            if (count <= 0) rejectStream("spool-write-failed")
            written += count
          }
        } catch { rejectStream("spool-write-failed") }
      }
      const report = frames.finish()
      // Transfer ownership to the SDK response stream; no full-body copy.
      replay = replaySpool(fd, metrics.receivedBytes, signal, state)
      fd = undefined
      const response = new Response(replay, {
        status: 200, headers: { "content-type": "text/event-stream" },
      })
      state.completed = true
      state.phase = "completed"
      state.usage = report.usage
      state.answer = report.answer
      return response
    } catch (error) {
      if (replay) void replay.cancel().catch(() => {})
      state.streamCheck = error instanceof StreamRejection ? error.message
        : signal.aborted ? interruption(signal, "stream") : "stream-read-failed"
      if (!["response-too-large", "stream-cancelled", "stream-deadline", "stream-read-failed"].includes(state.streamCheck)) {
        state.phase = "stream-validation"
      }
      throw error
    } finally {
      if (fd !== undefined) closeSync(fd)
      signal.removeEventListener("abort", cancel)
      cancel()
      reader.releaseLock()
      sample(started)
    }
  }
  return { state, fetch, close() { cancelled.abort() } }
}
