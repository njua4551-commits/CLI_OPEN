// Conservative request-only optimization. The native transcript, tool
// definitions, cache boundaries, metadata and compaction results stay intact.
const plain = part => part != null && part.type === "text" &&
  typeof part.text === "string" && part.text.length > 0 &&
  Object.keys(part).length === 2 && Object.hasOwn(part, "type") &&
  Object.hasOwn(part, "text")

const textBytes = parts => parts.reduce((sum, part) =>
  sum + (typeof part?.text === "string" ? Buffer.byteLength(part.text, "utf8") : 0), 0)

export function optimizeSystemParts(system, enabled = false) {
  const before = textBytes(system)
  const retained = []
  for (const part of system) {
    const previous = retained.at(-1)
    if (enabled === true && plain(previous) && plain(part) && previous.text === part.text)
      continue
    retained.push(part)
  }
  const after = textBytes(retained)
  return {
    system: retained,
    metrics: {
      measurement_scope: "native-hook-system-text-only",
      before_bytes: before,
      after_bytes: after,
      saved_bytes: before - after,
      removed_parts: system.length - retained.length,
      provider_tokens_verified: false,
    },
  }
}
