import { Database } from "bun:sqlite"
import { mkdtempSync, rmSync } from "node:fs"
import { join } from "node:path"
import { strict as assert } from "node:assert"
import { OpenCode, AbsolutePath, Location } from "@opencode/sdk/effect"
import { makeMemoryDriver } from "@opencode/core/environment/index"
import { Effect, Schema } from "effect"
import { AppNodeBuilder } from "@opencode/core/effect/app-node-builder"
import { Location as CoreLocation } from "@opencode/core/location"
import { Tool } from "@opencode/core/tool"
import { Agent } from "@opencode/core/agent"
import { Session } from "@opencode/core/session"
import { SessionMessage } from "@opencode/core/session/message"
import { createTaskHost } from "../implementacion/supervisor/task_sdk"

const home = mkdtempSync("/tmp/cli-open-sdk-admission-")
const path = join(home, "native.sqlite")
const options = {
  database: { path },
  config: {
    directory: home, project: false, claude: false,
    content: JSON.stringify({ permissions: [{ action: "*", resource: "*", effect: "deny" }] }),
  },
  models: { fetch: false },
  fs: { filewatcher: false, fff: false },
  fetch: async () => { throw new Error("network is disabled for the synthetic fixture") },
}
const driver = {
  create: () => Effect.succeed({ binding: {} }),
  connect: () => Effect.succeed(makeMemoryDriver()),
  suspendForIdle: () => Effect.void,
  destroy: () => Effect.void,
}

try {
  const id = await Effect.runPromise(Effect.scoped(Effect.gen(function* () {
    const host = yield* OpenCode.create(options)
    const session = yield* host.sessions.create({
      location: Location.Ref.make({ directory: AbsolutePath.make(home) }),
    })
    return session.id
  })))
  using db = new Database(path, { strict: true })
  const suspended = db.query("SELECT time_suspended, resume_attempts FROM session_v2 WHERE id = ?")
  // Seed an exhausted native claim. The real startup sweep will terminalize
  // it without invoking a model or tool.
  db.run("UPDATE session_v2 SET time_suspended = ?, resume_attempts = 10 WHERE id = ?", [Date.now(), id])
  const claim = suspended.get(id)
  assert.ok(claim)

  await assert.rejects(Effect.runPromise(Effect.scoped(createTaskHost(options, "owned", driver, ({ get }) =>
    Effect.gen(function* () {
      assert.equal((yield* get({ sessionID: id })).id, id)
      yield* Effect.sleep("150 millis")
      assert.deepEqual(suspended.get(id), claim)
      return yield* Effect.fail(new Error("task policy rejected"))
    }),
  ))), /task policy rejected/)
  assert.deepEqual(suspended.get(id), claim)

  const interrupted = await Effect.runPromise(Effect.scoped(
    createTaskHost(options, "owned", driver, () => Effect.interrupt).pipe(Effect.exit),
  ))
  assert.equal(interrupted._tag, "Failure")
  assert.deepEqual(suspended.get(id), claim)

  await Effect.runPromise(Effect.scoped(Effect.gen(function* () {
    yield* createTaskHost(options, "owned", driver, () => Effect.sync(() => {
      assert.deepEqual(suspended.get(id), claim)
    }))
    for (let attempt = 0; attempt < 100; attempt++) {
      if ((suspended.get(id) as { time_suspended: number | null }).time_suspended === null) return
      yield* Effect.sleep("20 millis")
    }
    throw new Error("native recovery did not run after admission")
  })))
  console.log("PASS native SDK startup recovery waits for task admission")
} finally {
  rmSync(home, { recursive: true, force: true })
}


// Qualify the native no-model, no-fetch execution API. Do not add this
// capability to the production agent until nested permissions, persistence,
// and a shared task budget are qualified.
const codeModeNode = AppNodeBuilder.build(Tool.node, [
  CoreLocation.node.replace(CoreLocation.boundNode({ directory: AbsolutePath.make("/tmp") })),
])
await Effect.runPromise(Effect.scoped(Effect.gen(function* () {
  const tools = yield* Tool.Service
  let reads = 0, hidden = 0
  yield* tools.transform(editor => {
    editor.add({
      name: "fixture_read",
      description: "Read synthetic data only",
      input: Schema.Struct({ key: Schema.String }),
      output: Schema.String,
      execute: ({ key }) => Effect.sync(() => { reads++; return { output: key === "allowed" ? "marker" : "" } }),
    })
    editor.add({
      name: "fixture_hidden",
      description: "Never authorized in this fixture",
      input: Schema.Struct({}),
      output: Schema.String,
      execute: () => Effect.sync(() => { hidden++; return { output: "unselected" } }),
    })
  })
  const context = {
    sessionID: Session.ID.make("ses_codemode_fixture"),
    agent: Agent.ID.make("build"),
    messageID: SessionMessage.ID.create(),
    progress: () => Effect.void,
  }
  const permissions = [
    { action: "*", resource: "*", effect: "deny" as const },
    { action: "execute", resource: "*", effect: "allow" as const },
    { action: "fixture_read", resource: "*", effect: "allow" as const },
  ]
  const common = {
    tools: ["fixture_read", "fixture_hidden"], bindings: { selected: "allowed" },
    permissions, context, limits: { timeoutMs: 1000, maxToolCalls: 2, maxOutputBytes: 1024 },
  }
  const result = yield* tools.check({ ...common, code: "return await tools.fixture_read({key: selected})" })
  assert.equal(result.ok, true)
  if (!result.ok) throw new Error("native Code Mode read rejected")
  assert.equal(result.value, "marker")
  assert.equal(result.toolCalls.length, 1)
  assert.equal(reads, 1)
  const denied = yield* tools.check({ ...common, code: "return await tools.fixture_hidden({})" })
  assert.equal(denied.ok, false)
  assert.equal(hidden, 0)
  const omitted = yield* tools.check({ ...common, tools: [], code: "return await tools.fixture_read({key: selected})" })
  assert.equal(omitted.ok, false)
  assert.equal(reads, 1)
  const exhausted = yield* tools.check({
    ...common, limits: { ...common.limits, maxToolCalls: 1 },
    code: "await tools.fixture_read({key: selected}); return await tools.fixture_read({key: selected})",
  })
  assert.equal(exhausted.ok, false)
  if (exhausted.ok) throw new Error("nested call budget was not enforced")
  assert.equal(exhausted.error.kind, "ToolCallLimitExceeded")
  assert.equal(reads, 2)
  const disabled = yield* tools.check({
    ...common, permissions: [{ action: "*", resource: "*", effect: "deny" as const }],
    code: "return await tools.fixture_read({key: selected})",
  })
  assert.equal(disabled.ok, false)
  assert.equal(reads, 2)
  const network = yield* tools.check({ ...common, code: "return typeof fetch" })
  assert.equal(network.ok, true)
  if (!network.ok) throw new Error("native Code Mode global probe failed")
  assert.equal(network.value, "undefined")
  assert.equal(hidden, 0)
  const timed = yield* tools.check({
    ...common, limits: { ...common.limits, timeoutMs: 20 }, code: "while (true) {}",
  })
  assert.equal(timed.ok, false)
  if (timed.ok) throw new Error("Code Mode time limit was not enforced")
  assert.equal(timed.error.kind, "TimeoutExceeded")
  const oversized = yield* tools.check({
    ...common, limits: { ...common.limits, maxOutputBytes: 16 },
    bindings: { payload: "fixture data ".repeat(30) }, code: "return payload",
  })
  assert.equal(oversized.ok, true)
  if (!oversized.ok) throw new Error("Code Mode output probe failed")
  assert.equal(typeof oversized.value, "string")
  assert.match(String(oversized.value), /result truncated/)

  const snapshot = yield* tools.snapshot([
    ...permissions, { action: "execute", resource: "*", effect: "deny" },
  ])
  const keys = ["allowed", "missing"]
  const started = performance.now()
  const individual = []
  for (const [index, key] of keys.entries()) {
    const item = yield* snapshot.execute({
      ...context, call: { id: "fixture_" + index, name: "fixture_read", input: { key } },
    })
    individual.push(item.output)
  }
  const individualMs = performance.now() - started
  const bundledStarted = performance.now()
  const bundled = yield* tools.check({
    ...common, bindings: { keys },
    code: "return [await tools.fixture_read({key: keys[0]}), await tools.fixture_read({key: keys[1]})]",
  })
  if (!bundled.ok) throw new Error("Code Mode comparison failed")
  assert.deepEqual(individual, ["marker", ""])
  assert.deepEqual(bundled.value, individual)
  assert.equal(bundled.toolCalls.length, keys.length)
  console.log(JSON.stringify({ workload: "matched-native-tool-results",
    individual_ms: individualMs, bundled_ms: performance.now() - bundledStarted,
    result_json_bytes: new TextEncoder().encode(JSON.stringify(individual)).length,
    calls_per_path: keys.length, provider_requests: 0 }))
}).pipe(Effect.provide(codeModeNode))))
console.log("PASS native Code Mode check: tool selection, denial, nested call, time and output limits, and absent fetch (no model)")
