// One native session, one synthetic memory file, one allowed native read.
// The provider fetch boundary is the separately bounded two-round contract.
import { openSync, writeFileSync, fsyncSync, closeSync } from "node:fs"
import { join, resolve } from "node:path"
import { randomUUID } from "node:crypto"
import { AbsolutePath, EnvironmentFiles, Location, Model, Provider, Session, Workspace } from "@opencode/sdk/effect"
import { makeMemoryDriver } from "@opencode/core/environment/index"
import { Effect } from "effect"
import { createTaskHost } from "./task_sdk"
import { ENDPOINT } from "./chatgpt_text_transport.mjs"
import { createReadProbeGate, PROBE_PROMPT } from "./oauth_read_probe.mjs"

type Settings = { database:string; directory:string; state:string; model:string; seconds:number }
type Fixture = { marker:string; send:typeof fetch }

// A new, private state directory is admitted by the Python owner. Persist
// each dispatch slot BEFORE network access; a failed probe is never resumed.
export function persistPrivate(directory:string, name:string, data:object) {
  const fd = openSync(join(directory, name), "wx", 0o600)
  try { writeFileSync(fd, JSON.stringify(data) + "\n"); fsyncSync(fd) }
  finally { closeSync(fd) }
  const parent = openSync(directory, "r")
  try { fsyncSync(parent) } finally { closeSync(parent) }
}

function reserve(directory:string, round:number) {
  persistPrivate(directory,"dispatch-"+round+".json",{round,reserved:true})
}

export function nativeReadProbe(settings:Settings, fixture?:Fixture) {
  return Effect.scoped(Effect.gen(function* () {
    const deadline = Date.now() + settings.seconds * 1000
    const workspaceID = Workspace.ID.make("wrk_" + randomUUID().replaceAll("-", ""))
    const sessionID = Session.ID.make("ses_" + randomUUID().replaceAll("-", ""))
    // Record only the IDs generated for this experiment, before any native
    // resource creation. The owner can verify absence after the SDK exits.
    persistPrivate(settings.state,"probe-owner.json",{sessionID,workspaceID})
    const workspaceProvider = "cli-open-probe-memory"
    const provider = fixture ? "supervised" : "openai"
    const marker = fixture?.marker ?? "cli-open-probe-" + randomUUID().replaceAll("-","")
    const bytes = new TextEncoder().encode(marker + "\n")
    const filename = join(settings.directory,"input.txt")
    const info = {type:"file" as const,size:bytes.length,mtimeMs:0}
    const permissions = [{action:"*",resource:"*",effect:"deny" as const},
      {action:"read",resource:"input.txt",effect:"allow" as const}]
    const deny = (path:string) => Effect.fail(new EnvironmentFiles.Failed({path,cause:"operation unavailable"}))
    let reads=0
    const matches = (path:string) => resolve(settings.directory,path) === filename
    const driver = {
      create: ({workspaceID:id}:{workspaceID:string}) => id===workspaceID
        ? Effect.succeed({binding:{workspaceID}}) : Effect.die("unexpected probe workspace"),
      connect: ({workspaceID:id,binding}:{workspaceID:string;binding:Record<string,unknown>}) =>
        id===workspaceID && binding.workspaceID===workspaceID ? Effect.succeed({
          spawner:makeMemoryDriver().spawner,
          overrides:{
            stat:(path:string) => matches(path) ? Effect.succeed(info) : Effect.fail(new EnvironmentFiles.NotFound({path})),
            read:(path:string,range?:{offset:number;length:number}) => !matches(path) || reads>=8
              ? Effect.fail(new EnvironmentFiles.NotFound({path}))
              : Effect.sync(()=>{reads++; return {info,bytes:range?bytes.slice(range.offset,range.offset+range.length):bytes.slice()}}),
            list:deny,write:deny,move:deny,remove:deny,mkdir:deny,append:deny,
          }
        }) : Effect.die("unexpected probe workspace binding"),
      suspendForIdle:()=>Effect.void,destroy:()=>Effect.void,
    }
    let gate:ReturnType<typeof createReadProbeGate>|undefined
    let blockedFetches=0
    const settingsForProvider = {baseURL:ENDPOINT.slice(0,-"/responses".length),transport:"http"}
    const config = fixture ? {package:"@opencode/ai/providers/openai",
      settings:{...settingsForProvider,apiKey:"synthetic-fixture"},
      models:{[settings.model]:{capabilities:{tools:true},limit:{context:16000,output:512},settings:{store:false}}}}
      : {settings:settingsForProvider}
    const host = yield* createTaskHost({
      database:{path:settings.database},
      config:{directory:settings.directory,project:false,claude:false,content:JSON.stringify({
        model:provider+"/"+settings.model,permissions,providers:{[provider]:config},
      })},
      models:{fetch:false},fs:{filewatcher:false,fff:false},log:{level:"fatal",emit:()=>{}},
      fetch:async(input,init)=>{
        if (!gate) {blockedFetches++; throw new Error("network closed before probe admission")}
        try { return await gate.fetch(input,init) }
        catch { return Response.json({error:{message:"Native OAuth read probe rejected"}},{status:400}) }
      }
    },workspaceProvider,driver,()=>Effect.void,false)
    yield* host.workspace.create({id:workspaceID,provider:workspaceProvider})
    let workspaceRemoved=false, sessionRemoved=false
    yield* Effect.addFinalizer(()=>workspaceRemoved?Effect.void:host.workspace.destroy({workspaceID}).pipe(Effect.ignore))
    const location=Location.Ref.make({directory:AbsolutePath.make(settings.directory),workspaceID})
    yield* host.sessions.create({id:sessionID,title:"CLI_OPEN synthetic read probe",location})
    yield* Effect.addFinalizer(()=>sessionRemoved?Effect.void:host.sessions.remove({sessionID}).pipe(Effect.ignore))
    // The synthetic provider is fixed in this host's explicit configuration,
    // as in task_run.ts. Native session resolution still has to select it.
    // Account-backed admission instead requires the connected native catalog.
    let upstreamModel=settings.model
    if (!fixture) {
      const catalogLocation=Location.Ref.make({directory:AbsolutePath.make(settings.directory)})
      const available=yield* host.model.list({location:catalogLocation})
      const integration=yield* host.integration.get({integrationID:"openai" as never,location:catalogLocation})
      if (integration.data.connections.length!==1 || integration.data.connections[0].type!=="credential" ||
          integration.data.connections[0].method!=="oauth") throw new Error("dedicated native sign-in required")
      const selected=available.data.find(m=>m.providerID===provider && m.id===settings.model && m.enabled!==false &&
        (m.type===undefined || m.type==="chat"))
      if (!selected?.modelID) throw new Error("native probe catalog model unavailable")
      upstreamModel=selected.modelID
    }
    // No pre-admission inference was dispatched. Native discovery may try a
    // disabled fetch; do not mistake a blocked attempt for provider traffic.
    if (blockedFetches) console.error("Native probe pre-admission fetch attempts blocked: "+blockedFetches)
    const registry=yield* host.inspectRegistry(sessionID,permissions)
    if (registry.status!=="observed" || registry.snapshot.length!==1 || registry.snapshot[0]!=="read")
      throw new Error("native probe registry scope mismatch")
    gate=createReadProbeGate({model:upstreamModel,marker,deadline,spoolDirectory:settings.directory,
      reserve:(round:number)=>reserve(settings.state,round),readObserved:()=>reads,...(fixture?{send:fixture.send}:{})})
    const active=gate
    yield* Effect.addFinalizer(()=>Effect.sync(()=>active.close()))
    const model=Model.Ref.make({providerID:Provider.ID.make(provider),id:Model.ID.make(settings.model)})
    try {
      yield* host.sessions.prompt({sessionID,model,text:PROBE_PROMPT})
      yield* host.experimental.session.wait({sessionID})
      const current=yield* host.sessions.get({sessionID})
      const history=yield* host.message.list({sessionID,order:"asc"})
      const parts=history.data.flatMap(m=>m.type==="assistant"?m.content:[])
      const tools=parts.filter(p=>p.type==="tool")
      const last=history.data.findLast(m=>m.type==="assistant")
      const answer=last?.type==="assistant"?last.content.flatMap(p=>p.type==="text"?[p.text]:[]).join("").trim():""
      if (current.outcome!=="succeeded" || !reads || tools.length!==1 || tools[0].type!=="tool" ||
          tools[0].name!=="read" || tools[0].state.status!=="completed" ||
          !active.state.completed || active.state.requests!==2 || active.state.calls!==1 ||
          active.state.rounds.length!==2 || active.state.rounds.some(r=>r.validation!=="complete" ||
          r.replay!=="complete" || r.receivedBytes!==r.replayedBytes) || answer!==marker || active.state.answer!==marker)
        throw new Error("native probe outcome not verified")
      active.close()
      yield* host.sessions.remove({sessionID})
      sessionRemoved=true
      yield* host.workspace.destroy({workspaceID})
      workspaceRemoved=true
      return {mode:"native-oauth-read-probe",account_backed:!fixture,native_session:true,
        synthetic_only:true,native_reads:reads,tool_calls:1,requests:2,registered_count:registry.registered.length,
        native_snapshot:registry.snapshot,exposed:[["read"],[]],usage:active.state.usage,
        rounds:active.state.rounds,marker_verified:true,cleanup:"complete",strict_output_token_cap:false}
    } finally {
      active.close()
      console.error("Native read probe diagnostic: "+JSON.stringify({
        stage:active.state.stage,check:active.state.check,dispatches:active.state.requests,nativeReads:reads,
        rounds:active.state.rounds.map(r=>({status:r.status,contentType:r.contentType,
          requestBytes:r.requestBytes,receivedBytes:r.receivedBytes,events:r.events,lastEvent:r.lastEvent,
          completionSeen:r.completionSeen,validation:r.validation,replay:r.replay,
          replayedBytes:r.replayedBytes,check:r.check,readCheck:r.readCheck})),
      }))
    }
  }).pipe(Effect.timeout(settings.seconds*1000)))
}
