// Native OpenCode v2.3.2 TUI plugin entry point.
import { registerPanel } from "./panel.mjs"

export default {
  id: "cli-open.control-center",
  setup(context: any) {
    if (context.options.nativeSession)
      return import("./interactive_status.tsx").then(({ registerInteractiveStatus }) => {
        registerInteractiveStatus(context)
        return registerPanel(context)
      })
    // Preserve the original OpenCode interface by default for every profile.
    // The experimental page is not a substitute for native session admission.
    if (context.options.previewChatPage !== true || !context.options.localProfile || !context.options.localModel)
      return registerPanel(context)
    // Load the native view only for a configured local profile. A failed view
    // is an explicit plugin error, never an alternate provider dispatch.
    return import("./conversation.tsx").then(({ registerConversation }) =>
      registerPanel(context, undefined, undefined, api => registerConversation(context, api)))
  },
}
