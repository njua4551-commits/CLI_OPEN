// Restrictive opt-in guard for the native subagent tool. Never starts a job,
// grants a permission, selects a provider, or manages a second transcript.
export const MAX_CHILDREN = 2
export const MAX_TASK_BYTES = 2048
const MAX_TRACKED_ROOTS = 1024

export function explicitDelegation(history) {
  if (!Array.isArray(history)) return false
  for (let i = history.length - 1; i >= 0; i--) {
    const message = history[i]
    if (["synthetic", "compaction", "model-switched", "agent-switched", "location-switched"].includes(message?.type))
      return false
    if (message?.type === "user")
      return typeof message.text === "string" &&
        /^(?:delegar|delegate):[ \t]*\S/iu.test(message.text.trim())
  }
  return false
}

const sameRef = (a, b) => Boolean(a && b &&
  typeof a.providerID === "string" && typeof a.id === "string" &&
  a.providerID === b.providerID && a.id === b.id && a.variant === b.variant)

export function checkDelegation({mode, parent, location, input, history, agent}) {
  if (mode === "off") return "Delegation disabled by CLI_OPEN."
  if (mode === "auto") return "Automatic delegation is pending the shared N09 budget."
  if (mode !== "manual") return "Invalid CLI_OPEN delegation mode."
  if (!parent || parent.parentID !== undefined || !parent.model ||
      !location || parent.location?.directory !== location.directory ||
      parent.location?.workspaceID !== location.workspaceID)
    return "A root session with an explicit model in the current location is required."
  if (!input || typeof input !== "object" || Array.isArray(input) ||
      typeof input.agent !== "string" || !input.agent.trim() ||
      typeof input.description !== "string" || !input.description.trim() ||
      typeof input.prompt !== "string" || !input.prompt.trim() ||
      Buffer.byteLength(input.prompt, "utf8") > MAX_TASK_BYTES ||
      Buffer.byteLength(input.description, "utf8") > 256 ||
      (input.model !== undefined && input.model !== "") ||
      (input.sessionID !== undefined && input.sessionID !== ""))
    return "Only a bounded new task without model overrides is allowed in this mode."
  if (!explicitDelegation(history))
    return "Explicit user request required: start the task with Delegar: or Delegate:."
  if (!agent || agent.id !== input.agent || agent.hidden === true ||
      !["subagent", "all"].includes(agent.mode) ||
      (agent.model !== undefined && !sameRef(agent.model, parent.model)))
    return "Subagent unavailable or its configured model differs from the parent."
  return undefined
}

// Monotonic in-process admissions, including failed/uncertain attempts.
// Native persisted child count is a lower bound after restart. This is not a
// durable transaction or a global quota; N09 owns that future boundary.
export function createAdmissionCounter() {
  const counts = new Map()
  return (rootID, existingCount) => {
    if (typeof rootID !== "string" || !rootID ||
        !Number.isSafeInteger(existingCount) || existingCount < 0) return false
    if (!counts.has(rootID) && counts.size >= MAX_TRACKED_ROOTS) return false
    const used = Math.max(counts.get(rootID) ?? 0, existingCount)
    if (used >= MAX_CHILDREN) return false
    counts.set(rootID, used + 1)
    return true
  }
}
