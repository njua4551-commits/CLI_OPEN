import assert from "node:assert/strict"
import { test } from "node:test"
import { classifyDepth, lastUserText, allowedModel, chooseVariant } from "../implementacion/native-integration/adaptive-reasoning/policy.mjs"

const ref={providerID:"fixture",id:"model"}
const policy={providerID:"fixture",modelID:"model",maxEffort:"medium"}
const catalog={...ref,enabled:true,variants:["low","medium","high"].map(id=>({id}))}
const pick=(text,overrides={})=>chooseVariant({ref,catalog,policy,text,...overrides})

test("local classification and cap use only declared variants",()=>{
  assert.equal(classifyDepth("Audita la arquitectura"),"high")
  assert.equal(pick("Audita la arquitectura"),"medium")
  assert.equal(pick("Traduce este texto"),"low")
  assert.equal(pick("Implementa la función"),"medium")
  assert.equal(pick("Audita",{policy:{...policy,maxEffort:"high"}}),"high")
  assert.equal(pick("Traduce",{catalog:{...catalog,variants:[{id:"high"}]}}),undefined)
  assert.equal(pick("Audita",{catalog:{...catalog,variants:[{id:"low"}]}}),"low")
  assert.equal(classifyDepth("x".repeat(16385)),undefined)
})

test("preserves manual selection and excludes unknown models and ambiguous config",()=>{
  assert.equal(allowedModel({enabled:true,models:[policy]},ref),policy)
  assert.equal(allowedModel({enabled:false,models:[policy]},ref),undefined)
  assert.equal(allowedModel({enabled:true,models:[policy,policy]},ref),undefined)
  assert.equal(allowedModel({enabled:true,models:[policy]},{...ref,providerID:"other"}),undefined)
  assert.equal(pick("audit",{ref:{...ref,variant:"high"}}),undefined)
  assert.equal(pick("audit",{catalog:{...catalog,providerID:"other"}}),undefined)
  assert.equal(pick("audit",{catalog:{...catalog,enabled:false}}),undefined)
})

test("unsafe overlays and ambiguous variants are ignored",()=>{
  const variants=[{id:"medium",headers:{authorization:"fixture"}},{id:"low",body:{model:"other"}}]
  assert.equal(pick("audit",{catalog:{...catalog,variants}}),undefined)
  assert.equal(pick("audit",{catalog:{...catalog,variants:[{id:"medium"},{id:"medium"}]}}),undefined)
  assert.equal(pick("audit",{catalog:{...catalog,variants:[{id:"medium",body:{reasoning_effort:"medium"}}]}}),"medium")
})

test("native window, no synthetic or compacted prompt substitution",()=>{
  const user={type:"user",text:"audit"}
  assert.equal(lastUserText([user,{type:"assistant"}]),"audit")
  assert.equal(lastUserText([user,{type:"synthetic",text:"other"}]),undefined)
  assert.equal(lastUserText([user,{type:"model-switched"}]),undefined)
  assert.equal(lastUserText([{type:"compaction",text:"audit"}]),undefined)
})


test("automatic effort avoids unrelated variant settings and supports declared minimal",()=>{
  assert.equal(pick("Audita",{catalog:{...catalog,variants:[
    {id:"medium",settings:{baseURL:"https://other.test"}},
    {id:"low",settings:{reasoningEffort:"low"}}
  ]}}),"low")
  assert.equal(pick("Traduce",{catalog:{...catalog,variants:[{id:"minimal",settings:{reasoningEffort:"minimal"}}]}}),"minimal")
  assert.equal(pick("Audita",{catalog:{...catalog,variants:[{id:"medium",settings:{maxTokens:999}}]}}),undefined)
  assert.equal(pick("Audita",{catalog:{...catalog,variants:[{id:"medium",settings:{include:["unrelated"]}}]}}),undefined)
  assert.equal(classifyDepth("Brief "+("task ".repeat(190))),"high")
  assert.equal(pick("Audita",{ref:{...ref,variant:"default"}}),undefined)
})
