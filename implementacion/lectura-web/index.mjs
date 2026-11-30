// Compress only adjacent copies of a plain paragraph or a line of Markdown links.
const MAX_COMPARISON = 256 * 1024
const fencePattern = /^ {0,3}(`{3,}|~{3,})(.*)$/u
const plainParagraph = /^\p{L}[^\n<>`\[\]|]+$/u
const linkLine = /^(?:\[[^\[\]\n]+\]\([^\s()]+\)[ \t]*)+$/u

export function compressMarkdown(markdown) {
  const output = []
  let retained = 0
  let fence
  const endOfBlock = (start) => {
    const separator = markdown.indexOf("\n\n", start)
    return separator === -1 ? markdown.length : separator
  }
  for (let start = 0; start < markdown.length;) {
    const end = endOfBlock(start)
    const block = !fence && end - start <= MAX_COMPARISON ? markdown.slice(start, end) : ""
    const eligible = plainParagraph.test(block) || linkLine.test(block)
    if (eligible) {
      let runEnd = end
      let count = 1
      while (runEnd + 2 < markdown.length) {
        const next = runEnd + 2
        const nextEnd = endOfBlock(next)
        if (nextEnd - next !== block.length || !markdown.startsWith(block, next)) break
        runEnd = nextEnd
        count++
      }
      const notice = `[Previous block appears ${count} times in the source.]`
      if (count >= 3 && notice.length < (count - 1) * (block.length + 2)) {
        output.push(markdown.slice(retained, end), "\n\n", notice)
        retained = runEnd
      }
      start = runEnd + 2
      continue
    }
    for (let line = start; line < end;) {
      const newline = markdown.indexOf("\n", line)
      const lineEnd = newline === -1 ? end : Math.min(newline, end)
      const markerStart = /^[ ]{0,3}[`~]{3}/u.test(markdown.slice(line, Math.min(lineEnd, line + 6)))
      const match = markerStart ? fencePattern.exec(markdown.slice(line, lineEnd)) : null
      line = lineEnd + 1
      if (!match) continue
      const [, marker, tail] = match
      if (!fence) fence = marker
      else if (marker[0] === fence[0] && marker.length >= fence.length && !tail.trim()) fence = undefined
    }
    start = end + 2
  }
  if (!output.length) return markdown
  output.push(markdown.slice(retained))
  return output.join("")
}

export default {
  id: "cli-open.lectura-web",
  async setup(ctx) {
    const registration = await ctx.tool.hook("execute.after", (event) => {
      if (event.tool !== "webfetch" || event.status !== "completed") return
      if (event.input?.format !== undefined && event.input.format !== "markdown") return
      const { content, output } = event.result
      if (!Array.isArray(content) || content.length !== 1 || content[0]?.type !== "text" ||
          typeof content[0].text !== "string" || output?.output !== content[0].text ||
          typeof output.contentType !== "string" ||
          output.contentType.split(";", 1)[0].trim().toLowerCase() !== "text/html") return
      const compressed = compressMarkdown(content[0].text)
      if (compressed === content[0].text) return
      event.result = {
        ...event.result,
        content: [{ ...content[0], text: compressed }],
        output: { ...output, output: compressed },
      }
    })
    return () => registration.dispose()
  },
}
