import { createHash } from "node:crypto"

type Manifest = Record<string, { lines: number; sha256: string }>

export class ProviderBodyLimit extends Error {}

export async function providerBody(request: Request, maximum: number) {
  const reader = request.body?.getReader()
  if (!reader) throw new Error("missing provider request body")
  const decoder = new TextDecoder("utf-8", { fatal: true })
  const chunks: string[] = []
  let size = 0
  try {
    for (;;) {
      request.signal.throwIfAborted()
      const { done, value } = await reader.read()
      if (done) break
      size += value.byteLength
      if (size > maximum) throw new ProviderBodyLimit("provider request_bytes budget exceeded")
      chunks.push(decoder.decode(value, { stream: true }))
    }
    chunks.push(decoder.decode())
    return chunks.join("")
  } catch (error) {
    await reader.cancel().catch(() => undefined)
    throw error
  } finally {
    reader.releaseLock()
  }
}

function contentText(content: unknown, type: string) {
  if (typeof content === "string") return content
  if (Array.isArray(content) && content.length === 1 && content[0]?.type === type
      && typeof content[0].text === "string") return content[0].text
  return undefined
}

function* readResults(input: unknown) {
  if (typeof input !== "object" || input === null) return
  const body = input as { messages?: unknown; input?: unknown }
  const reads = new Set<string>()
  if (Array.isArray(body.messages)) {
    for (const item of body.messages) {
      if (item?.role === "assistant" && Array.isArray(item.tool_calls)) {
        for (const call of item.tool_calls) {
          if (call?.function?.name === "read" && typeof call.id === "string") reads.add(call.id)
        }
      } else if (item?.role === "tool" && reads.delete(item.tool_call_id)) {
        yield contentText(item.content, "text")
      }
    }
  } else if (Array.isArray(body.input)) {
    for (const item of body.input) {
      if (item?.type === "function_call" && item.name === "read" && typeof item.call_id === "string") {
        reads.add(item.call_id)
      } else if (item?.type === "function_call_output" && reads.delete(item.call_id)) {
        yield contentText(item.output, "input_text")
      }
    }
  }
}

export function verifiedReadFiles(body: unknown, manifest: Manifest, pathName: (path: string) => string) {
  const pages = new Map<string, Map<number, string>>()
  // Only text that survived native formatting, message compaction, and protocol
  // lowering can contribute. The selected file digest verifies the merged source.
  for (const text of readResults(body)) {
    const [header, ...lines] = text?.split("\n") ?? []
    const match = header?.match(/^Read file (.+), (?:0 lines|lines (\d+)-(\d+)(?: \(offset \d+ is past the end; the file has \d+ lines?\))?)$/)
    if (!match) continue
    const name = pathName(match[1]!)
    if (!Object.hasOwn(manifest, name)) continue
    const expected = manifest[name]!
    const from = Number(match[2] ?? 1), through = Number(match[3] ?? 0)
    if (!Number.isSafeInteger(from) || !Number.isSafeInteger(through) || from < 1
        || through > expected.lines || through < from - 1) continue
    const count = through - from + 1
    const suffix = lines[count]
    if (!(lines.length === count || (lines.length === count + 1
      && suffix === `[Output truncated. Continue reading with offset: ${through + 1}]`))) continue
    const page: string[] = []
    for (let index = 0; index < count; index++) {
      const prefix = `${from + index}: `
      const line = lines[index]!
      if (!line.startsWith(prefix)) break
      page.push(line.slice(prefix.length).replace(/\r$/, ""))
    }
    if (page.length !== count) continue
    const merged = pages.get(name) ?? new Map<number, string>()
    page.forEach((line, index) => merged.set(from + index, line))
    pages.set(name, merged)
  }
  const complete = new Map<string, string>()
  for (const [name, lines] of pages) {
    const expected = manifest[name]!
    if (lines.size !== expected.lines) continue
    const ordered = Array.from({ length: expected.lines }, (_, index) => lines.get(index + 1)!)
    const text = ordered.join("\n")
    if (createHash("sha256").update(text, "utf8").digest("hex") === expected.sha256) {
      complete.set(name, text)
    }
  }
  return complete
}

export function coveredFiles(body: unknown, manifest: Manifest, pathName: (path: string) => string) {
  return [...verifiedReadFiles(body, manifest, pathName).keys()]
}
