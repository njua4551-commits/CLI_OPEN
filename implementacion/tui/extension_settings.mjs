// Preferences are UI intent, never an admission, permission or credential.
const bounded = (value,min,max,fallback) =>
  Number.isSafeInteger(value) && value>=min && value<=max ? value : fallback
export function reasoningSelection(value) {
  if(!value || typeof value!=="object" || Array.isArray(value) ||
     Object.keys(value).length!==3 || !["providerID","modelID","maxEffort"].every(k=>Object.hasOwn(value,k)) ||
     ![value.providerID,value.modelID].every(v=>typeof v==="string" && /^[A-Za-z0-9][A-Za-z0-9_.:/@+\-]{0,255}$/.test(v)) ||
     !["low","medium","high"].includes(value.maxEffort))return null
  return {providerID:value.providerID,modelID:value.modelID,maxEffort:value.maxEffort}
}
export function readSettings(value) {
  const input=value && typeof value==="object" && !Array.isArray(value) ? value : {}
  return {
    metrics:input.metrics===true, memory:input.memory===true, delegate:input.delegate===true,
    economy:input.economy===true, tokenMetrics:input.tokenMetrics===true,
    sourceDiscovery:input.sourceDiscovery===true,
    resourceGovernor:input.resourceGovernor===true,
    restoreOnLaunch:input.restoreOnLaunch===true,
    reasoning:reasoningSelection(input.reasoning),
    accountRequests:bounded(input.accountRequests,1,8,8),
    accountSeconds:bounded(input.accountSeconds,1,300,300),
    accountOutput:bounded(input.accountOutput,512,32768,8192),
  }
}
export function nativePolicy(value) {
  const p=readSettings(value)
  return {economy:p.economy,tokenMetrics:p.tokenMetrics,sourceDiscovery:p.sourceDiscovery,
    ...(p.reasoning?{reasoning:p.reasoning}:{}),
    ...(p.resourceGovernor?{resourceGovernor:true}:{})}
}
// Applied launch preferences are separate from mutable draft preferences.
// Exclude consent, paths, credentials, account limits and guarded profile state.
export function approvedNativePolicy(value) {
  if(!value || typeof value!=="object" || Array.isArray(value))return null
  const required=["economy","tokenMetrics","sourceDiscovery"]
  const allowed=new Set([...required,"resourceGovernor","reasoning"])
  if(!required.every(k=>Object.hasOwn(value,k)&&typeof value[k]==="boolean") ||
      Object.keys(value).some(k=>!allowed.has(k)) ||
      (Object.hasOwn(value,"resourceGovernor")&&typeof value.resourceGovernor!=="boolean") ||
      (Object.hasOwn(value,"reasoning")&&!reasoningSelection(value.reasoning)))return null
  return nativePolicy(value)
}
export function accountLimits(value, ceiling) {
  const p=readSettings(value)
  const cap=ceiling ?? {}
  return {
    requests:Math.min(p.accountRequests,bounded(cap.requests,1,8,8)),
    seconds:Math.min(p.accountSeconds,bounded(cap.seconds,1,300,300)),
    output:Math.min(p.accountOutput,bounded(cap.output,512,32768,8192)),
  }
}
export const settingStatus=(desired,active)=>
  (desired?"on":"off")+" saved / "+(active?"on":"off")+" selected at launch"
