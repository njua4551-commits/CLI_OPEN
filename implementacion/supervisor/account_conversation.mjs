// Multi-turn account transport for the one owned native session. No file,
// shell, MCP, remote host selection or model-driven authority expansion.
import { ENDPOINT, normalizeConversationBody, oneShot } from "./chatgpt_text_transport.mjs"
import {createAccountToolTurn,toolNames} from "./account_tool_turn.mjs"
import {scopeNativeTools} from "./responses_tool_guard.mjs"

export function shouldDelegate(text) {
  return /\b(?:delega|delegar|delegate|audita|audit|compara|compare|contrasta|contrast|arquitectura|architecture)\b/iu.test(text)
    && (Buffer.byteLength(text)>=100 || /\b(?:independientes?|independent|dos|two|alternativas?|alternatives)\b/iu.test(text))
}
const deny=()=>{throw new Error("Account conversation policy denied")}
const verified=gate=>gate?.state.completed===true&&gate.state.metrics.replay==="complete"&&
  gate.state.metrics.validation==="complete"&&gate.state.metrics.receivedBytes===gate.state.metrics.replayedBytes&&
  Number.isSafeInteger(gate.state.usage?.output)&&gate.state.usage.output>=0&&
  Number.isSafeInteger(gate.state.usage?.input)&&gate.state.usage.input>=0
export function createAccountConversation({model,deadline,requestLimit,outputLimit,delegate=false,reserve,record,
    spoolDirectory,scope={files:[],skills:[]},contextFor,saveNote,send=globalThis.fetch,
    requireNativeConfirmation=false}) {
  if(!Number.isSafeInteger(requestLimit)||requestLimit<1||requestLimit>16||
     !Number.isSafeInteger(outputLimit)||outputLimit<512||outputLimit>32768||
     !Number.isFinite(deadline)||typeof reserve!=="function"||typeof record!=="function"||
     (requireNativeConfirmation&&(delegate||toolNames(scope).length))) deny()
  const history=[]
  let current,requests=0,settledRequests=0,output=0,input=0,workers=0,toolCalls=0,failed=false,closed=false,busy=false
  function status(){
    // A fully verified text replay can be displayed before the next turn
    // settles it. Never count it as a second reservation or billable usage.
    const pendingUsage=current&&!current.settled&&verified(current.gate)?current.gate.state.usage:null
    return {requests,settledRequests,requestLimit,outputReported:output+(pendingUsage?.output??0),
      outputLimit,inputReported:input+(pendingUsage?.input??0),verifiedPending:Boolean(pendingUsage),
      workers,turns:history.length,tools:toolNames(scope),toolCalls,blocked:failed,
      pending:Boolean(current&&!current.settled),closed,strict_output_token_cap:false,
      nativeConfirmationRequired:requireNativeConfirmation,
      nativeConfirmedTurns:requireNativeConfirmation?history.length:0,
      nativeConfirmationPending:Boolean(requireNativeConfirmation&&current&&!current.settled&&!current.nativeConfirmed)}
  }
  function remaining(slots=1){return requests+slots<=requestLimit&&output<outputLimit&&Date.now()<deadline&&!failed&&!closed}
  const boundedSend=kind=>async(url,init)=>{
    if(url!==ENDPOINT||!remaining()) deny()
    reserve(requests+1,{kind})
    requests++
    return send(url,init)
  }
  function settle(gate,kind){
    if(!verified(gate)) {failed=true;deny()}
    output+=gate.state.usage.output;input+=gate.state.usage.input
    record(requests,{kind,input:gate.state.usage.input,output:gate.state.usage.output,verified:true,
      ...(requireNativeConfirmation&&kind==="primary"?{nativeConfirmed:true}:{})})
    settledRequests++
    if(kind==="worker")workers++
  }
  // Verified replay is necessary but not sufficient for the text-only
  // native candidate. Reconcile actual native outcome and newest turn.
  function confirmNative(outcome,messages){
    if(!requireNativeConfirmation||!current||current.settled)return
    if(failed||busy||outcome!=="succeeded"||!verified(current.gate)||!Array.isArray(messages)){
      failed=true;deny()
    }
    const turn=[]
    let user
    for(const item of messages){
      if(item?.type==="user"){user=item;break}
      if(item?.type==="assistant")turn.push(item)
    }
    const content=turn[0]?.content
    if(user?.text!==current.prompt||turn.length!==1||!Array.isArray(content)||
       content.some(part=>!["text","reasoning"].includes(part?.type))||
       content.filter(part=>part.type==="text").map(part=>part.text).join("")!==current.gate.state.answer){
      failed=true;deny()
    }
    current.nativeConfirmed=true
  }
  function finish(){
    if(!current||current.settled)return
    if(requireNativeConfirmation&&!current.nativeConfirmed){failed=true;deny()}
    if(current.toolTurn){
      const state=current.toolTurn.status()
      if(!state.complete||state.failed||state.replay!=="complete"){failed=true;deny()}
      history.push({user:current.prompt,answer:state.answer})
      current.toolTurn.close()
    }else{
      if(!current.gate||!verified(current.gate)){failed=true;deny()}
      settle(current.gate,"primary")
      history.push({user:current.prompt,answer:current.gate.state.answer})
      current.gate.close()
    }
    current.settled=true
    if(saveNote)try{saveNote(current.prompt)}catch{/* local note failure never retries inference */}
  }
  function admit(prompt){
    if(busy||failed||closed||typeof prompt!=="string"||!prompt.trim()||Buffer.byteLength(prompt)>4096)deny()
    if(current&&!current.settled)finish()
    if(!remaining())deny()
    let context
    if(contextFor)try{context=contextFor(prompt)}catch{/* optional local context unavailable */}
    current={prompt,context,dispatched:false,settled:false,gate:undefined}
  }
  async function readNative(request){
    if(!request.body)deny()
    const reader=request.body.getReader(), chunks=[]
    let size=0
    const signal=AbortSignal.any([request.signal,AbortSignal.timeout(Math.max(1,deadline-Date.now()))])
    const cancel=()=>{void reader.cancel().catch(()=>{})}
    signal.addEventListener("abort",cancel,{once:true})
    try{
      for(;;){
        signal.throwIfAborted()
        const part=await reader.read()
        if(part.done)break
        size+=part.value.byteLength
        if(size>128*1024)deny()
        chunks.push(Buffer.from(part.value))
      }
      signal.throwIfAborted()
      return JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(Buffer.concat(chunks,size)))
    }finally{signal.removeEventListener("abort",cancel);await reader.cancel().catch(()=>{});reader.releaseLock()}
  }
  async function fetch(inputRequest,init){
    if(busy||!current||(current.dispatched&&!current.toolTurn)||!remaining())deny()
    const request=new Request(inputRequest,init)
    if(request.url!==ENDPOINT||request.method!=="POST"||
       !request.headers.get("authorization")?.startsWith("Bearer ")||request.headers.has("content-encoding"))deny()
    busy=true;current.dispatched=true
    try{
      const body=await readNative(request)
      const prompt=current.prompt
      if(current.toolTurn)return await current.toolTurn.fetch(request,body)
      const scoped=scopeNativeTools(body,new Set(toolNames(scope)))
      const textBody={...scoped,tools:[],tool_choice:"none",input:scoped.input.filter(x=>["message","reasoning"].includes(x?.type))}
      normalizeConversationBody(textBody,model,prompt,{history})
      const observations=[]
      // Only text workers on the same selected provider. Two independent
      // bounded perspectives, no shell/file tools, no recursive delegation.
      // Keep the primary tool round and its result round available. Prefer
      // answering over optional workers when the account budget is small.
      const primarySlots=toolNames(scope).length?2:1
      if(delegate&&shouldDelegate(prompt)&&!/(?:no (?:deleges|realices|uses|hagas)|sin (?:delegar|llamadas adicionales)|no additional calls)/iu.test(prompt)&&requestLimit-requests>=2+primarySlots&&outputLimit-output>=1536){
        for(const role of ["Analyze requirements and a feasible approach.","Independently inspect assumptions, tradeoffs and edge cases."]){
          if(!remaining(primarySlots+1))break
          const question="Independent analysis of the user's task. "+role+
            " Return a concise observation, no tools or external access.\n"+prompt
          const gate=oneShot(model,question,deadline,boundedSend("worker"),{spoolDirectory,answerBytes:4096})
          try{
            const res=await gate.fetch(new Request(ENDPOINT,{method:"POST",headers:request.headers,signal:request.signal,
              body:JSON.stringify({model,stream:true,store:false,input:[{type:"message",role:"user",content:question}]})}))
            await res.arrayBuffer()
            settle(gate,"worker")
            observations.push(gate.state.answer)
          }finally{gate.close()}
        }
      }
      if(!remaining())deny()
      if(toolNames(scope).length){
        current.toolTurn=createAccountToolTurn({model,prompt,history,observations,context:current.context,scope,deadline,remaining,spoolDirectory,
          dispatch:(req,payload,signal)=>{
            const headers=new Headers(req.headers);headers.delete("content-length");headers.set("content-type","application/json");headers.set("accept","text/event-stream")
            return boundedSend("primary")(ENDPOINT,{method:"POST",headers,body:JSON.stringify(payload),redirect:"error",signal})
          },
          settle:(usage,count)=>{
            input+=usage.input;output+=usage.output;toolCalls+=count
            record(requests,{kind:"primary",input:usage.input,output:usage.output,toolCalls:count,verified:true})
            settledRequests++
          }})
        return await current.toolTurn.fetch(request,body)
      }
      const gate=oneShot(model,prompt,deadline,boundedSend("primary"),{spoolDirectory,answerBytes:16384,
        conversation:{history,observations,context:current.context}})
      current.gate=gate
      return await gate.fetch(new Request(ENDPOINT,{method:"POST",headers:request.headers,signal:request.signal,
        body:JSON.stringify(textBody)}))
    }catch(error){failed=true;current.gate?.close();current.toolTurn?.close();throw error}
    finally{busy=false}
  }
  function close(){
    if(closed)return status()
    try{if(current&&!current.settled)finish()}catch{failed=true}
    closed=true;current?.gate?.close();current?.toolTurn?.close()
    return status()
  }
  return {admit,fetch,status,close,confirmNative}
}
