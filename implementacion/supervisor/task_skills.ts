import { SkillFile } from "@opencode/core/config/plugin/skill-file"
import { AbsolutePath } from "@opencode/core/schema"
import { Skill } from "@opencode/core/skill"
import { Effect } from "effect"

export type SelectedSkill = { id: string; markdown: string }

export function skillPlugin(
  selected: readonly SelectedSkill[],
): NonNullable<import("@opencode/sdk/effect").OpenCode.CreateOptions["plugins"]>[number] {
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
      for (const document of registered) editor.add(document)
    }).pipe(Effect.orDie),
  }
}
