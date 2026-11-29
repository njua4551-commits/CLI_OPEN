/**
 * Fixed startup trace shared by the supervised task host.
 *
 * This module is imported first so `importStart` records when the runtime
 * finished booting, before the SDK's static imports are evaluated. Events
 * carry only a phase name, the process id and a monotonic millisecond
 * timestamp; no task content, paths or credentials are included.
 */
export const importStart = performance.now()

export const emitTrace = (enabled: boolean, event: string, at = performance.now()) => {
  if (enabled) {
    console.error("CLI_OPEN_SDK_TRACE " + JSON.stringify({ event, pid: process.pid, ms: at }))
  }
}
