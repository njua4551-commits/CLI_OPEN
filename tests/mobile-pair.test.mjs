import {test} from "node:test"
import assert from "node:assert/strict"
import {createMobileHandler} from "../implementacion/supervisor/mobile_pair.mjs"
const origin="https://192.168.1.2:4321",token="a".repeat(43),code="b".repeat(22)
function fixture(){
 let paired=false,used=false,stops=0;const prompts=[]
 const handler=createMobileHandler({origin:()=>origin,authorize:t=>paired&&t===token,
  redeem:async c=>{if(used||c!==code)return new Response(null,{status:401});used=true;paired=true
   return Response.json({token,scope:"text-session",expires_in:60})},
  snapshot:async()=>({active:false,messages:[{role:"assistant",text:"<script>literal</script>"}]}),
  submit:async text=>{prompts.push(text);return true},interrupt:async()=>{stops++;return true}})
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
