import {test} from "node:test"
import assert from "node:assert/strict"
import {createMobileHandler,mobileBudget} from "../implementacion/supervisor/mobile_pair.mjs"
const origin="https://192.168.1.2:4321",token="a".repeat(43),code="b".repeat(22)
function fixture(overrides={}){
 let paired=false,used=false,stops=0;const prompts=[]
 const handler=createMobileHandler({origin:()=>origin,authorize:t=>paired&&t===token,
  redeem:async c=>{if(used||c!==code)return new Response(null,{status:401});used=true;paired=true
   return Response.json({token,scope:"text-session",expires_in:60})},
  snapshot:async()=>({active:false,messages:[{role:"assistant",text:"<script>literal</script>"}]}),
  submit:async text=>{prompts.push(text);return true},interrupt:async()=>{stops++;return true},...overrides})
 const call=(path,{method="GET",data,auth=false,from=origin}={})=>handler(new Request(origin+path,{
  method,headers:{origin:from,...(auth?{authorization:"Bearer "+token}:{}),...(data!==undefined?{"content-type":"application/json"}:{})},
  body:data===undefined?undefined:JSON.stringify(data)}))
 return {call,prompts,stops:()=>stops,revoke:()=>{paired=false}}
}
test("paired browser has only text session operations; revocation applies immediately",async()=>{
 const f=fixture()
 assert.equal((await f.call("/snapshot")).status,401)
 assert.equal((await f.call("/connect",{method:"POST",data:{code}})).status,200)
 assert.equal((await f.call("/connect",{method:"POST",data:{code}})).status,401)
 assert.equal((await f.call("/prompt",{method:"POST",data:{text:"Hola"},auth:true})).status,200)
 assert.deepEqual(f.prompts,["Hola"])
 assert.equal((await f.call("/interrupt",{method:"POST",data:{},auth:true})).status,200)
 assert.equal(f.stops(),1)
 assert.equal((await f.call("/api/config",{auth:true})).status,404)
 assert.equal((await f.call("/prompt",{method:"POST",data:{text:"x",path:"/etc"},auth:true})).status,400)
 f.revoke();assert.equal((await f.call("/snapshot",{auth:true})).status,401)
})
test("browser page is private, cross-origin and unknown operations are rejected",async()=>{
 const f=fixture()
 const page=await f.call("/auth/connect/"+code)
 assert.equal(page.status,200);assert.equal(page.headers.get("cache-control"),"no-store")
 assert(page.headers.get("content-security-policy").includes("frame-ancestors 'none'"))
 assert((await page.text()).includes("textContent"))
 assert.equal((await f.call("/connect",{method:"POST",data:{code},from:"https://wrong.example"})).status,403)
 assert.equal((await f.call("/api/pair",{method:"POST",data:{}})).status,401)
})

test("mobile snapshot projects only bounded text and explicit numeric observations",async()=>{
 const budget=mobileBudget({version:1,scope:"text",state:"active",expires:100,
  requests:[2,4],output_charged:[12,20],output_measured:7,output_held:5,
  secret:"owner-password"},"local",0)
 const f=fixture({lease:()=>47,snapshot:async()=>({active:false,
  messages:[{role:"assistant",text:"ok",secret:"hidden"},{role:"tool",text:"hidden"}],
  budget:{...budget,secret:"hidden"},credentials:"hidden"})})
 await f.call("/connect",{method:"POST",data:{code}})
 const r=await f.call("/snapshot",{auth:true});assert.equal(r.status,200)
 const v=await r.json()
 assert.deepEqual(v,{active:false,messages:[{role:"assistant",text:"ok"}],budget,expires_in:47})
 assert(!JSON.stringify(v).includes("hidden"))
 assert.equal(mobileBudget({version:1,scope:"text",state:"active",expires:100,
  requests:[2,1],output_charged:[12,20],output_measured:7,output_held:5},"local"),null)
 const a=mobileBudget({requests:4,requestLimit:4,settledRequests:4,outputReported:21,outputLimit:20,
  inputReported:80,workers:1,blocked:false,closed:false,pending:false,verifiedPending:false,
  tools:["private-tool"],model:"private-model"},"account")
 assert.equal(a.state,"exhausted");assert.deepEqual(a.output,[21,20]);assert.equal(a.outputPolicy,"reported-stop-threshold")
 assert(!JSON.stringify(a).includes("private"))
})
test("revocation while snapshot is in flight cannot publish data",async()=>{
 let finish
 const f=fixture({snapshot:()=>new Promise(resolve=>{finish=resolve})})
 await f.call("/connect",{method:"POST",data:{code}})
 const pending=f.call("/snapshot",{auth:true})
 f.revoke();finish({active:false,messages:[{role:"assistant",text:"not disclosed"}]})
 assert.equal((await pending).status,401)
})
test("browser reconnect remains read-only and never persists a capability",async()=>{
 const html=await (await fixture().call("/")).text()
 assert(html.includes("setInterval(refresh,2500)"))
 assert(html.includes("no se reenviará automáticamente"))
 assert(!html.includes("localStorage"));assert(!html.includes("sessionStorage"))
 assert(html.includes('api("/snapshot",undefined,credential)'))
})
