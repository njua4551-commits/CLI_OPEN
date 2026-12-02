# Native integration — current handoff


## N10 native Job and TUI candidate

Prior exact-head run [46834036755](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/46834036755) passed Portable, Linux and OpenCode for `4ead6d7`. This increment adds the pinned native server Session command handler and native TUI palette/slash actions `/n10-review` and `/n10-cancel`. The trusted launcher provisions one private, preapproved plan outside the project; the ordinary TUI is unchanged. The reserved command names are intercepted before model dispatch, checked against the exact session and a one-shot private capability, and run through existing Job.Service.start/wait/cancel and N09 effect reservation/settlement. The worker calls the independent existing sandbox validator, never passes raw feedback into a model or native job log, and writes an owner-only evidence file. No automatic retry, recovery descriptor, publication or provider request. The local TUI shows fixed pass/fail/uncertain status; cancellation is uncertain. Same-user plugins are not isolated by a private file; explicit operator plan approval is the authority, not the capability or database. N09 resource and transport limits remain unchanged.

Activation: prepare the exact pinned source again (`n09-prepare --install-dependencies` only with dependency-install approval). Use the existing `native-review --plan` command to obtain the exact command approval, then create an owner-only (0600) JSON plan outside the runtime/worktree with exactly `database`, `session`, `base`, `approval`, `command` (argv array), `seconds`, `command_approval`, `proposal` (the same reviewed edits object). Set `OPENCODE_DB` to the canonical absolute path of the existing native database, not a new account or database. Start the existing governed TUI with `--native-budget-profile FILE --native-review-plan PLAN --session SESSION --project WORKTREE`. The plan must match the saved idle root and registered Git worktree. The launcher prints the private evidence path. Use the native palette or `/n10-review` once; `/n10-cancel` cancels the active job. Restart requires a new explicit plan; no queued or synthetic correction. A test failure is definite only within the independent validator's existing classification; a report is local validation evidence, not proof of settled native accounting.

New patch is included in the exact-tree verification and disposable OpenCode CI application/reversal; three native Job fixtures cover authorized definite failure, denied reservation and cancellation with uncertain settlement and no replay. A native loopback server fixture also exercises the real command endpoint, denied token, one-shot execution and duplicate denial using a synthetic local worker. Prior portable N10 regressions passed. New exact-head CI, actual TUI interaction with approved review, actual isolated worker integration and safe automatic correction remain unverified; N10 stays PARTIAL while N09 remains incomplete. No N11 work. Rollback by reverting this increment; no upstream pin, credentials or existing provider changes.



## N10 operator-bound native worktree validation — partial

Base CLI_OPEN `869b52d`; upstream source pin `c0ad18b402eb2827fc1ee71c171b1177b3fc02d1`. The existing supervisor now exposes `native-review` as an explicit operator command. It reads only the pinned native `session_v2` / `worktree` identity (read-only SQLite, no messages or provider credentials), requires a saved idle root session registered to a linked Git worktree and an exact HEAD, binds the independently approved proposal digest and exact command/deadline to that identity, and checks the binding before and after the existing isolated candidate validator. No automatic publication, model request, job scheduling or retry. Infrastructure exit codes 125–127, high codes and signals are uncertain, never correction feedback; definite failure feedback is bounded and secret-screened with no authority. The native database is an identity check, not a security principal or a lock; checks are point-in-time. The existing Bubblewrap, Git prospective-tree and publication gates remain independent. This is an operator-side integration with persisted native state, not a connection to live Session.Service, Job.Service, native TUI or automatic correction. N09 is still partial; do not enable re-dispatch on that basis.

Plan (no command execution): `bin/cli-open native-review --database /absolute/native.sqlite --session ses_ID --base BASE --approve REVIEW_DIGEST --plan /absolute/native-worktree -- python3 -m unittest`. Obtain the proposal approval through the existing `review-workspace` command. Inspect the plan, then repeat with `--approve-command COMMAND_DIGEST` instead of `--plan` and pass the same reviewed proposal JSON on stdin. The native worktree must already exist. Validation is limited to the existing Linux unprivileged Bubblewrap boundary; no dependencies are installed. A plan is not evidence that the validator ran or that its command is safe; the operator must approve it. No change to the pin, providers, credentials or original TUI. Rollback by reverting this commit.

Offline regression suite `python3 -I -B -m unittest discover -s tests -p test_native_review.py` uses a real linked Git worktree and synthetic pinned-schema metadata; execution and post-run binding use a mock validator, not a sandbox or inference. Registered through the existing portable unittest discovery. Exact-head CI and native Job/TUI integration remain pending; N10 stays PARTIAL. Next work: qualify native Job/Session/Worktree service integration and bounded correction only through N09's durable admission. Do not advance to N11 on this evidence.


## N09 existing-session startup

N09 remains PARCIAL. The budgeted TUI requires an explicit existing session ID before rendering. The exact-pin native fixture now creates the session through the native API, reopens it in the governed TUI and checks that a missing session is rejected. Ordinary OpenCode still supports creating a session on the first prompt. Native dispatch, interruption and replay recovery through the TUI and full custom-transport coverage remain open.

## N09 governed native terminal regression

On baseline `a9df6dd` (OpenCode source `c0ad18b`), the existing N09 startup fixture now also runs the normal governed native TUI entry point in a Linux pseudo-terminal. It checks prompt rendering, clean terminal exit, release of the private ledger lock and zero startup/exit reservations. N09 remains PARCIAL. Session dispatch from the TUI, interruption/recovery through that entry point, and coverage of custom plugin and automation transports remain open.

## N09 Copilot auxiliary provider dispatch and CI context repair

Run 46830232618 passed all profiles. Run 46831121935 Portable failed at git diff --check because a new unified patch blank context line had a trailing space; fixed the exact line, not the whitespace gate. The pinned GitHub Copilot plugin issues utility titles and auto routing as direct requests outside the session model admission. Propagate the native binding into request-shaping and model resolution hooks. Bound Copilot titles now use the normal native budgeted title path; bound Copilot Auto is explicitly refused by the resolver and the plugin never calls its auxiliary /auto endpoint under binding. Explicit Copilot models keep normal routing, OAuth and budget admission. Unbound behavior stays unchanged. Added the real plugin fixture proving unbound utility dispatch and bound title/auto suppression and registered it in OpenCode CI. This deliberately does not claim Copilot Auto, Claude Agent SDK, arbitrary direct plugin fetch or every third-party SDK is covered; no silent fallback. User deferred Windows/macOS N09; Linux only remains the qualification target. No inference, credentials, pin or N10 changes. Exact-head CI pending.

## N09 provider wire expansion — Linux scope

Operator explicitly deferred Windows/macOS N09 activation; retain the existing Linux x86_64 trust boundary. The previous compaction repair run 46829727403 passed Portable, Linux and OpenCode. Native gzip/Zstandard JSON compression now records bounded provenance by the original body object and exact compressed bytes; admission rejects arbitrary compressed replacements, validates the original JSON, charges the greater of wire and JSON bytes, and still hashes the actual wire. This supports the pinned ChatGPT OAuth default encoding without disabling compression or trusting an arbitrary decompressor. Google Interactions nested generation_config.max_output_tokens and candidate_count and Bedrock body modelId/path identity are covered in the shared projection. Provider-specific model paths are restricted to model/models/deployments segments. Added synthetic native gzip/zstd, unrecognized compression rejection and Google/Bedrock nested-cap/identity regressions. No live inference, credential changes or pin changes. Unknown custom/agent transports, provider-specific pre-dispatch hooks, unbounded model routes and full TUI qualification remain open; this increment does not claim universal qualification. N10 unchanged.

## N09 final wire fan-out admission

The native budget projects the output cap from the final serialized request, not just catalog defaults. A per-candidate cap is not an aggregate cap: the host projection now refuses multi-candidate `n`, `best_of`, candidateCount (including generationConfig), candidate_count, num_return_sequences and num_generations overrides, as well as non-integer/synthetic one-values. The existing model and output-cap identity checks remain in force. Added a focused offline native projection regression to the existing N09 AI SDK CI suite, covering valid single-candidate bodies, fan-out rejection, conflicting or oversized caps and mismatched wire models. No new inference or pin change. This is a targeted admission hardening, not universal provider protocol coverage; exact-head CI and remaining N09 qualification gates remain pending.

## N09 CI repair — native compaction API

Run 46828615980 passed Portable and Linux but failed OpenCode in both newly registered compaction fixtures: the pinned `LLMClient` facade exposes `stream` and `generate`, not `compact`. The pinned public Effect API `ai.compact` delegates to the same native service `compactRequest`; both fixtures now use that API. The negative test additionally requires a typed InvalidRequest, exactly one reservation attempt, and zero transport dispatches, rather than accepting any typed failure. The bounded trigger fixture retains its wire cap, checkpoint, terminal usage and order assertions. No tests skipped, no runtime policy weakened, no pin or credentials changed. Exact-head CI not yet observed; N09 remains incomplete pending the documented platform, transport and host coverage and interactive TUI qualification. No N10 work or live inference.

## N09 nested ancestry, auxiliary requests and private CLI qualification

Run 46827055391 passed Portable, Linux and OpenCode, including eleven focused native N09 tests (3 tool/host, 4 HTTP, 3 WebSocket, 1 actual loopback server with private SQLite owner). This increment extends the existing family scope to a verified ancestry chain of at most eight members; missing ancestors, cycles, mismatched session IDs and different locations are refused. Native Session.generate and title fallback no longer replay/switch models on failure under the budget binding; ordinary native operation is unchanged. Compaction preserves the bounded native trigger route where supported, selects the existing summary mechanism before dispatch for endpoint-only native routes without a wire output cap, and does not shrink/retry after a failed budgeted dispatch. It continues to charge the real model request and settles only with validated terminal counters. N10 owns subsequent safe retry policy.

Added focused native SDK-compatible HTTP admission/redirect/denial and bounded trigger/endpoint compaction fixtures, nested native ancestry and ledger tests, and a hosted startup test of the actual patched source CLI's private stdio server, verifying durable owner creation, unscoped dispatch denial and EOF shutdown. All tests are wired into CI. Source worktrees are now named by patch digest; preparation of a newer version does not overwrite or silently reuse an older candidate. No change to the pin, ordinary engine, account data or provider connections. No live inference.

Latest-head qualification is still pending. Supported source activation is explicitly Linux x86_64; it does not establish a macOS/Windows resource backend, universal provider-specific SDK/third-party transport support, hard aggregate CPU enforcement, or a sandbox for hostile same-user plugins. Full interactive TUI qualification, all provider routes and direct plugin/automation paths remain outside the evidence of the synthetic CLI/server tests. Do not report N09 fully closed until the mandatory contract is satisfied; no N10 implementation in this checkpoint. Preserve historical notes as historical rather than current status.

## N09 lifecycle, resources and WebSocket preflight — candidate

Run 46825489210 passed Portable (277 tests, two skipped), Linux and OpenCode (seven focused native tool/HTTP fixtures and exact patched-tree verification). This increment connects the existing resource governor and managed process owner to the opt-in native source TUI: inherited limits, shared concurrency slots, sampled CPU/RSS/process accounting, delegated cgroup support when available, session deadline, subreaper/PID-identity-safe descendant cleanup, and numeric-only diagnostic summary. There is no claim of a hard aggregate CPU quota or protection against hostile same-user native plugins. The original launcher remains unchanged.

The owner now validates scope and target through read-only preflight requests using the same durable ledger and verified ancestry; actual dispatch still requires a transactional reservation. The native session host checks prompt, generate, command, user-shell, skill and compaction admission; user shell holds an effect receipt through terminal handling. Unrelated or unavailable session scope is hidden by the existing not-found contract. A budgeted server refuses stateless text/image/decision/video generation because those routes lack a durable session identity. Ordinary unbound behavior is preserved. For bound WebSocket calls, preflight authorizes the final handshake URL before credentials can be sent, then reserves the final frame before send. Changed response hook objects/consumed bodies or rewritten receive frames fail closed instead of settling untrusted terminal evidence; unknown/error finish is not successful evidence. Native step recovery/retry is disabled under admission until N10 is integrated; existing unbound retries remain unchanged.

Added owner scope/target tests, a Linux managed deadline fixture, three native WebSocket boundary fixtures, and a synthetic loopback server test with the real private SQLite owner. All are registered in existing CI; no live provider inference or credential modifications. Exact-head results pending. Remaining gates: real patched CLI/TUI startup and recovery verification, additional AI SDK/compaction and subagent/job qualification, direct plugin/automation/provider-specific paths, host-wide policy bypass analysis and non-Linux resource backend. Some modes intentionally reject unqualified calls under binding. N09 remains incomplete; do not infer complete coverage from these new callsites. N07 auto and N10 remain gated. No pin change.

## N09 exact-source activation and CI whitespace repair — candidate

Added a separate verified source runtime under .fase1/opencode-n09, prepared explicitly with n09-prepare (optional explicit frozen dependency installation). The original pinned checkout and checksum-pinned binary are not modified. The launcher tui --native-budget-profile FILE --session EXACT_ROOT selects the patched native TUI and its private stdio server; it cannot silently fall back to the ordinary binary or managed daemon. The runtime derives the expected patched Git index from the pinned commit and all three patches in a temporary index, rejects tracked drift and unexpected non-ignored paths, verifies the Bun checksum, and requires a canonical owner-only budget profile and state outside the workspace/runtime. It passes only a private host descriptor to the server, with trusted owner paths derived from this checkout. The native server removes that descriptor from its environment. The profile is explicitly selected by the operator, not a project plugin or prompt. The source runner does not certify installed/ignored dependencies or an untrusted operating system. The native-only/default mode remains unchanged.

Run 46824827355 portable failed before tests at the whitespace gate (blank context lines in the new patch). Removed the trailing whitespace without disabling the gate. Linux passed; native CI was still running when this increment was written. Added offline exact-tree tamper and profile-permission/duplicate tests; existing OpenCode CI verifies the patched tree as well as running the native fixtures.

N09 is not yet production-qualified or complete. The activation path is now implemented as an explicit candidate, but end-to-end real server/TUI, all provider transport variants, direct non-session generation, retry/compaction/terminal identity and resource governor coverage still require work and verification. Unqualified routes are not represented as safe or supported; no live inference or account changes. N07 auto and N10 retry remain blocked. No upstream pin or ordinary executable digest changed.

## N09 native server host and nested tool wiring — candidate

Run 46823621152 passed all three profiles; the exact-pin patch and six new native tool/HTTP fixtures passed (2 + 4). This increment replaces the test-only reference with a host graph node, using SessionStore.get to resolve native session ancestry. The server supplies the existing private owner through its internal options; the location services capture the host binding, including detached child work. A private POSIX standalone server may opt in via CLI_OPEN_N09_PROFILE. The server consumes and removes the environment variable before boot, opens the owner using an owner-only absolute file and closes/aborts it at teardown; the client selects a private standalone server instead of attaching to an unbudgeted daemon. The profile is an operator trust boundary, never a model or project config setting. No credential change, provider setup or default activation. The existing tool admission now admits outer Code Mode and subagent operations and keeps separate bounded nested receipts. Background Code Mode scheduling has a separate receipt and the fetch extension reserves each dispatch, including redirects, after native permission checks. Existing serial profiles safely refuse nested admission; the concurrent ledger holds every full reservation. New native graph/nested fixture and all three patches are registered for hosted exact-pin tests.

This is source integration, not a qualified installed binary. The original pin and its launcher remain unchanged; a trusted reproducible patched-runtime path, profile provisioning/activation UX and comprehensive host, WebSocket/SDK, compaction, background jobs, plugin and resource governor coverage still need qualification. Direct host APIs outside session tool/model dispatch and third-party plugin transports are not yet fully covered. Do not represent N09 as complete or enable N07 auto/N10 retries on this evidence. New tests prepared; exact-head CI pending. Rollback by reverting this increment; existing ledger files and ordinary TUI are unchanged.

## N09 CI repair — exact pinned patch

Run 46822465169 passed portable and Linux; OpenCode failed at `git apply --check` for `packages/core/src/aisdk.ts:217` after the prior integration fixtures passed. The adjacent hunks shared context; regenerated as one hunk against the exact upstream pin and checked every old/new hunk count and original source range for the wire patch. No skipped checks or altered pin. New native tests still require exact-head CI execution; N09 remains incomplete.

## N09 wire admission and bounded concurrency — candidate

Extended the existing durable ledger (not a new database) with an optional, identity-bound max_inflight of 1–32. The previous serial profile and other ledger modes retain their original behavior. Full reservations remain charged; any uncertain or abandoned receipt blocks new admission, even after restart. Private stdio owner now tracks each receipt and settles independently; EOF preserves all unresolved receipts. Added Python tests for overlapping root/child requests, effects, aggregate caps, out-of-order settlement, and uncertainty/reopen.

The pinned n09-wire-admission.patch connects SessionModelRequest's primary/title/generate/compaction preparation to LLMClient's native stream/compact boundary, after the final HTTP request hook and before HTTP dispatch, and after the final WebSocket send hook and before sendText. A factory binds verified session ancestry, provider/model, actual URL digest, wire body bytes and an explicit output cap. The adapter retains the reservation on failure, cancellation, absent/invalid terminal usage or a second dispatch in one invocation; no ambiguous replay. The HTTP guard accepts only bounded uncompressed JSON requests with recognized cap/model shape; SDK routes outside the narrow candidate allowlist and endpoint compaction without a proven bound are denied under binding. Ordinary unbound behavior is unchanged. No provider/credential or pin changes. Native HTTP fixture tests and both patches are registered in hosted disposable exact-pin CI.

N09 still requires production host binding/activation, end-to-end WebSocket/SDK/compaction qualification and nested Code Mode/subagent/job/extension integration (the existing tool patch still denies outer orchestration under binding). Provider/plugin custom transport and response rewriting, request/attempt identity and retry policy, and platform-specific enforcement remain unqualified. The candidate must not be activated globally or used to claim complete protection. N07 auto and N10 retry remain blocked. Tests added, current-commit CI not yet observed; no live inference. Revert this increment to roll back without altering prior ledger files.

## N09 private owner and native tool admission candidate — partial

Added a private bounded stdio owner for the existing POSIX SQLite NativeFamily ledger and a trusted host client with explicit paths, minimal environment, no shell, bounded queue, response framing and deadlines. Incomplete operations remain uncertain. The exact-pin candidate patch connects Tool.Service's final resolved tool to reserve/settle through an interruption-safe scope with trusted native session lookup and parent/location binding. Native permissions remain authoritative; no binding leaves ordinary native behavior unchanged. The patch is not applied or activated in the production launcher. Under a test binding execute/subagent are denied rather than prematurely releasing an outer reservation.

N09 remains incomplete: actual HTTP/WebSocket/AISDK/endpoint compaction dispatch and terminal evidence, native host provisioning/lifecycle, nested/concurrent effects and auxiliary requests, plugin/fetch/job coverage, cancellation/recovery, provider and platform qualification. N07 auto and N10 retry remain blocked. No pin, credentials, provider connections or existing ledger profiles changed. Rollback: revert this increment. Python/Node owner regressions and native Tool.Service fixture are registered in the suite. Hosted CI checks the patch against the exact pin and temporarily applies/reverses it in a clean disposable SDK checkout. Tests prepared, not executed by this editor; inspect exact-head CI. Local GitHub DNS and Bun unavailable. Do not mistake candidate code for production integration.

## N10 review evidence checkpoint — partial

Commit 5afb449 requires a valid Git candidate tree identity and validated-candidate mode before returning review evidence. Earlier ed04021 reuses bounded secret-screened feedback for definite failures. Native Session/Job/Worktree wiring and regression execution remain pending. N09 still blocks automatic retries; no activation, inference, publication of candidate changes, credential or pin changes. N10 work authorized as an increment, not closure of N09.


## N09 dispatch scope checkpoint — partial

Commits be54425, 02d80a9 and dad5ed5 add trusted Python dispatch/effect scopes, fail-closed missing or duplicate terminal evidence, immutable validated usage counters and ancestry type validation. Commit 2bd2e9d adds offline mock-ledger regression fixtures (`python3 -m unittest discover -s tests -p test_native_dispatch_scope.py`). Tests not executed by editor; no native transport wiring or activation. N09 remains the next blocking implementation task: connect pinned native HTTP/WebSocket/AISDK and Tool.Service admission, verified ancestry, terminal usage and cancellation; preserve providers and permissions. N10 feedback commit ed04021 is partial and retries remain blocked. No inference, credential or pin changes.


## N11 checkpoint — partial

N11 partial: task_skills.ts validates selected virtual skill IDs, duplicates and aggregate context before native registration (32 skills, 64 KiB). Limits are candidate defaults for the supervised extension only. Ordinary native registry, plugin configuration and permissions unchanged. Not tested; native collision handling, ordinary context integration and positive/negative regression qualification remain pending.

## N10 latest checkpoint — partial

N10 candidate adapter `implementacion/supervisor/native_review.py` reuses candidate_validation.validate, checks declared session ID and expected Git base, projects exit status and digest evidence, and denies all correction retries. Not wired to native Session/Job/Worktree, not activated or tested. Trusted host identity and operator-bound command approval remain required; N09 blocks retries. No inference or credential changes. Next: complete N10 native wiring and tests before advancing.

Latest implementation checkpoint: N09 native family ledger increment, following `f8691a4`. Durable admission primitives implemented but not connected to native transport or tested. Read [CONTINUAR.md](CONTINUAR.md) for N10 and [INTEGRACION_NATIVA.md](docs/INTEGRACION_NATIVA.md) for gates. Verify actual main head and CI. N09 remains a blocking dependency.

---

# Current checkpoint — R9 stabilization

Baseline: `c07583c761d32ad1fc0a0eddd8ecca087be4f9d5`. [CI 46802023350](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/46802023350) passed portable, Linux and OpenCode profiles. OAuth was not live-qualified. This checkpoint adds focused corrections; exact-head CI pending at publication.

- Main is the integration branch. No pin or credential changes.
- Original TUI account launcher: OAuth browser handoff, catalog selection and explicit source disclosure consent. No generation during connection/catalog.
- Account composer: bounded general text, selected snapshot read, approved skills, bounded read batches, selective opted-in memory and textual analysis workers. Live SDK/account behavior remains a candidate.
- New fixes: shared known response snapshot mapping for account tool streams only; stable prior tool results; preserve primary tool/result slots before optional workers; stop tool replay when the reported output threshold has exhausted subsequent dispatches; display live account usage and unsettled request count.
- The reported output threshold is not a hard upstream token cap or billing meter.
- Qwen reasoning-only output and native tools remain unqualified. Pair Device browser companion needs trusted LAN HTTPS and actual device acceptance.
- Linux x86-64 normal user is the qualified platform scope; macOS/Windows/WSL, general shell/writes, native subagent delegation and other roadmap gates are not complete.
- Next: exact-head CI, local no-inference OAuth/catalog readiness and one explicitly approved combined real account test. No automatic retries.

Historical checkpoint entries are preserved verbatim in [ESTADO through c07583c](docs/history/ESTADO-through-c07583c.md). Consult targeted sections of the existing decision, test and architecture registers rather than ingesting their complete histories.

## R10 native-first launcher

Default launch now uses the real native OpenCode environment/project and preserves existing integration/model menus. Adds one optional CLI_OPEN settings command, not replacement provider commands. Supervised account/local modes remain separate and explicitly authorized. Native ordinary turns are not supervised. Exact-head CI and local visual verification pending; no provider requests or credential changes by editor.


## N03 — native session and history integration increment

Ordinary CLI_OPEN now forwards explicit --continue or --session selection to the pinned native root command, including native-only; incompatible supervised modes reject selection. The optional settings panel reads current native session/cache metadata without copying transcript text or creating storage. Native upstream may create an absent explicit session ID; no automatic prompt or migration. Code integrated for this increment; tests added, not executed by editor. Overall N03 remains partial until native persistent supervised continuity, cancellation/recovery and N09 admission equivalence are verified. No runtime/pin/provider changes. See docs/INTEGRACION_NATIVA.md.


## N04 — native project memory increment

The native settings menu now supports explicit local retrieval/preview, save and forget using the existing private store. Draft disclosure remains manual; no automatic context injection, report copy or model dispatch. Project/session location matching rejects other projects and workspaces. Code integrated for this increment, tests added but not executed; overall N04 partial. See docs/INTEGRACION_NATIVA.md.

## N05 — native context and compaction increment

Native server plugin source uses pinned context/compaction/generate hooks; opt-in exact adjacent plain system text deduplication and numeric-only metrics. Read-only config generator; optional native background compaction setting. No config modified or runtime activated by editor. Tests added, not executed; N05 partial, N04 automatic memory and N09 still pending.

## N06 — native adaptive reasoning increment

Opt-in server model.resolve plugin reads the native active context, classifies user intent locally and selects only declared variants within an operator-configured cap for exact model/provider pairs. Explicit variants and auxiliary/child sessions remain native. Read-only config generator; no activation, external requests or tests executed by editor. N06 partial; N09 admission and provider verification pending.

## N07 — native delegation policy increment

Optional native tool pre-execution guard and narrowing permission hook for existing subagent. Explicit manual task, root/location/model checks, bounded local admission count; auto blocked pending N09. No duplicate agent engine, no actual activation or inference. Native Job/Subagent semantics unchanged. Tests prepared, not executed by editor; N07 partial, no durable aggregate budget/cancellation qualification.

## N08 — native Code Mode execution candidate

Native interpreter construction limits and source bound in codemode-execution.patch; no new executor, no permission changes, no activation. Native regression fixture added within patch. Per-program limits are not an aggregate budget or complete output/network bounds. N09 remains blocking.

## N09 — family budget increment

Existing task ledger extended with an isolated native family profile and request/effect reservations, exact scope, conservative serial accounting and uncertain recovery. NativeFamily adapter requires trusted host identity. No native dispatch wiring, activation or inference; N09 partial and N07 auto remains blocked. Tests added, not executed.
