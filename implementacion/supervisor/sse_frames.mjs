export class StreamRejection extends Error {}

export function rejectStream(check) { throw new StreamRejection(check) }

export function textByteCounter() {
  let bytes = 0, trailingHigh = false
  return delta => {
    if (!delta.length) return bytes
    const first = delta.charCodeAt(0), last = delta.charCodeAt(delta.length - 1)
    // JSON escapes can split a surrogate pair between separate text deltas.
    bytes += Buffer.byteLength(delta) - (trailingHigh && first >= 0xdc00 && first <= 0xdfff ? 2 : 0)
    trailingHigh = last >= 0xd800 && last <= 0xdbff
    return bytes
  }
}

// A bounded frame buffer avoids rescanning incomplete events and defers UTF-8
// decoding until a frame is complete. It handles both LF and CRLF byte by byte.
export function frameReader(validator, maximum, measure = (_, operation) => operation()) {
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
            let frame
            try { frame = measure("stream-utf8", () => decoder.decode(buffer.subarray(0, used))) }
            catch { rejectStream("invalid-stream-encoding") }
            measure("stream-events", () => validator.accept(frame))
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
        try { measure("stream-utf8", () => decoder.decode(buffer.subarray(0, used))) }
        catch { rejectStream("invalid-stream-encoding") }
        rejectStream("unterminated-event")
      }
      return validator.finish()
    },
  }
}

// Observe the authenticated gateway stream before the SDK sees its finish
// event. Never rewrite provider bytes or synthesize success. The callback
// runs synchronously, including on fragmented SSE frames.
export function observeChatFinish(response, maximum, onFinish, forbidTools = false) {
  if (!response.ok || !response.body ||
      response.headers.get("content-type")?.split(";")[0].trim().toLowerCase() !== "text/event-stream") return response
  let pending = []
  const frames = frameReader({
    accept(frame) {
      if (forbidTools) pending.push(frame)
      const data = frame.split(/\r?\n/).filter(line => line.startsWith("data:"))
        .map(line => line.slice(5).trimStart()).join("\n")
      if (!data || data === "[DONE]") return
      let event
      try { event = JSON.parse(data) } catch { return } // gateway/SDK own protocol rejection
      if (!Array.isArray(event?.choices)) return
      for (const choice of event.choices) {
        if (choice?.index === 0 && choice.finish_reason === "length") onFinish("length")
        if (forbidTools && (choice?.finish_reason === "tool_calls" || choice?.finish_reason === "function_call" ||
            choice?.delta?.tool_calls?.length || choice?.delta?.function_call || choice?.message?.tool_calls?.length)) {
          onFinish("tool_calls")
          rejectStream("final-tool-call")
        }
      }
    },
    finish() {},
  }, maximum)
  const observed = response.body.pipeThrough(new TransformStream({
    transform(chunk, controller) {
      frames.push(chunk)
      if (forbidTools) {
        // Release only complete inspected frames, so no fragmented tool call
        // can reach the native SDK before its denial.
        for (const frame of pending) controller.enqueue(new TextEncoder().encode(frame))
        pending = []
      } else controller.enqueue(chunk)
    },
    flush() { frames.finish() },
  }))
  return new Response(observed, {status: response.status, statusText: response.statusText, headers: response.headers})
}
