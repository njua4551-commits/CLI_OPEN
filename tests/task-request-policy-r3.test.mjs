import assert from "node:assert/strict"
import {test} from "node:test"
import {measureRequestComponents, prepareRequest, describeRegistry} from "../implementacion/supervisor/task_request_policy.mjs"

const identity = "[CLI_OPEN supervisor context]\nTools exposed by the supervisor: none.\nExposed tool count: 0."
const bytes = value => Buffer.byteLength(JSON.stringify(value),"utf8")
const policy = {identity, allowedTools:["read"], singleFile:true}
const tool = {type:"function",name:"read",parameters:{type:"object",properties:{path:{type:"string"}}}}
const fixtures = [
  {model:"fixture",input:[{type:"message",role:"user",content:"¿Qué cambió? 🌋"}],tools:[tool],stream:true},
  {model:"fixture",messages:[{role:"system",content:"fixture"},{role:"user",content:"read this"},{role:"tool",content:"fixture result"}],tools:[{type:"function",function:{name:"read",parameters:{type:"object"}}}]},
  {model:"fixture",input:[{type:"function_call",name:"read",arguments:"{}"},{type:"function_call_output",output:"fixture"}],instructions:"fixture",stream:true},
  {},
]
test("exact serialized partition across request shapes and unicode",()=>{
  for(const body of fixtures){
    const m=measureRequestComponents(body,identity,["read"])
    const c=m.component_bytes
    assert.equal(m.serialized_request_bytes,bytes(body))
    assert.equal(c.total,c.conversation+c.instructions+c.tools+c.other)
    assert.equal(c.total,bytes(body))
    assert.equal(m.estimated_tokens.total,Math.ceil(bytes(body)/4))
    assert.equal(m.estimate_method,"heuristic-4-bytes-per-token")
  }
})
test("chat completions and tool results contribute to conversation bytes",()=>{
  for(const body of fixtures.slice(0,3)) assert(measureRequestComponents(body,identity,[]).component_bytes.conversation>0)
})
test("actual tools not injected sizes; measurements do not disclose content",()=>{
  const body={input:[{role:"user",content:"private-fixture"}],tools:[tool]}
  const m=measureRequestComponents(body,"private-identity",["read","read"])
  assert.equal(m.tool_count,1)
  assert.equal(m.allowed_tool_count,1)
  assert(!JSON.stringify(m).includes("private"))
  assert.equal(m.identity_markers,0)
})
test("before and after measure actual policy objects without mutation",()=>{
  for(const body of fixtures.slice(0,2)){
    const denied=body.messages ? {type:"function",function:{name:"shell",parameters:{type:"object"}}} : {...tool,name:"shell"}
    const native={...body,tools:[...body.tools,denied]}
    const saved=JSON.stringify(native)
    const prepared=prepareRequest(native,policy)
    assert.equal(JSON.stringify(native),saved)
    assert.equal(prepared.measurement.before.serialized_request_bytes,bytes(native))
    assert.equal(prepared.measurement.after.serialized_request_bytes,bytes(prepared.body))
    assert.equal(prepared.measurement.delta_bytes,bytes(prepared.body)-bytes(native))
    assert.equal(prepared.measurement.after.tool_count,1)
  }
})
test("identity marker in untrusted user text is not privileged identity",()=>{
  const m=measureRequestComponents({messages:[{role:"user",content:identity}]},identity,[])
  assert.equal(m.identity_markers,0)
})
test("empty object includes structural bytes",()=>{
  const m=measureRequestComponents({},identity,[])
  assert.equal(m.component_bytes.total,2)
  assert.equal(m.component_bytes.other,2)
})

test("deferred measurement preserves request body and exposure",()=>{
  for (const body of fixtures.slice(0,2)) {
    const measured=prepareRequest(body,policy)
    const deferred=prepareRequest(body,policy,{measure:false})
    const {measurement,...expected}=measured
    assert.deepEqual(deferred,expected)
    assert(!Object.hasOwn(deferred,"measurement"))
  }
})
test("inline tool catalog bytes are counted once without changing strict policy",()=>{
  const update={type:"additional_tools",role:"developer",tools:[{type:"namespace",name:"repo",tools:[tool]}]}
  const body={tools:[tool],input:[{type:"message",role:"user",content:"á🌋"},update]}
  const m=measureRequestComponents(body,identity,["read","repo.read"])
  const fieldBytes=(key,value)=>Buffer.byteLength(JSON.stringify(key)+":"+JSON.stringify(value),"utf8")
  assert.equal(m.component_bytes.tools,fieldBytes("tools",body.tools)+fieldBytes("tools",update.tools))
  assert.equal(m.component_bytes.conversation,fieldBytes("input",body.input)-fieldBytes("tools",update.tools))
  assert.equal(m.tool_count,2)
  assert.equal(m.component_bytes.total,m.component_bytes.conversation+m.component_bytes.instructions+m.component_bytes.tools+m.component_bytes.other)
  assert.throws(()=>prepareRequest(body,policy),/strict Responses guard/)
})

test("native code mode observation contains bounded counts only and no grant",()=>{
  const report=describeRegistry({status:"observed",registered:["read"],snapshot:["execute"],
    codeMode:{status:"observed",total:2,namespaces:1,listed:1,private:"fixture-secret"}})
  assert.deepEqual(report.code_mode_catalog,{status:"observed",total:2,namespaces:1,listed:1})
  assert(!JSON.stringify(report).includes("fixture-secret"))
  assert.equal(describeRegistry({status:"observed",codeMode:{status:"not-present"}}).code_mode_catalog.status,"not-present")
  assert.equal(describeRegistry({status:"observed",codeMode:{status:"observed",total:1,namespaces:1,listed:2}}).code_mode_catalog.status,"unavailable")
  assert.equal(describeRegistry(undefined).code_mode_catalog.status,"unavailable")
})
