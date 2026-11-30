// Provider-boundary presentation policy. Execution permissions remain owned by
// the pinned OpenCode registry and the supervisor; this module only makes the
// advertised surface match the authorized profile.

const IDENTITY_MARKER = "[CLI_OPEN supervisor context]"

const toolName = (tool) => (typeof tool?.function?.name === "string"
  ? tool.function.name
  : typeof tool?.name === "string" ? tool.name : undefined)

function withoutTools(body) {
  const copy = { ...body }
  delete copy.tools
  delete copy.tool_choice
  delete copy.parallel_tool_calls
  return copy
}

function scopeRead(body, singleFile) {
  if (!singleFile || !Array.isArray(body.tools)) return body
  const tools = body.tools.map((tool) => {
    if (toolName(tool) !== "read") return tool
    const parameters = { ...(tool.function?.parameters ?? tool.parameters) }
    const properties = { ...(parameters.properties ?? {}) }
    properties.path = { ...(properties.path ?? {}), enum: ["input.txt"] }
    parameters.properties = properties
    const description = "Read the authorized file input.txt. It is the only path available in this profile."
    return tool.function
      ? { ...tool, function: { ...tool.function, description, parameters } }
      : { ...tool, description, parameters }
  })
  return { ...body, tools }
}

function toolLine(tools) {
  return `Tools exposed by the supervisor: ${tools.length ? tools.join(", ") : "none"}.`
}

function withIdentity(body, identity, tools) {
  const block = identity.replace(/^Tools exposed by the supervisor:.*$/m, toolLine(tools))
  if (typeof body.instructions === "string") {
    if (body.instructions.includes(block)) return body
    return { ...body, instructions: body.instructions ? `${body.instructions}\n\n${block}` : block }
  }
  if (!Array.isArray(body.messages)) return body
  const messages = body.messages.map((message) => ({ ...message }))
  const present = messages.some((message) => message.role === "system"
    && typeof message.content === "string" && message.content.includes(IDENTITY_MARKER))
  if (present) return { ...body, messages }
  const index = messages.findIndex((message) => message.role !== "system")
  const at = index < 0 ? messages.length : index
  messages.splice(at, 0, { role: "system", content: block })
  return { ...body, messages }
}

/**
 * Prepare one provider request. Returns a new body plus the removed tool names.
 * The caller keeps the original permission checks unchanged.
 */
export function prepareRequest(body, policy) {
  if (typeof body !== "object" || body === null || Array.isArray(body)) {
    throw new TypeError("provider request must be a JSON object")
  }
  const allowed = new Set(policy.allowedTools ?? [])
  const original = Array.isArray(body.tools) ? body.tools : []
  const kept = original.filter((tool) => allowed.has(toolName(tool)))
  const removed = original.map(toolName).filter((name) => name && !allowed.has(name))
  let prepared = scopeRead({ ...body, ...(original.length ? { tools: kept } : {}) }, policy.singleFile === true)
  if (kept.length === 0 && (Array.isArray(body.tools) || policy.informational)) prepared = withoutTools(prepared)
  prepared = withIdentity(prepared, String(policy.identity ?? ""), kept.map(toolName).filter(Boolean))
  return { body: prepared, removed }
}

const callSignature = (message) => {
  if (!Array.isArray(message?.tool_calls) || message.tool_calls.length === 0) return undefined
  return JSON.stringify(message.tool_calls.map((call) => ({
    name: call?.function?.name ?? call?.name ?? "",
    arguments: call?.function?.arguments ?? call?.arguments ?? "",
  })))
}

/**
 * Track consecutive identical tool calls across provider requests. A changed
 * argument (for example a paginated read offset) resets the counter.
 */
export function observeLoop(state, body, limit = 3) {
  const messages = Array.isArray(body?.messages) ? body.messages : []
  const assistant = messages.findLast((message) => message?.role === "assistant")
  const signature = callSignature(assistant)
  if (signature === undefined) {
    state.signature = undefined
    state.repeats = 0
    return { loop: false, repeats: 0 }
  }
  state.repeats = signature === state.signature ? state.repeats + 1 : 1
  state.signature = signature
  return { loop: state.repeats >= limit, repeats: state.repeats }
}

/** Remove tools and reserve one final textual answer after a detected loop. */
export function rescueRequest(body, text = "Execution guard: repeated tool calls were detected. Do not call tools. Answer the user with the information already available, or state that the task cannot be completed.") {
  const copy = { ...body }
  delete copy.tools
  delete copy.tool_choice
  delete copy.parallel_tool_calls
  if (typeof copy.instructions === "string") {
    if (!copy.instructions.includes(text)) copy.instructions = `${copy.instructions}\n\n${text}`.trim()
    return copy
  }
  if (!Array.isArray(copy.messages)) return copy
  if (copy.messages.some((message) => message?.role === "system" && message.content === text)) return copy
  const messages = copy.messages.map((message) => ({ ...message }))
  const index = messages.findIndex((message) => message.role !== "system")
  messages.splice(index < 0 ? messages.length : index, 0, { role: "system", content: text })
  return { ...copy, messages }
}

export { IDENTITY_MARKER, toolName }
