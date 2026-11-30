// Local native Responses admission journal. This is not OAuth authentication,
// a tool executor, or a proof that a tool produced a successful side effect.
// The existing gateway still owns model dispatch and token/byte reservations.
// Fresh tasks only: a crashed/uncertain journal cannot be reopened for dispatch.
import { Database } from "bun:sqlite"
import { createHash } from "node:crypto"

const rejected = () => { throw new Error("Native tool journal rejected") }
const identity = (v: unknown): v is string => typeof v === "string" && /^[A-Za-z0-9_.:-]{1,128}$/.test(v)
const hash = (v: string) => createHash("sha256").update(v, "utf8").digest("hex")

// Canonicalize plain JSON values; the journal records digests rather than
// prompts, file contents, provider identifiers or raw tool arguments.
function canonical(v: unknown, depth = 0): string {
  if (depth > 64) return rejected()
  if (v === null || typeof v === "string" || typeof v === "boolean") return JSON.stringify(v)
  if (typeof v === "number" && Number.isFinite(v)) return JSON.stringify(v)
  if (Array.isArray(v)) return "[" + v.map(x => canonical(x, depth + 1)).join(",") + "]"
  if (v && typeof v === "object" && Object.getPrototypeOf(v) === Object.prototype) {
    const obj = v as Record<string, unknown>
    return "{" + Object.keys(obj).sort().map(k => JSON.stringify(k) + ":" + canonical(obj[k], depth + 1)).join(",") + "}"
  }
  return rejected()
}
const digest = (v: unknown) => hash(canonical(v))
const argsDigest = (v: unknown) => {
  if (!v || typeof v !== "object" || Array.isArray(v)) return rejected()
  return digest(v)
}

type Binding = { session: string; workspace: string; model: string; maxCalls: number; names: string[] }
type Task = { request_limit: number; expires: number; closed: number; model: string }
type Round = { id: number; status: string; terminal: number }
type Call = { call_hash: string; name: string; args_hash: string; result_hash: string | null; slots: number }
type VerifiedCall = { name: string; args: unknown }
type Verified = { calls: Map<string, VerifiedCall> }
type Item = { type: string; role?: string; content?: unknown; call_id?: string; name?: string;
  namespace?: string; arguments?: string; output?: unknown }
type RequestBody = { input: Item[] }
const callSlots = (name: string) => name === "run_read_batch" ? 3 : 1
const reservedSlots = (calls: Call[]) => calls.reduce((total, call) => total + call.slots, 0)

export function openToolJournal(path: string, binding: Binding) {
  if (!Number.isSafeInteger(binding.maxCalls) || binding.maxCalls < 1 || binding.maxCalls > 32 ||
      !identity(binding.session) || !identity(binding.workspace) || !binding.names.length ||
      binding.names.some(n => !identity(n)) || new Set(binding.names).size !== binding.names.length) rejected()
  const allowed = new Set(binding.names)
  const db = new Database(path, { create: false, strict: true })
  let closed = false
  try {
    db.exec("PRAGMA busy_timeout = 3000; PRAGMA synchronous = FULL; PRAGMA foreign_keys = ON")
    const task = () => {
      if (closed) return rejected()
      const rows = db.query<Task, []>("SELECT request_limit, expires, closed, model FROM task LIMIT 2").all()
      if (rows.length !== 1 || rows[0]!.closed !== 0 || rows[0]!.expires <= Date.now() / 1000 ||
          rows[0]!.model !== binding.model + "|responses") return rejected()
      return rows[0]!
    }
    const assertOwner = () => {
      const rows = db.query<{ session: string; workspace: string }, []>(
        "SELECT session, workspace FROM task_owner LIMIT 2").all()
      if (rows.length !== 1 || rows[0]!.session !== binding.session || rows[0]!.workspace !== binding.workspace) rejected()
      return task()
    }
    db.transaction(() => {
      assertOwner()
      if (db.query("SELECT 1 FROM operation LIMIT 1").get()) rejected()
      // No IF NOT EXISTS: reopening an existing journal is deliberately denied.
      db.exec("CREATE TABLE native_tool_policy (max_calls INTEGER NOT NULL CHECK(max_calls BETWEEN 1 AND 32), prompt_hash TEXT);")
      db.exec("CREATE TABLE native_tool_round (id INTEGER PRIMARY KEY, status TEXT NOT NULL CHECK(status IN ('pending','complete')), terminal INTEGER NOT NULL CHECK(terminal IN (0,1)), request_hash TEXT NOT NULL);")
      db.exec("CREATE TABLE native_tool_call (call_hash TEXT PRIMARY KEY, round_id INTEGER NOT NULL REFERENCES native_tool_round(id), name TEXT NOT NULL, args_hash TEXT NOT NULL, result_hash TEXT, slots INTEGER NOT NULL CHECK(slots IN (1,3)));")
      db.run("INSERT INTO native_tool_policy VALUES (?, NULL)", [binding.maxCalls])
    }).immediate()

    const rounds = () => db.query<Round, []>("SELECT id, status, terminal FROM native_tool_round ORDER BY id LIMIT 9").all()
    const calls = () => db.query<Call, []>(
      "SELECT call_hash, name, args_hash, result_hash, slots FROM native_tool_call LIMIT 33").all()

    const begin = db.transaction((body: RequestBody, payload: string) => {
      const owner = assertOwner()
      const prior = rounds(), previous = calls()
      if (prior.length >= owner.request_limit || prior.some(r => r.status !== "complete" || r.terminal) ||
          reservedSlots(previous) > binding.maxCalls || !Array.isArray(body.input) || body.input.length > 128) return rejected()
      const users = body.input.filter(item => item.type === "message" && item.role === "user")
      if (users.length !== 1) return rejected()
      const prompt = digest(users[0]!.content)
      const policy = db.query<{ prompt_hash: string | null; max_calls: number }, []>(
        "SELECT prompt_hash, max_calls FROM native_tool_policy").get()
      if (!policy || policy.max_calls !== binding.maxCalls ||
          (policy.prompt_hash !== null && policy.prompt_hash !== prompt)) return rejected()
      if (policy.prompt_hash === null) db.run("UPDATE native_tool_policy SET prompt_hash = ?", [prompt])

      const expected = new Map(previous.map(c => [c.call_hash, c]))
      const seenCalls = new Set<string>(), seenResults = new Set<string>()
      for (const item of body.input) {
        if (item.type !== "function_call" && item.type !== "function_call_output") continue
        if (!identity(item.call_id)) return rejected()
        const key = hash(item.call_id)
        const row = expected.get(key)
        if (!row) return rejected()
        if (item.type === "function_call") {
          if (!identity(item.name) || (item.namespace !== undefined && !identity(item.namespace)) ||
              typeof item.arguments !== "string" || seenCalls.has(key)) return rejected()
          const name = item.namespace ? item.namespace + "." + item.name : item.name
          if (!allowed.has(name) || name !== row.name || argsDigest(JSON.parse(item.arguments)) !== row.args_hash) return rejected()
          seenCalls.add(key)
        } else {
          if (!seenCalls.has(key) || seenResults.has(key)) return rejected()
          const resultHash = digest(item.output)
          if (row.result_hash !== null && row.result_hash !== resultHash) return rejected()
          if (row.result_hash === null) db.run("UPDATE native_tool_call SET result_hash = ? WHERE call_hash = ?",
            [resultHash, key])
          seenResults.add(key)
        }
      }
      if (seenCalls.size !== previous.length || seenResults.size !== previous.length) return rejected()
      const id = prior.length + 1
      db.run("INSERT INTO native_tool_round VALUES (?, 'pending', 0, ?)", [id, hash(payload)])
      return id
    })

    // Commit the full verified call batch BEFORE returning its SSE to OpenCode.
    // A rejected/oversized/duplicate batch leaves the pending round intact.
    const finish = db.transaction((id: number, verified: Verified) => {
      assertOwner()
      const prior = rounds(), previous = calls(), last = prior.at(-1)
      const operation = db.query<{ status: string }, [number]>(
        "SELECT status FROM operation WHERE id = ?").get(id)
      if (!last || last.id !== id || last.status !== "pending" || prior.some(r => r.terminal) ||
          operation?.status !== "complete" ||
          previous.some(c => c.result_hash === null) || !(verified.calls instanceof Map)) return rejected()
      let reserved = reservedSlots(previous)
      const keys = new Set(previous.map(c => c.call_hash))
      for (const [callID, call] of verified.calls) {
        if (!identity(callID) || !allowed.has(call.name)) return rejected()
        const key = hash(callID)
        if (keys.has(key)) return rejected()
        keys.add(key)
        const slots = callSlots(call.name)
        reserved += slots
        if (reserved > binding.maxCalls) return rejected()
        db.run("INSERT INTO native_tool_call VALUES (?, ?, ?, ?, NULL, ?)",
          [key, id, call.name, argsDigest(call.args), slots])
      }
      db.run("UPDATE native_tool_round SET status = 'complete', terminal = ? WHERE id = ?",
        [verified.calls.size === 0 ? 1 : 0, id])
    })
    return {
      begin: (body: RequestBody, payload: string) => begin.immediate(body, payload),
      finish: (id: number, result: Verified) => finish.immediate(id, result),
      close() { if (!closed) { closed = true; db.close() } },
    }
  } catch {
    db.close()
    return rejected()
  }
}
