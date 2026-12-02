// A narrow browser companion, not a proxy for the native SDK or owner API.
import {randomBytes} from "node:crypto"
const tokenPattern=/^[A-Za-z0-9_-]{43}$/
const codePattern=/^[A-Za-z0-9_-]{22}$/
const headers={"cache-control":"no-store","referrer-policy":"no-referrer",
  "x-content-type-options":"nosniff","x-frame-options":"DENY"}
const json=(value,status=200)=>Response.json(value,{status,headers})
const count=value=>Number.isSafeInteger(value)&&value>=0&&value<=Number.MAX_SAFE_INTEGER
const pair=value=>Array.isArray(value)&&value.length===2&&value.every(count)&&value[0]<=value[1]
const states=new Set(["active","pending","blocked","exhausted","expired","closed","unknown"])
// Only numeric budget observations; never relay native status records or identifiers.
export function mobileBudget(value,kind,now=Date.now()){
 if(!value||typeof value!=="object")return null
 if(kind==="local"){
  if(value.version!==1||value.scope!=="text"||!states.has(value.state)||
     !Number.isFinite(value.expires)||!pair(value.requests)||!pair(value.output_charged)||
     !count(value.output_measured)||!count(value.output_held)||
     value.output_measured+value.output_held!==value.output_charged[0])return null
  return {kind:"local",state:now/1000>=value.expires?"expired":value.state,
   requests:[...value.requests],output:[...value.output_charged],
   outputReported:value.output_measured,outputHeld:value.output_held,inputReported:null,
   completedWorkers:null,outputPolicy:"reserved-and-reported"}
 }
 if(kind==="account"){
  if(![value.requests,value.requestLimit,value.outputReported,value.outputLimit,value.inputReported,
    value.settledRequests,value.workers].every(count)||value.requests>value.requestLimit||
    value.settledRequests>value.requests||
    ![value.blocked,value.closed,value.pending,value.verifiedPending].every(v=>typeof v==="boolean"))return null
  const state=value.closed?"closed":value.blocked?"blocked":
    value.requests>=value.requestLimit||value.outputReported>=value.outputLimit?"exhausted":
    value.pending&&!value.verifiedPending?"pending":"active"
  return {kind:"account",state,requests:[value.requests,value.requestLimit],
    output:[value.outputReported,value.outputLimit],outputReported:value.outputReported,
    outputHeld:null,inputReported:value.inputReported,completedWorkers:value.workers,
    outputPolicy:"reported-stop-threshold"}
 }
 return null
}
function safeBudget(value){
 if(!value||!["local","account"].includes(value.kind)||!states.has(value.state)||
    !pair(value.requests)||!Array.isArray(value.output)||value.output.length!==2||
    !value.output.every(count)||!count(value.outputReported)||
    ![value.outputHeld,value.inputReported,value.completedWorkers].every(v=>v===null||count(v)))return null
 if(value.kind==="local"&&(value.outputPolicy!=="reserved-and-reported"||
    !pair(value.output)||!count(value.outputHeld)||value.outputReported+value.outputHeld!==value.output[0]||
    value.inputReported!==null||value.completedWorkers!==null))return null
 if(value.kind==="account"&&(value.outputPolicy!=="reported-stop-threshold"||
    value.output[0]!==value.outputReported||value.outputHeld!==null||
    !count(value.inputReported)||!count(value.completedWorkers)))return null
 return {kind:value.kind,state:value.state,requests:[...value.requests],output:[...value.output],
   outputReported:value.outputReported,outputHeld:value.outputHeld,inputReported:value.inputReported,
   completedWorkers:value.completedWorkers,outputPolicy:value.outputPolicy}
}
function safeSnapshot(value,expires){
 if(typeof value?.active!=="boolean"||!Array.isArray(value.messages))throw Error("snapshot")
 const messages=value.messages.slice(-20).flatMap(m=>
   ["user","assistant"].includes(m?.role)&&typeof m.text==="string"?
     [{role:m.role,text:m.text.slice(0,4096)}]:[])
 return {active:value.active,messages,budget:safeBudget(value.budget),
   expires_in:count(expires)&&expires<=1800?expires:null}
}
function page(){
 const nonce=randomBytes(18).toString("base64")
 const html='<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'+
 '<title>CLI_OPEN móvil</title><style nonce="'+nonce+'">body{font:16px system-ui;max-width:700px;margin:auto;padding:20px;background:#121212;color:#eee}input,textarea,button{font:inherit;padding:12px;margin:6px 0;box-sizing:border-box;width:100%;border-radius:8px}pre{white-space:pre-wrap;overflow-wrap:anywhere;border:1px solid #555;padding:12px;border-radius:8px}button{cursor:pointer}textarea{min-height:85px}</style>'+
 '<h1>CLI_OPEN móvil</h1><p id="status">Sin conexión</p><section id="pair"><label>Código de un solo uso<input id="code" autocomplete="off"></label><button id="connect">Conectar</button></section>'+
 '<section id="chat" hidden><p id="lease"></p><pre id="budget">Presupuesto no disponible</pre><p id="notice" role="status" aria-live="polite"></p><div id="history"></div><textarea id="prompt" maxlength="4096" aria-label="Mensaje"></textarea><button id="send">Enviar mensaje</button><button id="stop">Interrumpir respuesta</button><button id="refresh">Actualizar</button><button id="leave">Desconectar</button></section>'+
 '<script nonce="'+nonce+'">'+
 "let token=\"\",timer,epoch=0,refreshing=false,mutating=false,previousActive=null;\nconst $=id=>document.getElementById(id);\nconst match=location.pathname.match(/^\\/auth\\/connect\\/([A-Za-z0-9_-]{22})$/);\nif(match){$(\"code\").value=match[1];history.replaceState(null,\"\",\"/\")}\nasync function api(path,data,credential=token){\n const h={};if(credential)h.authorization=\"Bearer \"+credential;\n if(data!==undefined)h[\"content-type\"]=\"application/json\";\n const r=await fetch(path,{method:data===undefined?\"GET\":\"POST\",headers:h,\n body:data===undefined?undefined:JSON.stringify(data),cache:\"no-store\",credentials:\"omit\",signal:AbortSignal.timeout(8000)});\n if(!r.ok){const e=Error(\"Solicitud rechazada (\"+r.status+\")\");e.status=r.status;throw e}\n return r.json()\n}\nfunction disconnect(){epoch++;token=\"\";clearInterval(timer);refreshing=false;mutating=false;previousActive=null;\n $(\"chat\").hidden=true;$(\"pair\").hidden=false;$(\"history\").replaceChildren();$(\"prompt\").value=\"\";\n $(\"lease\").textContent=\"\";$(\"budget\").textContent=\"Presupuesto no disponible\";$(\"notice\").textContent=\"\";\n $(\"status\").textContent=\"Sin conexión\";$(\"connect\").disabled=false}\nfunction renderBudget(b){if(!b)return \"Presupuesto no disponible\";\n const lines=[\"Estado del presupuesto: \"+b.state,\"Solicitudes: \"+b.requests.join(\" / \"),\n  \"Salida: \"+b.output.join(\" / \")+\" (\"+(b.outputPolicy===\"reported-stop-threshold\"?\"umbral de parada, no límite duro\":\"reportada + reservada\")+\")\"];\n if(b.outputHeld!==null)lines.push(\"Salida reportada: \"+b.outputReported+\" · reservada: \"+b.outputHeld);\n if(b.inputReported!==null)lines.push(\"Entrada reportada: \"+b.inputReported);\n if(b.completedWorkers!==null)lines.push(\"Trabajadores auxiliares completados: \"+b.completedWorkers+\" (no activos)\");\n return lines.join(\"\\n\")\n}\nasync function refresh(){\n if(!token||refreshing||mutating)return;\n refreshing=true;const generation=epoch,credential=token;\n try{\n  const r=await api(\"/snapshot\",undefined,credential);if(generation!==epoch)return;\n  $(\"status\").textContent=r.active?\"Procesando\":\"Conectado · sesión inactiva\";\n  $(\"lease\").textContent=r.expires_in===null?\"Vigencia no disponible\":\"Acceso restante: \"+r.expires_in+\" s\";\n  $(\"budget\").textContent=renderBudget(r.budget);\n  if(previousActive===true&&!r.active)$(\"notice\").textContent=\"La sesión ha dejado de procesar. Revisa el resultado; esto no confirma éxito.\";\n  previousActive=r.active;\n  $(\"send\").disabled=r.active||mutating;$(\"stop\").disabled=!r.active||mutating;\n  const rows=r.messages.map(m=>{const el=document.createElement(\"pre\");el.textContent=(m.role===\"user\"?\"Tú\":\"IA\")+\"\\n\"+m.text;return el});\n  $(\"history\").replaceChildren(...rows)\n }catch(e){if(generation!==epoch)return;\n  if(e.status===401||e.status===403){disconnect();$(\"status\").textContent=\"Acceso vencido o revocado. Empareja de nuevo.\"}\n  else{$(\"status\").textContent=\"Conexión interrumpida; intentando recuperar solo el estado.\";$(\"send\").disabled=true;$(\"stop\").disabled=true;\n   $(\"lease\").textContent=\"Vigencia no confirmada\";$(\"budget\").textContent=\"Presupuesto no disponible\"}\n }finally{if(generation===epoch)refreshing=false}\n}\n$(\"connect\").onclick=async()=>{if($(\"connect\").disabled)return;$(\"connect\").disabled=true;\n const generation=++epoch;try{const r=await api(\"/connect\",{code:$(\"code\").value.trim()},\"\");if(generation!==epoch)return;\n token=r.token;$(\"code\").value=\"\";$(\"pair\").hidden=true;$(\"chat\").hidden=false;\n $(\"send\").disabled=true;$(\"stop\").disabled=true;await refresh();\n if(generation===epoch&&token){clearInterval(timer);timer=setInterval(refresh,2500)}\n }catch(e){if(generation===epoch)$(\"status\").textContent=e.message}\n finally{if(generation===epoch)$(\"connect\").disabled=false}}\nasync function mutate(path,data){if(!token||mutating||refreshing)return;\n mutating=true;const generation=epoch,credential=token;$(\"send\").disabled=true;$(\"stop\").disabled=true;\n try{await api(path,data,credential);if(generation!==epoch)return;\n if(path===\"/prompt\")$(\"prompt\").value=\"\";\n $(\"notice\").textContent=path===\"/prompt\"?\"Mensaje admitido.\":\"Interrupción solicitada.\"\n }catch(e){if(generation!==epoch)return;\n if(e.status===401||e.status===403){disconnect();$(\"status\").textContent=\"Acceso vencido o revocado.\";return}\n $(\"notice\").textContent=\"Resultado de la solicitud no confirmado. Comprueba el historial; no se reenviará automáticamente.\"\n }finally{if(generation===epoch){mutating=false;await refresh()}}}\n$(\"send\").onclick=()=>{const text=$(\"prompt\").value.trim();if(text)void mutate(\"/prompt\",{text})};\n$(\"stop\").onclick=()=>void mutate(\"/interrupt\",{});\n$(\"refresh\").onclick=refresh;\n$(\"leave\").onclick=async()=>{const credential=token;disconnect();try{await api(\"/disconnect\",{},credential)}\n catch{$(\"status\").textContent=\"Desconectado localmente; revocación remota no confirmada. Revoca desde el equipo propietario.\"}};"+
 '</script></html>'
 return new Response(html,{headers:{...headers,"content-type":"text/html; charset=utf-8",
   "content-security-policy":"default-src 'none'; script-src 'nonce-"+nonce+"'; style-src 'nonce-"+nonce+"'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"}})
}
export function createMobileHandler({origin,redeem,authorize,snapshot,submit,interrupt,status,disconnect,lease,clock=Date.now}){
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
    if(!authorize(token))return json({error:"revoked"},401)
    const expires=lease?lease(token):null
    if(lease&&expires===null)return json({error:"revoked"},401)
    return json(safeSnapshot(result,expires))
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
