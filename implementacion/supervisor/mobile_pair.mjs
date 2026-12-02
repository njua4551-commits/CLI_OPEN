// A narrow browser companion, not a proxy for the native SDK or owner API.
import {randomBytes} from "node:crypto"
const tokenPattern=/^[A-Za-z0-9_-]{43}$/
const codePattern=/^[A-Za-z0-9_-]{22}$/
const headers={"cache-control":"no-store","referrer-policy":"no-referrer",
  "x-content-type-options":"nosniff","x-frame-options":"DENY"}
const json=(value,status=200)=>Response.json(value,{status,headers})
function page(){
 const nonce=randomBytes(18).toString("base64")
 const html='<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'+
 '<title>CLI_OPEN móvil</title><style nonce="'+nonce+'">body{font:16px system-ui;max-width:700px;margin:auto;padding:20px;background:#121212;color:#eee}input,textarea,button{font:inherit;padding:12px;margin:6px 0;box-sizing:border-box;width:100%;border-radius:8px}pre{white-space:pre-wrap;overflow-wrap:anywhere;border:1px solid #555;padding:12px;border-radius:8px}button{cursor:pointer}textarea{min-height:85px}</style>'+
 '<h1>CLI_OPEN móvil</h1><p id="status">Sin conexión</p><section id="pair"><label>Código de un solo uso<input id="code" autocomplete="off"></label><button id="connect">Conectar</button></section>'+
 '<section id="chat" hidden><div id="history"></div><textarea id="prompt" maxlength="4096" aria-label="Mensaje"></textarea><button id="send">Enviar mensaje</button><button id="stop">Interrumpir respuesta</button><button id="refresh">Actualizar</button><button id="leave">Desconectar</button></section>'+
 '<script nonce="'+nonce+'">let token="",timer;const $=id=>document.getElementById(id);const match=location.pathname.match(/^\\/auth\\/connect\\/([A-Za-z0-9_-]{22})$/);if(match){$("code").value=match[1];history.replaceState(null,"","/")}\n'+
 'async function api(path,data){const h={};if(token)h.authorization="Bearer "+token;if(data!==undefined)h["content-type"]="application/json";const r=await fetch(path,{method:data===undefined?"GET":"POST",headers:h,body:data===undefined?undefined:JSON.stringify(data),cache:"no-store",credentials:"omit"});if(!r.ok)throw Error("Solicitud rechazada ("+r.status+")");return r.json()}\n'+
 'function disconnect(){token="";clearInterval(timer);$("chat").hidden=true;$("pair").hidden=false;$("history").replaceChildren();$("prompt").value="";$("status").textContent="Sin conexión"}\n'+
 'async function refresh(){if(!token)return;try{const r=await api("/snapshot");$("status").textContent=r.active?"Procesando":"Conectado";$("send").disabled=r.active;const rows=r.messages.map(m=>{const el=document.createElement("pre");el.textContent=(m.role==="user"?"Tú":"IA")+"\\n"+m.text;return el});$("history").replaceChildren(...rows)}catch(e){disconnect();$("status").textContent=e.message}}\n'+
 '$("connect").onclick=async()=>{try{const r=await api("/connect",{code:$("code").value.trim()});token=r.token;$("code").value="";$("pair").hidden=true;$("chat").hidden=false;await refresh();clearInterval(timer);timer=setInterval(refresh,2500)}catch(e){$("status").textContent=e.message}};'+
 '$("send").onclick=async()=>{const text=$("prompt").value.trim();if(!text||!token)return;$("send").disabled=true;try{await api("/prompt",{text});$("prompt").value="";await refresh()}catch(e){$("status").textContent=e.message;$("send").disabled=false}};'+
 '$("stop").onclick=async()=>{try{await api("/interrupt",{});await refresh()}catch(e){$("status").textContent=e.message}};$("refresh").onclick=refresh;$("leave").onclick=async()=>{try{await api("/disconnect",{})}catch(e){$("status").textContent=e.message}finally{disconnect()}};</script></html>'
 return new Response(html,{headers:{...headers,"content-type":"text/html; charset=utf-8",
   "content-security-policy":"default-src 'none'; script-src 'nonce-"+nonce+"'; style-src 'nonce-"+nonce+"'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"}})
}
export function createMobileHandler({origin,redeem,authorize,snapshot,submit,interrupt,status,disconnect,clock=Date.now}){
 let attemptWindow=0,attempts=0,mutating=false
 return async request=>{
  try{
   const url=new URL(request.url),expected=origin()
   if(!expected||url.origin!==expected||url.search)return json({error:"unavailable"},403)
   const source=request.headers.get("origin")
   if(source&&source!==expected)return json({error:"origin"},403)
   if(request.method==="GET"&&(url.pathname==="/"||/^\/auth\/connect\/[A-Za-z0-9_-]{22}$/.test(url.pathname)))return page()
   if(request.method==="POST"&&source!==expected)return json({error:"origin required"},403)
   if(request.method==="POST"&&url.pathname==="/connect"){
    if(clock()-attemptWindow>=60000){attemptWindow=clock();attempts=0}
    if(++attempts>12)return json({error:"rate limit"},429)
    const data=await readBody(request)
    if(Object.keys(data).length!==1||!codePattern.test(data.code??""))return json({error:"invalid code"},400)
    const result=await redeem(data.code)
    if(!result.ok)return json({error:"expired or invalid code"},401)
    const value=await result.json()
    if(!tokenPattern.test(value.token??"")||value.scope!=="text-session")return json({error:"pairing unavailable"},403)
    return json({token:value.token,expires_in:value.expires_in})
   }
   const token=request.headers.get("authorization")?.match(/^Bearer ([A-Za-z0-9_-]{43})$/)?.[1]
   if(!token||!authorize(token))return json({error:"not paired"},401)
   if(request.method==="GET"&&url.pathname==="/status"&&status)return status(token)
   if(request.method==="POST"&&url.pathname==="/disconnect"&&disconnect){
    const data=await readBody(request)
    if(Object.keys(data).length||!authorize(token))return json({error:"revoked"},401)
    disconnect()
    return json({revoked:true})
   }
   if(request.method==="GET"&&url.pathname==="/snapshot"){
    const result=await snapshot()
    return authorize(token)?json(result):json({error:"revoked"},401)
   }
   if(request.method==="POST"&&["/prompt","/interrupt"].includes(url.pathname)){
    if(mutating)return json({error:"busy"},409)
    mutating=true
    try{
     const data=await readBody(request)
     if(!authorize(token))return json({error:"revoked"},401)
     if(url.pathname==="/prompt"){
      if(Object.keys(data).length!==1||typeof data.text!=="string"||!data.text.trim()||
        Buffer.byteLength(data.text)>4096)return json({error:"invalid text"},400)
      if(!await submit(data.text))return json({error:"not admitted"},409)
     }else{
      if(Object.keys(data).length||!await interrupt())return json({error:"not admitted"},409)
     }
     return json({accepted:true})
    }finally{mutating=false}
   }
   return json({error:"unavailable"},404)
  }catch{return json({error:"invalid or unavailable"},400)}
 }
}
async function readBody(request){
 if(request.headers.get("content-type")?.split(";")[0]!=="application/json"||!request.body)throw Error("body")
 const reader=request.body.getReader(),chunks=[]
 let size=0
 try{for(;;){const part=await reader.read();if(part.done)break
  size+=part.value.byteLength;if(size>8192)throw Error("size");chunks.push(Buffer.from(part.value))}
  const value=JSON.parse(Buffer.concat(chunks,size).toString("utf8"))
  if(!value||typeof value!=="object"||Array.isArray(value))throw Error("shape")
  return value
 }finally{await reader.cancel().catch(()=>{});reader.releaseLock()}
}
