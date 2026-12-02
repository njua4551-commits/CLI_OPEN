// Same source on the unmodified pin and the patched candidate. No network or accounts.
import { expect } from "bun:test"
import { Effect } from "effect"
import { ai, ToolDefinition } from "../src/effect.js"
import { Auth, LLMClient } from "../src/route.js"
import { OpenAIChat } from "../src/protocols/openai-chat.js"
import { AnthropicMessages } from "../src/protocols/anthropic-messages.js"
import { dynamicResponse } from "./lib/http.js"
import { deltaChunk, finishChunk, usageChunk } from "./lib/openai-chunks.js"
import { sseEvents } from "./lib/sse.js"
import { it } from "./lib/effect.js"

const openai = OpenAIChat.route.with({endpoint:{baseURL:"https://openai.test/v1"},auth:Auth.header("authorization","fixture")})
  .model({id:"fixture-a"})
const anthropic = AnthropicMessages.route.with({endpoint:{baseURL:"https://anthropic.test/v1"},auth:Auth.header("x-api-key","fixture")})
  .model({id:"fixture-b"})
const responses = [
  sseEvents(deltaChunk({role:"assistant",content:"Same answer"}),finishChunk("stop"),
    usageChunk({prompt_tokens:5,completion_tokens:1,total_tokens:6})),
  sseEvents({type:"message_start",message:{usage:{input_tokens:5}}},
    {type:"content_block_start",index:0,content_block:{type:"text",text:""}},
    {type:"content_block_delta",index:0,delta:{type:"text_delta",text:"Same answer"}},
    {type:"content_block_stop",index:0},
    {type:"message_delta",delta:{stop_reason:"end_turn"},usage:{output_tokens:1}},
    {type:"message_stop"}),
]
const lookup = new ToolDefinition({name:"lookup",description:"Fixture",inputSchema:{type:"object",properties:{}}})

it.effect("N18 matched ordinary adapter workload",()=>Effect.gen(function*(){
  for (const [index,model] of [openai,anthropic].entries()) {
    for (const withTools of [false,true]) {
      let requests = 0
      let bytes = 0
      const provider = dynamicResponse(input=>Effect.sync(()=>{
        requests++
        bytes += new TextEncoder().encode(input.text).byteLength
        const body = JSON.parse(input.text)
        expect(body.model).toBe(model.id)
        expect(JSON.stringify(body).includes("lookup")).toBe(withTools)
        return input.respond(responses[index],{headers:{"content-type":"text/event-stream"}})
      }))
      const start = performance.now()
      const result = yield* LLMClient.generate(ai.request({
        model,prompt:"Same task",maxTokens:64,tools:withTools?[lookup]:[],
      })).pipe(Effect.provide(provider))
      expect(result.text).toBe("Same answer")
      expect(result.usage?.inputTokens).toBe(5)
      expect(result.usage?.outputTokens).toBe(1)
      expect(requests).toBe(1)
      const usage = result.usage
      console.log("N18_MATCHED "+JSON.stringify({
        case: (index===0?"openai-chat":"anthropic-messages")+(withTools?"-tools":"-text"),
        fixture_requests:requests,request_body_bytes:bytes,
        input_tokens:usage?.inputTokens??null,output_tokens:usage?.outputTokens??null,
        cache_read_tokens:usage?.cacheReadInputTokens??null,cache_write_tokens:usage?.cacheWriteInputTokens??null,
        reasoning_tokens:usage?.reasoningTokens??null,fixture_reported_cost_usd:usage?.cost??null,
        verified_cost_usd:null,elapsed_seconds:(performance.now()-start)/1000,
        retries:requests-1,errors_429:0,uncertain_operations:0,success:1,
        incorrect_corrections:null,
      }))
    }
  }
}))
