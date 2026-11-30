import { Database } from "bun:sqlite"
import { createHash, randomBytes } from "node:crypto"
import { Agent } from "@opencode/core/agent"
import { Mcp } from "@opencode/core/mcp/index"
import { McpTool } from "@opencode/core/tool/mcp"
import { Permission } from "@opencode/core/permission"
import { Effect, Layer } from "effect"

const server = "probe"
const tool = "append"
export const action = McpTool.name(server, tool)
export const agent = Agent.defaultID
const resultText = "Synthetic append completed."
const result = { isError: false, content: [{ type: "text" as const, text: resultText }] }
const invalidReply = () => new Mcp.ToolCallError({
  server: Mcp.ServerName.make(server), tool, message: "MCP result rejected",
})

type Operation = { id: string; nonce: string; status: "pending" | "complete" }

export function taskMcp(settings: {
  identity: string; session: string; workspace: string; ledger: string; receipts: string
  recover: boolean; resume: boolean; permission: "allow" | "deny"
  maxCalls: number
}) {
  if (!Number.isSafeInteger(settings.maxCalls) || settings.maxCalls < 1 || settings.maxCalls > 8) {
    throw new Error("Invalid MCP call limit")
  }
  const db = new Database(settings.ledger, { create: false })
  db.exec("PRAGMA busy_timeout = 3000; PRAGMA synchronous = FULL")
  let admitted = !settings.recover
  if (!settings.recover) db.exec(`
    CREATE TABLE mcp_operation (
      id TEXT PRIMARY KEY, message TEXT NOT NULL, call TEXT NOT NULL, nonce TEXT NOT NULL,
      authorization TEXT NOT NULL CHECK(authorization = 'allow'),
      status TEXT NOT NULL CHECK(status IN ('pending', 'complete'))
    )
  `)

  const operationID = (message: string, call: string) => createHash("sha256")
    .update(JSON.stringify([settings.identity, settings.session, settings.workspace, message, call, server, tool]))
    .digest("hex")

  const readReceipts = () => {
    const receipts = new Database(settings.receipts, { readonly: true })
    try {
      return new Map(receipts.query<{ id: string; nonce: string; committed: number }, []>(
        "SELECT id, nonce, committed FROM effect LIMIT 9",
      ).all().map(({ id, nonce, committed }) => [id, committed === 1 ? nonce : undefined]))
    } finally {
      receipts.close()
    }
  }

  const reconcile = db.transaction(() => {
    const operations = db.query<Operation & { message: string; call: string }, []>(
      "SELECT * FROM mcp_operation LIMIT 9",
    ).all()
    const receipts = readReceipts()
    if (operations.length > settings.maxCalls || receipts.size !== operations.length
      || (operations.length && settings.permission !== "allow")) throw new Error("MCP reconciliation denied")
    for (const row of operations) {
      if (row.id !== operationID(row.message, row.call) || receipts.get(row.id) !== row.nonce) {
        throw new Error("MCP receipt missing or invalid")
      }
    }
    db.run("UPDATE mcp_operation SET status = 'complete' WHERE status = 'pending'")
  })
  const reserve = db.transaction((id: string, message: string, call: string) => {
    const previous = db.query<Operation, [string]>("SELECT * FROM mcp_operation WHERE id = ?").get(id)
    const task = db.query<{ expires: number; available: number }, [number]>(`
      SELECT expires, closed = 0 AND expires > ?
        AND (SELECT count(*) FROM operation) < request_limit
        AND (SELECT coalesce(sum(input_bytes), 0) FROM operation) < byte_limit
        AND (SELECT coalesce(sum(output_limit), 0) FROM operation) < token_limit AS available FROM task
    `).get(Date.now() / 1000)
    if (!task?.available) throw new Error("MCP task budget exhausted")
    if (previous) return { row: previous, dispatch: false }
    if (db.query<{ count: number }, []>("SELECT count(*) AS count FROM mcp_operation").get()!.count >= settings.maxCalls) {
      throw new Error("MCP operation limit exhausted")
    }
    if (settings.resume) throw new Error("New MCP effects are outside recovery scope")
    const row = { id, nonce: randomBytes(32).toString("hex"), status: "pending" as const }
    db.run("INSERT INTO mcp_operation VALUES (?, ?, ?, ?, 'allow', 'pending')", [id, message, call, row.nonce])
    return { row, dispatch: true, expires: task.expires }
  })

  // The pinned registry runs Permission.assert and Mcp.callTool in the same
  // effect fiber. A grant belongs to that fiber and is consumed at dispatch.
  const grants = new WeakMap<object, { message: string; call: string }>()
  const permission = Permission.node.mapLayer((layer) =>
    Layer.effect(Permission.Service, Effect.map(Permission.Service, (native) =>
      Permission.Service.of({
        ...native,
        assert: (input) => Effect.withFiber((fiber) => {
          grants.delete(fiber)
          return native.assert(input).pipe(Effect.tap(() => Effect.sync(() => {
            if (input.action === action && input.sessionID === settings.session
                && input.agent === agent && input.source?.type === "tool" && settings.permission === "allow") {
              grants.set(fiber, { message: input.source.messageID, call: input.source.id })
            }
          })))
        }),
      }),
    )).pipe(Layer.provide(layer)),
  )
  const mcp = Mcp.node.mapLayer((layer) =>
    Layer.effect(Mcp.Service, Effect.map(Mcp.Service, (native) =>
      Mcp.Service.of({
        ...native,
        callTool: (input) => Effect.withFiber((fiber) => Effect.gen(function* () {
          const grant = grants.get(fiber)
          grants.delete(fiber)
          if (!admitted || !grant || input.sessionID !== settings.session || input.server !== server || input.name !== tool
              || Object.keys(input.args ?? {}).length) return yield* new Mcp.ToolCallError({
            server: Mcp.ServerName.make(server), tool, message: "MCP dispatch denied",
          })
          const id = operationID(grant.message, grant.call)
          const { row, dispatch, expires } = reserve.immediate(id, grant.message, grant.call)
          if (dispatch) {
            const reply = yield* native.callTool({ ...input, args: { operationId: id, nonce: row.nonce, expires } })
              .pipe(Effect.mapError(invalidReply))
            const [item] = reply.content
            if (reply.isError || reply.structured !== undefined || reply.content.length !== 1 ||
                item?.type !== "text" || item.text !== resultText) return yield* invalidReply()
          }
          if (readReceipts().get(id) !== row.nonce) return yield* new Mcp.ToolCallError({
            server: Mcp.ServerName.make(server), tool, message: "MCP receipt unavailable",
          })
          db.run("UPDATE mcp_operation SET status = 'complete' WHERE id = ?", [id])
          return result
        })),
      }),
    )).pipe(Layer.provide(layer)),
  )
  return {
    overrides: [Permission.node.replace(permission), Mcp.node.replace(mcp)],
    reconcile: () => {
      reconcile()
      admitted = true
    },
    close: () => db.close(),
  }
}
