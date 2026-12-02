import { SkillFile } from "@opencode/core/config/plugin/skill-file"
import { AbsolutePath } from "@opencode/core/schema"
import { Skill } from "@opencode/core/skill"
import { Effect } from "effect"

export type SelectedSkill = { id: string; markdown: string }

export function skillPlugin(
  selected: readonly SelectedSkill[],
): NonNullable<import("@opencode/sdk/effect").OpenCode.CreateOptions["plugins"]>[number] {
  // Validate the complete selection before touching the native registry.
  const ids = new Set<string>()
  let bytes = 0
  if (selected.length > 32) throw new Error("Too many selected skills.")
  for (const { id, markdown } of selected) {
    if (typeof id !== "string" || typeof markdown !== "string" || !markdown.trim() || markdown.includes("\0") ||
        !/^[a-z0-9][a-z0-9-]{0,63}$/.test(id) || ids.has(id) || id === "opencode" || id === "report" ||
        id.startsWith("cli-open-selected-") || Buffer.byteLength(markdown, "utf8") > 32768)
      throw new Error("Invalid or duplicate selected skill ID.")
    ids.add(id)
    bytes += Buffer.byteLength(markdown, "utf8")
    if (bytes > 65536) throw new Error("Selected skill context exceeds budget.")
  }
  const registered = selected.map(({ id, markdown }) => {
    const parsed = SkillFile.parse("/skills", `/skills/${id}/SKILL.md`, markdown)
    if (parsed._tag !== "Parsed" || parsed.skill.id !== id || !parsed.skill.content.trim()
        || Buffer.byteLength(parsed.skill.name) > 128 || Buffer.byteLength(parsed.skill.description ?? "") > 512) {
      throw new Error("Invalid local skill document.")
    }
    // Virtual skills render with the native skill tool and no sidecar lookup.
    return Skill.Info.make({ ...parsed.skill, path: AbsolutePath.make(Skill.uri(id, "SKILL.md")) })
  })
  return {
    id: "cli-open.selected-local-skills",
    effect: ({ skill }) => skill.transform(editor => {
      // Replayed native transforms must never overwrite a previously registered skill.
      if (registered.some(document => editor.get(document.id) !== undefined))
        throw new Error("Selected skill collides with the native registry.")
      for (const document of registered) editor.add(document)
    }).pipe(Effect.orDie),
  }
}
