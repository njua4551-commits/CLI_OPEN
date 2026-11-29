// Dedicated native SDK host. No tool/session creation and no OAuth export.
import { OpenCode, AbsolutePath, Location, Model, Provider } from "@opencode/sdk/effect"
import { Effect } from "effect"
import { ENDPOINT, oneShot } from "./chatgpt_text_transport.mjs"

const settings = await Bun.stdin.json() as {
  operation: "login" | "propose" | "models" | "check"; database: string; directory: string;
  model?: string; prompt?: string; seconds: number
}
const integrationID = "openai" as never
const methodID = "chatgpt-token-sharing" as never
const location = Location.Ref.make({ directory: AbsolutePath.make(settings.directory) })
const gate = oneShot(settings.model ?? "", settings.prompt ?? "", Date.now() + settings.seconds * 1000)
const denied = async () => { throw new Error("model network disabled outside proposal") }
let phase = "sdk-startup"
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
      fetch: settings.operation === "propose" ? gate.fetch : denied,
    })
    phase = "native-integration"
    const info = yield* host.integration.get({ integrationID, location })
    const methodAvailable = info.data.methods.some(method => method.type === "oauth" && method.id === methodID)
    if (settings.operation === "check") {
      if (!methodAvailable) throw new Error("native ChatGPT method unavailable")
      return { sdk: "ready", oauth_method: true, inference_requests: 0 }
    }
    if (settings.operation === "login") {
      if (info.data.connections.length) throw new Error("profile already has a connection")
      if (!methodAvailable) throw new Error("native ChatGPT method unavailable")
      phase = "browser-authorization"
      const started = yield* host.integration.oauth.connect({ integrationID, methodID, location })
      const attempt = started.data
      const url = new URL(attempt.url)
      if (url.origin !== "https://auth.openai.com" || attempt.mode !== "auto")
        throw new Error("unexpected OAuth authorization method")
      yield* Effect.addFinalizer(() => host.integration.oauth.cancel({
        integrationID, attemptID: attempt.attemptID, location,
      }).pipe(Effect.ignore))
      // Operator opens the official authorization URL. No credential export.
      console.error("Open this official authorization URL in a browser on the SAME machine. Do not share it.\n" + url.href)
      console.error("Waiting for local browser callback; remote/headless login is not supported by this command.")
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
    phase = "native-model-catalog"
    const available = yield* host.model.list({ location })
    const models = available.data.filter(model => model.providerID === "openai" &&
      model.enabled !== false && (model.type === undefined || model.type === "chat"))
      .map(model => ({ id: model.id, upstream: model.modelID }))
    if (settings.operation === "models")
      return { catalog: "pinned-sdk-not-live-entitlement", models, inference_requests: 0 }
    if (!settings.model || !settings.prompt) throw new Error("missing generation parameters")
    if (!models.some(model => model.id === settings.model && model.upstream === settings.model))
      throw new Error("selected model unavailable or aliased; use chatgpt-models")
    phase = "native-generation"
    const model = Model.Ref.make({ providerID: Provider.ID.make("openai"), id: Model.ID.make(settings.model) })
    const answer = yield* host.experimental.generate.text({ model, prompt: settings.prompt })
    if (!gate.state.completed || gate.state.requests !== 1 ||
        answer.text !== gate.state.answer) throw new Error("unverified native inference result")
    return { answer: answer.text, requests: 1, usage: gate.state.usage }
  }).pipe(Effect.timeout(settings.seconds * 1000))))
  console.log(JSON.stringify(report))
} catch {
  // Never dump SDK exceptions, response bodies or credential-bearing headers.
  console.error("ChatGPT operation failed at " + phase +
    "; transport stage: " + gate.state.phase +
    "; provider HTTP status: " + (gate.state.status ?? "not observed") +
    "; inference dispatches: " + gate.state.requests + ". No automatic retry.")
  if (phase === "native-model-catalog") console.error("Run chatgpt-models to inspect the pinned native catalog.")
  if (phase === "browser-authorization") console.error("Check the browser callback on the local machine and account consent.")
  process.exitCode = 1
}
