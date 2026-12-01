import { SystemPart } from "@opencode/ai/effect"
import { Effect, type Scope } from "effect"
import { isOwnedIdentity, renderIdentity } from "./task_request_policy.mjs"

export type IdentityHook = "context" | "compaction" | "generate"
export type IdentityCounts = Record<IdentityHook, number>
type Policy = { identity: string; allowedTools: readonly string[] }
type Event = { system: Array<ReturnType<typeof SystemPart.make>>; tools: Record<string, unknown> }
type Register = (kind: IdentityHook, callback: (event: Event) => Effect.Effect<void>) =>
  Effect.Effect<unknown, never, Scope.Scope>

// Share the exact registration and callback with the native request fixture.
// The hook describes policy; it does not grant, rename or execute tools.
export function registerIdentityHooks(register: Register, policy: Policy, counts: IdentityCounts) {
  const allowed = new Set(policy.allowedTools)
  return Effect.gen(function* () {
    for (const kind of ["context", "compaction", "generate"] as const) {
      yield* register(kind, event => Effect.sync(() => {
        const tools = Object.keys(event.tools).filter(name => allowed.has(name))
        const block = renderIdentity(policy.identity, tools)
        // A native compaction/generate event may already carry an earlier
        // identity part. Remove only exact supervisor-owned parts.
        for (let index = event.system.length - 1; index >= 0; index--) {
          if (isOwnedIdentity(event.system[index]!.text, policy.identity)) event.system.splice(index, 1)
        }
        event.system.splice(1, 0, SystemPart.make(block))
        counts[kind]++
      }))
    }
  })
}

export function identityPlugin(policy: Policy, counts: IdentityCounts):
  NonNullable<import("@opencode/sdk/effect").OpenCode.CreateOptions["plugins"]>[number] {
  return {
    id: "cli-open.supervisor-identity",
    effect: ctx => registerIdentityHooks((kind, callback) => ctx.session.hook(kind, callback), policy, counts),
  }
}
