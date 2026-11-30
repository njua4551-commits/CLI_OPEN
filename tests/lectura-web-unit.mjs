import assert from "node:assert/strict"
import { pathToFileURL } from "node:url"
import plugin, { compressMarkdown } from "../implementacion/lectura-web/index.mjs"

const paragraph = "Documentation navigation."
const original = Array(12).fill(paragraph).join("\n\n")
const compressed = compressMarkdown(original)
assert(compressed.length < original.length)
assert.match(compressed, /appears 12 times/)
for (const text of [
  "```markdown\n" + original + "\n```",
  "## Heading\n\n| Col |\n| --- |\n| 雪 |",
]) assert.equal(compressMarkdown(text), text)
const large = "Large paragraph.\n\n".repeat(20_000)
assert.equal(compressMarkdown(large), "Large paragraph.\n\n[Previous block appears 20000 times in the source.]\n\n")
const fencedLarge = '~~~markdown\n\n' + large + '~~~\n\n'
assert.equal(compressMarkdown(fencedLarge + large), fencedLarge + compressMarkdown(large))
const uniqueLarge = Array.from({ length: 20_000 }, (_, index) => `Unique paragraph ${index}.`).join("\n\n")
assert.equal(compressMarkdown(uniqueLarge), uniqueLarge)

let hook
let disposed = false
const dispose = await plugin.setup({ tool: { hook: async (name, callback) => {
  assert.equal(name, "execute.after")
  hook = callback
  return { dispose: async () => { disposed = true } }
} } })
const result = {
  content: [{ type: "text", text: original }],
  output: { contentType: "text/html; charset=utf-8", output: original },
  metadata: { fixture: true },
}
const event = { tool: "webfetch", status: "completed", input: { format: "markdown" }, result }
for (const override of [{ tool: "read" }, { status: "error" }, { input: { format: "html" } }]) {
  const ignored = { ...event, ...override }
  hook(ignored)
  assert.equal(ignored.result, result)
}
hook(event)
assert.equal(event.result.content[0].text, compressed)
assert.equal(event.result.output.output, compressed)
assert.equal(event.result.metadata, result.metadata)
await dispose()
assert(disposed)
console.log("PASS webfetch plugin scope, bounded compression and cleanup")

if (process.argv[2]) {
  const { compressMarkdown: baseline } = await import(pathToFileURL(process.argv[2]).href)
  for (const count of [250, 20_000, 200_000]) {
    const data = Array.from({ length: count }, (_, i) => `Documentation paragraph ${Math.floor(i / 5)}.`).join("\n\n")
    for (const [revision, compress] of [["baseline", baseline], ["current", compressMarkdown]]) {
      const times = []
      let output
      for (let run = 0; run < 10; run++) {
        const started = performance.now()
        output = compress(data)
        times.push(performance.now() - started)
      }
      const bytes = Buffer.byteLength(output)
      console.log(JSON.stringify({ revision, count, input_bytes: Buffer.byteLength(data), output_bytes: bytes,
        approximate_output_tokens_at_four_bytes: Math.ceil(bytes / 4),
        median_ms: (times.sort((a, b) => a - b)[4] + times[5]) / 2 }))
    }
  }
}
