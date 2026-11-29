import { dirname, relative, resolve } from "node:path"

export function projectScope(directory: string, entries: Record<string, number>) {
  const files = new Map(Object.entries(entries))
  const directories = new Set(["."])
  for (const name of files.keys()) {
    for (let parent = dirname(name); parent !== "."; parent = dirname(parent)) {
      directories.add(parent)
    }
  }
  const name = (path: string) => relative(directory, resolve(directory, path)) || "."
  const stat = (path: string) => {
    const key = name(path)
    const size = files.get(key)
    if (size !== undefined) return { type: "file" as const, size, mtimeMs: 0 }
    if (directories.has(key)) return { type: "directory" as const, size: 0, mtimeMs: 0 }
    return undefined
  }
  const searchDirectory = (path: string) => {
    const key = name(path)
    return directories.has(key) ? key : undefined
  }
  return { name, stat, searchDirectory }
}
