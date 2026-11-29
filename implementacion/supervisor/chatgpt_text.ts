// Dedicated native SDK host. No tool/session creation and no OAuth export.
import { OpenCode, AbsolutePath, Location, Model, Provider } from "@opencode/sdk/effect"
import { Effect } from "effect"
import { ENDPOINT, oneShot } from "./chatgpt_text_transport.mjs"

const settings = await Bun.stdin.json() as {
  operation: "login" | "propose"; database: string; directory: string;
  model?: string; prompt?: string; seconds: number
}
const integrationID = "openai" as never
const methodID = "chatgpt-token-sharing" as never
const location = Location.Ref.make({ directory: AbsolutePath.make(settings.directory) })
const gate = oneShot(settings.model ?? "", settings.prompt ?? "", Date.now() + settings.seconds * 1000)
const denied = async () => { throw new Error("model network disabled during login") }
try {
  const report = await Effect.runPromise(Effect.scoped(Effect.gen(function* () {
    const host = yield* OpenCode.create({
      database: { path: settings.database },
      config: {
        directory: settings.directory, project: false, claude: false,
        content: JSON.stringify({
          permissions: [{ action: "*", resource: "*", effect: "deny" }],
          providers: { openai: { settings: {
            baseURL: ENDPOINT.slice(0, -"/responses".length), transport: "http",
          } } },
        }),
      },
      models: { fetch: false },
      fs: { filewatcher: false, fff: false },
      log: { level: "fatal", emit: () => {} },
      fetch: settings.operation === "login" ? denied : gate.fetch,
    })
    const info = yield* host.integration.get({ integrationID, location })
    if (settings.operation === "login") {
      if (info.data.connections.length) throw new Error("profile already has a connection")
      if (!info.data.methods.some(method => method.type === "oauth" && method.id === methodID))
        throw new Error("native ChatGPT method unavailable")
      const started = yield* host.integration.oauth.connect({ integrationID, methodID, location })
      const attempt = started.data
      const url = new URL(attempt.url)
      if (url.origin !== "https://auth.openai.com" || attempt.mode !== "auto")
        throw new Error("unexpected OAuth authorization method")
      yield* Effect.addFinalizer(() => host.integration.oauth.cancel({
        integrationID, attemptID: attempt.attemptID, location,
      }).pipe(Effect.ignore))
      // Operator opens the official authorization URL. No credential export.
      console.error("Open this official authorization URL in your browser:\n" + url.href)
      for (;;) {
        const status = yield* host.integration.oauth.status({ integrationID, attemptID: attempt.attemptID, location })
        if (status.data.status === "complete") break
        if (status.data.status !== "pending") throw new Error("native sign-in did not complete")
        yield* Effect.sleep("1 second")
      }
      const connected = yield* host.integration.get({ integrationID, location })
      if (connected.data.connections.length !== 1 ||
          connected.data.connections[0].type !== "credential" ||
          connected.data.connections[0].method !== "oauth") throw new Error("unexpected native connection")
      return { connected: true }
    }
    if (info.data.connections.length !== 1 || info.data.connections[0].type !== "credential" ||
        info.data.connections[0].method !== "oauth") throw new Error("dedicated native sign-in required")
    if (!settings.model || !settings.prompt) throw new Error("missing generation parameters")
    const available = yield* host.model.list({ location })
    if (!available.data.some(model => model.providerID === "openai" && model.id === settings.model))
      throw new Error("selected model unavailable")
    const model = Model.Ref.make({ providerID: Provider.ID.make("openai"), id: Model.ID.make(settings.model) })
    const answer = yield* host.experimental.generate.text({ model, prompt: settings.prompt })
    if (!gate.state.completed || gate.state.requests !== 1 ||
        answer.text !== gate.state.answer) throw new Error("unverified native inference result")
    return { answer: answer.text, requests: 1, usage: gate.state.usage }
  }).pipe(Effect.timeout(settings.seconds * 1000))))
  console.log(JSON.stringify(report))
} catch {
  // Never dump SDK exceptions, response bodies or credential-bearing headers.
  console.error(settings.operation === "login" ? "Native ChatGPT sign-in failed."
    : "ChatGPT proposal failed. Provider HTTP status: " + (gate.state.status ?? "not observed") +
      "; inference dispatches: " + gate.state.requests + ". No automatic retry.")
  process.exitCode = 1
}
