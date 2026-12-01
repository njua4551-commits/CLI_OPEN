import { SessionRestart } from "@opencode/core/session/execution/restart"
import { Session as NativeSession } from "@opencode/core/session"
import { Instance } from "@opencode/core/instance/service"
import { Permission } from "@opencode/core/permission"
import { Tool } from "@opencode/core/tool"
import { CodeModeCatalog } from "@opencode/core/codemode/catalog"
import { SessionCompaction } from "@opencode/core/session/compaction"
import type { Agent } from "@opencode/core/agent"
import { Plugin } from "@opencode/core/plugin"
import { OpenCode, Session, WorkspaceDriver } from "@opencode/sdk/effect"
import { Deferred, Effect, Exit, Layer, Option, Scope } from "effect"

type Overrides = NonNullable<NonNullable<Parameters<typeof OpenCode.create>[1]>["overrides"]>

// Reuse native compaction, but do not start speculative background
// inference in a supervisor-owned task. Foreground compaction still uses
// the existing gateway, request policy and durable budget.
export function supervisedCompactionOverride() {
  const layer = SessionCompaction.node.mapLayer(nativeLayer =>
    Layer.effect(SessionCompaction.Service, Effect.gen(function* () {
      const native = yield* SessionCompaction.Service
      yield* native.transform(editor => editor.configure({ background: false }))
      return native
    })).pipe(Layer.provide(nativeLayer)),
  )
  return SessionCompaction.node.replace(layer)
}

/**
 * R4 integration candidate: qualify the actual native composer admission
 * endpoint without any model dispatch. The trusted caller supplies exactly
 * one approved session/model/text tuple. Native history and inbox stay owned
 * by OpenCode. A grant cannot be constructed from the prompt or a tool.
 *
 * This override is ONLY for a private, network-denied fixture host with the
 * startup sweep disabled. It is not a general server authorization layer
 * and must not be enabled in a live TUI until a durable provider reservation,
 * scoped workspace and wake/settlement boundary have been qualified.
 */
export function inertNativeComposerOverride(grant: Readonly<{
  sessionID: Session.ID
  model: NonNullable<Session.Info["model"]>
  text: string
}>) {
  const binding = {
    sessionID: grant.sessionID,
    model: { ...grant.model },
    text: grant.text,
  }
  if (!binding.text.trim() || Buffer.byteLength(binding.text, "utf8") > 4096 ||
      !binding.model.providerID || !binding.model.id) throw new Error("invalid native composer grant")
  let consumed = false
  // Keep expected policy denials distinguishable from native SDK defects.
  // Fixed labels only: no prompt text, credentials or session identifiers.
  const reject = (reason: string) => Effect.logWarning("native composer denied", { reason }).pipe(
    Effect.andThen(Effect.die(new Error("native composer admission denied; no dispatch"))),
  )
  const deny = () => reject("alternate-route")
  const layer = NativeSession.node.mapLayer(nativeLayer =>
    Layer.effect(NativeSession.Service, Effect.gen(function* () {
      const native = yield* NativeSession.Service
      return NativeSession.Service.of({
        ...native,
        prompt: (input, onAccepted) => Effect.gen(function* () {
          if (consumed) return yield* reject("grant-consumed")
          if (input.sessionID !== binding.sessionID || input.text !== binding.text ||
              input.files?.length || input.agents?.length || input.skills?.length ||
              input.metadata !== undefined) return yield* reject("request-mismatch")
          const owner = yield* native.get(input.sessionID)
          if (owner.model?.id !== binding.model.id ||
              owner.model?.providerID !== binding.model.providerID ||
              // Match the pinned native switchModel semantics: an omitted
              // variant and the explicit "default" are the same selection.
              (owner.model?.variant ?? "default") !== (binding.model.variant ?? "default"))
            return yield* reject("model-mismatch")
          if (owner.parentID !== undefined ||
              (yield* native.inbox(input.sessionID)).length !== 0) return yield* reject("session-state")
          // Recheck after effectful reads; reserve synchronously before
          // admission. Never release a consumed grant on an uncertain error.
          if (consumed) return yield* reject("grant-consumed")
          consumed = true
          return yield* native.prompt({ ...input, resume: false, delivery: "queue" }, onAccepted).pipe(
            Effect.onExit(exit => Exit.isFailure(exit)
              ? Effect.logError("native composer queue admission failed", { cause: exit.cause })
              : Effect.void),
          )
        }),
        // No alternative wake or model-execution route in this fixture.
        synthetic: deny, command: deny, shell: deny, skill: deny,
        compact: deny, generate: deny, background: deny, resume: deny,
        steerInbox: deny, queueInbox: deny, fork: deny, move: deny,
        setPermissions: deny,
        interrupt: (id) => native.interrupt(id, { resume: false }),
      })
    })).pipe(Layer.provide(nativeLayer)),
  )
  return NativeSession.node.replace(layer)
}

// Native catalog metadata, never a permission or a model request. Reuse the
// pinned catalog's own summary instead of constructing another registry.
export function inspectCodeModeCatalog(snapshot: Pick<Tool.Snapshot, "codeModeCatalog">) {
  if (!snapshot.codeModeCatalog) return { status: "not-present" as const }
  const summary = CodeModeCatalog.summarize(snapshot.codeModeCatalog, { budget: 256 })
  return { status: "observed" as const, total: summary.total,
    namespaces: summary.namespaces.length,
    listed: summary.namespaces.reduce((count, namespace) => count + namespace.entries.length, 0) }
}

const catalogCount = (value: unknown) => typeof value === "number" &&
  Number.isSafeInteger(value) && value >= 0 ? value : null

// Project only bounded public metadata from the exact native Model.Info.
export function nativeModelFacts(model: {
  id: string; modelID: string;
  capabilities?: { tools?: boolean };
  variants?: ReadonlyArray<{ id: string }>;
  limit?: { context?: number; input?: number; output?: number };
}) {
  const variants = [...new Set((model.variants ?? []).map(value => value.id)
    .filter(value => typeof value === "string" && /^[A-Za-z0-9_.:-]{1,128}$/.test(value)))].slice(0, 32)
  return { id: model.id, upstream: model.modelID, native_catalog: {
    context_tokens: catalogCount(model.limit?.context),
    input_tokens: catalogCount(model.limit?.input),
    output_tokens: catalogCount(model.limit?.output),
    tools_advertised: typeof model.capabilities?.tools === "boolean" ? model.capabilities.tools : null,
    variants, entitlement_verified: false, variants_activated: false,
  } }
}

// Native session counters have the native schema's meaning, not gateway
// reservation or billing semantics. No text, IDs, paths or cost copied.
export function nativeSessionFacts(session: Pick<Session.Info, "tokens" | "outcome">) {
  return { source: "native-primary-session" as const,
    outcome: session.outcome ?? "unknown",
    tokens: {
      input: catalogCount(session.tokens?.input),
      output: catalogCount(session.tokens?.output),
      reasoning: catalogCount(session.tokens?.reasoning),
      cache_read: catalogCount(session.tokens?.cache?.read),
      cache_write: catalogCount(session.tokens?.cache?.write),
    }, billing_verified: false, includes_children: false }
}

/**
 * Internal host boundary for a supervisor-owned task. The caller must own the
 * dedicated native database and trusted configuration with other startup
 * dispatch paths disabled. Confirm that the entire native startup sweep may
 * run before returning from admit. Reject admission if any effect is uncertain.
 * Keep SDK clients and the admission callback on the trusted side.
 */
export const createTaskHost = <E, R>(
  options: Omit<OpenCode.CreateOptions, "workspaceProviders">,
  provider: string,
  driver: WorkspaceDriver.Interface,
  admit: (session: Pick<OpenCode.Interface["sessions"], "get">) => Effect.Effect<void, E, R>,
  sweep = true,
  overrides: Overrides = [],
  verify?: { sessionID: Session.ID; action: string; agent: Agent.ID; allowed: boolean; reconcile: () => void },
  mark: (event: string) => void = () => {},
) =>
  Effect.gen(function* () {
    const admitted = yield* Deferred.make<void>()
    const connected = yield* Deferred.make<void>()
    const ready = Deferred.await(connected)
    const swept = yield* Deferred.make<void>()
    let instance: Instance.Interface | undefined
    const gatedDriver = WorkspaceDriver.make({
      create: (input) => ready.pipe(Effect.andThen(Effect.suspend(() => driver.create(input)))),
      connect: (input) => ready.pipe(Effect.andThen(Effect.suspend(() => driver.connect(input)))),
      suspendForIdle: (input) => ready.pipe(Effect.andThen(Effect.suspend(() => driver.suspendForIdle(input)))),
      destroy: (input) => ready.pipe(Effect.andThen(Effect.suspend(() => driver.destroy(input)))),
    })
    // The SDK starts this fiber inside create(), before it returns the client.
    // Hold the entire sweep, including background jobs that can bypass a workspace driver.
    const restart = SessionRestart.node.mapLayer((layer) =>
      Layer.effect(
        SessionRestart.Service,
        Effect.gen(function* () {
          const native = yield* SessionRestart.Service
          instance = Option.getOrUndefined(yield* Effect.serviceOption(Instance.Service))
          return SessionRestart.Service.of({
            resumeSuspendedSessions: sweep
              ? Deferred.await(admitted).pipe(Effect.andThen(native.resumeSuspendedSessions),
                  Effect.onExit((exit) => Deferred.done(swept, exit)))
              : Effect.void,
          })
        }),
      ).pipe(Layer.provide(layer)),
    )
    const scope = yield* Scope.fork(yield* Effect.scope)
    return yield* Effect.gen(function* () {
      const host = yield* OpenCode.create(
        { ...options, workspaceProviders: { [provider]: gatedDriver } },
        { overrides: [SessionRestart.node.replace(restart), ...overrides] },
      )
      mark("sdk_created")
      yield* admit({ get: host.sessions.get })
      mark("gateway_admitted")
      // Native policy resolution needs the bound workspace. Its driver permits
      // only inert discovery and isolated reads. The recovery sweep still waits.
      yield* Deferred.succeed(connected, undefined)
      mark("driver_connected")
      if (verify) {
        if (!instance) throw new Error("Native instance unavailable for MCP recovery.")
        const owner = yield* host.sessions.get({ sessionID: verify.sessionID })
        if (owner.agent !== verify.agent) throw new Error("Current native MCP permission changed.")
        const allowed = yield* Effect.gen(function* () {
          yield* (yield* Plugin.Service).awaitActivation
          const permission = yield* Permission.Service
          return yield* permission.allows({
            sessionID: owner.id, agent: verify.agent, action: verify.action, resources: ["*"], save: ["*"],
          })
        }).pipe(instance.provide(owner))
        if (allowed !== verify.allowed) throw new Error("Current native MCP permission changed.")
        yield* Effect.sync(verify.reconcile)
      }
      mark("recovery_checks_done")
      yield* Deferred.succeed(admitted, undefined)
      mark("barrier_open")
      // Introspection uses the same private SDK instance, not a second host,
      // the user's global config, or a model request. Never grant a capability.
      const inspectRegistry = (sessionID: Session.ID, rules: Permission.Ruleset) =>
        Effect.gen(function* () {
          if (!instance) return { status: "unavailable" as const, registered: [], snapshot: [] }
          const owner = yield* host.sessions.get({ sessionID })
          const observed = yield* Effect.exit(Effect.gen(function* () {
            yield* (yield* Plugin.Service).awaitActivation
            const registry = yield* Tool.Service
            const tools = yield* registry.list()
            const snapshot = yield* registry.snapshot(rules)
            return {
              status: "observed" as const,
              registered: tools.map(tool => tool.id),
              snapshot: snapshot.definitions.map(tool => tool.name),
              codeMode: inspectCodeModeCatalog(snapshot),
            }
          }).pipe(instance.provide(owner)))
          if (Exit.isSuccess(observed)) return observed.value
          return { status: "unavailable" as const, registered: [], snapshot: [] }
        })
      return { ...host, inspectRegistry, awaitRecovery: sweep ? Deferred.await(swept) : Effect.void }
    }).pipe(
      Scope.provide(scope),
      Effect.onError((cause) => Scope.close(scope, Exit.failCause(cause))),
    )
  })

// Account text hosts must never resume a persisted native turn. An interrupted
// synthetic probe may leave private session records; only a new explicitly
// admitted invocation can dispatch. No workspace is available to text hosts.
export function createInertAccountHost(options: Omit<OpenCode.CreateOptions,"workspaceProviders">) {
  const deny = () => Effect.die("account text host cannot open workspaces")
  return createTaskHost(options,"cli-open-inert-account",{
    create:deny,connect:deny,suspendForIdle:deny,destroy:deny,
  },()=>Effect.void,false)
}
