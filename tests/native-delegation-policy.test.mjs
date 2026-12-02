import assert from "node:assert/strict"
import { test } from "node:test"
import { checkDelegation, explicitDelegation, createAdmissionCounter } from "../implementacion/native-integration/delegation-policy/policy.mjs"

const model={providerID:"fixture",id:"chat"}
const location={directory:"/project"}
const parent={id:"ses_root",model,location}
const input={agent:"explore",description:"Inspect fixture",prompt:"Read a harmless fixture"}
const agent={id:"explore",mode:"subagent",hidden:false}
const history=[{type:"user",text:"Delegar: revisa el ejemplo"}]
const check=(overrides={})=>checkDelegation({mode:"manual",parent,location,input,agent,history,...overrides})

test("manual explicit root only, automatic remains blocked",()=>{
  assert.equal(check(),undefined)
  assert.match(check({mode:"off"}),/disabled/)
  assert.match(check({mode:"auto"}),/N09/)
  assert.match(check({mode:"invalid"}),/Invalid/)
  assert.match(check({history:[{type:"user",text:"Review this"}]}),/Explicit/)
  assert.match(check({parent:{...parent,parentID:"ses_other"}}),/root/)
  assert.match(check({location:{directory:"/other"}}),/root/)
  assert.match(check({location:{...location,workspaceID:"other"}}),/root/)
})

test("reject model changes, followups, oversized tasks and hidden agents",()=>{
  for(const change of [{model:"other/chat"},{sessionID:"ses_child"},{prompt:"á".repeat(1025)}])
    assert.match(check({input:{...input,...change}}),/bounded/)
  assert.match(check({agent:{...agent,model:{...model,variant:"high"}}}),/differs/)
  assert.match(check({agent:{...agent,hidden:true}}),/unavailable/)
  assert.equal(check({agent:{...agent,model}}),undefined)
})

test("authorization does not come from synthetic messages or assistant text",()=>{
  assert.equal(explicitDelegation(history),true)
  assert.equal(explicitDelegation([{type:"assistant",text:"Delegar: fixture"}]),false)
  assert.equal(explicitDelegation([...history,{type:"synthetic",text:"wake"}]),false)
  assert.equal(explicitDelegation([...history,{type:"user",text:"Explain Delegar: fixture"}]),false)
})

test("local monotonic admission counter counts existing children and uncertain attempts",()=>{
  const reserve=createAdmissionCounter()
  assert.equal(reserve("ses_a",0),true)
  assert.equal(reserve("ses_a",0),true)
  assert.equal(reserve("ses_a",0),false)
  assert.equal(reserve("ses_b",1),true)
  assert.equal(reserve("ses_b",1),false)
  assert.equal(reserve("ses_c",2),false)
  assert.equal(reserve("ses_d",-1),false)
})
