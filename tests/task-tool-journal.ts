import assert from "node:assert/strict"
import { Database } from "bun:sqlite"
import { mkdtempSync, rmSync, readFileSync } from "node:fs"
import { join } from "node:path"
import { tmpdir } from "node:os"
import { openToolJournal } from "../implementacion/supervisor/task_tool_journal"

const root = mkdtempSync(join(tmpdir(), "native-tool-journal-"))
const binding = { session: "ses_fixture", workspace: "wrk_fixture", model: "fixture",
  maxCalls: 2, names: ["read", "glob"] }
function fixture(name: string) {
  const path = join(root, name + ".sqlite")
  const db = new Database(path)
  db.exec("CREATE TABLE task (request_limit INTEGER, expires REAL, closed INTEGER, model TEXT); CREATE TABLE task_owner (session TEXT, workspace TEXT); CREATE TABLE operation (id INTEGER PRIMARY KEY, status TEXT);")
  db.run("INSERT INTO task VALUES (3, ?, 0, 'fixture|responses')", [Date.now()/1000 + 60])
  db.run("INSERT INTO task_owner VALUES (?, ?)", [binding.session, binding.workspace])
  db.close()
  return path
}
const prompt = { type: "message", role: "user", content: "PRIVATE_PROMPT_FIXTURE" }
const a = { type: "function_call", call_id: "call_a", name: "read", arguments: '{"path":"PRIVATE_PATH_FIXTURE","limit":1}' }
const b = { type: "function_call", call_id: "call_b", name: "glob", arguments: '{"pattern":"*.txt"}' }
const ar = { type: "function_call_output", call_id: "call_a", output: "PRIVATE_RESULT_FIXTURE" }
const br = { type: "function_call_output", call_id: "call_b", output: "fixture.txt" }
const body = (...input: typeof prompt[] | any[]) => ({ input: [prompt, ...input] })
function open(path: string, settings = binding) {
  const journal = openToolJournal(path, settings)
  return { ...journal, begin(request: ReturnType<typeof body>) {
    return journal.begin(request, JSON.stringify(request))
  } }
}
function complete(path: string, round: number) {
  using db = new Database(path)
  db.run("INSERT INTO operation VALUES (?, 'complete')", [round])
}
const batch = (...items: typeof a[]) => ({ calls: new Map(items.map(item =>
  [item.call_id, { name: item.name, args: JSON.parse(item.arguments) }])) })
try {
  const path = fixture("success")
  assert.throws(() => openToolJournal(path, { ...binding, session: "ses_other" }))
  const journal = open(path)
  try {
    assert.equal(journal.begin(body()), 1)
    assert.throws(() => journal.begin(body()))
    assert.throws(() => journal.finish(1, batch(a)))
    complete(path, 1)
    journal.finish(1, batch(a))
    assert.throws(() => journal.begin(body(ar)))
    assert.throws(() => journal.begin(body({ ...a, arguments: '{"path":"other"}' }, ar)))
    assert.throws(() => journal.begin({ input: [{ ...prompt, content: "changed" }, a, ar] }))
    assert.equal(journal.begin(body({ ...a, arguments: '{"limit":1,"path":"PRIVATE_PATH_FIXTURE"}' }, ar)), 2)
    complete(path, 2)
    journal.finish(2, batch(b))
    assert.throws(() => journal.begin(body(a, { ...ar, output: "changed" }, b, br)))
    assert.throws(() => journal.begin(body(a, ar, b)))
    assert.throws(() => journal.begin(body(a, ar, b, { ...br, output: "uncommitted" }, br)))
    assert.equal(journal.begin(body(a, ar, b, br)), 3)
    complete(path, 3)
    journal.finish(3, batch())
    assert.throws(() => journal.begin(body(a, ar, b, br)))
  } finally { journal.close() }
  assert.throws(() => openToolJournal(path, binding))
  using db = new Database(path, { readonly: true })
  assert.deepEqual(db.query("SELECT status, terminal FROM native_tool_round ORDER BY id").values(),
    [["complete", 0], ["complete", 0], ["complete", 1]])
  assert.deepEqual(db.query("SELECT count(*), count(result_hash) FROM native_tool_call").values(), [[2, 2]])
  const stored = readFileSync(path)
  for (const secret of ["PRIVATE_PROMPT_FIXTURE", "PRIVATE_PATH_FIXTURE", "PRIVATE_RESULT_FIXTURE", "call_a"])
    assert.equal(stored.includes(secret), false)

  const limited = fixture("limited")
  const one = open(limited, { ...binding, maxCalls: 1 })
  try {
    one.begin(body())
    complete(limited, 1)
    one.finish(1, batch(a))
    one.begin(body(a, ar))
    complete(limited, 2)
    assert.throws(() => one.finish(2, batch(b)))
    assert.throws(() => one.begin(body(a, ar)))
  } finally { one.close() }
  using denied = new Database(limited, { readonly: true })
  assert.deepEqual(denied.query("SELECT status FROM native_tool_round ORDER BY id").values(),
    [["complete"], ["pending"]])
  assert.deepEqual(denied.query("SELECT count(*) FROM native_tool_call").values(), [[1]])

  const atomic = fixture("atomic")
  const invalid = open(atomic)
  try {
    invalid.begin(body())
    complete(atomic, 1)
    assert.throws(() => invalid.finish(1, batch(a, { ...b, name: "shell" })))
  } finally { invalid.close() }
  using rollback = new Database(atomic, { readonly: true })
  assert.deepEqual(rollback.query("SELECT count(*) FROM native_tool_call").values(), [[0]])
  assert.deepEqual(rollback.query("SELECT status FROM native_tool_round").values(), [["pending"]])
  assert.throws(() => openToolJournal(atomic, binding))
} finally { rmSync(root, { recursive: true, force: true }) }
console.log("PASS native Responses durable tool journal: ownership, immutable replay, budgets, atomic batches, crash refusal and digest-only records")
