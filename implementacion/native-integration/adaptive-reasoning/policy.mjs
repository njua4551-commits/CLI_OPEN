// Request-local reasoning selection. No classifier inference, routing,
// persisted transcript, tool access, or provider-specific wire overrides.
const LEVELS = ["low", "medium", "high"]
const HIGH = new Set(["audit","audita","auditar","auditoría","auditoria","architecture","arquitectura",
  "debug","depura","depurar","demuestra","prove","tradeoffs","refactor","refactoriza","migration","migración","migracion",
  "regression","regresión","regresion","concurrency","concurrencia","deadlock","interbloqueo","race","rollback"])
const LOW = new Set(["brief","concise","breve","corto","traduce","translate","define","definición","definicion","resume","summarize"])
const SAFE_SETTINGS = new Set(["reasoningEffort","reasoningSummary","reasoning","thinking","effort","enableThinking","include"])
const SAFE_BODY = new Set(["reasoning","reasoning_effort","thinking","thinking_config","thinkingConfig","reasoning_budget","thinking_budget","enable_thinking"])

export function classifyDepth(text) {
  if (typeof text !== "string" || !text.trim() || Buffer.byteLength(text,"utf8") > 16384) return undefined
  const words = text.toLowerCase().match(/[\p{L}\p{N}]+/gu) ?? []
  if (words.some(word => HIGH.has(word))) return "high"
  // A long, multi-part request is not automatically cheap just because it asks for a concise answer.
  if (words.length >= 180) return "high"
  if (words.length <= 48 && words.some(word => LOW.has(word))) return "low"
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

// The catalog owns protocol lowering. Do not let automatic variant selection
// activate arbitrary headers, routing, credentials, generation limits or
// non-reasoning settings from a user-defined overlay.
function safeOverlay(variant) {
  if (variant.headers && Object.keys(variant.headers).length) return false
  if (variant.settings && Object.keys(variant.settings).some(k=>!SAFE_SETTINGS.has(k))) return false
  if (variant.body && Object.keys(variant.body).some(k=>!SAFE_BODY.has(k))) return false
  const include=variant.settings?.include
  if (include !== undefined && (!Array.isArray(include) ||
      include.some(value=>value!=="reasoning.encrypted_content"))) return false
  return true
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
    // Only a lower or equal declared effort may be selected. An absent
    // variant means keep the native provider default, not guess wire fields.
    const matches=catalog.variants.filter(v=>v?.id===LEVELS[i])
    if(matches.length===1 && safeOverlay(matches[0]))return matches[0].id
    if(i===0 && matches.length===0){
      const minimal=catalog.variants.filter(v=>v?.id==="minimal")
      if(minimal.length===1 && safeOverlay(minimal[0]))return minimal[0].id
    }
  }
  return undefined
}
