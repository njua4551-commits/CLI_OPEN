# N09 native admission integration contract

The pinned native source was inspected at c0ad18b402eb2827fc1ee71c171b1177b3fc02d1.

- SessionModelRequest.prepare: HTTP admission must run after the http.request hook and immediately before handler(sent), including the no-hook path. HTTP response headers are not terminal evidence.
- SessionModelTransport: admission must run after interceptor.send and before channel.connection.sendText(message). A not-sent fallback must not bypass the HTTP gate. Ambiguous delivery must retain the reservation.
- Tool.execute: direct and nested Code Mode calls converge on executeTool after tool selection. The outer execute container must not hold a serial effect reservation while nested tools execute; otherwise the existing ledger deadlocks admission. Job and subagent orchestration need explicit treatment.
- NativeFamily currently serializes unresolved requests and effects. Do not enable nested execution or concurrent auxiliary requests until the ledger supports their verified lifecycle.
- AISDK and other transport paths must be inspected independently; the HTTP hook alone is not a complete gate.

This is an inspection checkpoint, not an implementation or activation. No upstream patch or build has been qualified.
