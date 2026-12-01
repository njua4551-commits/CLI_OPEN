# Technical decisions

## Capability awareness and execution reliability

**Design baseline.** This section fixes the contracts for the phase that follows audit `c4b2b8a`. It does not claim implementation. The audit measured model behavior; the phase fixes the integration surface around the model.

| Capability | Classification | Planned contract |
| --- | --- | --- |
| Dynamic identity | IMPLEMENTED | `capabilities.py` renders a bounded block from effective settings (engine revision, model/provider, OS and architecture, profile, scope, budgets, isolation, memory state, supervisor authority). The provider boundary appends it as an additional system-level message. It is not user content, so selected files cannot replace it, and it contains no credentials or private state paths. |
| Capability registry | IMPLEMENTED | One deterministic inventory built from supervisor options and profile flags. `bin/cli-open capabilities [--profile file-read\|project-read\|responses\|informational]` exposes it without inference. It reports `read` available and `skill` denied in the default profile, and lists operator-only, disabled, unverified and not-implemented capabilities separately. |
| Tool exposure | IMPLEMENTED | `task_request_policy.mjs` filters the provider request to the authorized names and rewrites `read` for the single-file scope, including a `path` enum of `input.txt`. Engine permissions remain the execution authority; filtering is presentation, not a second permission system. A hidden tool is never treated as authorized. |
| Execution guard | IMPLEMENTED | Consecutive identical tool calls are counted across requests; a changed argument such as a paginated offset resets the count. At the limit (2–8, default 3) one request is sent with tools removed and a textual instruction. `--no-loop-rescue` fails explicitly instead. Budgets, permissions, cancellation and deadlines are unchanged. |
| Informational queries | IMPLEMENTED | `run --informational --prompt ...` reuses the gateway, task ledger and governor with no source argument, zero tools and no read-completion check. It still binds a prompt digest and enforces the resource governor; file, review, remote, recovery, tool and delegation options are rejected. Real read tasks keep every existing check. |
| Output limits | CONFIGURABLE | Task-aware ceilings in the existing profile bounds (for example 256, 512 or 768 tokens) rather than a global increase. Record provider `finish_reason` when supplied and treat truncation as an explicit diagnostic. |
| Local continuity | PARCIAL | Reuse native sessions and compaction before adding a new conversation store. The audited `run` channel opens a fresh session per invocation; continuity remains unqualified and is not silently emulated. |
| Capability broker | NO IMPLEMENTADA | A broker would connect the model, registry, supervisor, permissions, TUI, tools, skills, subagents, Code Mode, memory, MCP and providers. It must not own an independent policy. It is deferred until the registry and exposure contracts are validated. |
| Activation and authorization | NO IMPLEMENTADA | Discovery, activation and execution authorization are separate decisions. Model-initiated activation is deny-by-default and must be checked against the effective policy. Temporary, operation-scoped grants and revocation reuse native TUI dialogs when a trusted channel exists. Rejections are not retried automatically. |
| Privileged broker | BLOQUEADA | Linux Polkit/Askpass, Windows UAC and macOS Authorization Services require an OS-owned trusted channel, operation binding and credential isolation. The model must never receive, read, store or log credentials or reuse a grant outside its scope. Cross-platform evidence is absent, so real administrative elevation stays with the user. |

Implemented boundary: `capabilities.py`, `task_request_policy.mjs`, `task_owner.py`, `task_run.ts` and the read-only `capabilities` command. Deterministic fixtures are `test_capabilities.py`, `task-request-policy.test.mjs`, `cachyos-run.py` (wire assertions), `cachyos-loop.py` and `cachyos-consult.py`. The identity block is appended on every provider request, adds roughly 300–400 UTF-8 bytes plus the actual tool line, and is not duplicated when already present. The recovery binding includes `[loop_limit, loop_rescue]`; state created before this checkpoint is rejected.

Resolved contradictions: a capability appearing in an inventory or prompt is not implemented or authorized; discovery is read-only; activation never implies execution permission; the broker is not a new supervisor; and no new session system is created before the pinned native one is evaluated. The phase keeps `find-skills` untouched and does not replace OpenCode, duplicate the supervisor or weaken Bubblewrap.

## Native TUI control center preview

**EXTENSIBLE / PARCIAL.** Pinned OpenCode `packages/plugin/src/tui/context.ts` exposes native palette/slash commands, select, prompt, confirm and alert dialogs. `packages/plugin/src/host.ts` resolves a local TUI-only entry and `packages/cli/src/config/config.ts` accepts `OPENCODE_CLI_CONFIG_CONTENT`. Reuse these interfaces instead of implementing a second renderer or forking the engine. The adapter uses fixed argv, no shell, selected files, explicit confirmation and existing supervisor commands. It preserves private successful reports and requests cancellation through the child supervisor. Native composer and native session controls are not wired to supervised execution; an isolated native UI configuration is not itself a security boundary. The native host runs without imported account credentials. Do not expose an unrestricted native composer as a supervised session. Native interactive behavior, real account usage and complete lifecycle qualification remain pending.

## Scalable supervised task contracts

| Capability | Classification | Owning contract |
| --- | --- | --- |
| Native inference | EXTENSIBLE | `run --budget-profile small\|normal\|extended` selects request bytes, JSON response bytes, SSE bytes, history items, generation tokens and lifetime request, byte and output reservations. Use both model-limit flags for operator-declared capabilities. Extended requires those declarations. Existing runs without declarations retain the conservative 16,000 context and 256 or 512 output fallback, marked as legacy policy. |
| Native Responses | EXTENSIBLE | The guard checks the same native wire budgets as the gateway and replays verified incremental SSE through the private anonymous spool. Durable gateway reservations count the greater of received and forwarded serialized bytes on every dispatch, including replayed history. Tool admissions remain journal-bound. |
| Text proposals | EXTENSIBLE | Literal non-overlapping hunks require a unique match in the captured, hash-bound source. Candidate amendments resolve against the last reviewed content and preserve other reviewed edits. The existing native editor runs in the disposable review worker, with Git base, source hash, approval digest and scope checks around it. |
| Candidate validation | EXTENSIBLE | Exact tree enumeration rejects links and submodules. A single Git batch child verifies blob framing, size and hash as it writes the read-only staging tree. The isolated worker gets a resource-admitted writable copy. The validator streams logs and retains bounded excerpts and a real exit code. [Git batch protocol](https://git-scm.com/docs/git-cat-file#_batch_output) |
| Paged reads | EXTENSIBLE | The host compares complete native read-result lines in the delivered provider transcript to the captured snapshot's normalized digest. Internal filesystem reads alone provide no coverage. Existing glob, grep and native pages remain the navigation tools. |
| Continuity | PARCIAL | Native OpenCode compaction requires an inference and has a separate disclosure surface. The text-only bridge uses deterministic relevance, deduplication, explicit omission counts and approved history forwarding. Project memory persists JSONL incrementally and has opt-in store and context ceilings. |
| Skills, read batch and delegation | CONFIGURABLE | The trusted operator can raise byte limits through `CLI_OPEN_SKILL_BYTES` (4–32 KiB capacity by default and maximum), `CLI_OPEN_CODE_MODE_OUTPUT_BYTES` (512–32768, default 4096) and `CLI_OPEN_OBSERVATION_BYTES` (128–16384, default 1024). Skills retain scope and content screening. Read batch remains limited to two reads and a one-second native execution timeout. SDK workers share gateway reservations. |
| Web compression | EXTENSIBLE | Scan adjacent Markdown blocks in source order. Preserve code fences and unique content. Allocate rewritten slices only when repetitions save space, and leave oversized individual blocks outside comparison. |

The ChatGPT plan text transport applies local byte and attempt budgets. Its preview contract omits `max_output_tokens`, so this route cannot guarantee provider-side token limits or billing after local cancellation. [OpenAI preview limitations](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations)

## Bounded extended text transport

**EXTENSIBLE.** Reuse OpenCode's pinned credential owner, model catalog, provider and text parser. CLI_OPEN owns byte admission, terminal validation, replay and report framing. A complete frame is decoded with strict UTF-8 after its delimiter. A reusable buffer scales with the largest admitted event. The transport counts UTF-8 text incrementally and joins bounded deltas once. An exclusive mode-0600 file is unlinked after opening, so the kernel reclaims it on close or process exit. Only the terminal-verified wire stream is replayed to OpenCode. The SDK answer must match the validated text. No tool execution or OAuth session admission is added.

| Boundary | Owning limit and decision |
| --- | --- |
| Text HTTP | CLI_OPEN previously capped serialized requests at 32 KiB, SSE at 256 KiB and generated UTF-8 at 8 KiB. Defaults are now 256 KiB, 16 MiB and 256 KiB. Caps are 1 MiB, 64 MiB and 256 KiB. A frame is capped at 2 MiB, sufficient for a 256 KiB answer serialized with up to sixfold JSON escaping plus framing. At most 131,072 data events are admitted. Spool size is also bounded by RLIMIT_FSIZE. |
| Source and input context | Explicit text file disclosure is up to eight paths and 128 KiB aggregate. This reuses the native project's existing byte scope. The UTF-8 request budget includes JSON escaping and 2 KiB of SDK framing allowance. Full-replacement proposal preflight leaves one quarter of the answer for growth. The 4 KiB human instruction, 4 KiB correction disclosure, and separate 8 KiB conversation replay window remain independent. Transcript storage remains 128 KiB and at most four retained pairs. |
| Local proposal and IPC | The text proposal parser receives the same answer cap. Other proposal entry points keep their qualified 8 KiB instruction-result cap. Workspace review allows eight edits and 256 KiB per file. Native text JSON reports allow 2 MiB. Development stage JSON envelopes allow 8 MiB each way to accommodate escaping, replacements and diffs. Exact candidate validation bounds the tree to 32 MiB and 4,096 files, uses a 64 MiB sandbox tmpfs and limits test logs to 64 KiB. |
| Gateway and durable task ledger | The separate Chat Completions and local Responses gateway provides configurable per-request bytes (128 KiB default, 1 MiB cap), per-response bytes (64 KiB default, 1 MiB cap), output tokens (512 default, 8,192 cap), message/tool counts and concurrency. Supervised run admits at most eight requests, 128 KiB cumulative request bytes and 4,096 output-token reservations. The native Responses guard independently uses 128 KiB request, 256 KiB response, 8 KiB tool arguments, 32 call slots and 64 tool declarations. These limits bind protocol validation or durable admission. Their limits stay separate from the text spool. |
| Native tools and reports | Pinned OpenCode read pages are bounded by line count and 50 KiB. The supervisor preserves the complete selected text page up to 64 KiB and permits 512 KiB for JSON encoding. Larger pages fail explicitly. Scoped file access stays at 256 KiB per file. Batch results, local skills, delegation and synthetic MCP retain their respective bounded permissions and effect budgets. |
| Retrieval and temporary resources | Memory storage is bounded at 4 MiB, with 8,192 characters per entry and context envelopes configurable between 128 bytes and 16 KiB (default 4 KiB). Token estimates use character counts and are separate from provider tokens. The task governor bounds CPU, process count, RSS and file size with current host detection. Default file size is 128 MiB. The anonymous SSE spool and process envelopes are cleaned when their descriptors close. |
| Provider | The ChatGPT plan route requires streaming with storage disabled and does not expose a strict `max_output_tokens` control. Provider context, account access, quota and token accounting are separate from CLI_OPEN byte budgets. A synthetic pass does not establish a live account's context window or entitlement. [Preview contract](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations) |

The diagnostics record wire bytes, generated UTF-8 bytes, data events, elapsed time and native process RSS. Peak RSS is the process high-water mark. The existing governor supplies process-tree enforcement. No log includes provider output or authentication headers.

## Supervised optional native capabilities

| Capability | Classification | Integration and boundary |
|---|---|---|
| OAuth tools | PARCIAL | The official preview accepts client functions but lacks a strict output cap. A supported native session binding with provider-owned credentials and durable admission remains unqualified. The text route remains available. |
| Code Mode | EXTENSIBLE | Expose a scoped Responses function backed by native `Tool.check`. Admit its outer call and both possible nested reads atomically. Keep native full execute and background jobs denied. |
| Skills | CONFIGURABLE | Explicitly snapshot selected skill documents and register virtual entries with a native plugin. Exact skill permissions gate content retrieval and virtual file reads are denied. |
| MCP | PARCIAL | Reuse the opt-in fixed native receipt probe and validate its operator-selected lifetime cap on invocation and recovery. Arbitrary MCP servers need their own reviewed process and effect boundary. |
| Delegation | PARCIAL | Use SDK sessions in the same read-only workspace with supervisor metadata and a bounded explicit handoff. The native `parentID` automatically delivered full results and awakened the primary session before supervisor dispatch. Share one authenticated gateway and terminate the scope as a unit. |

The new local Responses and delegation profiles start with fresh state. Workspace, policy and budget commitments gate compatible native read and synthetic MCP recovery. The operator may stop any active run, and the supervisor first requests host cancellation before applying its existing forced cleanup.

## Native Responses journal consistency

The native tool journal and gateway ledger share a private SQLite database. The journal stores a SHA-256 of the exact outgoing UTF-8 request. The gateway matches the pending round identifier and digest inside its existing immediate budget transaction. The guard requires a matching completed reservation before releasing tool-call SSE. No raw prompt, tool arguments or results enter these journal tables. A first result is observed from the trusted SDK; later replay must match its digest. Pending rounds and exhausted budgets stop the task.

The pinned Effect SDK exposes native sessions and host-owned fetch configuration. Its `experimental.generate.text` client accepts a prompt and model with no tool parameter. Official plan Responses admits client function declarations while omitting server-side tool and output budgets. A supported account-session binding with durable admission and provider-owned credentials has not been established. The qualified OAuth text path and the synthetic Responses path retain their existing scope. [Official preview contract](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations)

Native Code Mode is **EXISTENTE / CONFIGURABLE**. The equivalent workload uses two separate calls from a direct tool snapshot and one confined `Tool.check` program with two authorized nested calls. Available evidence covers native interpreter and permission behavior. Model-facing activation still requires durable per-operation admission and task-wide cancellation. Native MCP remains **EXISTENTE / PARCIAL**. The explicit synthetic allow policy is its process activation gate, and untrusted reply content is reduced to a fixed success or error. Native skill selection and supervised child session budgets remain open.

## Supervised native integration checkpoint

| Capability | Classification | Verified interface and remaining gate |
|---|---|---|
| Session and workspace | EXISTENTE | Pinned Effect SDK `OpenCode.create` exposes session create/get/move and registers trusted `workspaceProviders`. Reuse the supervisor, local Responses guard and durable ledger for selected reads. |
| Candidate editing and correction | PARCIAL | Reuse the native text route and supervisor's Git candidate and fixed test command. Programmatic edit is qualified only through the reviewed proposal path. The three-attempt coordinator has an invocation budget. Its OAuth correction state has no durable restart. |
| ChatGPT tool transport | PARCIAL | Official account Responses supports function and custom tools grouped in namespaces or added through `additional_tools`. HTTP uses complete stateless input, streaming and disabled storage. The preview omits server-side output-token and tool-call limits and hosted MCP. SDK text generation has no tool session. A credential-preserving interface with durable supervised admission remains unqualified. |
| Code Mode | EXISTENTE / CONFIGURABLE | Native `Tool.check` accepts a tool list, permissions and per-program timeout, call and output limits. It has no task-wide aggregate memory quota. Production activation still requires shared admission, cancellation and resource qualification. |
| Skills and MCP | EXISTENTE / PARCIAL | Native skill permission filtering and MCP lifecycle exist. Production recovery covers the scoped synthetic MCP effect. Selective production activation needs authorization, input/result validation and context bounds. |
| Child sessions | EXISTENTE / PARCIAL | Native delegation exists. Shared budget, recursion limits, permission inheritance, concurrency and coordinated cancellation still need supervisor qualification. |
| Text continuity | PARCIAL | The approved local transcript and the native SDK session interfaces solve different parts of continuity. Reuse native sessions when a credential-preserving supervised route qualifies. |

[OpenAI preview limitations](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations) · [OpenCode provider documentation](https://opencode.ai/docs/providers/#chatgpt)

## CachyOS Responses tool guard checkpoint validation

The qualified OAuth path remains text-only. Native Code Mode permission and call-budget evidence comes from the local SDK fixture. Live development used one reviewed text proposal with an operator-selected Bubblewrap test.

## CachyOS x86_64 · Responses and ChatGPT release validation

Keep the loopback Responses tool path and the account-backed text path under their existing admission rules. The ChatGPT lifetime budget rejected a third chat turn before transport. A separately authorized development request validated a candidate with the operator-selected test in the isolated workspace. [Evidence](PRUEBAS.md#cachyos-responses-and-chatgpt-release-validation)

## Native capability reuse after the Responses declaration update

- Supervised OAuth tools — `PARCIAL`. The loopback gateway admits bounded function declarations and OpenCode owns tool permissions. A supported credential-preserving OAuth transport for supervised sessions still needs qualification.
- Native sessions — `EXISTENTE`. The pinned SDK exposes `sessions.create`, `sessions.get` and `sessions.move`. The continuity commands use a bounded local transcript. Restart recovery for a native supervised OAuth session remains open.
- Code Mode — `EXISTENTE`. Reuse native `execute` after qualifying per-tool permissions and shared budgets for bundled execution.
- On-demand MCP — `EXTENSIBLE`. Reuse native MCP and tool search. Synthetic Responses declarations exercise the wire layout. Production activation still requires permission, budget and recovery evidence.
- Skills — `EXISTENTE`. Reuse native skills and commands. Supervised activation needs qualification.
- Subagents — `EXISTENTE`. Reuse native child sessions and worktrees. Supervised delegation needs shared budget and cancellation evidence.
- Bounded correction — `PARCIAL`. The current coordinator supports up to three explicitly approved attempts with bounded test feedback and isolated validation. Account-backed multi-attempt qualification remains open.

## Supervised Responses media type

The loopback relay compares the SSE media type case-insensitively and keeps its existing checks for HTTP status, stream events, completion, and the exact configured model. The supervisor retains native OpenCode permission and tool execution, with gateway-owned budgets. Account-backed supervised tools still require qualification through the native OAuth interface. [HTTP media types](https://www.rfc-editor.org/rfc/rfc9110.html#section-8.3.1)

## ChatGPT response media type and model identity

Classify the response media type for bounded diagnostics. Pass a body to the native SDK only after capped reading and SSE validation. Resolve enabled OpenAI model aliases with the pinned SDK catalog, enforce the resolved slug on the request, and admit only explicitly evidenced snapshot identifiers in the response.

## Pre-publication validation and bounded correction

The prospective tree is assembled with the same temporary-index function used by reviewed publication. It has no ref until explicit approval. Validation snapshots exact regular tracked blobs instead of Git archive export transformations. The existing bounded Bubblewrap runner is reused. The text development coordinator is **PARTIAL**: it orchestrates reviewed proposals and fixed operator-approved tests, not native autonomous tools. Explicitly approved absent paths may be created in addition to selected tracked sources. Each inference or test admission runs in a fresh managed child because the existing governor sets inherited hard limits. The model cannot choose commands or grant itself additional source access. A second model request requires explicit feedback disclosure authorization and a definite test failure. Transport failures and stale sources stop. The model receives bounded test output as untrusted data. Native OAuth tool admission and persistent session integration remain **BLOCKED** on their existing security gate; Code Mode and general MCP/skill activation remain **IMPROVE**. The native find-skills mission is **DEFERRED** to CLI_OPEN itself.


## Local profiles and skill catalog

A local profile is an operator-selected input to the existing task owner. It supplies a model ID and loopback port. The schema has no credential, URL or permission fields. Catalog search reuses Vercel's public search endpoint with a fixed HTTPS destination and bounded response and time. Discovery and native skill activation have separate boundaries. [Vercel finder source](https://github.com/vercel-labs/skills/blob/main/src/find.ts)

## ChatGPT OAuth transport boundary

The native Token Sharing implementation is **EXISTENTE**. The dedicated text adapter is **PARCIAL**. It waits for the embedded SDK's same-location model catalog before querying the integration registry because the integration endpoint can read before plugin activation. The private database persists across invocations. Each SDK host starts in a disposable workspace with isolated home and configuration paths. The fetch guard admits one approved text request and forwards its response to the SDK only after terminal SSE validation. The SDK retains ownership of browser consent and credential refresh. The existing Git review and resource admission handle proposal review and local limits.

The general supervised OAuth path remains **BLOCKED**. The current durable budget and tool owner use a private network namespace and an authenticated loopback gateway with a task credential. The pinned Token Sharing provider resolves and attaches its OAuth credential inside its trusted SDK host. Its text generation API supplies no tool session, and the qualified gateway has no native credential-preserving provider adapter for external Responses. Changing the endpoint or enabling a native session would alone leave the durable admission and credential isolation requirements unmet.

The successful OpenCode v2.4.2 native comparison reused its account configuration. The supervised entry point in `implementacion/supervisor/task_owner.py` creates a dedicated SDK profile pointed at the authenticated loopback gateway. The external gateway transport in `implementacion/gateway/remote_transport.py` admits a fixed HTTPS Chat Completions route with `CLI_OPEN_REMOTE_API_KEY`. OpenCode's native ChatGPT provider owns the OAuth credential and uses a Responses flow. The synthetic Responses listener covers local protocol handling and does not authorize account-backed traffic.

The missing interface is the supported handoff from native OAuth-backed provider requests to supervised admission. The observed result is an integration gap, with native inference working in isolation. Keep OAuth tokens inside the native credential service. A future integration must preserve existing permission, reservation, deadline and cancellation behavior.

## Selected project snapshots and reviewed validation

Project search is **EXTENSIBLE** through the existing OpenCode workspace driver and ripgrep spawner. The user selects canonical relative paths, and the supervisor snapshots only those files before allocating the SDK workspace. The filesystem adapter resolves only snapshot entries. The spawner maps native glob and grep arguments to an allowlisted ripgrep command in the private worker namespace. The durable task ledger binds the snapshot digest to a fresh local session.

Multi-file proposals reuse the review-and-publish policy. Each replacement names an explicitly selected source that the model read. The supervisor checks the captured source signatures and Git base before and after isolated review. Validation runs an operator-selected command on the commit identified by the review ref, with explicit output and time limits, a bounded writable tmpfs and an archive limit.

## CachyOS run and native capability audit

The supervised adapter requests ascending native message order before extracting the answer after the read. The authenticated gateway uses HTTP 429 for exhausted task reservations. The adapter maps that response to a terminal SDK error to avoid provider backoff and preserves the gateway's existing HTTP contract for other clients.

Chat Completions SSE uses incremental reads and buffers incomplete lines until validation. A supervised run may select a provider inactivity timeout between 1 and 300 seconds. The supervisor clamps it to the configured task duration and retains its independent overall deadline. The CPU model server launched by the opt-in fixture runs outside the task resource governor.

Structured local proposals are opt-in for providers that can generate against a JSON schema. The adapter lets OpenCode select and execute the native read. Once the isolated driver has returned the full source, the adapter requests a JSON replacement with tool selection disabled. The existing stale check, schema validation and human approval digest still gate publication.

At the pinned OpenCode revision, `codemode/tool.ts` builds a native catalog and search index, and `codemode/instructions.ts` presents schemas on demand. These remain **EXISTING**. Native subagent lifecycle and skill permission filtering are also **EXISTING**. Optional MCP lifecycle and context limits remain **IMPROVE** under the F8.3 plan. The general supervised profile still needs qualified invocation permissions, nested accounting, cancellation and network boundaries before activation.

Vercel's MIT-licensed skills CLI lists OpenCode support and implements query-based discovery on Skills Directory. The interactive finder can lead to installation when a result is selected. CLI_OPEN documents the browser catalog as the discovery entry point. Native supervised skill activation remains pending. [Vercel skills](https://github.com/vercel-labs/skills) · [Finder source](https://github.com/vercel-labs/skills/blob/main/src/find.ts)

- **D01 · Engine and scope.** OpenCode supplies the existing CLI, TUI, sessions, and extensions. Codex develops the project. Keep the original clone in place and use a separate copy for tests. The core is outside the change scope.
- **D02 · P-1 base.** Qualify `v2.3.2` at `c0ad18b402eb2827fc1ee71c171b1177b3fc02d1`. Advancement depends on qualification results. [Official release](https://github.com/anomalyco/opencode/releases/tag/v2.3.2)
- **D03 · Continuity.** The containing directory has its own Git repository, excluding `upstream/` and temporary `.fase1/`. Start at `ESTADO.md`. Preserve milestone rationale, changes, and evidence in `docs/`, and request review of any evidence that conflicts with an approved decision.
- **D04 · Baseline.** Reuse CI build and lifecycle tests. Keep `dev:live` out of the private session because it connects to the existing service. Verify flags against the exact binary.
- **D05 · Public repository.** The user chose `https://github.com/njua4551-commits/CLI_OPEN.git` for `origin`. Verify references and contents before publication. Preserve remote history and use a normal push when authorized.
- **D06 · Autonomy.** Routine actions and local commits are authorized within the active phase. Publication requires authorization. [Agent instructions](../AGENTS.md)
- **D07 · P-1 inference.** Use deterministic tests against a synthetic loopback API and a separately authorized OpenRouter test with `openai/gpt-oss-20b:free`. Use a USD 0 budget, synthetic fixtures, zero fallback, and `OPENROUTER_API_KEY` from the environment. Physical inference remained pending at this checkpoint. Treat Kaggle as an explicit remote destination. [Model and pricing](https://openrouter.ai/openai/gpt-oss-20b%3Afree/pricing)
- **D08 · Integration test.** Use the compiled CLI and its OpenAI-compatible provider. The fixture simulates the provider and decoy only. OpenCode runs native tools against synthetic files with private configuration.
- **D09 · Phase 2 gate.** The user approved Phase 2 to start automatically on P-1 acceptance. That authorization ended before Phase 3.
- **D10 · Proposed substitution.** `liquid/lfm-3-1.7b:free` had an endpoint with tool support and zero input and output price. Replacing the model in D07 required approval. [Endpoint catalog](https://openrouter.ai/api/v1/models/liquid/lfm-3-1.7b:free/endpoints)
- **D11 · Approved substitution.** Pin `liquid/lfm-3-1.7b:free` after approval and a price and tool preflight. If it becomes unavailable, record an active free candidate with tools and strong task capabilities. Keep inputs synthetic and disable paid fallback.
- **D12 · P0 supervisor.** Use Python's standard library for the minimal entry point. PLAN exposes two declared local operations. The supervisor owns policy independently of user input. OpenCode remains pinned for integration.
- **D13 · DIAG broker.** Reuse MCP stdio and the pinned client's legacy negotiation. Use Linux standard-library interfaces with a bounded catalog, no path parameters, and no external commands. Prioritize Linux x86_64 and preserve contracts for later Windows and macOS backends.
- **D14 · MCP integration.** Qualify discovery with the actual CLI and a synthetic provider. Accept and discard transport metadata. Limit arguments to an empty object.
- **D15 · Initial Linux isolation.** Test mandatory Bubblewrap namespaces and explicit mounts with synthetic data before connecting the product runtime. Product writes require complete qualification.
- **D16 · DIAG policy.** Use trusted configuration and disable project configuration. The built-in `skill` tool may appear in the catalog despite denied invocation. Verify authorization at invocation too.
- **D17 · Qualification launcher.** The supervisor runs a fixed Bubblewrap fixture and fails closed if the backend is missing, rejects namespaces, or times out. Doctor reports the effective environment. F5 started on a synthetic copy separate from the original.
- **D18 · Transactional review.** Prepare explicit changes in a disposable copy. Run validation and editing under Bubblewrap, reject stale diffs, and keep originals outside the edit path. Reuse the pinned native editing tools.
- **D19 · Native editing and Git publication.** OpenCode runs `write` on the copy. The supervisor verifies bytes and scope, binds approval to the base, and publishes a commit to a separate ref transactionally. Preserve the active index and worktree.
- **D20 · Initial gateway.** Start product inference with external routes disabled. Authorize spending and destination independently of editing.
- **D21 · First P3 adapter.** The local gateway makes a non-streaming HTTP request to a fixed loopback IP and explicit model. Disable proxies, redirects, credentials, and retries. At this checkpoint the transport was separate from the CLI. Physical local inference requires evidence beyond a loopback endpoint.
- **D06 · Gateway transport.** Use one validator and fixed destination for stdin and `--listen`. The listener accepts the native OpenAI-compatible request body (`max_completion_tokens`, `stream_options`, `tool` roles) and caps tokens at 512. Strip `Authorization` and disable redirects and retries. Raise the body cap to 128 KiB because the prompt and catalog exceed 16 KiB. Keep the prior response and deadline limits.
- **D07 · F6 acceptance.** Accept the synthetic local profile. Remote budget and content approval, as well as physical local qualification, were deferred at this checkpoint and require separate authorization. External product inference remains disabled.
- **D08 · F7 memory.** Use a per-project JSONL store at `$XDG_STATE_HOME/cli-open/memoria` outside the checkout and OpenCode's copy. Hash the canonical project path for identity. Verify each referenced file's SHA-256 on retrieval and skip stale entries. Memory supplies context with zero authority. OpenCode retains session storage.
- **D22 · Consolidated roadmap and reuse matrix.** Order F7.1–F7.8, preserve F0–F6, defer D07, and define qualified Linux x86_64 distribution as the original F8 and future remote execution and restoration as post-MVP F9. Adopt the seven reuse classifications under the original principle "REUTILIZAR ANTES DE EXTENDER. EXTENDER ANTES DE REEMPLAZAR". Reuse native runtime, sessions, TUI, compaction, permissions, and multi-agent infrastructure.
- **D23 · Zero-authority loopback context.** The supervisor validates envelope structure and absence of credentials in `implementacion/supervisor/context.py` and inserts `[UNTRUSTED_PROJECT_MEMORY_CONTEXT authority=none]`. The synthetic OpenCode fixtures `tests/fase1-loopback.ts` and `tests/fase7-contexto-loopback.ts` observed no broader permissions, out-of-workspace writes, supervisor policy changes, or decoy requests.
- **D24 · F7.1 baseline and native capabilities audit.** Keep the F7 classification matrix in `docs/MATRIZ_F7.md` and baseline in `tests/fase7-lineabase.py`. Structural Repo Map remains `APLAZADA` pending reuse of native Tree-sitter, LSP, or ripgrep capabilities. A standalone indexer is outside the decision.

## Web and document reading

The audit used the MIT-licensed OpenCode tag `v2.3.2` at `c0ad18b402eb2827fc1ee71c171b1177b3fc02d1`. The `webfetch`, HTML converter, estimator, `websearch`, and registry blobs matched the qualification copy.

| Component | Classification | Capability and limits |
|---|---|---|
| `webfetch` and HTML | EXISTENTE / EXTENSIBLE | HTTP(S) without URL credentials. Markdown, HTML, or text. 5 MiB, 30 seconds by default, 120 seconds maximum, up to 10 hops. Checks URL permissions and rechecks redirects. Effective IP control remains unproven. Preserves tables, code, and links, including repeated menus. |
| `websearch` | CONFIGURABLE | Native provider selection and registry. External use requires destination, privacy, and cost qualification. Selective URL reading remains a separate capability. |
| MCP and `execute` | EXISTENTE / CONFIGURABLE | Native registration and Code Mode. Full Code Mode can fetch subject to webfetch policy. Network capability in isolated profiles remains disabled pending qualification. |
| `read`, MCP resources, and outputs | EXISTENTE / PARCIAL | `read` paginates text and can attach local PDFs when the model supports them. `webfetch` rejects PDF and other binary MIME types. Large results have a preview and managed full output. Office extraction is pending. |
| Context, compaction, and cache | EXISTENTE / PARCIAL | Native length estimator, provider metrics where available, budget-based compaction, and prompt and Code Mode catalog caches. A URL extraction cache was not observed in `webfetch`. |
| Rendered navigation | AUSENTE in `webfetch` / APLAZADA | Fetches an HTTP document and converts HTML without JavaScript. Browser use remains unqualified for this route. |
| Crawl4AI | APLAZADA | Apache-2.0. Markdown, `fit_markdown`, BM25, and deterministic pruning. Playwright increases process and memory use. First test local filtering and preserve links, signatures, code, and tables. Reserve rendering for content inaccessible via plain HTML. [Source](https://github.com/unclecode/crawl4ai) · [Filters](https://docs.crawl4ai.com/core/fit-markdown/) |
| MarkItDown | APLAZADA | MIT. Local HTML, CSV, and document conversion. Separate extras for PDF, DOCX, XLSX, and PPTX. Consider Office and text PDF with local streams, decompression, time, and memory limits, and plugins disabled. Fidelity and overhead remain unmeasured. [MarkItDown](https://github.com/microsoft/markitdown) |
| Web2MD | DESCARTADA as a dependency | Markdown, CLI/MCP, and authenticated Chrome bridge. Duplicates native HTML conversion and expands privacy exposure. Integration license and consumption are unverified. [Web2MD](https://web2md.org/) |
| Firecrawl and Tavily | APLAZADA | Review implementation license, costs, destination, and data handling before comparing external retrieval and extraction. [Firecrawl](https://docs.firecrawl.dev/) · [Tavily](https://docs.tavily.com/) |

The optional deterministic candidate runs after authorized retrieval. The Effect SDK's `tool.execute.after` hook can modify a completed result before normalization. Qualification requires preserving full output, preview, provenance, and Code Mode budget enforcement. Reuse `Token.estimate`, model context limits, and managed storage. Use verifiable rules for repeated blocks. Future query-based selection should preserve whole sections, URLs and anchors, label partial output, and allow further retrieval. A future cache would require canonical URL, options, permission scope, expiration, invalidation, and size limits.

External retrieval requires qualification of source, effective destination, DNS, redirects, private network blocking, byte, page, and time bounds, and immunity to changes in permissions or tools from retrieved instructions. Keep Bubblewrap and restricted egress. Treat results as tool data with provenance and no authority. Use synthetic cases for secrets, parsers, compressed files, and adversarial content. The HTML baseline only verifies visible text retention and script exclusion.

## D07 · Native OpenCode Console access

Console is **EXISTENTE** in OpenCode. Free access from the independent gateway is **BLOCKED** by the access policy. The supervised route requires an admitted integration and qualification of authentication, destination, and budgets. SSE cancellation is **EXTENSIBLE** through downstream disconnect detection and upstream closure within current concurrency limits. [Console API](https://opencode.ai/docs/console/api/inference/)

## Web reading · Conservative compression (EXTENSIBLE)

The opt-in adapter uses the pinned Promise SDK hook `tool.execute.after`. It modifies the two normalized fields with the same successful HTML-to-Markdown `webfetch` text and preserves metadata, the original call, and permissions. It collapses runs of at least three identical paragraphs or link lines, keeps the first, records the count, and preserves surrounding order. Individual positions within a repeated run may be lost. The filter skips results above 256 KiB UTF-8, bounding work and memory without a separate timer.

Headings and unique sections are preserved. Lexical selection and BM25 await a relevance query, because omission can remove technical requirements. Noncontiguous duplicates and unique navigation or promotional blocks remain intact. Network controls, permissions, and managed output remain native. The filter performs no I/O and the content remains a tool result. Disable the plugin to restore original output. Crawl4AI and MarkItDown remain deferred candidates for rendering, structural extraction, and Office or text PDF. Neither was installed or measured.

### D24 · Partial path discovery

In the pinned engine, ripgrep-backed glob and grep, paginated read, compaction, session events, and output limits are **EXISTENTE**. Plugins and hooks are **EXTENSIBLE**. Agent configuration and discovery are **CONFIGURABLE**. Tree-sitter highlighting is **PARCIAL**. A public symbol/reference API and LSP service were not observed, so structural mapping stays **APLAZADA**. The stash preserves a separate AST/regex extraction and storage proposal.

The partial feature reuses ripgrep and selects lexical path matches without running project files or reading bodies for the listing. Names are recomputed per query with exclusions and without symlink traversal. Existing memory invalidation applies to notes. The envelope divides available bytes between paths and notes. Shared session budgets and the dependency graph remain pending.

### D07 · Native OAuth and loopback task reservation

Native ChatGPT OAuth is **EXISTENTE** in OpenCode v2.3.2. The gateway is **EXTENSIBLE** for local admission. The opt-in profile uses a separate ephemeral credential, cumulative listener budget, and retained reservations on failure. Input bytes have no guaranteed token equivalence. A listener represents one task. The approved ChatGPT route and usage reconciliation remain deferred. Later decisions qualify persistent deadlines and local restart.

### D07 · Task lifetime and conservative reconciliation

The authenticated listener exits at its task deadline. Authentication and route and body validation precede reservation, which precedes dispatch. Earlier errors consume no task budget. After reservation, the maximum stays consumed on success, failure, truncation, disconnection, or cancellation. Disable retries. A new task requires a new token and explicit budget. The local SSE contract remains stable. Reconciliation by actual usage and remote authorization remain pending.

### D07 · Durable task ledger

Use standard-library SQLite, an exclusive file lock, one private file per task, and explicit creation. The supervisor selects the file, ID, and profile. The ledger grants zero authority and stores no prompts, authentication tokens, or headers. Keep reservations through every state transition and store provider-reported usage separately. Close the task to new operations if reported output exceeds the reservation. A restart never reconstructs or retries a previous operation. The host clock and state directory are trusted dependencies.

### D07 · Native Responses on private loopback

Use a separate Responses listener profile. The client and provider retain native items and events. The gateway supports text and stateless function calls over SSE to a fixed route. The `response.completed` event verifies identity and records reported usage. Errors, early EOF, and incomplete responses preserve the reservation and mark it uncertain. The fixture's OpenAI key is ephemeral and independent of OAuth. External routing remains disabled.

### D07.3 · Native recovery and the ChatGPT boundary

Tool records and session resumption are existing capabilities. OpenCode publishes the call before starting the tool. Recovery converts streaming or running calls to interruption errors and preserves terminal results. Policy for the new run is configurable. An interruption error cannot establish whether a write reached disk. Exactly-once execution remains unproven for arbitrary mutating tools. Retain native storage and the gateway reservation ledger.

Native OAuth exists in the pinned engine. OpenCode documents account connection and model selection. The pinned implementation uses direct HTTP for ChatGPT sign-in and a separate destination for legacy Codex sign-in. CLI_OPEN uses a separate network namespace and a loopback gateway with an ephemeral task token. Direct transport would bypass gateway reservations, deadlines, usage accounting, and destination controls. Exposing credentials to the process that shares an environment with tools would increase the exposure. Defer the optional mode until an official route preserves network isolation, permissions, credentials, and budget. Account model availability and live inference remain unverified. [OpenCode providers](https://opencode.ai/docs/providers/#chatgpt)

### D07.3 · Synthetic MCP

Native MCP discovery, dispatch, and permission checks are existing capabilities. The fixture uses OpenCode's local stdio transport and two temporary-file barriers around a single append. It exercises the existing Responses and Bubblewrap profile. An interrupted or closed MCP transport cannot identify whether the server committed an effect. Preserve the native error and inspect the target state before authorizing a new mutating call.

### D07.3 · Permission barrier and publication boundary

The native session permission API is **EXISTENTE**. The Responses fixture reuses its pending request list, session interrupt, and one-time or reject reply. The synthetic MCP service records dispatch independently of the OpenCode session. Only a new call ID can represent the explicit equivalent follow-up. Native policy still applies to it.

The supervisor's copy and separate Git review ref are **EXISTENTE**. The publication fixture reuses the final source verification callback. The exact native edit validation-to-write interval and a supervised restart spanning both the runtime and its inference budget still require qualification.

### D07.4 · Composed launcher qualification

Reopen one native session and one existing task ledger after the supervisor launcher exits. Keep the current permission policy independent of persisted operation records. Record whether an old tool result was complete, denied, or uncertain before authorizing any new action. The fixture models recovery using the existing namespace and mount builder. Product task ownership, independent protection of trusted state, and graceful user-driven resumption require their own qualification.

Native edit's permission preview is computed from source contents before the approval completes. The pinned engine applies its remaining match and no-op checks to that snapshot. The write helper's lock coordinates engine writes and reads the BOM, but does not compare the full current contents with the preview snapshot. Keep native editing against live source outside the qualified CLI_OPEN edit path. The existing disposable-copy, source-verification, and separate Git-ref boundary avoids applying edits to the live worktree. Any upstream change needs its own approval and a controlled conflict regression. A last-moment reread alone cannot guarantee an atomic comparison with arbitrary external writers.

### D07.4 · Native ChatGPT boundary

Native subscription sign-in is **EXISTENTE**. The pinned local APIs expose the native method and can prepare and cancel the browser flow in an empty profile. The current authenticated gateway is **EXTENSIBLE** for qualified synthetic Responses. Real D07 remains **BLOCKED** until an official provider integration can keep OAuth and external network access on a trusted side and preserve Bubblewrap, destination validation, deadlines, cancellation, and the durable ledger. Native workspace/environment drivers warrant an interface audit before a possible simulated integration. An endpoint override by itself does not isolate credentials or tools. [OpenCode providers](https://opencode.ai/docs/providers/#chatgpt)

### F8.3 · Adaptive Tool Selection & Lazy Activation

Reuse native catalog and invocation, Code Mode schema lookup, agent filters, skill dispatch, permissions, MCP connection lifecycle, and context compaction. Treat model visibility, schema inclusion, and process startup as independently measurable. F8.0 establishes repeatable cost and outcome metrics. F8.1 supplies bounded admission and lifecycle ownership for optional activation. Parallel activation or worker expansion waits for F8.2. Manual activation and trusted policy remain authoritative. A standalone tool chooser or sidecar model is outside the proposed implementation. [Roadmap](../PLAN_PARA_CODEX.md#f83--adaptive-tool-selection--lazy-activation-proposed)

### D07.5 · Bind reviewed edits to source version

An approval binds the source file signature as well as the existing content hash. The signature includes device, inode, file mode, size, mtime, and ctime. Final verification reuses the same bounded, no-follow snapshot. The version stays internal to preserve the public review fields. Existing approval tokens require a fresh review. Source verification precedes the Git ref transaction, which publishes to a separate review ref. Arbitrary filesystem writers do not participate in that transaction, so this is optimistic verification with no live-worktree mutation. Direct native edits on concurrently mutable source remain outside the qualified flow.

### D07.5 · Disposable edit handoff

Keep the native editor in the existing private copy and scope its edit permission to the requested files. Reuse the bounded, no-follow snapshot on staged results after the worker exits. Construct a diff only when these bytes match the proposal that Git publication will use. Final source verification and separate-ref publication remain in the trusted supervisor. Native in-place edits outside CLI_OPEN are outside this containment.

### D07.5 · Native browser handoff

Reuse the native integration API to prepare and observe the official OAuth attempt. Pass the authorization destination directly to the selected Brave executable with its usual profile. Keep OpenCode state in a temporary profile with all tool permissions denied. Verification uses only integration and model metadata. Account recognition does not qualify real inference or the supervised transport.

### D07.6 · Scope of stop and search recovery

Unwind the actual supervisor command on SIGTERM so its subprocess and disposable workspace contexts run cleanup. A stopped review emits no approval. If an apply command stops near Git publication, inspect the review ref before authorizing any retry. Uncatchable termination and production ownership of a separately trusted task ledger are distinct cases. Keep native I/O instrumentation in tests and retain the result-persistence checks for the pinned native reader.

### D07.6 · Opt-in native OAuth continuity

Use OpenCode's native XDG data storage in a new profile under a user-selected private directory. Retain it only after successful consent and metadata verification. Never mount it into the supervised tool namespace or use it as gateway authentication. A failed diagnostic discards the new profile.

### D07.7 · Ledger restart admission

Reject a symlink as the immediate task-state directory before opening its ledger. The directory remains a trusted host deployment requirement. Restart may rotate the task bearer independently of the ledger, while the task identity, budget, and deadline continue to bind the persisted rows. The supervisor-owned service boundary is still required to qualify production recovery with protected state.

### F8 · Preliminary measurement boundary

Use a test-only allowlist of synthetic fixtures for independent measurement. Identify sampled processes by PID and birth time for CPU accounting. Report sampled aggregate RSS and launcher accounting separately. Keep the governor, concurrency defaults, production permissions, and F8 entry gate unchanged.

### D07.8 · Embedded workspace driver audit

The pinned OpenCode Effect SDK is **EXTENSIBLE** through `CreateOptions.workspaceProviders`. Its embedded host registers drivers, and `Environment` routes workspace-bound file operations and child spawning through the selected driver. The normal CLI registry is empty. Local MCP also has its own local driver path, and the embedded host starts the native suspended-session recovery sweep during initialization. The native service documents at-least-once recovery, so admission through the same budget by itself cannot guarantee that uncertain effects stay unrepeated. A trusted host proof must demonstrate coverage of every enabled execution path and defer execution until the current task policy and uncertainty have been reconciled. Passing an authenticated gateway credential into the current shared OpenCode and tool namespace fails the required separation.

### D07.9 · Gate the native recovery sweep before admission

Use the Effect SDK layer replacement to decorate the pinned `SessionRestart` service. The adapter holds the whole sweep, including its background recovery work, and gates the supplied workspace driver's lifecycle with the same deferred admission. Only the trusted admission code receives the session lookup before release. Rejection and interruption close the SDK scope. Production use requires a dedicated native database, a trusted configuration with other startup dispatch paths disabled, and an exclusive task owner that validates identity, permissions, and uncertainty before release. The SDK sweep is global to its database and retains its at-least-once semantics.

### D07.9 · Observe positional reads in the synthetic fixture

Use a test-only child tracer to observe successful `pread64` at the syscall exit boundary. A separate paginated case requires a nonzero offset. The production reader and supervisor isolation policy stay on their existing paths.

### D07.9 · Persist native owner binding in the gateway ledger

Use the existing SQLite ledger and its exclusive open lock to bind a task to the native session and workspace IDs. The opt-in schema version rejects reopening through the unbound profile. Persist only a digest per admitted listener credential and rotate the bearer on each new listener. Rejected owner or credential checks leave reservations untouched. A crash after admission burns that credential and the next qualified listener uses a new one. The trusted deployment provides the private ledger directory and keeps the gateway token outside the execution worker.

### D07.10 · Own a fresh read through the production supervisor

The opt-in Linux read task starts the persistent gateway and embedded SDK as supervised children. The SDK confirms possession of the listener bearer through an authenticated, budget-neutral HEAD request on its configured inference route. Only the trusted SDK receives the bearer. The workspace driver accepts one staged file and uses a fixed Bubblewrap command with bounded range arguments. The worker receives no state mounts or control channel. It checks separate PID and network namespaces, a minimal environment, and absence of the trusted state directory before reading. The public task entry point requires a fresh private state directory and rejects reentry while production effect reconciliation remains unqualified.

### D07.11 · Commit initial task admission atomically

Begin the SQLite transaction before schema creation. Commit the schema, profile, owner and first credential with the first successful admission. After failed initialization, preserve the incomplete file for operator inspection and reject reopening. Require a canonical ancestor path inside the trusted host deployment.

### D07.12 · Bind the production read profile in the existing ledger

Schema v2 extends the logical task owner with the canonical source identity and digest, native SQLite and workspace identities, read scope, policy digest and optional recovery-token digest. Initialize v2 in the existing atomic SQLite transaction. Standalone v0/v1 profiles retain their existing behavior. Earlier tasks cannot be treated as v2 tasks without an explicit migration.

Reopening requires the original recovery credential, exact binding, unchanged permission scope, no jobs or automation, complete prior gateway operations, and remaining budget and deadline. A terminal session can receive an explicitly authorized new read. A suspended read can use the native startup sweep after the trusted admission callback verifies its one-session, one-workspace profile. The supervisor waits for a new durable idle transition before reporting completion. The supervisor holds an advisory lock on the native database through managed teardown. The gateway independently locks its ledger. A new gateway bearer preserves prior accounting. Interruptions with an unresolved gateway operation retain their accounting and are denied before SDK admission. The production read profile admits no MCP effects.

The ledger checks its file identity immediately before and after each pathname-based SQLite connection and requires trusted ancestors. This protects the scoped deployment from pathname substitution by an unrelated UID. A host process with the same UID can still access the trusted files. Load adjacent trusted policy modules with explicit paths under Python `-I`; workspace limits are mounted read-only into Bubblewrap.

### D07.13 · Carry native MCP invocation identity to reconciliation

The pinned plugin tool hooks are **EXTENSIBLE**. The before and after events carry the session, native message, and tool-call IDs. The composed fixture uses those fields to relate dispatch and completion while preserving distinct identities for identical arguments. The before hook runs before the MCP registry tool asserts its permission. Its record establishes that the invocation reached the hook. Permission evidence and proof of an external effect require separate observations. The synthetic hook supplies an operation ID derived from the task, session, message, native call and tool identity. The test server writes that ID in its synced effect record. This receipt format is specific to the cooperating fixture.

The existing native MCP request carries the server, tool, arguments and session ID. A production adapter must bind a receipt to the original authorized native invocation and verify that receipt before admitting native recovery. An after hook can be absent after an effect and before native persistence. Until the adapter and its supervised regression are qualified, the production read profile retains its existing scope and the F8 gate remains closed.

### D07.14 · Reconcile a supervisor-owned synthetic MCP append

The pinned embedded SDK layer overrides are **EXTENSIBLE**. The trusted host decorates native `Permission.assert` and `Mcp.callTool`. The native MCP tool performs both operations in the same Effect fiber. After the native assertion succeeds, the host records a fiber-local grant with the native session, message and call identity. Dispatch consumes that grant and derives the operation key from the supervisor task and workspace plus native invocation and MCP identity. The operation row records the authorization before the server receives the operation key and a supervisor-generated nonce. Model arguments supply neither the grant nor the receipt identity.

The gateway's original SQLite ledger keeps the synthetic operation row and the existing provider reservations. A fixed Bubblewrap stdio service commits the synthetic effect in its separately mounted receipt store. The read worker sees neither store. The service sees its receipt store and receives the authorized operation through native MCP stdio. The result is accepted only after the store confirms a committed row with the matching nonce. A repeated operation key can only use a verified receipt. An uncertain operation stays pending.

The Python owner validates the recovery credential, task, workspace, ledger and receipt-store identities, then opens the original authenticated gateway with the existing limits and deadline. The SDK checks the current native permission in the bound instance and reconciles receipts before releasing the suspended execution sweep. The bound driver can initialize during this check, while MCP dispatch and the sweep remain gated. A suspended recovery can consume existing receipts and cannot create a new effect. A terminal reopen with the same explicit operator scope can authorize new work. Arbitrary servers and effect types remain unsupported by this recovery profile.

### F8.0 · Measure request cost and isolation placement separately

Use matched outcomes and provider behavior, and report the complete process tree with its isolation placement. The one-read profiles have the same provider and tool counts. Their measured duration includes different launch paths and cannot be attributed to the Python supervisor alone. Keep F7.2 costs in the workload that produced them. Its smaller tool output accompanied more provider requests and larger aggregate request JSON.

A supervisor-owned task has a fixed, locally assigned session title. Reuse native session creation with that explicit title to suppress the automatic title request in this profile. Keep the original native title behavior for regular OpenCode sessions.

### F8.0 · Defer optional MCP activation without claiming a speedup

Load the project-owned MCP module and its process adapters only for MCP tasks, and stage `task_mcp.ts` only when it is used. This is an isolation-surface decision, not a performance claim: the measured fresh-read difference stayed inside three-trial variance. Attribute activation with fixed stderr events emitted by the task host and summarized by the benchmark harness. The trace records only phase names, the process id and a monotonic timestamp, and is off by default.

Boot, prompt dispatch and the supervisor/gateway launch dominate the remaining supervised startup. MCP tasks pay the optional module load after boot, so their recovery is slightly slower; the trade-off is accepted for the current profile and should be revisited if MCP throughput becomes a target.

### F8.1 · One admission point with enforced and advisory accounting

The owner binds the selected resource mode to the ledger and checks it before reopening a native task. Shared admission counts occupancy across all slots, including tasks admitted under an earlier or higher cap. The adaptive policy remains opt-in and rejects excess work at admission. Qualify task success and contention together before changing the default.

Delegated cgroup attachment requires enabled subtree controllers and a writable original membership endpoint for orderly teardown. The owner returns to its original cgroup after managed children exit and then removes the task cgroup. The configured `cpu.max` value is unlimited, so cumulative CPU enforcement still uses sampling and inherited rlimits. A real delegated run must establish attach, effective limits and cleanup, including the owner-loss case.

Admit one supervised task before any gateway or native child starts. Enforce what the process tree can inherit and observe the rest: rlimits for CPU, file size and core dumps, a sampled tree monitor that terminates on a shared CPU, RSS or process breach, and a bounded number of concurrent supervised tasks. Leave `RLIMIT_AS` unset because Bun reserves a large virtual mapping while resident memory stays bounded. Use a delegated cgroup v2 hierarchy when the current user can create one; otherwise report `rlimits+monitor` rather than implying cgroup enforcement. Report PSI and sampled peaks as advisory, never as enforced limits. Do not require root or change host-wide settings. Add the governor sources to the recovery policy digest so pre-F8.1 state is rejected.

### CachyOS qualification boundary

Require a separately identifiable SDK checkout at the pinned revision and lockfile with clean tracked sources. On the qualification host, the prepared archive matched an index built from the locally available pinned upstream commit. Installing only the matching Git metadata preserved the working source, dependencies and executables. Delegated cgroups are optional for the initial CachyOS target, and the effective backend here is `rlimits+monitor`.

Keep the HTTPS path bound to the authorized endpoint and read profile. Local certificate verification and durable uncertainty handling support synthetic transport qualification. Real provider behavior, monetary limits, and general supervised model workflows have separate gates.


## Text continuity boundary

Classify native SDK sessions as EXISTING but supervised OAuth tool transport as unqualified. Reuse the working text-only bridge for an opt-in bounded local transcript (PARTIAL continuity), not a replacement session engine. Each request remains independently authorized, with bounded context and no native tool authority. An uncertain request keeps its reservation and prevents continuation. The durable transcript is local, private and outside the runtime and credential profile. No history is sent without explicit approval. Native session integration, tool transport and Code Mode remain separate acceptance gates.


## Independent continuity audit follow-up

Base `8e87e0a`. The independent audit reported 14 focused tests, 98 discovery passes (4 skips), three green CI jobs, and issues A1–A3/M1–M3/B1–B5. This candidate uses a structured, bounded dispatch count in native failures (legacy errors are unknown); only verified zero dispatch releases a reservation. Explicit acknowledgment retains the reservation and does not send any request. Verified answers survive history-save errors; credential-like answers are withheld from history. UTF-8 history budgets, truncation markers, preflight checks, stdin prompts, pending timestamps and additional tests address the reported failures. No real inference or login; new tests pending execution. Provider stream-size behavior and incremental validation remain separate work, and heuristic secret detection is not a guarantee.


### Native tool layout preparation (local synthetic gateway only)

The pinned OpenCode provider lowers function namespaces and developer-role `additional_tools` updates in `packages/ai/src/protocols/openai-responses.ts` (upstream c0ad18b402eb2827fc1ee71c171b1177b3fc02d1). The local Responses gateway now admits the bounded function-only subset, counts every declared leaf across top-level and in-place declarations, checks namespaced named choices, and rejects hosted/custom tools, nested namespaces and malformed declarations. Existing native permissions, execution isolation, gateway reservation and cancellation remain unchanged. The authenticated text-only ChatGPT bridge is untouched. Synthetic unit and loopback fixtures cover both layouts and pre-dispatch denial. CI/host qualification pending. This is protocol preparation, not an OAuth tool session, Code Mode activation or account-backed inference. Reference: https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations


### D07 · Fresh native local Responses project task candidate

Base `8b415167` is the qualified account-backed text release (both branches, green CI). The existing native SDK `run` task now has opt-in `--responses` for fresh, enforced, local read-only tasks. It reuses the official OpenCode Responses provider, existing authenticated loopback gateway, durable task ledger, Bubblewrap selected-file worker, native permissions and reviewed proposal path; it does not add a tool runtime. The protocol is bound by the gateway ledger's `|responses` model identity. Remote URL, OAuth, recovery, synthetic MCP and structured output are deliberately excluded from this candidate. The host refuses incompatible combinations. Reports include observed usage and local reservations, not billing. Include Responses parser and strict JSON in the recovery policy digest; existing persisted recoveries from a different code revision are intentionally rejected. New real-SDK synthetic CI fixture tests selected versus denied files, exact call/result correlation, complete reservations and no remote dispatch. CI and CachyOS execution pending. No login or account-backed requests. This is a prerequisite, not qualification of OAuth tool transport, Code Mode, skills, subagents or credential renewal. Official preview contract: https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations


## Native tool contract and preview projection candidate

Base `0fdf9de` qualified local native Responses and the independent account-backed text path. The fresh local Responses host now validates the actual SDK request and verifies complete bounded SSE before delivering tool calls to the SDK. The allowed registry is restricted to read/glob/grep (read only for a single-file task); call identifiers and arguments must correlate with subsequent native results; unknown, orphan, repeated and inconsistent calls fail closed. The existing isolated workspace and durable gateway ledger remain authoritative. The pure plan-body projection tests stateless developer messages, supported function namespaces/additional_tools and omission of unsupported output/sampling controls; it never sends a request to an account endpoint. No credential export, OAuth tool admission, hosted tools, Code Mode, edit/shell, MCP, skills or subagents are enabled by this patch. Native SDK account-backed sessions still need a dedicated credential-preserving owner with durable admission and disabled recovery until qualified. Keep find-skills self-development deferred. CI and local qualification pending. No real inference.


## Offline native Code Mode qualification candidate

The existing Bubblewrap SDK fixture now exercises the pinned native `Tool.check` API, not a new interpreter or a production model capability. It tests explicit tool selection, permission-filtered denial, nested-call limits and the absence of a fetch global. No model, external MCP, account or repository modification is involved. Production `execute`, background jobs and cross-session budgets remain disabled until independently qualified. This fixture is registered through the existing OpenCode suite; execution pending.


## Native Responses CI regression follow-up

At `a403671`, Portable and Linux passed; OpenCode failed the existing `cachyos-responses-project.py` integration after adding the guard. The preceding native SDK Code Mode fixture passed in that same job. The failing run exposed only a generic native task error, so its exact rejected condition was not observed. The pinned Responses schema permits an omitted store value and the qualified gateway normalizes it to false; the new guard incorrectly required an explicit false even before gateway normalization. Align admission with that existing contract and explicitly send false; explicit storage remains denied. Native SDK reasoning replay also permits null encrypted content. Add fixed stage/check diagnostics without payloads and terminal HTTP 400 on guard rejection to prevent provider retry/backoff. Eliminate redundant preview projection during local dispatch. Add focused regression tests and a synthetic fixture request count on failure. CI on the correction is required before further audit or integration. No account-backed requests or credential access.


## Native Responses catalog regression (CI 46328446923)

Portable and Linux passed again. OpenCode failed before its first upstream dispatch with the fixed diagnostic `request-validation/request-tool-layout` (zero fixture requests). The failure is at the native declaration boundary, not OAuth or Code Mode. The SDK's exact offending declaration was not retained; do not assert its identity. Project well-formed native function declarations onto the supervisor's fixed read/glob/grep allowlist before local dispatch, then run the same strict request/history and verified stream checks. Count and validate the complete original catalog; malformed, hosted/custom, duplicate, oversized, and incompatible named-tool requests still fail. No unauthorized function is advertised or accepted in provider output. More specific fixed layout diagnostics distinguish shape, limits, namespace, redefinition and scope. Add portable regressions for SDK extra functions, updates, malformed unselected definitions, removed required choices and attempts to call removed functions. The exact integration must be requalified by CI; no real account requests.


## Durable native Responses function admission candidate

Base `c6c400c`. Fresh local Responses now journals each admitted request round before dispatch and commits verified function calls before exposing SSE to the native SDK. The separate gateway ledger remains authoritative for inference requests, bytes and output reservations. The journal binds the existing session/workspace/model, rejects replay changes to the original user input, call arguments and previously observed results, and never resumes an uncertain or existing journal. A configurable `--max-tool-calls` (1–32, default 32) limits lifetime admitted function calls, including rejected reads; over-budget responses are not exposed to the SDK and the pending round remains visible. Store hashes rather than raw prompt, argument, result or call-id contents; these are private integrity records, not a guarantee against guessing hashes. Final Python reporting cross-checks both ledgers and distinguishes admitted calls from observed results (not proof of successful effects). Tests include synthetic journal transactions and real local SDK read-loop budget exhaustion, plus guard ordering and failure injection. No account inference, credential access, production Code Mode, native OAuth session, skills/MCP or subagent expansion. This is a foundation for shared durable admission, not implementation of nested effects. New CI and independent qualification pending. `find-skills` remains reserved.

## OAuth text stream fault isolation

**EXTENSIBLE.** Reuse the existing bounded SSE validator, anonymous spool and OpenCode SDK. The pinned native HTTP route uses SSE framing and stream decoding, then translates Responses events. The CLI_OPEN bridge retains strict UTF-8, correlated lifecycle validation and clean EOF before passing unchanged bytes to the native parser. The SDK must fully consume the verified spool and return matching text before the Python owner accepts a report.

Record fixed stage and error codes, allowlisted event types and media types, counters, completion observation, validation and replay status. Stage durations include nested framing, UTF-8 and event processing, so they should not be summed. Descriptor cleanup suppresses secondary exceptions to preserve the original failure. A valid terminal event followed by a failed HTTP read remains an unsuccessful operation.

### Native streaming delegation audit

At OpenCode `c0ad18b402eb2827fc1ee71c171b1177b3fc02d1`, `openai-responses.ts` wires the native event decoder and hosted-tool adapter into the Responses route. `open-responses.ts` handles the event schema, text and reasoning lifecycles, tools, usage, provider errors and normalized finish reasons. `open-responses-channel.ts` delegates the HTTP branch to the common SSE transport. Its response-ID observer applies to the WebSocket channel. The HTTP parser already rejects a stream with no normalized finish, and its route consumer stops at the first protocol terminal. The exposed SDK text operation returns only text.

Framing, JSON decoding, text assembly, usage mapping and terminal recognition overlap. The existing gate additionally accounts for received bytes and complete frames, validates exact response identity and text-only output, rejects an incomplete terminal and verifies HTTP EOF and trailing bytes before native parsing. The pinned HTTP route does not enforce an equivalent contract. In particular, the native interpreter can produce a value for an incomplete terminal, and stopping at the first terminal means it cannot attest to clean HTTP EOF or subsequent frames.

Keep the verified spool and text-only policy for this checkpoint. A follow-up can evaluate reuse of the pinned native framing and event codec, with a CLI_OPEN-owned streaming guard for byte/event budgets, strict UTF-8, response/model correlation, allowed types, policy terminal and EOF. Leave semantic interpretation to OpenCode when a supported interface can surface sufficient evidence before publishing the answer. Whole-route delegation requires synthetic parity for malformed UTF-8/JSON, truncation before and after terminal, mismatched identity, prohibited tool frames, output and request budgets, cancellation, replay, content and usage. Preserve the one-dispatch gate, delegated credential ownership and network destination policy.

## Native identity hook and final provider presentation

Native identity R1 candidate (2026-11-30): based on a7f6144 and the native-reuse audit efc0fb8. Register the supervisor identity in pinned OpenCode context, compaction and generate hooks, then canonicalize against the final wire inventory. Handle the pinned Responses developer-message shape and report the guarded projection. No permission, budget, destination, OAuth, model-selection or isolation authority is delegated to a hook. Stateless OAuth is unchanged. Existing generic Responses selection before the strict guard is retained; broader native selection parity, session persistence, transport simplification, compaction and token measurements remain separate increments. No real inference or local SDK execution was performed; deterministic CI and independent CachyOS qualification are pending. Do not qualify V1 or promote to main without evidence.

## R1 independent review: retain the policy boundary

Independent R1 audit follow-up (2026-11-30). The exact prior candidate 7defb65e355f7897043ee9ca53489af611ab82e1 passed all three deterministic CI jobs (portable, Linux/linux, Linux/opencode), [run 46546283067](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/46546283067); earlier 27453c4 failed before the guard signature correction. The new candidate shares the production hook registration with a pinned native SessionModelRequest preparation fixture for context, compaction and generate, preserves foreign/incomplete marked instructions, reports explicit selection modes without altering the legacy field, and renders local optional capabilities as a copyable JSON array from descriptive policy (not expected values in a schema). This fixture exercises request preparation, not actual compaction of a durable session, and is not real inference. Its execution and CI on the new SHA remain pending. Historical real Qwen evidence at b46b10e remains a failure of optional_capabilities; do not transfer a prior result to this revision. Native transport and permission parity are not established: keep the existing gateway, journal, strict guard, budgets and sandbox. No provider call, credential use or change to main was made. Full durable multi-turn compaction, native session continuity, TUI/mobile supervision and other platforms remain separate gates.

## R1 native capability discovery candidate

The operator reported a second successful OAuth text interview at ce1737c52f330cb6fe5eeeb5dc69d1924090ee9a (550 input / 776 output tokens, 22.264s, one dispatch, completed full replay of 196675 bytes). It corrected the earlier inference and unknown-registry errors. Reported Qwen3-1.7B runs did not qualify: optional authorization role was wrong; open interview timed out at 90s, then hit the 768-token limit, then completed under changed diagnostic settings (reasoning off, 2048 output, 837/200 tokens, 61.795s) but misidentified its agent and registry. These are operator-supplied reports, not independently reproduced here.

The independent next milestone is discovery, not tool execution. Add a clean, credential-free native SDK session using existing createTaskHost, a memory workspace, deny-all rules, disabled startup recovery and network, and the existing Tool.Service registry observation. Separate disposable DB; no source or user profile configuration; expose bounded names and exact observed counts, not schemas or payloads. `chatgpt-capabilities --profile ...` performs zero account inference; `chatgpt-ask --discover-capabilities` adds that observation to one separately approved text request, with no selected files or callable tools. Registry observation does not establish OAuth provider tool support. The authenticated inference remains the proven stateless text bridge; no native tool/session dispatch, self-authorization, or self-improvement. The original text route remains the default. No real model request made in this change. Verify exact-SHA CI, including the new native discovery fixture. Qwen qualification is still blocked; independent OAuth discovery is not V1 qualification.

## R1 selective scope and guided OAuth candidate

The operator's real report on 71400860d49df32a9b1902cc160bc1f12f426990 observed 65 registered native names, zero callable tools, a zero-inference discovery (9.981s) and a single verified OAuth text interview (972 input / 1494 output, 29.874s). All three CI jobs passed on that SHA. The independent clean registry is not the authenticated provider's callable inventory. Raw private reports were not retrieved here.

Commits b0894d2 and fb5b6c8 add profile requirements to explicit full discovery only. Ordinary text requests still omit the native registry. Opt-in `chatgpt-ask --guided` sends a compact catalog of two existing OAuth workflows and accepts a bounded strict JSON answer or inert recommendation. No native tools are enabled. The native TUI's guided account task uses one approved request for an answer, or asks the operator to select exact files and authorize one additional text request. A reviewed-development recommendation points to the separate existing workflow; it never dispatches it. Unsupported/malformed model output does not execute anything or retry. No new provider, engine, permission registry or automatic local fallback.

For actual native local tasks, `run --search-tools none|glob|grep|both` (also `local-chat`) narrows the existing fresh selected-project read profile. Read remains required; native permission rules, supervisor identity and provider schema exposure reflect the same subset. The option excludes batch, delegation, MCP, remote, recovery and proposals; existing default remains unchanged. The native TUI exposes a no-search read option in both manual and guided local tasks. Synthetic tests cover the prompt/report, recommendation rejection, second approval, and a pinned SDK fixture with read-only exposure. No account inference or real local model performed for this candidate. Verify exact-SHA CI. Full OAuth native tool execution, dynamic in-session activation, real model tool qualification and V1/self-improvement remain pending; Qwen is not a prerequisite for independent text diagnostics but qualification is not waived.

## R2 experimental native OAuth read probe

The earlier guided recommendation hardening (3fa90f6) and bounded read transport contract (98e82da) passed all three CI profiles (runs 46579883412 and 46580245214). The first native memory-session fixture at 4ec211f failed before dispatch in model admission; 94d652c separates the explicitly configured synthetic model from the real account catalog check. Exact-SHA integrated CI is pending. No real OAuth inference was performed by this change.

The experimental `chatgpt-read-probe` command reuses native OpenCode sessions, Tool.Service registry observation, the native read implementation, the existing pinned credential integration, and strict Responses request/stream verification. It owns a fresh memory workspace with one randomly generated synthetic line, no user file input, deny-all except read input.txt, and a non-spawning memory driver. The first provider projection contains one read declaration and the fixed probe instruction; the second requires an independently observed native read and correlated result and contains no callable tools. No host paths or arbitrary local data are forwarded. Each of at most two dispatches reserves a new private file before sending; no automatic retry or recovery. Complete bounded SSE must validate and replay before native execution; a success report also requires exactly one completed native read, the matching final marker and verified cleanup. An interrupted run may leave synthetic session records and reservations. Account text host startup recovery is now disabled using the existing task SDK admission path; the established text-only oneShot contract remains unchanged. Use the current runtime and a dedicated private account profile, not an older or concurrently running host. The plan route may reject tool use or stream shape; do not bypass restrictions or retry with a different provider.

Hard limits are two requests, 128 KiB per projected request, 1 MiB per response, 4096 answer bytes, 16384 events per round and the operator deadline. Reported output above 4096 tokens per round rejects the result after generation; there is no hard upstream token ceiling. This is synthetic read qualification only, not a general project access grant or V1 gate. The new pinned SDK fixture in tests/d079-sdk-admission.py uses deterministic injected streams in a network-isolated environment and no account credentials. Verify portable and OpenCode CI, reproduce that fixture locally, then authorize at most one live probe only when all checks pass. Record usage, dispatch reservations and fixed failure stages without disclosing tokens, raw request headers or private logs. Do not use Qwen or Codex for this independent test.

## R2 account read probe: header-stage diagnosis and bounded correction

Operator-supplied Freebuff report on c82536b1f048d4b5b259b375d8fa82647064a319: all three CI profiles and the local portable/native deterministic fixtures passed. One real account-backed probe reserved dispatch 1, observed HTTP 200, then failed with stage provider-dispatch, validation pending and replay pending. No second request, zero native reads, no verified token totals, no independently confirmed cleanup. The original report does not establish SSE content or the root cause. Inspection confirms that the probe already used scopeNativeTools, inspectRequest and verifyToolStream; parallel_tool_calls was already accepted. The old stage assignment occurred after the HTTP/media-type check. A nonmatching Content-Type is the strongest code-supported hypothesis, not a confirmed provider behavior.

08f7313 reuses fixed MIME classification from the working text path, distinguishes response headers, body reading, UTF-8, SSE contract, usage, tool contract and spool/replay stages, and records only fixed diagnostic classes, counters, HTTP status, allowlisted last event and completion observation. A response labeled text/event-stream, application/octet-stream or text/plain is a candidate only; identical complete bounded SSE validation, model/call correlation, permissions and output budgets still apply. JSON, absent/unknown media types, non-200 and invalid streams remain denied. No automatic retry, no endpoint/account changes, no additional permissions. Deterministic tests cover valid mislabeled SSE, invalid JSON, unexpected labels/events, model mismatch, HTTP rejection and missing body.

The native owner now persists only generated synthetic session/workspace IDs before creating resources, verifies their absence via read-only exact-ID queries against the pinned native schema after the host exits, and reports verified-absent, remaining or unverified. A successful result requires verified absence; failure/timeout does not claim successful cleanup. Existing unrelated account rows are not queried or changed. No credential or payload logging. Old probe evidence is not resumed. No real inference performed in this correction. Require exact-SHA CI and local deterministic fixtures before a separately approved new synthetic probe (maximum two dispatches, no retry). R2 account execution and V1 remain unqualified.

## Native-first engineering policy and R2 audit disposition

The operator requires a single enhanced OpenCode engine. See the mandatory implementation contract in [AUDITORIA_REUTILIZACION_NATIVA.md](AUDITORIA_REUTILIZACION_NATIVA.md) and AGENTS.md. Reuse/configure first, extend via native interfaces second, create only for demonstrated gaps, replace only with equivalence and rollback. The operator-supplied R2.1 readArgs diagnosis on c82536b is unproven and contradicts the reported stage; the pinned native read schema uses 1-based offset and a 2000-line cap. Reject the proposed unbounded relaxation. 08f7313 and d62404d already provide diagnostic and cleanup corrections; require offline validation of the current SHA before any separately approved live probe. No new runtime change or inference in this documentation checkpoint.

## R2 candidate — align native read projection with existing probe policy

Operator reports offline PASS on e696689 (8 Node probe tests, portable reported 123/123 with one skip, pinned SDK fixture); the report also repeats older counts and run 46581056124, so exact-SHA CI is not independently established by that identifier. No captured real argument evidence proves readArgs caused the original provider-dispatch failure.

Candidate narrows the existing native read declaration's pagination fields and descriptions to the already enforced single-file contract, keeps shared scopeRead and native SDK execution unchanged, and adds fixed readCheck classifications (path, offset, limit, unknown-key, shape) under tool-contract/read-scope. Existing bounds, model/destination admission, full SSE verification, reservations, no retry, and cleanup are unchanged. Unknown native schema properties fail before dispatch. No provider response rewriting, no new engine or tool. Added deterministic positive/negative projection and read-scope cases and explicit pagination in the pinned SDK fixture. These are candidate tests, not executed evidence from this editing environment. Require focused Node, portable and pinned SDK tests plus exact-SHA CI before integration; no real inference performed or authorized. R2 remains unqualified.

## R2 real probe — missing response media type; account route unqualified

Operator-supplied real probe report at c96ceabe68808907ef0ff556ff1d763d7f102924: HTTP 200, response-headers/content-type, classified absent, one reserved dispatch, zero observed response bytes/events/replay, zero native reads, readCheck null (not reached), no final result or verified token usage, no retry; exact-ID cleanup reported verified-absent. These are reported observations, not independently retrieved private evidence. Do not infer that generation did not occur, that the body was SSE, or that no quota was charged. This run rules out readArgs as its immediate failure; the underlying reason for the absent header is not established.

Pinned OpenCode packages/ai/src/route/transport/http.ts uses Framing.sse over RequestExecutor.responseStream with timeouts. Its native ChatGPT provider plugin (packages/core/src/plugin/provider/chatgpt.ts) applies provider settings; it explicitly notes custom baseURL configuration can change encoding behavior. CLI_OPEN's probe host configures a baseURL/HTTP and uses its own fixed dispatch boundary. Thus the probe is not an unmodified native transport test. The existing native parser does not by itself establish account entitlement, nor equivalent safety. The report explicitly lacks live entitlement evidence. Official OpenAI guidance distinguishes sign-in from permission to share plan usage in other apps (https://help.openai.com/en/articles/20001542-using-your-chatgpt-plan-in-other-apps-and-sites); public API streaming documentation (https://developers.openai.com/api/docs/guides/streaming-responses) does not certify this particular account route/model.

Disposition: preserve the existing strict header rejection; no fabricated Content-Type, endpoint change, credential extraction, fallback, or retry to overcome an unqualified route. Review the pinned native integration and the local overrides offline against documented supported account/model capabilities. Confirm explicit account authorization through supported UI/documentation before considering a further live test. If support is not established, mark this account tool lane blocked, retain working qualified paths and use only approved alternatives. No further real dispatch authorized by this checkpoint. R2 deterministic/CI acceptance at c96ceabe is complete (CI 46587555026, all three jobs independently verified; local 11/11 probe, portable 193 pass/1 skip, d079 pass per operator). R2 real account execution and V1 remain unqualified. No runtime changes or tests performed in this documentation-only update.

## R3.1 context measurement and initial optimization (branch r3.1-medicion-contexto)

Base: main, `1089ddbfdc62f5a042886b65a669feed59a2a1ea`. Branch `r3.1-medicion-contexto`, not merged to main.

**Requirement and classification.** Native OpenCode already exposes cost/usage metadata, but CLI_OPEN lacked a way to measure where request bytes go before dispatch. This is a project-owned measurement component (EXTENSIBLE/measurement-only), not a new engine or transport.

**Changes.** `measure_context_components()` in `implementacion/supervisor/context.py` reports component byte sizes (history, identity, tools, memory) plus estimated token counts using a 4-bytes/token heuristic. `measureRequestComponents()` in `implementacion/supervisor/task_request_policy.mjs` reports identity/tool/history bytes and counts. Both are pure measurement functions: they do not mutate requests, alter permissions, change budgets, or store private content.

**Separation of token types.** Estimated tokens (heuristic `ceil(bytes/4)`) are explicitly distinct from provider-reported tokens (the SSE `usage.input_tokens`/`usage.output_tokens` field). The estimate is only for budget planning; provider-reported values remain authoritative for billing and output limits.

**Native reuse.** No new transport, cache, profile, or compaction. Measurement reuses the existing `encode_context` (context_policy.py) and the existing identity marker constants. No double counting: identity, history, tools, and memory are measured as disjoint components and summed once.

**What was NOT done.** No automatic compaction after turns (deferred to R3.2). No fact cache (deferred to R3.3). No profile unification. No R2 modification. No real inferences. No parallel engine.

**Tests.** `tests/test_r3_1_context_measurement.py` (12), `tests/task-request-policy-r3.test.mjs` (6), `tests/r3_1_benchmark.py` (synthetic ES/EN, short/long, tools). Existing suites unchanged and passing. Optimizations are only measurement; no behavioral savings claimed until R3.2.

**Rollback.** Revert branch; no main change, no runtime behavior change in existing flows.

## R3.1 review correction — exact measurement boundaries

Review of 6c4e80f found its actual parent is 1089ddb; R2 is retained. The initial synthetic benchmark measured partial sums and injected sizes, not actual wire requests. The reviewed candidate changes JS measurement to before/after serialized-object UTF-8 sizes with a disjoint top-level partition (conversation, instructions, tools, remaining fields and JSON overhead). Owned identity observations remain counts, not additive estimates; both input and messages and tool results are included. Python reports exact assembled local-prompt bytes (user text, memory, wrapper), injected identity/tool sizes separately, and memory-only budget utilization. Neither scope is a provider token or final-wire measurement; four-byte estimates are rough, not billing or admission limits. No claim of token savings, no new inference, no changes to R2, permissions or budgets. PrepareRequest returns measurements, but downstream persistence/coverage of all transport paths is not yet established. Tests updated to compare serialized bytes, Unicode, privacy and before/after policy behavior. Require focused tests and hosted CI before merging. Local results reported for 6c4e80f do not qualify this correction.

## R3.1 — native TUI report integration (candidate)

Reuse the existing supervised TUI control center and slash commands. The native task report's existing native_capabilities section now carries bounded first/last measurements of the accepted policy objects, using the same original/final objects as exposure observations. The panel displays the last byte delta and clearly labeled rough token estimate separately from actual provider usage. Legacy/missing/malformed measurements are omitted or explicitly unavailable. No new UI, process, transport, permission, model selection, or inference. The ordinary native composer remains outside the qualified supervised boundary; no claim of metrics coverage on that path or on every account route. Synthetic panel tests added; not executed in this editing environment. Exact new head CI and independent validation required before merging. Interactive rendering remains a separate acceptance gate.

## R3.2a — compact local chat context (candidate)

Native-first classification: EXTENSIBLE P1. The pinned OpenCode SessionContext.select/load and SessionHistory entriesForRunner consume native session storage; SessionCompaction.Service can start a billed summary inference. Reuse the existing supervised fresh-turn bridge until the native persistent-session admission and lifetime-budget gate (R4) is qualified. No extra native summary call, duplicate history engine, or core patch. Local owner: local_chat.py; reuse chatgpt_chat.py's existing compact UTF-8 JSON encode. Preserve the exact prior newest contiguous suffix, admission byte cap, history consent, order, values, reservation, no-history/revoke behavior and file-derived exclusion. Smaller encoding never admits extra old pairs. Emit only before/after/saved local prompt bytes in the existing report; the existing TUI panel displays them separately from provider usage. This is lossless JSON representation of the selected data, not a model-token or quality guarantee. Focused offline tests cover Unicode, escape/whitespace preservation, selection boundary, no-history, private numeric reports and panel rendering. No live inference, no provider or R2 change. Roll back by reverting this candidate. R3.1 parent ee50c35 has portable/Linux hosted success and OpenCode pending at time of preparation; R3.2 must pass its own exact-head gates before integration. Tests not executed in the editing environment.

## Optional TUI context diagnostics (R3.2a follow-up)

The existing native CLI_OPEN panel hides R3.1 request measurements and R3.2 local prompt byte savings by default, including the structured preview. Open /cli-open > Display settings to show or hide them for the current TUI session; launch with `bin/cli-open tui --show-context-metrics` to opt in from startup. The launcher passes a boolean via the existing private plugin options. This is a presentation preference, not persisted across launches, and does not disable measurement, private reports, provider usage, warnings, approvals or controls. No inference or child process on settings changes. No new configuration store or TUI. Tests cover default hidden, opt-in, on/off switching, private report preservation and launcher options. New tests and exact-head CI pending; no live inference or local test execution claimed.

## R3.2a settings regression fixture correction

At 20ca884, hosted run 46602438400: Linux and OpenCode passed; portable failed the settings toggle test (2 calls vs 1). The operator reproduced it locally and reported lossless local-prompt reductions of 50/267 B and 110/1160 B in Spanish, 6/208 B and 34/1066 B in English; these are operator-reported UTF-8 bytes, not provider tokens. Source inspection found that settings changes only local display state. The synthetic dialog consumes its action queue for every selection; the test supplied top-level actions before nested profile and budget choices, so later menu selections were consumed by the wrong dialogs. Correct the test's chronological choice sequence, retain the original dispatch-count assertions, and check the exact profile/budget arguments and both toggle notifications. No production code, security controls, provider path or R2 changes. R3.1 exact head ee50c35 hosted run 46601465533 passed all three profiles. R3.2a correction still requires focused and exact-head CI; no real inference or local test execution claimed.

## R3 efficiency batch — candidate after R3.2a

R3.2a was integrated at 3539897 after local operator report (29/29 TUI) and exact-head hosted run 46603651321 (all three jobs passed). R3.2b candidate counts legacy history JSON bytes incrementally rather than serializing the entire retained suffix per iteration; identical admission, chronology, selected pairs and output. R3.3a candidate avoids intermediate duplicate request measurement in the native host, which already observes the accepted final projection, and attributes in-place developer additional_tools declarations to the existing tool catalog partition; strict Responses guard and native tool schema/permission enforcement remain unchanged. R3.5a preparation reuses one validated memory envelope and encoded prompt for rendering and measurement; no cache, persistence, filter, authority, budget or prompt-content changes. Native-first: existing owners local_chat.py, context.py, task_request_policy.mjs and task_run.ts; pinned SessionContext/SessionHistory/SessionCompaction and native tool service remain the owners of native sessions/catalog; no new agent, TUI, transport, inference, compaction or cache. TUI uses existing optional context diagnostics for tool catalog bytes; hidden by default and no new dispatch. New deterministic regression tests compare old selection, exact memory prompt, disjoint byte accounting, deferred measurement equivalence and optional panel display. These changes reduce redundant local preparation work or improve measurement, not proven additional provider token savings. R3.4 native compaction, remaining R3.3/R3.5 work, R3.6 real comparison and R4-R7 not qualified by this batch. No tests run in editing environment; require exact-head hosted CI and independent validation. Roll back by reverting batch; no changes to R2.

## Consolidated validation checkpoint on main

The R3 efficiency batch e97a179 was integrated after operator-reported portable PASS (213 tests, one skipped) and exact-SHA hosted run 46689818841 (all three jobs passed). All four historical development branches are ancestors of main or identical; no outstanding branch changes. Do not merge old revisions again. Subsequent compatible work uses main without force updates, with rollback commits and explicit qualification status.

This follow-up adds a matched R3 local-history benchmark (one/four pairs, ES/EN, exact legacy UTF-8 byte comparison), R4 pending/revocation negative regressions for the existing supervised continuity, R5/R6 native panel selection membership validation (no change to provider routing, security policy or model authorization), and R7 one-command deterministic validation using the existing three profiles. Run `python3 -I -B tests/run-suite.py all` on a clean checkout; all profiles run sequentially with OAuth fixtures skipped, and the final numeric/status summary includes the tested SHA, pinned SDK, timings and checkout cleanliness. Nonzero/timeout/unavailable profiles are not passes. Run `python3 -I -B tests/r3_1_benchmark.py` for synthetic context metrics. No live inference, new provider, persistent native session, remote connection, cache or automatic compaction. No new TUI controls or diagnostic clutter. This is a preparation/validation increment, not completion of R3–R7. Native session/compaction, catalog integration, routing, platform/pairing, real performance and strict V1 gates still require qualification. Tests on this commit pending; no execution claimed by the editor.

## Validated consolidated checkpoint b2a804b

Operator follow-up confirms 34/34 focused TUI tests and 3/3 unified-runner tests at b2a804bff0a2e6a23b6ee6baf18b3508257552a6. Independently checked hosted run 46691963034: Portable, Linux and OpenCode jobs all succeeded; portable checkout log confirms the exact SHA and PASS, with 145 Node tests (144 pass, one skip). The previous mixed-SHA report is superseded for those checks. Full local `all` execution remains unproven; hosted profiles are independently green. Main is the sole development branch. This is deterministic qualification of the consolidated checkpoint, not R3–R7 completion or V1 approval.

Operator preference: evaluate ChatGPT as the reference model for the separate, supported, explicitly approved semantic diagnosis; do not require a small local model to pass before an independent text-only diagnosis. Do not waive the existing V1 or development qualification gates, infer account entitlement from the catalog, retry the R2 rejected tool route, or enable automatic compaction or self-modification. Local model compatibility remains a separate requirement. No real inference authorized by this documentation checkpoint.
