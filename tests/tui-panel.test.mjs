import assert from "node:assert/strict"
import { test } from "node:test"
import { registerPanel } from "../implementacion/tui/panel.mjs"

function fixture(action, prompts = [], selections = [], approvals = []) {
  const calls = [], alerts = [], toasts = []
  let commands
  const context = {
    options: { runtime: "/runtime", project: "/project", reports: "/reports",
      profile: "/profile", localProfile: "/local.json", home: "/home/user", memoryState: "/state" },
    keymap: { layer: factory => { commands = factory().commands } },
    ui: { toast: { show: value => toasts.push(value) }, dialog: {
      select: async () => action.shift() ?? selections.shift(),
      prompt: async () => prompts.shift(),
      confirm: async () => approvals.shift(),
      alert: async value => { alerts.push(value) },
    } },
  }
  const execute = (config, argv, input, memory) => {
    calls.push({ config, argv, input, memory })
    return { cancel() {}, done: Promise.resolve({ path: "/reports/test.json",
      data: argv[0] === "chatgpt-models" ? { models: [{ id: "fixture", upstream: "fixture" }] } : { answer: "ok" } }) }
  }
  const dispose = registerPanel(context, execute)
  return { calls, alerts, toasts, commands, dispose, open: () => commands[0].run() }
}

test("native menu registration dispatches no commands until selected", async () => {
  const x = fixture(["doctor"])
  assert.equal(x.commands[0].slash.name, "cli-open")
  assert.equal(x.calls.length, 0)
  await x.open()
  assert.deepEqual(x.calls[0].argv, ["doctor", "--check"])
  assert.equal(x.alerts.length, 1)
  await x.dispose()
})

test("cancelled public lookup performs no network command", async () => {
  const x = fixture(["skills"], ["Python tests"], [], [false])
  await x.open()
  assert.equal(x.calls.length, 0)
})

test("account ask does not dispatch inference without approval", async () => {
  const x = fixture(["ask"], ["question", ""], ["fixture"], [false])
  await x.open()
  assert.deepEqual(x.calls.map(call => call.argv[0]), ["chatgpt-models"])
})

test("account question uses stdin, explicit file selection and both approvals", async () => {
  const x = fixture(["ask"], ["question", "a.py,b.py"], ["fixture"], [true])
  await x.open()
  const call = x.calls[1]
  assert.equal(call.input, "question")
  assert(!call.argv.includes("question"))
  assert(call.argv.includes("--include=a.py") && call.argv.includes("--include=b.py"))
  assert(call.argv.includes("--approve-chatgpt") && call.argv.includes("--accept-plan-output"))
})

test("local Code Mode keeps the supervisor as sole task owner", async () => {
  const x = fixture(["local"], ["a.py", "/skills/local/SKILL.md", "inspect"], ["batch", "normal"], [true])
  await x.open()
  const call = x.calls[0]
  assert.equal(call.argv[0], "run")
  for (const flag of ["--responses", "--code-mode", "--budget-profile=normal", "--local-profile=/local.json", "--skill=/skills/local/SKILL.md"]) {
    assert(call.argv.includes(flag), flag)
  }
  assert(!call.argv.some(arg => arg.startsWith("--remote-url")))
  assert.equal(call.input, "inspect")
})

test("development uses isolated fixed test and conditional approved correction; no publication", async () => {
  const x = fixture(["develop"], ["a.py", "test_a.py", "improve", "test_a"], ["fixture", "2"], [true])
  await x.open()
  const call = x.calls[1]
  assert.equal(call.argv[0], "chatgpt-develop")
  assert(call.argv.includes("--approve-test-feedback"))
  assert(call.argv.some(arg => arg.startsWith("--candidate-state=/reports/candidate-")))
  assert.deepEqual(call.argv.slice(-5), ["--", "python3", "-B", "-m", "unittest"].concat("test_a").slice(-5))
  assert.equal(call.input, "improve")
  assert(!call.argv.includes("improve"))
})

test("relative path traversal is rejected before local dispatch", async () => {
  const x = fixture(["local"], ["../outside"], [], [true])
  await x.open()
  assert.equal(x.calls.length, 0)
  assert.equal(x.toasts.at(-1).variant, "error")
})
