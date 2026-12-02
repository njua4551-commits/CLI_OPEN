// Pinned native SDK host for the experimental text-only composer.
// No second agent loop. Only the native session engine may submit model work.
import { join } from "node:path"
import { pathToFileURL } from "node:url"
import { timingSafeEqual, randomBytes } from "node:crypto"
import { AbsolutePath, Location, Model, Provider, Session, Workspace } from "@opencode/sdk/effect"
import { Session as NativeSession } from "@opencode/core/session"
import { SessionRestart } from "@opencode/core/session/execution/restart"
import { makeMemoryDriver } from "@opencode/core/environment/index"
import { Effect, Layer } from "effect"
import { supervisedCompactionOverride } from "./task_sdk"

const required = (name:string) => {
  const value = process.env[name]
  if (!value) throw new Error("Missing interactive host setting: " + name)
  return value
}
const directory = required("CLI_OPEN_INTERACTIVE_DIRECTORY")
const state = required("CLI_OPEN_INTERACTIVE_DATABASE")
const sdk = required("CLI_OPEN_INTERACTIVE_SDK")
const modelID = required("CLI_OPEN_INTERACTIVE_MODEL")
const sessionID = Session.ID.make(required("CLI_OPEN_INTERACTIVE_SESSION"))
const workspaceID = Workspace.ID.make(required("CLI_OPEN_INTERACTIVE_WORKSPACE"))
const bearer = required("CLI_OPEN_INTERACTIVE_BEARER")
// The native catalog gets a non-authoritative placeholder. Only the trusted
// transport injects the real gateway lease; it never enters native config.
const providerKey = "cli-open-native-placeholder"
const password = required("CLI_OPEN_INTERACTIVE_PASSWORD")
const port = Number(required("CLI_OPEN_INTERACTIVE_GATEWAY"))
if (!Number.isInteger(port) || port < 1 || port > 65535) throw new Error("Invalid gateway port")
const endpoint = "http://127.0.0.1:" + port + "/v1/chat/completions"
const providerID = Provider.ID.make("cli-open-local")
const model = Model.Ref.make({providerID,id:Model.ID.make(modelID)})
const modelMatches = (value:typeof model|undefined) => value?.providerID===model.providerID &&
  value?.id===model.id && (value?.variant??"default")==="default"
const limit = Number(required("CLI_OPEN_INTERACTIVE_OUTPUT"))
const contextLimit = Number(required("CLI_OPEN_INTERACTIVE_CONTEXT"))
if (!Number.isInteger(limit) || limit<1 || !Number.isInteger(contextLimit) || contextLimit<=limit)
  throw new Error("Invalid model limits")
const auth = "Basic " + Buffer.from("opencode:"+password).toString("base64")
const equal = (actual:string|null,expected:string) => {
  if (!actual) return false
  const a = Buffer.from(actual), b = Buffer.from(expected)
  return a.length===b.length && timingSafeEqual(a,b)
}
const deny = () => Effect.die(new Error("Interactive native session policy denied this operation"))
let admitted = false, accepting = false
const ids = new Set<string>()
const sessionOverride = NativeSession.node.replace(NativeSession.node.mapLayer(nativeLayer =>
  Layer.effect(NativeSession.Service, Effect.gen(function* () {
    const native = yield* NativeSession.Service
    return NativeSession.Service.of({
      ...native,
      prompt:(input,onAccepted)=>Effect.gen(function* () {
        if (accepting || input.sessionID!==sessionID || !input.text.trim() ||
            Buffer.byteLength(input.text,"utf8")>4096 || input.files?.length ||
            input.agents?.length || input.skills?.length || input.metadata!==undefined ||
            input.resume===false || (input.id && ids.has(input.id))) return yield* deny()
        accepting=true
        try {
          const owner=yield* native.get(sessionID)
          if (!modelMatches(owner.model) || owner.parentID!==undefined ||
              owner.location.workspaceID!==workspaceID || owner.location.directory!==directory ||
              (yield* native.active).has(sessionID) || (yield* native.inbox(sessionID)).length!==0)
            return yield* deny()
          if (input.id) ids.add(input.id)
          admitted=true
          return yield* native.prompt({...input,resume:true,delivery:"queue"},onAccepted)
        } finally { accepting=false }
      }),
      switchModel:input=>input.sessionID===sessionID && modelMatches(input.model)
        ? native.switchModel(input) : deny(),
      switchAgent:input=>input.sessionID===sessionID && input.agent==="build"
        ? native.switchAgent(input) : deny(),
      synthetic:deny, command:deny, shell:deny, skill:deny, compact:deny, generate:deny,
      background:deny, resume:deny, steerInbox:deny, queueInbox:deny, fork:deny, move:deny,
      setPermissions:deny,
      interrupt:(id)=>id===sessionID ? native.interrupt(id,{resume:false}) : deny(),
    })
  })).pipe(Layer.provide(nativeLayer)),
))
const restart = SessionRestart.node.replace(SessionRestart.node.mapLayer(nativeLayer=>
  Layer.effect(SessionRestart.Service,Effect.gen(function*(){
    const native=yield* SessionRestart.Service
    return SessionRestart.Service.of({...native,resumeSuspendedSessions:Effect.void})
  })).pipe(Layer.provide(nativeLayer)),
))
const driver = {
  create:({workspaceID:requested}:{workspaceID:string})=>requested===workspaceID
    ? Effect.succeed({binding:{workspaceID}}):deny(),
  connect:({workspaceID:requested,binding}:{workspaceID:string;binding:Record<string,unknown>})=>
    requested===workspaceID && binding.workspaceID===workspaceID ? Effect.gen(function*(){
      const memory=makeMemoryDriver()
      yield* memory.overrides.mkdir(directory).pipe(Effect.orDie)
      return memory
    }):deny(),
  suspendForIdle:()=>Effect.void,
  destroy:()=>Effect.void,
}
// The exact SDK revision exposes this internal embedded HTTP host. The
// adapter is intentionally tied to the pin and must be requalified on upgrade.
const {EmbeddedHost} = await import(pathToFileURL(join(sdk,"src/internal/host.ts")).href)
let host:any
// Embedded OpenCode does not have the normal server password/session auth.
// Reuse the pinned native single-use pairing code service, but never grant a
// paired observer the owner's HTTP password or the model gateway credential.
const pairEnabled = process.env.CLI_OPEN_INTERACTIVE_PAIR_OBSERVER === "1"
const pairing = pairEnabled
  ? (await import(pathToFileURL(join(sdk,"../server/src/pairing.ts")).href)).ServerPairing
  : undefined
const pairSeconds = Number(process.env.CLI_OPEN_INTERACTIVE_PAIR_SECONDS ?? "0")
if (pairEnabled && (!Number.isSafeInteger(pairSeconds) || pairSeconds < 1 || pairSeconds > 1800))
  throw new Error("Invalid observer lifetime")
const pairDeadline = Date.now() + pairSeconds * 1000
let pairCode: {value:string;expires:number}|undefined
let pairViewer: {auth:string;expires:number}|undefined
let pairIssuing = false
let pairEpoch = 0
const privateJson = (data:unknown,status=200) => Response.json(data,{status,headers:{"Cache-Control":"no-store"}})
async function pairRoute(request:Request,url:URL,owner:boolean):Promise<Response|undefined> {
  const connect = /^\/auth\/connect\/([A-Za-z0-9_-]{22})$/.exec(url.pathname)
  const isPair = url.pathname === "/api/pair" || url.pathname.startsWith("/auth/connect/") ||
    url.pathname === "/api/cli-open/pair/status" || url.pathname === "/api/cli-open/pair/revoke"
  if (!isPair) return undefined
  if (!pairEnabled || !pairing || url.search || Date.now() >= pairDeadline)
    return privateJson({error:"Pair observer unavailable"},403)
  if (url.pathname === "/api/pair" && request.method === "POST" && owner) {
    if (pairIssuing) return privateJson({error:"Pair issue in progress"},409)
    pairIssuing = true
    const epoch = ++pairEpoch
    pairCode = undefined
    pairViewer = undefined
    try {
      const result = await host.runtime.runPromise(Effect.flatMap(pairing.Service,(service:any)=>service.issue()))
      if (epoch !== pairEpoch || Date.now() >= pairDeadline || !result || typeof result.code !== "string" || !/^[A-Za-z0-9_-]{22}$/.test(result.code))
        return privateJson({error:"Pair issue unavailable"},503)
      const expires = Math.min(pairDeadline, Date.now()+60_000)
      pairCode = {value:result.code, expires}
      return privateJson({code:result.code,expires_in:Math.max(0,Math.floor((expires-Date.now())/1000))})
    } finally { pairIssuing = false }
  }
  if (connect && request.method === "GET") {
    // JSON-only proof; no browser cookies, web app, remote tunnel or shell.
    const current = pairCode
    if (!current || current.expires <= Date.now() || !equal(connect[1],current.value))
      return privateJson({error:"Pair code expired or already used"},401)
    pairCode = undefined
    const epoch = pairEpoch
    const consumed = await host.runtime.runPromise(Effect.flatMap(pairing.Service,(service:any)=>service.consume(current.value)))
    if (!consumed || epoch !== pairEpoch || pairIssuing || pairCode || pairViewer || Date.now() >= pairDeadline)
      return privateJson({error:"Pair code expired or revoked"},401)
    const token = randomBytes(32).toString("base64url")
    const expires = Math.min(pairDeadline,Date.now()+120_000)
    pairViewer = {auth:"Basic "+Buffer.from("opencode:"+token).toString("base64"),expires}
    return privateJson({token,scope:"status-only",expires_in:Math.max(0,Math.floor((expires-Date.now())/1000))})
  }
  if (url.pathname === "/api/cli-open/pair/revoke" && request.method === "POST" && owner) {
    ++pairEpoch
    pairCode = undefined
    pairViewer = undefined
    return privateJson({revoked:true})
  }
  if (url.pathname === "/api/cli-open/pair/status" && request.method === "GET" &&
      (owner || (pairViewer && pairViewer.expires > Date.now() && equal(request.headers.get("authorization"),pairViewer.auth)))) {
    return privateJson({scope:"status-only",active:(await host.runtime.runPromise(host.sessions.active)).has(sessionID),
      paired:Boolean(pairViewer && pairViewer.expires > Date.now())})
  }
  return privateJson({error:"Pair observer policy denied this operation"},403)
}
const blocked=()=>Response.json({error:"CLI_OPEN interactive policy denied this operation"},{status:403})
const readRoutes = new Set(["/api/info","/api/session","/api/session/active","/api/event",
  "/api/project","/api/location","/api/model","/api/model/default","/api/provider",
  "/api/provider/cli-open-local","/api/agent","/api/agent/build","/api/command",
  "/api/skill","/api/shell","/api/permission/request","/api/permission/saved",
  "/api/experimental/job","/api/config/shell",
  // Fixed read-only startup queries used by the pinned native TUI.
  "/api/vcs","/api/config","/api/integration","/api/mcp","/api/mcp/resource",
  "/api/reference","/api/form",
  // The pinned handler only reads migration state from this private DB.
  // No import, migration trigger or mutation route is admitted.
  "/api/experimental/migration/v1"])
const prefix="/api/session/"+sessionID
const readSession=new Set(["","/message","/inbox","/context","/form","/permission","/diff"])
const writes=new Set(["/prompt","/model","/agent","/interrupt","/view"])
function allowed(request:Request,url:URL) {
  // Location queries must not acquire a different host directory.
  for (const [key,value] of url.searchParams) {
    if (/location|directory|workspace|path/i.test(key) &&
        !((key==="location[directory]" || (key==="directory" && url.pathname==="/api/session"))
          && value===directory)) return false
  }
  if (request.method==="GET") return readRoutes.has(url.pathname) ||
    (url.pathname.startsWith(prefix) && readSession.has(url.pathname.slice(prefix.length))) ||
    url.pathname==="/api/experimental/session/"+sessionID+"/log"
  if (request.method==="POST") return (url.pathname.startsWith(prefix) &&
    writes.has(url.pathname.slice(prefix.length))) ||
    url.pathname==="/api/experimental/session/"+sessionID+"/wait"
  if (request.method==="DELETE" && url.pathname.startsWith(prefix+"/inbox/"))
    return /^[A-Za-z0-9_-]{1,128}$/.test(url.pathname.slice((prefix+"/inbox/").length))
  return false
}
try {
  host=await Effect.runPromise(EmbeddedHost.create({
    app:{name:"CLI_OPEN",version:"2.3.2"},
    database:{path:state},
    config:{directory,project:false,claude:false,content:JSON.stringify({
      permissions:[{action:"*",resource:"*",effect:"deny"}],
      snapshots:false, model:providerID+"/"+modelID,
      providers:{[providerID]:{
        name:"CLI_OPEN Local",package:"@opencode/ai/providers/openai-compatible",
        settings:{baseURL:"http://127.0.0.1:"+port+"/v1",apiKey:providerKey},
        models:{[modelID]:{capabilities:{tools:false},limit:{context:contextLimit,output:limit}}},
      }},
    })},
    models:{fetch:false},fs:{filewatcher:false,fff:false},
    workspaceProviders:{"cli-open-memory":driver},
    plugins:[{id:"cli-open.interactive-no-retry",effect:ctx=>
      ctx.session.hook("retry",event=>Effect.sync(()=>{
        event.decision={retry:false}
      }))}],
    fetch:async(input:RequestInfo|URL,init?:RequestInit)=>{
      const request=new Request(input,init)
      if (!admitted || !host || request.method!=="POST" || request.url!==endpoint ||
          !equal(request.headers.get("authorization"),"Bearer "+providerKey) ||
          !(await host.runtime.runPromise(host.sessions.active)).has(sessionID))
        throw new Error("Interactive native dispatch denied")
      const headers=new Headers(request.headers)
      headers.set("authorization","Bearer "+bearer)
      return fetch(new Request(request,{headers}),{redirect:"error"})
    },
  },{overrides:[restart,sessionOverride,supervisedCompactionOverride()]}))
  await host.runtime.runPromise(host.workspace.create({id:workspaceID,provider:"cli-open-memory"}))
  await host.runtime.runPromise(host.sessions.create({id:sessionID,model,agent:"build",
    title:"CLI_OPEN local text",location:Location.Ref.make({directory:AbsolutePath.make(directory),workspaceID})}))
  const server=Bun.serve({
    hostname:"127.0.0.1",port:0,maxRequestBodySize:131072,idleTimeout:120,
    async fetch(request) {
      const url=new URL(request.url)
      if (request.headers.has("origin"))
        return Response.json({error:"Private native host authentication required"},{status:401})
      const owner=equal(request.headers.get("authorization"),auth)
      if (pairEnabled) {
        const response=await pairRoute(request,url,owner)
        if (response) return response
      }
      if (!owner)
        return Response.json({error:"Private native host authentication required"},{status:401})
      if (!allowed(request,url)) {
        // Do not log untrusted paths, IDs, query values or request bodies.
        if (url.pathname==="/api/session" && request.method==="POST")
          return Response.json({error:"Only the pre-created supervised session is available. Reopen it with /cli-open-session."},{status:403})
        return blocked()
      }
      // The embedded server needs no external credential. Never pass the UI
      // lease credential into its native service or into model requests.
      const headers=new Headers(request.headers)
      headers.delete("authorization")
      const response=await host.fetch(new Request(request,{headers}))
      if (response.ok && ["/api/model","/api/provider","/api/model/default","/api/provider/cli-open-local"].includes(url.pathname)) {
        const value=await response.json()
        const accept=(item:any)=>url.pathname.includes("/model")
          ? item?.providerID===providerID && item?.id===modelID
          : item?.id===providerID
        if (Array.isArray(value.data)) value.data=value.data.filter(accept)
        else if (!accept(value.data)) return blocked()
        // Never expose the synthetic gateway authorization in catalog data.
        if (JSON.stringify(value).includes(bearer)) return blocked()
        return Response.json(value)
      }
      return response
    },
  })
  console.log("LISTEN "+server.port)
  try {
    await new Promise<void>(resolve=>{
      process.once("SIGTERM",resolve)
      process.once("SIGINT",resolve)
      process.stdin.once("end",resolve)
      process.stdin.resume()
    })
  } finally {server.stop(true)}
} finally {if(host)await host.close()}
