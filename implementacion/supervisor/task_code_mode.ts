import type { Permission } from "@opencode/core/permission"
import { Tool } from "@opencode/core/tool"
import { Effect, Layer, Schema } from "effect"

const name = "run_read_batch"
const maxCodeBytes = 2048

export function readBatch(settings: { session: string; permissions: Permission.Ruleset; outputBytes?: number }) {
  const outputBytes = settings.outputBytes ?? 4096
  if (!Number.isSafeInteger(outputBytes) || outputBytes < 512 || outputBytes > 32768) {
    throw new Error("Invalid read batch output byte budget")
  }
  const layer = Tool.node.mapLayer(nativeLayer =>
    Layer.effect(Tool.Service, Effect.gen(function* () {
      const native = yield* Tool.Service
      const permissions = [
        ...settings.permissions,
        // Authorize only this call to Tool.check. The session must continue
        // denying the built-in full execute tool and background jobs.
        { action: "execute", resource: "*", effect: "allow" as const },
      ]
      yield* native.transform(editor => editor.add({
        name,
        description: "Run bounded JavaScript with up to two calls to tools.read({path}). Use only the selected snapshot. A direct read is still required to validate the final answer.",
        options: { codemode: false },
        input: Schema.Struct({ code: Schema.String }),
        output: Schema.String,
        execute: ({ code }, context) => Effect.gen(function* () {
          if (context.sessionID !== settings.session || !code.trim() || Buffer.byteLength(code) > maxCodeBytes) {
            return yield* new Tool.Error({ message: "Read batch rejected." })
          }
          const check = native.check({
            code, tools: ["read"], permissions, bindings: {},
            context: { ...context, progress: () => Effect.void },
            limits: { maxToolCalls: 2, timeoutMs: 1000, maxOutputBytes: outputBytes },
          })
          const result = yield* (context.cancel
            ? Effect.raceFirst(check, context.cancel.pipe(Effect.andThen(
                Effect.fail(new Tool.Error({ message: "Read batch cancelled." })),
              )))
            : check)
          if (!result.ok) return yield* new Tool.Error({ message: "Read batch failed or exceeded its limits." })
          const output = JSON.stringify(result.value ?? null)
          if (Buffer.byteLength(output) > 2 * outputBytes) {
            return yield* new Tool.Error({ message: "Read batch output too large." })
          }
          return { output }
        }),
      }))
      return Tool.Service.of({
        ...native,
        transform: update => native.transform(editor => {
          update(editor)
          if (editor.get("read")?.options?.codemode === false) {
            editor.update("read", read => { read.options = { ...read.options, codemode: true } })
          }
        }),
      })
    })).pipe(Layer.provide(nativeLayer)),
  )
  return Tool.node.replace(layer)
}
