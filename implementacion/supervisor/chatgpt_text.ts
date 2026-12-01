// Dedicated account SDK owner. Text operations remain tool-free; the
// separately approved synthetic probe owns its own native memory session.
import { OpenCode, AbsolutePath, Location, Model, Provider } from "@opencode/sdk/effect"
import { Effect } from "effect"
import { ENDPOINT, oneShot } from "./chatgpt_text_transport.mjs"
import { createInertAccountHost } from "./task_sdk"

const settings = await Bun.stdin.json() as {
  operation: "login" | "propose" | "models" | "check" | "discover" | "read-probe"; database: string; directory: string;
  model?: string; prompt?: string; seconds: number; spoolDirectory?: string
  discoveryDatabase?: string; discoveryDirectory?: string; probeState?: string
  budgets?: { request_bytes: number; stream_bytes: number; answer_bytes: number;
    event_bytes: number; max_events: number }
}
const integrationID = "openai" as never
const methodID = "chatgpt-token-sharing" as never
const location = Location.Ref.make({ directory: AbsolutePath.make(settings.directory) })
const deadline = Date.now() + settings.seconds * 1000
let gate: ReturnType<typeof oneShot> | undefined
const denied = async () => { throw new Error("model network disabled outside proposal") }
let phase = "sdk-startup"
let diagnostic = "SDK initialization failed."
try {
  const report = await Effect.runPromise(Effect.scoped(Effect.gen(function* () {
    if (settings.operation === "read-probe") {
      phase = "native-read-probe"
      diagnostic = "Native OAuth synthetic read probe failed; no automatic retry."
      if (!settings.model || !settings.probeState || settings.prompt !== undefined)
        throw new Error("invalid synthetic read probe settings")
      const probe = yield* Effect.promise(() => import("./oauth_read_probe"))
      return yield* probe.nativeReadProbe({
        database:settings.database,directory:settings.directory,state:settings.probeState,
        model:settings.model,seconds:settings.seconds,
      })
    }
    let nativeDiscovery: import("./task_discovery").NativeDiscovery | undefined
    let prompt = settings.prompt
    if (settings.discoveryDatabase && settings.discoveryDirectory) {
      phase = "native-capability-discovery"
      diagnostic = "Native capability discovery failed; no inference dispatched."
      const discovery = yield* Effect.promise(() => import("./task_discovery"))
      nativeDiscovery = yield* discovery.discoverNativeRegistry(settings.discoveryDirectory, settings.discoveryDatabase)
      if (settings.operation === "discover") return { native_discovery: nativeDiscovery, inference_requests: 0 }
      if (settings.operation !== "propose" || !prompt) throw new Error("invalid capability discovery route")
      prompt = discovery.augmentDiscoveryPrompt(prompt, nativeDiscovery)
    } else if (settings.operation === "discover") throw new Error("missing discovery scope")
    phase = "sdk-startup"
    diagnostic = "SDK initialization failed."
    const host = yield* createInertAccountHost({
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
      fetch: (...args: Parameters<typeof fetch>) => gate ? gate.fetch(...args) : denied(),
    })
    phase = "native-integration"
    diagnostic = "Native ChatGPT integration or OAuth method unavailable."
    // The pinned integration endpoint reads immediately. The model endpoint
    // waits for the same location's built-in plugins to finish activation.
    const available = yield* host.model.list({ location })
    const info = yield* host.integration.get({ integrationID, location })
    const methodAvailable = info.data.methods.some(method => method.type === "oauth" && method.id === methodID)
    if (settings.operation === "check") {
      if (!methodAvailable) throw new Error("native ChatGPT method unavailable")
      return { sdk: "ready", oauth_method: true, inference_requests: 0 }
    }
    if (settings.operation === "login") {
      if (info.data.connections.length === 1 && info.data.connections[0].type === "credential" &&
          info.data.connections[0].method === "oauth") return { connected: true }
      if (info.data.connections.length) throw new Error("unexpected native connection")
      if (!methodAvailable) throw new Error("native ChatGPT method unavailable")
      phase = "browser-authorization"
      diagnostic = "Browser authorization did not complete. Check account consent and the local callback."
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
    diagnostic = "ChatGPT authentication is missing or incompatible. Run chatgpt-login with a dedicated profile."
    if (info.data.connections.length !== 1 || info.data.connections[0].type !== "credential" ||
        info.data.connections[0].method !== "oauth") throw new Error("dedicated native sign-in required")
    phase = "native-model-catalog"
    diagnostic = "Native model catalog unavailable."
    const models = available.data.filter(model => model.providerID === "openai" &&
      model.enabled !== false && (model.type === undefined || model.type === "chat"))
      .map(model => ({ id: model.id, upstream: model.modelID }))
    if (settings.operation === "models")
      return { catalog: "pinned-sdk-not-live-entitlement", models, inference_requests: 0 }
    if (!settings.model || !prompt) throw new Error("missing generation parameters")
    diagnostic = "Selected model unavailable. Run chatgpt-models."
    const selected = models.find(model => model.id === settings.model)
    if (!selected?.upstream) throw new Error("selected model unavailable")
    const budget = settings.budgets
    gate = oneShot(selected.upstream, prompt, deadline, undefined, {
      requestBytes: budget?.request_bytes, streamBytes: budget?.stream_bytes,
      answerBytes: budget?.answer_bytes, eventBytes: budget?.event_bytes,
      maxEvents: budget?.max_events, spoolDirectory: settings.spoolDirectory,
    })
    phase = "native-generation"
    diagnostic = "Native generation failed before a verified response."
    const model = Model.Ref.make({ providerID: Provider.ID.make("openai"), id: Model.ID.make(settings.model) })
    const answer = yield* host.experimental.generate.text({ model, prompt })
    if (!gate.state.completed || gate.state.requests !== 1 || gate.state.metrics.replay !== "complete") {
      gate.state.streamCheck ??= "sdk-replay-incomplete"
      throw new Error("unverified native inference result")
    }
    gate.state.phase = "stream-finalization"
    if (answer.text !== gate.state.answer) {
      gate.state.streamCheck = "sdk-answer-mismatch"
      throw new Error("SDK answer differs from the verified stream")
    }
    gate.state.phase = "completed"
    return { answer: answer.text, requests: 1, usage: gate.state.usage, transport: gate.state.metrics,
      ...(nativeDiscovery ? { native_discovery: nativeDiscovery } : {}) }
  }).pipe(Effect.timeout(settings.seconds * 1000))))
  gate?.close()
  console.log(JSON.stringify(report))
} catch {
  // Freeze admission before observing the dispatch count. A still-running
  // validation task cannot start a request after a zero-dispatch report.
  if (gate?.state.metrics.replay === "active") {
    gate.state.phase = "stream-replay"
    gate.state.streamCheck ??= "sdk-replay-failed"
  }
  if (gate?.state.metrics.replay === "complete" && !gate.state.streamCheck) {
    gate.state.phase = "stream-finalization"
    gate.state.streamCheck = "sdk-finalization-failed"
  }
  const transportFailure = gate && {
    phase: gate.state.phase, streamCheck: gate.state.streamCheck,
    metrics: { ...gate.state.metrics, replay: gate.state.metrics.replay === "active"
      ? "failed" : gate.state.metrics.replay },
  }
  gate?.close()
  // Never dump SDK exceptions, response bodies or credential-bearing headers.
  if (phase === "native-generation" && gate) {
    const { status, networkFailure } = gate.state
    const transport = transportFailure?.phase ?? "not-called"
    if (status === 401) diagnostic = "ChatGPT authorization expired or was revoked. Sign in with a new private profile."
    else if (status === 403) diagnostic = "ChatGPT denied authorization, model access or plan eligibility."
    else if (status === 404) diagnostic = "ChatGPT model or Responses route unavailable."
    else if (status === 429) diagnostic = "ChatGPT quota or rate limit reached."
    else if (networkFailure) diagnostic = "ChatGPT network or TLS connection failed, or the provider redirected."
    else if (gate.state.streamCheck === "output-length")
      diagnostic = "ChatGPT output truncated (max_output_tokens). No automatic retry."
    else if (transport.startsWith("stream-") || transport === "completed")
      diagnostic = "ChatGPT returned an invalid or incomplete response."
    else if (transport === "request-validation") diagnostic = "Native request rejected by the text transport."
    else if (transport === "not-called")
      diagnostic = "Native generation could not resolve the model or renew ChatGPT authorization."
  }
  // The Python owner accepts only exact allowlisted diagnostics from stdout.
  if (phase === "native-read-probe") {
    console.log(JSON.stringify({error:diagnostic}))
    console.error(diagnostic + " Inspect the private dispatch reservations; no automatic retry.")
    process.exitCode = 1
  } else {
  console.log(JSON.stringify({ error: diagnostic, dispatches: gate?.state.requests ?? 0 }))
  console.error(diagnostic)
  console.error("ChatGPT operation failed at " + phase +
    "; transport stage: " + (transportFailure?.phase ?? "not-called") +
    (transportFailure?.streamCheck ? "; stream check: " + transportFailure.streamCheck : "") +
    "; content type: " + (gate?.state.contentType ?? "not observed") +
    "; provider HTTP status: " + (gate?.state.status ?? "not observed") +
    "; inference dispatches: " + (gate?.state.requests ?? 0) + ". No automatic retry.")
  if (transportFailure) console.error(JSON.stringify({ transport: transportFailure.metrics }))
  process.exitCode = 1
  }
}
