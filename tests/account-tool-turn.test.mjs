import {test} from "node:test"
import assert from "node:assert/strict"
import {createAccountConversation} from "../implementacion/supervisor/account_conversation.mjs"
import {validateCall} from "../implementacion/supervisor/account_tool_turn.mjs"
import {ENDPOINT} from "../implementacion/supervisor/chatgpt_text_transport.mjs"
const model="fixture",scope={files:["sample.txt"],skills:["inventory"]}
const user={type:"message",role:"user",content:"What is the value?"}
const read={type:"function",name:"read",parameters:{type:"object",properties:{path:{type:"string"}},required:["path"]}}
const skill={type:"function",name:"skill",parameters:{type:"object",properties:{id:{type:"string"}},required:["id"]}}
const batch={type:"function",name:"run_read_batch",parameters:{type:"object",properties:{code:{type:"string"}},required:["code"]}}
const toolCall={type:"function_call",id:"fc_1",call_id:"call_1",name:"read",arguments:'{"path":"sample.txt"}'}
const answer={type:"message",id:"msg_1",role:"assistant",content:[{type:"output_text",text:"42"}]}
function response(item){
 const isCall=item.type==="function_call",identity={id:"resp_1",model}
 const events=[{type:"response.created",response:identity},{type:"response.output_item.added",output_index:0,item:isCall?{...item,arguments:""}:{...item,content:[]}},
 ...(isCall?[{type:"response.function_call_arguments.delta",output_index:0,item_id:item.id,delta:item.arguments},{type:"response.function_call_arguments.done",output_index:0,item_id:item.id,arguments:item.arguments}]:[]),
 {type:"response.output_item.done",output_index:0,item},{type:"response.completed",response:{...identity,status:"completed",output:[item],usage:{input_tokens:10,output_tokens:2}}}]
 return new Response(events.map(e=>"data: "+JSON.stringify(e)+"\n\n").join(""),{headers:{"content-type":"text/event-stream"}})
}
const req=(input=[user])=>new Request(ENDPOINT,{method:"POST",headers:{authorization:"Bearer synthetic"},body:JSON.stringify({model,stream:true,store:false,input,tools:[read,skill,batch,{...read,name:"shell"}]})})
function fixture(call=toolCall,overrides={}){
 const sent=[],reservations=[],settlements=[]
 const gate=createAccountConversation({model,scope,deadline:Date.now()+30000,requestLimit:8,outputLimit:8192,
 reserve:n=>reservations.push(n),record:n=>settlements.push(n),send:async(url,init)=>{sent.push(JSON.parse(init.body));return response(sent.length===1?call:answer)},...overrides})
 return {gate,sent,reservations,settlements}
}
test("ordinary composer offers all authorized tools at once; executes only native verified call round",async()=>{
 const x=fixture();x.gate.admit(user.content)
 await (await x.gate.fetch(req())).text()
 assert.deepEqual(x.sent[0].tools.map(t=>t.name),["read","skill","run_read_batch"])
 assert(!JSON.stringify(x.sent[0]).includes("42"))
 await (await x.gate.fetch(req([user,toolCall,{type:"function_call_output",call_id:"call_1",output:"42"}]))).text()
 assert.equal(x.sent[1].input.at(-1).output,"42")
 assert.equal(x.gate.close().turns,1);assert.equal(x.gate.status().toolCalls,1)
 assert.deepEqual(x.reservations,[1,2]);assert.deepEqual(x.settlements,[1,2])
})
test("path, tool and altered call arguments cannot expand approved scope",async()=>{
 const x=fixture({...toolCall,arguments:'{"path":"other.txt"}'});x.gate.admit(user.content)
 await assert.rejects(x.gate.fetch(req()));assert.equal(x.sent.length,1)
 assert.equal(validateCall({name:"skill",args:{id:"unapproved"}},scope),false)
 assert.equal(validateCall({name:"run_read_batch",args:{code:"a".repeat(2049)}},scope),false)
 const y=fixture();y.gate.admit(user.content);await (await y.gate.fetch(req())).text()
 await assert.rejects(y.gate.fetch(req([user,{...toolCall,arguments:'{"path":"other.txt"}'},{type:"function_call_output",call_id:"call_1",output:"x"}])))
 assert.equal(y.sent.length,1)
})

test("optional workers do not consume the slots for a primary tool and result",async()=>{
 const x=fixture(toolCall,{delegate:true,requestLimit:3})
 const q="Compara dos alternativas independientes."
 const u={...user,content:q}
 x.gate.admit(q)
 await (await x.gate.fetch(req([u]))).text()
 await (await x.gate.fetch(req([u,toolCall,{type:"function_call_output",call_id:"call_1",output:"42"}]))).text()
 assert.equal(x.sent.length,2)
 assert.equal(x.gate.close().workers,0)
 assert.equal(x.gate.status().settledRequests,2)
})
