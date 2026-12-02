// Opt-in native server plugin for the pinned OpenCode v2.3.2 contract.
import { define, type Context } from "@opencode/plugin/effect/plugin"
import type { SessionHooks } from "@opencode/plugin/effect/session"
import { Effect } from "effect"
import { allowedModel, chooseVariant, lastUserText } from "./policy.mjs"

export default define({
  id: "cli-open.adaptive-reasoning",
  effect: (ctx: Context) => Effect.gen(function* () {
    if (ctx.options.enabled !== true) return
    yield* ctx.session.hook("experimental.model.resolve", (event: SessionHooks["experimental.model.resolve"]) =>
      Effect.gen(function* () {
        // Preserve native title/compaction/generate and explicit user variants.
        if (event.kind !== "primary") return
        const policy = allowedModel(ctx.options, event.model)
        if (!policy) return
        const session = yield* ctx.session.get({ sessionID: event.sessionID })
        if (session.parentID || session.location.directory !== ctx.location.directory ||
            session.location.workspaceID !== ctx.location.workspaceID) return
        // Native Session.context reads the stored active window; it does not
        // resolve a model or perform a generation. Nothing is persisted here.
        const history = yield* ctx.session.context({ sessionID: event.sessionID })
        const text = lastUserText(history)
        if (text === undefined) return
        const { data } = yield* ctx.model.list()
        const model = data.find(item => item.providerID === event.model.providerID && item.id === event.model.id)
        const selected = chooseVariant({ref:event.model, catalog:model, text, policy})
        const variant = model?.variants.find(item => item.id === selected)
        if (!variant) {
          if (ctx.options.metrics === true)
            yield* Effect.logInfo("CLI_OPEN N06 reasoning", { status: "native-default-no-compatible-variant", classifier_requests: 0 })
          return
        }
        event.model = { ...event.model, variant: variant.id }
        if (ctx.options.metrics === true)
          yield* Effect.logInfo("CLI_OPEN N06 reasoning", { status: "selected", variant: variant.id, classifier_requests: 0 })
      }).pipe(Effect.catch(() => ctx.options.metrics === true
        ? Effect.logInfo("CLI_OPEN N06 reasoning", { status: "native-default-context-unavailable", classifier_requests: 0 })
        : Effect.void)))
  }),
})
