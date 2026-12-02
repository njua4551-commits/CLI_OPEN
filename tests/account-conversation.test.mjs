import assert from "node:assert/strict"
import {test} from "node:test"
import {createAccountConversation,shouldDelegate} from "../implementacion/supervisor/account_conversation.mjs"
import {ENDPOINT} from "../implementacion/supervisor/chatgpt_text_transport.mjs"
const model="fixture"
const event=x=>"data: "+JSON.stringify(x)+"\n\n"
const response=answer=>new Response(event({type:"response.created",response:{id:"r1",model}})+
 event({type:"response.output_text.delta",delta:answer})+
 event({type:"response.completed",response:{id:"r1",model,status:"completed",usage:{input_tokens:10,output_tokens:3}}}))
const request=(...users)=>new Request(ENDPOINT,{method:"POST",headers:{authorization:"Bearer synthetic"},
 body:JSON.stringify({model,stream:true,store:false,input:users.map(content=>({type:"message",role:"user",content}))})})
function fixture(overrides={}){
 const sent=[],reservations=[],settlements=[]
 const gate=createAccountConversation({model,deadline:Date.now()+30000,requestLimit:6,outputLimit:4096,
   reserve:(n,data)=>reservations.push([n,data.kind]),record:(n,data)=>settlements.push([n,data.kind]),
   send:async(url,init)=>{assert.equal(url,ENDPOINT);sent.push(JSON.parse(init.body));return response("answer "+sent.length)},...overrides})
 return {gate,sent,reservations,settlements}
}
test("ordinary native turns share trusted history and settle each dispatch",async()=>{
 const x=fixture()
 x.gate.admit("hello");await (await x.gate.fetch(request("hello"))).text()
 x.gate.admit("follow up");await (await x.gate.fetch(request("hello","follow up"))).text()
 assert.deepEqual(x.sent[1].input,[{role:"user",content:"hello"},{role:"assistant",content:"answer 1"},{role:"user",content:"follow up"}])
 assert.equal(x.gate.close().turns,2);assert.equal(x.gate.status().outputReported,6)
 assert.deepEqual(x.reservations,[[1,"primary"],[2,"primary"]]);assert.deepEqual(x.settlements,x.reservations)
})
test("auto textual delegation uses same request ledger and never for simple questions",async()=>{
 const x=fixture({delegate:true})
 assert(!shouldDelegate("Hola"));x.gate.admit("Hola");await (await x.gate.fetch(request("Hola"))).text()
 const question="Compara dos alternativas independientes para el diseño."
 x.gate.admit(question);await (await x.gate.fetch(request("Hola",question))).text()
 assert.equal(x.sent.length,4);assert.equal(x.gate.close().workers,2)
 assert.deepEqual(x.reservations.map(x=>x[1]),["primary","worker","worker","primary"])
 assert(x.sent[3].input.at(-1).content.includes("Independent worker observations"))
})
test("invalid native user history and uncertain transport fail closed",async()=>{
 const x=fixture()
 x.gate.admit("hello");await assert.rejects(x.gate.fetch(request("tampered","hello")))
 assert.equal(x.sent.length,0);assert.throws(()=>x.gate.admit("again"))
 const y=fixture({send:async()=>new Response("rejected",{status:429})})
 y.gate.admit("hello");await assert.rejects(y.gate.fetch(request("hello")))
 assert.equal(y.reservations.length,1);assert.throws(()=>y.gate.admit("again"))
})
test("delegation does not overspend remaining dispatch slots",async()=>{
 const x=fixture({delegate:true,requestLimit:2})
 const question="Compara dos alternativas independientes."
 x.gate.admit(question);await (await x.gate.fetch(request(question))).text()
 assert.equal(x.gate.close().workers,0);assert.equal(x.sent.length,1)
})

test("live usage is observed without counting the same text response twice",async()=>{
 const x=fixture()
 x.gate.admit("hello");await (await x.gate.fetch(request("hello"))).text()
 assert.equal(x.gate.status().outputReported,3)
 assert.equal(x.gate.status().settledRequests,0)
 assert.equal(x.gate.status().verifiedPending,true)
 assert.equal(x.gate.close().outputReported,3)
 assert.equal(x.gate.status().settledRequests,1)
 assert.equal(x.gate.status().verifiedPending,false)
})
test("explicit no-extra-requests instruction suppresses analysis workers",async()=>{
 const x=fixture({delegate:true})
 const q="Compara dos alternativas independientes sin llamadas adicionales."
 x.gate.admit(q);await (await x.gate.fetch(request(q))).text()
 assert.equal(x.gate.close().workers,0)
 assert.equal(x.sent.length,1)
})

// N14: validated transport and native Session evidence are separate.
import {readAccountBinding,accountRequestMatches} from "../implementacion/supervisor/account_native_binding.mjs"
const nativePair=(prompt,answer)=>[{type:"assistant",content:[{type:"text",text:answer}]},{type:"user",text:prompt}]
test("native text confirmation is required before settlement and next turn",async()=>{
 const x=fixture({requireNativeConfirmation:true})
 x.gate.admit("hello");await (await x.gate.fetch(request("hello"))).text()
 assert.equal(x.gate.status().nativeConfirmationPending,true)
 x.gate.confirmNative("succeeded",nativePair("hello","answer 1"))
 x.gate.admit("follow up");await (await x.gate.fetch(request("hello","follow up"))).text()
 x.gate.confirmNative("succeeded",nativePair("follow up","answer 2"))
 const status=x.gate.close()
 assert.equal(status.blocked,false);assert.equal(status.nativeConfirmedTurns,2)
 assert.equal(status.nativeConfirmationPending,false);assert.equal(status.settledRequests,2)
})
test("native text confirmation denies mismatch, interruption, tools and missing evidence",async()=>{
 for(const [outcome,messages] of [
   ["succeeded",nativePair("hello","wrong")],
   ["succeeded",nativePair("different","answer 1")],
   ["interrupted",nativePair("hello","answer 1")],
   ["succeeded",[{type:"assistant",content:[{type:"tool",name:"read"},{type:"text",text:"answer 1"}]},{type:"user",text:"hello"}]],
   ["succeeded",[]]
 ]){
   const x=fixture({requireNativeConfirmation:true})
   x.gate.admit("hello");await (await x.gate.fetch(request("hello"))).text()
   assert.throws(()=>x.gate.confirmNative(outcome,messages))
   assert.throws(()=>x.gate.admit("again"));assert.equal(x.sent.length,1)
   assert.equal(x.gate.close().blocked,true);assert.equal(x.settlements.length,0)
 }
 const missing=fixture({requireNativeConfirmation:true})
 missing.gate.admit("hello");await (await missing.gate.fetch(request("hello"))).text()
 assert.equal(missing.gate.close().blocked,true);assert.equal(missing.settlements.length,0)
 assert.throws(()=>fixture({requireNativeConfirmation:true,delegate:true}))
})
test("native OAuth/catalog binding accepts only the selected connection and model",async()=>{
 const directory="/private/native",settings={directory,model:"fixture",upstream:"fixture-upstream"}
 const connection={type:"credential",method:"oauth",id:"synthetic-connection"}
 const integration={id:"openai",methods:[{type:"oauth",id:"chatgpt-token-sharing"}],connections:[connection]}
 const modelInfo={providerID:"openai",id:"fixture",modelID:"fixture-upstream",enabled:true,type:"chat"}
 function fake({models=[modelInfo],info=integration,location=directory}={}){
   return async request=>{
     const url=new URL(request.url)
     assert.equal(url.origin,"http://opencode.local")
     assert.equal(url.searchParams.get("location[directory]"),directory)
     assert(["/api/model","/api/integration/openai"].includes(url.pathname))
     return Response.json({location:{directory:location},data:url.pathname==="/api/model"?models:info})
   }
 }
 assert.equal(await readAccountBinding(fake(),settings),connection.id)
 for(const [fetcher,opts] of [
   [fake({models:[{...modelInfo,modelID:"different"}]}),settings],
   [fake({models:[{...modelInfo,enabled:false}]}),settings],
   [fake({models:[modelInfo,modelInfo]}),settings],
   [fake({info:{...integration,connections:[{...connection,method:"key"}]}}),settings],
   [fake({info:{...integration,connections:[connection,connection]}}),settings],
   [fake({info:{...integration,methods:[]}}),settings],
   [fake({info:{...integration,connections:[{...connection,status:{status:"needs_auth"}}]}}),settings],
   [fake({location:"/different"}),settings],
   [fake(),{...settings,expected:"different-connection"}]
 ])await assert.rejects(readAccountBinding(fetcher,opts))
 const makeRequest=headers=>new Request(ENDPOINT,{headers})
 assert.equal(accountRequestMatches(makeRequest({"thread-id":"ses_fixture","x-client-request-id":"ses_fixture"}),"ses_fixture"),true)
 assert.equal(accountRequestMatches(makeRequest({"thread-id":"ses_other","x-client-request-id":"ses_fixture"}),"ses_fixture"),false)
 assert.equal(accountRequestMatches(makeRequest({"thread-id":"ses_fixture"}),"ses_fixture"),false)
})
