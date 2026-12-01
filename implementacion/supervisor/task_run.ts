import { emitTrace, importStart } from "./task_trace"
import { join, resolve } from "node:path"
import { AbsolutePath, EnvironmentFiles, Location, Model, Provider, Session, Workspace } from "@opencode/sdk/effect"
import { makeMemoryDriver } from "@opencode/core/environment/index"
import { DateTime, Effect, Layer } from "effect"
import { identityPlugin as createIdentityPlugin } from "./task_identity"
import { createTaskHost, nativeSessionFacts, supervisedCompactionOverride } from "./task_sdk"
import { projectScope } from "./task_project"
import type { localToolGuard } from "./responses_tool_guard.mjs"
import { observeLoop, prepareRequest, rescueRequest, describeExposure, describeRegistry, prepareReadAnswer, prepareLocalGeneration, compareRequestComponents } from "./task_request_policy.mjs"
import { observeChatFinish } from "./sse_frames.mjs"
import type { Delegation } from "./task_delegation"
import type { Permission } from "@opencode/core/permission"
// Optional MCP implementation and its process adapter are loaded only for MCP tasks.
const entryAt = performance.now()

// The supervisor supplies the private profile by pipe. Only offsets are appended
// to its fixed, read-only Bubblewrap command.
const settings = await Bun.stdin.json() as {
  session: string; workspace: string; directory: string; database: string
  worker: string[]; size: number; port: number; model: string; bearer: string; recover: boolean; resume: boolean
  startupTrace?: boolean
  remoteRead?: boolean
  userInstruction?: string
  structuredProposal?: boolean
  jsonAnswerAfter?: string
  jsonReadReport?: boolean
  infoReport?: "identity" | "capabilities"
  sampling?: { temperature?: number; seed?: number }
  responses?: boolean
  informational?: boolean
  capabilities?: { profile: string; allowedTools: string[]; identity: string; singleFile: boolean
    informational?: boolean; loopGuard?: { limit: number; rescue: boolean } | null }
  budget: { context_tokens: number; generation_tokens: number; request_bytes: number; stream_bytes: number;
    event_bytes: number; max_events: number; history_items: number; answer_bytes: number }
  toolJournal?: { path: string; maxCalls: number }
  projectFiles?: Record<string, number>
  readManifest?: Record<string, { lines: number; sha256: string }>
  delegation?: Delegation & { observationBytes: number }
  skills?: { id: string; markdown: string }[]
  codeMode?: boolean
  codeModeOutputBytes?: number
  mcp?: { permission: "allow" | "deny"; identity: string; ledger: string; receipts: string; command: string[]; maxCalls: number }
}
const mark = (event: string, at = performance.now()) => emitTrace(settings.startupTrace === true, event, at)
mark("import_start", importStart)
mark("entry", entryAt)
mark("settings")
const sessionID = Session.ID.make(settings.session)
const workspaceID = Workspace.ID.make(settings.workspace)
const filename = join(settings.directory, "input.txt")
const baseURL = `http://127.0.0.1:${settings.port}/v1`
const endpoint = baseURL + (settings.responses ? "/responses" : "/chat/completions")
const provider = "supervised"
const model = Model.Ref.make({ providerID: Provider.ID.make(provider), id: Model.ID.make(settings.model) })
const toolNames = settings.informational ? [] : settings.projectFiles ? ["read", "glob", "grep"] : ["read"]
if (settings.skills?.length) toolNames.push("skill")
if (settings.codeMode) toolNames.push("run_read_batch")
let guardedFetch: ReturnType<typeof localToolGuard> | undefined
const info = { type: "file" as const, size: settings.size, mtimeMs: 0 }
const project = settings.projectFiles ? projectScope(settings.directory, settings.projectFiles) : undefined
const stat = (path: string) => project
  ? project.stat(path)
  : resolve(settings.directory, path) === filename ? info : undefined
let reads = 0
let readBytes = 0
let firstRead = true
let completeFiles: string[] = []
const deny = (path: string) => Effect.fail(new EnvironmentFiles.Failed({ path, cause: "operation unavailable" }))
const memorySpawner = makeMemoryDriver().spawner
const environment = {
  overrides: {
    stat: (path: string) => {
      const entry = stat(path)
      return entry ? Effect.succeed(entry) : Effect.fail(new EnvironmentFiles.NotFound({ path }))
    },
    read: (path: string, range?: { offset: number; length: number }) => {
      const entry = stat(path)
      if (entry?.type !== "file") return Effect.fail(new EnvironmentFiles.NotFound({ path }))
      return Effect.tryPromise({
        try: async (signal) => {
          if (firstRead) {
            firstRead = false
            mark("first_read")
          }
          const offset = range?.offset ?? 0
          const operation = project ? ["read", project.name(path)] : []
          const child = Bun.spawn([...settings.worker, ...operation, String(offset), String(range?.length ?? entry.size)], {
            stdin: "ignore", stdout: "pipe", stderr: "ignore", env: {}, signal,
          })
          const [bytes, status] = await Promise.all([child.stdout.bytes(), child.exited])
          if (status !== 0 || bytes.length > entry.size) throw new Error("isolated worker failed")
          reads++
          readBytes += bytes.length
          return { info: entry, bytes }
        },
        catch: () => new EnvironmentFiles.Failed({ path, cause: "isolated read failed" }),
      })
    },
    list: deny, write: deny, move: deny, remove: deny, mkdir: deny, append: deny,
  },
}
const bound = (id: string) => id === workspaceID
const failure = new Error("unexpected workspace binding")
const driver = (spawner: typeof memorySpawner) => ({
  create: ({ workspaceID: id }: { workspaceID: string }) => bound(id)
    ? Effect.succeed({ binding: { workspaceID } }) : Effect.die(failure),
  connect: ({ workspaceID: id, binding }: { workspaceID: string; binding: Record<string, unknown> }) =>
    bound(id) && binding.workspaceID === workspaceID ? Effect.succeed({ ...environment, spawner }) : Effect.die(failure),
  suspendForIdle: () => Effect.void,
  destroy: () => Effect.void,
})

async function sandboxSpawner(expected?: string[]) {
  const [{ ChildProcess }, { ChildProcessSpawner, make: makeSpawner }, process, filesystem, path] = await Promise.all([
    import("effect/process"),
    import("effect/process/ChildProcessSpawner"),
    import("@effect/platform-node/NodeChildProcessSpawner"),
    import("@effect/platform-node/NodeFileSystem"),
    import("@effect/platform-node/NodePath"),
  ])
  const native = await Effect.runPromise(ChildProcessSpawner.pipe(Effect.provide(
    process.layer.pipe(Layer.provide([filesystem.layer, path.layer])),
  )))
  return makeSpawner((command) => {
    if (expected && ChildProcess.isStandardCommand(command) && command.command === expected[0]
        && command.args.length === expected.length - 1
        && command.args.every((arg, index) => arg === expected[index + 1])) {
      return native.spawn(ChildProcess.make(expected[0]!, expected.slice(1), {
        stdin: command.options.stdin, stdout: "pipe", stderr: "pipe",
        cwd: settings.directory, env: {}, extendEnv: false, forceKillAfter: "2 seconds",
      }))
    }
    if (project && ChildProcess.isStandardCommand(command)
        && (command.command === "/usr/bin/rg" || command.command === "/bin/rg")) {
      const cwd = project.searchDirectory(String(command.options.cwd ?? settings.directory))
      if (cwd !== undefined) {
        return native.spawn(ChildProcess.make(settings.worker[0]!, [...settings.worker.slice(1), "search", cwd, ...command.args], {
          stdin: "ignore", stdout: "pipe", stderr: "pipe",
          cwd: settings.directory, env: {}, extendEnv: false, forceKillAfter: "2 seconds",
        }))
      }
    }
    return memorySpawner.spawn(command)
  })
}

const cancellation = new AbortController()
const loopState: { signature?: string; repeats: number; rescued: boolean } = { repeats: 0, rescued: false }
let exposureLogged = false
let registryReport = describeRegistry(undefined)
let nativeSessionObservation: ReturnType<typeof nativeSessionFacts> | undefined
const identityHooks = { context: 0, compaction: 0, generate: 0 }
let responsesProjection: Record<string, unknown> | undefined
const capabilityPolicy = settings.capabilities
const identityPlugin = capabilityPolicy ? createIdentityPlugin(capabilityPolicy, identityHooks) : undefined
let firstExposure: ReturnType<typeof describeExposure> | undefined
let lastExposure: ReturnType<typeof describeExposure> | undefined
let exposureRequests = 0
let firstMeasurement: ReturnType<typeof compareRequestComponents> | undefined
let lastMeasurement: ReturnType<typeof compareRequestComponents> | undefined
let identityObservation = {requests:0, min:0, max:0, noncanonical:0}
let outputTruncated = false
let jsonAnswerSent = false
let jsonAnswerAccepted = false
let jsonFinalToolCall = false
let jsonVerifiedText: string | undefined
let jsonReadPhaseTools: string[] = []
let terminalFinish: string | null = null
const stop = () => cancellation.abort()
process.once("SIGTERM", stop)
try {
  if (settings.responses && (!settings.userInstruction || settings.remoteRead || settings.recover ||
      settings.resume || settings.mcp || settings.structuredProposal || !settings.toolJournal)) {
    throw new Error("invalid fresh local Responses profile")
  }
  const mcpModule = settings.mcp ? await import("./task_mcp") : undefined
  const delegationModule = settings.delegation ? await import("./task_delegation") : undefined
  const readCoverage = settings.readManifest ? await import("./task_read_coverage") : undefined
  const skill = settings.skills?.length ? (await import("./task_skills")).skillPlugin(settings.skills) : undefined
  if ((skill || settings.codeMode) && !settings.responses) throw new Error("invalid optional tool profile")
  const permissions: Permission.Ruleset = settings.informational
    ? [{ action: "*", resource: "*", effect: "deny" }]
    : [
        { action: "*", resource: "*", effect: "deny" },
        { action: "read", resource: project ? "*" : "input.txt", effect: "allow" },
        ...(skill ? [{ action: "read", resource: "skill://*", effect: "deny" as const }] : []),
        ...(project ? ["glob", "grep"].filter(action => !capabilityPolicy || capabilityPolicy.allowedTools.includes(action))
          .map((action) => ({ action, resource: "*", effect: "allow" as const })) : []),
        ...(settings.skills ?? []).map(({ id }) => ({ action: "skill", resource: id, effect: "allow" as const })),
        ...(settings.codeMode ? [{ action: "run_read_batch", resource: "*", effect: "allow" as const }] : []),
        ...(settings.mcp && mcpModule ? [{ action: mcpModule.action, resource: "*", effect: settings.mcp.permission }] : []),
      ]
  const batch = settings.codeMode
    ? (await import("./task_code_mode")).readBatch({ session: settings.session, permissions, outputBytes: settings.codeModeOutputBytes })
    : undefined
  const spawner = settings.mcp || project ? await sandboxSpawner(settings.mcp?.command) : memorySpawner
  mark("optional_modules_ready")
  let firstProvider = true
  const report = await Effect.runPromise(Effect.scoped(Effect.gen(function* () {
    let previousIdle: number | undefined
    if (settings.responses) {
      const [{ openToolJournal }, { localToolGuard }] = yield* Effect.promise(() => Promise.all([
        import("./task_tool_journal"),
        import("./responses_tool_guard.mjs"),
      ]))
      // Use the intersection of the existing host and supervisor allowances.
      // Journal admission and the strict selector share this exact set.
      const guardNames = capabilityPolicy ? toolNames.filter(name => capabilityPolicy.allowedTools.includes(name)) : toolNames
      const journal = yield* Effect.acquireRelease(
        Effect.sync(() => openToolJournal(settings.toolJournal!.path, {
          session: settings.session, workspace: settings.workspace, model: settings.model,
          maxCalls: settings.toolJournal!.maxCalls, names: guardNames,
        })),
        value => Effect.sync(() => value.close()),
      )
      guardedFetch = localToolGuard(endpoint, settings.model, guardNames, globalThis.fetch,
        (stage: string, check: string) => {
          if (check === "output_length") outputTruncated = true
          console.error("Native Responses rejected: " + stage + "/" + check)
        }, journal,
        settings.budget, capabilityPolicy ? {
          identity: capabilityPolicy.identity,
          singleFile: capabilityPolicy.singleFile,
          onProjection: (body: Record<string, unknown>) => { responsesProjection = body },
        } : undefined)
    }
    const mcp = settings.mcp && mcpModule && (yield* Effect.acquireRelease(
      Effect.sync(() => mcpModule.taskMcp({ ...settings, ...settings.mcp! })),
      (owner) => Effect.sync(owner.close),
    ))
    mark("host_create_begin")
    const plugins = [...(identityPlugin ? [identityPlugin] : []), ...(skill ? [skill] : [])]
    const host = yield* createTaskHost({
      ...(plugins.length ? { plugins } : {}),
      database: { path: settings.database },
      config: {
        directory: settings.directory, project: false, claude: false,
        content: JSON.stringify({
          model: `${provider}/${settings.model}`,
          permissions,
          ...(settings.mcp ? { mcp: { servers: { probe: {
            type: "local", protocol: "legacy", codemode: false, command: settings.mcp.command,
            disabled: settings.mcp.permission !== "allow",
          } } } } : {}),
          providers: { [provider]: {
            package: settings.responses ? "@opencode/ai/providers/openai" : "@opencode/ai/providers/openai-compatible",
            settings: { baseURL, apiKey: settings.bearer, ...(settings.responses ? { transport: "http" } : {}) },
            models: { [settings.model]: { capabilities: { tools: true },
              limit: { context: settings.budget.context_tokens, output: settings.budget.generation_tokens },
              ...(settings.responses ? { settings: { store: false } } : {}) } },
          } },
        }),
      },
      models: { fetch: false },
      fs: { filewatcher: false, fff: false },
      fetch: async (input, init) => {
        let request = new Request(input, init)
        if (request.url !== endpoint || request.method !== "POST") throw new Error("destination denied")
        const truncated = () => Response.json({ error: { message: "Model output token limit reached" } }, { status: 400 })
        // Native OpenCode may request a continuation after a length finish.
        // Reject it here, before any new gateway reservation or network call.
        if (outputTruncated) return truncated()
        if (jsonAnswerSent) return Response.json({ error: { message: "Final JSON generation already dispatched" } }, { status: 400 })
        const signal = AbortSignal.any([request.signal, cancellation.signal])
        signal.throwIfAborted()
        request = new Request(request, { signal })
        let originalRequest: Record<string, unknown> | undefined
        let finalRequest: Record<string, unknown> | undefined
        if (settings.capabilities) {
          const raw = await request.text()
          if (Buffer.byteLength(raw) > settings.budget.request_bytes) {
            console.error("Native request policy rejected: request_bytes")
            return Response.json({ error: { message: "Native provider request rejected" } }, { status: 400 })
          }
          let parsed: Record<string, unknown>
          try {
            const value = JSON.parse(raw)
            if (typeof value !== "object" || value === null || Array.isArray(value)) throw new Error("invalid")
            parsed = value
          } catch {
            console.error("Native request policy rejected: invalid-json")
            return Response.json({ error: { message: "Native provider request rejected" } }, { status: 400 })
          }
          originalRequest = parsed
          const guard = settings.capabilities.loopGuard
          if (guard) {
            if (loopState.rescued) {
              console.error("Native execution guard: post-rescue request rejected")
              return Response.json({ error: { message: "Native final-answer attempt already used" } }, { status: 400 })
            }
            const observed = observeLoop(loopState, parsed, guard.limit)
            if (observed.loop) {
              if (!guard.rescue) {
                console.error("Native execution guard: tool-loop")
                return Response.json({ error: { message: "Native tool loop rejected" } }, { status: 400 })
              }
              parsed = rescueRequest(parsed)
              loopState.rescued = true
              loopState.signature = undefined
              loopState.repeats = 0
              console.error("Native execution guard: reserving a final textual answer")
            }
          }
          // Responses declarations must reach the strict selector intact:
          // a flat prefilter can drop namespaces or conceal malformed schemas.
          try {
            if (guardedFetch) {
              finalRequest = prepareLocalGeneration(parsed, settings.sampling, settings.infoReport)
            } else {
              const prepared = prepareRequest(parsed, {...settings.capabilities, readReport:settings.jsonReadReport === true}, {measure:false})
              finalRequest = prepareLocalGeneration(prepared.body, settings.sampling, settings.infoReport)
              if (prepared.removed.length && !exposureLogged) {
                exposureLogged = true
                console.error("Native tool exposure filtered: " + prepared.removed.join(","))
              }
            }
          } catch {
            console.error("Native request policy rejected: tool-layout-or-generation")
            return Response.json({error:{message:"Native provider request rejected"}}, {status:400})
          }
          const headers = new Headers(request.headers)
          headers.delete("content-length")
          headers.set("content-type", "application/json")
          request = new Request(request.url, { method: request.method, headers,
            body: JSON.stringify(finalRequest), signal })
        }
        if (firstProvider) {
          firstProvider = false
          mark("first_provider")
        }
        const proposalPaths = Object.keys(settings.projectFiles ?? {})
        // Consider only read results in this request, since earlier pages may have
        // been compacted out of the provider transcript.
        let delivered: string[] | undefined
        let finalJson = false
        if (readCoverage && settings.readManifest) {
          let raw: string
          let body: Record<string, unknown>
          try {
            raw = await readCoverage.providerBody(request, settings.budget.request_bytes)
            body = JSON.parse(raw)
            if (typeof body !== "object" || body === null || Array.isArray(body)) throw new Error("invalid request envelope")
          } catch (error) {
            signal.throwIfAborted()
            const check = error instanceof readCoverage.ProviderBodyLimit ? "request_bytes" : "invalid-json"
            console.error(`Native read coverage rejected: provider-request/${check}`)
            return Response.json({ error: { message: "Native provider request rejected" } }, { status: 400 })
          }
          const verified = readCoverage.verifiedReadFiles(body, settings.readManifest,
            path => project ? project.name(path) : resolve(settings.directory, path) === filename ? "input.txt" : "")
          delivered = [...verified.keys()]
          const completeProposal = settings.structuredProposal && delivered.length === (proposalPaths.length || 1)
          if (completeProposal) {
            body.tool_choice = "none"
            const text = { type: "string" }
            const properties = project
              ? { edits: { type: "array", minItems: 1, maxItems: proposalPaths.length, items: {
                type: "object", properties: {
                  operation: { type: "string", enum: ["replace"] },
                  path: { type: "string", enum: proposalPaths }, text,
                }, required: ["operation", "path", "text"], additionalProperties: false,
              } } }
              : { text }
            body.response_format = {
              type: "json_schema",
              json_schema: {
                name: "replacement",
                strict: true,
                schema: {
                  type: "object", properties,
                  required: Object.keys(properties), additionalProperties: false,
                },
              },
            }
          }
          if (settings.jsonAnswerAfter && verified.has(settings.jsonAnswerAfter)) {
            if (!settings.capabilities || !lastExposure || !settings.userInstruction)
              throw new Error("native-host/result/json-read-not-delivered")
            const structured = prepareReadAnswer(body, verified, settings.jsonAnswerAfter, {
              identity: settings.capabilities.identity,
              readPhaseTools: lastExposure.exposed,
              question: settings.userInstruction,
              readReport: settings.jsonReadReport === true,
            })
            if (structured) {
              body = structured
              jsonVerifiedText = verified.get(settings.jsonAnswerAfter)
              jsonReadPhaseTools = [...lastExposure.exposed]
              finalJson = true
            }
          }
          finalRequest = body
          const headers = new Headers(request.headers)
          headers.delete("content-length")
          request = new Request(request.url, {
            method: request.method, headers, body: completeProposal || finalJson ? JSON.stringify(body) : raw, signal: request.signal,
          })
        }
        if (outputTruncated) return truncated()
        if (jsonAnswerSent) return Response.json({ error: { message: "Final JSON generation already dispatched" } }, { status: 400 })
        if (finalJson) jsonAnswerSent = true
        let response: Response
        if (guardedFetch) {
          responsesProjection = undefined
          try {
            response = await guardedFetch(request)
            if (responsesProjection) finalRequest = responsesProjection
          }
          catch {
            // A closed local contract is terminal, not a transient network
            // error. Do not let the native provider retry with backoff.
            return Response.json({ error: { message: "Native Responses contract rejected" } }, { status: 400 })
          }
        } else {
          response = await fetch(request, { redirect: "error" })
          response = observeChatFinish(response, settings.budget.event_bytes, reason => {
            if (reason === "length") {
              outputTruncated = true
              terminalFinish = "length"
            } else if (reason === "tool_calls") {
              jsonFinalToolCall = true
            }
          }, finalJson)
        }
        // The authenticated gateway reserves 429 for a terminal task budget denial.
        // Translate it at the SDK boundary so provider backoff does not retry it.
        if (response.status === 429 || response.headers.has("X-CLI-Open-Budget")) {
          const field = response.headers.get("X-CLI-Open-Budget") ?? "task_budget"
          const phase = response.status === 429 ? "reservation" : "request"
          await response.body?.cancel()
          console.error(`Supervised task budget exhausted. gateway/${phase}/${field}`)
          return Response.json({ error: { message: "Task budget exhausted" } }, { status: 400 })
        }
        if (response.ok && originalRequest && finalRequest && settings.capabilities) {
          const observed = describeExposure(originalRequest, finalRequest, settings.capabilities.allowedTools, settings.capabilities.identity)
          const blocks = observed.identity_blocks ?? 0
          const markers = observed.identity_markers ?? 0
          const previous = identityObservation
          identityObservation = {requests:previous.requests+1,
            min:previous.requests ? Math.min(previous.min,blocks) : blocks,
            max:Math.max(previous.max,blocks),
            noncanonical:previous.noncanonical + Number(blocks !== 1 || markers !== 1)}
          // Measure the same accepted before/after objects as exposure,
          // including the final projection. No extra inference or raw logs.
          // An unavailable diagnostic never grants or denies execution.
          lastMeasurement = undefined
          try {
            const measurement = compareRequestComponents(originalRequest, finalRequest,
              settings.capabilities.identity, settings.capabilities.allowedTools)
            if (exposureRequests === 0) firstMeasurement = measurement
            lastMeasurement = measurement
          } catch {
            // No raw values or error text retained.
          }
          firstExposure ??= observed
          lastExposure = observed
          exposureRequests++
        }
        if (response.ok && delivered) completeFiles = delivered
        if (response.ok && finalJson) jsonAnswerAccepted = true
        return response
      },
    }, provider, driver(spawner), ({ get }) => Effect.gen(function* () {
      if (settings.recover) {
        const previous = yield* get({ sessionID })
        if (previous.id !== sessionID || previous.location.directory !== settings.directory
            || previous.location.workspaceID !== workspaceID || previous.permissions?.length) {
          throw new Error("native session authorization changed")
        }
        previousIdle = previous.time.idle && DateTime.toEpochMillis(previous.time.idle)
      }
      yield* Effect.tryPromise({
        try: async (signal) => {
          const response = await fetch(endpoint, { method: "HEAD",
            headers: { Authorization: "Bearer " + settings.bearer }, signal, redirect: "error" })
          if (response.status !== 204) throw new Error("gateway authentication failed")
        },
        catch: () => new Error("gateway admission failed"),
      })
    }), settings.resume, [supervisedCompactionOverride(), ...(mcp?.overrides ?? []), ...(batch ? [batch] : [])], settings.recover && mcp && mcpModule ? {
      sessionID, action: mcpModule.action, agent: mcpModule.agent,
      allowed: settings.mcp?.permission === "allow", reconcile: mcp.reconcile,
    } : undefined, mark)
    mark("host_ready")
    if (!settings.recover) {
      yield* host.workspace.create({ id: workspaceID, provider })
      const session = yield* host.sessions.create({
        id: sessionID,
        title: mcp ? "Supervised synthetic MCP task" : "Supervised file read",
        ...(mcp && mcpModule ? { agent: mcpModule.agent } : {}),
        location: Location.Ref.make({ directory: AbsolutePath.make(settings.directory), workspaceID }),
      })
      if (session.id !== sessionID) throw new Error("unexpected session")
    }
    // Recovery retains its existing admission/reconciliation order. Inspect
    // only fresh tasks; a missing snapshot is reported, not treated as allow.
    if (!settings.recover && settings.capabilities) {
      registryReport = describeRegistry(yield* host.inspectRegistry(sessionID, permissions))
    }
    let instruction = settings.userInstruction
    let delegated = 0
    mark("dispatch_begin")
    if (settings.delegation && delegationModule) {
      if (!instruction || settings.responses || settings.remoteRead || settings.recover ||
          settings.resume || settings.mcp || settings.structuredProposal) {
        throw new Error("invalid delegation profile")
      }
      const parent = yield* host.sessions.get({ sessionID })
      const observations = yield* delegationModule.delegateTask(host, parent, model, settings.delegation,
        settings.delegation.observationBytes)
      delegated = observations.length
      instruction = delegationModule.withDelegatedObservations(instruction, observations)
    }
    if (settings.resume) {
      yield* host.awaitRecovery
    } else {
      yield* host.sessions.prompt({ sessionID, model, text: instruction ?? (settings.mcp
        ? "Read input.txt and request the synthetic append if available."
        : "Read input.txt and report the contents.") })
    }
    mark("dispatch_return")
    yield* host.experimental.session.wait({ sessionID })
    let current = yield* host.sessions.get({ sessionID })
    // The startup sweep forks native execution. The wait endpoint can observe
    // the old idle state before that execution attaches to the coordinator.
    while (settings.resume
        && (!current.time.idle || DateTime.toEpochMillis(current.time.idle) === previousIdle)) {
      yield* Effect.sleep("25 millis")
      current = yield* host.sessions.get({ sessionID })
    }
    mark("session_idle")
    const history = yield* host.message.list({ sessionID, order: "asc" })
    const lastAssistant = history.data.findLast(message => message.type === "assistant")
    if (lastAssistant?.type === "assistant") {
      if (!outputTruncated) terminalFinish = lastAssistant.finish ?? null
      if (lastAssistant.finish === "length" || lastAssistant.rawFinish === "length" ||
          lastAssistant.rawFinish === "max_output_tokens") outputTruncated = true
    }
    if (outputTruncated) throw new Error("native-host/result/output-length")
    if (jsonFinalToolCall) throw new Error("native-host/result/json-final-tool-call")
    const parts = history.data.flatMap((message) => message.type === "assistant" ? message.content : [])
    const complete = parts.findLast((part) => part.type === "tool" && part.name === "read" && part.state.status === "completed")
    if (mcp) yield* Effect.sync(mcp.reconcile)
    if (current.outcome !== "succeeded") throw new Error("native-host/result/session-outcome")
    // Use the already retrieved native terminal session and history page.
    // Keep gateway receipts authoritative; no additional model or DB request.
    nativeSessionObservation = nativeSessionFacts(current)
    let result = ""
    if (!settings.informational) {
      if ((!reads && !settings.resume) || !complete || complete.type !== "tool" || complete.state.status !== "completed")
        throw new Error("native-host/result/read-not-completed")
      result = complete.state.content.flatMap((part) => part.type === "text" ? [part.text] : []).join("\n")
      // The pinned reader counts only source text against 50 KiB. Its line
      // numbers, path, and continuation marker are additional wire bytes.
      if (Buffer.byteLength(result) > 128 * 1024) throw new Error("native-host/result/read_page_bytes")
    }
    if (settings.remoteRead || settings.userInstruction) {
      const lastRead = settings.informational || !complete ? -1 : parts.lastIndexOf(complete)
      const answerParts = settings.jsonAnswerAfter && lastAssistant?.type === "assistant"
        ? lastAssistant.content : parts.slice(lastRead + 1)
      const answer = answerParts.flatMap((part) => part.type === "text" ? [part.text] : []).join("\n").trim()
      if (!answer) throw new Error(settings.informational ? "native-host/result/empty-answer" : "missing final model answer")
      if (Buffer.byteLength(answer) > settings.budget.answer_bytes) throw new Error("native-host/result/answer_bytes")
      mark("result_ready")
      if (settings.structuredProposal && !project && !completeFiles.includes("input.txt")) {
        throw new Error("the complete selected file was not sent to the provider")
      }
      if (settings.jsonAnswerAfter && (!jsonAnswerAccepted || jsonVerifiedText === undefined ||
          !completeFiles.includes(settings.jsonAnswerAfter))) {
        throw new Error("native-host/result/json-read-not-delivered")
      }
      if (settings.jsonAnswerAfter) {
        if (Buffer.byteLength(jsonVerifiedText!) > 128 * 1024) throw new Error("native-host/result/read_page_bytes")
        result = jsonVerifiedText!
      }
      return { reads, result, answer, ...(settings.jsonAnswerAfter ? {
        json_answer: { format: settings.jsonReadReport ? "json_schema" : "json_object",
          required_path: settings.jsonAnswerAfter, verified_delivery: true, read_phase_exposed: jsonReadPhaseTools },
      } : {}), ...(project ? { _read_paths: completeFiles, internal_read_bytes: readBytes } : {}),
        ...(settings.delegation ? { delegation: { mode: settings.delegation.mode, completed: delegated } } : {}) }
    }
    mark("result_ready")
    return { reads, result }
  })), { signal: cancellation.signal })
  cancellation.signal.throwIfAborted()
  console.log(JSON.stringify({ ...report, finish_reason: terminalFinish,
    ...(settings.sampling ? { sampling_requested: settings.sampling } : {}),
    ...(settings.infoReport ? { informational_schema: settings.infoReport } : {}),
    ...(settings.capabilities ? {
    native_capabilities: {
      registry: registryReport, requests_observed: exposureRequests,
      first_request: firstExposure ?? null, last_request: lastExposure ?? null,
      profile: settings.capabilities.profile,
      identity_hooks: identityHooks,
      identity_observation: identityObservation,
      session_observation: nativeSessionObservation ?? null,
      request_measurement: {
        scope: "accepted-policy-objects",
        first: firstMeasurement ?? null,
        last: lastMeasurement ?? null,
      },
      scope_policy: "supervisor allowlist plus native enforcement; no authorization inferred from registration",
    },
  } : {}) }))
} catch (error) {
  if (jsonFinalToolCall) console.error("Final JSON generation rejected an unexpected protocol tool call.")
  if (outputTruncated) {
    console.log(JSON.stringify({ native_failure: "output_length" }))
    console.error("Model output truncated (output token limit); no answer or proposal accepted.")
  }
  if (error instanceof Error && [
    "Native instance unavailable for MCP recovery.", "Current native MCP permission changed.", "native-host/result/answer_bytes",
    "native-host/result/read_page_bytes", "native-host/result/session-outcome", "native-host/result/read-not-completed",
    "native-host/result/empty-answer", "native-host/result/json-read-not-delivered",
  ].includes(error.message)) console.error(error.message)
  console.error("Supervised native task failed.")
  process.exitCode = 1
} finally {
  process.removeListener("SIGTERM", stop)
}
