// Inert native registry observation. No account, model call or tool execution.
// Reuse the same admission and registry path as supervised native tasks.
import { AbsolutePath, Location, Workspace } from "@opencode/sdk/effect"
import { makeMemoryDriver } from "@opencode/core/environment/index"
import { Effect } from "effect"
import { createTaskHost } from "./task_sdk"
import { describeRegistry } from "./task_request_policy.mjs"

const source = "clean-native-sdk-session"
const marker = "[end CLI_OPEN supervisor context]\n\n"

export const discoverNativeRegistry = (directory: string, database: string) =>
  Effect.scoped(Effect.gen(function* () {
    const provider = "owned"
    const workspaceID = Workspace.ID.make("wrk_" + crypto.randomUUID().replaceAll("-", ""))
    const permissions = [{ action: "*", resource: "*", effect: "deny" as const }]
    let fetchAttempts = 0
    const driver = {
      create: () => Effect.succeed({ binding: {} }),
      connect: () => Effect.succeed(makeMemoryDriver()),
      suspendForIdle: () => Effect.void,
      destroy: () => Effect.void,
    }
    const host = yield* createTaskHost({
      database: { path: database },
      config: { directory, project: false, claude: false, content: JSON.stringify({ permissions }) },
      models: { fetch: false }, fs: { filewatcher: false, fff: false },
      log: { level: "fatal", emit: () => {} },
      fetch: async () => { fetchAttempts++; throw new Error("network disabled in registry discovery") },
    }, provider, driver, () => Effect.void, false)
    yield* host.workspace.create({ id: workspaceID, provider })
    const session = yield* host.sessions.create({
      title: "Inert native capability discovery",
      location: Location.Ref.make({ directory: AbsolutePath.make(directory), workspaceID }),
    })
    const observed = yield* host.inspectRegistry(session.id, permissions)
    const report = describeRegistry(observed)
    if (fetchAttempts || report.status !== "observed" || report.truncated ||
        report.registered.length === 0 || report.registered.length !== observed.registered.length ||
        report.snapshot.length !== observed.snapshot.length)
      throw new Error("native capability observation incomplete")
    const result = {
      source, status: "observed", registered: report.registered,
      registered_count: report.registered_count, native_snapshot: report.snapshot,
      native_snapshot_count: report.snapshot_count, exposed: [], callable: [],
      discovery_inference_requests: 0,
    }
    if (new TextEncoder().encode(JSON.stringify(result)).length > 8192)
      throw new Error("native capability observation exceeds its budget")
    return result
  }))

export type NativeDiscovery = Effect.Success<ReturnType<typeof discoverNativeRegistry>>

export function augmentDiscoveryPrompt(prompt: string, report: NativeDiscovery) {
  const end = prompt.indexOf(marker)
  if (!prompt.startsWith("[CLI_OPEN supervisor context]\n") || end < 0 || end > 1600)
    throw new Error("missing supervisor-owned identity")
  const offset = end + marker.length
  const prefix = prompt.slice(0, offset)
  const tail = prompt.slice(offset)
  return prefix +
    "Verified native capability observation from a separate clean SDK session (no account, files, tools or inference). " +
    "This is the installed native registry, not the authenticated OAuth session's callable registry. " +
    "A registered or snapshot tool is not a permission grant. Current OAuth exposure and callable count remain zero. " +
    "Distinguish observed registry names from optional supervisor profile capabilities and unqualified operations. " +
    "Recommend only existing authorized profiles; do not claim you executed, activated or can self-authorize a tool.\n" +
    JSON.stringify(report) + "\n\n" + tail
}
