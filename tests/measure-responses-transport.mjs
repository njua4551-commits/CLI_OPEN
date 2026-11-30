// Run in a fresh process for each tree and workload so maxRSS is comparable.
import assert from "node:assert/strict"
import { resolve } from "node:path"
import { pathToFileURL } from "node:url"

const [checkout, workload] = process.argv.slice(2)
assert(checkout && ["small", "large"].includes(workload),
  "Usage: node tests/measure-responses-transport.mjs CHECKOUT small|large")
const started = performance.now()
const module = pathToFileURL(resolve(checkout, "implementacion/supervisor/responses_tool_guard.mjs"))
const { localToolGuard } = await import(module)
const startupMs = performance.now() - started
const endpoint = "http://127.0.0.1:1234/v1/responses"
const model = "fixture", id = "resp_measure"
const input = JSON.stringify({ model, stream: true, store: false, max_output_tokens: 512,
  input: [{ type: "message", role: "user", content: "Report the synthetic marker." }] })
const count = workload === "large" ? 4000 : 16
const delta = "á😀\\\"\n"
const answer = delta.repeat(count)
const item = { type: "message", id: "msg_measure", role: "assistant", content: [{ type: "output_text", text: answer }] }
const events = [{ type: "response.created", response: { id, model } },
  { type: "response.output_item.added", output_index: 0, item: { ...item, content: [] } },
  ...Array.from({ length: count }, () => ({ type: "response.output_text.delta", output_index: 0,
    item_id: item.id, content_index: 0, delta })),
  { type: "response.output_item.done", output_index: 0, item },
  { type: "response.completed", response: { id, model, status: "completed", output: [item] } }]
const wire = Buffer.from(events.map(event => "data: " + JSON.stringify(event) + "\n\n").join(""))
let offset = 0, requests = 0, outgoingBytes = 0, receivedBytes = 0, denial
const guard = localToolGuard(endpoint, model, [], async (_url, init) => {
  requests++
  outgoingBytes += Buffer.byteLength(init.body)
  return new Response(new ReadableStream({ pull(controller) {
    if (offset === wire.length) return controller.close()
    const part = wire.subarray(offset, offset + 4093)
    offset += part.length
    receivedBytes += part.length
    controller.enqueue(part)
  } }, { highWaterMark: 0 }), { headers: { "content-type": "text/event-stream" } })
}, (phase, reason) => { denial = { phase, reason } })

let replayBytes = 0
try {
  const response = await guard(new Request(endpoint, { method: "POST", body: input }))
  const replay = Buffer.from(await response.arrayBuffer())
  assert.deepEqual(replay, wire)
  replayBytes = replay.length
} catch (error) {
  if (!denial || workload === "small") throw error
}

console.log(JSON.stringify({ workload, startup_ms: startupMs, elapsed_ms: performance.now() - started,
  rss_bytes: process.memoryUsage().rss, peak_rss_bytes: process.resourceUsage().maxRSS * 1024,
  context_bytes: Buffer.byteLength("Report the synthetic marker."), outgoing_bytes: outgoingBytes,
  offered_sse_bytes: wire.length, received_sse_bytes: receivedBytes, replay_bytes: replayBytes,
  answer_bytes: replayBytes ? Buffer.byteLength(answer) : 0, events: events.length, requests, processes: 1,
  tool_operations: 0, estimated_answer_tokens: replayBytes ? Math.ceil(answer.length / 4) : 0, denial }))
