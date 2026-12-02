// N13 scope policy over OpenCode's existing one-use code service.
// Only the owner may issue/revoke. Never issue the native server password.
import {randomBytes, timingSafeEqual} from "node:crypto"
import {performance} from "node:perf_hooks"
const codePattern=/^[A-Za-z0-9_-]{22}$/
const tokenPattern=/^[A-Za-z0-9_-]{43}$/
function equal(a,b){
 if(typeof a!=="string"||typeof b!=="string")return false
 const x=Buffer.from(a),y=Buffer.from(b)
 return x.length===y.length&&timingSafeEqual(x,y)
}
const response=(data,status=200)=>Response.json(data,{status,headers:{
 "Cache-Control":"no-store","Referrer-Policy":"no-referrer","X-Content-Type-Options":"nosniff"}})
export function createPairScope({scope,seconds,issue,consume,active,clock=()=>performance.now()}){
 if(!["status-only","text-session"].includes(scope)||!Number.isSafeInteger(seconds)||seconds<1||seconds>1800)
  throw new Error("Invalid scoped pairing consent")
 const deadline=clock()+seconds*1000
 let code,viewer,epoch=0,issuing=false,redeeming=false,revoked=false
 const remaining=until=>Math.max(0,Math.floor((until-clock())/1000))
 function clearExpired(){
  if(code&&code.until<=clock())code=undefined
  if(viewer&&viewer.until<=clock())viewer=undefined
  if(deadline<=clock()){code=undefined;viewer=undefined}
 }
 function revoke(){
  epoch++;code=undefined;viewer=undefined;revoked=true
 }
 function authorize(token,channel){
  clearExpired()
  return !!viewer&&viewer.channel===channel&&tokenPattern.test(token??"")&&equal(viewer.token,token)
 }
 async function status(owner,token,channel){
  clearExpired()
  const generation=epoch
  if(!owner&&!authorize(token,channel))return response({error:"not paired"},401)
  let running
  try{running=await active()}catch{return response({error:"status unavailable"},503)}
  if(!owner&&(generation!==epoch||!authorize(token,channel)))return response({error:"revoked"},401)
  clearExpired()
  return response({scope,active:running===true,paired:!!viewer,pending:!!code,
   state:deadline<=clock()?"expired":revoked?"revoked":viewer?"paired":code?"awaiting-device":"idle",
   expires_in:remaining(deadline),code_expires_in:code?remaining(code.until):0,
   device_expires_in:viewer?remaining(viewer.until):0})
 }
 async function route(request,url,owner,channel="observer"){
  const connect=/^\/auth\/connect\/([A-Za-z0-9_-]{22})$/.exec(url.pathname)
  if(!(url.pathname==="/api/pair"||url.pathname.startsWith("/auth/connect/")||
    url.pathname==="/api/cli-open/pair/status"||url.pathname==="/api/cli-open/pair/revoke"))return undefined
  if(url.search)return response({error:"invalid request"},400)
  if(url.pathname==="/api/cli-open/pair/revoke"&&request.method==="POST"&&owner){
   revoke();return response({revoked:true})
  }
  clearExpired()
  if(url.pathname==="/api/cli-open/pair/status"&&request.method==="GET"){
   const auth=request.headers.get("authorization")
   // Preserve the previous local observer's Basic capability format as well as Bearer.
   let token=auth?.match(/^Bearer ([A-Za-z0-9_-]{43})$/)?.[1]
   if(!token&&channel==="observer"&&auth?.startsWith("Basic ")){
    const encoded=auth.slice(6)
    const decoded=Buffer.from(encoded,"base64").toString("utf8")
    if(Buffer.from(decoded).toString("base64")===encoded)
     token=decoded.match(/^opencode:([A-Za-z0-9_-]{43})$/)?.[1]
   }
   return status(owner,token,channel)
  }
  if(deadline<=clock())return response({error:"pairing expired"},403)
  if(url.pathname==="/api/pair"&&request.method==="POST"&&owner){
   if(issuing||redeeming)return response({error:"pairing busy"},409)
   issuing=true;revoke();const generation=epoch
   try{
    const result=await issue()
    if(generation!==epoch||deadline<=clock()||!codePattern.test(result?.code??"")||
       !Number.isFinite(result.expires_in)||result.expires_in<=0)
     return response({error:"pair issue unavailable"},503)
    code={value:result.code,until:Math.min(deadline,clock()+Math.min(60,result.expires_in)*1000)}
    revoked=false
    return response({code:code.value,expires_in:remaining(code.until)})
   }catch{return response({error:"pair issue unavailable"},503)}
   finally{issuing=false}
  }
  if(connect&&request.method==="GET"){
   // Bind the code to the approved channel at issuance, not at redemption.
   if(channel!==(scope==="text-session"?"mobile":"observer"))return response({error:"wrong pairing scope"},403)
   if(!code||issuing||redeeming||!equal(connect[1],code.value))return response({error:"invalid or expired code"},401)
   const current=code,generation=epoch
   code=undefined;redeeming=true
   try{
    if(!await consume(current.value)||generation!==epoch||deadline<=clock()||
       current.until<=clock()||viewer)return response({error:"expired or revoked"},401)
    const token=randomBytes(32).toString("base64url")
    viewer={token,channel,until:Math.min(deadline,clock()+(channel==="mobile"?600000:120000))}
    return response({token,scope,expires_in:remaining(viewer.until)})
   }catch{return response({error:"pair redemption unavailable"},503)}
   finally{redeeming=false}
  }
  return response({error:"scoped pairing denied"},403)
 }
 function lease(token,channel){
  if(!authorize(token,channel))return null
  return remaining(viewer.until)
 }
 return {route,authorize,revoke,status,lease}
}
