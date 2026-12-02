// Request-local reasoning selection. No classifier inference, routing,
// persisted transcript, tool access, or provider-specific wire overrides.
const LEVELS = ["low", "medium", "high"]
const HIGH = new Set(["audit","audita","auditar","auditoría","auditoria","architecture","arquitectura",
  "debug","depura","depurar","demuestra","prove","tradeoffs","refactor","refactoriza","migration","migración","migracion"])
const LOW = new Set(["brief","concise","breve","corto","traduce","translate","define"])

export function classifyDepth(text) {
  if (typeof text !== "string" || !text.trim() || Buffer.byteLength(text,"utf8") > 16384) return undefined
  const words = text.toLowerCase().match(/[\p{L}\p{N}]+/gu) ?? []
  if (words.some(word => HIGH.has(word))) return "high"
  if (words.some(word => LOW.has(word))) return "low"
  return "medium"
}

export function lastUserText(history) {
  if (!Array.isArray(history)) return undefined
  for (let index=history.length-1; index>=0; index--) {
    const message=history[index]
    // Do not infer a new task from an automated wake or a compacted summary.
    if (["synthetic","compaction","model-switched","agent-switched","location-switched"].includes(message?.type))
      return undefined
    if (message?.type==="user") return typeof message.text==="string" ? message.text : undefined
  }
  return undefined
}

export function allowedModel(options, ref) {
  if (options?.enabled !== true || !Array.isArray(options.models) || options.models.length > 128 ||
      !ref || ref.variant !== undefined) return undefined
  const matches=options.models.filter(item => item && item.providerID===ref.providerID && item.modelID===ref.id)
  return matches.length===1 && LEVELS.includes(matches[0].maxEffort) ? matches[0] : undefined
}

export function chooseVariant({ref, catalog, text, policy}) {
  if (!ref || ref.variant !== undefined || !policy ||
      policy.providerID!==ref.providerID || policy.modelID!==ref.id ||
      !LEVELS.includes(policy.maxEffort)) return undefined
  const desired=classifyDepth(text)
  if (!desired || !catalog || catalog.id!==ref.id || catalog.providerID!==ref.providerID ||
      catalog.enabled!==true || !Array.isArray(catalog.variants)) return undefined
  const ceiling=Math.min(LEVELS.indexOf(desired),LEVELS.indexOf(policy.maxEffort))
  for (let i=ceiling;i>=0;i--) {
    // Use only declared native variants. Never fabricate a reasoning parameter.
    // Conservatively skip header-bearing variants or body model/route overrides.
    const matches=catalog.variants.filter(v=>v?.id===LEVELS[i])
    if(matches.length!==1)continue
    const v=matches[0]
    if (v.headers && Object.keys(v.headers).length) continue
    if (v.body && Object.keys(v.body).some(k=>!["reasoning","reasoning_effort","thinking","thinking_config","thinkingConfig"].includes(k))) continue
    return v.id
  }
  return undefined
}
