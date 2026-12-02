// OpenCode v2.3.2 native server plugin. Explicit native config opt-in only.
import { define, type Context } from "@opencode/plugin/effect/plugin"
import type { SessionHooks } from "@opencode/plugin/effect/session"
import { Effect } from "effect"
import { optimizeSystemParts } from "./policy.mjs"

export default define({
  id: "cli-open.context-policy",
  effect: (ctx: Context) => Effect.gen(function* () {
    const enabled = ctx.options.optimize === true
    const metrics = ctx.options.metrics === true
    if (!enabled && !metrics) return
    const hook = (kind: "primary" | "compaction" | "generate") =>
      (event: SessionHooks["context"]) => Effect.gen(function* () {
        const result = optimizeSystemParts(event.system, enabled)
        // No changes to messages, options, tools, model, permissions or result.
        if (result.metrics.removed_parts > 0)
          event.system.splice(0, event.system.length, ...result.system)
        if (metrics)
          yield* Effect.logDebug("CLI_OPEN native context measurement", {
            kind,
            ...result.metrics,
          })
      })
    yield* ctx.session.hook("context", hook("primary"))
    yield* ctx.session.hook("compaction", hook("compaction"))
    yield* ctx.session.hook("generate", hook("generate"))
  }),
})
