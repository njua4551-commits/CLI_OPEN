/** @jsxImportSource @opentui/solid */
import { createSignal, onCleanup, onMount, Show } from "solid-js"
import { lstatSync, readFileSync } from "node:fs"

const states = new Set(["active","pending","blocked","exhausted","expired","closed","unknown"])
const validPair = (v:any) => Array.isArray(v) && v.length===2 &&
  v.every((n:any)=>Number.isSafeInteger(n)&&n>=0) && v[0]<=v[1]

export function registerInteractiveStatus(context:any) {
  const config=context.options.nativeSession
  if (!config || config.scope!=="text" || typeof config.status!=="string" ||
      typeof config.session!=="string" || typeof config.model!=="string") return
  const read=()=>{
    try {
      const info=lstatSync(config.status)
      if (!info.isFile() || info.isSymbolicLink() || info.size>4096 || (info.mode&0o077)!==0)
        throw new Error("invalid status projection")
      const v=JSON.parse(readFileSync(config.status,"utf8"))
      if(v.version!==1 || v.scope!=="text" || v.session!==config.session ||
          v.model!==config.model || !states.has(v.state)) throw new Error("invalid status")
      const state=typeof v.expires==="number" && Date.now()/1000>=v.expires?"expired":v.state
      const budget=validPair(v.requests)&&validPair(v.output_reserved)
        ? " · "+v.requests.join("/")+" req · "+v.output_reserved.join("/")+" output reserved"
        : " · budget unavailable"
      return config.model+" · text only"+budget+" · "+state
    } catch { return config.model+" · text only · budget unavailable" }
  }
  function Status() {
    const [label,setLabel]=createSignal(read())
    onMount(()=>{
      const timer=setInterval(()=>setLabel(read()),1000)
      onCleanup(()=>clearInterval(timer))
    })
    return <text fg={context.theme.text.muted} wrapMode="none" flexShrink={1}>{label()}</text>
  }
  // Append rather than replace: native errors, approval and usage indicators
  // remain owned by the original TUI.
  context.ui.slot({append:"prompt.footer",render:(props:any)=>
    <Show when={props.mode==="normal" && props.sessionID===config.session}><Status/></Show>})
}
