import assert from "node:assert/strict"
import { test } from "node:test"
import { registerPanel, formatRequestMeasurement, formatLocalPromptMeasurement, adviseModels, routingPreferences, routeRequirements, routeCatalog, nativeRouteAdvice, qualityIntent, validatorCommand, qualityEvidence, nativeQualityAdvice, patternCandidates, nativePatternCandidates, skillCatalogSummary } from "../implementacion/tui/panel.mjs"

function fixture(action, prompts = [], selections = [], approvals = [], recommendation = "ok", resultData = undefined, displayOptions = {}) {
  const calls = [], alerts = [], toasts = [], handoffs = []
  let commands
  const context = {
    options: { runtime: "/runtime", project: "/project", reports: "/reports",
      profile: "/profile", localProfile: "/local.json", home: "/home/user", memoryState: "/state", ...displayOptions },
    keymap: { layer: factory => { commands = factory().commands } },
    ...(displayOptions.storageFixture ? {storage:displayOptions.storageFixture} : {}),
    ...(displayOptions.dataFixture ? {data:displayOptions.dataFixture} : {}),
    ui: { ...(displayOptions.routeFixture ? {router:{current:()=>displayOptions.routeFixture}} : {}),
      toast: { show: value => toasts.push(value) }, dialog: {
      select: async () => action.shift() ?? selections.shift(),
      prompt: async () => prompts.shift(),
      confirm: async () => approvals.shift(),
      alert: async value => { alerts.push(value) },
    } },
  }
  const execute = (config, argv, input, memory) => {
    calls.push({ config, argv, input, memory })
    return { cancel() {}, done: Promise.resolve({ path: "/reports/test.json",
      data: argv[0] === "chatgpt-models" ? { models: [{ id: "fixture", upstream: "fixture" }] } :
        // Account guidance has its own synthetic JSON fixture. Local chat
        // guidance is already parsed by local_chat.py and arrives in resultData.
        argv[0] === "chatgpt-ask" && argv.includes("--guided") ? { answer: "recommendation", guidance: JSON.parse(recommendation) } :
        { answer: argv.includes("--informational") && calls.length === 1 ? recommendation : "ok", ...resultData } }) }
  }
  let direct, opened = 0, cleared = 0
  const dispose = registerPanel(context, execute, () => "Fixed neutral interview", displayOptions.directFixture ?
    api => { direct=api; return {open(){opened++},clear(){cleared++},dispose(){}} } : undefined,
    (_config,data)=>handoffs.push(data))
  return { calls, alerts, toasts, commands, dispose, direct, opened, cleared, handoffs, open: () => commands[0].run() }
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

test("guided account question uses one request when no additional scope is needed", async () => {
  const x = fixture(["guidedAccount"], ["question"], ["fixture"], [true], JSON.stringify({kind:"answer", text:"ok"}))
  await x.open()
  assert.equal(x.calls.length, 2)
  assert(x.calls[1].argv.includes("--guided"))
})

test("guided account request cannot disclose files without second approval", async () => {
  const x = fixture(["guidedAccount"], ["inspect", "a.py"], ["fixture"], [true, false],
    JSON.stringify({kind:"request", capability:"selected-files", reason:"Need source"}))
  await x.open()
  assert.equal(x.calls.length, 2)
  assert(x.calls[1].argv.includes("--guided"))
  assert(!x.calls[1].argv.some(a => a.startsWith("--include")))
})

test("guided account approved second request uses only operator-selected files", async () => {
  const x = fixture(["guidedAccount"], ["inspect", "a.py"], ["fixture"], [true, true],
    JSON.stringify({kind:"request", capability:"selected-files", reason:"Need source"}))
  await x.open()
  assert.equal(x.calls.length, 3)
  assert(x.calls[2].argv.includes("--include=a.py"))
  assert(!x.calls[2].argv.includes("--guided"))
  assert.equal(x.calls[2].input, "inspect")
})

test("guided account development recommendation never runs development automatically", async () => {
  const x = fixture(["guidedAccount"], ["improve"], ["fixture"], [true],
    JSON.stringify({kind:"request", capability:"reviewed-development", reason:"Need proposal"}))
  await x.open()
  assert.equal(x.calls.length, 2)
  assert(x.alerts[0].title.includes("not started"))
})

test("local read-only option narrows native search", async () => {
  const x = fixture(["local"], ["a.py", "inspect"], ["read-only", "small"], [true])
  await x.open()
  assert(x.calls[0].argv.includes("--search-tools=none"))
})

test("guided local task can recommend read without exposing search", async () => {
  const x = fixture(["guided"], ["inspect", "a.py"], ["small"], [true, true, true],
    JSON.stringify({mode:"read-only", reason:"known file"}))
  await x.open()
  assert.equal(x.calls.length, 2)
  assert(x.calls[1].argv.includes("--search-tools=none"))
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

test("guided planning requires approval even without tools", async () => {
  const x = fixture(["guided"], ["inspect"], [], [false])
  await x.open()
  assert.equal(x.calls.length, 0)
})

test("guided rejection starts no second task", async () => {
  const x = fixture(["guided"], ["inspect"], [], [true, false],
    JSON.stringify({ mode: "batch", reason: "read several files" }))
  await x.open()
  assert.equal(x.calls.length, 1)
  assert(x.calls[0].argv.includes("--informational"))
  assert(x.calls[0].argv.includes("--max-requests=1"))
})

test("guided model cannot add paths or commands", async () => {
  const x = fixture(["guided"], ["inspect"], [], [true],
    JSON.stringify({ mode: "batch", reason: "read", path: "/etc/passwd" }))
  await x.open()
  assert.equal(x.calls.length, 1)
  assert.equal(x.toasts.at(-1).variant, "error")
})

test("guided batch dispatch uses user-selected files only after final approval", async () => {
  const x = fixture(["guided"], ["inspect", "a.py", ""], ["small"], [true, true, true],
    JSON.stringify({ mode: "batch", reason: "read several files" }))
  await x.open()
  assert.equal(x.calls.length, 2)
  assert(x.calls[1].argv.includes("--responses"))
  assert(x.calls[1].argv.includes("--code-mode"))
  assert(x.calls[1].argv.includes("--include=a.py"))
  assert.equal(x.calls[1].input, "inspect")
})

test("guided final rejection starts no file task", async () => {
  const x = fixture(["guided"], ["inspect", "a.py", ""], ["small"], [true, true, false],
    JSON.stringify({ mode: "batch", reason: "read several files" }))
  await x.open()
  assert.equal(x.calls.length, 1)
})

test("guided informational answer makes a second tool-free request only after approval", async () => {
  const x = fixture(["guided"], ["what are you"], [], [true, true],
    JSON.stringify({ mode: "informational", reason: "identity only" }))
  await x.open()
  assert.equal(x.calls.length, 2)
  assert(x.calls.every(call => call.argv.includes("--informational")))
  assert.equal(x.calls[1].input, "what are you")
})

test("local development delegates a fixed test with selected files and no account route", async () => {
  const x = fixture(["localDevelop"], ["a.py", "fix", "test_a"], [], [true])
  await x.open()
  assert.equal(x.calls.length, 1)
  const call = x.calls[0]
  assert.equal(call.argv[0], "local-develop")
  assert(call.argv.includes("--attempts=1"))
  assert(!call.argv.includes("--approve-test-feedback"))
  assert(call.argv.includes("--approve-local"))
  assert(call.argv.includes("--test-module=test_a"))
  assert(call.argv.includes("--include=a.py"))
  assert.equal(call.input, "fix")
  assert(!call.argv.some(value => value.includes("oauth") || value === "--approve-chatgpt"))
})

test("native slash sends a supervised conversation turn and then revokes context", async () => {
  const x = fixture([], [], ["new", "text", "text"], [true, true, true])
  assert.equal(x.commands[2].slash.name, "cli-open-chat")
  assert.equal(x.commands[2].slash.arguments, true)
  await x.commands[2].run("first question")
  await x.commands[2].run("follow-up")
  assert.equal(x.calls.length, 2)
  assert(x.calls[0].argv.includes("--new-session"))
  assert(!x.calls[1].argv.includes("--new-session"))
  assert.equal(x.calls[0].argv.find(v => v.startsWith("--state=")), x.calls[1].argv.find(v => v.startsWith("--state=")))
  await x.commands[3].run()
  assert.equal(x.calls[2].argv[0], "local-chat-revoke")
})

test("model-recommended scope cannot dispatch file access without final approval", async () => {
  const x = fixture([], ["a.py"], ["new", "guided"], [true, true, false],
    JSON.stringify({mode:"chat", reason:"read source"}))
  await x.commands[2].run("inspect")
  assert.equal(x.calls.length, 1)
  assert(x.calls[0].argv.includes("--informational"))
})

test("guided conversation activates selected scope only for approved turn", async () => {
  const x = fixture([], ["a.py"], ["new", "guided", "text"], [true, true, true, true],
    JSON.stringify({mode:"chat", reason:"read source"}))
  await x.commands[2].run("inspect")
  await x.commands[2].run("next")
  assert.equal(x.calls.length, 3)
  assert(x.calls[1].argv.includes("--include=a.py"))
  assert(!x.calls[2].argv.some(v => v.startsWith("--include=")))
  assert.equal(x.calls[1].argv[0], "local-chat")
})

const measurementFixture = {
  scope: "accepted-policy-objects",
  last: {
    before: {measurement_scope:"serialized-policy-object",serialized_request_bytes:800},
    after: {measurement_scope:"serialized-policy-object",serialized_request_bytes:600,
      estimate_method:"heuristic-4-bytes-per-token",estimated_tokens:{total:150}},
    delta_bytes:-200,
  },
}
test("supervised native panel displays policy measurement separately from usage", async()=>{
  const x = fixture(["local"], ["a.py", "inspect"], ["read-only", "small"], [true], "ok", {
    usage:{input_tokens:42},
    native_capabilities:{request_measurement:measurementFixture},
  }, {showContextMetrics:true})
  await x.open()
  assert.equal(x.calls.length,1)
  assert.match(x.alerts[0].message,/800 B → 600 B/)
  assert.match(x.alerts[0].message,/~150 tokens/)
  assert.match(x.alerts[0].message,/not provider usage/)
  assert.match(x.alerts[0].message,/input_tokens/)
})
test("older and malformed reports do not fabricate usage or render private data",()=>{
  assert.equal(formatRequestMeasurement(undefined),"")
  const bad={...measurementFixture,last:{...measurementFixture.last,delta_bytes:"private-fixture"}}
  assert.equal(formatRequestMeasurement({request_measurement:bad}),"\nContext measurement: unavailable.")
  assert.equal(formatRequestMeasurement({request_measurement:{scope:"accepted-policy-objects",last:null}}),"\nContext measurement: unavailable.")
})

test("local prompt byte savings use the existing panel without a new dispatch", async()=>{
  const metric={scope:"local-chat-prompt",before_bytes:320,after_bytes:240,saved_bytes:80}
  const x=fixture(["local"],["a.py","inspect"],["read-only","small"],[true],"ok",{
    local_prompt_measurement:metric,
  }, {showContextMetrics:true})
  await x.open()
  assert.equal(x.calls.length,1)
  assert.match(x.alerts[0].message,/320 B → 240 B/)
  assert.match(x.alerts[0].message,/80 B saved; not provider tokens/)
})
test("local prompt display accepts old reports and rejects malformed metrics",()=>{
  assert.equal(formatLocalPromptMeasurement(undefined),"")
  assert.equal(formatLocalPromptMeasurement({scope:"local-chat-prompt",before_bytes:320,after_bytes:240,saved_bytes:999}),"\nLocal prompt measurement: unavailable.")
  assert.equal(formatLocalPromptMeasurement({scope:"local-chat-prompt",before_bytes:"private-fixture",after_bytes:240,saved_bytes:80}),"\nLocal prompt measurement: unavailable.")
})

test("context metrics are hidden by default even in structured previews", async()=>{
  const native_capabilities={request_measurement:measurementFixture}
  const metric={scope:"local-chat-prompt",before_bytes:320,after_bytes:240,saved_bytes:80}
  for (const answer of ["ok", undefined]) {
    const x=fixture(["local"],["a.py","inspect"],["read-only","small"],[true],"ok",{
      answer, native_capabilities, local_prompt_measurement:metric, usage:{input_tokens:42},
    })
    await x.open()
    assert.equal(x.calls.length,1)
    assert.doesNotMatch(x.alerts[0].message,/Context \(last|Local prompt encoding|request_measurement|local_prompt_measurement/)
    assert.match(x.alerts[0].message,/input_tokens/)
    assert.equal(native_capabilities.request_measurement,measurementFixture)
  }
})
test("display settings toggle metrics on and off without supervisor calls",async()=>{
  // fixture consumes action before selections for every dialog, not just
  // the control center. Supply all selections in chronological order.
  const choices=["settings","on","local","read-only","small","settings","off","local","read-only","small"]
  const x=fixture(choices,
    ["a.py","inspect","a.py","inspect"],[],
    [true,true],"ok",{native_capabilities:{request_measurement:measurementFixture},
      local_prompt_measurement:{scope:"local-chat-prompt",before_bytes:320,after_bytes:240,saved_bytes:80}})
  await x.open()
  assert.equal(x.calls.length,0)
  await x.open()
  assert.equal(x.calls.length,1)
  assert.match(x.alerts[0].message,/800 B → 600 B/)
  assert.match(x.alerts[0].message,/320 B → 240 B/)
  await x.open()
  assert.equal(x.calls.length,1)
  await x.open()
  assert.equal(x.calls.length,2)
  assert.doesNotMatch(x.alerts[1].message,/Context \(last|Local prompt encoding/)
  assert.deepEqual(choices,[])
  for (const call of x.calls) {
    assert.equal(call.argv[0],"run")
    assert(call.argv.includes("--search-tools=none"))
    assert(call.argv.includes("--budget-profile=small"))
    assert.equal(call.input,"inspect")
  }
  assert.deepEqual(x.toasts.filter(t=>t.message.startsWith("Context diagnostics ")).map(t=>t.message),[
    "Context diagnostics enabled for this TUI session.",
    "Context diagnostics hidden for this TUI session.",
  ])
})

test("optional tool catalog measurement is included in total and hidden by default", async()=>{
  const metric={...measurementFixture,last:{...measurementFixture.last,
    before:{...measurementFixture.last.before,component_bytes:{tools:300}},
    after:{...measurementFixture.last.after,component_bytes:{tools:120}}}}
  for(const showContextMetrics of [false,true]){
    const x=fixture(["local"],["a.py","inspect"],["read-only","small"],[true],"ok",{
      native_capabilities:{request_measurement:metric}
    },{showContextMetrics})
    await x.open()
    assert.equal(x.calls.length,1)
    if(showContextMetrics) assert.match(x.alerts[0].message,/Tool catalog: 300 B → 120 B \(included in total\)/)
    else assert.doesNotMatch(x.alerts[0].message,/Tool catalog:/)
  }
})

test("unoffered account model cannot dispatch an account request", async()=>{
  const x=fixture(["ask"],["question",""],["not-in-catalog"],[true])
  await x.open()
  assert.deepEqual(x.calls.map(call=>call.argv[0]),["chatgpt-models"])
  assert.equal(x.toasts.at(-1).variant,"error")
})
test("unoffered local budget cannot dispatch a task", async()=>{
  const x=fixture(["local"],["a.py","inspect"],["read-only","unexpected"],[true])
  await x.open()
  assert.equal(x.calls.length,0)
  assert.equal(x.toasts.at(-1).variant,"error")
})
test("unknown conversation selection cannot create or resume a state", async()=>{
  const x=fixture([],[],["unexpected"],[true])
  await x.commands[2].run("hello")
  assert.equal(x.calls.length,0)
  assert.equal(x.toasts.at(-1).variant,"error")
})
test("unknown panel action does not reach inherited properties or dispatch", async()=>{
  const x=fixture(["constructor"])
  await x.open()
  assert.equal(x.calls.length,0)
  assert.equal(x.toasts.at(-1).variant,"error")
})

test("native session and catalog diagnostics are optional and do not dispatch extra work", async()=>{
  const native_capabilities={
    session_observation:{source:"native-primary-session",billing_verified:false,
      tokens:{input:12,output:3,reasoning:1,cache_read:0,cache_write:0}},
    registry:{code_mode_catalog:{status:"observed",total:2,listed:1,namespaces:1}},
  }
  for(const showContextMetrics of [false,true]){
    const x=fixture(["local"],["a.py","inspect"],["read-only","small"],[true],"ok",{
      answer:undefined,native_capabilities
    },{showContextMetrics})
    await x.open()
    assert.equal(x.calls.length,1)
    if(showContextMetrics){
      assert.match(x.alerts[0].message,/Native primary-session counters/)
      assert.match(x.alerts[0].message,/Native Code Mode catalog: 1\/2/)
    }else{
      assert.doesNotMatch(x.alerts[0].message,/session_observation|code_mode_catalog|Native primary-session counters|Native Code Mode catalog/)
    }
    assert.equal(native_capabilities.session_observation.tokens.input,12)
  }
})

test("local interview is one approved informational request without tools", async()=>{
  const x=fixture(["interview"],[],["local"],[true])
  await x.open()
  assert.equal(x.calls.length,1)
  assert.equal(x.calls[0].argv[0],"run")
  assert(x.calls[0].argv.includes("--informational"))
  assert(x.calls[0].argv.includes("--max-requests=1"))
  assert.equal(x.calls[0].input,"Fixed neutral interview")
})
test("account interview requires separate approval and does not disclose files", async()=>{
  const denied=fixture(["interview"],[],["account","fixture"],[false])
  await denied.open()
  assert.deepEqual(denied.calls.map(call=>call.argv[0]),["chatgpt-models"])
  const x=fixture(["interview"],[],["account","fixture"],[true])
  await x.open()
  assert.deepEqual(x.calls.map(call=>call.argv[0]),["chatgpt-models","chatgpt-ask"])
  assert.equal(x.calls[1].input,"Fixed neutral interview")
  assert(!x.calls[1].argv.some(arg=>arg.startsWith("--include")||arg.startsWith("--source")))
})
test("capacity advice is bounded catalog metadata, no model activation",()=>{
  const row=(id,context,output,extra={})=>({id,native_catalog:{context_tokens:context,output_tokens:output,
    entitlement_verified:false,variants:["low","high"],...extra}})
  assert.deepEqual(adviseModels([row("wide",32000,4096),row("fit",8192,2048),
    row("too-small",4096,2048),row("unknown",null,2048),row("input-small",16000,2048,{input_tokens:2000})],4096,1024).map(x=>x.id),["fit","wide"])
  assert.deepEqual(adviseModels([row("x",8192,1024,{entitlement_verified:true})],4096,1024),[])
})
test("account history-free turn and revocation route to existing private state",async()=>{
  const x=fixture(["chat"],["/reports/chat","question"],["fixture","without-history"],[true])
  await x.open()
  assert.equal(x.calls[1].argv[0],"chatgpt-chat")
  assert(x.calls[1].argv.includes("--without-history"))
  assert(!x.calls[1].argv.includes("--approve-history"))
  const revoked=fixture(["chat"],["/reports/chat"],["fixture","revoke"],[true])
  await revoked.open()
  assert.equal(revoked.calls[1].argv[0],"chatgpt-chat-revoke")
  assert(revoked.calls[1].argv.includes("--confirm-revoke"))
})


const quickBinding = {localPort:8080,localModel:"fixture"}
const quickCommand = x => x.commands.find(command=>command.slash?.name==="cli-open-ask")
test("quick text turns reuse one initial consent and one request each",async()=>{
  const x=fixture([],[],[],[true],"ok",{guidance:{kind:"answer",text:"ok"}},quickBinding)
  await quickCommand(x).run("hello")
  await quickCommand(x).run("follow-up")
  assert.equal(x.calls.length,2)
  assert(x.calls.every(call=>call.argv.includes("--guided") && call.argv.includes("--expected-local-model=fixture")))
  assert(x.calls[0].argv.includes("--new-session"))
  assert(!x.calls[1].argv.includes("--new-session"))
  assert(x.calls.every(call=>!call.argv.some(arg=>arg.startsWith("--include"))))
  assert.equal(x.alerts.length,2)
  assert(!x.toasts.some(toast=>toast.variant==="error"))
})
test("quick scope request only runs approved selected files",async()=>{
  const result={guidance:{kind:"request",capability:"selected-files",reason:"Need source context"},reserved_turns:1,turn_limit:12}
  const rejected=fixture([],["a.py"],[],[true,false],"ok",result,quickBinding)
  await quickCommand(rejected).run("inspect")
  assert.equal(rejected.calls.length,1)
  const x=fixture([],["a.py"],[],[true,true],"ok",result,quickBinding)
  await quickCommand(x).run("inspect")
  assert.equal(x.calls.length,2)
  assert(x.calls[1].argv.includes("--include=a.py"))
  assert(x.calls[1].argv.includes("--search-tools=none"))
  assert(!x.calls[1].argv.includes("--guided"))
  assert(!x.calls[1].argv.includes("--new-session"))
  assert.equal(x.calls[0].input,x.calls[1].input)
  assert.equal(x.alerts.length,1)
  assert(!x.toasts.some(toast=>toast.variant==="error"))
})
test("quick unsupported scope and exhausted budget cannot dispatch tools",async()=>{
  for(const result of [
    {guidance:{kind:"request",capability:"shell",reason:"Need shell"},reserved_turns:1,turn_limit:12},
    {guidance:{kind:"request",capability:"selected-files",reason:"Need context"},reserved_turns:12,turn_limit:12},
    {guidance:{kind:"request",capability:"selected-files",reason:"Need context",approved:true},reserved_turns:1,turn_limit:12},
  ]){
    const x=fixture([],["a.py"],[],[true,true],"ok",result,quickBinding)
    await quickCommand(x).run("inspect")
    assert.equal(x.calls.length,1)
    if (result.guidance.approved) {
      assert.equal(x.toasts.at(-1).variant,"error")
    } else {
      assert.equal(x.alerts.length,1)
      assert(!x.toasts.some(toast=>toast.variant==="error"))
    }
  }
})
test("quick missing binding or declined initial consent performs no inference",async()=>{
  const missing=fixture([],[],[],[true])
  await quickCommand(missing).run("hello")
  assert.equal(missing.calls.length,0)
  const denied=fixture([],[],[],[false],"ok",undefined,quickBinding)
  await quickCommand(denied).run("hello")
  assert.equal(denied.calls.length,0)
})


const directBinding = {...quickBinding,directFixture:true}
test("native direct page opens and sends real selected-file tool turns without planner or repeated scope menu",async()=>{
  const x=fixture([],["README.md"],["read"],[true],"ok",undefined,directBinding)
  assert.equal(x.opened,1)
  assert.equal(x.calls.length,0)
  assert.equal((await x.direct.submit("Read README.md")).status,"ok")
  assert.equal((await x.direct.submit("Explain it again")).status,"ok")
  assert.equal(x.calls.length,2)
  for(const call of x.calls){
    assert.equal(call.argv[0],"local-chat")
    assert(call.argv.includes("--include=README.md"))
    assert(call.argv.includes("--expected-local-model=fixture"))
    assert(!call.argv.includes("--guided"))
    assert(!call.argv.includes("--search-tools=none"))
  }
  assert(x.calls[0].argv.includes("--new-session"))
  assert(!x.calls[1].argv.includes("--new-session"))
  assert.equal(x.alerts.length,0)
})
test("direct page permissions denied or unoffered scope cannot dispatch",async()=>{
  const denied=fixture([],["README.md"],["read"],[false],"ok",undefined,directBinding)
  assert.equal((await denied.direct.submit("Read")).status,"cancelled")
  assert.equal(denied.calls.length,0)
  const invalid=fixture([],[],["shell"],[true],"ok",undefined,directBinding)
  assert.equal((await invalid.direct.submit("Run")).status,"error")
  assert.equal(invalid.calls.length,0)
})
test("direct permissions can narrow to text without automatically requesting inference",async()=>{
  const x=fixture([],["a.py"],["read-only","text"],[true,true],"ok",undefined,directBinding)
  await x.direct.submit("read")
  assert(x.calls[0].argv.includes("--search-tools=none"))
  assert.equal((await x.direct.permissions()).status,"ok")
  assert.equal(x.calls.length,1)
  await x.direct.submit("hello")
  assert(!x.calls[1].argv.some(v=>v.startsWith("--include=")))
  assert(!x.calls[1].argv.includes("--new-session"))
})
test("direct Responses scope requires separately approved batch and fixed selected files",async()=>{
  const x=fixture([],["README.md",""],["responses"],[true,true],"ok",undefined,directBinding)
  assert.equal((await x.direct.submit("read")).status,"ok")
  assert.equal(x.calls.length,1)
  assert(x.calls[0].argv.includes("--responses"))
  assert(x.calls[0].argv.includes("--code-mode"))
  assert(x.calls[0].argv.includes("--include=README.md"))
})


test("direct native slash Code Mode requires explicit scoped approval", async () => {
  const x = fixture([], ["a.py", ""], ["normal"], [true])
  const cmd = x.commands.find(value => value.slash?.name === "cli-open-code-mode")
  await cmd.run("inspect selected file")
  assert.equal(x.calls.length, 1)
  assert(x.calls[0].argv.includes("--responses"))
  assert(x.calls[0].argv.includes("--code-mode"))
  assert(x.calls[0].argv.includes("--include=a.py"))
  assert.equal(x.calls[0].input, "inspect selected file")
  const no = fixture([], ["a.py", ""], ["normal"], [false])
  await no.commands.find(value => value.slash?.name === "cli-open-code-mode").run("inspect")
  assert.equal(no.calls.length, 0)
})

test("direct native slash selected skill requires a local skill", async () => {
  const x = fixture([], ["a.py", "/skills/local/SKILL.md"], ["normal"], [true])
  await x.commands.find(value => value.slash?.name === "cli-open-skill").run("inspect")
  assert.equal(x.calls.length, 1)
  assert(x.calls[0].argv.includes("--responses"))
  assert(x.calls[0].argv.includes("--skill=/skills/local/SKILL.md"))
  assert(!x.calls[0].argv.includes("--code-mode"))
})

test("direct native slash auto delegation admits only two approved distinct instructions", async () => {
  const x = fixture([], ["a.py", "inspect API", "inspect schema"], ["normal"], [true])
  await x.commands.find(value => value.slash?.name === "cli-open-delegate-auto").run("compare")
  assert.equal(x.calls.length, 1)
  assert(x.calls[0].argv.includes("--delegation=auto"))
  assert(x.calls[0].argv.includes("--delegate=inspect API"))
  assert(x.calls[0].argv.includes("--delegate=inspect schema"))
  const no = fixture([], ["a.py", "same", "same"], ["normal"], [true])
  await no.commands.find(value => value.slash?.name === "cli-open-delegate-auto").run("compare")
  assert.equal(no.calls.length, 0)
})


test("local provider probe is explicit and never selects account or files", async () => {
  const x=fixture([],[],[],[true,true])
  await x.commands.find(value=>value.slash?.name==="cli-open-provider-probe").run()
  assert.deepEqual(x.calls.map(call=>call.argv),[["provider-probe","--local-profile=/local.json","--approve-local","--llama-thinking"]])
  const no=fixture([],[],[],[false,false])
  await no.commands.find(value=>value.slash?.name==="cli-open-provider-probe").run()
  assert.equal(no.calls.length,0)
})

test("native account probe authorizes only a synthetic read", async () => {
  const x=fixture([],[],["fixture"],[true])
  await x.commands.find(value=>value.slash?.name==="cli-open-chatgpt-probe").run()
  assert.equal(x.calls.length,2)
  assert.equal(x.calls[0].argv[0],"chatgpt-models")
  const argv=x.calls[1].argv
  assert.equal(argv[0],"chatgpt-read-probe")
  for(const flag of ["--approve-chatgpt","--accept-plan-output","--approve-native-probe","--model=fixture"]) assert(argv.includes(flag))
  assert(!argv.some(flag=>flag.startsWith("--include")||flag.startsWith("--source")))
  const no=fixture([],[],["fixture"],[false])
  await no.commands.find(value=>value.slash?.name==="cli-open-chatgpt-probe").run()
  assert.equal(no.calls.length,1)
})

test("account menu opens OAuth only after operator approval, without inference",async()=>{
  const x=fixture([],[],[],[true],"ok",undefined,{accountLauncher:true,localProfile:null})
  await x.commands.find(c=>c.id==="cli-open.account-connect").run()
  assert.deepEqual(x.handoffs,[{action:"login"}]);assert.equal(x.calls.length,0)
})
test("account model menu selects explicit scope and starts one native session",async()=>{
  const x=fixture([],["sample.txt","/skills/inventory/SKILL.md"],["fixture"],[true,false,true],"ok",undefined,{accountLauncher:true,localProfile:null})
  await x.commands.find(c=>c.id==="cli-open.account-models").run()
  assert.equal(x.calls.length,1);assert.equal(x.calls[0].argv[0],"chatgpt-models")
  assert.deepEqual(x.handoffs,[{action:"start",model:"fixture",files:["sample.txt"],skills:["/skills/inventory/SKILL.md"],memory:true,delegate:false,approved:true}])
})

test("ordinary native UI adds only one extension setting and does not shadow providers or models",async()=>{
  const x=fixture([],[],[],[],"ok",undefined,{nativeExtension:true,localProfile:null})
  assert.deepEqual(x.commands.map(c=>c.slash.name),["cli-open-settings"])
  assert.equal(x.calls.length,0);assert.equal(x.toasts.length,0);assert.equal(x.handoffs.length,0)
})
test("native extension toggles are separate from model selection and need one launch approval",async()=>{
  const x=fixture(["memory","delegate","start"],[],["fixture"],[true],"ok",undefined,{nativeExtension:true,localProfile:null})
  await x.commands[0].run()
  assert.equal(x.calls.length,1)
  assert.equal(x.calls[0].argv[0],"chatgpt-models")
  assert.deepEqual(x.handoffs,[{action:"start",model:"fixture",files:[],skills:[],memory:true,delegate:true,approved:true}])
})
test("explicit supervised menu never shadows native connect or models",()=>{
 const x=fixture([],[],[],[],"ok",undefined,{accountLauncher:true,localProfile:null})
 assert(!x.commands.some(c=>["connect","models"].includes(c.slash?.name)))
})

test("native session observation uses current native cache without copying history", async()=>{
  const {nativeSessionObservation}=await import("../implementacion/tui/panel.mjs")
  const context={ui:{router:{current:()=>({type:"session",sessionID:"ses_fixture"})}},data:{session:{
    get:id=>({id}),status:()=>"idle",
    message:{list:()=>[{content:"private fixture"}]},pending:{list:()=>[]},
  }}}
  const observed=nativeSessionObservation(context)
  assert.equal(observed.status,"observed")
  assert.equal(observed.cachedMessages,1)
  assert.equal(observed.cachedPending,0)
  assert.equal(observed.historyComplete,false)
  assert(!JSON.stringify(observed).includes("private fixture"))
  assert(!JSON.stringify(observed).includes("ses_fixture"))
  context.data.session.get=()=>undefined
  assert.equal(nativeSessionObservation(context).status,"unavailable")
  context.ui.router.current=()=>({type:"home"})
  assert.equal(nativeSessionObservation(context).status,"no-active-session")
})


test("native memory location rejects other projects and workspaces", async()=>{
  const {nativeMemoryProject}=await import("../implementacion/tui/panel.mjs")
  let owner={id:"ses_fixture",location:{directory:"/project"}}
  const context={options:{project:"/project"},ui:{router:{current:()=>({type:"session",sessionID:"ses_fixture"})}},
    data:{session:{get:()=>owner}}}
  assert.equal(nativeMemoryProject(context),"/project")
  owner.location={directory:"/other"}
  assert.equal(nativeMemoryProject(context),undefined)
  owner.location={directory:"/project",workspaceID:"work_fixture"}
  assert.equal(nativeMemoryProject(context),undefined)
  owner=undefined
  assert.equal(nativeMemoryProject(context),undefined)
})

test("N17 persists safe preferences using the existing native store and applies only after confirmation", async () => {
  let saved
  const storageFixture={store(key,options){
    assert.equal(key,"preferences-v1")
    saved ??= {...options.initial}
    return [saved,async mutation=>mutation(saved)]
  }}
  const opts={nativeExtension:true,localProfile:null,nativePolicy:{economy:false,tokenMetrics:false,sourceDiscovery:false},
    accountLimits:{requests:6,seconds:240,output:4096},storageFixture,routeFixture:{type:"home"}}
  const first=fixture(["economy","tokenMetrics","sourceDiscovery","accountRequests","accountSeconds","accountOutput","back"],
    ["3","90","2048"],[],[],"ok",undefined,opts)
  await first.open()
  assert.equal(first.calls.length,0)
  assert.equal(first.handoffs.length,0)
  assert.deepEqual([saved.economy,saved.tokenMetrics,saved.sourceDiscovery],[true,true,true])
  assert.deepEqual([saved.accountRequests,saved.accountSeconds,saved.accountOutput],[3,90,2048])
  await first.dispose()
  const denied=fixture(["apply-native"],[],[],[false],"ok",undefined,opts)
  await denied.open()
  assert.equal(denied.handoffs.length,0)
  assert.equal(denied.calls.length,0)
  const second=fixture(["policy-status","apply-native"],[],[],[true],"ok",undefined,opts)
  await second.open()
  assert.equal(second.calls.length,0)
  assert.match(second.alerts[0].message,/pinned original/)
  assert.deepEqual(second.handoffs,[{action:"native-policy",economy:true,tokenMetrics:true,sourceDiscovery:true,approved:true}])
  const active={...opts,nativePolicy:{economy:true,tokenMetrics:true,sourceDiscovery:true}}
  const disabled=fixture(["economy","tokenMetrics","sourceDiscovery","apply-native"],[],[],[true],"ok",undefined,active)
  await disabled.open()
  assert.deepEqual(disabled.handoffs,[{action:"native-policy",economy:false,tokenMetrics:false,sourceDiscovery:false,approved:true}])
  assert.equal(disabled.calls.length,0)
})

test("N17 account settings narrow real handoff limits and never grant disclosure without launch approval", async () => {
  const opts={nativeExtension:true,localProfile:null,nativePolicy:{economy:false,tokenMetrics:false,sourceDiscovery:false},
    accountLimits:{requests:4,seconds:200,output:4096}}
  const chosen=fixture(["accountRequests","accountSeconds","accountOutput","memory","start"],["2","100","1024"],["fixture"],[true],"ok",undefined,opts)
  await chosen.open()
  assert.equal(chosen.calls.length,1)
  assert.deepEqual(chosen.handoffs,[{action:"start",model:"fixture",files:[],skills:[],memory:true,delegate:false,
    approved:true,limits:{requests:2,seconds:100,output:1024}}])
  const no=fixture(["memory","start"],[],["fixture"],[false],"ok",undefined,opts)
  await no.open()
  assert.equal(no.handoffs.length,0)
  const tooHigh=fixture(["accountRequests"],["5"],[],[],"ok",undefined,opts)
  await tooHigh.open()
  assert.equal(tooHigh.handoffs.length,0)
  assert.equal(tooHigh.calls.length,0)
  assert(tooHigh.toasts.some(t=>t.variant==="error"))
})

test("N17 refuses runtime restart when native work is running and previews policy without applying it",async()=>{
  const opts={nativeExtension:true,localProfile:null,nativePolicy:{economy:false,tokenMetrics:false,sourceDiscovery:false},
    routeFixture:{type:"session",sessionID:"ses_fixture"},dataFixture:{session:{
      get:id=>({id}),status:()=>"running",pending:{list:()=>[]}}}}
  const x=fixture(["economy","apply-native"],[],[],[true],"ok",undefined,opts)
  await x.open()
  assert.equal(x.handoffs.length,0)
  assert.equal(x.calls.length,0)
  assert(x.toasts.some(t=>t.variant==="error"))
  const y=fixture(["reasoning-config","low","back"],["provider","model"],[],[],"ok",undefined,opts)
  await y.open()
  assert.equal(y.calls.length,1)
  assert.deepEqual(y.calls[0].argv,["native-reasoning-config","--provider=provider","--model=model","--max-effort=low"])
  assert.equal(y.handoffs.length,0)
})


test("N06 native settings save a model-scoped selection and apply through the existing handoff",async()=>{
  let saved
  const storageFixture={store:(_key,options)=>{
    saved??={...options.initial}
    return [saved,async mutation=>mutation(saved)]
  }}
  const opts={nativeExtension:true,localProfile:null,nativePolicy:{economy:false,tokenMetrics:false,sourceDiscovery:false},
    storageFixture,routeFixture:{type:"home"}}
  const configured=fixture(["reasoning","configure","medium","back"],["fixture","example/model"],[],[],"ok",undefined,opts)
  await configured.open()
  assert.deepEqual(saved.reasoning,{providerID:"fixture",modelID:"example/model",maxEffort:"medium"})
  assert.equal(configured.calls.length,0)
  assert.equal(configured.handoffs.length,0)
  const applied=fixture(["apply-native"],[],[],[true],"ok",undefined,opts)
  await applied.open()
  assert.deepEqual(applied.handoffs,[{action:"native-policy",economy:false,tokenMetrics:false,sourceDiscovery:false,
    reasoning:{providerID:"fixture",modelID:"example/model",maxEffort:"medium"},approved:true}])
  const off=fixture(["reasoning","off","apply-native"],[],[],[true],"ok",undefined,opts)
  await off.open()
  assert.equal(saved.reasoning,null)
  assert.deepEqual(off.handoffs,[{action:"native-policy",economy:false,tokenMetrics:false,sourceDiscovery:false,approved:true}])
})


test("block 20 reserves /update only on managed source and checks read-only at startup",async()=>{
  const report={repository:"njua4551-commits/CLI_OPEN",current:"a".repeat(40),target:"b".repeat(40),
    status:"available",ci:"success",clean:true,install:false,run:42}
  const opts={nativeExtension:true,localProfile:null,nativePolicy:{economy:true},updateChannel:"managed",
    routeFixture:{type:"home"}}
  const x=fixture([],[],[],[false],"ok",report,opts)
  const update=x.commands.find(c=>c.id==="cli-open.update")
  assert.equal(update.slash.name,"update")
  await update.run()
  assert(x.calls.length>=1)
  assert(x.calls.every(call=>call.argv.join(" ")==="update-check"))
  assert.equal(x.handoffs.length,0)
  await x.dispose()
  const y=fixture([],[],[],[],"ok",{...report,status:"ci-pending",ci:"pending"},{...opts,updateChannel:"pinned"})
  assert.equal(y.commands.find(c=>c.id==="cli-open.update").slash.name,"cli-open-update")
  await y.commands.find(c=>c.id==="cli-open.update").run()
  assert(y.calls.every(call=>call.argv.join(" ")==="update-check"))
  assert(!y.toasts.some(t=>t.message.includes("passed exact CI")))
  await y.dispose()
})

test("block 19 ordinary Pair Device policy is read-only and never launches a listener",async()=>{
  const opts={nativeExtension:true,localProfile:null,nativePolicy:{economy:true,tokenMetrics:false,sourceDiscovery:true},
    routeFixture:{type:"home"}}
  const x=fixture(["pair-supervision","back"],[],[],[],"ok",undefined,opts)
  await x.open()
  assert.equal(x.calls.length,0)
  assert.equal(x.handoffs.length,0)
  assert.match(x.alerts[0].message,/not enabled in this session/)
  assert.match(x.alerts[0].message,/trusted TLS/)
})

test("block 18 coordination status is read-only and cannot authorize an ordinary family",async()=>{
  const opts={nativeExtension:true,localProfile:null,nativePolicy:{economy:true,tokenMetrics:false,sourceDiscovery:true},
    routeFixture:{type:"home"}}
  const x=fixture(["parallel-research","status","back"],[],[],[],"ok",undefined,opts)
  await x.open()
  assert.equal(x.calls.length,0)
  assert.equal(x.handoffs.length,0)
  assert.match(x.alerts[0].message,/selected at launch/)
  assert.match(x.alerts[0].message,/blocked outside an approved N09 family/)
  const y=fixture(["parallel-research","guarded"],[],[],[],"ok",undefined,opts)
  await y.open()
  assert.equal(y.handoffs.length,0)
  assert.equal(y.calls.length,0)
})

test("N17 remembers only explicitly applied launch settings and disables restore without a restart",async()=>{
  let saved
  const storageFixture={store:(_key,options)=>{
    saved??={...options.initial}
    return [saved,async mutation=>mutation(saved)]
  }}
  const opts={nativeExtension:true,localProfile:null,nativePolicy:{economy:false,tokenMetrics:false,sourceDiscovery:false},
    storageFixture,routeFixture:{type:"home"}}
  const staged=fixture(["restore","preset","efficient","back"],[],[],[true],"ok",undefined,opts)
  await staged.open()
  assert.equal(saved.restoreOnLaunch,true)
  assert.equal(saved.approvedPolicy,undefined)
  assert.equal(staged.handoffs.length,0)
  const applied=fixture(["apply-native"],[],[],[true],"ok",undefined,opts)
  await applied.open()
  assert.deepEqual(saved.approvedPolicy,{economy:true,tokenMetrics:false,sourceDiscovery:true})
  assert.deepEqual(applied.handoffs,[{action:"native-policy",...saved.approvedPolicy,approved:true}])
  const edited=fixture(["economy","back"],[],[],[],"ok",undefined,opts)
  await edited.open()
  assert.equal(saved.economy,false)
  assert.equal(saved.approvedPolicy.economy,true)
  const disabled=fixture(["restore","back"],[],[],[],"ok",undefined,opts)
  await disabled.open()
  assert.equal(saved.restoreOnLaunch,false)
  assert.equal(saved.approvedPolicy,undefined)
  assert.equal(disabled.handoffs.length,0)
})

test("N17 guarded profile handoff requires local root and explicit approval",async()=>{
  const opts={nativeExtension:true,localProfile:null,nativePolicy:{economy:true,tokenMetrics:false,sourceDiscovery:false},
    routeFixture:{type:"session",sessionID:"ses_fixture"},dataFixture:{session:{
      get:id=>({id,location:{directory:"/project"}}),status:()=>"idle",pending:{list:()=>[]}}}}
  const denied=fixture(["guarded-native","review"],["/private/profile.json","/private/review.json"],[],[false],"ok",undefined,opts)
  await denied.open()
  assert.equal(denied.handoffs.length,0)
  const allowed=fixture(["guarded-native","review"],["/private/profile.json","/private/review.json"],[],[true],"ok",undefined,opts)
  await allowed.open()
  assert.deepEqual(allowed.handoffs,[{action:"guarded-native",session:"ses_fixture",budgetProfile:"/private/profile.json",
    reviewPlan:"/private/review.json",approved:true}])
  assert.equal(allowed.calls.length,0)
  const home=fixture(["guarded-native"],[],[],[],"ok",undefined,{...opts,routeFixture:{type:"home"}})
  await home.open()
  assert.equal(home.handoffs.length,0)
})

test("stage 2 block 12 native catalog advice respects capability, cost, provider and manual selection",()=>{
  const ref={providerID:"p",id:"current"}
  const cost=(input,output)=>[{input,output,cache:{read:input,write:input}}]
  const model=(id,over={})=>({providerID:"p",id,enabled:true,status:"active",capabilities:{tools:true,input:["text","image"],output:["text"]},limit:{context:32000,output:8192},cost:cost(1,2),variants:[],...over})
  const req=routeRequirements({type:"user",text:"Audita el repositorio",files:[{mime:"image/png"}]})
  const rows=[model("current"),model("free",{cost:cost(0,0)}),model("unknown",{cost:[]}),model("no-tools",{capabilities:{tools:false,input:["text","image"],output:["text"]}}),model("no-image",{capabilities:{tools:true,input:["text"],output:["text"]}}),model("remote",{providerID:"other",cost:cost(0,0)}),model("reasoner",{variants:[{id:"high"}],cost:cost(1,1)})]
  assert.equal(req.tools,true)
  assert.equal(req.complex,true)
  assert.deepEqual(req.media,["text","image"])
  assert.deepEqual(routeCatalog(rows,ref,req,routingPreferences({mode:"economy",maxStepUsd:0})).map(x=>x.id),["free"])
  assert.equal(routeCatalog(rows,ref,req,routingPreferences({mode:"advanced",maxStepUsd:0.02}))[0].id,"reasoner")
  assert.equal(routeCatalog(rows,ref,req,routingPreferences({mode:"economy",maxStepUsd:0,providerID:"other"}))[0].id,"remote")
  assert.equal(routeRequirements({type:"user",text:"Read",files:[{mime:"application/zip"}]}),undefined)
  assert.equal(routeRequirements({type:"user",text:"Hello"}).tools,false)
  assert.equal(routeRequirements({type:"user",text:"x"},[{tokens:{input:10000,output:3000,reasoning:1000,cache:{read:1000,write:1000}}}]).input,13800)
  assert.equal(routingPreferences({maxStepUsd:-1},true).maxStepUsd,0.02)
})

test("stage 2 block 12 ordinary terminal event produces advice only and disposes listener",async()=>{
  const ref={providerID:"p",id:"current"}
  const session={id:"ses_fixture",model:ref,location:{directory:"/project"}}
  let listener,removed=false
  const dataFixture={
    listen:cb=>{listener=cb;return ()=>{removed=true}},
    session:{get:()=>session,message:{list:()=>[{type:"user",id:"u",text:"Hello"},{type:"assistant",model:ref,time:{created:100,firstToken:150}}]}},
    location:{model:{list:()=>[{id:"free",providerID:"p",enabled:true,status:"active",capabilities:{tools:true,input:["text"],output:["text"]},limit:{context:32000,output:8192},cost:[{input:0,output:0,cache:{read:0,write:0}}],variants:[]}]}},
  }
  const x=fixture([],[],[],[],"ok",undefined,{nativeExtension:true,nativePolicy:{economy:true},routeFixture:{type:"session",sessionID:session.id},dataFixture})
  const event={id:"evt_1",type:"session.execution.succeeded",data:{sessionID:session.id}}
  listener({details:event});listener({details:event})
  assert.equal(x.toasts.length,1)
  assert.match(x.toasts[0].message,/Next-turn model suggestion: p\/free/)
  assert.match(x.toasts[0].message,/No switch made/)
  listener({details:{id:"evt_2",type:"session.execution.failed",data:{sessionID:session.id,error:{status:429}}}})
  assert.match(x.toasts[1].message,/respect the native wait and quota/)
  session.model={...ref,variant:"high"}
  listener({details:{...event,id:"evt_3"}})
  assert.equal(x.toasts.length,2)
  assert.equal(x.calls.length,0)
  assert.equal(x.handoffs.length,0)
  await x.dispose()
  assert.equal(removed,true)
})

test("stage 2 block 13 quality evidence distinguishes native exits, ordering and unknown work",()=>{
  const user={type:"user",text:"Implementa y prueba"}
  const part=(name,input,metadata={},status="completed")=>({type:"tool",name,state:{status,input,metadata}})
  const assistant=(...content)=>({type:"assistant",content})
  const write=part("write",{path:"src/a.ts"})
  const ok=part("shell",{command:"npm test"},{status:"completed",exit:0})
  const bad=part("shell",{command:"npm test"},{status:"completed",exit:1})
  const running=part("shell",{command:"npm test"},{status:"running"})
  assert.equal(qualityEvidence([user,assistant(write,ok)]).validationAfterChange,1)
  assert.ok(qualityEvidence([user,assistant(ok,write)]).findings.includes("no-successful-validator-observed-after-last-change"))
  assert.equal(qualityEvidence([user,assistant(write,bad)]).failed,1)
  assert.equal(qualityEvidence([user,assistant(write,running)]).unknown,1)
  assert.equal(qualityEvidence([user,assistant(part("todowrite",{todos:[{status:"completed"},{status:"pending"}]}))]).openPlan,1)
  assert.equal(qualityEvidence([user,assistant(write,part("shell",{command:"echo tests passed"},{exit:0}))]).checked,0)
  assert.equal(validatorCommand("npm test && echo ok"),false)
  assert.equal(validatorCommand("npm test $(echo ok)"),false)
  assert.equal(validatorCommand("python3 -m unittest discover"),true)
  assert.equal(qualityEvidence([{type:"user",text:"Hola"},assistant()]),undefined)
  assert.equal(qualityEvidence([user,{type:"compaction"},assistant(ok)]),undefined)
  assert.equal(qualityEvidence([user,{...assistant(ok),snapshot:{files:["a.ts"]}}]).validationAfterChange,0)
  assert.equal(qualityEvidence([user,assistant(write,ok)]).semanticAcceptanceVerified,false)
})

test("stage 2 block 13 ordinary terminal notice never starts validation or correction",async()=>{
  const ref={providerID:"p",id:"current"}
  const session={id:"ses_fixture",model:ref,location:{directory:"/project"}}
  let listener
  const dataFixture={
    listen:cb=>{listener=cb;return ()=>{}},
    session:{get:()=>session,message:{list:()=>[{type:"user",id:"u",text:"Implementa"}, {type:"assistant",model:ref,content:[{type:"tool",name:"write",state:{status:"completed",input:{path:"a.ts"}}}]}]}},
    location:{model:{list:()=>[]}},
  }
  const x=fixture([],[],[],[],"ok",undefined,{nativeExtension:true,nativePolicy:{economy:true},routeFixture:{type:"session",sessionID:session.id},dataFixture})
  listener({details:{id:"evt_q1",type:"session.execution.succeeded",data:{sessionID:session.id}}})
  assert.equal(x.toasts.length,1)
  assert.match(x.toasts[0].message,/no-successful-validator-observed-after-last-change/)
  assert.equal(x.calls.length,0)
  assert.equal(x.handoffs.length,0)
  session.parentID="ses_parent"
  listener({details:{id:"evt_q2",type:"session.execution.succeeded",data:{sessionID:session.id}}})
  assert.equal(x.toasts.length,1)
  await x.dispose()
})

test("stage 2 block 14 pattern suggestions are canonical and never persist automatically",()=>{
  const shell=(command,exit=0,extra={})=>({type:"tool",name:"shell",state:{status:"completed",input:{command},metadata:{exit,...extra}}})
  const error=type=>({type:"tool",name:"read",state:{status:"error",error:{type}}})
  const history=(...content)=>[{type:"assistant",content}]
  assert.equal(patternCandidates(history(shell("npm test"))).length,1)
  assert.equal(patternCandidates(history(shell("npm test",1))).length,0)
  assert.equal(patternCandidates(history(shell("npm test",0,{truncated:true}))).length,0)
  assert.equal(patternCandidates(history(shell("npm test --token abc"))).length,0)
  assert.equal(patternCandidates(history(shell("npm test"),shell("npm test",1))).length,0)
  assert.equal(patternCandidates(history(error("aborted"),error("aborted")))[0].kind,"recurring-error")
  assert.equal(patternCandidates(history(error("aborted"))).length,0)
  assert.equal(patternCandidates(history(error("unknown raw error"),error("unknown raw error"))).length,0)
  assert.equal(patternCandidates([...history(shell("npm test")),{type:"location-switched"}]).length,0)
  assert.equal(patternCandidates([...history(shell("npm test")),{type:"compaction"}]).length,0)
})

test("stage 2 block 14 offers local pattern review once after a native turn", async () => {
  const session = {id:"ses_fixture", location:{directory:"/project"}}
  const history = [{type:"assistant", content:[
    {type:"tool", name:"shell", state:{status:"completed", input:{command:"npm test"}, metadata:{exit:0}}}
  ]}]
  let listener
  const dataFixture = {
    listen: callback => { listener = callback; return () => {} },
    session: {get: () => session, message:{list: () => history}},
  }
  const x = fixture([], [], [], [], "ok", undefined, {
    nativeExtension:true, nativePolicy:{economy:true}, dataFixture,
    routeFixture:{type:"session", sessionID:session.id},
  })
  const emit = (id, sessionID) => listener({details:{
    id, type:"session.execution.succeeded", data:{sessionID},
  }})
  emit("other", "ses_other")
  session.parentID = "ses_parent"
  emit("child", session.id)
  assert.equal(x.toasts.length, 0)
  delete session.parentID
  emit("first", session.id)
  emit("second", session.id)
  assert.equal(x.toasts.length, 1)
  assert.match(x.toasts[0].message, /pattern is ready for review/)
  assert.equal(x.calls.length, 0)
  assert.equal(x.handoffs.length, 0)
  await x.dispose()
})

test("stage 2 block 15 native skill metadata suggestions never copy content or imply permission",()=>{
  const rows=[{id:"test",name:"Python testing",description:"Validation pytest",content:"PRIVATE"},
    {id:"docs",name:"Documentation",description:"README",autoinvoke:false}]
  assert.equal(skillCatalogSummary(rows,"pytest")[0].id,"test")
  assert.equal(skillCatalogSummary(rows,"README")[0].manualOnly,true)
  assert.equal(JSON.stringify(skillCatalogSummary(rows)).includes("PRIVATE"),false)
  assert.equal(skillCatalogSummary(rows,"unrelated").length,0)
  assert.equal(skillCatalogSummary(undefined,"pytest"),undefined)
})

test("N04 whole-message read intent rejects note writes and unrelated input", async()=>{
  const {projectMemoryReadIntent}=await import("../implementacion/tui/panel.mjs")
  for(const text of ["usa la memoria de este proyecto","Recupera mi nota de proyecto.","Por favor, consulta la memoria del proyecto","use project memory","quiero consultar la memoria del proyecto","recupera mi nota del proyecto","consulta la memoria del proyecto: ¿cómo compilo el proyecto?","quiero consultar la memoria del proyecto para saber qué pruebas usamos"])
    assert.equal(projectMemoryReadIntent(text),true,text)
  for(const text of ["guarda mi nota de proyecto","no uses la memoria de este proyecto","explica la memoria de este proyecto","'usa la memoria de este proyecto'","file content:\nusa la memoria de este proyecto","lee README.md","usa la memoria de este proyecto y guarda una nota"])
    assert.equal(projectMemoryReadIntent(text),false,text)
})

function memoryRequestFixture({approval=true,change,available=true}={}){
  const calls=[],dialogs=[],notices=[]
  let listener,selected={providerID:"fixture",modelID:"fixture-model"}
  let sessionID="ses_fixture",directory="/project"
  const context={
    options:{runtime:"/runtime",project:"/project",reports:"/reports",nativeExtension:true,memoryConsentDir:"/consent"},
    keymap:{layer(){}},
    client:{model:{memoryTarget:async()=>({location:{directory},data:change==="unverified"?null:change==="target"&&dialogs.includes("confirm")?"https://other.test/v1/chat/completions":"https://provider.test/v1/chat/completions"})}},
    data:{session:{get:id=>({id,location:{directory}}),root:id=>id,status:()=>"idle",pending:{list:()=>[]}}},
    ui:{
      router:{current:()=>({type:"session",sessionID})},model:{current:()=>selected},
      onProjectMemoryRequest(fn){listener=fn;return ()=>{listener=undefined}},
      toast:{show:n=>notices.push(n)},
      dialog:{
        prompt:async()=>{dialogs.push("target");return "https://provider.test/v1/chat/completions"},
        select:async()=>{dialogs.push("paths");return "notes"},
        confirm:async({message})=>{
          dialogs.push("confirm")
          assert.match(message,/fixture \/ fixture-model at https:\/\/provider\.test/)
          assert.equal(calls.length,0)
          if(change==="session")sessionID="ses_other"
          if(change==="model")selected={providerID:"fixture",modelID:"other"}
          if(change==="project")directory="/other"
          return approval
        },
        alert:async()=>dialogs.push("alert"),
      },
    },
  }
  if(!available)delete context.options.memoryConsentDir
  const dispose=registerPanel(context,(_config,argv,input,memory)=>{
    calls.push({argv,input:JSON.parse(input),memory})
    return {cancel(){},done:Promise.resolve({data:{active:true,expires:2000000000,dispatched:false}})}
  })
  return {calls,dialogs,notices,dispose,request:text=>listener?.(text)}
}

test("N04 explicit Spanish read opens existing grant confirmation without Settings",async()=>{
  const x=memoryRequestFixture()
  assert.equal(x.request("lee README.md"),undefined)
  assert.deepEqual(x.dialogs,[])
  assert.equal(await x.request("recupera mi nota del proyecto: ¿cómo compilo?"),"submit")
  assert.deepEqual(x.dialogs,["paths","confirm"])
  assert.deepEqual(x.calls,[{argv:["native-consent-grant","--project=/project","--consent-dir=/consent"],
    input:{session:"ses_fixture",provider:"fixture",model:"fixture-model",target:"https://provider.test/v1/chat/completions",paths:false},memory:true}])
  await x.dispose()
  assert.equal(x.request("usa la memoria de este proyecto"),undefined)
})

test("N04 cancellation or changed scope never invokes grant or lookup",async()=>{
  for(const options of [{approval:false},{change:"session"},{change:"model"},{change:"project"},{change:"target"}]){
    const x=memoryRequestFixture(options)
    assert.equal(await x.request("usa la memoria de este proyecto"),"keep")
    assert.deepEqual(x.calls,[],JSON.stringify(options))
    assert.deepEqual(x.dialogs,["paths","confirm"])
    await x.dispose()
  }
  const unresolved=memoryRequestFixture({change:"unverified"})
  assert.equal(await unresolved.request("usa la memoria de este proyecto"),"keep")
  assert.deepEqual(unresolved.calls,[])
  assert.deepEqual(unresolved.dialogs,[])
  await unresolved.dispose()
  const unavailable=memoryRequestFixture({available:false})
  assert.equal(unavailable.request("usa la memoria de este proyecto"),undefined)
  assert.deepEqual(unavailable.calls,[])
  await unavailable.dispose()
})

test("N07 explicit delegation opens approved-profile handoff without Settings",async()=>{
  const {guardedDelegationIntent}=await import("../implementacion/tui/panel.mjs")
  for(const v of ["quiero delegar esta tarea","usa subagentes para investigar","coordina en paralelo: revisa los tests","use subagents"])assert.equal(guardedDelegationIntent(v),true,v)
  for(const v of ["no uses subagentes","explica la delegación","'usa subagentes'","archivo:\nusa subagentes","lee README.md"])assert.equal(guardedDelegationIntent(v),false,v)
  for(const scenario of ["approve","cancel","no-profile","changed-model","changed-session"]){
    const handoffs=[],calls=[],notices=[]
    let listener,sessionID="ses_fixture",modelID="fixture-model"
    const context={
      options:{runtime:"/runtime",project:"/project",reports:"/reports",nativeExtension:true},
      keymap:{layer(){}},data:{session:{get:id=>({id,location:{directory:"/project"}}),status:()=>"idle",pending:{list:()=>[]}}},
      ui:{router:{current:()=>({type:"session",sessionID})},model:{current:()=>({providerID:"fixture",modelID})},
        onProjectMemoryRequest(fn){listener=fn;return ()=>{listener=undefined}},toast:{show:n=>notices.push(n)},
        dialog:{select:async()=>scenario==="no-profile"?"back":"existing",prompt:async()=>"/private/profile.json",
          confirm:async()=>{if(scenario==="changed-model")modelID="other";if(scenario==="changed-session")sessionID="ses_other";return scenario!=="cancel"}}}
    }
    const dispose=registerPanel(context,(...args)=>{calls.push(args);throw Error("unexpected dispatch")},undefined,undefined,(_config,data)=>handoffs.push(data))
    assert.equal(listener("lee README.md"),undefined)
    assert.equal(await listener("quiero delegar esta tarea"),"keep")
    assert.deepEqual(calls,[])
    assert.deepEqual(handoffs,scenario==="approve"?[{action:"guarded-native",session:"ses_fixture",budgetProfile:"/private/profile.json",reviewPlan:null,approved:true}]:[],scenario)
    await dispose()
  }
})

test("N10 explicit approved review offers existing plan, never runs review on ordinary route",async()=>{
  const {guardedReviewIntent}=await import("../implementacion/tui/panel.mjs")
  for(const v of ["quiero ejecutar el plan aprobado","valida con el plan aprobado","corrige la corrección aprobada","run the approved review"])assert.equal(guardedReviewIntent(v),true,v)
  for(const v of ["revisa el código","no ejecutes el plan aprobado","'ejecuta el plan aprobado'","archivo:\nejecuta el plan aprobado"])assert.equal(guardedReviewIntent(v),false,v)
  for(const scenario of ["approve","cancel","no-profile","changed-session"]){
    const handoffs=[],calls=[]
    let listener,sessionID="ses_fixture",prompts=0
    const context={
      options:{runtime:"/runtime",project:"/project",reports:"/reports",nativeExtension:true},
      keymap:{layer(){}},data:{session:{get:id=>({id,location:{directory:"/project"}}),status:()=>"idle",pending:{list:()=>[]}}},
      ui:{router:{current:()=>({type:"session",sessionID})},model:{current:()=>({providerID:"fixture",modelID:"fixture-model"})},
        onProjectMemoryRequest(fn){listener=fn;return ()=>{listener=undefined}},toast:{show(){}},
        dialog:{select:async()=>scenario==="no-profile"?"back":"existing",prompt:async()=>++prompts===1?"/private/profile.json":"/private/plan.json",
          confirm:async()=>{if(scenario==="changed-session")sessionID="ses_other";return scenario!=="cancel"}}}
    }
    const dispose=registerPanel(context,(...args)=>{calls.push(args);throw Error("unexpected dispatch")},undefined,undefined,(_config,data)=>handoffs.push(data))
    assert.equal(listener("revisa el código"),undefined)
    assert.equal(await listener("quiero ejecutar el plan aprobado"),"keep")
    assert.deepEqual(calls,[])
    assert.deepEqual(handoffs,scenario==="approve"?[{action:"guarded-native",session:"ses_fixture",budgetProfile:"/private/profile.json",reviewPlan:"/private/plan.json",approved:true}]:[],scenario)
    await dispose()
  }
})

test("ordinary composer offers local quality and reviewed pattern actions without Settings",async()=>{
  const {localReviewIntent}=await import("../implementacion/tui/panel.mjs")
  for(const value of ["muestra el detalle de calidad","quiero revisar la evidencia de calidad","show quality evidence"])
    assert.equal(localReviewIntent(value),"quality")
  for(const value of ["revisa un patrón del proyecto","revisa y guarda el patrón de este proyecto","review a project pattern"])
    assert.equal(localReviewIntent(value),"pattern-save")
  for(const value of ["no muestres la evidencia de calidad","'review a project pattern'","file:\nshow quality evidence","revisa el código","show quality evidence and run tests"])
    assert.equal(localReviewIntent(value),undefined)
  for(const action of ["quality","pattern-save"]){
    for(const scenario of ["approve","back","deny","changed-session","busy-session"]){
      let listener,sessionID="ses_fixture",activity="idle"
      const calls=[],alerts=[],prompts=["Reviewed fixture convention","README.md"],notices=[]
      const context={options:{runtime:"/runtime",project:"/project",reports:"/reports",nativeExtension:true,memoryConsentDir:"/consent"},
        keymap:{layer(){}},data:{session:{get:id=>({id,location:{directory:"/project"}}),status:()=>activity,pending:{list:()=>[]}}},
        ui:{router:{current:()=>({type:"session",sessionID})},onProjectMemoryRequest(fn){listener=fn;return ()=>{}},
          toast:{show:n=>notices.push(n)},dialog:{
            select:async({title})=>{
              if(scenario==="back")return "back"
              if(action==="quality"){
                if(scenario==="changed-session")sessionID="ses_other"
                if(scenario==="busy-session")activity="running"
                return scenario==="deny"?undefined:"review"
              }
              if(title==="Review a local pattern before saving")return "manual"
              if(title==="Project pattern category")return "convention"
              if(title==="Pattern retention")return "7"
              throw Error("unexpected select")
            },
            prompt:async()=>prompts.shift(),
            confirm:async()=>{
              if(scenario==="changed-session")sessionID="ses_other"
              if(scenario==="busy-session")activity="running"
              return scenario!=="deny"
            },
            alert:async value=>alerts.push(value),
          }}}
      const dispose=registerPanel(context,(_config,argv,input,memory)=>{
        calls.push({argv,input:JSON.parse(input),memory})
        return {cancel(){},done:Promise.resolve({data:{authority:"none",dispatched:false,stored:"fixture"}})}
      })
      const outcome=await listener(action==="quality"?"muestra el detalle de calidad":"revisa un patrón del proyecto")
      assert.equal(outcome,scenario==="approve"?"consume":"keep",action+" "+scenario)
      assert.equal(alerts.length,scenario==="approve"?1:0)
      assert.deepEqual(calls,action==="pattern-save"&&scenario==="approve"?[{
        argv:["native-pattern-save","--project=/project"],
        input:{kind:"convention",text:"Reviewed fixture convention",files:["README.md"],ttl_days:7},memory:true
      }]:[])
      await dispose()
    }
  }
})
