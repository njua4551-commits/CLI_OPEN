// Exercise the pinned native plugin resolver without credentials or rendering.
import assert from "node:assert/strict"
import { resolve } from "node:path"
import { pathToFileURL } from "node:url"

const root = resolve(import.meta.dir, "..")
const { Host } = await import(pathToFileURL(resolve(root, ".fase1/opencode/packages/plugin/src/host.ts")).href)
const directory = resolve(root, "implementacion/tui")
const entries = Host.resolve({ directory })
assert(entries.tui, "pinned OpenCode did not resolve the TUI extension")
assert(!entries.server && !entries.rpc && !entries.gui, "extension must be TUI-only")
const module = await Host.load(entries.tui)
assert.equal(module.default.id, "cli-open.control-center")
let commands: any[] = []
const dispose = module.default.setup({
  options: {},
  keymap: { layer(factory: () => any) { commands = factory().commands } },
  ui: { toast: { show() {} }, dialog: {} },
})
assert.equal(commands[0].slash.name, "cli-open")
assert.equal(commands[1].slash.name, "cli-open-cancel")
await dispose()
for (const options of [{localProfile:"/fixture/profile.json",localModel:"fixture"},
                        {profile:"/fixture/oauth",previewChatPage:false}]) {
  let registered: any[] = []
  const close = await module.default.setup({
    options,
    keymap:{layer(factory:()=>any){registered=factory().commands}},
    ui:{toast:{show(){}},dialog:{}},
  })
  assert(registered.some(command=>command.id==="cli-open.control"))
  assert(!registered.some(command=>command.id==="cli-open.direct-chat"))
  await close()
}
console.log("PASS original native interface is the default for configured profiles; no custom page navigation")
// The rendering module is loaded lazily by a real native TUI runtime.
// This resolver fixture deliberately does not emulate Solid or the terminal.
console.log("PASS pinned native TUI plugin resolution and menu registration (no model or terminal rendering)")
