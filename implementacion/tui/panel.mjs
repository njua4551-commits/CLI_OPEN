import {pairActions} from "./pair_actions.mjs"
import { readSettings, nativePolicy, accountLimits, settingStatus, reasoningSelection, approvedNativePolicy } from "./extension_settings.mjs"
// Native TUI command palette adapter; no replacement renderer or model tool.
import { spawn } from "node:child_process"
import { randomUUID } from "node:crypto"
import { lstatSync, realpathSync, writeFileSync, readFileSync } from "node:fs"
import { isAbsolute, join } from "node:path"

const MAX_REPORT = 8 * 1024 * 1024
const bytes = value => Buffer.byteLength(value, "utf8")
const clean = value => String(value).replace(/[\x00-\x08\x0b-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]/g, "")
const clipped = (value, count = 2400) => {
  const text = clean(value)
  return text.length <= count ? text : text.slice(0, count) + "\n[Preview shortened; full report is private.]"
}
const cancelled = Symbol("cancelled")

// An untrusted model may recommend a fixed profile, never supply commands,
// resource paths, permissions, or executable arguments.
const guidedProfiles = Object.freeze({
  informational: "Information only; no files or tools",
  chat: "Selected-file read and search",
  "read-only": "Read known selected files; no glob or grep",
  responses: "Selected-file Responses read; optional user-selected skill",
  batch: "Bounded Responses read-only Code Mode",
  delegate: "Serial read-only workers",
})

function parseRecommendation(answer) {
  if (typeof answer !== "string" || bytes(answer) > 1024) throw new Error("Invalid recommendation; use the manual menu.")
  let result
  try { result = JSON.parse(answer) }
  catch { throw new Error("Invalid recommendation; use the manual menu.") }
  if (!result || typeof result !== "object" || Array.isArray(result) ||
      Object.keys(result).sort().join(",") !== "mode,reason" ||
      typeof result.mode !== "string" || !Object.hasOwn(guidedProfiles, result.mode) || typeof result.reason !== "string" ||
      !result.reason.trim() || bytes(result.reason) > 512) {
    throw new Error("Unsupported recommendation; no task started. Use the manual menu.")
  }
  return { mode: result.mode, reason: clipped(result.reason, 512) }
}

function absolute(value) {
  if (typeof value !== "string" || !isAbsolute(value) || value.includes("\0")) throw new Error("Use an absolute path.")
  return value
}

function field(value, limit = 4096) {
  if (typeof value !== "string" || !value.trim() || value.includes("\0") || bytes(value) > limit) {
    throw new Error("Invalid or oversized input.")
  }
  return value
}

function relativeFiles(value, optional = false) {
  if (optional && !value.trim()) return []
  const paths = field(value).split(",").map(item => item.trim())
  if (paths.length > 8 || new Set(paths).size !== paths.length ||
      paths.some(path => !path || isAbsolute(path) || path.split("/").some(part => !part || part === "." || part === ".." || part.toLowerCase() === ".git"))) {
    throw new Error("Select up to eight distinct project-relative files, separated by commas.")
  }
  return paths
}

function positive(value, max) {
  if (!/^[1-9][0-9]*$/.test(value) || Number(value) > max) throw new Error("Invalid numeric budget.")
  return value
}

function privateDirectory(path) {
  absolute(path)
  const info = lstatSync(path)
  if (!info.isDirectory() || info.isSymbolicLink() || (info.mode & 0o077) !== 0 ||
      (process.getuid && info.uid !== process.getuid()) || realpathSync(path) !== path) {
    throw new Error("The report directory must be private and canonical.")
  }
  return path
}

// Only trusted menu callbacks construct argv. No shell, no model callbacks,
// no arbitrary executable supplied by the project. The supervisor retains
// all authorization, resource admission, protocol and review checks.
export function startSupervisor(config, argv, input = "", memory = false) {
  const runtime = absolute(config.runtime)
  const reports = privateDirectory(config.reports)
  const executable = memory ? "/usr/bin/python3" : join(runtime, "bin/cli-open")
  const args = memory ? ["-I", "-B", join(runtime, "implementacion/memoria"), ...argv] : argv
  const child = spawn(executable, args, {
    cwd: absolute(config.project),
    env: { PATH: "/usr/bin:/bin", HOME: absolute(config.home), XDG_STATE_HOME: absolute(config.memoryState) },
    shell: false, stdio: ["pipe", "pipe", "pipe"],
  })
  let stopped = false, size = 0, diagnostic = ""
  const chunks = []
  const cancel = () => {
    if (!stopped) {
      stopped = true
      child.kill("SIGTERM")
    }
  }
  child.stdout.on("data", chunk => {
    size += chunk.length
    if (size > MAX_REPORT) cancel()
    else chunks.push(chunk)
  })
  child.stderr.on("data", chunk => {
    // Never retain unbounded stderr, and never send it back to a model.
    if (diagnostic.length < 2048) diagnostic += chunk.toString("utf8").slice(0, 2048 - diagnostic.length)
  })
  child.stdin.on("error", () => {})
  child.stdin.end(input)
  const done = new Promise((resolve, reject) => {
    child.once("error", () => reject(new Error("Supervisor could not start.")))
    child.once("close", code => {
      if (stopped) return reject(new Error(size > MAX_REPORT ? "UI report exceeded its display storage budget." : "Operation cancelled; no automatic retry."))
      if (code !== 0) return reject(new Error("Supervisor stopped (" + String(code) + "). No automatic retry.\n" + clipped(diagnostic, 800)))
      try {
        const raw = Buffer.concat(chunks, size)
        const data = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(raw))
        if (!data || typeof data !== "object" || Array.isArray(data)) throw new Error("invalid report")
        // Native memory drafts may contain user text. Do not retain an extra
        // report or transcript for these explicitly local operations.
        if (memory && ["native-prepare", "native-save", "native-forget", "native-pattern-save", "native-pattern-list", "native-consent-grant", "native-consent-status", "native-consent-revoke"].includes(argv[0])) {
          resolve({data})
          return
        }
        const path = join(reports, "report-" + randomUUID() + ".json")
        writeFileSync(path, raw, { flag: "wx", mode: 0o600 })
        resolve({ data, path })
      } catch {
        reject(new Error("Supervisor result could not be decoded or saved. Inspect task state; do not retry automatically."))
      }
    })
  })
  return { cancel, done }
}

// Read the existing supervisor report only. Never infer usage or grant
// permissions from measurement metadata.
export function formatRequestMeasurement(native) {
  const report = native?.request_measurement
  if (report?.scope !== "accepted-policy-objects") return ""
  const last = report.last
  const before = last?.before?.serialized_request_bytes
  const after = last?.after?.serialized_request_bytes
  const estimate = last?.after?.estimated_tokens?.total
  const valid = value => Number.isSafeInteger(value) && value >= 0
  if (!valid(before) || !valid(after) || !valid(estimate) ||
      last.before.measurement_scope !== "serialized-policy-object" ||
      last.after.measurement_scope !== "serialized-policy-object" ||
      last.after.estimate_method !== "heuristic-4-bytes-per-token" ||
      last.delta_bytes !== after - before || estimate !== Math.ceil(after / 4))
    return "\nContext measurement: unavailable."
  const beforeTools = last.before.component_bytes?.tools
  const afterTools = last.after.component_bytes?.tools
  const catalog = valid(beforeTools) && valid(afterTools) && beforeTools <= before && afterTools <= after
    ? "\nTool catalog: " + beforeTools + " B → " + afterTools + " B (included in total)." : ""
  return "\nContext (last accepted policy objects): " + before + " B → " + after + " B (" +
    (after - before > 0 ? "+" : "") + (after - before) + " B)." +
    "\nEstimated input size: ~" + estimate + " tokens (4 B/token heuristic; not provider usage)." + catalog
}

export function formatLocalPromptMeasurement(report) {
  if (report?.scope !== "local-chat-prompt") return ""
  const {before_bytes: before, after_bytes: after, saved_bytes: saved} = report
  if (![before, after, saved].every(value => Number.isSafeInteger(value) && value >= 0) ||
      before > 4096 || after > before || saved !== before - after)
    return "\nLocal prompt measurement: unavailable."
  return "\nLocal prompt encoding: " + before + " B → " + after +
    " B (" + saved + " B saved; not provider tokens)."
}

// Capacity-only guidance from the native catalog, not a model switch,
// benchmark, entitlement check or cost estimate. Unknown limits never fit.
export function adviseModels(rows, contextTokens, outputTokens) {
  if (!Array.isArray(rows) || ![contextTokens, outputTokens].every(value => Number.isSafeInteger(value) && value > 0))
    throw new Error("Invalid capacity requirements.")
  return rows.filter(row => row && typeof row.id === "string" && /^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$/.test(row.id))
    .flatMap(row => {
      const native = row.native_catalog
      if (!native || native.entitlement_verified !== false ||
          !Number.isSafeInteger(native.context_tokens) || !Number.isSafeInteger(native.output_tokens) ||
          native.context_tokens < contextTokens + outputTokens || native.output_tokens < outputTokens ||
          (native.input_tokens != null && (!Number.isSafeInteger(native.input_tokens) || native.input_tokens < contextTokens))) return []
      return [{id:row.id, context_tokens:native.context_tokens, output_tokens:native.output_tokens,
        variants:Array.isArray(native.variants) ? native.variants.filter(value => typeof value === "string" &&
          /^[A-Za-z0-9_.:-]{1,128}$/.test(value)).slice(0,32) : []}]
    }).sort((a,b) => a.context_tokens-b.context_tokens || a.output_tokens-b.output_tokens || a.id.localeCompare(b.id))
    .slice(0,16)
}

// Stage 2 Block 12: local, advisory ranking over the native catalog.
// No provider selection, model request, credential access or quota override.
export function routingPreferences(value, economy=false) {
  const mode=["off","economy","balanced","advanced"].includes(value?.mode)?value.mode:(economy?"economy":"off")
  const ceiling=[0,0.01,0.02,0.05,0.1,0.25,1].includes(value?.maxStepUsd)?value.maxStepUsd:0.02
  const provider=typeof value?.providerID==="string"&&/^[A-Za-z0-9][A-Za-z0-9_.:@+\-]{0,127}$/.test(value.providerID)?value.providerID:null
  return {mode,maxStepUsd:ceiling,providerID:provider}
}

export function routeRequirements(user, assistants=[]) {
  if(user?.type!=="user"||typeof user.text!=="string"||user.text.length>16384||!Array.isArray(assistants))return undefined
  const q=user.text.normalize("NFD").replace(/\p{M}/gu,"").toLowerCase()
  const complex=/\b(?:audit\w*|arquitectura|architecture|refactor\w*|migra\w*|debug\w*|depura\w*|concurrency|concurrencia|regresion\w*)\b/u.test(q)||q.length>1600
  const tools=/\b(?:implement\w*|crea\w*|edit\w*|modifi\w*|corrig\w*|fix|revis\w*|test\w*|prueb\w*|repositorio|repository|archivo\w*|files?|build|deploy\w*)\b/u.test(q)||complex
  const files=user.files??[]
  if(!Array.isArray(files)||files.length>16||files.some(f=>typeof f?.mime!=="string"))return undefined
  const media=new Set(["text"])
  for(const f of files){
    if(f.mime.startsWith("image/"))media.add("image")
    else if(f.mime==="application/pdf")media.add("pdf")
    else if(f.mime.startsWith("audio/"))media.add("audio")
    else if(f.mime.startsWith("video/"))media.add("video")
    else if(!f.mime.startsWith("text/"))return undefined
  }
  let input=Math.max(4096,Math.ceil(user.text.length*1.25)),output=complex?4096:2048
  let observed=false
  for(const a of assistants.slice(-16)){
    const t=a?.tokens
    if(!t||![t.input,t.output,t.reasoning,t.cache?.read,t.cache?.write].every(n=>Number.isSafeInteger(n)&&n>=0))continue
    const i=t.input+t.cache.read+t.cache.write,o=t.output+t.reasoning
    if(!Number.isSafeInteger(i)||!Number.isSafeInteger(o))continue
    input=Math.max(input,Math.ceil(i*1.15))
    output=Math.max(output,Math.ceil(o*1.15))
    observed=true
  }
  if(input>2097152||output>262144)return undefined
  return {input,output,tools,media:[...media],complex,observed}
}

export function routeCatalog(rows, current, requirements, preference) {
  if(!Array.isArray(rows)||rows.length>4096||!current||!requirements||!preference||preference.mode==="off")return []
  const provider=preference.providerID??current.providerID
  if(typeof provider!=="string"||!Number.isFinite(preference.maxStepUsd)||preference.maxStepUsd<0)return []
  const idOK=v=>typeof v==="string"&&/^[A-Za-z0-9][A-Za-z0-9_.:/@+\-]{0,255}$/.test(v)
  const candidates=[]
  for(const row of rows){
    if(!row||row.providerID!==provider||!idOK(row.id)||!idOK(row.providerID)||row.enabled!==true||row.status!=="active"||(row.type!==undefined&&row.type!=="chat"))continue
    if(requirements.tools&&row.capabilities?.tools!==true)continue
    if(!Array.isArray(row.capabilities?.input)||!requirements.media.every(m=>row.capabilities.input.includes(m))||
       !Array.isArray(row.capabilities?.output)||!row.capabilities.output.includes("text"))continue
    const l=row.limit
    if(!l||!Number.isSafeInteger(l.context)||!Number.isSafeInteger(l.output)||l.context<requirements.input+requirements.output||l.output<requirements.output||
       (l.input!==undefined&&(!Number.isSafeInteger(l.input)||l.input<requirements.input)))continue
    // Unknown or invalid cost is not free. Use maximum declared rates across tiers,
    // including cache writes, and compare only a hypothetical single step.
    if(!Array.isArray(row.cost)||row.cost.length===0||row.cost.length>32)continue
    let price=0,valid=true
    for(const c of row.cost){
      if(![c?.input,c?.output,c?.cache?.read,c?.cache?.write].every(v=>Number.isFinite(v)&&v>=0)){valid=false;break}
      price=Math.max(price,(requirements.input*Math.max(c.input,c.cache.read,c.cache.write)+requirements.output*c.output)/1000000)
    }
    if(!valid||!Number.isFinite(price)||price>preference.maxStepUsd)continue
    const reasoning=Array.isArray(row.variants)&&row.variants.some(v=>["high","medium"].includes(v?.id))
    candidates.push({providerID:row.providerID,id:row.id,estimate:price,context:l.context,reasoning,
      current:row.id===current.id&&row.providerID===current.providerID})
  }
  // Reasoning variants are a capability hint, never a quality benchmark.
  const preferReasoning=preference.mode==="advanced"||(preference.mode==="balanced"&&requirements.complex)
  return candidates.sort((a,b)=>(preferReasoning?Number(b.reasoning)-Number(a.reasoning):0)||
    a.estimate-b.estimate||Number(b.current)-Number(a.current)||a.context-b.context||a.id.localeCompare(b.id)).slice(0,5)
}

export function nativeRouteAdvice(context,preference,event) {
  if(preference.mode==="off")return undefined
  const route=context.ui?.router?.current?.(),sessions=context.data?.session
  if(route?.type!=="session"||typeof route.sessionID!=="string"||(event&&event.data?.sessionID!==route.sessionID))return undefined
  const owner=sessions?.get?.(route.sessionID)
  if(!owner||owner.id!==route.sessionID||owner.parentID||owner.revert||owner.location?.workspaceID!==undefined||
    owner.location?.directory!==context.options?.project||!owner.model||owner.model.variant!==undefined)return undefined
  const error=event?.data?.error
  if(error?.status===429||error?.type==="provider.rate-limit"||error?.type==="provider.usage-limit")
    return {status:"quota",message:"Provider usage/rate limit: respect the native wait and quota. No automatic alternate route or replay."}
  if(event&&/failed(?:\.1)?$/.test(event.type))
    return {status:"failure",message:"Native execution failed. Reconcile current work before any retry; no automatic alternate route or replay."}
  const history=sessions.message?.list?.(owner.id)
  if(!Array.isArray(history))return undefined
  const assistants=[]
  let user
  for(const m of history.slice(-64).reverse()){
    if(m.type==="user"){user=m;break}
    if(m.type!=="assistant")return undefined
    if(m.model?.providerID===owner.model.providerID&&m.model?.id===owner.model.id)assistants.push(m)
  }
  if(!user||!assistants.length)return undefined
  const req=routeRequirements(user,assistants.reverse())
  if(!req)return undefined
  const rows=context.data?.location?.model?.list?.(owner.location)
  const candidates=routeCatalog(rows,owner.model,req,preference)
  const last=assistants.at(-1),first=last?.time?.firstToken,started=last?.time?.created
  const latency=Number.isFinite(first)&&Number.isFinite(started)&&first>=started?first-started:null
  return {status:candidates.length?"candidate":"no-match",candidates,requirements:req,firstTokenMs:latency,
    userID:user.id, current:owner.model,provider:preference.providerID??owner.model.providerID}
}

// Stage 2 Block 13: evidence only, no secondary validator or tool executor.
export function qualityIntent(text) {
  if(typeof text!=="string"||text.length>16384)return false
  const s=text.normalize("NFD").replace(/\p{M}/gu,"").toLowerCase()
  return /\b(?:implement\w*|refactor\w*|migrat\w*|migra\w*|integrat\w*|integra\w*|corrig\w*|fix|debug\w*|depura\w*|audit\w*|revisa\w*|validat\w*|valida\w*|verif\w*|prueb\w*|tests?|modifica\w*)\b/u.test(s)
}

export function validatorCommand(command) {
  // Deliberately conservative: a recognizable single command is not proof
  // that a suite is meaningful, that its script is honest, or that all tests ran.
  if(typeof command!=="string"||command.length>512||/[\r\n;&|`$<>\\]/.test(command))return false
  const s=command.trim()
  return /^(?:(?:npm|pnpm|yarn|bun)\s+(?:run\s+)?(?:test|lint|typecheck|check|build)(?:\s|$)|(?:pytest|ruff\s+check|mypy|tsc|eslint|cargo\s+(?:test|check|clippy|build)|go\s+test|dotnet\s+(?:test|build)|mvn\s+(?:test|verify)|gradle\s+(?:test|check|build)|python3?\s+-m\s+(?:unittest|pytest|compileall)|git\s+diff\s+--check)(?:\s|$))/.test(s)
}

export function qualityEvidence(history) {
  if(!Array.isArray(history)||history.length===0)return undefined
  const files=new Set(),findings=new Set()
  let user,plan,mutation=0,checked=0,failed=0,unknown=0,toolErrors=0,settled=0,limited=false,validationAfterChange=0
  const turn=[]
  for(const m of history.slice(-64).reverse()){
    if(m?.type==="user"){user=m;break}
    if(m?.type==="assistant"||m?.type==="shell")turn.push(m)
    else if(m?.type==="compaction"||m?.type==="location-switched"||m?.type==="model-switched"||m?.type==="synthetic")return undefined
  }
  if(!user||!qualityIntent(user.text)&&!turn.some(m=>m.type==="assistant"&&m.snapshot?.files?.length))return undefined
  const addPath=p=>{
    if(typeof p!=="string"||!p||p.length>512||/[\x00-\x1f\x7f]/.test(p))return
    if(files.size>=128&&!files.has(p)){limited=true;return}
    files.add(p)
  }
  const validator=(command,metadata)=>{
    if(!validatorCommand(command))return
    if(metadata?.status==="running"||metadata?.timeout||metadata?.signal||metadata?.killed||metadata?.interrupted||metadata?.truncated||!Number.isSafeInteger(metadata?.exit)){
      unknown++;return
    }
    if(metadata.exit===0){checked++;validationAfterChange++}
    else failed++
  }
  for(const m of turn.reverse()){
    if(m.type==="shell"){
      validator(m.command,{status:m.status,exit:m.exit,timeout:m.status==="timeout",killed:m.status==="killed"})
      continue
    }
    if(m.error)toolErrors++
    const snapshot=m.snapshot?.files
    // A native step snapshot records net changes, not who authored them.
    // If the step has no recognized edit, conservatively invalidate validation.
    let edited=false
    if(!Array.isArray(m.content)){limited=true;continue}
    if(m.content.length>128)limited=true
    for(const part of m.content.slice(0,128)){
      if(part?.type!=="tool")continue
      const s=part.state
      if(s?.status==="error"){toolErrors++;continue}
      if(s?.status!=="completed"){unknown++;continue}
      settled++
      if(["edit","write","patch"].includes(part.name)){
        edited=true;mutation++;validationAfterChange=0
        const list=s.metadata?.files
        if(Array.isArray(list)){
          if(list.length>128)limited=true
          for(const entry of list.slice(0,128))addPath(entry?.file)
        }
        addPath(s.input?.path)
      }
      if(part.name==="shell")validator(s.input?.command,s.metadata)
      if(part.name==="todowrite"&&Array.isArray(s.input?.todos)){
        if(s.input.todos.length>128){limited=true;plan=undefined}
        else plan=s.input.todos.map(t=>t?.status)
      }
    }
    if(Array.isArray(snapshot)&&snapshot.length){
      if(snapshot.length>128)limited=true
      for(const p of snapshot.slice(0,128))addPath(p)
      if(!edited){mutation++;validationAfterChange=0}
      // Ordering of a net step snapshot cannot prove a concurrent validator
      // saw the final bytes; this is merely a recorded ordering signal.
    }
  }
  const openPlan=plan===undefined?null:plan.filter(s=>s!=="completed").length
  if(failed)findings.add("validator-failed")
  if(unknown)findings.add("unsettled-or-incomplete-evidence")
  if(toolErrors)findings.add("tool-or-step-errors-observed")
  if(mutation&&!validationAfterChange)findings.add("no-successful-validator-observed-after-last-change")
  if(openPlan)findings.add("plan-items-not-completed")
  if(limited)findings.add("bounded-observation-incomplete")
  if(!mutation&&!checked&&!failed)findings.add("no-change-or-validator-evidence")
  return {mutation,files:files.size,checked,failed,unknown,toolErrors,settled,openPlan,limited,
    validationAfterChange,findings:[...findings],semanticAcceptanceVerified:false,historyComplete:false}
}

export function nativeQualityAdvice(context,event) {
  const route=context.ui?.router?.current?.(),sessions=context.data?.session
  if(route?.type!=="session"||typeof route.sessionID!=="string"||(event&&event.data?.sessionID!==route.sessionID))return undefined
  const owner=sessions?.get?.(route.sessionID)
  if(!owner||owner.id!==route.sessionID||owner.parentID||owner.revert||owner.location?.workspaceID!==undefined||
    owner.location?.directory!==context.options?.project)return undefined
  const result=qualityEvidence(sessions.message?.list?.(owner.id))
  if(!result)return undefined
  if(event&&/failed(?:\.1)?$/.test(event.type)&&!result.findings.includes("native-execution-failed"))result.findings.push("native-execution-failed")
  return result
}

// Stage 2 Block 14: bounded local evidence suggestions, never automatic persistence.
export function patternCandidates(history) {
  if(!Array.isArray(history))return []
  const allowed=new Set(["npm test","npm run test","npm run lint","npm run build","npm run typecheck","pnpm test","pnpm run lint","pnpm run build","yarn test","bun test","pytest","python3 -m unittest","python3 -m unittest discover","cargo test","cargo check","go test ./...","dotnet test","mvn test","git diff --check"])
  const counts=new Map(),success=new Set(),out=[]
  const typed=new Set(["tool.input.invalid","tool.input.missing","tool.input.parse","tool.result-missing","aborted"])
  for(const message of history.slice(-64)){
    if(message?.type==="location-switched"||message?.type==="compaction"){counts.clear();success.clear();continue}
    if(message?.type!=="assistant"||!Array.isArray(message.content))continue
    for(const part of message.content.slice(0,128)){
      if(part?.type!=="tool")continue
      const s=part.state
      if(s?.status==="error"){
        const key=s.error?.type
        if(typed.has(key))counts.set(key,(counts.get(key)??0)+1)
      }
      if(part.name!=="shell"||!allowed.has(s?.input?.command))continue
      const command=s.input.command,m=s.metadata
      if(s.status==="completed"&&m?.exit===0&&!m.truncated&&!m.timeout&&!m.signal&&!m.killed&&!m.interrupted&&m.status!=="running")
        success.add(command)
      else success.delete(command)
    }
  }
  for(const command of [...success].slice(0,5))
    out.push({kind:"build-test",text:"Observed zero exit for "+command+". Recheck the project configuration and current revision before reuse."})
  for(const [type,count] of counts)if(count>=2)
    out.push({kind:"recurring-error",text:"Native error category "+type+" observed "+count+" times in bounded session history. Inspect the current cause before retrying."})
  return out.slice(0,8)
}

export function nativePatternCandidates(context, event) {
  const route=context.ui?.router?.current?.(),sessions=context.data?.session
  if(route?.type!=="session")return []
  if(event && event.data?.sessionID!==route.sessionID)return []
  const owner=sessions?.get?.(route.sessionID)
  if(!owner||owner.id!==route.sessionID||owner.parentID||owner.revert||owner.location?.workspaceID!==undefined||
    owner.location?.directory!==context.options?.project)return []
  return patternCandidates(sessions.message?.list?.(owner.id))
}

// Stage 2 Block 15: native cached skill metadata only; advisory, not permission evidence.
export function skillCatalogSummary(rows,query=""){
  if(!Array.isArray(rows)||rows.length>4096||typeof query!=="string"||query.length>512)return undefined
  const tokens=s=>s.normalize("NFD").replace(/\p{M}/gu,"").toLowerCase().match(/[\p{L}\p{N}]{3,}/gu)??[]
  const terms=new Set(tokens(query).slice(0,32))
  return rows.filter(row=>row&&typeof row.id==="string"&&row.id.length<=256&&typeof row.name==="string"&&row.name.length<=256)
    .map(row=>({id:row.id,name:row.name,manualOnly:row.autoinvoke===false,
      score:[...terms].reduce((n,t)=>n+Number(tokens(row.name+" "+(typeof row.description==="string"?row.description.slice(0,2048):"")).includes(t)),0)}))
    .filter(row=>!terms.size||row.score>0)
    .sort((a,b)=>b.score-a.score||Number(a.manualOnly)-Number(b.manualOnly)||a.id.localeCompare(b.id)).slice(0,12)
}

// Read only the active native session and cached history through the TUI
// data API. Do not copy message text, persist IDs, create sessions, or grant
// authorization. A cache miss is explicitly unknown, not an empty history.
export function nativeSessionObservation(context) {
  const route = context.ui?.router?.current?.()
  if (route?.type !== "session" || typeof route.sessionID !== "string")
    return {status:"no-active-session"}
  const sessions = context.data?.session
  const owner = sessions?.get?.(route.sessionID)
  if (!owner || owner.id !== route.sessionID) return {status:"unavailable"}
  const messages = sessions.message?.list?.(owner.id)
  const pending = sessions.pending?.list?.(owner.id)
  const activity = sessions.status?.(owner.id)
  return {
    status:"observed", source:"native-tui-session-cache",
    activity:activity === "idle" || activity === "running" ? activity : "unknown",
    cachedMessages:Array.isArray(messages) ? messages.length : null,
    cachedPending:Array.isArray(pending) ? pending.length : null,
    historyComplete:false, supervisorBudgetsIntegrated:false,
  }
}

// Explicit user read/control grammar only. No model classification, tool
// event, quoted instruction or file content can invoke the local handler.
export function projectMemoryReadIntent(text) {
  if(typeof text!=="string"||text.length>2048||/[\r\n]/.test(text))return false
  const value=text.normalize("NFD").replace(/\p{M}/gu,"").toLowerCase().trim()
    .replace(/^(?:por favor,?\s+|please\s+)/u,"")
    .replace(/^(?:quiero|necesito|me gustaria) (?:que )?/u,"")
    .replace(/[.!?¡¿]+$/u,"").trim().replace(/,?\s+(?:por favor|please)$/u,"").trim()
  if(/(?:^|\s)(?:guardar|guarda|almacena|save|store|revoca|revocar|revoke)(?:\s|$)/u.test(value))return false
  return /^(?:usa|usar|utiliza|utilizar|consulta|consultar|recupera|recuperar|lee|leer|accede a|acceder a) (?:la memoria (?:de este|del) proyecto|mi nota de (?:este )?proyecto|mi nota del proyecto|las notas (?:de este|del) proyecto)(?:$|[:,]\s*\S.+| (?:para|sobre|y dime|y explica|y responde) \S.+)$/u.test(value)||
    /^(?:use|read|retrieve|consult) (?:this project's memory|project memory|my project note|the project notes)(?:$|[:,]\s*\S.+| (?:to|about|and tell me) \S.+)$/u.test(value)
}
// Explicit operator request only; ordinary development prompts are untouched.
export function guardedDelegationIntent(text){
  if(typeof text!=="string"||text.length>2048||/[\r\n]/.test(text))return false
  const v=text.normalize("NFD").replace(/\p{M}/gu,"").toLowerCase().trim()
    .replace(/^(?:por favor,?\s+|please\s+)/u,"")
    .replace(/^(?:quiero|necesito|me gustaria) (?:que )?/u,"")
    .replace(/[.!?]+$/u,"").trim()
  return /^(?:delega|delegar|coordina|coordinar) (?:esta tarea|el trabajo|la investigacion|la tarea|con subagentes|en paralelo)(?:$|[: ,].+)$/u.test(v)||
    /^(?:usa|usar|utiliza|utilizar|activa|activar) (?:los )?subagentes(?:$|[: ,].+)$/u.test(v)||
    /^(?:delegate this task|use subagents|coordinate subagents)(?:$|[: ,].+)$/u.test(v)
}
// Offer the isolated approved-plan path only when the user explicitly asks
// for that review. Ordinary model-based reviews and test prompts stay native.
export function guardedReviewIntent(text){
  if(typeof text!=="string"||text.length>2048||/[\r\n]/.test(text))return false
  const v=text.normalize("NFD").replace(/\p{M}/gu,"").toLowerCase().trim()
    .replace(/^(?:por favor,?\s+|please\s+)/u,"")
    .replace(/^(?:quiero|necesito|me gustaria) (?:que )?/u,"")
    .replace(/[.!?]+$/u,"").trim()
  return /^(?:revisa|revisar|valida|validar|corrige|corregir|ejecuta|ejecutar) (?:el plan aprobado|con el plan aprobado|la revision aprobada|la validacion aislada|la correccion aprobada|el plan de revision)(?:$|[: ,].+)$/u.test(v)||
    /^(?:run|start|execute) (?:the approved review|approved validation|the approved review plan)(?:$|[: ,].+)$/u.test(v)
}
// Explicit whole-message local review actions; model and tool output cannot invoke them.
export function localReviewIntent(text) {
  if(typeof text!=="string"||text.length>512||/[\r\n]/.test(text))return
  const value=text.normalize("NFD").replace(/\p{M}/gu,"").toLowerCase().trim()
    .replace(/^(?:por favor,?\s+|please\s+)/u,"")
    .replace(/^(?:quiero|necesito|me gustaria) (?:que )?/u,"")
    .replace(/[.!?]+$/u,"").trim()
  if(/^(?:muestra|mostrar|abre|abrir|revisa|revisar|consulta|consultar) (?:el detalle de calidad|la evidencia de calidad|las evidencias de calidad)$/u.test(value)||
     /^(?:show|open|review) (?:the )?(?:quality evidence|quality details)$/u.test(value))return "quality"
  if(/^(?:revisa|revisar|revisa y guarda|revisar y guardar|guarda|guardar) (?:un|el) patron (?:del|de este) proyecto$/u.test(value)||
     /^(?:review|review and save|save) (?:a|the) project pattern$/u.test(value))return "pattern-save"
}
function projectMemoryAction(text) {
  if(projectMemoryReadIntent(text))return "grant"
  if(typeof text!=="string"||text.length>4096||/[\r\n]/.test(text))return
  const value=text.trim()
  if(/^(?:revoca|revocar|desactiva|desactivar) (?:el acceso a |el permiso de )?(?:la )?memoria (?:del|de este) proyecto[.!]?$/iu.test(value))return "revoke"
  if(/^(?:guarda|guardar|almacena) (?:una |mi )?nota (?:del|de este|de) proyecto(?:\s*:\s*\S.*|[.!]?)$/iu.test(value))return "save"
}

// Reject workspaces and other projects rather than using a stale launcher
// project to select memory. The native data API supplies location identity.
export function nativeMemoryProject(context) {
  const project = context.options?.project
  if (typeof project !== "string" || !isAbsolute(project)) return undefined
  const route = context.ui?.router?.current?.()
  let location
  if (route?.type === "session") {
    const owner = context.data?.session?.get?.(route.sessionID)
    if (!owner || owner.id !== route.sessionID) return undefined
    location = owner.location
  } else if (route?.type === "home") {
    location = context.data?.location?.default?.()
  }
  return location?.directory === project && location.workspaceID === undefined ? project : undefined
}

export function registerPanel(context, execute = startSupervisor, readInterview = runtime =>
  readFileSync(join(absolute(runtime), "docs", "ENTREVISTA_MODELOS_V1.txt"), "utf8"), registerDirect, handoff = (config,data,context) => {
    const path=join(privateDirectory(config.reports),"account-launch.json")
    writeFileSync(path,JSON.stringify(data),{flag:"wx",mode:0o600})
    context.keymap.dispatch("app.exit")
  }) {
  const config = context.options
  const dialog = context.ui.dialog
  let busy = false, active, disposed = false
  let showContextMetrics = config.showContextMetrics === true
  // The ordinary native UI retains its own providers, tools and permissions.
  // Preferences here affect only explicitly launched CLI_OPEN sessions.
  const initialPreferences = readSettings({metrics:showContextMetrics,...config.nativePolicy})
  const persistent = config.nativeExtension && typeof context.storage?.store === "function"
  const [preferences,updatePreferences] = persistent
    ? context.storage.store("preferences-v1",{initial:initialPreferences})
    : [initialPreferences, async mutation=>mutation(initialPreferences)]
  if(config.nativeExtension) showContextMetrics=readSettings(preferences).metrics
  // The active projection comes from the launcher, not a preference or a model.
  const launchedPolicy = nativePolicy(config.nativePolicy)
  let settingsBusy = false
  let unsubscribeMemoryRequest
  const updateChannel = config.nativeExtension && ["managed","pinned"].includes(config.updateChannel) ? config.updateChannel : null
  let updateOperation, updatePromise, updateTimer, announcedUpdate
  let approvedFiles=[],approvedSkills=[]
  const notify = (message, variant = "info") => context.ui.toast.show({ title: "CLI_OPEN", message, variant })
  // Recommendations run after a settled ordinary turn, never intercept or replay it.
  // Native model selection remains the only way to change provider/model.
  let lastRoutingEvent
  let unsubscribeRouting
  const notifiedPatternSessions = new Set()
  const routing = () => routingPreferences(preferences.routing, launchedPolicy.economy)
  const qualityEnabled = () => typeof preferences.qualityEvidence==="boolean"?preferences.qualityEvidence:launchedPolicy.economy
  const routeNotice = advice => {
    if(!advice)return
    if(advice.status==="quota"||advice.status==="failure"){notify(advice.message,"warning");return}
    const best=advice.candidates?.[0]
    if(best&&!best.current)
      notify("Next-turn model suggestion: "+best.providerID+"/"+best.id+
        " (catalog estimate $"+best.estimate.toFixed(6)+"/step). No switch made; use the native model selector.")
  }
  if(config.nativeExtension&&config.nativePolicy&&typeof context.data?.listen==="function"){
    unsubscribeRouting=context.data.listen(({details})=>{
      if(disposed||!details||!/^session\.execution\.(?:succeeded|failed)(?:\.1)?$/.test(details.type)||
         typeof details.id!=="string"||details.id===lastRoutingEvent)return
      lastRoutingEvent=details.id
      try{routeNotice(nativeRouteAdvice(context,routing(),details))}catch{ /* cache unavailable; never interfere with native execution */ }
      if(qualityEnabled())try{
        const evidence=nativeQualityAdvice(context,details)
        if(evidence?.findings.length)notify("Quality evidence: "+evidence.findings.join(", ")+". No automatic correction or proof of acceptance.","warning")
      }catch{ /* cache unavailable; never interfere with native execution */ }
      const session = details.data?.sessionID
      if (launchedPolicy.economy && !notifiedPatternSessions.has(session)) try {
        if (nativePatternCandidates(context, details).length) {
          notify("A project pattern is ready for review. Ask to review a project pattern, or use Settings → Native project memory.")
          if (notifiedPatternSessions.size >= 64)
            notifiedPatternSessions.delete(notifiedPatternSessions.values().next().value)
          notifiedPatternSessions.add(session)
        }
      } catch { /* cache unavailable; leave the existing review menu available */ }
    })
  }
  const ask = async (title, description, value, optional = false) => {
    const answer = await dialog.prompt({ title, description, value })
    if (disposed || answer === undefined) throw cancelled
    return optional && !answer.trim() ? "" : field(answer)
  }
  const select = async (title, options) => {
    const selected = await dialog.select({ title, options })
    if (disposed || selected === undefined) throw cancelled
    // Only a value actually offered by this native dialog is admissible.
    // A malformed UI result must not select a different profile or command.
    if (!options.some(option => option.value === selected))
      throw new Error("Selection not offered by this dialog.")
    return selected
  }
  const confirm = async message => {
    if ((await dialog.confirm({ title: "Authorize CLI_OPEN action", message })) !== true || disposed) throw cancelled
  }
  const run = async (argv, input = "", memory = false) => {
    if (disposed || active) throw cancelled
    active = execute(config, argv, input, memory)
    notify("Supervisor running. Cancel with Ctrl+P > CLI_OPEN cancel.")
    try { return await active.done }
    finally { active = undefined }
  }
  const updateStates = new Set(["current","available","dirty","diverged","pin-change","ci-pending","ci-failed","unavailable"])
  const validSHA = value => typeof value==="string" && /^[0-9a-f]{40}$/.test(value)
  function ownUpdateReport(data){
    if(data?.repository!=="njua4551-commits/CLI_OPEN"||!updateStates.has(data.status)||
      data.install!==false||typeof data.clean!=="boolean"||
      ![data.current,data.target].every(value=>value===null||validSHA(value))||
      !["unknown","pending","failed","success"].includes(data.ci))throw Error("Invalid CLI_OPEN update observation.")
    if(data.status==="available"&&(!validSHA(data.current)||!validSHA(data.target)||
      data.target===data.current||data.ci!=="success"||!data.clean||!Number.isSafeInteger(data.run)||data.run<1))
      throw Error("Invalid qualified update.")
    return data
  }
  async function checkOwnUpdate(automatic=false){
    if(disposed||!updateChannel)return
    if(!updatePromise){
      if(automatic&&(busy||active||settingsBusy))return
      updatePromise=(async()=>{
        try{
          updateOperation=execute(config,["update-check"],"",false)
          const result=await updateOperation.done
          return ownUpdateReport(result.data)
        }finally{updateOperation=undefined;updatePromise=undefined}
      })()
    }
    try{
      const report=await updatePromise
      if(disposed)return
      if(report.status==="available"&&report.target!==announcedUpdate){
        announcedUpdate=report.target
        notify("CLI_OPEN revision "+report.target.slice(0,12)+" passed exact CI. "+
          (updateChannel==="managed"?"Open /update":"Open /cli-open-update")+" to review; no installation performed.")
      }
      return report
    }catch(error){if(!automatic)throw error}
  }
  async function ownUpdateMenu(){
    if(!updateChannel)return
    const data=await checkOwnUpdate()
    if(!data||disposed)return
    const summary="Repository: "+data.repository+"\nCurrent: "+(data.current??"unknown")+
      "\nMain: "+(data.target??"unknown")+"\nStatus: "+data.status+"\nExact CI: "+data.ci+
      "\nNo automatic installation or engine pin changes."+
      (updateChannel==="pinned"?"\nThe pinned binary's original /update remains separate; do not use it for CLI_OPEN.":"")
    await dialog.alert({title:"CLI_OPEN update",message:summary})
    if(data.status!=="available"||disposed)return
    const route=idleNativeRoute()
    await confirm("Prepare the exact reviewed revision "+data.target+
      " in a separate private sibling checkout? This downloads repository source only. "+
      "The current installation, sessions, dependencies and credentials remain unchanged. "+
      "You must review and qualify the candidate before switching manually.")
    if(!sameRoute(route,idleNativeRoute()))throw Error("Native session changed; no candidate prepared.")
    const prepared=(await run(["update-prepare","--sha",data.target,"--approve"])).data
    if(prepared?.repository!==data.repository||prepared?.status!=="prepared"||
      prepared?.target!==data.target||prepared?.current!==data.current||prepared?.ci!=="success"||
      prepared?.install!==false||typeof prepared.checkout!=="string"||!isAbsolute(prepared.checkout)||
      prepared.checkout.length>4096||clean(prepared.checkout)!==prepared.checkout)
      throw Error("Candidate preparation not confirmed. Active checkout unchanged.")
    await dialog.alert({title:"CLI_OPEN candidate prepared (not installed)",message:
      "Revision: "+prepared.target+"\nCheckout: "+prepared.checkout+
      "\nReview and qualify this separate checkout before activation. Keep the previous checkout for rollback."})
  }
  const show = async (title, result) => {
    if (disposed) return
    const data = result.data
    // Keep the private report intact; hide optional diagnostics even in
    // the structured preview when no answer string is present.
    const preview = { ...data }
    if (!showContextMetrics) {
      delete preview.local_prompt_measurement
      if (preview.native_capabilities && typeof preview.native_capabilities === "object") {
        preview.native_capabilities = { ...preview.native_capabilities }
        delete preview.native_capabilities.request_measurement
        delete preview.native_capabilities.session_observation
        if (preview.native_capabilities.registry && typeof preview.native_capabilities.registry === "object") {
          preview.native_capabilities.registry = { ...preview.native_capabilities.registry }
          delete preview.native_capabilities.registry.code_mode_catalog
        }
      }
    }
    const summary = typeof data.answer === "string" ? data.answer :
      JSON.stringify(preview, null, 2)
    const usage = data.usage ? "\nUsage: " + JSON.stringify(data.usage) : ""
    const native = data.native_capabilities
    const exposure = native?.last_request
    const observation = exposure && Array.isArray(exposure.exposed)
      ? "\nNative exposure (last request): " + exposure.exposed.length + " — " +
        (exposure.exposed.map(name => clean(String(name))).join(", ") || "none") +
        "\nRegistry: " + clean(String(native.registry?.status ?? "unavailable")) +
        "; registration is not permission."
      : ""
    const session = native?.session_observation
    const sessionMetrics = session?.source === "native-primary-session" && session.billing_verified === false
      ? "\nNative primary-session counters (not billing): " +
        ["input", "output", "reasoning", "cache_read", "cache_write"].map(key =>
          key + "=" + (Number.isSafeInteger(session.tokens?.[key]) && session.tokens[key] >= 0 ? session.tokens[key] : "unknown")).join(", ")
      : ""
    const catalog = native?.registry?.code_mode_catalog
    const catalogMetrics = catalog?.status === "observed" &&
      [catalog.total, catalog.listed].every(value => Number.isSafeInteger(value) && value >= 0) &&
      catalog.listed <= catalog.total
      ? "\nNative Code Mode catalog: " + catalog.listed + "/" + catalog.total + " listings (not permission)."
      : catalog?.status === "not-present" ? "\nNative general Code Mode catalog: not present in this snapshot." : ""
    await dialog.alert({ title, message: clipped(summary) + usage + clipped(observation, 600) + (showContextMetrics ? formatRequestMeasurement(native) + formatLocalPromptMeasurement(data.local_prompt_measurement) + sessionMetrics + catalogMetrics : "") + "\n\nPrivate report: " + result.path })
  }
  const model = async () => {
    if (!config.profile) throw new Error("Relaunch with --profile pointing to the existing private OAuth profile.")
    const report = await run(["chatgpt-models", "--profile=" + absolute(config.profile)])
    const rows = report.data.models
    if (!Array.isArray(rows) || !rows.length) throw new Error("No model catalog; connect the profile using chatgpt-login in a terminal.")
    const options = rows.filter(row => typeof row.id === "string" && /^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$/.test(row.id))
      .map(row => {
        const native = row.native_catalog
        const limits = showContextMetrics && native?.entitlement_verified === false
          ? [native.context_tokens, native.output_tokens].every(value => Number.isSafeInteger(value) && value > 0)
            ? " | catalog context " + native.context_tokens + ", output " + native.output_tokens + " tokens"
            : " | catalog limits unknown"
          : ""
        return { title: clean(row.id), value: row.id, description: clipped(clean(row.upstream ?? "") + limits, 300) }
      })
    if (!options.length) throw new Error("No supported model aliases in the catalog.")
    return select("Choose ChatGPT model (catalog, not live entitlement)", options)
  }
  const profileArgs = selected => ["--profile=" + absolute(config.profile), "--model=" + selected]
  const filesArgs = files => files.map(path => "--include=" + path)
  const accountFlags = ["--approve-chatgpt", "--accept-plan-output"]
  const infoArgs = localProfile => [
    "run", "--informational", "--local-profile=" + localProfile, "--prompt-stdin",
    "--state=" + join(config.reports, "task-" + randomUUID()), "--budget-profile=small",
    "--max-requests=1",
  ]
  let localConversation
  // Fast path uses the same native slash parser and private conversation
  // owner. Never route plain native composer submissions to a direct model.
  const dispatchConversation = async (argv, prompt) => {
    let result
    try { result = await run(argv, prompt) }
    finally {
      if (localConversation.fresh) {
        try { if (lstatSync(localConversation.state).isDirectory()) localConversation.fresh = false }
        catch { /* no confirmed state; no automatic retry */ }
      }
    }
    localConversation.fresh = false
    return result
  }
  const quickTurn = async input => {
    if (disposed || busy) return
    busy = true
    try {
      const localProfile = absolute(config.localProfile)
      const modelID = config.localModel
      const port = config.localPort
      if (typeof modelID !== "string" || !/^[A-Za-z0-9][A-Za-z0-9_.:/-]{0,127}$/.test(modelID) ||
          !Number.isSafeInteger(port) || port < 1 || port > 65535)
        throw new Error("Relaunch with a valid --local-profile to bind the local model.")
      const prompt = input?.trim() ? field(input.trim()) : await ask("Local question", "Enter a message; no secrets.")
      if (localConversation && localConversation.localProfile !== localProfile)
        throw new Error("Conversation is bound to a different provider. Start a new conversation.")
      if (!localConversation?.quickApproved) {
        await confirm("Enable quick local conversation with " + modelID + " on loopback port " + port +
          "? Up to 12 reserved turns in a new conversation (existing conversations keep their limit). " +
          "Each submitted text message authorizes one bounded local informational request with up to four previous approved text pairs. " +
          "No files or other tools without separate permission. No automatic retries or remote fallback.")
        if (!localConversation) localConversation = {state:join(config.reports,"local-chat-"+randomUUID()),localProfile,fresh:true}
        localConversation.quickApproved = true
      }
      const common = ["local-chat","--local-profile="+localProfile,"--state="+localConversation.state,
        "--expected-local-port="+port,"--expected-local-model="+modelID,"--approve-local","--approve-history","--prompt-stdin"]
      const first = await dispatchConversation([...common,"--guided",
        ...(localConversation.fresh ? ["--new-session","--max-requests=12"] : [])],prompt)
      const guidance = first.data.guidance
      if (guidance?.kind !== "request" || guidance.capability !== "selected-files") {
        await show("Local — "+modelID,first)
        return
      }
      // A recommendation is not permission. Only the operator chooses paths.
      // The first turn is already reserved; this is a separately approved
      // second bounded task using the same conversation ledger.
      if (typeof guidance.reason !== "string" || !guidance.reason.trim() || bytes(guidance.reason)>512 ||
          Object.keys(guidance).sort().join(",") !== "capability,kind,reason")
        throw new Error("Malformed scope request; no tools started.")
      if (!Number.isSafeInteger(first.data.reserved_turns) || !Number.isSafeInteger(first.data.turn_limit) ||
          first.data.reserved_turns >= first.data.turn_limit) {
        await show("Local scope request — conversation budget exhausted or unknown", first)
        return
      }
      const files = relativeFiles(await ask("Model requests file access", clipped(guidance.reason,512)+
        "\nChoose up to eight project-relative files, or cancel."))
      await confirm("Allow " + modelID + " to read only: " + files.join(", ") +
        "? One additional reserved turn, up to six local requests. Prior approved text may be included. " +
        "No search, writes, shell or other tools. File scope expires; file-derived answers are not retained.")
      await show("Local — "+modelID, await dispatchConversation([...common,"--source="+absolute(config.project),
        ...filesArgs(files),"--search-tools=none"],prompt))
    } catch (error) {
      if (error !== cancelled && !disposed) notify(clipped(error instanceof Error ? error.message : "Local turn failed.",1000),"error")
    } finally { busy = false }
  }
  // Native page and slash commands share the existing supervised
  // conversation owner. No extra planning inference or model-controlled argv.
  let directView
  const directBinding = () => {
    const localProfile = absolute(config.localProfile)
    const {localPort: port, localModel: modelID} = config
    if (typeof modelID !== "string" || !/^[A-Za-z0-9][A-Za-z0-9_.:/-]{0,127}$/.test(modelID) ||
        !Number.isSafeInteger(port) || port < 1 || port > 65535)
      throw new Error("Relaunch with a valid --local-profile.")
    if (localConversation && localConversation.localProfile !== localProfile)
      throw new Error("Conversation provider changed; start a new conversation.")
    return {localProfile, port, modelID}
  }
  const configureDirect = async binding => {
    // A typed message may use only the exact scope the operator confirmed.
    // Every submitted message reauthorizes that scope for one bounded task.
    const scope = await select("Conversation permissions", [
      {title:"Read and search selected project files (recommended)",value:"read"},
      {title:"Read selected files without search",value:"read-only"},
      {title:"Responses — selected files, optional skill / read batch",value:"responses"},
      {title:"Text only (no tools)",value:"text"},
    ])
    const argv = []
    let label = "Text only"
    if (scope !== "text") {
      const files = relativeFiles(await ask("Choose authorized project files",
        "Up to eight project-relative files, separated by commas. No secrets."))
      argv.push("--source="+absolute(config.project),...filesArgs(files))
      label = (scope === "read-only" ? "Read only" : "Read + search") + ": " + files.join(", ")
      if (scope === "read-only") argv.push("--search-tools=none")
      if (scope === "responses") {
        argv.push("--responses")
        const skill = await ask("Optional skill","Absolute selected SKILL.md path; blank for none.","",true)
        if (skill) { argv.push("--skill="+absolute(skill)); label += " + selected skill" }
        if (await dialog.confirm({title:"Enable bounded native read batches?",
          message:"Read-only Code Mode inside the authorized scope; no general execute or host writes."}) === true) {
          if (disposed) throw cancelled
          argv.push("--code-mode"); label += " + read batches"
        }
      }
    }
    await confirm("Authorize conversation with "+binding.modelID+" on loopback port "+binding.port+
      ". Each submitted message explicitly reauthorizes ONLY the following scope (current versions of selected files):\n"+
      label+"\n"+argv.filter(arg=>arg.startsWith("--skill=")).join("\n")+
      "\nUp to 12 reserved turns for a new conversation. Up to "+(scope==="text"?"one":"six")+
      " local requests per turn; bounded previously approved text history. File-derived answers are not sent as history. "+
      "Scope expires after each turn. Change permissions before widening. No shell, writes, remote fallback or automatic retries.")
    if (!localConversation) localConversation = {state:join(config.reports,"local-chat-"+randomUUID()),
      localProfile:binding.localProfile,fresh:true}
    localConversation.directScope = {argv,label}
    return label
  }
  const directPermissions = async () => {
    if (disposed || busy) return {status:"busy"}
    busy = true
    try { return {status:"ok",scope:await configureDirect(directBinding())} }
    catch (error) { return error===cancelled ? {status:"cancelled"} :
      {status:"error",answer:clipped(error instanceof Error?error.message:"Permissions failed.",1000)} }
    finally { busy = false }
  }
  const directTurn = async input => {
    if (disposed || busy) return {status:"busy"}
    busy = true
    try {
      const binding = directBinding()
      const prompt = field(input)
      if (!localConversation?.directScope) await configureDirect(binding)
      const scope = localConversation.directScope
      const argv = ["local-chat","--local-profile="+binding.localProfile,"--state="+localConversation.state,
        "--expected-local-port="+binding.port,"--expected-local-model="+binding.modelID,
        "--approve-local","--approve-history","--prompt-stdin",
        ...(localConversation.fresh ? ["--new-session","--max-requests=12"] : []),...scope.argv]
      const result = await dispatchConversation(argv,prompt)
      return {status:"ok",answer:clipped(typeof result.data.answer==="string"?result.data.answer:"No text returned.",12000),
        scope:scope.label,report:clean(result.path),
        reserved:result.data.reserved_turns,limit:result.data.turn_limit,
        retained:result.data.history_pairs_saved}
    } catch (error) {
      if (error===cancelled) return {status:"cancelled"}
      return {status:"error",answer:clipped(error instanceof Error?error.message:"Turn failed. Inspect private state.",1000)}
    } finally { busy = false }
  }
  const directNew = async () => {
    if (disposed || busy) return false
    busy = true
    try {
      await confirm("Start a new local conversation? This clears the visible transcript and grants. Existing private reports remain.")
      localConversation = undefined
      return true
    } catch { return false }
    finally { busy = false }
  }
  const supervisedTurn = async (input, withoutHistory = false) => {
    if (disposed || busy) return
    busy = true
    try {
      const localProfile = absolute(config.localProfile || await ask("Local provider JSON profile", "Existing loopback profile path."))
      const prompt = input?.trim() ? field(input.trim()) : await ask("Supervised local conversation", "Enter a message; no secrets.")
      if (!localConversation) {
        const mode = await select("Local conversation", [{title: "New", value: "new"}, {title: "Resume", value: "resume"}])
        const state = mode === "new" ? join(config.reports, "local-chat-" + randomUUID()) :
          absolute(await ask("Private conversation state", "Existing local-chat state directory."))
        localConversation = {state, localProfile, fresh: mode === "new"}
      }
      if (localConversation.localProfile !== localProfile) throw new Error("Conversation is bound to its local provider.")
      let scope = await select("Authorize this turn's capability scope", [
        {title: "Ask the model to recommend a profile", value: "guided"},
        {title: "Text only (no tools)", value: "text"},
        {title: "Read selected project files with search", value: "read"},
        {title: "Read known selected files without search", value: "read-only"},
        {title: "Responses + selected skill or batch", value: "responses"},
        {title: "Serial read-only workers", value: "delegate"},
      ])
      let recommendedBatch = false
      if (scope === "guided") {
        const planning = "Recommend one read-only profile for the request below. Return only JSON with keys mode and reason. " +
          "Allowed modes: " + JSON.stringify(guidedProfiles) +
          ". Do not execute or authorize anything. Current user request: " + JSON.stringify(prompt)
        field(planning)
        await confirm("Authorize one additional bounded local planning request. No files, tools or history will be disclosed.")
        const planned = await run(infoArgs(localProfile), planning)
        const recommendation = parseRecommendation(planned.data.answer)
        await confirm("Model recommends: " + guidedProfiles[recommendation.mode] +
          "\nReason: " + recommendation.reason + "\nConfigure this profile for the current conversation turn?")
        recommendedBatch = recommendation.mode === "batch"
        scope = {informational: "text", chat: "read", "read-only": "read-only", responses: "responses", batch: "responses",
          delegate: "delegate"}[recommendation.mode]
      }
      const argv = ["local-chat", "--local-profile=" + localProfile, "--state=" + localConversation.state,
        "--approve-local", withoutHistory ? "--without-history" : "--approve-history", "--prompt-stdin"]
      if (localConversation.fresh) argv.push("--new-session", "--max-requests=12")
      let description = "Text only; no files."
      if (scope !== "text") {
        if (!["read", "read-only", "responses", "delegate"].includes(scope)) throw cancelled
        const files = relativeFiles(await ask("Authorize project files", "Project-relative selected files only."))
        argv.push("--source=" + absolute(config.project), ...filesArgs(files))
        description = "Read only: " + files.join(", ")
        if (scope === "read-only") {
          argv.push("--search-tools=none")
          description += "\nOnly native read; glob and grep denied."
        }
        if (scope === "responses") {
          argv.push("--responses")
          const skill = await ask("Optional local skill", "Absolute SKILL.md path; blank for none.", "", true)
          if (skill) { argv.push("--skill=" + absolute(skill)); description += "\nSkill: " + skill }
          if (await dialog.confirm({title: "Enable bounded read batches for this turn?",
            message: (recommendedBatch ? "The model recommended Code Mode. " : "") + "Read-only Code Mode; no host writes."}) === true) {
            argv.push("--code-mode"); description += "\nBounded Code Mode"
          }
        }
        if (scope === "delegate") {
          const first = await ask("First worker instruction", "Read-only; same authorized files and shared task budget.")
          const second = await ask("Optional second worker", "Leave blank for one worker.", "", true)
          argv.push("--delegate=" + first)
          if (second) argv.push("--delegate=" + second)
          description += "\nWorker instructions: " + first + (second ? "\n" + second : "")
        }
      }
      await confirm((withoutHistory ? "Authorize local turn WITHOUT previous text history (history retained).\n" :
        "Authorize local turn and bounded previous text history.\n") + description +
        "\nScope expires at the end of this turn. File-derived answers are not carried forward.")
      const result = await dispatchConversation(argv, prompt)
      await show("Supervised conversation — " + localConversation.state, result)
    } catch (error) {
      if (error !== cancelled && !disposed) notify(clipped(error instanceof Error ? error.message : "Turn failed.", 1000), "error")
    } finally { busy = false }
  }
  const revokeConversation = async () => {
    if (disposed || busy || !localConversation || localConversation.fresh) return
    busy = true
    try {
      await confirm("Clear carried conversation history and conversation grants? Previously saved private reports remain.")
      delete localConversation.directScope
      delete localConversation.quickApproved
      await show("Local context revoked", await run(["local-chat-revoke", "--local-profile=" + localConversation.localProfile,
        "--state=" + localConversation.state, "--confirm-revoke"]))
    } catch (error) {
      if (error !== cancelled && !disposed) notify(clipped(error instanceof Error ? error.message : "Revocation failed.", 1000), "error")
    } finally { busy = false }
  }
  const inspectConversation = async resolve => {
    if (disposed || busy || !localConversation || localConversation.fresh) return
    busy = true
    try {
      const args = ["--local-profile=" + localConversation.localProfile, "--state=" + localConversation.state]
      const status = await run(["local-chat-status", ...args])
      await show("Local conversation status", status)
      if (resolve && status.data.pending === true) {
        await confirm("Acknowledge the uncertain turn as consumed? No refund, resend or automatic inference.")
        await show("Reservation acknowledged", await run(["local-chat-resolve", ...args, "--confirm-consumed"]))
      }
    } catch (error) {
      if (error !== cancelled && !disposed) notify(clipped(error instanceof Error ? error.message : "Status failed.", 1000), "error")
    } finally { busy = false }
  }
  // The original native slash palette is the entry point. Each selected
  // workflow still uses its own audited supervisor task, never a hidden tool
  // expansion or an unaccounted call in the text-only composer.
  const scopedTurn = async (mode, input) => {
    if (disposed || busy || active) return
    busy = true
    try {
      const prompt = input?.trim() ? field(input.trim()) :
        await ask("Supervised local task", "Only explicitly selected files and capabilities are allowed.")
      await actions.local({mode, prompt})
    } catch (error) {
      if (error !== cancelled && !disposed) notify(clipped(error instanceof Error ? error.message : "Local task failed.", 1000), "error")
    } finally { busy = false }
  }
  const diagnosticTurn = async action => {
    if (disposed || busy || active) return
    busy = true
    try { await actions[action]() }
    catch (error) {
      if (error !== cancelled && !disposed) notify(clipped(error instanceof Error ? error.message : "Diagnostic failed.",1000),"error")
    } finally { busy = false }
  }
  const actions = {
    async accountConnect() {
      await confirm("Connect the dedicated ChatGPT account using the official OAuth browser handoff. No inference. The TUI will reopen after authorization.")
      handoff(config,{action:"login"},context)
    },
    async accountStart() {
      const selected=await model()
      if(config.nativeExtension){
        const desired=readSettings(preferences)
        const {memory,delegate}=desired
        const limits=accountLimits(desired,config.accountLimits)
        await confirm("Start supervised ChatGPT with "+selected+
          ". Up to "+limits.requests+" requests, "+limits.seconds+" seconds, "+
          limits.output+" reported output tokens (stop threshold, not a strict upstream cap). Selected files: "+approvedFiles.length+
          ", skills: "+approvedSkills.length+", memory disclosure: "+(memory?"on":"off")+
          ", analysis workers: "+(delegate?"auto":"off")+
          ". Only approved sources may be sent; no shell or writes.")
        handoff(config,{action:"start",model:selected,files:[...approvedFiles],skills:[...approvedSkills],memory,delegate,approved:true,
          ...(config.accountLimits ? {limits} : {})},context)
        return
      }
      const chosen=relativeFiles(await ask("Approved project files","Optional comma-separated relative files (up to 8); immutable read-only snapshots may be sent to ChatGPT.","",true),true)
      const skillText=await ask("Approved local skills","Optional comma-separated absolute SKILL.md paths (up to 4). Contents may be sent to ChatGPT.","",true)
      const skills=skillText.trim()?skillText.split(",").map(x=>absolute(x.trim())):[]
      if(skills.length>4||new Set(skills).size!==skills.length)throw new Error("Select up to four distinct skills.")
      const memory=await dialog.confirm({title:"Project memory",message:"Allow relevant local project memory to be sent to ChatGPT, and explicit Remember:/Recuerda: notes to be saved locally after a verified answer?"})
      if(disposed||memory===undefined)throw cancelled
      const delegate=await dialog.confirm({title:"Automatic analysis workers",message:"Allow two extra account requests for complex comparisons/audits, only when budget permits? Simple tasks use one request."})
      if(disposed||delegate===undefined)throw cancelled
      await confirm("Start native ChatGPT composer with "+selected+". Up to eight account requests; no strict upstream output cap. Selected files: "+chosen.length+", skills: "+skills.length+", memory: "+(memory?"on":"off")+", extra workers: "+(delegate?"auto":"off")+". Only those sources may be disclosed. No shell or writes.")
      handoff(config,{action:"start",model:selected,files:chosen,skills,memory,delegate,approved:true},context)
    },
    async providerProbe() {
      const localProfile = absolute(config.localProfile || await ask("Local provider profile","Existing loopback provider JSON profile."))
      const thinking = await dialog.confirm({title:"Compare llama.cpp thinking switch?",message:"Two additional fixed synthetic requests; no real tools or project files."})
      if (disposed || thinking === undefined) throw cancelled
      await confirm("Authorize up to " + (thinking === true ? "seven" : "five") + " fixed loopback synthetic requests. No project files, account usage, actual tools or automatic retry.")
      await show("Provider qualification — synthetic protocol only", await run(["provider-probe",
        "--local-profile="+localProfile,"--approve-local",...(thinking === true ? ["--llama-thinking"] : [])]))
    },
    async accountProbe() {
      const selected = await model()
      await confirm("Authorize up to two ChatGPT account-backed requests using " + selected +
        ". A native session reads only its synthetic marker file. No project files, shell, writes or automatic retry. No strict provider output-token ceiling.")
      await show("Native ChatGPT synthetic read qualification", await run(["chatgpt-read-probe",
        ...profileArgs(selected),...accountFlags,"--approve-native-probe","--seconds=240",
        "--state="+join(config.reports,"oauth-probe-"+randomUUID())]))
    },
    async settings() {
      const choice = await select("Display settings — context diagnostics (" + (showContextMetrics ? "on" : "off") + ")", [
        { title: "Hide context metrics", value: "off", description: "Clean result view (default)" },
        { title: "Show context metrics", value: "on", description: "Bytes and estimated input tokens" },
      ])
      if (choice !== "on" && choice !== "off") throw cancelled
      showContextMetrics = choice === "on"
      notify("Context diagnostics " + (showContextMetrics ? "enabled" : "hidden") + " for this TUI session.")
    },
    async capabilities() {
      const profile = await select("Inspect profile (no inference)", [
        "file-read", "project-read", "responses", "informational",
      ].map(value => ({ title: value, value })))
      if (!["file-read", "project-read", "responses", "informational"].includes(profile)) throw cancelled
      await show("Capability inventory (profile template)", await run(["capabilities", "--profile=" + profile]))
    },
    async guided() {
      const localProfile = absolute(config.localProfile || await ask("Local provider JSON profile",
        "Existing loopback profile path."))
      const prompt = await ask("Local task", "Describe the task. No secrets; the first request has no file access.")
      const planning = "Recommend one profile for the request below. Do not answer the task. " +
        "Return only JSON with keys mode and reason (one short sentence). " +
        "Supported modes: " + JSON.stringify(guidedProfiles) +
        ". For tasks outside these read-only profiles, use informational to explain limitations. " +
        "The recommendation cannot grant access. User request follows as JSON: " + JSON.stringify(prompt)
      field(planning)
      await confirm("Authorize one local planning request, without files or tools. No capability is enabled by this request.")
      const result = await run(infoArgs(localProfile), planning)
      const proposal = parseRecommendation(result.data.answer)
      await confirm("Model recommendation (not permission): " + guidedProfiles[proposal.mode] +
        "\nModel reason: " + proposal.reason + "\nContinue to configure this profile for one fresh task?")
      if (proposal.mode === "informational") {
        await show("Local informational result", await run(infoArgs(localProfile), prompt))
        return
      }
      await actions.local({ localProfile, prompt, mode: proposal.mode })
    },
    async doctor() { await show("Supervisor diagnostics", await run(["doctor", "--check"])) },
    async interview() {
      const provider = await select("Independent model diagnosis (not V1 qualification)", [
        {title:"Local model — first",value:"local"}, {title:"ChatGPT — comparison",value:"account"},
      ])
      const prompt = field(readInterview(config.runtime))
      if (provider === "local") {
        const localProfile = absolute(config.localProfile || await ask("Local provider JSON profile", "Existing loopback profile path."))
        await confirm("Authorize one local informational request with the nine fixed interview questions. No files, tools, history or automatic retries.")
        await show("Local model interview — diagnostic only", await run(infoArgs(localProfile), prompt))
      } else {
        const selected = await model()
        await confirm("Authorize one account-backed text request using " + selected +
          ". Nine fixed interview questions, no selected files or tools. Plan allowance is not verified; no strict upstream output-token cap. No automatic retry.")
        await show("ChatGPT interview — diagnostic only", await run(["chatgpt-ask", ...profileArgs(selected),
          "--prompt-stdin", ...accountFlags, "--seconds=240"], prompt))
      }
    },
    async modelAdvice() {
      if (!config.profile) throw new Error("Relaunch with --profile.")
      const contextTokens = Number(positive(await ask("Expected input tokens", "Estimate for the intended task.", "4096"), 2000000))
      const outputTokens = Number(positive(await ask("Desired output tokens", "Capacity requirement, not a provider limit.", "1024"), 2000000))
      const report = await run(["chatgpt-models", "--profile=" + absolute(config.profile)])
      const candidates = adviseModels(report.data.models, contextTokens, outputTokens)
      await dialog.alert({ title:"Catalog capacity guidance (no inference)",
        message:clipped(candidates.map(row => row.id + ": context " + row.context_tokens + ", output " +
          row.output_tokens + "; variants: " + (row.variants.join(", ") || "none advertised")).join("\n") ||
          "No catalog model with known matching limits.", 3200) +
          "\n\nSmallest declared context first; not quality, entitlement or cost. Select the exact model separately. Variants not activated." })
    },
    async plan() { await show("Active supervisor profile", await run(["plan"])) },
    async catalog() {
      if (!config.profile) throw new Error("Relaunch with --profile.")
      await show("ChatGPT model catalog", await run(["chatgpt-models", "--profile=" + absolute(config.profile)]))
    },
    async skills() {
      const query = await ask("Find skills", "Public search topic only; never enter private data.")
      await confirm("Send this public topic to skills.sh: " + query + "\nSearch only. No installation.")
      await show("Skill search", await run(["find-skills", query]))
    },
    async memory() {
      const query = await ask("Project memory", "Search local project memory. No model or network.")
      await show("Memory context", await run(["context", "--project=" + absolute(config.project),
        "--query=" + query, "--with-paths"], "", true))
    },
    async ask() {
      const selected = await model()
      const prompt = await ask("ChatGPT text question", "No secrets. This is the supervised text route, not native chat.")
      const files = relativeFiles(await ask("Optional selected files", "Comma-separated paths; leave blank for no files.", "", true), true)
      await confirm("One account-backed request to ChatGPT using " + selected + ".\nSelected files: " +
        (files.join(", ") || "none") + "\nThe provider has no strict upstream output-token cap.")
      const argv = ["chatgpt-ask", ...profileArgs(selected), "--prompt-stdin", ...accountFlags]
      if (files.length) argv.push("--source=" + absolute(config.project), ...filesArgs(files))
      await show("ChatGPT answer", await run(argv, prompt))
    },
    async guidedAccount() {
      const selected = await model()
      const prompt = await ask("Guided ChatGPT task", "Describe the task without secrets. No files are sent initially.")
      const common = ["chatgpt-ask", ...profileArgs(selected), "--prompt-stdin", ...accountFlags, "--seconds=240"]
      await confirm("Authorize one account-backed request using " + selected +
        ".\nIt can answer or request additional scope. No files or tool execution. No strict provider output-token cap.")
      const initial = await run([...common, "--guided"], prompt)
      const decision = initial.data.guidance
      if (decision?.kind !== "request") {
        await show("Guided ChatGPT result", initial)
        return
      }
      if (decision.capability === "reviewed-development") {
        await show("Development requires separate reviewed workflow (not started)", initial)
        notify("Use ChatGPT development and correction to select files and an approved validator.")
        return
      }
      if (decision.capability !== "selected-files") throw new Error("Unsupported capability request; no action started.")
      const files = relativeFiles(await ask("Requested selected-file context",
        clipped(decision.reason, 512) + "\nChoose only project-relative files; model cannot select paths."))
      await confirm("Authorize a SECOND account-backed request to " + selected +
        ".\nDisclose selected file snapshots: " + files.join(", ") +
        "\nNo native tool execution, no edits, no additional requests.")
      await show("Guided ChatGPT answer", await run([...common, "--source=" + absolute(config.project), ...filesArgs(files)], prompt))
    },
    async chat() {
      const selected = await model()
      const mode = await select("Bounded local text conversation", [
        { title: "New conversation", value: "new" },
        { title: "Continue existing conversation", value: "continue" },
        { title: "Inspect existing conversation", value: "status" },
        { title: "Continue without prior text", value: "without-history" },
        { title: "Clear carried history", value: "revoke" },
        { title: "Acknowledge uncertain reservation", value: "resolve" },
      ])
      const state = absolute(await ask("Private conversation directory",
        "Outside the project and OAuth profile. New conversations require an absent path.",
        mode === "new" ? join(config.reports, "chat-" + randomUUID()) : undefined))
      const common = [...profileArgs(selected), "--state=" + state]
      if (mode === "status") return show("Conversation status", await run(["chatgpt-chat-status", ...common]))
      if (mode === "revoke") {
        await confirm("Clear carried ChatGPT text? Previous private reports remain; reservations are not refunded.")
        return show("Conversation history cleared", await run(["chatgpt-chat-revoke", ...common, "--confirm-revoke"]))
      }
      if (mode === "resolve") {
        const status = await run(["chatgpt-chat-status", ...common])
        await show("Conversation status", status)
        if (status.data.pending === true) {
          await confirm("Acknowledge the uncertain request as consumed? No refund or resend.")
          return show("Reservation acknowledged", await run(["chatgpt-chat-resolve", ...common, "--confirm-consumed"]))
        }
        return
      }
      const count = mode === "new" ? positive(await ask("Lifetime request limit", "Immutable budget; 1–12.", "4"), 12) : null
      const prompt = await ask("ChatGPT turn", "No secrets. Previous approved history may be included.")
      await confirm("Authorize one account-backed request using " + selected +
        (mode === "continue" ? ", including the bounded previous conversation history." :
          mode === "without-history" ? ", without resending earlier text." : ". New conversation budget: " + count + ".") +
        "\nNo strict provider output-token cap.")
      const argv = ["chatgpt-chat", ...common, "--prompt-stdin", ...accountFlags,
        ...(mode === "new" ? ["--new-session", "--max-requests=" + count] :
          [mode === "without-history" ? "--without-history" : "--approve-history"])]
      await show("ChatGPT conversation", await run(argv, prompt))
    },
    async local(guided) {
      const project = absolute(config.project)
      const localProfile = guided?.localProfile ?? absolute(config.localProfile || await ask("Local provider JSON profile",
        "Absolute path to the existing loopback port/model profile."))
      const files = relativeFiles(await ask("Authorized project files", "Comma-separated project-relative paths."))
      const mode = guided?.mode ?? await select("Local supervised tool profile", [
        { title: "Chat Completions — read only (with search)", value: "chat" },
        { title: "Chat Completions — read known selected files (no search)", value: "read-only" },
        { title: "Responses — read only", value: "responses" },
        { title: "Responses — bounded Code Mode", value: "batch" },
        { title: "Chat Completions — serial delegated reads", value: "delegate" },
      ])
      const argv = ["run", project, "--local-profile=" + localProfile, ...filesArgs(files), "--prompt-stdin",
        "--state=" + join(config.reports, "task-" + randomUUID())]
      const scope = []
      if (mode === "read-only") argv.push("--search-tools=none")
      if (mode === "responses" || mode === "batch" || mode === "skill") {
        argv.push("--responses")
        if (mode === "batch") argv.push("--code-mode")
        const skill = mode === "skill"
          ? await ask("Authorized local SKILL.md", "Select an existing local document. No installation.")
          : await ask("Optional local SKILL.md", "Absolute path; empty means no skill.", "", true)
        if (skill) { argv.push("--skill=" + absolute(skill)); scope.push("Skill: " + skill) }
      }
      if (mode === "delegate" || mode === "delegate-auto") {
        const first = await ask("First read-only worker instruction", "A worker shares the task budget.")
        const second = mode === "delegate-auto"
          ? await ask("Second independent worker instruction", "Automatic delegation is admitted only for two distinct approved tasks.")
          : await ask("Optional second worker", "Leave blank for one serial worker.", "", true)
        if (second && first.trim() === second.trim()) throw new Error("Worker instructions must be distinct.")
        argv.push(mode === "delegate-auto" ? "--delegation=auto" : "--delegation=manual", "--delegate=" + first)
        if (second) argv.push("--delegate=" + second)
        scope.push(second ? "Two serial workers" : "One serial worker")
      }
      const budget = await select("Inference budget profile", ["small", "normal", "extended"].map(value => ({ title: value, value })))
      argv.push("--budget-profile=" + budget)
      if (budget === "extended") {
        argv.push("--model-context-tokens=" + positive(await ask("Declared model context", "Verify against your local model."), 2097152))
        argv.push("--model-output-tokens=" + positive(await ask("Declared model output", "Verify against your local model."), 256000))
      }
      const prompt = guided?.prompt ?? await ask("Supervised local instruction", "Only authorized files are readable. No host writes.")
      await confirm("Use the loopback provider in " + localProfile + ".\nProject: " + project +
        "\nFiles: " + files.join(", ") + "\nMode: " + mode + "; budget: " + budget + "\n" + scope.join("\n"))
      await show("Local supervised result", await run(argv, prompt))
    },
    async localDevelop() {
      const project = absolute(config.project)
      const localProfile = absolute(config.localProfile || await ask("Local provider JSON profile",
        "Existing loopback profile path."))
      const files = relativeFiles(await ask("Existing candidate files", "Select tracked project-relative source files. Do not select the validator."))
      const prompt = await ask("Local development mission", "Review and test only. No secrets, application or push.")
      const module = await ask("Fixed Python unittest module", "Choose an existing test module, not model-supplied commands.", "tests.test_example")
      if (!/^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*$/.test(module)) throw new Error("Invalid unittest module.")
      const state = join(config.reports, "local-candidate-" + randomUUID())
      await confirm("Authorize a bounded local proposal and isolated test.\nProject: " + project +
        "\nFiles: " + files.join(", ") + "\nTest: python3 -B -m unittest " + module +
        "\nOne local proposal only. Automatic correction is available in ChatGPT development." +
        "\nNo application, elevated privileges or publication.")
      await show("Local reviewed development", await run(["local-develop", "--local-profile=" + localProfile,
        ...filesArgs(files), "--test-module=" + module, "--state=" + state, "--approve-local",
        "--attempts=1", "--prompt-stdin", project], prompt))
    },
    async develop() {
      const selected = await model()
      const project = absolute(config.project)
      const files = relativeFiles(await ask("Existing candidate files", "Comma-separated tracked project-relative paths."))
      const create = relativeFiles(await ask("Optional new files", "Explicit absent paths; leave blank for none.", "", true), true)
      if (files.length + create.length > 8 || create.some(path => files.includes(path))) throw new Error("Select at most eight distinct existing/new paths.")
      const prompt = await ask("Development mission", "Proposal and isolated test only. No application or push.")
      const module = await ask("Python unittest module", "Fixed isolated test; use a dotted module name.", "tests.test_example")
      if (!/^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*$/.test(module)) throw new Error("Invalid unittest module.")
      const attempts = await select("Authorized dispatches", [
        { title: "One proposal", value: "1" },
        { title: "One proposal + one conditional correction (test feedback)", value: "2" },
      ])
      const state = join(config.reports, "candidate-" + randomUUID())
      await confirm("Authorize " + attempts + " account-backed request(s) using " + selected +
        ".\nProject: " + project + "\nExisting: " + files.join(", ") +
        "\nCreate: " + (create.join(", ") || "none") +
        "\nTest: python3 -B -m unittest " + module +
        (attempts === "2" ? "\nAuthorize bounded feedback (up to 4096 bytes) after a definite correctable test failure." : "") +
        "\nNo strict provider output-token cap. No application or publication.")
      const argv = ["chatgpt-develop", ...profileArgs(selected), ...filesArgs(files),
        ...create.map(path => "--create=" + path), "--prompt-stdin", ...accountFlags,
        "--attempts=" + attempts, "--seconds=300", "--test-seconds=45", "--candidate-state=" + state,
        ...(attempts === "2" ? ["--approve-test-feedback"] : []),
        project, "--", "python3", "-B", "-m", "unittest", module]
      await show("Reviewed development candidate", await run(argv, prompt))
    },
  }
  async function nativeMemoryMenu(requestedChoice, expectedModel, verifiedTarget, noteDraft, stillAuthorized){
    const project=nativeMemoryProject(context)
    if(!project) throw new Error("Memory is available only in the original local project. Switch to its native session or home.")
    const route=context.ui?.router?.current?.()
    const sessionID=route?.type==="session"?route.sessionID:undefined
    const consentAvailable=typeof config.memoryConsentDir==="string" && typeof sessionID==="string"
    const choice=requestedChoice??await select("Native project memory — scoped consent",[
      {title:"Prepare a memory-enriched prompt",value:"prepare",description:"Retrieve relevant entries locally; review and manually submit"},
      {title:"Save a memory entry",value:"save",description:"Explicit local persistence; never automatic"},
      {title:"Forget a memory entry",value:"forget",description:"Remove an entry by its exact ID"},
      {title:"Review and save project pattern",value:"pattern-save",description:"Review suggested evidence or enter a convention; bind to files and expiry"},
      {title:"Inspect saved project patterns",value:"pattern-list",description:"Local latest 20 entries, validity and deletion IDs"},
      ...(consentAvailable?[
        {title:"Authorize automatic memory for this session",value:"grant",description:"One hour, exact provider/model/HTTP destination; relevant notes and optional path hints"},
        {title:"Automatic memory consent status",value:"status",description:"Inspect the current local grant; no model request"},
        {title:"Revoke automatic memory consent",value:"revoke",description:"Stop future automatic disclosures for this session"},
      ]:[]),
      {title:"Back",value:"back"},
    ])
    if(choice==="back")return
    if(choice==="pattern-list"){
      const result=await run(["native-pattern-list","--project="+project],"",true)
      if(disposed||nativeMemoryProject(context)!==project)return
      const rows=result.data?.patterns
      if(result.data?.authority!=="none"||result.data.dispatched!==false||!Array.isArray(rows)||rows.length>20)
        throw new Error("Invalid local pattern inventory.")
      await dialog.alert({title:"Local project patterns",message:
        "Total: "+String(result.data.total??"unknown")+". Latest 20; use Forget a memory entry with its ID.\n"+
        (rows.map(r=>clean(String(r.id)+" "+String(r.kind)+" — "+(r.stale?"stale":"current file hashes")+
          "; "+String(r.file_count)+" files; TTL "+String(r.ttl_days)+" days\n"+String(r.text))).join("\n\n")||"No saved patterns.")})
      return
    }
    if(choice==="pattern-save"){
      const suggestions=nativePatternCandidates(context)
      const selected=await select("Review a local pattern before saving",[
        ...suggestions.map((r,i)=>({title:r.text,value:"candidate-"+i,description:r.kind+"; historical evidence only"})),
        {title:"Write an operator-reviewed pattern",value:"manual"},{title:"Back",value:"back"},
      ])
      if(selected==="back")return false
      const candidate=selected==="manual"?undefined:suggestions[Number(selected.slice(10))]
      const kind=candidate?.kind??await select("Project pattern category",
        ["convention","architecture","implementation","build-test","verified-solution","recurring-error","decision"]
          .map(value=>({title:value,value})))
      const text=await ask("Review and edit the pattern","No credentials, raw logs, or permissions. This is a note, not current proof.",candidate?.text)
      const files=relativeFiles(await ask("Evidence files","Distinct project-relative paths, separated by commas. Current file hashes invalidate this note on change."),false)
      if(!files.length||files.length>16)throw new Error("A pattern needs 1–16 project file references.")
      const ttl_days=Number(await select("Pattern retention",[7,30,60,90].map(n=>({title:n+" days",value:String(n)}))))
      if(bytes(JSON.stringify({kind,text,files,ttl_days}))>8192)throw new Error("Pattern exceeds input bound.")
      await confirm("Save this reviewed "+kind+" pattern locally for "+ttl_days+" days, bound to "+files.length+
        " current file hashes? No model request. Automatic retrieval still requires the existing exact-session/provider/destination consent.")
      if(disposed||nativeMemoryProject(context)!==project||
        context.ui?.router?.current?.()?.type!==route?.type||
        context.ui?.router?.current?.()?.sessionID!==sessionID||
        (stillAuthorized&&!stillAuthorized()))throw new Error("Native project or session changed; no pattern saved.")
      const result=await run(["native-pattern-save","--project="+project],JSON.stringify({kind,text,files,ttl_days}),true)
      if(disposed||nativeMemoryProject(context)!==project)return
      if(result.data?.authority!=="none"||result.data.dispatched!==false)throw new Error("Invalid local pattern result.")
      await dialog.alert({title:"Local project pattern",message:"Stored entry ID: "+clean(result.data.stored??"unknown")+". No model request."})
      return true
    }
    if(["grant","status","revoke"].includes(choice)){
      if(!consentAvailable)throw new Error("Open a session in the patched native TUI first.")
      const stillCurrent=()=>{
        if(disposed||nativeMemoryProject(context)!==project||
          context.ui?.router?.current?.()?.type!=="session"||
          context.ui.router.current().sessionID!==sessionID)return false
        if(!expectedModel)return true // Preserve the existing Settings entry.
        const current=context.ui?.model?.current?.()
        return current?.providerID===expectedModel.providerID&&current?.modelID===expectedModel.modelID&&
          current?.variant===expectedModel.variant&&context.data?.session?.root?.(sessionID)===sessionID&&
          context.data?.session?.status?.(sessionID)==="idle"&&
          context.data?.session?.pending?.list?.(sessionID)?.length===0
      }
      if(!stillCurrent())throw new Error("Session or model changed; no consent operation started.")
      const data={session:sessionID}
      if(choice==="grant"){
        const owner=context.data?.session?.get?.(sessionID)
        data.provider=expectedModel?.providerID??await ask("Exact native provider ID","The model selection is not changed.",
          typeof owner?.model?.providerID==="string"?owner.model.providerID:undefined)
        data.model=expectedModel?.modelID??await ask("Exact native model ID","Use the catalog ID, not a display label.",
          typeof owner?.model?.id==="string"?owner.model.id:undefined)
        data.target=verifiedTarget??await ask("Exact final HTTP request URL",
          "Enter the credential-free full inference URL, for example https://api.example.com/v1/chat/completions. No query, wildcard or API key.")
        data.paths=(await select("Include relevant project path hints?",[
          {title:"Notes only",value:"notes"},{title:"Notes and non-sensitive relative paths",value:"paths"}]))==="paths"
        if(!stillCurrent())throw new Error("Session or model changed; no consent operation started.")
        await confirm("Allow relevant saved notes"+(data.paths?" and lexical project paths":"")+
          " to be sent automatically for up to one hour, only from this session to "+
          data.provider+" / "+data.model+" at "+data.target+
          "? The provider may retain disclosed data. Revocation cannot recall earlier requests. "+
          "Only supported direct HTTP routes are eligible; no child/auxiliary requests.")
      }else if(choice==="revoke"){
        await confirm("Revoke future automatic memory disclosures for this session? Earlier requests are unchanged.")
      }
      if(!stillCurrent())throw new Error("Session, model or project changed; no consent operation started.")
      if(verifiedTarget&&(await resolveMemoryTarget(project,expectedModel))!==verifiedTarget)
        throw new Error("Effective destination changed; no consent operation started.")
      if(!stillCurrent())throw new Error("Session, model or project changed; no consent operation started.")
      const result=await run(["native-consent-"+choice,"--project="+project,
        "--consent-dir="+config.memoryConsentDir],JSON.stringify(data),true)
      if(!stillCurrent())return
      if(expectedModel&&choice==="grant"){
        if(result.data?.active!==true||result.data?.dispatched!==false||!Number.isSafeInteger(result.data.expires))throw new Error("Invalid grant result.")
        notify("Project memory authorized for this session. Sending the original request through the native route.")
        return true
      }
      await dialog.alert({title:"Automatic memory consent",message:result.data.active===true
        ? "Active local grant"+(result.data.target?" for "+clean(result.data.provider)+" / "+clean(result.data.model)+" at "+clean(result.data.target):"")+
          ". Expires: "+new Date(result.data.expires*1000).toISOString()+
          ". Actual disclosure is checked again at request time; unsupported routes stay off."
        : "No active grant. Earlier messages and provider requests are unchanged."})
      return
    }
    const input=await ask(
      choice==="prepare"?"Question for memory retrieval":choice==="save"?"Memory to save":"Memory entry ID",
      choice==="prepare"?"Local lookup only. Review the draft before copying it into the normal composer.":
        choice==="save"?"Store a non-sensitive project note. Do not include credentials.":"Enter the ID from a previous memory preview.",choice==="save"?noteDraft:undefined)
    if(bytes(input)>4096)throw new Error("Memory input exceeds 4096 bytes.")
    if(choice!=="prepare")await confirm(choice==="save"?
      "Persist this note in the private project memory store? No model request.":
      "Remove this exact memory entry from the project store? Previously sent messages are not deleted.")
    if(nativeMemoryProject(context)!==project||
        (requestedChoice&&context.ui?.router?.current?.()?.sessionID!==sessionID))
      throw new Error("Native project or session changed; no memory operation started.")
    const result=await run(["native-"+choice,"--project="+project],input,true)
    if(disposed||nativeMemoryProject(context)!==project)return
    if(choice==="prepare"){
      const data=result.data
      if(data?.authority!=="none"||data.dispatched!==false||typeof data.draft!=="string"||
          bytes(data.draft)>8192||!Number.isSafeInteger(data.entries)||data.entries<0)
        throw new Error("Invalid memory draft.")
      await dialog.alert({title:"Local memory draft — not submitted",message:
        "Relevant entries: "+data.entries+"\nReview and copy only the text you authorize into the native composer. "+
        "It may be sent to the selected provider and retained in native history. No automatic submission or report copy.\n\n"+clean(data.draft)})
    }else if(choice==="save"){
      await dialog.alert({title:"Local memory",message:"Stored entry ID: "+clean(result.data.stored??"unknown")})
    }else{
      await dialog.alert({title:"Local memory",message:"Entries removed: "+String(result.data.removed??0)+
        ". Earlier messages and reports are unchanged."})
    }
  }
  async function resolveMemoryTarget(project, model){
    if(!model||typeof context.client?.model?.memoryTarget!=="function")return
    try{
      const result=await context.client.model.memoryTarget({location:{directory:project},
        providerID:model.providerID,id:model.modelID,variant:model.variant})
      if(result?.location?.directory!==project||typeof result.data!=="string"||result.data.length>1024)return
      return result.data
    }catch{return undefined}
  }
  // Only the local composer invokes this callback. Retain the original draft
  // on any failed scope/transport check or declined consent.
  function nativeMemoryRequest(text){
    const action=projectMemoryAction(text)
    if(!action)return undefined
    return (async()=>{
      if(disposed)return "keep"
      if(settingsBusy||busy||active){
        notify("Finish the current CLI_OPEN action before requesting memory.","warning")
        return "keep"
      }
      const route=context.ui?.router?.current?.()
      const current=context.ui?.model?.current?.()
      const project=nativeMemoryProject(context)
      if(!project||route?.type!=="session"||
        context.data?.session?.root?.(route.sessionID)!==route.sessionID||
        context.data?.session?.status?.(route.sessionID)!=="idle"||
        context.data?.session?.pending?.list?.(route.sessionID)?.length!==0){
        notify("Project memory needs an idle original local root session. No access granted.","warning")
        return "keep"
      }
      if(action==="grant"&&(!current?.providerID||!current?.modelID)){
        notify("Select a native model first. No access granted.","warning")
        return "keep"
      }
      const expectedModel=current?{providerID:current.providerID,modelID:current.modelID,variant:current.variant}:undefined
      const sameScope=()=>!disposed&&nativeMemoryProject(context)===project&&context.ui?.router?.current?.()?.sessionID===route.sessionID&&
        (action!=="grant"|| (context.ui?.model?.current?.()?.providerID===expectedModel.providerID&&
          context.ui?.model?.current?.()?.modelID===expectedModel.modelID&&context.ui?.model?.current?.()?.variant===expectedModel.variant))
      settingsBusy=true
      try{
        if(action==="grant"){
          const target=await resolveMemoryTarget(project,expectedModel)
          if(!target||!sameScope()){
            notify("Cannot verify the exact supported HTTP destination or current scope. No memory access granted; edit or retry the request.","warning")
            return "keep"
          }
          return await nativeMemoryMenu("grant",expectedModel,target)===true?"submit":"keep"
        }
        if(!sameScope())return "keep"
        await nativeMemoryMenu(action,undefined,undefined,action==="save"&&text.includes(":")?text.slice(text.indexOf(":")+1).trim():undefined)
        return "consume"
      }catch(error){
        if(error!==cancelled&&!disposed)notify("Project memory consent was not completed. No request sent; check the current scope and supported HTTP route.","warning")
        return "keep"
      }finally{settingsBusy=false}
    })()
  }
  async function showNativeQualityEvidence(){
    const e=nativeQualityAdvice(context)
    await dialog.alert({title:"Native quality evidence",message:e?
      "Observed mutations: "+e.mutation+"; distinct recorded paths: "+e.files+
      "\nRecognized validator exits: "+e.checked+" zero, "+e.failed+" nonzero"+
      "\nUnsettled/unknown results: "+e.unknown+"; step/tool errors: "+e.toolErrors+
      "\nPlan items not completed: "+(e.openPlan??"unknown")+
      "\nValidator zero exits after last observed change: "+e.validationAfterChange+
      "\nFindings: "+(e.findings.join(", ")||"none in this bounded view")+
      "\nCached evidence only. Not proof of semantic acceptance, full coverage, dependency/API compatibility or current workspace state. Use native tools or the authorized N10 review for validation."
      :"No eligible current native task evidence."})
  }
  async function nativeLocalReview(action){
    if(disposed||settingsBusy||busy||active){
      if(!disposed)notify("Finish the current action before reviewing local evidence.","warning")
      return "keep"
    }
    settingsBusy=true
    try{
      const route=idleNativeRoute(),project=nativeMemoryProject(context)
      const root=context.data?.session?.get?.(route.sessionID)
      if(route.type!=="session"||!project||root?.id!==route.sessionID||root.parentID||root.revert)
        throw Error("An idle original local root session is required.")
      const sameScope=()=>!disposed&&nativeMemoryProject(context)===project&&
        sameRoute(route,idleNativeRoute())&&context.data?.session?.get?.(route.sessionID)?.id===route.sessionID&&
        !context.data.session.get(route.sessionID)?.parentID&&!context.data.session.get(route.sessionID)?.revert
      if(action==="quality"){
        const choice=await select("Native quality evidence — read only",[
          {title:"Review last task evidence",value:"review"},{title:"Back",value:"back"},
        ])
        if(choice==="back"||!sameScope())return "keep"
        await showNativeQualityEvidence()
        return "consume"
      }
      if(typeof config.memoryConsentDir!=="string")throw Error("Local pattern storage unavailable.")
      if(!sameScope())return "keep"
      return await nativeMemoryMenu("pattern-save",undefined,undefined,undefined,sameScope)===true?"consume":"keep"
    }catch(error){
      if(error!==cancelled&&!disposed)notify("Local review was not completed. Check the current session and available storage.","warning")
      return "keep"
    }finally{settingsBusy=false}
  }
  function nativeOperatorRequest(text){
    const local=localReviewIntent(text)
    if(local)return nativeLocalReview(local)
    const mode=guardedReviewIntent(text)?"review":guardedDelegationIntent(text)?"budget":undefined
    if(!mode)return typeof config.memoryConsentDir==="string"?nativeMemoryRequest(text):undefined
    return (async()=>{
      if(disposed||settingsBusy||busy||active){
        if(!disposed)notify("Finish the current action before opening a guarded session.","warning")
        return "keep"
      }
      settingsBusy=true
      try{
        await guardedNativeMenu(mode)
        // The launcher opens the approved existing session; no automatic task replay.
        return "keep"
      }catch(error){
        if(error!==cancelled&&!disposed)notify("Guarded action needs an idle local root and an applicable approved budget profile"+(mode==="review"?" and review plan":"")+". Nothing started.","warning")
        return "keep"
      }finally{settingsBusy=false}
    })()
  }
  if(config.nativeExtension&&!config.nativeSession&&typeof context.ui?.onProjectMemoryRequest==="function")
    unsubscribeMemoryRequest=context.ui.onProjectMemoryRequest(nativeOperatorRequest)
  function idleNativeRoute(){
    const route=context.ui.router?.current?.()
    const observation=nativeSessionObservation(context)
    if(observation.status==="observed" && observation.activity==="idle" && observation.cachedPending===0 &&
        route?.type==="session")return {type:"session",sessionID:route.sessionID}
    if(observation.status==="no-active-session" && route?.type==="home")return {type:"home"}
    throw new Error("Finish or cancel active native work and return to the native home or an idle session.")
  }
  const sameRoute=(a,b)=>a.type===b.type && a.sessionID===b.sessionID
  async function guardedNativeMenu(requestedMode){
    const route=idleNativeRoute()
    if(route.type!=="session" || !nativeMemoryProject(context))
      throw new Error("Open the exact existing local root session first.")
    const owner=context.data?.session?.get?.(route.sessionID)
    if(!owner || owner.parentID)throw new Error("Select a root native session.")
    const project=nativeMemoryProject(context)
    const model=context.ui?.model?.current?.()
    const selectedModel=model?{providerID:model.providerID,modelID:model.modelID,variant:model.variant}:undefined
    if(requestedMode){
      if(!selectedModel?.providerID||!selectedModel?.modelID)throw new Error("Select a native model first.")
      const choice=await select(requestedMode==="review"?"Revisión aislada — autorización existente":"Delegación supervisada — autorización existente",[
        {title:"Usar un perfil de presupuesto ya aprobado",value:"existing"},
        {title:"No tengo un perfil aplicable / cancelar",value:"back"},
      ])
      if(choice==="back"){
        notify("Sin perfil aprobado aplicable no se inicia la acción supervisada.","warning")
        return false
      }
    }
    const budgetProfile=absolute(await ask("Private N09 budget profile",
      "Existing canonical owner-only absolute JSON path; no profile or budget is created here."))
    const mode=requestedMode??await select("Guarded native mode",[
      {title:"Shared budget / Explore (only if authorized by the profile)",value:"budget"},
      {title:"Shared budget and existing N10 review plan",value:"review"},
      {title:"Back",value:"back"},
    ])
    if(mode==="back")return false
    const reviewPlan=mode==="review"?absolute(await ask("Private N10 review plan",
      "Existing approved absolute plan path; validation still starts explicitly in the guarded TUI.")):null
    await confirm("Exit the ordinary TUI and open guarded session "+route.sessionID+
      " with the selected existing N09 profile"+(reviewPlan?" and N10 plan":"")+
      "? All exact-target, budget, permission and plan checks remain. No new inference or review is submitted here. "+
      "Finish other active work first; ordinary launch preferences do not carry into the guarded route."+
      (requestedMode==="budget"?" The original task is not replayed; submit it in the guarded session after its admission checks.":requestedMode==="review"?" The approved plan must pass launcher admission. Review does not start on restart; use the existing guarded review action.":""))
    const current=context.ui?.model?.current?.()
    if(!sameRoute(route,idleNativeRoute()) || nativeMemoryProject(context)!==project||
       (requestedMode&&(current?.providerID!==selectedModel.providerID||current?.modelID!==selectedModel.modelID||current?.variant!==selectedModel.variant)))
      throw new Error("Session, project or model changed; no guarded launch.")
    handoff(config,{action:"guarded-native",session:route.sessionID,budgetProfile,reviewPlan,approved:true},context)
    return true
  }
  async function extensionSettings(){
    for(;;){
      const desired=readSettings(preferences)
      const choice=await select("CLI_OPEN Settings — "+(persistent?"saved preferences":"session preferences"),[
        {title:"Native session and history",value:"native-session",description:"Read the active native session cache without copying messages"},
        {title:"Pair Device supervision",value:"pair-supervision",description:"Read pairing policy; native Pair Device and explicitly approved supervised scope remain separate"},
        ...(updateChannel?[{title:"CLI_OPEN updates",value:"own-update",description:"Exact main revision, CI and unchanged pins; prepare only after approval"}]:[]),
        {title:"Native project memory",value:"native-memory",description:"Retrieve, save or forget locally; authorize/revoke automatic memory in a patched source session"},
        {title:"Context diagnostics: "+(desired.metrics?"on":"off"),value:"metrics",description:"Display measurements in supervised reports"},
        {title:"Selective project memory: "+(desired.memory?"on":"off"),value:"memory",description:"Preference for supervised ChatGPT; disclosure confirmed at launch"},
        {title:"Automatic analysis workers: "+(desired.delegate?"on":"off"),value:"delegate",description:"Optional extra account requests in supervised sessions"},
        ...(config.nativePolicy ? [
          {title:"Token economy: "+settingStatus(desired.economy,launchedPolicy.economy),value:"economy",description:"Native context economy, model guidance, JSON checks, planning and recovery (candidate; ordinary runtime)"},
          {title:"Adaptive Linux resources: "+settingStatus(desired.resourceGovernor,launchedPolicy.resourceGovernor),value:"resourceGovernor",description:"Opt-in one-hour governed source TUI; CPU/RAM/process limits, admission and cleanup"},
          {title:"Native token metrics: "+settingStatus(desired.tokenMetrics,launchedPolicy.tokenMetrics),value:"tokenMetrics",description:"Numeric native observations, not billing"},
          {title:"Patched source (MCP discovery / project memory): "+settingStatus(desired.sourceDiscovery,launchedPolicy.sourceDiscovery),value:"sourceDiscovery",description:"Select patched runtime only; memory consent and tool permissions remain separate"},
          {title:"Runtime presets",value:"preset",description:"Stage ordinary preferences; never enables guarded work or disclosure"},
          ...(persistent?[{title:"Remember applied runtime on startup: "+(desired.restoreOnLaunch?"on":"off"),value:"restore",description:"Only explicitly applied ordinary settings; never scopes or grants"}]:[]),
          {title:"Open existing guarded budget / review session",value:"guarded-native",description:"Choose an existing private N09 profile and optional N10 plan, with explicit approval"},
          {title:"Apply native runtime preferences",value:"apply-native",description:"Explicitly reopen native UI using verified source or pinned original; no session replay"},
          {title:"Runtime policy status",value:"policy-status",description:"Compare saved preferences with launcher-selected settings; not provider qualification"},
          {title:"Adaptive reasoning: "+(desired.reasoning?desired.reasoning.maxEffort+" ceiling / saved":"off / saved")+
            " — "+(launchedPolicy.reasoning?"active selection":"not selected"),value:"reasoning",description:"Configure exact provider/model; activate through Apply native runtime preferences"},
          {title:"Model routing advice: "+routing().mode,value:"routing-advice",description:"Local native-catalog suggestions after ordinary turns; never changes model or provider"},
          {title:"Quality evidence: "+(qualityEnabled()?"on":"off"),value:"quality-evidence",description:"Review observed changes, native validator results, unfinished work and evidence gaps"},
          {title:"Smart workflows / native Skills",value:"smart-skills",description:"Inspect relevant native skill metadata; ordinary workflow guidance uses applied Token economy"},
          {title:"Execution environment: "+(launchedPolicy.economy?"native hints selected":"native hints off"),value:"environment",description:"Existing platform diagnostics and ordinary native environment observations"},
          {title:"Local analysis cache: "+(launchedPolicy.economy?"selected":"off"),value:"analysis-cache",description:"Bounded native read analysis; never caches file contents or skips permission checks"},
          {title:"Coordinated parallel research: "+(launchedPolicy.economy?"ordinary guidance selected":"ordinary guidance off"),value:"parallel-research",description:"Automatic Explore requires an existing approved N09 family; read-only scope collision checks"},
          {title:"Review native adaptive reasoning configuration",value:"reasoning-config",description:"Generate a model-specific native config fragment; not applied"},
          {title:"Review native delegation configuration",value:"delegation-config",description:"Generate an off/manual policy fragment; no automatic delegation"},
          {title:"Review native context plugin configuration",value:"context-config",description:"Generate the original-engine context policy fragment; not applied"},
        ]:[]),
        ...(config.accountLimits ? [
          {title:"Account request limit: "+accountLimits(desired,config.accountLimits).requests,value:"accountRequests",description:"Cap for next explicitly approved ChatGPT session"},
          {title:"Account lifetime: "+accountLimits(desired,config.accountLimits).seconds+" s",value:"accountSeconds",description:"Cap for next session"},
          {title:"Account output stop threshold: "+accountLimits(desired,config.accountLimits).output,value:"accountOutput",description:"Reported output threshold, not upstream hard limit"},
        ]:[]),
        {title:"Read / Code Mode scope ("+approvedFiles.length+" files)",value:"files",description:"Optional selected files for the supervised session"},
        {title:"Skill scope ("+approvedSkills.length+" skills)",value:"skills",description:"Optional authorized local skill documents"},
        {title:"Connect supervised ChatGPT",value:"login",description:"Separate supervised OAuth profile; native /connect is unchanged"},
        {title:"Start supervised ChatGPT",value:"start",description:"Separate bounded session; native /models is unchanged"},
        {title:"Advanced CLI_OPEN control center",value:"advanced",description:"Diagnostics and existing supervised operations"},
        {title:"Back",value:"back"},
      ])
      if(choice==="back")return
      if(choice==="own-update"){await ownUpdateMenu()}
      else if(choice==="pair-supervision"){
        const pair=pairActions(context)
        if(!pair.length){
          await dialog.alert({title:"Pair Device supervision",message:
            "Ordinary native Pair Device remains unchanged. CLI_OPEN supervised mobile access is not enabled in this session. "+
            "The advanced dashboard is available only in an explicitly approved supervised text-session with private LAN and trusted TLS. "+
            "No public service, tunnel, credential, or persistent remote grant is created by Settings."})
        }else{
          const selected=await select("Pair Device supervision",[
            {title:"Read current pairing status",value:"cli-open.pair-status"},
            {title:"Revoke device access",value:"cli-open.pair-revoke"},
            {title:"Back",value:"back"},
          ])
          const action=pair.find(item=>item.id===selected)
          if(action)await action.run()
        }
      }else if(choice==="native-memory"){await nativeMemoryMenu()}
      else if(choice==="native-session"){
        const observation=nativeSessionObservation(context)
        await dialog.alert({title:"Native session and history",message:
          observation.status==="observed"
            ? "Source: native OpenCode session cache.\nActivity: "+observation.activity+
              "\nCached messages: "+(observation.cachedMessages ?? "unknown")+
              "\nCached pending entries: "+(observation.cachedPending ?? "unknown")+
              "\nCounts are not proof of complete history. Ordinary sessions do not yet enforce CLI_OPEN supervised budgets."
            : "No active native session available in the current view. Open a session using the original OpenCode session selector."})
      }else if(["metrics","memory","delegate","economy","tokenMetrics","sourceDiscovery","resourceGovernor"].includes(choice)){
        await updatePreferences(draft=>{draft[choice]=draft[choice]!==true})
        showContextMetrics=readSettings(preferences).metrics
      }else if(choice==="preset"){
        const preset=await select("Stage ordinary runtime preferences",[
          {title:"Efficient native (economy + patched discovery)",value:"efficient"},
          {title:"Pinned original (disable launcher-managed source options)",value:"original"},
          {title:"Back",value:"back"},
        ])
        if(preset!=="back"){
          await updatePreferences(draft=>{
            draft.economy=preset==="efficient"
            draft.sourceDiscovery=preset==="efficient"
            draft.tokenMetrics=false
            draft.resourceGovernor=false
            draft.reasoning=null
          })
          notify("Preset staged. Apply native runtime preferences to activate.")
        }
      }else if(choice==="restore"){
        if(!persistent)throw new Error("Native preference storage unavailable.")
        if(desired.restoreOnLaunch){
          await updatePreferences(draft=>{draft.restoreOnLaunch=false;delete draft.approvedPolicy})
          notify("Startup restore disabled; the current runtime is unchanged.")
        }else{
          await confirm("Remember only ordinary runtime preferences after you explicitly apply them? "+
            "Later ordinary CLI_OPEN launches can restore this selection; no memory grants, budget profiles, review plans, credentials or permissions are saved.")
          await updatePreferences(draft=>{draft.restoreOnLaunch=true;delete draft.approvedPolicy})
          notify("Startup restore staged. Apply runtime preferences to remember the selection.")
        }
      }else if(choice==="guarded-native"){
        if(await guardedNativeMenu())return
      }else if(choice==="policy-status"){
        const next=nativePolicy(desired)
        await dialog.alert({title:"Native runtime policy",message:
          "Launcher-selected: "+JSON.stringify(launchedPolicy)+"\nRuntime route: "+
          (Object.values(launchedPolicy).some(Boolean)?"patched source (progressive discovery available)":"pinned original")+
          "\nSaved for explicit apply: "+JSON.stringify(next)+
          "\nStartup restore: "+(desired.restoreOnLaunch?JSON.stringify(approvedNativePolicy(preferences.approvedPolicy)??"awaiting explicit apply"):"off")+
          "\nProject memory: "+(config.memoryConsentDir?"scoped consent available in a local session":"local draft only")+
          "\nN09/N07/N10: separate guarded profile/plan; no authority in ordinary mode."+
          "\nThese are launch settings, not verified provider support, permission grants or measured savings. "+
          "Any source policy selects the verified patched runtime; native Code Mode permission and MCP configuration remain authoritative. "+
          "Automatic reasoning uses declared variants only for the exact selected model, with no extra classifier call; unsupported and manual variants stay native."})
      }else if(choice==="reasoning"){
        const mode=await select("Adaptive reasoning for the normal native composer",[
          {title:"Configure automatic effort for an exact model",value:"configure"},
          {title:"Disable launcher-managed adaptive reasoning",value:"off"},
          {title:"Back",value:"back"},
        ])
        if(mode==="off")await updatePreferences(draft=>{draft.reasoning=null})
        else if(mode==="configure"){
          const route=context.ui?.router?.current?.()
          const model=route?.type==="session"?context.data?.session?.get?.(route.sessionID)?.model:undefined
          const providerID=await ask("Exact native provider ID","No provider switch or classifier inference.",
            desired.reasoning?.providerID??model?.providerID)
          const modelID=await ask("Exact native model ID","Manual native variants still take precedence.",
            desired.reasoning?.modelID??model?.id)
          const maxEffort=await select("Maximum automatic reasoning effort",["low","medium","high"].map(value=>({title:value,value})))
          const next=reasoningSelection({providerID,modelID,maxEffort})
          if(!next)throw new Error("Invalid N06 provider/model/effort selection.")
          await updatePreferences(draft=>{draft.reasoning=next})
          notify("Adaptive reasoning saved. Apply native runtime preferences to activate.")
        }
      }else if(choice==="parallel-research"){
        const action=await select("Native coordinated parallel research",[
          {title:"Review coordination policy",value:"status"},
          {title:"Open existing guarded budget / Explore session",value:"guarded"},
          {title:"Back",value:"back"},
        ])
        if(action==="status")await dialog.alert({title:"Native coordinated parallel research",message:
          "Ordinary guidance: "+(launchedPolicy.economy?"selected at launch":"off; apply Token economy")+
          "\nDefault: one agent. CLI_OPEN managed automatic parallel Explore is blocked outside an approved N09 family. Original native subagent permissions remain separate. "+
          "The guarded family admits at most two read-only children under the existing shared limits; declared scopes must not overlap. "+
          "Native Jobs deliver progress/results; no polling, child replay, automatic writes or merge. "+
          "A declared scope is not a filesystem permission or proof of independence. Candidate; workstation qualification pending."})
        else if(action==="guarded" && await guardedNativeMenu())return
      }else if(choice==="analysis-cache"){
        await dialog.alert({title:"Local analysis cache",message:"Policy: "+(launchedPolicy.economy?"selected at launch":"off; apply Token economy")+
          "\nOrdinary local text paging only. Fresh native read every time; reuses numeric chunk analysis for exact matching bytes. 64 entries per native location, 60-second TTL, RAM only. No raw content, command result, model output, history or permission cached. "+
          "Enable native token metrics and debug logging for aggregate hit/miss/bypass counters. Actual savings are not yet benchmarked."})
      }else if(choice==="environment"){
        await dialog.alert({title:"Execution environment",message:"Native environment hints: "+(launchedPolicy.economy?"selected at launch":"off; apply Token economy")+
          "\nAutomatic local root markers, executable names, platform and default shell hints are advisory; no versions, dependencies or service state are guaranteed. "+
          "Native tools retain permission checks and actual shell selection. Existing Diagnostics (doctor) reports platform/resource policy; no automatic installation or privilege escalation."})
      }else if(choice==="smart-skills"){
        const route=context.ui?.router?.current?.()
        if(!nativeMemoryProject(context))throw new Error("Open the original local project first.")
        const location=route?.type==="session"?context.data?.session?.get?.(route.sessionID)?.location:context.data?.location?.default?.()
        const query=await ask("Find relevant native Skills","Local cached names and descriptions only. Empty shows up to 12. No installation, provider call or skill load.","",true)
        if(!nativeMemoryProject(context)||context.ui?.router?.current?.()?.sessionID!==route?.sessionID)return
        const rows=skillCatalogSummary(context.data?.location?.skill?.list?.(location),query)
        await dialog.alert({title:"Smart workflows / native Skills",message:
          "Automatic workflow guidance: "+(launchedPolicy.economy?"selected at launch":"off; enable and apply Token economy")+
          "\nDevelopment, debugging, refactoring, documentation, audit and validation use available native tools. "+
          "Skill metadata is not permission or activation evidence. The original skill tool and native permissions govern loading.\n\n"+
          (rows===undefined?"Native skill cache unavailable.":rows.map(r=>clean(r.id+" — "+r.name+(r.manualOnly?" (manual only)":""))).join("\n")||"No matching cached skills.")})
      }else if(choice==="quality-evidence"){
        const selected=await select("Native quality evidence — read only",[
          {title:qualityEnabled()?"Disable automatic evidence notice":"Enable automatic evidence notice",value:"toggle"},
          {title:"Review last task evidence",value:"review"},{title:"Back",value:"back"},
        ])
        if(selected==="toggle")await updatePreferences(draft=>{draft.qualityEvidence=!qualityEnabled()})
        else if(selected==="review")await showNativeQualityEvidence()
      }else if(choice==="routing-advice"){
        const current=routing()
        const mode=await select("Model routing advice — advisory only",[
          ...["off","economy","balanced","advanced"].map(value=>({title:value,value})),
          {title:"Review current session and catalog",value:"review"},
          {title:"Back",value:"back"},
        ])
        if(mode==="review"){
          const result=nativeRouteAdvice(context,current)
          const message=result?.status==="candidate"||result?.status==="no-match"
            ? "Catalog only; no provider entitlement, quota or billing guarantee. Estimated single step, not a total budget.\n"+
              "Required input/output: "+result.requirements.input+"/"+result.requirements.output+
              "; observed usage: "+(result.requirements.observed?"yes":"no")+
              "; latest first token: "+(result.firstTokenMs===null?"unknown":result.firstTokenMs+" ms")+"\n"+
              (result.candidates.map(r=>r.providerID+"/"+r.id+" — $"+r.estimate.toFixed(6)+"/step"+(r.current?" (current)":"")).join("\n")||"No eligible known-price model within the advisory ceiling.")+
              "\nManual native model selection is required; no replay."
            : result?.message??"No eligible active ordinary root session or cached catalog/history."
          await dialog.alert({title:"Native model routing advice",message})
        }else if(mode!=="back"){
          if(mode==="off")await updatePreferences(draft=>{draft.routing={...current,mode}})
          else{
            const maxStepUsd=Number(await select("Maximum estimated USD per step (not a hard budget)",
              [0,0.01,0.02,0.05,0.1,0.25,1].map(n=>({title:n===0?"Declared zero-price models only":"$"+n,value:String(n)}))))
            const providerID=await ask("Preferred provider (optional)","Exact native provider ID, e.g. your configured local provider. Empty: selected model's provider. Advice only; no destination authorization.",current.providerID??"",true)
            const next=routingPreferences({mode,maxStepUsd,providerID})
            if(providerID&&next.providerID!==providerID)throw new Error("Invalid provider ID.")
            await updatePreferences(draft=>{draft.routing=next})
            notify("Routing advice saved; native model selection and permissions unchanged.")
          }
        }
      }else if(choice==="reasoning-config"){
        const provider=await ask("Exact native provider ID","Use the existing native model catalog; no provider will be switched.")
        const modelID=await ask("Exact native model ID","Configuration preview only; no inference.")
        const effort=await select("Maximum declared reasoning variant",["low","medium","high"].map(value=>({title:value,value})))
        await show("Native reasoning fragment — not applied",await run(["native-reasoning-config","--provider="+provider,
          "--model="+modelID,"--max-effort="+effort]))
      }else if(choice==="delegation-config"){
        const mode=await select("Native delegation policy preview",[
          {title:"Off",value:"off"},{title:"Manual with native approval",value:"manual"}])
        await show("Native delegation fragment — not applied",await run(["native-delegation-config","--mode="+mode]))
      }else if(choice==="context-config"){
        await show("Native context fragment — not applied",await run(["native-context-config"]))
      }else if(choice==="apply-native"){
        const next=nativePolicy(readSettings(preferences))
        const route=idleNativeRoute()
        const restore=readSettings(preferences).restoreOnLaunch
        await confirm("Reopen the native TUI with "+JSON.stringify(next)+
          (restore?" and remember this applied selection for future ordinary launches":"")+
          "? Finish other active work first. Any selected source option requires the prepared exact-pin candidate. "+
          "This action does not submit a prompt, replay a selected session or log in. Normal native startup behavior and permissions remain unchanged.")
        if(!sameRoute(route,idleNativeRoute()) || JSON.stringify(nativePolicy(preferences))!==JSON.stringify(next) ||
            readSettings(preferences).restoreOnLaunch!==restore)
          throw new Error("Native state or staged preferences changed; no runtime handoff.")
        if(persistent){
          await updatePreferences(draft=>{
            if(JSON.stringify(nativePolicy(draft))!==JSON.stringify(next) || readSettings(draft).restoreOnLaunch!==restore)
              throw new Error("Saved preferences changed; no runtime handoff.")
            if(restore)draft.approvedPolicy=next
            else delete draft.approvedPolicy
          })
        }
        if(!sameRoute(route,idleNativeRoute()))throw new Error("Session changed; no runtime handoff.")
        handoff(config,{action:"native-policy",...next,approved:true},context)
        return
      }else if(["accountRequests","accountSeconds","accountOutput"].includes(choice)){
        const keys={accountRequests:["requests",1,8],accountSeconds:["seconds",1,300],accountOutput:["output",512,32768]}
        const [key,min,max]=keys[choice]
        const ceiling=accountLimits({accountRequests:8,accountSeconds:300,accountOutput:32768},config.accountLimits)[key]
        const raw=await ask("Next supervised account limit","Integer "+min+"–"+Math.min(max,ceiling)+
          "; does not authorize a request.",String(accountLimits(desired,config.accountLimits)[key]))
        const value=Number(positive(raw,Math.min(max,ceiling)))
        if(value<min)throw new Error("Invalid account limit.")
        await updatePreferences(draft=>{draft[choice]=value})
      }else if(choice==="files"){
        approvedFiles=relativeFiles(await ask("Optional supervised source files","Relative paths separated by commas. Leave empty to disable selected read / Code Mode.",approvedFiles.join(","),true),true)
      }else if(choice==="skills"){
        const value=await ask("Optional supervised skills","Absolute SKILL.md paths separated by commas. Leave empty to disable selected skills.",approvedSkills.join(","),true)
        const selected=value.trim()?value.split(",").map(x=>absolute(x.trim())):[]
        if(selected.length>4||new Set(selected).size!==selected.length)throw new Error("Select up to four distinct skills.")
        approvedSkills=selected
      }else if(choice==="login"){await actions.accountConnect();return}
      else if(choice==="start"){await actions.accountStart();return}
      else if(choice==="advanced"){await open();return}
    }
  }
  const entries = [
    ...(config.accountLauncher?[["accountConnect","Connect ChatGPT","Official OAuth; no inference"],["accountStart","Choose model and open native ChatGPT","One approved session with optional selected files and skills"]]:[]),
    ["doctor", "Diagnostics", "Read-only readiness, platform and Pair Device boundary"],
    ["interview", "Model diagnosis (local first)", "Same nine questions; one authorized text request; no tools"],
    ["modelAdvice", "Model capacity guidance", "Native catalog limits and variants; no automatic model switch"],
    ["plan", "Active profile", "Current supervisor capabilities"],
    ["catalog", "ChatGPT models", "Existing private OAuth profile"],
    ["providerProbe", "Local provider qualification", "Fixed synthetic text and tool protocol; no project disclosure"],
    ["accountProbe", "ChatGPT native read qualification", "Explicitly approved synthetic read, at most two account requests"],
    ["ask", "ChatGPT text question", "Explicit approval; optional selected files"],
    ["guidedAccount", "ChatGPT guided task (preview)", "Answer or request selected files; explicit second approval"],
    ["chat", "ChatGPT conversation", "Bounded local continuity"],
    ["local", "Local supervised tools", "Read, search, Code Mode, selected skills or workers"],
    ["guided", "Guided local task (preview)", "Model recommends a read-only profile; user approves exact scope"],
    ["capabilities", "Inspect capabilities", "Read-only profile inventory without inference"],
    ["localDevelop", "Local development candidate (preview)", "Local proposal and isolated fixed unittest; no publication"],
    ["develop", "ChatGPT development and correction", "OAuth reviewed edits; isolated Python tests; no push"],
    ["memory", "Project memory", "Local selective context and path lookup"],
    ["skills", "Find skills", "Public catalog search only"],
    ["settings", "Display settings", "Optional context diagnostics; no inference"],
  ]
  async function open() {
    if (disposed || busy) return
    busy = true
    try {
      const choice = await select("CLI_OPEN — supervised control center", entries.map(([value, title, description]) => ({ value, title, description })))
      await actions[choice]()
    } catch (error) {
      if (error !== cancelled && !disposed) notify(clipped(error instanceof Error ? error.message : "Operation failed.", 1000), "error")
    } finally { busy = false }
  }
  if (typeof registerDirect === "function" && config.localProfile && config.localModel) {
    directView = registerDirect({submit:directTurn,permissions:directPermissions,newConversation:directNew,
      cancel:()=>active?.cancel(),scope:()=>localConversation?.directScope?.label ?? "Not authorized",
      model:clean(config.localModel),control:open})
  }
  context.keymap.layer(() => ({
    mode: "global",
    commands: config.nativeExtension ? [
      {id:"cli-open.settings",title:"CLI_OPEN settings",group:"CLI_OPEN",palette:true,
        slash:{name:"cli-open-settings"},run:async()=>{
          if(disposed||busy||active||settingsBusy)return
          settingsBusy=true
          // open() owns its own busy state when the advanced menu is chosen.
          try{await extensionSettings()}catch(error){
            if(error!==cancelled&&!disposed)notify(clipped(error instanceof Error?error.message:"Settings unavailable.",1000),"error")
          }finally{settingsBusy=false}
        }},
      ...(updateChannel?[{id:"cli-open.update",title:"Update CLI_OPEN",group:"CLI_OPEN",palette:true,
        slash:{name:updateChannel==="managed"?"update":"cli-open-update"},run:async()=>{
          if(disposed||busy||active||settingsBusy)return
          settingsBusy=true
          try{await ownUpdateMenu()}catch(error){
            if(error!==cancelled&&!disposed)notify(clipped(error instanceof Error?error.message:"Update unavailable.",1000),"error")
          }finally{settingsBusy=false}
        }}]:[]),
    ] : [
      { id: "cli-open.control", title: "CLI_OPEN control center", group: "CLI_OPEN", palette: true,
        slash: { name: "cli-open" }, run: open },
      ...(config.accountLauncher?[
        {id:"cli-open.account-connect",title:"CLI_OPEN connect ChatGPT",group:"CLI_OPEN",palette:true,suggested:true,
          slash:{name:"cli-open-connect"},run:()=>diagnosticTurn("accountConnect")},
        {id:"cli-open.account-models",title:"CLI_OPEN choose ChatGPT model",group:"CLI_OPEN",palette:true,suggested:true,
          slash:{name:"cli-open-models"},run:()=>diagnosticTurn("accountStart")}
      ]:[]),
      { id: "cli-open.cancel", title: "CLI_OPEN cancel", group: "CLI_OPEN", palette: true,
        slash: { name: "cli-open-cancel" }, enabled: () => Boolean(active), run: () => active?.cancel() },
      { id: "cli-open.local-chat", title: "CLI_OPEN supervised conversation", group: "CLI_OPEN", palette: true,
        slash: { name: "cli-open-chat", arguments: true }, run: supervisedTurn },
      { id: "cli-open.local-revoke", title: "CLI_OPEN clear conversation context", group: "CLI_OPEN", palette: true,
        slash: { name: "cli-open-revoke" }, enabled: () => Boolean(localConversation && !localConversation.fresh), run: revokeConversation },
      { id: "cli-open.local-new", title: "CLI_OPEN switch conversation", group: "CLI_OPEN", palette: true,
        slash: { name: "cli-open-new" }, enabled: () => !busy, run: () => { localConversation = undefined; directView?.clear?.() } },
      { id: "cli-open.local-status", title: "CLI_OPEN conversation status", group: "CLI_OPEN", palette: true,
        slash: { name: "cli-open-status" }, enabled: () => Boolean(localConversation && !localConversation.fresh), run: () => inspectConversation(false) },
      { id: "cli-open.local-resolve", title: "CLI_OPEN acknowledge uncertain turn", group: "CLI_OPEN", palette: true,
        slash: { name: "cli-open-resolve" }, enabled: () => Boolean(localConversation && !localConversation.fresh), run: () => inspectConversation(true) },
      { id: "cli-open.local-no-history", title: "CLI_OPEN turn without history", group: "CLI_OPEN", palette: true,
        slash: { name: "cli-open-chat-no-history", arguments: true }, run: input => supervisedTurn(input, true) },
      { id: "cli-open.provider-probe", title: "CLI_OPEN local provider qualification", group:"CLI_OPEN",
        palette:true, slash:{name:"cli-open-provider-probe"}, enabled:()=>!busy && !active && Boolean(config.localProfile),
        run:()=>diagnosticTurn("providerProbe") },
      { id: "cli-open.account-probe", title: "CLI_OPEN ChatGPT native read qualification", group:"CLI_OPEN",
        palette:true, slash:{name:"cli-open-chatgpt-probe"}, enabled:()=>!busy && !active && Boolean(config.profile),
        run:()=>diagnosticTurn("accountProbe") },
      { id: "cli-open.quick-local", title: "CLI_OPEN quick local question", group: "CLI_OPEN", palette: true,
        slash: { name: "cli-open-ask", arguments: true }, run: quickTurn },
      ...[
        ["code-mode", "batch", "Bounded read-only Code Mode"],
        ["skill", "skill", "Use an explicitly selected local Skill"],
        ["delegate", "delegate", "Supervised serial worker task"],
        ["delegate-auto", "delegate-auto", "Two approved independent worker tasks"],
      ].map(([name, mode, title]) => ({
        id: "cli-open." + name, title: "CLI_OPEN " + title, group: "CLI_OPEN",
        palette: true, slash: { name: "cli-open-" + name, arguments: true },
        enabled: () => !busy && !active && Boolean(config.localProfile),
        run: input => scopedTurn(mode, input),
      })),
      ...pairActions(context),
      ...(config.nativeSession ? [{id:"cli-open.native-session",title:"CLI_OPEN reopen supervised session",
        group:"CLI_OPEN",palette:true,slash:{name:"cli-open-session"},
        run:()=>context.ui.router.navigate({type:"session",sessionID:config.nativeSession.session})}] : []),
      ...(directView ? [{id:"cli-open.direct-chat",title:"CLI_OPEN direct local chat",group:"CLI_OPEN",palette:true,
        run:()=>directView.open()}] : []),
    ],
  }))
  if(updateChannel){
    void checkOwnUpdate(true)
    updateTimer=setInterval(()=>void checkOwnUpdate(true),15*60*1000)
    updateTimer.unref?.()
  }
  if (directView) directView.open()
  else if(config.nativeExtension) { /* Keep the ordinary native home and palette free of startup dialogs/toasts. */ }
  else if (config.accountLauncher) notify("Optional supervised account: /cli-open-connect, then /cli-open-models. Native /connect and /models are not replaced.")
  else if (config.nativeSession) notify("Native supervised text session. If the home screen appears, use /cli-open-session. No new session or scope is granted.")
  else notify(config.localModel ? "Supervised local model: " + clean(config.localModel) +
    ". Type /cli-open-ask followed by a message. Plain native chat is not supervised." :
    "Open /cli-open or Ctrl+P. Only CLI_OPEN actions are supervised.")
  return async () => {
    disposed = true
    if(updateTimer)clearInterval(updateTimer)
    const checking=updateOperation
    checking?.cancel()
    if(checking)await checking.done.catch(()=>{})
    if(typeof unsubscribeRouting==="function")unsubscribeRouting()
    if(typeof unsubscribeMemoryRequest==="function")unsubscribeMemoryRequest()
    directView?.dispose?.()
    const operation = active
    operation?.cancel()
    if (operation) await operation.done.catch(() => {})
  }
}

export default { id: "cli-open.control-center", setup: context => registerPanel(context) }
