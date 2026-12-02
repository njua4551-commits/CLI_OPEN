// Optional native OpenCode v2.3.2 subagent policy. Existing Job/Subagent
// execution and permission enforcement remain owned by OpenCode.
import { define, type Context } from "@opencode/plugin/effect/plugin"
import { Agent } from "@opencode/schema/agent"
import { Tool } from "@opencode/schema/tool"
import { Effect } from "effect"
import { checkDelegation, createAdmissionCounter, MAX_CHILDREN } from "./policy.mjs"

export default define({
  id: "cli-open.delegation-policy",
  effect: (ctx: Context) => Effect.gen(function* () {
    if (ctx.options.enabled !== true) return
    const mode = ctx.options.mode
    const reserve = createAdmissionCounter()
    yield* ctx.tool.hook("execute.before", event =>
      Effect.gen(function* () {
        if (event.tool !== "subagent") return
        if (mode !== "manual")
          return yield* new Tool.Error({ message: checkDelegation({mode}) ?? "Delegation denied." })
        const input = event.input
        if (!input || typeof input !== "object" || !("agent" in input) || typeof input.agent !== "string")
          return yield* new Tool.Error({ message: "Invalid native subagent input." })
        const parent = yield* ctx.session.get({sessionID:event.sessionID})
        const history = yield* ctx.session.context({sessionID:event.sessionID})
        const {data:agent} = yield* ctx.agent.get({agentID:Agent.ID.make(input.agent)})
        const reason = checkDelegation({mode,parent,location:ctx.location,input,history,agent})
        if (reason) return yield* new Tool.Error({message:reason})
        const {data:children} = yield* ctx.session.list({parentID:parent.id,limit:MAX_CHILDREN})
        if (!reserve(parent.id,children.length))
          return yield* new Tool.Error({message:"CLI_OPEN native delegation admission limit reached."})
        // Return without invoking or rewriting the tool. Native SubagentTool
        // still checks its own depth, permissions, parent and model.
      }).pipe(Effect.mapError(error => error instanceof Tool.Error ? error :
        new Tool.Error({message:"CLI_OPEN could not verify native delegation preconditions."}))))
    yield* ctx.permission.hook("evaluate", event => Effect.sync(() => {
      // Narrow only. Never convert a denial to an allow or grant a new rule.
      if (mode === "manual" && event.action === "subagent" && event.effect === "allow")
        event.effect = "ask"
    }))
  }),
})
