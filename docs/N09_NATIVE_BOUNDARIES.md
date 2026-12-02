# N09 native admission integration contract

## N09 CI repair — exact pinned patch

Run 46822465169 passed portable and Linux; OpenCode failed at `git apply --check` for `packages/core/src/aisdk.ts:217` after the prior integration fixtures passed. The adjacent hunks shared context; regenerated as one hunk against the exact upstream pin and checked every old/new hunk count and original source range for the wire patch. No skipped checks or altered pin. New native tests still require exact-head CI execution; N09 remains incomplete.

## N09 wire admission and bounded concurrency — candidate

Extended the existing durable ledger (not a new database) with an optional, identity-bound max_inflight of 1–32. The previous serial profile and other ledger modes retain their original behavior. Full reservations remain charged; any uncertain or abandoned receipt blocks new admission, even after restart. Private stdio owner now tracks each receipt and settles independently; EOF preserves all unresolved receipts. Added Python tests for overlapping root/child requests, effects, aggregate caps, out-of-order settlement, and uncertainty/reopen.

The pinned n09-wire-admission.patch connects SessionModelRequest's primary/title/generate/compaction preparation to LLMClient's native stream/compact boundary, after the final HTTP request hook and before HTTP dispatch, and after the final WebSocket send hook and before sendText. A factory binds verified session ancestry, provider/model, actual URL digest, wire body bytes and an explicit output cap. The adapter retains the reservation on failure, cancellation, absent/invalid terminal usage or a second dispatch in one invocation; no ambiguous replay. The HTTP guard accepts only bounded uncompressed JSON requests with recognized cap/model shape; SDK routes outside the narrow candidate allowlist and endpoint compaction without a proven bound are denied under binding. Ordinary unbound behavior is unchanged. No provider/credential or pin changes. Native HTTP fixture tests and both patches are registered in hosted disposable exact-pin CI.

N09 still requires production host binding/activation, end-to-end WebSocket/SDK/compaction qualification and nested Code Mode/subagent/job/extension integration (the existing tool patch still denies outer orchestration under binding). Provider/plugin custom transport and response rewriting, request/attempt identity and retry policy, and platform-specific enforcement remain unqualified. The candidate must not be activated globally or used to claim complete protection. N07 auto and N10 retry remain blocked. Tests added, current-commit CI not yet observed; no live inference. Revert this increment to roll back without altering prior ledger files.

## N09 private owner and native tool admission candidate — partial

Added a private bounded stdio owner for the existing POSIX SQLite NativeFamily ledger and a trusted host client with explicit paths, minimal environment, no shell, bounded queue, response framing and deadlines. Incomplete operations remain uncertain. The exact-pin candidate patch connects Tool.Service's final resolved tool to reserve/settle through an interruption-safe scope with trusted native session lookup and parent/location binding. Native permissions remain authoritative; no binding leaves ordinary native behavior unchanged. The patch is not applied or activated in the production launcher. Under a test binding execute/subagent are denied rather than prematurely releasing an outer reservation.

N09 remains incomplete: actual HTTP/WebSocket/AISDK/endpoint compaction dispatch and terminal evidence, native host provisioning/lifecycle, nested/concurrent effects and auxiliary requests, plugin/fetch/job coverage, cancellation/recovery, provider and platform qualification. N07 auto and N10 retry remain blocked. No pin, credentials, provider connections or existing ledger profiles changed. Rollback: revert this increment. Python/Node owner regressions and native Tool.Service fixture are registered in the suite. Hosted CI checks the patch against the exact pin and temporarily applies/reverses it in a clean disposable SDK checkout. Tests prepared, not executed by this editor; inspect exact-head CI. Local GitHub DNS and Bun unavailable. Do not mistake candidate code for production integration.

The pinned native source was inspected at c0ad18b402eb2827fc1ee71c171b1177b3fc02d1.

- SessionModelRequest.prepare: HTTP admission must run after the http.request hook and immediately before handler(sent), including the no-hook path. HTTP response headers are not terminal evidence.
- SessionModelTransport: admission must run after interceptor.send and before channel.connection.sendText(message). A not-sent fallback must not bypass the HTTP gate. Ambiguous delivery must retain the reservation.
- Tool.execute: direct and nested Code Mode calls converge on executeTool after tool selection. The outer execute container must not hold a serial effect reservation while nested tools execute; otherwise the existing ledger deadlocks admission. Job and subagent orchestration need explicit treatment.
- NativeFamily currently serializes unresolved requests and effects. Do not enable nested execution or concurrent auxiliary requests until the ledger supports their verified lifecycle.
- AISDK and other transport paths must be inspected independently; the HTTP hook alone is not a complete gate.

This is an inspection checkpoint, not an implementation or activation. No upstream patch or build has been qualified.
