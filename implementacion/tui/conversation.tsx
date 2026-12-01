/** @jsxImportSource @opentui/solid */
// A page in the pinned native TUI, using its renderer and permission dialogs.
// Transcript is presentation-only, not context or a new session database.
import { createSignal, For, Show, onCleanup } from "solid-js"
import type { TextareaRenderable } from "@opentui/core"

type Result = {status:string;answer?:string;scope?:string;report?:string;reserved?:number;limit?:number}
type Controller = {
  model:string
  submit:(text:string)=>Promise<Result>
  permissions:()=>Promise<Result>
  newConversation:()=>Promise<boolean>
  cancel:()=>void
  scope:()=>string
  control:()=>Promise<void>
}
type Entry = {role:string;text:string;report?:string}
export function registerConversation(context:any, api:Controller) {
  const [entries,setEntries] = createSignal<Entry[]>([])
  const [working,setWorking] = createSignal(false)
  const [scope,setScope] = createSignal(api.scope())
  const [budget,setBudget] = createSignal("")
  const append = (entry:Entry) => setEntries(previous=>[...previous,entry].slice(-30))
  let disposed = false
  const syncScope = () => setScope(api.scope())
  async function submit(value:string) {
    if (disposed || working() || !value.trim()) return
    setWorking(true)
    append({role:"You",text:value})
    try {
      const result = await api.submit(value)
      if (disposed) return
      syncScope()
      if (Number.isSafeInteger(result.reserved) && Number.isSafeInteger(result.limit))
        setBudget(String(result.reserved)+"/"+String(result.limit)+" reserved turns")
      if (result.status==="ok") append({role:"CLI_OPEN",text:result.answer??"No text returned.",report:result.report})
      else append({role:"CLI_OPEN",text:result.answer??(result.status==="cancelled"?"Not authorized; no task started.":"Another action is active.")})
    } finally { setWorking(false) }
  }
  async function permissions() {
    if (disposed || working()) return
    setWorking(true)
    try {
      const result=await api.permissions()
      if (!disposed && result.status==="error") append({role:"CLI_OPEN",text:result.answer??"Permission change rejected."})
      syncScope()
    } finally { setWorking(false) }
  }
  const clear = () => {setEntries([]);setBudget("");syncScope()}
  async function reset() {
    if (disposed || working()) return
    setWorking(true)
    try {if(await api.newConversation())clear()}
    finally {setWorking(false)}
  }
  async function controls() {
    if (disposed || working()) return
    setWorking(true)
    try {await api.control();syncScope()}
    finally {setWorking(false)}
  }
  const page = "supervised-local"
  const remove=context.ui.router.register({name:page,render:()=>{
    let input:TextareaRenderable|undefined
    onCleanup(()=>{input=undefined})
    const theme=()=>context.theme
    const send=()=>{
      if(!input || input.isDestroyed || working())return
      const value=input.plainText
      if(!value.trim())return
      if(Buffer.byteLength(value,"utf8")>4096){
        context.ui.toast.show({title:"CLI_OPEN",message:"Message exceeds 4096 UTF-8 bytes.",variant:"warning"})
        return
      }
      input.clear()
      void submit(value)
    }
    return <box flexGrow={1} minHeight={0} width="100%" paddingLeft={2} paddingRight={2} gap={1}>
      <box flexDirection="row" justifyContent="space-between" flexShrink={0}>
        <text fg={theme().text.base}>CLI_OPEN · Local supervised chat</text>
        <text fg={theme().text.muted}>{budget()}</text>
      </box>
      <scrollbox flexGrow={1} minHeight={0} stickyScroll={true} stickyStart="bottom">
        <Show when={entries().length===0}><text fg={theme().text.muted}>Type a request. Authorize selected files to use native read and search tools. Do not enter secrets.</text></Show>
        <For each={entries()}>{entry=><box flexDirection="column" paddingBottom={1}>
          <text fg={theme().text.action.primary.selected}>{entry.role}</text>
          <text fg={theme().text.base} wrapMode="word">{entry.text}</text>
          <Show when={entry.report}><text fg={theme().text.muted} wrapMode="word">{"Private report: "+entry.report}</text></Show>
        </box>}</For>
      </scrollbox>
      <Show when={working()}><text fg={theme().text.muted}>Supervisor working / waiting for permission…</text></Show>
      <box border={true} borderColor={theme().border.base} padding={1} flexShrink={0}>
        <textarea ref={(value:TextareaRenderable)=>{input=value}} width="100%" minHeight={1} maxHeight={5}
          focused={!working()} placeholder="Write a message and press Enter"
          textColor={theme().text.base} focusedTextColor={theme().text.base}
          onKeyDown={(event:{preventDefault():void})=>{if(working())event.preventDefault()}}
          onSubmit={()=>{setTimeout(()=>setTimeout(send,0),0)}}/>
        <text fg={theme().text.action.primary.selected}>{api.model+" · Local"}</text>
        <text fg={theme().text.muted} wrapMode="word">{"Scope: "+scope()}</text>
      </box>
      <box flexDirection="row" gap={2} flexWrap="wrap" flexShrink={0}>
        <text fg={theme().text.action.primary.selected} onMouseUp={()=>void permissions()}>[Permissions]</text>
        <text fg={theme().text.action.primary.selected} onMouseUp={()=>void reset()}>[New chat]</text>
        <text fg={theme().text.action.primary.selected} onMouseUp={()=>api.cancel()}>[Cancel task]</text>
        <text fg={theme().text.action.primary.selected} onMouseUp={()=>void controls()}>[Control center]</text>
        <text fg={theme().text.muted}>Ctrl+P · commands</text>
      </box>
    </box>
  }})
  return {open:()=>context.ui.router.navigate({type:"plugin",name:page}),clear,
    dispose:()=>{disposed=true;remove();setEntries([])}}
}
