# Continue CLI_OPEN — native integration handoff


## N10 native Job and TUI candidate

Prior exact-head run [46834036755](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/46834036755) passed Portable, Linux and OpenCode for `4ead6d7`. This increment adds the pinned native server Session command handler and native TUI palette/slash actions `/n10-review` and `/n10-cancel`. The trusted launcher provisions one private, preapproved plan outside the project; the ordinary TUI is unchanged. The reserved command names are intercepted before model dispatch, checked against the exact session and a one-shot private capability, and run through existing Job.Service.start/wait/cancel and N09 effect reservation/settlement. The worker calls the independent existing sandbox validator, never passes raw feedback into a model or native job log, and writes an owner-only evidence file. No automatic retry, recovery descriptor, publication or provider request. The local TUI shows fixed pass/fail/uncertain status; cancellation is uncertain. Same-user plugins are not isolated by a private file; explicit operator plan approval is the authority, not the capability or database. N09 resource and transport limits remain unchanged.

Activation: prepare the exact pinned source again (`n09-prepare --install-dependencies` only with dependency-install approval). Use the existing `native-review --plan` command to obtain the exact command approval, then create an owner-only (0600) JSON plan outside the runtime/worktree with exactly `database`, `session`, `base`, `approval`, `command` (argv array), `seconds`, `command_approval`, `proposal` (the same reviewed edits object). Set `OPENCODE_DB` to the canonical absolute path of the existing native database, not a new account or database. Start the existing governed TUI with `--native-budget-profile FILE --native-review-plan PLAN --session SESSION --project WORKTREE`. The plan must match the saved idle root and registered Git worktree. The launcher prints the private evidence path. Use the native palette or `/n10-review` once; `/n10-cancel` cancels the active job. Restart requires a new explicit plan; no queued or synthetic correction. A test failure is definite only within the independent validator's existing classification; a report is local validation evidence, not proof of settled native accounting.

New patch is included in the exact-tree verification and disposable OpenCode CI application/reversal; three native Job fixtures cover authorized definite failure, denied reservation and cancellation with uncertain settlement and no replay. A native loopback server fixture also exercises the real command endpoint, denied token, one-shot execution and duplicate denial using a synthetic local worker. Prior portable N10 regressions passed. New exact-head CI, actual TUI interaction with approved review, actual isolated worker integration and safe automatic correction remain unverified; N10 stays PARTIAL while N09 remains incomplete. No N11 work. Rollback by reverting this increment; no upstream pin, credentials or existing provider changes.



## N10 operator-bound native worktree validation — partial

Base CLI_OPEN `869b52d`; upstream source pin `c0ad18b402eb2827fc1ee71c171b1177b3fc02d1`. The existing supervisor now exposes `native-review` as an explicit operator command. It reads only the pinned native `session_v2` / `worktree` identity (read-only SQLite, no messages or provider credentials), requires a saved idle root session registered to a linked Git worktree and an exact HEAD, binds the independently approved proposal digest and exact command/deadline to that identity, and checks the binding before and after the existing isolated candidate validator. No automatic publication, model request, job scheduling or retry. Infrastructure exit codes 125–127, high codes and signals are uncertain, never correction feedback; definite failure feedback is bounded and secret-screened with no authority. The native database is an identity check, not a security principal or a lock; checks are point-in-time. The existing Bubblewrap, Git prospective-tree and publication gates remain independent. This is an operator-side integration with persisted native state, not a connection to live Session.Service, Job.Service, native TUI or automatic correction. N09 is still partial; do not enable re-dispatch on that basis.

Plan (no command execution): `bin/cli-open native-review --database /absolute/native.sqlite --session ses_ID --base BASE --approve REVIEW_DIGEST --plan /absolute/native-worktree -- python3 -m unittest`. Obtain the proposal approval through the existing `review-workspace` command. Inspect the plan, then repeat with `--approve-command COMMAND_DIGEST` instead of `--plan` and pass the same reviewed proposal JSON on stdin. The native worktree must already exist. Validation is limited to the existing Linux unprivileged Bubblewrap boundary; no dependencies are installed. A plan is not evidence that the validator ran or that its command is safe; the operator must approve it. No change to the pin, providers, credentials or original TUI. Rollback by reverting this commit.

Offline regression suite `python3 -I -B -m unittest discover -s tests -p test_native_review.py` uses a real linked Git worktree and synthetic pinned-schema metadata; execution and post-run binding use a mock validator, not a sandbox or inference. Registered through the existing portable unittest discovery. Exact-head CI and native Job/TUI integration remain pending; N10 stays PARTIAL. Next work: qualify native Job/Session/Worktree service integration and bounded correction only through N09's durable admission. Do not advance to N11 on this evidence.


## N09 existing-session startup

Use a persisted native root session when launching N09. A missing ID exits before the TUI opens. The next N09 test should drive a complete session turn against a loopback fixture and then verify denial, interruption and durable recovery.

## N09 governed native terminal regression

Run the checked-in N09 startup fixture with the exact patched source and pinned Bun, or use the OpenCode CI profile. Next cover an existing authorized session from the TUI against a synthetic loopback provider, including successful dispatch, zero dispatch on denial, interruption and reopening with unresolved usage. Provider qualification remains separate.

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

## Start here in a new chat

The user wants complete OpenCode plus CLI_OPEN improvements, integrated in its ordinary native engine, not a second CLI or a reduced OpenCode. The workflow is incremental: inspect current main, implement the next authorized component, document the precise code integrated and remaining gaps, publish to main without force when authorized, and reserve the comprehensive functional audit for the end. No external model inference is needed for these repository edits.

Read in this order:
1. [ESTADO.md](ESTADO.md) — checkpoints; verify actual HEAD and CI, not just this text.
2. [Mandatory native integration N01–N18 and implementation register](docs/INTEGRACION_NATIVA.md) — current requirements and status.
3. [Original technical integration report](docs/history/INFORME_INTEGRACION_NATIVA_06915aa.txt) — user's historical research from 06915aa, with detailed native symbols, architecture, contracts, implementation plan and tests. Read targeted sections for the next subsystem.
4. [AGENTS.md](AGENTS.md) and relevant F7/decision/test registers — safeguards and implementation conventions.
5. [Final audit prompt](docs/PROMPT_AUDITORIA_FINAL.md) — use only after implementation, from the normal TUI, read-only.

## Current handoff — after N09 increment

- Native launcher restored; runtime reference established at 9885e15. Keep pinned OpenCode v2.3.2 (c0ad18b402eb2827fc1ee71c171b1177b3fc02d1) unless separately reviewed and approved. The global v2.4.3 and the historical dev checkout are not evidence about the pinned launcher.
- N03 increment (a27cb29): explicit native session selection/resume and native cache observation integrated in code, not fully qualified. Supervised persistence/cancellation/recovery and N09 still pending.
- N04 increment (a6233e4): explicit local memory retrieval/save/forget via native Settings integrated in code; manual draft disclosure only. Automatic, provider/destination-bound context injection remains pending.
- N12 candidate (5adb9a5): progressive MCP Code Mode patch and synthetic 2,500-tool test exist; not compiled or activated. MCP is a required optimization inspired by Cloudflare, not just native registration. Earlier CI failed a whitespace check; inspect exact current runs.
- N05 increment: native server plugin context-policy registers context/compaction/generate hooks, conservative adjacent plain system-part deduplication, numeric metrics, and read-only native-context-config fragment generator. Plugin activation and actual host tests remain pending; optional economy-compaction disables background summary precomputation only. No automatic memory injection or N09 enforcement.
- N06 increment: optional native server adaptive-reasoning plugin and config generator, exact model opt-in and effort cap, native declared variants, local heuristic, no extra inference. Not activated or tested; N09 and N17 remain pending.
- N07 increment: opt-in native subagent guard (manual explicit user task, root/location/model validation, bounded local admissions), off/auto deny; no worker loop or permission grants. Activation, tests and durable family ledger N09 pending; do not enable auto until budget/cancellation gates are qualified.
- N08 increment: codemode-execution.patch candidate for native interpreter construction limits and input size, with upstream harmless fixture. Patch text checked, not compiled or active; existing direct mode, Tool.check and permissions unchanged. N12 catalog patch separate.
- N09 increment: existing SQLite ledger native family profile and NativeFamily adapter, durable serial request/effect admission and conservative settlement. Not connected to native HTTP/WS/tool dispatch; verified host ancestry/destination and streaming terminal validation remain mandatory. N07 auto remains blocked.
- Next authorized development when the user requests continuation: N10 autocorrection and validation. Inspect report section 3.6 and development_flow.py, workspace_validation.py and native worktree/job boundaries. Reuse authorized validation and bounded feedback, no automatic publication, no retry after uncertainty, no budget bypass. N09 dispatch integration remains a blocking dependency for automatic retries or delegation; revisit before closure.
- Later: N10–N18 and unresolved N01–N04 gates as listed in the contract; dependencies may require N09 before other features can be fully activated. Preserve all existing providers (including 9Router), sessions, TUI, plugins, Skills, MCP and Pair Device. Keep the specialized supervised route isolated until equivalent protections are qualified.

Status language: `integrated in code — unverified` is not `functional` or `complete`. The final audit must explicitly distinguish native/supervised paths, synthetic/real-provider tests, and estimates/billing.

The archived report is a historical proposal, not a replacement for current evidence or requirements. The newer decisions in INTEGRACION_NATIVA.md and DECISIONES.md take precedence. Do not run the final audit or initiate external inference just to continue editing.

---

## Earlier operator instructions (historical)

Read [ESTADO.md](ESTADO.md) first. The baseline `c07583c` passed all three CI profiles; the current stabilization changes need their own exact-head CI. No live ChatGPT inference was performed by the update.

## Next operator steps

1. Update main with a fast-forward pull. Confirm the exact commit and CI.
2. Open `bin/cli-open` from a normal-user Linux terminal. Choose the supervised ChatGPT connection in the native TUI and complete OAuth in the browser. Catalog selection does not spend model requests.
3. Select the model and only the specific small, non-sensitive source snapshots and skills needed for the test. Explicitly decide whether remote memory disclosure and analysis workers are allowed.
4. Use a single ordinary prompt for the combined test. Check the live request counter, actual tool call evidence and private report. Never treat an asserted capability as execution proof.
5. Do not retry uncertain reservations or change the pinned runtime to conceal a failure. Distinguish provider, environment and CLI errors.

Use the historical [CONTINUAR through c07583c](docs/history/CONTINUAR-through-c07583c.md) for prior phase commands and evidence. The architecture and roadmap gates are unchanged.

## Native-first usage

Use `bin/cli-open` to see your existing native providers and models. `/cli-open-settings` opens the optional extensions, and `bin/cli-open tui --native-only` bypasses the additive extension. Do not run account inference just to verify menu layout. The earlier separate supervised account launcher remains available, but native provider switching must not prompt for its source scope.


## N03 native session increment

Use `bin/cli-open tui --continue` or `bin/cli-open tui --session ID` for native session selection. Open CLI_OPEN Settings > Native session and history to inspect cached counts without copying history. No inference is required to inspect the UI. Do not run the final audit yet: N03 is partially integrated, not verified, and other N01–N18 gates remain open.


## N04 memory increment

Open CLI_OPEN Settings > Native project memory in the original local project. Retrieve a bounded draft, save a note explicitly or forget by entry ID. Review and manually submit only authorized text in the original composer. Do not treat this as an automatic memory hook or provider qualification.
