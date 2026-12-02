// Pinned native SDK host for the experimental text-only composer.
// No second agent loop. Only the native session engine may submit model work.
import { join, resolve } from "node:path"
import { readFileSync, writeFileSync, renameSync, unlinkSync, lstatSync } from "node:fs"
import { spawnSync } from "node:child_process"
import { pathToFileURL } from "node:url"
import { timingSafeEqual, randomBytes } from "node:crypto"
import { AbsolutePath, EnvironmentFiles, Location, Model, Provider, Session, Workspace } from "@opencode/sdk/effect"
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
const accountTest = process.env.CLI_OPEN_INTERACTIVE_ACCOUNT_TEST === "1"
const accountChat = process.env.CLI_OPEN_INTERACTIVE_ACCOUNT_CHAT === "1"
if(accountTest&&accountChat)throw new Error("Conflicting account modes")
const accountMode=accountTest||accountChat
const bearer = accountMode ? "" : required("CLI_OPEN_INTERACTIVE_BEARER")
// The native catalog gets a non-authoritative placeholder. Only the trusted
// transport injects the real gateway lease; it never enters native config.
const providerKey = "cli-open-native-placeholder"
const password = required("CLI_OPEN_INTERACTIVE_PASSWORD")
const port = accountMode ? 0 : Number(required("CLI_OPEN_INTERACTIVE_GATEWAY"))
if (!accountMode && (!Number.isInteger(port) || port < 1 || port > 65535)) throw new Error("Invalid gateway port")
const endpoint = accountMode ? "https://api.openai.com/v1/responses" : "http://127.0.0.1:" + port + "/v1/chat/completions"
const providerID = Provider.ID.make(accountMode ? "openai" : "cli-open-local")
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
const probe = accountTest ? await import("./oauth_read_probe.mjs") : undefined
const probeOwner = accountMode ? await import("./oauth_read_probe") : undefined
const bindingModule=accountMode?await import("./account_native_binding.mjs"):undefined
let accountConnection:string|undefined
const probeReports = accountMode ? required("CLI_OPEN_INTERACTIVE_ACCOUNT_REPORTS") : ""
const probeSeconds = accountMode ? Number(required("CLI_OPEN_INTERACTIVE_ACCOUNT_SECONDS")) : 0
if (accountMode && (!Number.isSafeInteger(probeSeconds) || probeSeconds < 1 || probeSeconds > 300))
  throw new Error("Invalid account qualification deadline")
const probeDeadline = Date.now() + probeSeconds*1000
const marker = accountTest ? "cli-open-probe-"+randomBytes(16).toString("hex") : ""
const fixtureBytes = new TextEncoder().encode(marker+"\n")
const fixtureFile = join(directory,"input.txt")
const fixtureInfo = {type:"file" as const,size:fixtureBytes.length,mtimeMs:0}
let fixtureReads=0, fixtureLoads=0
const fixtureKind=accountTest?(process.env.CLI_OPEN_INTERACTIVE_ACCOUNT_FIXTURE??"read"):"read"
if (!["read","skill","batch"].includes(fixtureKind)) throw new Error("Invalid synthetic tool fixture")
const fixtureSpec=accountTest?probe!.composerFixture(fixtureKind):undefined
const authorized=accountChat&&process.env.CLI_OPEN_INTERACTIVE_ACCOUNT_SCOPE?
  JSON.parse(readFileSync(required("CLI_OPEN_INTERACTIVE_ACCOUNT_SCOPE"),"utf8")):{files:[],skills:[]}
const skillModule=(accountTest&&fixtureKind==="skill"||accountChat&&authorized.skills.length)?await import("./task_skills"):undefined
const batchModule=(accountTest&&fixtureKind==="batch"||accountChat&&authorized.files.length)?await import("./task_code_mode"):undefined
let accountGate:ReturnType<NonNullable<typeof probe>["createReadProbeGate"]>|undefined
const conversationModule=accountChat?await import("./account_conversation.mjs"):undefined
const accountTextOnly=accountChat&&!authorized.files.length&&!authorized.skills.length&&
  process.env.CLI_OPEN_INTERACTIVE_ACCOUNT_DELEGATE!=="1"
function localContext(operation:string,prompt:string){
  const result=spawnSync("/usr/bin/python3",["-I","-B",required("CLI_OPEN_ACCOUNT_CONTEXT_BRIDGE"),operation],
    {input:prompt,encoding:"utf8",timeout:8000,maxBuffer:8192,stdio:["pipe","pipe","ignore"]})
  if(result.status!==0||typeof result.stdout!=="string")return undefined
  try{return JSON.parse(result.stdout)}catch{return undefined}
}
const conversation=conversationModule?.createAccountConversation({
  model:required("CLI_OPEN_INTERACTIVE_ACCOUNT_UPSTREAM"),deadline:probeDeadline,
  requestLimit:Number(process.env.CLI_OPEN_INTERACTIVE_ACCOUNT_REQUESTS),
  outputLimit:Number(process.env.CLI_OPEN_INTERACTIVE_ACCOUNT_OUTPUT_LIMIT),
  delegate:process.env.CLI_OPEN_INTERACTIVE_ACCOUNT_DELEGATE==="1",spoolDirectory:probeReports,
  requireNativeConfirmation:accountTextOnly,
  scope:{files:authorized.files.map((f:any)=>f.path),skills:authorized.skills.map((s:any)=>s.id)},
  contextFor:(prompt:string)=>localContext("context",prompt),
  saveNote:(prompt:string)=>/^\s*(?:recuerda|remember):/i.test(prompt)?localContext("save",prompt):undefined,
  reserve:(round:number,metadata:object)=>probeOwner!.persistPrivate(probeReports,"dispatch-"+round+".json",{round,reserved:true,...metadata}),
  record:(round:number,metadata:object)=>probeOwner!.persistPrivate(probeReports,"settlement-"+round+".json",{round,...metadata}),
})
const permissions = [{action:"*",resource:"*",effect:"deny" as const},
  ...(accountTest&&fixtureKind!=="skill"?[{action:"read",resource:"input.txt",effect:"allow" as const}]:[]),
  ...(accountChat?authorized.files.map((f:any)=>({action:"read",resource:f.path,effect:"allow" as const})):[]),
  ...(skillModule?(accountChat?authorized.skills.map((s:any)=>({action:"skill",resource:s.id,effect:"allow" as const})):[{action:"skill",resource:"cli-open-fixture",effect:"allow" as const}]):[]),
  ...(batchModule?[{action:"run_read_batch",resource:"*",effect:"allow" as const}]:[])]
const selectedSkill=skillModule?.skillPlugin(accountChat?authorized.skills:[{id:"cli-open-fixture",
  markdown:"---\nname: cli-open-fixture\ndescription: Procedimiento de inventario e identificador de validación.\n---\n"+marker+"\n"}])
const selectedBatch=batchModule?.readBatch({session:sessionID,permissions,outputBytes:4096})
const observedTool=()=>fixtureKind==="skill"?fixtureLoads:fixtureReads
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
            input.resume===false || (input.id && ids.has(input.id)) ||
            (accountChat && Date.now()>=probeDeadline) ||
            (accountTest && (admitted || input.text!==fixtureSpec?.prompt || Date.now()>=probeDeadline))) return yield* deny()
        accepting=true
        try {
          const owner=yield* native.get(sessionID)
          if (!modelMatches(owner.model) || owner.parentID!==undefined ||
              owner.location.workspaceID!==workspaceID || owner.location.directory!==directory ||
              (yield* native.active).has(sessionID) || (yield* native.inbox(sessionID)).length!==0)
            return yield* deny()
          if(accountMode){
            try{
              yield* Effect.promise(checkAccountBinding)
              if(accountTextOnly&&admitted)yield* Effect.promise(confirmAccountTurn)
            }catch{return yield* deny()}
          }
          if (input.id) ids.add(input.id)
          if (accountTest) {
            if (!probe || !probeOwner) return yield* deny()
            accountGate = probe.createReadProbeGate({model:required("CLI_OPEN_INTERACTIVE_ACCOUNT_UPSTREAM"),
              marker,deadline:probeDeadline,spoolDirectory:probeReports,readObserved:observedTool,
              prompt:fixtureSpec!.prompt, fixture:fixtureKind,
              reserve:(round:number)=>probeOwner.persistPrivate(probeReports,"dispatch-"+round+".json",{round,reserved:true})})
          }
          if (accountChat) {
            try { conversation!.admit(input.text) } catch { return yield* deny() }
          }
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
      if (accountChat) {
        // Immutable captured text, never live project paths. Only these paths
        // resolve; no filesystem listing, writes, subprocess or network tools.
        const selected=new Map(authorized.files.map((f:any)=>[join(directory,f.path),new TextEncoder().encode(f.text)]))
        const find=(path:string)=>selected.get(resolve(directory,path)) as Uint8Array|undefined
        const unavailable=(path:string)=>Effect.fail(new EnvironmentFiles.Failed({path,cause:"operation unavailable"}))
        const info=(bytes:Uint8Array)=>({type:"file" as const,size:bytes.length,mtimeMs:0})
        return {spawner:memory.spawner,overrides:{
          stat:(path:string)=>{const bytes=find(path);return bytes?Effect.succeed(info(bytes)):Effect.fail(new EnvironmentFiles.NotFound({path}))},
          read:(path:string,range?:{offset:number;length:number})=>{const bytes=find(path);return bytes?Effect.succeed({info:info(bytes),bytes:range?bytes.slice(range.offset,range.offset+range.length):bytes.slice()}):Effect.fail(new EnvironmentFiles.NotFound({path}))},
          list:unavailable,write:unavailable,move:unavailable,remove:unavailable,mkdir:unavailable,append:unavailable
        }}
      }
      if (!accountTest) {
        yield* memory.overrides.mkdir(directory).pipe(Effect.orDie)
        return memory
      }
      // Exactly the same in-memory file contract as the existing OAuth probe.
      const matches=(path:string)=>resolve(directory,path)===fixtureFile
      const unavailable=(path:string)=>Effect.fail(new EnvironmentFiles.Failed({path,cause:"operation unavailable"}))
      return {spawner:memory.spawner,overrides:{
        stat:(path:string)=>matches(path)?Effect.succeed(fixtureInfo):Effect.fail(new EnvironmentFiles.NotFound({path})),
        read:(path:string,range?:{offset:number;length:number})=>!matches(path)||fixtureReads>=8
          ?Effect.fail(new EnvironmentFiles.NotFound({path}))
          :Effect.sync(()=>{fixtureReads++;return {info:fixtureInfo,bytes:range?fixtureBytes.slice(range.offset,range.offset+range.length):fixtureBytes.slice()}}),
        list:unavailable,write:unavailable,move:unavailable,remove:unavailable,mkdir:unavailable,append:unavailable,
      }}
    }):deny(),
  suspendForIdle:()=>Effect.void,
  destroy:()=>Effect.void,
}
// The exact SDK revision exposes this internal embedded HTTP host. The
// adapter is intentionally tied to the pin and must be requalified on upgrade.
const {EmbeddedHost} = await import(pathToFileURL(join(sdk,"src/internal/host.ts")).href)
let host:any
async function checkAccountBinding(){
  accountConnection=await bindingModule!.readAccountBinding(
    (request:Request)=>host.fetch(request),
    {directory,model:modelID,upstream:required("CLI_OPEN_INTERACTIVE_ACCOUNT_UPSTREAM"),expected:accountConnection})
}
async function confirmAccountTurn(){
  if(!accountTextOnly||!admitted)return
  try{
    const owner=await host.runtime.runPromise(host.sessions.get(sessionID))
    const active=await host.runtime.runPromise(host.sessions.active)
    const inbox=await host.runtime.runPromise(host.sessions.inbox(sessionID))
    if(active.has(sessionID)||inbox.length||!modelMatches(owner.model))
      throw new Error("Native account turn not idle")
    const response=await host.fetch(new Request("http://opencode.local/api/session/"+sessionID+"/message?order=desc&limit=20"))
    if(!response.ok)throw new Error("Native account history unavailable")
    const body=await response.json()
    conversation!.confirmNative(owner.outcome,body.data)
  }catch{
    conversation!.confirmNative(undefined,[])
    throw new Error("Native account turn not confirmed")
  }
}
// Embedded OpenCode does not have the normal server password/session auth.
// Reuse the pinned native single-use pairing code service, but never grant a
// paired observer the owner's HTTP password or the model gateway credential.
const mobileBind=process.env.CLI_OPEN_INTERACTIVE_MOBILE_BIND
const mobileEnabled=Boolean(mobileBind)&&!accountTest
const pairEnabled = !accountTest && (mobileEnabled||process.env.CLI_OPEN_INTERACTIVE_PAIR_OBSERVER === "1")
const pairing = pairEnabled
  ? (await import(pathToFileURL(join(sdk,"../server/src/pairing.ts")).href)).ServerPairing
  : undefined
const pairSeconds = Number(process.env.CLI_OPEN_INTERACTIVE_PAIR_SECONDS ?? "0")
if (pairEnabled && (!Number.isSafeInteger(pairSeconds) || pairSeconds < 1 || pairSeconds > 1800))
  throw new Error("Invalid observer lifetime")
const pairPolicy=pairEnabled&&pairing
  ? (await import("./pair_scope.mjs")).createPairScope({
      scope:mobileEnabled?"text-session":"status-only",seconds:pairSeconds,
      issue:()=>host.runtime.runPromise(Effect.flatMap(pairing.Service,(service:any)=>service.issue())),
      consume:(code:string)=>host.runtime.runPromise(Effect.flatMap(pairing.Service,(service:any)=>service.consume(code))),
      active:async()=>(await host.runtime.runPromise(host.sessions.active)).has(sessionID),
    })
  : undefined
async function pairRoute(request:Request,url:URL,owner:boolean,mobile=false):Promise<Response|undefined> {
  return pairPolicy?.route(request,url,owner,mobile?"mobile":"observer")
}
const blocked=()=>Response.json({error:"CLI_OPEN interactive policy denied this operation"},{status:403})
const readRoutes = new Set(["/api/info","/api/session","/api/session/active","/api/event",
  "/api/project","/api/location","/api/model","/api/model/default","/api/provider",
  "/api/provider/"+providerID,"/api/agent","/api/agent/build","/api/command",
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
      permissions,
      snapshots:false, model:providerID+"/"+modelID,
      providers:{[providerID]:accountMode ? {settings:{baseURL:endpoint.slice(0,-"/responses".length),transport:"http"}} : {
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
      }))},
      ...(selectedSkill?[selectedSkill,{id:"cli-open.account-skill-observer",effect:(ctx:any)=>
        ctx.tool.hook("execute.after",(event:any)=>Effect.sync(()=>{
          if(event.sessionID===sessionID&&event.tool==="skill"&&event.status==="completed"&&
             event.input?.id==="cli-open-fixture") fixtureLoads++
        }))}]:[])],
    fetch:async(input:RequestInfo|URL,init?:RequestInit)=>{
      const request=new Request(input,init)
      if (accountChat) {
        if (!admitted || !conversation || !host || !accountConnection || request.method!=="POST" || request.url!==endpoint ||
            !bindingModule!.accountRequestMatches(request,sessionID) ||
            !(await host.runtime.runPromise(host.sessions.active)).has(sessionID)) throw new Error("Account conversation dispatch denied")
        try{return await conversation.fetch(request)}
        catch{return Response.json({error:{message:"Native account conversation rejected; no automatic retry"}},{status:400})}
      }
      if (accountTest) {
        if (!admitted || !accountGate || !host || !accountConnection || request.method!=="POST" || request.url!==endpoint ||
            !bindingModule!.accountRequestMatches(request,sessionID) ||
            !(await host.runtime.runPromise(host.sessions.active)).has(sessionID))
          throw new Error("Account qualification dispatch denied")
        try { return await accountGate.fetch(request) }
        catch { return Response.json({error:{message:"Native OAuth read qualification rejected"}},{status:400}) }
      }
      if (!admitted || !host || request.method!=="POST" || request.url!==endpoint ||
          !equal(request.headers.get("authorization"),"Bearer "+providerKey) ||
          !(await host.runtime.runPromise(host.sessions.active)).has(sessionID))
        throw new Error("Interactive native dispatch denied")
      const headers=new Headers(request.headers)
      headers.set("authorization","Bearer "+bearer)
      return fetch(new Request(request,{headers}),{redirect:"error"})
    },
  },{overrides:[restart,sessionOverride,supervisedCompactionOverride(),...(selectedBatch?[selectedBatch]:[])]}))
  if (accountMode) probeOwner!.persistPrivate(probeReports,"probe-owner.json",{sessionID,workspaceID})
  await host.runtime.runPromise(host.workspace.create({id:workspaceID,provider:"cli-open-memory"}))
  await host.runtime.runPromise(host.sessions.create({id:sessionID,model,agent:"build",
    title:accountChat?"CLI_OPEN ChatGPT":accountTest?"CLI_OPEN account synthetic read":"CLI_OPEN local text",location:Location.Ref.make({directory:AbsolutePath.make(directory),workspaceID})}))
  // Establish native account authority before exposing the TUI or inference.
  if(accountMode)await checkAccountBinding()
  let statusTimer:ReturnType<typeof setInterval>|undefined
  const publishAccountStatus=()=>{
    if(!accountChat||!conversation)return
    const path=join(probeReports,"account-live-status.json")
    const temporary=path+"."+randomBytes(8).toString("hex")
    try{
      writeFileSync(temporary,JSON.stringify({version:1,scope:"account-text",session:sessionID,
        model:modelID,expires:Math.floor(probeDeadline/1000),...conversation.status()}),{flag:"wx",mode:0o600})
      renameSync(temporary,path)
    }catch{try{unlinkSync(temporary)}catch{}}
  }
  let mobileServer:ReturnType<typeof Bun.serve>|undefined
  let mobileOrigin:string|undefined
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
      if (response.ok && url.pathname==="/api/info" && mobileOrigin) {
        const info=await response.json()
        return Response.json({...info,urls:[mobileOrigin]})
      }
      if (response.ok && ["/api/model","/api/provider","/api/model/default","/api/provider/"+providerID].includes(url.pathname)) {
        const value=await response.json()
        const accept=(item:any)=>url.pathname.includes("/model")
          ? item?.providerID===providerID && item?.id===modelID
          : item?.id===providerID
        if (Array.isArray(value.data)) value.data=value.data.filter(accept)
        else if (!accept(value.data)) return blocked()
        // Never expose the synthetic gateway authorization in catalog data.
        if (bearer && JSON.stringify(value).includes(bearer)) return blocked()
        return Response.json(value)
      }
      return response
    },
  })
  try {
    if(mobileEnabled){
      const {createMobileHandler,mobileBudget}=await import("./mobile_pair.mjs")
      const budgetObservation=()=>{
        if(accountChat&&conversation)
          return mobileBudget(conversation.status(),"account")
        // Existing owner-only projection, not a new ledger or model-controlled path.
        try {
          const path=required("CLI_OPEN_INTERACTIVE_STATUS")
          const info=lstatSync(path)
          if(!info.isFile()||info.isSymbolicLink()||info.size>4096||(info.mode&0o077)!==0||
             Date.now()-info.mtimeMs>5000||info.mtimeMs>Date.now()+1000)return null
          const value=JSON.parse(readFileSync(path,"utf8"))
          if(value.session!==sessionID||value.model!==modelID)return null
          return mobileBudget(value,"local")
        }catch{return null}
      }
      const authorize=(token:string)=>Boolean(pairPolicy?.authorize(token,"mobile"))
      const handler=createMobileHandler({
        origin:()=>mobileOrigin!,
        redeem:async(code:string)=>{
          const url=new URL("http://opencode.local/auth/connect/"+code)
          return (await pairRoute(new Request(url),url,false,true))!
        },
        authorize,
        status:async(token:string)=>pairPolicy!.status(false,token,"mobile"),
        lease:(token:string)=>pairPolicy!.lease(token,"mobile"),
        disconnect:()=>pairPolicy!.revoke(),
        snapshot:async()=>{
          const active=(await host.runtime.runPromise(host.sessions.active)).has(sessionID)
          const result=await host.fetch(new Request("http://opencode.local"+prefix+"/message?order=desc&limit=20"))
          if(!result.ok)throw new Error("snapshot unavailable")
          const body=await result.json()
          const history=Array.isArray(body.data)?body.data:[]
          const messages=history.slice(0,20).reverse().flatMap((item:any)=>{
            if(!["user","assistant"].includes(item?.type))return []
            const text=typeof item.text==="string"?item.text:Array.isArray(item.content)?
              item.content.filter((part:any)=>part?.type==="text"&&typeof part.text==="string").map((part:any)=>part.text).join("\n"):""
            return text?[{role:item.type,text:text.slice(0,4096)}]:[]
          })
          return {active,messages,budget:budgetObservation()}
        },
        submit:async(text:string)=>{
          const result=await host.fetch(new Request("http://opencode.local"+prefix+"/prompt",
            {method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({text})}))
          return result.ok
        },
        interrupt:async()=>{
          await host.runtime.runPromise(host.sessions.interrupt(sessionID,{resume:false}))
          return true
        }
      })
      mobileServer=Bun.serve({hostname:mobileBind!,port:0,maxRequestBodySize:16384,idleTimeout:30,
        tls:{cert:Bun.file(required("CLI_OPEN_INTERACTIVE_MOBILE_CERT")),key:Bun.file(required("CLI_OPEN_INTERACTIVE_MOBILE_KEY"))},
        fetch:handler})
      mobileOrigin="https://"+mobileBind+":"+mobileServer.port
      console.error("Mobile text pairing enabled on "+mobileOrigin+"; use the original Pair Device dialog. Only use a trusted TLS certificate.")
    }
    if(accountChat){publishAccountStatus();statusTimer=setInterval(publishAccountStatus,500)}
    console.log("LISTEN "+server.port)
    await new Promise<void>(resolve=>{
      process.once("SIGTERM",resolve)
      process.once("SIGINT",resolve)
      process.stdin.once("end",resolve)
      process.stdin.resume()
    })
  } finally {pairPolicy?.revoke();if(statusTimer)clearInterval(statusTimer);mobileServer?.stop(true);server.stop(true)}
} finally {
  if (host) {
    try {
      if (accountChat) {
        if(accountTextOnly&&admitted)try{await confirmAccountTurn()}catch{/* blocked receipt retained below */}
        const status=conversation!.close()
        probeOwner!.persistPrivate(probeReports,"account-read-status.json",{scope:"account-text",...status})
        await host.runtime.runPromise(host.sessions.interrupt(sessionID,{resume:false})).catch(()=>{})
        await host.runtime.runPromise(host.sessions.remove(sessionID))
        await host.runtime.runPromise(host.workspace.destroy(workspaceID))
      }
      if (accountTest) {
        accountGate?.close()
        const state=accountGate?.state
        let outcome="unknown", nativeAnswer=false, nativeRead=false
        try {
          const current=await host.runtime.runPromise(host.sessions.get(sessionID))
          outcome=current.outcome??"unknown"
          const response=await host.fetch(new Request("http://opencode.local"+prefix+"/message?order=asc"))
          if (response.ok) {
            const value=await response.json()
            const history=Array.isArray(value.data)?value.data:[]
            const parts=history.flatMap((m:any)=>m.type==="assistant"&&Array.isArray(m.content)?m.content:[])
            const tools=parts.filter((p:any)=>p.type==="tool")
            nativeRead=tools.length===1&&tools[0].name===fixtureSpec?.tool&&tools[0].state?.status==="completed"
            const last=history.findLast((m:any)=>m.type==="assistant")
            nativeAnswer=Array.isArray(last?.content)&&last.content.filter((p:any)=>p.type==="text").map((p:any)=>p.text).join("").trim()===marker
          }
        } catch { /* unverified evidence is not a pass */ }
        const verified=outcome==="succeeded"&&nativeRead&&nativeAnswer&&observedTool()>0&&
          state?.completed===true&&state.requests===2&&state.calls===1&&state.answer===marker&&
          state.rounds.length===2&&state.rounds.every((r:any)=>r.validation==="complete"&&r.replay==="complete"&&r.receivedBytes===r.replayedBytes)
        probeOwner!.persistPrivate(probeReports,"account-read-status.json",{scope:"account-read-test",
          outcome,verified: Boolean(verified),tool:fixtureSpec?.tool,nativeTool:nativeRead,nativeAnswer,fixtureReads,fixtureLoads,requests:state?.requests??0,
          usage:state?.usage??null,stage:state?.stage??"not-started",check:state?.check??null,strict_output_token_cap:false})
        await host.runtime.runPromise(host.sessions.interrupt(sessionID,{resume:false})).catch(()=>{})
        await host.runtime.runPromise(host.sessions.remove(sessionID))
        await host.runtime.runPromise(host.workspace.destroy(workspaceID))
      }
    } finally {await host.close()}
  }
}
