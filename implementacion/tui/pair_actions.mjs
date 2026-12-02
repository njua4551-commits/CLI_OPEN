// Owner-only actions for the existing supervised native Pair Device dialog.
// The native lease is already supplied to the TUI; never persist or return it.
export async function pairRequest(config,method,fetcher=fetch,password=process.env.OPENCODE_PASSWORD){
 if(!config||!["status-only","text-session"].includes(config.scope)||
    !Number.isSafeInteger(config.port)||config.port<1||config.port>65535||
    typeof password!=="string"||!/^[A-Za-z0-9_-]{43}$/.test(password)||
    !["status","revoke"].includes(method))throw Error("Scoped pairing unavailable")
 const url="http://127.0.0.1:"+config.port+"/api/cli-open/pair/"+method
 const result=await fetcher(url,{method:method==="status"?"GET":"POST",
   headers:{authorization:"Basic "+Buffer.from("opencode:"+password).toString("base64")},
   redirect:"error",cache:"no-store",signal:AbortSignal.timeout(3000)})
 if(!result.ok)throw Error("Scoped pairing unavailable")
 const value=await result.json()
 if(method==="revoke"){
  if(value?.revoked!==true)throw Error("Revocation not confirmed")
  return {revoked:true}
 }
 if(value?.scope!==config.scope||!["idle","awaiting-device","paired","expired","revoked"].includes(value.state)||
    ![value.active,value.paired,value.pending].every(x=>typeof x==="boolean")||
    ![value.expires_in,value.code_expires_in,value.device_expires_in].every(x=>Number.isSafeInteger(x)&&x>=0&&x<=1800))
  throw Error("Invalid pair status")
 return {scope:value.scope,state:value.state,active:value.active,paired:value.paired,pending:value.pending,
   expires_in:value.expires_in,code_expires_in:value.code_expires_in,device_expires_in:value.device_expires_in}
}
export function pairActions(context){
 const config=context.options.nativeSession?.pair
 if(!config)return []
 const toast=message=>context.ui.toast.show({title:"CLI_OPEN Pair Device",message})
 return [
  {id:"cli-open.pair-status",title:"CLI_OPEN Pair Device status",group:"CLI_OPEN",palette:true,
   slash:{name:"cli-open-pair-status"},run:async()=>{
    try{
     const v=await pairRequest(config,"status")
     await context.ui.dialog.alert({title:"Pair Device supervision",
       message:"Scope: "+v.scope+"\nState: "+v.state+"\nSession active: "+v.active+
       "\nConsent remaining: "+v.expires_in+" s\nCode remaining: "+v.code_expires_in+
       " s\nDevice remaining: "+v.device_expires_in+" s"})
    }catch{toast("Pair status unavailable")}
   }},
  {id:"cli-open.pair-revoke",title:"CLI_OPEN revoke paired device",group:"CLI_OPEN",palette:true,
   slash:{name:"cli-open-pair-revoke"},run:async()=>{
    try{
     if(await context.ui.dialog.confirm({title:"Revoke Pair Device",message:"Invalidate the outstanding pairing code and device access? This does not cancel admitted work."})!==true)return
     await pairRequest(config,"revoke");toast("Pairing access revoked")
    }catch{toast("Revocation not confirmed")}
   }},
 ]
}
