// Experimental fixed synthetic read loop. The existing text oneShot stays
// text-only and localToolGuard stays loopback-only. No credential extraction,
// host file selection, arbitrary tool grants or provider fallback.
import { ENDPOINT, classifyContentType, privateSpool, writeSpool, replaySpool, closeSpool, knownResponseSnapshot } from "./chatgpt_text_transport.mjs"
import { ContractRejected, inspectRequest, scopeNativeTools, verifyToolStream } from "./responses_tool_guard.mjs"
import { StreamRejection } from "./sse_frames.mjs"
import { scopeRead } from "./task_request_policy.mjs"

export const PROBE_PROMPT = "CLI_OPEN supervised synthetic read probe. Use read on input.txt (the only authorized file), then return its single line exactly. No other action."
// The native composer qualification deliberately does not tell the model
// which tool to select. Its authorized native registry supplies that schema.
export const COMPOSER_PROBE_PROMPT = "Devuelve únicamente la línea que contiene el archivo input.txt."
export function composerFixture(kind) {
  if (kind==="read") return {tool:"read",prompt:COMPOSER_PROBE_PROMPT}
  if (kind==="skill") return {tool:"skill",prompt:"Devuelve únicamente el identificador de validación del procedimiento de inventario."}
  if (kind==="batch") return {tool:"run_read_batch",prompt:"Procesa input.txt mediante una operación por lotes de solo lectura y devuelve únicamente su línea."}
  deny("unknown-fixture")
}
const limit = 1024 * 1024
const budget = { request_bytes: 128 * 1024, stream_bytes: limit, answer_bytes: 4096,
  event_bytes: 256 * 1024, max_events: 16384, history_items: 32, generation_tokens: 256000 }
const readKeys = ["path", "offset", "limit"]
const readLimit = 2000
class ProbeRejected extends Error {}
const deny = (check = "probe-contract") => { throw new ProbeRejected(check) }
const contentText = (content, type) => typeof content === "string" ? content :
  Array.isArray(content) && content.every(part => part?.type === type && typeof part.text === "string")
    ? content.map(part => part.text).join("") : undefined

async function bounded(body, maximum, signal, observe = () => {}) {
  if (!body) deny("missing-body")
  const reader = body.getReader(), chunks = []
  let size = 0
  const cancel = () => { void reader.cancel().catch(() => {}) }
  signal.addEventListener("abort", cancel, { once: true })
  try {
    for (;;) {
      signal.throwIfAborted()
      const next = await reader.read()
      signal.throwIfAborted()
      if (next.done) break
      size += next.value.byteLength
      observe(size)
      if (size > maximum) deny("byte-budget")
      chunks.push(Buffer.from(next.value))
    }
    return Buffer.concat(chunks, size)
  } finally {
    signal.removeEventListener("abort", cancel)
    await reader.cancel().catch(() => {})
    reader.releaseLock()
  }
}

// Keep native read and its schema; intersect the advertised pagination
// contract with the existing one-line probe scope. Do not change the shared
// scopeRead profile or rewrite provider arguments before native replay.
function projectProbeRead(tool) {
  const schema = tool.parameters
  const properties = schema?.properties
  if (schema?.type !== "object" || !properties || typeof properties !== "object" ||
      Array.isArray(properties) || !properties.path ||
      Object.keys(properties).some(key => !readKeys.includes(key))) deny("read-schema")
  const narrowed = { ...properties }
  if (properties.offset) narrowed.offset = { ...properties.offset, enum:[1,null],
    description:"Optional start line; only line 1 is authorized." }
  if (properties.limit) narrowed.limit = { ...properties.limit, minimum:1, maximum:readLimit,
    description:"Optional positive line count, at most 2000." }
  return { ...tool, description:"Read the authorized one-line synthetic file input.txt. Omit optional pagination or use offset 1 and a positive limit up to 2000.",
    parameters:{ ...schema, properties:narrowed, additionalProperties:false,
      required:[...new Set([...(schema.required ?? []),"path"])] } }
}

// Fixed diagnostic classes only. The accepted argument scope is unchanged.
function readArgsCheck(args) {
  if (!args || typeof args !== "object" || Array.isArray(args)) return "shape"
  if (Object.keys(args).some(k => !readKeys.includes(k))) return "unknown-key"
  if (args.path !== "input.txt") return "path"
  if (args.offset != null && args.offset !== 1) return "offset"
  if (args.limit != null && (!Number.isSafeInteger(args.limit) || args.limit < 1 || args.limit > readLimit)) return "limit"
  return null
}

function projectFixtureTool(tool,fixture) {
  if (fixture==="read") return projectProbeRead(tool)
  const schema=tool.parameters
  const key=fixture==="skill"?"id":"code"
  if (schema?.type!=="object"||!schema.properties||Array.isArray(schema.properties)||
      Object.keys(schema.properties).join(",")!==key) deny("fixture-schema")
  const properties={...schema.properties}
  properties[key]={...properties[key],...(fixture==="skill"?{enum:["cli-open-fixture"]}:{minLength:1,maxLength:2048})}
  const description=fixture==="skill"
    ?"Load the authorized inventory procedure cli-open-fixture; it contains the validation identifier."
    :"Run a bounded read-only JavaScript batch with tools.read({path:'input.txt'}). Return the observed line. Only this synthetic file is available."
  return {...tool,description,parameters:{...schema,properties,required:[key],additionalProperties:false}}
}
function fixtureArgsCheck(args,fixture) {
  if (fixture==="read") return readArgsCheck(args)
  if (!args||typeof args!=="object"||Array.isArray(args)) return "shape"
  const key=fixture==="skill"?"id":"code"
  if (Object.keys(args).join(",")!==key) return "unknown-key"
  if (fixture==="skill") return args.id==="cli-open-fixture"?null:"skill-id"
  return typeof args.code==="string"&&args.code.trim()&&Buffer.byteLength(args.code)<=2048&&!args.code.includes("\0")?null:"code"
}

// The caller owns the isolated native session and a durable per-probe
// reservation. reserve is synchronous and must fail before any network send.
export function createReadProbeGate({model, marker, deadline, reserve, readObserved, spoolDirectory,
  prompt = PROBE_PROMPT, fixture = "read", send = globalThis.fetch}) {
  const spec=composerFixture(fixture)
  if (prompt !== spec.prompt && !(fixture==="read"&&prompt===PROBE_PROMPT)) deny("unapproved-probe-prompt")
  const allowed = new Set([spec.tool])
  if (!/^[A-Za-z0-9_.:-]{1,128}$/.test(model) || !/^cli-open-probe-[a-f0-9]{32}$/.test(marker) ||
      !Number.isFinite(deadline) || typeof reserve !== "function" || typeof readObserved !== "function") deny()
  const state = {requests:0, rounds:[], calls:0, completed:false, answer:null, usage:null, stage:"ready", check:null}
  const history = new Map(), cancelled = new AbortController()
  let busy = false, failed = false, priorOutput = [], finalText
  const fetch = async (input, init) => {
    if (busy || failed || state.completed || state.requests >= 2 || cancelled.signal.aborted) deny()
    busy = true
    let fd, round, signal
    try {
      const request = new Request(input, init)
      if (request.url !== ENDPOINT || request.method !== "POST" || !request.headers.get("authorization")?.startsWith("Bearer ") ||
          request.headers.has("content-encoding") || deadline <= Date.now()) deny()
      signal = AbortSignal.any([request.signal, cancelled.signal, AbortSignal.timeout(Math.max(1, deadline-Date.now()))])
      state.stage = "request-validation"
      const raw = await bounded(request.body, budget.request_bytes, signal)
      const native = JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(raw))
      const scoped = scopeRead(scopeNativeTools(native, allowed), fixture==="read")
      const advertised = inspectRequest(scoped, model, allowed, history, budget)
      const users = scoped.input.filter(x => x.type === "message" && x.role === "user")
      if (users.length !== 1 || contentText(users[0].content, "input_text") !== prompt ||
          scoped.input.some(x => x.type === "additional_tools")) deny()
      let projected = {model, store:false, stream:true, input:[{role:"user",content:prompt}]}
      if (!state.requests) {
        if (scoped.tools?.length !== 1 || scoped.tools[0].name !== spec.tool ||
            advertised.size !== 1 || !advertised.has(spec.tool) || readObserved() !== 0) deny()
        projected = {...projected, tools:[projectFixtureTool(scoped.tools[0],fixture)], tool_choice:"auto", parallel_tool_calls:false}
      } else {
        if (state.rounds[0].replay !== "complete" || readObserved() < 1 || history.size !== 1) deny()
        const result = scoped.input.find(x => x.type === "function_call_output")
        const text = contentText(result?.output,"input_text")
        if (typeof text !== "string" || Buffer.byteLength(text) > 4096 ||
            (fixture==="read"?!text.split("\n").includes("1: "+marker):text.split(marker).length!==2)) deny()
        // Only prior verified provider output and the independently observed
        // single synthetic line can leave this host. Never forward native
        // system prompts, arbitrary paths, extra tool results or local data.
        projected.input.push(...priorOutput, {type:"function_call_output",call_id:result.call_id,output:marker})
        projected.tools = []
        projected.tool_choice = "none"
      }
      const payload = JSON.stringify(projected)
      if (Buffer.byteLength(payload) > budget.request_bytes) deny()
      signal.throwIfAborted()
      state.stage = "reservation"
      reserve(state.requests + 1)
      state.requests++
      state.stage = "provider-dispatch"
      const headers = new Headers(request.headers)
      headers.delete("content-length"); headers.set("content-type","application/json"); headers.set("accept","text/event-stream")
      const response = await send(ENDPOINT,{method:"POST",headers,body:payload,redirect:"error",signal})
      state.stage = "response-headers"
      round = {status:response.status,contentType:classifyContentType(response.headers),
        requestBytes:Buffer.byteLength(payload),receivedBytes:0,
        validation:"pending",replay:"pending",replayedBytes:0,stageMs:{},
        events:0,lastEvent:null,completionSeen:false,check:null,readCheck:null}
      state.rounds.push(round)
      if (response.status !== 200) {
        await response.body?.cancel().catch(()=>{}); deny("http-status")
      }
      // Some provider gateways label streamed bytes as octet-stream or plain
      // text. Accept ONLY these known labels as SSE candidates. The identical
      // strict contract below must still validate every frame and call.
      // JSON, absent/unknown media types and malformed streams remain denied.
      if (!["text/event-stream","application/octet-stream","text/plain"].includes(round.contentType)) {
        await response.body?.cancel().catch(()=>{}); deny("content-type")
      }
      state.stage = "stream-read"
      if (!response.body) deny("missing-body")
      const bytes = await bounded(response.body,budget.stream_bytes,signal,n=>{round.receivedBytes=n})
      state.stage = "stream-utf8"
      let decoded
      try { decoded = new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(bytes) }
      catch { deny("invalid-stream-encoding") }
      state.stage = "stream-validation"
      const verified = verifyToolStream(decoded,
        model,state.requests===1?allowed:new Set(),history,{...budget,responseSnapshot:knownResponseSnapshot(model)},round)
      state.stage = "usage-validation"
      if (!verified.usage) deny("missing-usage")
      if (verified.usage.output > 4096) deny("reported-output-limit")
      state.stage = "tool-contract"
      if (state.requests === 1) {
        if (verified.calls.size !== 1) deny("expected-single-read")
        for (const [id,call] of verified.calls) {
          if (call.name !== spec.tool) deny("read-scope")
          round.readCheck = fixtureArgsCheck(call.args,fixture)
          if (round.readCheck !== null) deny("read-scope")
          history.set(id,call)
        }
        state.calls = 1
        // Preserve verified reasoning continuity without accepting any
        // model-supplied command or arbitrary local transcript.
        priorOutput = verified.output.filter(item => item.type === "reasoning" || item.type === "function_call")
      } else {
        if (verified.calls.size) deny("unexpected-final-tool")
        finalText = verified.output.filter(item=>item.type==="message").flatMap(item=>item.content)
          .filter(part=>part?.type==="output_text").map(part=>part.text).join("").trim()
        if (finalText !== marker) deny("marker-mismatch")
        state.answer = finalText
        state.completed = true
      }
      state.usage = {input:(state.usage?.input??0)+verified.usage.input,output:(state.usage?.output??0)+verified.usage.output}
      round.validation = "complete"
      state.stage = "stream-spool"
      fd = privateSpool(spoolDirectory)
      writeSpool(fd,bytes)
      const replay = replaySpool(fd,bytes.length,signal,{
        metrics:round,
        set streamCheck(value) { round.check=value; state.check=value },
      })
      fd = undefined
      state.stage = "sdk-replay"
      return new Response(replay,{status:200,headers:{"content-type":"text/event-stream"}})
    } catch (error) {
      failed = true
      // Only fixed local diagnostic codes, never arbitrary exception text,
      // headers, provider event content, or model output.
      state.check = signal?.aborted ? (signal.reason?.name === "TimeoutError" ? "deadline" : "cancelled")
        : error instanceof ProbeRejected || error instanceof ContractRejected || error instanceof StreamRejection
          ? error.message : "operation-failed"
      if (round) {
        round.check=state.check
        if (round.validation !== "complete") round.validation="failed"
      }
      throw new Error("Native OAuth read probe failed at " + state.stage)
    } finally {
      if (fd !== undefined) closeSpool(fd)
      busy = false
    }
  }
  return {state,fetch,close(){cancelled.abort()}}
}
