import { Database } from "bun:sqlite"
import { mkdtempSync, rmSync } from "node:fs"
import { join } from "node:path"
import { strict as assert } from "node:assert"
import { OpenCode, AbsolutePath, Location, Model, Provider, Workspace } from "@opencode/sdk/effect"
import { makeMemoryDriver } from "@opencode/core/environment/index"
import { DateTime, Effect, Layer, Schema } from "effect"
import { SystemPart, ToolDefinition } from "@opencode/ai/effect"
import { OpenAIChat } from "@opencode/ai/protocols"
import { App } from "@opencode/core/app"
import { PluginHooks } from "@opencode/core/plugin/hooks"
import { Project } from "@opencode/core/project"
import { SessionModelRequest } from "@opencode/core/session/model-request"
import { SessionModelTransport } from "@opencode/core/session/model-transport"
import { SessionRunnerModel } from "@opencode/core/session/runner/model"
import { Session as SessionSchema } from "@opencode/schema/session"
import { Money } from "@opencode/schema/money"
import { registerIdentityHooks } from "../implementacion/supervisor/task_identity"
import { renderIdentity, prepareRequest, renderResponseIdentity } from "../implementacion/supervisor/task_request_policy.mjs"
import { AppNodeBuilder } from "@opencode/core/effect/app-node-builder"
import { Location as CoreLocation } from "@opencode/core/location"
import { Tool } from "@opencode/core/tool"
import { SessionCompaction } from "@opencode/core/session/compaction"
import { Agent } from "@opencode/core/agent"
import { Session } from "@opencode/core/session"
import { SessionMessage } from "@opencode/core/session/message"
import { createTaskHost, inspectCodeModeCatalog, nativeModelFacts, nativeSessionFacts, supervisedCompactionOverride, inertNativeComposerOverride } from "../implementacion/supervisor/task_sdk"

const home = mkdtempSync("/tmp/cli-open-sdk-admission-")
const path = join(home, "native.sqlite")
const options = {
  database: { path },
  config: {
    directory: home, project: false, claude: false,
    content: JSON.stringify({ permissions: [{ action: "*", resource: "*", effect: "deny" }] }),
  },
  models: { fetch: false },
  fs: { filewatcher: false, fff: false },
  fetch: async () => { throw new Error("network is disabled for the synthetic fixture") },
}
const driver = {
  create: () => Effect.succeed({ binding: {} }),
  connect: () => Effect.succeed(makeMemoryDriver()),
  suspendForIdle: () => Effect.void,
  destroy: () => Effect.void,
}

try {
  const id = await Effect.runPromise(Effect.scoped(Effect.gen(function* () {
    const host = yield* OpenCode.create(options)
    const session = yield* host.sessions.create({
      location: Location.Ref.make({ directory: AbsolutePath.make(home) }),
    })
    return session.id
  })))
  using db = new Database(path, { strict: true })
  const suspended = db.query("SELECT time_suspended, resume_attempts FROM session_v2 WHERE id = ?")
  // Seed an exhausted native claim. The real startup sweep will terminalize
  // it without invoking a model or tool.
  db.run("UPDATE session_v2 SET time_suspended = ?, resume_attempts = 10 WHERE id = ?", [Date.now(), id])
  const claim = suspended.get(id)
  assert.ok(claim)

  await assert.rejects(Effect.runPromise(Effect.scoped(createTaskHost(options, "owned", driver, ({ get }) =>
    Effect.gen(function* () {
      assert.equal((yield* get({ sessionID: id })).id, id)
      yield* Effect.sleep("150 millis")
      assert.deepEqual(suspended.get(id), claim)
      return yield* Effect.fail(new Error("task policy rejected"))
    }),
  ))), /task policy rejected/)
  assert.deepEqual(suspended.get(id), claim)

  const interrupted = await Effect.runPromise(Effect.scoped(
    createTaskHost(options, "owned", driver, () => Effect.interrupt).pipe(Effect.exit),
  ))
  assert.equal(interrupted._tag, "Failure")
  assert.deepEqual(suspended.get(id), claim)

  await Effect.runPromise(Effect.scoped(Effect.gen(function* () {
    yield* createTaskHost(options, "owned", driver, () => Effect.sync(() => {
      assert.deepEqual(suspended.get(id), claim)
    }))
    for (let attempt = 0; attempt < 100; attempt++) {
      if ((suspended.get(id) as { time_suspended: number | null }).time_suspended === null) return
      yield* Effect.sleep("20 millis")
    }
    throw new Error("native recovery did not run after admission")
  })))
  console.log("PASS native SDK startup recovery waits for task admission")
} finally {
  rmSync(home, { recursive: true, force: true })
}


// Real native inbox persistence across independent SDK instances. No resume,
 // prompt or provider request is authorized by this fixture.
const continuityHome = mkdtempSync("/tmp/cli-open-native-continuity-")
try {
  const continuityOptions = {...options, database:{path:join(continuityHome,"native.sqlite")},
    config:{...options.config,directory:continuityHome}}
  const binding = await Effect.runPromise(Effect.scoped(Effect.gen(function* () {
    const host = yield* createTaskHost(continuityOptions, "owned", driver, () => Effect.void, false)
    const session = yield* host.sessions.create({
      location:Location.Ref.make({directory:AbsolutePath.make(continuityHome)}),
    })
    const item = yield* host.sessions.synthetic({sessionID:session.id,text:"Synthetic inert context",
      resume:false,delivery:"queue"})
    return {sessionID:session.id,inboxID:item.id}
  })))
  await Effect.runPromise(Effect.scoped(Effect.gen(function* () {
    const host = yield* createTaskHost(continuityOptions, "owned", driver, () => Effect.void, false)
    const session = yield* host.sessions.get({sessionID:binding.sessionID})
    assert.equal(session.id,binding.sessionID)
    const inbox = yield* host.sessions.inbox.list({sessionID:binding.sessionID})
    assert.equal(inbox.length,1)
    assert.equal(inbox[0].id,binding.inboxID)
    assert.equal(inbox[0].type,"synthetic")
    if (inbox[0].type !== "synthetic") throw new Error("wrong inbox type")
    assert.equal(inbox[0].payload.text,"Synthetic inert context")
    yield* host.sessions.inbox.cancel(binding)
    assert.equal((yield* host.sessions.inbox.list({sessionID:binding.sessionID})).length,0)
  })))
  console.log("PASS native inert session and inbox persistence across SDK restarts; cancellation; zero inference")
} finally {rmSync(continuityHome,{recursive:true,force:true})}

// Exercise the same session.prompt HTTP API the original TUI uses,
// not a custom textarea or a synthetic-only message. No provider is called.
const composerHome = mkdtempSync("/tmp/cli-open-native-composer-")
try {
  let dispatches = 0
  const workspaceID = Workspace.ID.make("wrk_cli_open_composer")
  const composerDriver = {
    create: ({workspaceID:requested}:{workspaceID:string}) => requested === workspaceID
      ? Effect.succeed({binding:{workspaceID}}) : Effect.die("unexpected composer workspace"),
    connect: ({workspaceID:requested,binding}:{workspaceID:string;binding:Record<string,unknown>}) =>
      requested === workspaceID && binding.workspaceID === workspaceID
        ? Effect.gen(function* () {
            const memory = makeMemoryDriver()
            yield* memory.overrides.mkdir(composerHome).pipe(Effect.orDie)
            return memory
          }) : Effect.die("unexpected composer workspace binding"),
    suspendForIdle: () => Effect.void,
    destroy: () => Effect.void,
  }
  const composerOptions = {...options, database:{path:join(composerHome,"native.sqlite")},
    config:{...options.config,directory:composerHome,content:JSON.stringify({
      permissions:[{action:"*",resource:"*",effect:"deny"}],
      model:"fixture/fixture",
      providers:{fixture:{
        package:"@opencode/ai/providers/openai-compatible",
        settings:{baseURL:"https://fixture.invalid/v1",apiKey:"synthetic-fixture"},
        models:{fixture:{limit:{context:16000,output:512}},other:{limit:{context:16000,output:512}}},
      }},
    })},
    // This logger is confined to the synthetic, credential-free fixture.
    log:{level:"warn" as const,emit:(entry:unknown)=>console.error("D079 composer:",entry)},
    fetch:async () => {dispatches++; throw new Error("provider dispatch forbidden")}}
  const id = Session.ID.make("ses_cli_open_composer")
  const model = Model.Ref.make({providerID:Provider.ID.make("fixture"),id:Model.ID.make("fixture")})
  const otherModel = Model.Ref.make({providerID:Provider.ID.make("fixture"),id:Model.ID.make("other")})
  const text = "Explain this synthetic project."
  const inboxID = await Effect.runPromise(Effect.scoped(Effect.gen(function* () {
    const host = yield* createTaskHost(composerOptions, "owned", composerDriver, () => Effect.void, false,
      [inertNativeComposerOverride({sessionID:id,model,text})])
    // Bind the session explicitly: a plain directory uses the host filesystem
    // and never invokes the registered memory workspace driver.
    yield* host.workspace.create({id:workspaceID,provider:"owned"})
    yield* host.sessions.create({id,model:otherModel,
      location:Location.Ref.make({directory:AbsolutePath.make(composerHome),workspaceID})})
    const initial = yield* host.sessions.get({sessionID:id})
    assert.equal(initial.location.workspaceID,workspaceID)
    assert.equal(initial.model?.id,otherModel.id)
    assert.equal(initial.model?.providerID,otherModel.providerID)
    const reject = (input: Parameters<typeof host.sessions.prompt>[0]) =>
      host.sessions.prompt(input).pipe(Effect.exit)
    assert.equal((yield* reject({sessionID:id,text}))._tag,"Failure")
    yield* host.sessions.switchModel({sessionID:id,model})
    const selected = yield* host.sessions.get({sessionID:id})
    assert.equal(selected.model?.id,model.id)
    assert.equal(selected.model?.providerID,model.providerID)
    assert.equal(selected.model?.variant,"default")
    assert.equal(model.variant,undefined)
    // Non-default variants must still be rejected; switching back must
    // preserve the single unused grant.
    const high = Model.Ref.parse("fixture/fixture#high")
    yield* host.sessions.switchModel({sessionID:id,model:high})
    assert.equal((yield* host.sessions.get({sessionID:id})).model?.variant,"high")
    assert.equal((yield* reject({sessionID:id,text}))._tag,"Failure")
    assert.equal((yield* host.sessions.inbox.list({sessionID:id})).length,0)
    yield* host.sessions.switchModel({sessionID:id,model})
    assert.equal((yield* host.sessions.get({sessionID:id})).model?.variant,"default")
    assert.equal((yield* reject({sessionID:id,text:"Different text"}))._tag,"Failure")
    assert.equal((yield* reject({sessionID:id,text,metadata:{untrusted:true}}))._tag,"Failure")
    assert.equal((yield* host.sessions.synthetic({sessionID:id,text:"Unapproved wake"}).pipe(Effect.exit))._tag,"Failure")
    assert.equal((yield* host.sessions.inbox.list({sessionID:id})).length,0)
    const item = yield* host.sessions.prompt({sessionID:id,text})
    assert.equal(item.type,"user")
    assert.equal(item.payload.text,text)
    const inbox = yield* host.sessions.inbox.list({sessionID:id})
    assert.equal(inbox.length,1)
    assert.equal(inbox[0].id,item.id)
    assert.equal((yield* reject({sessionID:id,text}))._tag,"Failure")
    assert.equal(dispatches,0)
    return item.id
  })))
  await Effect.runPromise(Effect.scoped(Effect.gen(function* () {
    const host = yield* createTaskHost(composerOptions,"owned",composerDriver,()=>Effect.void,false)
    const inbox = yield* host.sessions.inbox.list({sessionID:id})
    assert.equal(inbox.length,1)
    assert.equal(inbox[0].id,inboxID)
    yield* host.sessions.inbox.cancel({sessionID:id,inboxID})
    assert.equal((yield* host.sessions.inbox.list({sessionID:id})).length,0)
    assert.equal(dispatches,0)
  })))
  console.log("PASS original native composer endpoint: exact grant, model binding, inert durable admission, duplicate denial and cancellation; zero provider calls")
} finally {rmSync(composerHome,{recursive:true,force:true})}

const compactionNode = AppNodeBuilder.build(SessionCompaction.node, [
  CoreLocation.node.replace(CoreLocation.boundNode({directory:AbsolutePath.make("/tmp")})),
  supervisedCompactionOverride(),
])
await Effect.runPromise(Effect.scoped(Effect.gen(function* () {
  const compaction = yield* SessionCompaction.Service
  // Native precompute must return before loading context or a model.
  yield* compaction.precompute(Effect.die("speculative context load must not occur"))
}).pipe(Effect.provide(compactionNode))))
console.log("PASS supervised native compaction disables background precompute; no inference")

// Qualify the native no-model, no-fetch execution API. Do not add this
// capability to the production agent until nested permissions, persistence,
// and a shared task budget are qualified.
const codeModeNode = AppNodeBuilder.build(Tool.node, [
  CoreLocation.node.replace(CoreLocation.boundNode({ directory: AbsolutePath.make("/tmp") })),
])
await Effect.runPromise(Effect.scoped(Effect.gen(function* () {
  const tools = yield* Tool.Service
  let reads = 0, hidden = 0
  yield* tools.transform(editor => {
    editor.add({
      name: "fixture_read",
      description: "Read synthetic data only",
      input: Schema.Struct({ key: Schema.String }),
      output: Schema.String,
      execute: ({ key }) => Effect.sync(() => { reads++; return { output: key === "allowed" ? "marker" : "" } }),
    })
    editor.add({
      name: "fixture_hidden",
      description: "Never authorized in this fixture",
      input: Schema.Struct({}),
      output: Schema.String,
      execute: () => Effect.sync(() => { hidden++; return { output: "unselected" } }),
    })
  })
  const context = {
    sessionID: Session.ID.make("ses_codemode_fixture"),
    agent: Agent.ID.make("build"),
    messageID: SessionMessage.ID.create(),
    progress: () => Effect.void,
  }
  const permissions = [
    { action: "*", resource: "*", effect: "deny" as const },
    { action: "execute", resource: "*", effect: "allow" as const },
    { action: "fixture_read", resource: "*", effect: "allow" as const },
  ]
  const common = {
    tools: ["fixture_read", "fixture_hidden"], bindings: { selected: "allowed" },
    permissions, context, limits: { timeoutMs: 1000, maxToolCalls: 2, maxOutputBytes: 1024 },
  }
  const result = yield* tools.check({ ...common, code: "return await tools.fixture_read({key: selected})" })
  assert.equal(result.ok, true)
  if (!result.ok) throw new Error("native Code Mode read rejected")
  assert.equal(result.value, "marker")
  assert.equal(result.toolCalls.length, 1)
  assert.equal(reads, 1)
  const denied = yield* tools.check({ ...common, code: "return await tools.fixture_hidden({})" })
  assert.equal(denied.ok, false)
  assert.equal(hidden, 0)
  const omitted = yield* tools.check({ ...common, tools: [], code: "return await tools.fixture_read({key: selected})" })
  assert.equal(omitted.ok, false)
  assert.equal(reads, 1)
  const exhausted = yield* tools.check({
    ...common, limits: { ...common.limits, maxToolCalls: 1 },
    code: "await tools.fixture_read({key: selected}); return await tools.fixture_read({key: selected})",
  })
  assert.equal(exhausted.ok, false)
  if (exhausted.ok) throw new Error("nested call budget was not enforced")
  assert.equal(exhausted.error.kind, "ToolCallLimitExceeded")
  assert.equal(reads, 2)
  const disabled = yield* tools.check({
    ...common, permissions: [{ action: "*", resource: "*", effect: "deny" as const }],
    code: "return await tools.fixture_read({key: selected})",
  })
  assert.equal(disabled.ok, false)
  assert.equal(reads, 2)
  const network = yield* tools.check({ ...common, code: "return typeof fetch" })
  assert.equal(network.ok, true)
  if (!network.ok) throw new Error("native Code Mode global probe failed")
  assert.equal(network.value, "undefined")
  assert.equal(hidden, 0)
  const timed = yield* tools.check({
    ...common, limits: { ...common.limits, timeoutMs: 20 }, code: "while (true) {}",
  })
  assert.equal(timed.ok, false)
  if (timed.ok) throw new Error("Code Mode time limit was not enforced")
  assert.equal(timed.error.kind, "TimeoutExceeded")
  const oversized = yield* tools.check({
    ...common, limits: { ...common.limits, maxOutputBytes: 16 },
    bindings: { payload: "fixture data ".repeat(30) }, code: "return payload",
  })
  assert.equal(oversized.ok, true)
  if (!oversized.ok) throw new Error("Code Mode output probe failed")
  assert.equal(typeof oversized.value, "string")
  assert.match(String(oversized.value), /result truncated/)

  // Inspect the real native catalog under two synthetic permission sets.
  // No execution is added and no catalog text or schemas leave the adapter.
  const activeSnapshot = yield* tools.snapshot(permissions)
  const catalog = inspectCodeModeCatalog(activeSnapshot)
  assert.equal(catalog.status, "observed")
  if (catalog.status !== "observed") throw new Error("native catalog missing")
  assert.equal(catalog.total, 1)
  assert(catalog.listed <= catalog.total)
  assert(!JSON.stringify(catalog).includes("fixture_hidden"))
  const snapshot = yield* tools.snapshot([
    ...permissions, { action: "execute", resource: "*", effect: "deny" },
  ])
  assert.deepEqual(inspectCodeModeCatalog(snapshot), {status:"not-present"})
  const keys = ["allowed", "missing"]
  const started = performance.now()
  const individual = []
  for (const [index, key] of keys.entries()) {
    const item = yield* snapshot.execute({
      ...context, call: { id: "fixture_" + index, name: "fixture_read", input: { key } },
    })
    individual.push(item.output)
  }
  const individualMs = performance.now() - started
  const bundledStarted = performance.now()
  const bundled = yield* tools.check({
    ...common, bindings: { keys },
    code: "return [await tools.fixture_read({key: keys[0]}), await tools.fixture_read({key: keys[1]})]",
  })
  if (!bundled.ok) throw new Error("Code Mode comparison failed")
  assert.deepEqual(individual, ["marker", ""])
  assert.deepEqual(bundled.value, individual)
  assert.equal(bundled.toolCalls.length, keys.length)
  console.log(JSON.stringify({ workload: "matched-native-tool-results",
    individual_ms: individualMs, bundled_ms: performance.now() - bundledStarted,
    result_json_bytes: new TextEncoder().encode(JSON.stringify(individual)).length,
    calls_per_path: keys.length, provider_requests: 0 }))
}).pipe(Effect.provide(codeModeNode))))
console.log("PASS native Code Mode check: tool selection, denial, nested call, time and output limits, and absent fetch (no model)")

// Exercise the actual pinned request preparation service, not a mock hook
// callback. This is a no-provider fixture; the existing task/Responses
// fixtures separately verify the actual dispatched synthetic wire body.
const hookNode = AppNodeBuilder.build(PluginHooks.node, [
  CoreLocation.node.replace(CoreLocation.boundNode({ directory: AbsolutePath.make("/tmp") })),
])
const fixtureIdentity = [
  "[CLI_OPEN supervisor context]", "Agent ID: CLI_OPEN",
  "Tools exposed by the supervisor: read.", "Authority: operator approves.",
].join("\n")
const counts = {context:0,compaction:0,generate:0}
const session = SessionSchema.Info.make({
  id: SessionSchema.ID.make("ses_cli_open_identity"),
  projectID: Project.ID.global,
  cost: Money.USD.zero,
  tokens: {input:0,output:0,reasoning:0,cache:{read:0,write:0}},
  time: {created:DateTime.makeUnsafe(0),updated:DateTime.makeUnsafe(0)},
  location: CoreLocation.Ref.make({directory:AbsolutePath.make("/tmp")}),
})
const sessionFacts = nativeSessionFacts(session)
assert.equal(sessionFacts.billing_verified, false)
assert.equal(sessionFacts.includes_children, false)
assert.equal(sessionFacts.tokens.input, 0)
assert(!JSON.stringify(sessionFacts).includes("ses_cli_open_identity"))
const modelFacts = nativeModelFacts({
  id:"fixture",modelID:"fixture-upstream",capabilities:{tools:true},
  variants:[{id:"low"},{id:"high"},{id:"low"}],limit:{context:16000,output:512},
})
assert.deepEqual(modelFacts.native_catalog, {
  context_tokens:16000,input_tokens:null,output_tokens:512,tools_advertised:true,
  variants:["low","high"],entitlement_verified:false,variants_activated:false,
})
const model = SessionRunnerModel.resolved(OpenAIChat.route.model({id:"fixture",provider:"fixture"}), {
  capabilities:{tools:true,input:["text"],output:["text"]},
  cost:[],limit:{context:16000,output:512},
})
const transport = SessionModelTransport.Service.of({
  bind: () => ({execute:() => Effect.die("unused WebSocket execution")}),
  close: () => Effect.void,
  closeAll: Effect.void,
})
await Effect.runPromise(Effect.scoped(Effect.gen(function* () {
  const hooks = yield* PluginHooks.Service
  yield* registerIdentityHooks((kind, callback) => hooks.register("session", kind, callback),
    {identity:fixtureIdentity, allowedTools:["read"]}, counts)
  const requests = yield* SessionModelRequest.Service.pipe(
    Effect.provide(SessionModelRequest.layer),
    Effect.provide(App.layer()),
    Effect.provideService(SessionModelTransport.Service, transport),
  )
  const read = new ToolDefinition({name:"read",description:"Read synthetic data",inputSchema:{type:"object"}})
  const hidden = new ToolDefinition({name:"fixture_hidden",description:"Not selected",inputSchema:{type:"object"}})
  const stale = renderIdentity(fixtureIdentity, ["read","fixture_hidden"])
  const user = {role:"user",content:"User marker data: "+stale}
  for (const kind of ["primary","compaction","generate"] as const) {
    const prepared = yield* requests[kind]({
      session,agent:Agent.ID.make("build"),model,
      system:[SystemPart.make("base"),SystemPart.make(stale),SystemPart.make(stale)],
      messages:[],
      tools:{definitions:[read,hidden],execute:() => Effect.die("unused tool execution")},
    })
    const system = prepared.request.system.map(part => part.text)
    assert.deepEqual(system, ["base", renderIdentity(fixtureIdentity, ["read"])])
    // Hook itself has no tool authority: the provider guard still scopes schemas.
    assert.equal(prepared.request.tools.length,2)
    const chat = prepareRequest({messages:[{role:"system",content:system.join("\n")},user],
      tools:[{type:"function",function:{name:"read"}},{type:"function",function:{name:"fixture_hidden"}}]},
      {identity:fixtureIdentity,allowedTools:["read"]}).body
    assert.equal(chat.messages.filter(m => m.role==="system" && m.content.includes("[CLI_OPEN supervisor context]")).length,1)
    assert.deepEqual(chat.messages.at(-1),user)
    const response = renderResponseIdentity({input:[
      {type:"message",role:"developer",content:system.join("\n")},
      {type:"message",...user},
    ]}, fixtureIdentity, ["read"])
    assert.equal(response.input[0].content.split("[CLI_OPEN supervisor context]").length-1,1)
    assert.deepEqual(response.input[1],{type:"message",...user})
  }
  assert.deepEqual(counts,{context:1,compaction:1,generate:1})
}).pipe(Effect.provide(hookNode))))
console.log("PASS native request preparation: context, compaction, generate share one identity; no provider")

// Run the same native session and guarded HTTPS request projection against an
// injected deterministic Responses stream. No real credentials or network.
const probeHome=mkdtempSync("/tmp/cli-open-oauth-read-fixture-")
try {
  const {nativeReadProbe}=await import("../implementacion/supervisor/oauth_read_probe")
  const marker="cli-open-probe-"+"b".repeat(32)
  let sends=0
  const result=await Effect.runPromise(nativeReadProbe({
    database:join(probeHome,"native.sqlite"),directory:probeHome,state:probeHome,model:"fixture",seconds:25,
  },{marker,send:async(url,init)=>{
    assert.equal(String(url),"https://api.openai.com/v1/responses")
    assert.equal(init?.redirect,"error")
    const body=JSON.parse(String(init?.body))
    sends++
    const identity={id:"resp_"+sends,model:"fixture",output:[]}
    const first=sends===1
    assert(sends<=2)
    assert.equal(body.store,false)
    assert.deepEqual(body.tools.map((t:{name:string})=>t.name),first?["read"]:[])
    assert.equal(body.tool_choice,first?"auto":"none")
    if(first) {
      assert(!JSON.stringify(body).includes(marker))
      const schema=body.tools[0].parameters
      assert.deepEqual(schema.properties.path.enum,["input.txt"])
      assert.deepEqual(schema.properties.offset.enum,[1,null])
      assert.equal(schema.properties.limit.minimum,1)
      assert.equal(schema.properties.limit.maximum,2000)
      assert.equal(schema.additionalProperties,false)
    } else assert.equal(body.input.at(-1).output,marker)
    const item=first?{type:"function_call",id:"fc_read",call_id:"call_read",name:"read",arguments:JSON.stringify({path:"input.txt",offset:1,limit:1})}
      :{type:"message",id:"msg_final",role:"assistant",content:[{type:"output_text",text:marker,annotations:[]}]}
    const events=[{type:"response.created",response:identity},
      {type:"response.output_item.added",output_index:0,item:first?{...item,arguments:""}:{...item,content:[]}},
      ...(first?[{type:"response.function_call_arguments.delta",item_id:item.id,output_index:0,delta:item.arguments},
        {type:"response.function_call_arguments.done",item_id:item.id,output_index:0,arguments:item.arguments}]
        :[{type:"response.output_text.delta",item_id:item.id,output_index:0,content_index:0,delta:marker}]),
      {type:"response.output_item.done",output_index:0,item},
      {type:"response.completed",response:{...identity,status:"completed",output:[item],usage:{input_tokens:13,output_tokens:7,total_tokens:20}}}]
    return new Response(events.map(e=>"data: "+JSON.stringify(e)+"\n\n").join(""),{headers:{"content-type":"text/event-stream"}})
  }}))
  assert.equal(sends,2)
  assert.equal(result.account_backed,false)
  assert.equal(result.native_session,true)
  assert.equal(result.tool_calls,1)
  assert.equal(result.marker_verified,true)
  assert.equal(result.cleanup,"complete")
  console.log("PASS native synthetic read with guarded OAuth-shaped projection; zero account inference")
} finally { rmSync(probeHome,{recursive:true,force:true}) }

// N14: actual pinned native Session with a synthetic Responses provider.
// The wire is intercepted in-process, never sent to a real account.
const n14Home=mkdtempSync("/tmp/cli-open-n14-text-fixture-")
try {
  const {createAccountConversation}=await import("../implementacion/supervisor/account_conversation.mjs")
  let sends=0
  const reservations:number[]=[], settlements:number[]=[]
  const gate=createAccountConversation({model:"fixture",deadline:Date.now()+30000,requestLimit:2,outputLimit:4096,
    spoolDirectory:n14Home,requireNativeConfirmation:true,
    reserve:(round:number)=>reservations.push(round),record:(round:number)=>settlements.push(round),
    send:async(url:string,init:RequestInit)=>{
      assert.equal(url,"https://api.openai.com/v1/responses")
      const body=JSON.parse(String(init.body))
      assert.equal(body.model,"fixture");assert.equal(body.store,false)
      assert(!body.tools?.length);assert.equal(init.redirect,"error")
      const n=++sends
      assert(n<=2)
      assert.equal(body.input.at(-1).content,n===1?"First synthetic question.":"Second synthetic question.")
      if(n===2)assert.equal(body.input[1].content,"fixture answer 1")
      const identity={id:"resp_"+n,model:"fixture",output:[]}
      const answer="fixture answer "+n
      const item={type:"message",id:"msg_"+n,role:"assistant",content:[{type:"output_text",text:answer,annotations:[]}]}
      const events=[{type:"response.created",response:identity},
        {type:"response.output_item.added",output_index:0,item:{...item,content:[]}},
        {type:"response.output_text.delta",item_id:item.id,output_index:0,content_index:0,delta:answer},
        {type:"response.output_item.done",output_index:0,item},
        {type:"response.completed",response:{...identity,status:"completed",output:[item],usage:{input_tokens:13,output_tokens:7,total_tokens:20}}}]
      return new Response(events.map(e=>"data: "+JSON.stringify(e)+"\n\n").join(""),{headers:{"content-type":"text/event-stream"}})
    }})
  try {
    await Effect.runPromise(Effect.scoped(Effect.gen(function*(){
      const workspaceID=Workspace.ID.make("wrk_n14fixture")
      const permissions=[{action:"*",resource:"*",effect:"deny" as const}]
      const host=yield* createTaskHost({
        database:{path:join(n14Home,"native.sqlite")},
        config:{directory:n14Home,project:false,claude:false,content:JSON.stringify({
          model:"supervised/fixture",permissions,providers:{supervised:{package:"@opencode/ai/providers/openai",
            settings:{baseURL:"https://api.openai.com/v1",transport:"http",apiKey:"synthetic-fixture"},
            models:{fixture:{capabilities:{tools:false},limit:{context:16000,output:512},settings:{store:false}}}}}
        })},
        models:{fetch:false},fs:{filewatcher:false,fff:false},log:{level:"fatal",emit:()=>{}},
        fetch:(input,init)=>gate.fetch(input,init),
      },"n14-memory",driver,()=>Effect.void,false,[supervisedCompactionOverride()])
      yield* host.workspace.create({id:workspaceID,provider:"n14-memory"})
      const location=Location.Ref.make({directory:AbsolutePath.make(n14Home),workspaceID})
      const model=Model.Ref.make({providerID:Provider.ID.make("supervised"),id:Model.ID.make("fixture")})
      const session=yield* host.sessions.create({location,model})
      for(const prompt of ["First synthetic question.","Second synthetic question."]){
        gate.admit(prompt)
        yield* host.sessions.prompt({sessionID:session.id,model,text:prompt})
        yield* host.experimental.session.wait({sessionID:session.id})
        const current=yield* host.sessions.get({sessionID:session.id})
        const history=yield* host.message.list({sessionID:session.id,order:"desc"})
        gate.confirmNative(current.outcome,history.data)
      }
      const status=gate.close()
      assert.equal(status.blocked,false);assert.equal(status.nativeConfirmedTurns,2)
      assert.deepEqual(reservations,[1,2]);assert.deepEqual(settlements,[1,2])
      yield* host.sessions.remove({sessionID:session.id})
      yield* host.workspace.destroy({workspaceID})
    })))
    assert.equal(sends,2)
    console.log("PASS N14 native text Session and verified replay reconciliation; zero real account inference")
  }finally{gate.close()}
}finally{rmSync(n14Home,{recursive:true,force:true})}
