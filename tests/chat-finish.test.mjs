import assert from "node:assert/strict"
import { test } from "node:test"
import { observeChatFinish } from "../implementacion/supervisor/sse_frames.mjs"

const event = choices => "data: " + JSON.stringify({model:"fixture", choices}) + "\r\n\r\n"
const bytes = new TextEncoder()
function stream(text) {
  const encoded = bytes.encode(text)
  let i = 0
  return new Response(new ReadableStream({
    pull(c) { if(i === encoded.length) c.close(); else c.enqueue(encoded.subarray(i, ++i)) }
  }), {headers:{"content-type":"text/event-stream"}})
}
test("length is observed before SDK continuation, bytes remain unchanged", async () => {
  const finish = event([{index:0, delta:{}, finish_reason:"length"}])
  const text = event([{index:0, delta:{content:"partial 雪"}, finish_reason:null}]) + finish + "data: [DONE]\r\n\r\n"
  const reasons = []
  const response = observeChatFinish(stream(text), 4096, r => reasons.push(r))
  const reader = response.body.getReader()
  let observed = "", checked = false
  const decoder = new TextDecoder()
  for (;;) {
    const part = await reader.read()
    if(part.done) break
    observed += decoder.decode(part.value, {stream:true})
    if(observed.includes(finish)) {
      assert.deepEqual(reasons, ["length"])
      checked = true
    }
  }
  assert(checked)
  assert.equal(observed, text)
})
test("stop, tool calls, usage and embedded string are not cutoffs", async () => {
  const text = event([{index:0, delta:{content:"finish_reason: length"}, finish_reason:null}]) +
    event([{index:0, finish_reason:"tool_calls"}]) +
    event([{index:0, finish_reason:"stop"}]) + event([]) + "data: [DONE]\r\n\r\n"
  const response = observeChatFinish(stream(text), 4096, () => assert.fail("unexpected cutoff"))
  assert.equal(await response.text(), text)
})
test("HTTP denial is preserved", async () => {
  const denied = new Response("denied", {status:429})
  assert.equal(observeChatFinish(denied, 4096, () => assert.fail()), denied)
})

test("final text-only stream rejects protocol tool calls before releasing their frame", async () => {
  const invalid = event([{index:0,delta:{tool_calls:[{index:0,function:{name:"read"}}]},finish_reason:null}])
  const reasons = []
  const response = observeChatFinish(stream(invalid),4096,r=>reasons.push(r),true)
  const reader = response.body.getReader()
  await assert.rejects(reader.read(), /final-tool-call/)
  assert.deepEqual(reasons,["tool_calls"])
})
test("final text-only stream preserves normal JSON bytes", async () => {
  const text = event([{index:0,delta:{content:'{"marker":"fixture"}'},finish_reason:null}]) +
    event([{index:0,finish_reason:"stop"}]) + "data: [DONE]\r\n\r\n"
  assert.equal(await observeChatFinish(stream(text),4096,()=>assert.fail(),true).text(),text)
})
