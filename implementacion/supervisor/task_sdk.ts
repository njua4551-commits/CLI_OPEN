import { SessionRestart } from "@opencode/core/session/execution/restart"
import { Instance } from "@opencode/core/instance/service"
import { Permission } from "@opencode/core/permission"
import { Tool } from "@opencode/core/tool"
import type { Agent } from "@opencode/core/agent"
import { Plugin } from "@opencode/core/plugin"
import { OpenCode, Session, WorkspaceDriver } from "@opencode/sdk/effect"
import { Deferred, Effect, Exit, Layer, Option, Scope } from "effect"

type Overrides = NonNullable<NonNullable<Parameters<typeof OpenCode.create>[1]>["overrides"]>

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
