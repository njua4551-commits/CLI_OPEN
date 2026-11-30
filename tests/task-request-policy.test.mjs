import assert from "node:assert/strict"
import test from "node:test"

import { prepareRequest, IDENTITY_MARKER } from "../implementacion/supervisor/task_request_policy.mjs"

const identity = [
  IDENTITY_MARKER,
  "Harness: CLI_OPEN supervisor over OpenCode SDK fixture.",
  "Model: fixture (provider supervised).",
  "Tools exposed by the supervisor: read, skill.",
  "Authority: the supervisor owns permissions, budgets and capability activation.",
].join("\n")

const body = (tools, extra = {}) => ({
  model: "fixture",
  messages: [
    { role: "system", content: "base" },
    { role: "user", content: "Read input.txt" },
  ],
  tools,
  ...extra,
})

const read = {
  type: "function",
  function: {
    name: "read",
    description: "Read the contents of a file or directory.",
    parameters: { type: "object", properties: { path: { type: "string" } }, required: ["path"] },
  },
}
const skill = { type: "function", function: { name: "skill", parameters: { type: "object" } } }
const glob = { type: "function", function: { name: "glob", parameters: { type: "object" } } }

test("removes an unauthorized skill tool and rewrites read for a single file", () => {
  const result = prepareRequest(body([read, skill]), {
    allowedTools: ["read"], singleFile: true, identity,
  })
  assert.deepEqual(result.removed, ["skill"])
  assert.deepEqual(result.body.tools.map((tool) => tool.function.name), ["read"])
  const scoped = result.body.tools[0].function
  assert.match(scoped.description, /input\.txt/)
  assert.deepEqual(scoped.parameters.properties.path.enum, ["input.txt"])
  assert.match(result.body.messages[1].content, /Tools exposed by the supervisor: read\./)
  assert.equal(result.body.messages[2].role, "user")
})

test("keeps a project profile and names every exposed tool", () => {
  const result = prepareRequest(body([glob, read, skill]), {
    allowedTools: ["glob", "read"], singleFile: false, identity,
  })
  assert.deepEqual(result.body.tools.map((tool) => tool.function.name), ["glob", "read"])
  assert.match(result.body.messages[1].content, /glob, read/)
  assert.doesNotMatch(result.body.messages[1].content, /skill/)
  assert.doesNotMatch(result.body.tools[1].function.description, /only path available/)
})

test("removes every tool when none is authorized", () => {
  const result = prepareRequest(body([read, skill]), {
    allowedTools: [], singleFile: true, identity,
  })
  assert.equal(result.body.tools, undefined)
  assert.deepEqual(result.removed, ["read", "skill"])
  assert.match(result.body.messages[1].content, /Tools exposed by the supervisor: none\./)
})

test("appends identity to Responses instructions and filters flat tools", () => {
  const result = prepareRequest({
    model: "fixture",
    instructions: "Base instructions",
    input: [{ role: "user", content: "hello" }],
    tools: [{ type: "function", name: "read" }, { type: "function", name: "skill" }],
  }, { allowedTools: ["read"], singleFile: false, identity })
  assert.deepEqual(result.removed, ["skill"])
  assert.match(result.body.instructions, /^Base instructions\n\n\[CLI_OPEN supervisor context\]/)
  assert.match(result.body.instructions, /Tools exposed by the supervisor: read\./)
})

test("is idempotent for the supervisor identity block", () => {
  const first = prepareRequest(body([read]), { allowedTools: ["read"], singleFile: true, identity })
  const second = prepareRequest(first.body, { allowedTools: ["read"], singleFile: true, identity })
  const count = second.body.messages.filter((message) => typeof message.content === "string"
    && message.content.includes(IDENTITY_MARKER)).length
  assert.equal(count, 1)
})

test("does not mutate the caller body", () => {
  const original = body([read, skill])
  prepareRequest(original, { allowedTools: ["read"], singleFile: true, identity })
  assert.equal(original.tools.length, 2)
  assert.equal(original.tools[0].function.description, "Read the contents of a file or directory.")
})
