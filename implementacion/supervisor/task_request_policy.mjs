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
  if (original.length && kept.length === 0) prepared = withoutTools(prepared)
  prepared = withIdentity(prepared, String(policy.identity ?? ""), kept.map(toolName).filter(Boolean))
  return { body: prepared, removed }
}

export { IDENTITY_MARKER, toolName }
