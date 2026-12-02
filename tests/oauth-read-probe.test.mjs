import assert from "node:assert/strict"
import {test} from "node:test"
import {createReadProbeGate,PROBE_PROMPT,COMPOSER_PROBE_PROMPT,composerFixture} from "../implementacion/supervisor/oauth_read_probe.mjs"
import {ENDPOINT} from "../implementacion/supervisor/chatgpt_text_transport.mjs"
const marker="cli-open-probe-"+"a".repeat(32)
const message={type:"message",role:"user",content:PROBE_PROMPT}
const tool={type:"function",name:"read",parameters:{type:"object",properties:{path:{type:"string"},offset:{type:"integer"},limit:{type:"integer"}},required:["path"]}}
const call={type:"function_call",id:"fc_read",call_id:"call_read",name:"read",arguments:'{"path":"input.txt"}'}
const response=(item,withCall=false)=>{
  const identity={id:"resp_fixture",model:"fixture"}
  const events=[{type:"response.created",response:identity},
    {type:"response.output_item.added",output_index:0,item:withCall?{...item,arguments:""}:{...item,content:[]}},
    ...(withCall?[{type:"response.function_call_arguments.delta",output_index:0,item_id:item.id,delta:item.arguments},
      {type:"response.function_call_arguments.done",output_index:0,item_id:item.id,arguments:item.arguments}]:[]),
    {type:"response.output_item.done",output_index:0,item},
    {type:"response.completed",response:{...identity,status:"completed",output:[item],usage:{input_tokens:10,output_tokens:2}}}]
  return new Response(events.map(e=>"data: "+JSON.stringify(e)+"\n\n").join(""),{headers:{"content-type":"text/event-stream"}})
}
const body={model:"fixture",stream:true,store:false,input:[message],tools:[tool,{...tool,name:"shell"}]}
const req=(value=body,url=ENDPOINT)=>new Request(url,{method:"POST",headers:{authorization:"Bearer synthetic"},body:JSON.stringify(value)})
function fixture(item=call) {
  const sent=[],reservations=[]
  let reads=0
  const gate=createReadProbeGate({model:"fixture",marker,deadline:Date.now()+30000,
    reserve:n=>reservations.push(n),readObserved:()=>reads,
    send:async(url,init)=>{assert.equal(url,ENDPOINT);assert.equal(init.redirect,"error");sent.push(JSON.parse(init.body))
      return sent.length===1?response(item,true):response({type:"message",id:"msg_final",role:"assistant",content:[{type:"output_text",text:marker}]})}})
  return {gate,sent,reservations,read:()=>{reads++}}
}
test("bounded native OAuth projection exposes one read, then no tools; only verified fixture result",async()=>{
  const x=fixture()
  await (await x.gate.fetch(req())).text()
  assert.deepEqual(x.sent[0].tools.map(t=>t.name),["read"])
  assert(!JSON.stringify(x.sent[0]).includes(marker))
  x.read()
  const second={...body,input:[message,call,{type:"function_call_output",call_id:"call_read",output:"Read file input.txt, lines 1-1\n1: "+marker}]}
  await (await x.gate.fetch(req(second))).text()
  assert.equal(x.sent[1].tool_choice,"none")
  assert.deepEqual(x.sent[1].tools,[])
  assert.equal(x.sent[1].input.at(-1).output,marker)
  assert.deepEqual(x.reservations,[1,2])
  assert(x.gate.state.completed)
  assert.equal(x.gate.state.answer,marker)
  assert(x.gate.state.rounds.every(r=>r.replay==="complete"))
  await assert.rejects(x.gate.fetch(req()))
  assert.equal(x.sent.length,2)
  x.gate.close()
})
test("unapproved path and other tools are rejected before native replay",async()=>{
  for(const item of [{...call,arguments:'{"path":"outside.txt"}'},{...call,name:"shell"}]){
    const x=fixture(item)
    await assert.rejects(x.gate.fetch(req()))
    await assert.rejects(x.gate.fetch(req()))
    assert.equal(x.sent.length,1)
    assert.equal(x.gate.state.calls,0)
    x.gate.close()
  }
})
test("no second send without actual read and correlated result",async()=>{
  const x=fixture()
  await (await x.gate.fetch(req())).text()
  await assert.rejects(x.gate.fetch(req({...body,input:[message,call,{type:"function_call_output",call_id:"call_read",output:"1: "+marker}]})))
  assert.equal(x.sent.length,1)
  x.gate.close()
})
test("wrong destination and tampered user text fail before reservation",async()=>{
  for(const request of [req(body,"https://example.invalid/v1/responses"),req({...body,input:[{...message,content:"other"}]})]){
    const x=fixture()
    await assert.rejects(x.gate.fetch(request))
    assert.equal(x.sent.length,0);assert.deepEqual(x.reservations,[])
    x.gate.close()
  }
})

function diagnosticFixture(makeResponse) {
  let sends=0
  const gate=createReadProbeGate({model:"fixture",marker,deadline:Date.now()+30000,
    reserve:()=>{},readObserved:()=>0,send:async()=>{sends++;return makeResponse()}})
  return {gate,sends:()=>sends}
}
test("known mislabeled SSE is verified byte for byte; no tool scope changes",async()=>{
  for(const type of ["application/octet-stream","text/plain; charset=utf-8"]){
    const x=diagnosticFixture(()=>{const original=response(call,true);return new Response(original.body,{headers:{"content-type":type}})})
    await (await x.gate.fetch(req())).text()
    const round=x.gate.state.rounds[0]
    assert.equal(round.contentType,type.split(";")[0]);assert.equal(round.validation,"complete")
    assert.equal(round.replay,"complete");assert.equal(round.receivedBytes,round.replayedBytes)
    assert(round.events>0);assert.equal(round.completionSeen,true)
    assert.equal(x.gate.state.calls,1);x.gate.close()
  }
})
test("JSON and unknown content-type fail at headers without leaking provider values",async()=>{
  for(const [type,label] of [["application/json","application/json"],["private/sensitive-fixture","other"],["","absent"]]){
    const x=diagnosticFixture(()=>new Response(new Uint8Array([1,2,3]),{headers:type?{"content-type":type}:{}}))
    await assert.rejects(x.gate.fetch(req()))
    assert.equal(x.gate.state.stage,"response-headers")
    assert.equal(x.gate.state.check,"content-type")
    assert.equal(x.gate.state.rounds[0].contentType,label)
    assert.equal(x.gate.state.rounds[0].receivedBytes,0)
    assert.equal(x.gate.state.rounds[0].validation,"failed")
    assert(!JSON.stringify(x.gate.state).includes("sensitive-fixture"))
    await assert.rejects(x.gate.fetch(req()));assert.equal(x.sends(),1);x.gate.close()
  }
})
test("a known media type does not waive complete SSE or model identity",async()=>{
  for(const [body,check] of [
    ['{"error":"private-fixture"}',"stream-incomplete"],
    ['data: {"type":"response.created","response":{"id":"resp_x","model":"wrong"}}\n\n',"created-model-mismatch"],
    ['data: {"type":"response.created","response":{"id":"resp_x","model":"fixture"}}\n\ndata: {"type":"private-fixture"}\n\n',"unsupported-event"],
  ]){
    const x=diagnosticFixture(()=>new Response(body.endsWith("\n\n")?body:body+"\n\n",{headers:{"content-type":"application/octet-stream"}}))
    await assert.rejects(x.gate.fetch(req()))
    assert.equal(x.gate.state.stage,"stream-validation");assert.equal(x.gate.state.check,check)
    assert.equal(x.gate.state.rounds[0].replay,"pending");assert.equal(x.gate.state.calls,0)
    assert(!JSON.stringify(x.gate.state).includes("private-fixture"));x.gate.close()
  }
})
test("HTTP rejection and missing body have independent fixed diagnostics",async()=>{
  for(const [make,stage,check] of [
    [()=>new Response("private-fixture",{status:403,headers:{"content-type":"application/json"}}),"response-headers","http-status"],
    [()=>new Response(null,{headers:{"content-type":"text/event-stream"}}),"stream-read","missing-body"],
  ]){
    const x=diagnosticFixture(make)
    await assert.rejects(x.gate.fetch(req()))
    assert.equal(x.gate.state.stage,stage);assert.equal(x.gate.state.check,check);assert.equal(x.sends(),1)
    x.gate.close()
  }
})

test("probe advertises native pagination narrowed to the existing read scope",async()=>{
  const x=fixture({...call,arguments:JSON.stringify({path:"input.txt",offset:1,limit:2000})})
  await (await x.gate.fetch(req())).text()
  const p=x.sent[0].tools[0].parameters
  assert.deepEqual(p.properties.path.enum,["input.txt"])
  assert.deepEqual(p.properties.offset.enum,[1,null])
  assert.equal(p.properties.offset.type,"integer")
  assert.equal(p.properties.limit.minimum,1)
  assert.equal(p.properties.limit.maximum,2000)
  assert.equal(p.additionalProperties,false)
  assert.deepEqual(p.required,["path"])
  assert.equal(x.gate.state.rounds[0].readCheck,null)
  assert.equal(x.gate.state.rounds[0].replay,"complete")
  assert.equal(tool.parameters.properties.offset.enum,undefined)
  x.gate.close()
})
test("read scope violations have fixed diagnostics and no replay or second dispatch",async()=>{
  for(const [args,check] of [
    [{path:"outside.txt"},"path"],
    [{path:"input.txt",offset:0},"offset"],
    [{path:"input.txt",offset:2},"offset"],
    [{path:"input.txt",limit:0},"limit"],
    [{path:"input.txt",limit:5000},"limit"],
    [{path:"input.txt",limit:1.5},"limit"],
    [{path:"input.txt",limit:9007199254740992},"limit"],
    [{path:"input.txt",extra:"private-fixture"},"unknown-key"],
  ]){
    const x=fixture({...call,arguments:JSON.stringify(args)})
    await assert.rejects(x.gate.fetch(req()))
    assert.equal(x.gate.state.stage,"tool-contract")
    assert.equal(x.gate.state.check,"read-scope")
    const round=x.gate.state.rounds[0]
    assert.equal(round.readCheck,check)
    assert.equal(round.validation,"failed")
    assert.equal(round.replay,"pending")
    assert.equal(round.replayedBytes,0)
    assert.equal(x.gate.state.calls,0)
    assert(!JSON.stringify(x.gate.state).includes("private-fixture"))
    await assert.rejects(x.gate.fetch(req()))
    assert.deepEqual(x.reservations,[1])
    assert.equal(x.sent.length,1)
    x.gate.close()
  }
})
test("unexpected native read schema fails before reservation",async()=>{
  const x=fixture()
  const changed={...tool,parameters:{...tool.parameters,properties:{...tool.parameters,extra:{type:"string"}}}}
  await assert.rejects(x.gate.fetch(req({...body,tools:[changed]})))
  assert.equal(x.gate.state.stage,"request-validation")
  assert.equal(x.gate.state.check,"read-schema")
  assert.deepEqual(x.reservations,[])
  assert.equal(x.sent.length,0)
  x.gate.close()
})

test("ordinary composer fixture admits a natural question with no explicit tool name",async()=>{
  let sends=0
  const projected=[]
  const gate=createReadProbeGate({model:"fixture",marker,prompt:COMPOSER_PROBE_PROMPT,deadline:Date.now()+30000,
    reserve:()=>{},readObserved:()=>0,send:async(url,init)=>{
      sends++;projected.push(JSON.parse(init.body));return response(call,true)
    }})
  await (await gate.fetch(req({...body,input:[{...message,content:COMPOSER_PROBE_PROMPT}]}))).text()
  assert.equal(sends,1)
  assert.equal(projected[0].input[0].content,COMPOSER_PROBE_PROMPT)
  assert.deepEqual(projected[0].tools.map(t=>t.name),["read"])
  gate.close()
  assert.throws(()=>createReadProbeGate({model:"fixture",marker,prompt:"arbitrary text",deadline:Date.now()+30000,
    reserve:()=>{},readObserved:()=>0}))
})

test("skill and bounded batch fixture select native tool definitions, not a slash command",async()=>{
  for(const [kind,name,args,properties] of [
    ["skill","skill",{id:"cli-open-fixture"},{id:{type:"string"}}],
    ["batch","run_read_batch",{code:"return await tools.read({path:'input.txt'})"},{code:{type:"string"}}],
  ]){
    const spec=composerFixture(kind)
    let observations=0
    const sent=[]
    const toolCall={...call,name,arguments:JSON.stringify(args)}
    const question={...message,content:spec.prompt}
    const nativeTool={type:"function",name,parameters:{type:"object",properties,required:Object.keys(properties)}}
    const initial={...body,input:[question],tools:[nativeTool,{...tool,name:"shell"}]}
    const gate=createReadProbeGate({model:"fixture",marker,fixture:kind,prompt:spec.prompt,deadline:Date.now()+30000,
      reserve:()=>{},readObserved:()=>observations,send:async(url,init)=>{
        sent.push(JSON.parse(init.body))
        return sent.length===1?response(toolCall,true):response({type:"message",id:"msg_final",role:"assistant",content:[{type:"output_text",text:marker}]})
      }})
    await (await gate.fetch(req(initial))).text()
    assert.deepEqual(sent[0].tools.map(t=>t.name),[name])
    assert(!JSON.stringify(sent[0]).includes(marker))
    observations++
    await (await gate.fetch(req({...initial,input:[question,toolCall,{type:"function_call_output",call_id:toolCall.call_id,output:"fixture result: "+marker}]}))).text()
    assert.equal(sent[1].input.at(-1).output,marker)
    assert(gate.state.completed)
    gate.close()
  }
})
