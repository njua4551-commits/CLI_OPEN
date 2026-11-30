import { emitTrace, importStart } from "./task_trace"
import { join, resolve } from "node:path"
import { AbsolutePath, EnvironmentFiles, Location, Model, Provider, Session, Workspace } from "@opencode/sdk/effect"
import { makeMemoryDriver } from "@opencode/core/environment/index"
import { DateTime, Effect, Layer } from "effect"
import { createTaskHost } from "./task_sdk"
import { projectScope } from "./task_project"
import type { localToolGuard } from "./responses_tool_guard.mjs"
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
  responses?: boolean
  toolJournal?: { path: string; maxCalls: number }
  projectFiles?: Record<string, number>
  delegation?: Delegation
  skills?: { id: string; markdown: string }[]
  codeMode?: boolean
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
const toolNames = settings.projectFiles ? ["read", "glob", "grep"] : ["read"]
if (settings.skills?.length) toolNames.push("skill")
if (settings.codeMode) toolNames.push("run_read_batch")
let guardedFetch: ReturnType<typeof localToolGuard> | undefined
const info = { type: "file" as const, size: settings.size, mtimeMs: 0 }
const project = settings.projectFiles ? projectScope(settings.directory, settings.projectFiles) : undefined
const stat = (path: string) => project
  ? project.stat(path)
  : resolve(settings.directory, path) === filename ? info : undefined
let reads = 0
let firstRead = true
const completeFiles = new Set<string>()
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
          if (offset === 0 && bytes.length === entry.size) {
            completeFiles.add(project ? project.name(path) : "input.txt")
          }
          reads++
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
const stop = () => cancellation.abort()
process.once("SIGTERM", stop)
try {
  if (settings.responses && (!settings.userInstruction || settings.remoteRead || settings.recover ||
      settings.resume || settings.mcp || settings.structuredProposal || !settings.toolJournal)) {
    throw new Error("invalid fresh local Responses profile")
  }
  const mcpModule = settings.mcp ? await import("./task_mcp") : undefined
  const delegationModule = settings.delegation ? await import("./task_delegation") : undefined
  const skill = settings.skills?.length ? (await import("./task_skills")).skillPlugin(settings.skills) : undefined
  if ((skill || settings.codeMode) && !settings.responses) throw new Error("invalid optional tool profile")
  const permissions: Permission.Ruleset = [
    { action: "*", resource: "*", effect: "deny" },
    { action: "read", resource: project ? "*" : "input.txt", effect: "allow" },
    ...(skill ? [{ action: "read", resource: "skill://*", effect: "deny" as const }] : []),
    ...(project ? ["glob", "grep"].map((action) => ({ action, resource: "*", effect: "allow" as const })) : []),
    ...(settings.skills ?? []).map(({ id }) => ({ action: "skill", resource: id, effect: "allow" as const })),
    ...(settings.codeMode ? [{ action: "run_read_batch", resource: "*", effect: "allow" as const }] : []),
    ...(settings.mcp && mcpModule ? [{ action: mcpModule.action, resource: "*", effect: settings.mcp.permission }] : []),
  ]
  const batch = settings.codeMode
    ? (await import("./task_code_mode")).readBatch({ session: settings.session, permissions })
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
      const journal = yield* Effect.acquireRelease(
        Effect.sync(() => openToolJournal(settings.toolJournal!.path, {
          session: settings.session, workspace: settings.workspace, model: settings.model,
          maxCalls: settings.toolJournal!.maxCalls, names: toolNames,
        })),
        value => Effect.sync(() => value.close()),
      )
      guardedFetch = localToolGuard(endpoint, settings.model, toolNames, globalThis.fetch,
        (stage: string, check: string) => console.error("Native Responses rejected: " + stage + "/" + check), journal)
    }
    const mcp = settings.mcp && mcpModule && (yield* Effect.acquireRelease(
      Effect.sync(() => mcpModule.taskMcp({ ...settings, ...settings.mcp! })),
      (owner) => Effect.sync(owner.close),
    ))
    mark("host_create_begin")
    const host = yield* createTaskHost({
      ...(skill ? { plugins: [skill] } : {}),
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
            models: { [settings.model]: { capabilities: { tools: true }, limit: { context: 16000, output: settings.userInstruction ? 512 : 256 },
              ...(settings.responses ? { settings: { store: false } } : {}) } },
          } },
        }),
      },
      models: { fetch: false },
      fs: { filewatcher: false, fff: false },
      fetch: async (input, init) => {
        let request = new Request(input, init)
        if (request.url !== endpoint || request.method !== "POST") throw new Error("destination denied")
        const signal = AbortSignal.any([request.signal, cancellation.signal])
        signal.throwIfAborted()
        request = new Request(request, { signal })
        if (firstProvider) {
          firstProvider = false
          mark("first_provider")
        }
        const proposalPaths = Object.keys(settings.projectFiles ?? {})
        if (settings.structuredProposal && completeFiles.size === (proposalPaths.length || 1)) {
          // Keep native tool selection for the read. Constrain the answer once the full source is available.
          const body = await request.json()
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
          const headers = new Headers(request.headers)
          headers.delete("content-length")
          request = new Request(request.url, {
            method: request.method, headers, body: JSON.stringify(body), signal: request.signal,
          })
        }
        let response: Response
        if (guardedFetch) {
          try { response = await guardedFetch(request) }
          catch {
            // A closed local contract is terminal, not a transient network
            // error. Do not let the native provider retry with backoff.
            return Response.json({ error: { message: "Native Responses contract rejected" } }, { status: 400 })
          }
        } else response = await fetch(request, { redirect: "error" })
        // The authenticated gateway reserves 429 for a terminal task budget denial.
        // Translate it at the SDK boundary so provider backoff does not retry it.
        if (response.status === 429) {
          await response.body?.cancel()
          console.error("Supervised task budget exhausted.")
          return Response.json({ error: { message: "Task budget exhausted" } }, { status: 400 })
        }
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
    }), settings.resume, [...(mcp?.overrides ?? []), ...(batch ? [batch] : [])], settings.recover && mcp && mcpModule ? {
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
    let instruction = settings.userInstruction
    let delegated = 0
    mark("dispatch_begin")
    if (settings.delegation && delegationModule) {
      if (!instruction || settings.responses || settings.remoteRead || settings.recover ||
          settings.resume || settings.mcp || settings.structuredProposal) {
        throw new Error("invalid delegation profile")
      }
      const parent = yield* host.sessions.get({ sessionID })
      const observations = yield* delegationModule.delegateTask(host, parent, model, settings.delegation)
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
    const parts = history.data.flatMap((message) => message.type === "assistant" ? message.content : [])
    const complete = parts.findLast((part) => part.type === "tool" && part.name === "read" && part.state.status === "completed")
    if (mcp) yield* Effect.sync(mcp.reconcile)
    if ((!reads && !settings.resume) || current.outcome !== "succeeded"
        || !complete || complete.type !== "tool" || complete.state.status !== "completed") {
      throw new Error("native read did not complete")
    }
    const result = complete.state.content.flatMap((part) => part.type === "text" ? [part.text] : []).join("\n")
    if (new TextEncoder().encode(result).length > 64 * 1024) throw new Error("oversized native read result")
    if (settings.remoteRead || settings.userInstruction) {
      const lastRead = parts.lastIndexOf(complete)
      const answer = parts.slice(lastRead + 1)
        .flatMap((part) => part.type === "text" ? [part.text] : []).join("\n").trim()
      if (!answer || new TextEncoder().encode(answer).length > 8192) throw new Error("missing or oversized final model answer")
      mark("result_ready")
      return { reads, result, answer, ...(project ? { _read_paths: [...completeFiles] } : {}),
        ...(settings.delegation ? { delegation: { mode: settings.delegation.mode, completed: delegated } } : {}) }
    }
    mark("result_ready")
    return { reads, result }
  })), { signal: cancellation.signal })
  cancellation.signal.throwIfAborted()
  console.log(JSON.stringify(report))
} catch (error) {
  if (error instanceof Error && [
    "Native instance unavailable for MCP recovery.", "Current native MCP permission changed.",
  ].includes(error.message)) console.error(error.message)
  console.error("Supervised native task failed.")
  process.exitCode = 1
} finally {
  process.removeListener("SIGTERM", stop)
}
