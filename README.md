# CLI_OPEN

## N18 — native compatibility and fail-closed provider boundaries

Base `f1b24e2`; upstream OpenCode v2.3.2 and SDK revision `c0ad18b402eb2827fc1ee71c171b1177b3fc02d1` unchanged. The ordinary OpenCode engine, native TUI, existing provider catalog (including custom providers/9Router), OAuth, sessions, plugins, MCP and native permissions remain authoritative; no second inference engine, provider registry, automatic model switch, credential change or real inference.

Native SessionModelRequest.prepare uses the selected resolved model's explicit catalog tool capability. A model declaring tools=false receives an empty tool snapshot before the native context hook, no inherited tool choice, and a direct denial if the provider attempts to execute a tool. Existing history and instructions are preserved; selecting a tool-capable model again restores its ordinary native snapshot. No permission grant or new tool execution path. The change applies to the patched source runtime, not the unmodified upstream binary.

Native wire admission reuses the existing route classification and N09 owner: native HTTP JSON/SSE and previously admitted AI SDK routes retain their existing eligibility; unsupported transports fail closed with an explicit incompatibility diagnostic instead of a generic error or ordinary fallback. Transport eligibility is not provider qualification. The final encoded request projection now rejects conflicting model/deployment URL segments even if a body model matches the requested ID. Deployments whose alias cannot be verified are denied on the supervised route, not silently remapped. The actual model, destination digest, output cap, aggregate candidate count, exact owner scope and terminal usage checks remain in force. Ordinary native provider behavior is not changed by the supervised wire gate. N15 platform restrictions remain.

Compatibility matrix (implementation/fixture scope, not real service qualification):

| Capability | Ordinary patched native path | N09 guarded path | Evidence |
| --- | --- | --- | --- |
| OpenAI Chat / Anthropic Messages | Native lowering and decoder | Existing native HTTP gate | Two synthetic response/usage and denial fixtures registered |
| Explicit model tools=false | Empty advertised tools, no tool choice; execution denied | Same plus native owner | Native prepare/switch fixture |
| Tools supported | Existing native registry/permissions | Same plus scoped effect admission | Preserve denied callback and snapshot after model switch |
| Reasoning | Native adapter-specific settings | Existing bounds still required | Distinct native reasoning wire shapes and no injected reasoning on plain fixture |
| Provider/model change | Native selected model respected | New target requires existing owner approval | Exact target fixture; unapproved switch denied |
| Conflicting deployment/model, multiplied candidates | Native upstream semantics | Rejected before reservation/dispatch | Negative projection fixture |
| Other native adapters and custom provider configurations | Existing OpenCode support retained | Only prior eligible transport families; individual wire/owner qualification required | External provider tests pending |
| Windows/macOS/WSL supervised execution | Ordinary upstream launcher where supported | Unsupported pending equivalent isolation | N15 platform policy, not release qualification |

`n18-compatibility.patch` adds two test modules at the native core preparation/owner boundary and AI route boundary. The OpenAI Chat and Anthropic Messages synthetic fixtures exercise ordinary and guarded response/usage parity, denied reservation with no dispatch, explicit tool capability and provider change, permission error propagation, reasoning-specific lowering, final route/model mismatch, output cap and fan-out rejection. The fixtures are registered in the existing disposable exact-pin suite before prior feature-specific regressions; earlier tests remain enabled. Patch identity changes, so prepare a new detached candidate using the existing explicit operator workflow. Old candidates and original binary remain untouched. No test uses a real account, network endpoint or external inference.

Static validation in the editor: 19 patch hunks checked, prior upstream old sides unchanged, hunk counts consistent, no new trailing whitespace in the four changed implementation/test files. No local Bun execution or real TUI validation. Parent N17 exact-head CI [46845040893](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/46845040893): Portable, Linux, Windows and macOS platform-policy passed at last observation; OpenCode in progress. New exact-head CI and actual compatible external-provider/OS qualifications remain pending. N18 is PARTIAL, implementation checkpoint only. N01–N18 have implementation increments; this does not mean every gate is satisfied. Next action is the canonical read-only functional audit in [docs/PROMPT_AUDITORIA_FINAL.md](https://github.com/njua4551-commits/CLI_OPEN/blob/main/docs/PROMPT_AUDITORIA_FINAL.md) after reviewing the CI, not N19 or a release. Record unresolved earlier gates, including real native TUI and account usage, all required backend parity and actual token effectiveness. Rollback by reverting this checkpoint and selecting the previous candidate, without relaxing admission or changing the pin.


## N17 — native Settings connected to launch policy and account limits

Base `c305889`; OpenCode v2.3.2 pin unchanged at `c0ad18b402eb2827fc1ee71c171b1177b3fc02d1`. Native-first: existing `implementacion/tui/panel.mjs` and `tui.ts` are the only UI owners. The pinned `packages/tui/src/plugin/api.tsx` exposes namespaced `storage.store`, and `packages/tui/src/context/storage.tsx` owns persistence, locking, atomic writes and reload. Reuse its existing `preferences-v1` store (older records may omit new fields). No second settings database, replacement TUI, server config rewrite, new provider or new inference. CLI_OPEN Settings remains accessible through Ctrl+P or /cli-open-settings, with the original /models, /connect, providers, session picker, native permissions and unrelated plugins preserved.

Individual preferences: display metrics, selective account memory and bounded analysis workers, N16 economy, N16 numeric token diagnostics, and preference for the patched native source containing N12 progressive MCP discovery. Account request count, lifetime and reported-output stop threshold are also editable. Preferences are validated and saved by native storage when available; session-only otherwise. Defaults are conservative; persisted files, skills, credentials, pairing tokens, grants and permission decisions are deliberately excluded. Existing memory/worker preferences and ephemeral file/skill selections still require one explicit account launch approval. Account limit values travel in the existing private one-shot account-launch handoff, are independently schema/type/range checked by the supervisor, and become the actual next session request, seconds and output values. They can narrow but not exceed the launcher's caps (at most 8 requests, 300 seconds, 32768 reported output tokens, also respecting the operator's tighter values). The account output threshold is not an upstream hard token cap; no automatic account request starts on preference change.

For native runtime selection, Settings distinguishes saved preferences from launcher-selected options. The Apply native runtime preferences action requires explicit confirmation and an idle visible session (cached activity/pending, or native home; not proof that all other work is idle). It uses the existing private launcher handoff and restarts the original native TUI through the existing launcher. The supervisor accepts only the three typed boolean selections plus action/approval, never paths, model, permissions or executable arguments. It reuses the verified N09 detached source candidate when any of those selections is on, and the pinned original binary when all are off. It never replays the previous startup-selected session, installs dependencies, falls back after a failed source launch or changes user config. Both ordinary native paths receive the same additive TUI overlay and native storage. A direct source CLI invocation without a budget or selected skills also uses this owner loop. SourceDiscovery requests the patched runtime, not forced MCP registration or a global Code Mode toggle: progressive discovery is built into that runtime even when another source option selected it, while the native MCP and permission config remains authoritative. Changes are saved until the next explicit apply, not silently enabled at arbitrary startup; use the existing `n09-prepare --install-dependencies` operator command if the candidate is absent. A restart does not submit a prompt, login, or replay a selected session; ordinary native startup behavior is unchanged. N09 budget-bound, N10 review and N11 selected-skill paths cannot use this unbound restart to escape their authorization; no persisted choice creates a new scoped session. N15 ordinary upstream-only archives cannot use the enhanced source runtime.

The menu additionally invokes the existing read-only native reasoning (exact provider/model and max effort), delegation (off/manual only) and context config generators. These are explicit preview fragments, not automatically installed server plugins or effective-policy claims. Existing native memory prepare/save/forget and scoped pairing controls remain separate; no default automatic delegation, automatic memory disclosure, remote pairing or disabling mandatory admission. No live preference changes inside an already running guarded session. N17 remains partial until actual native TUI restart/persistence and all compatible backend policy activation are qualified; adaptive reasoning and native delegation fragments still need explicit external configuration. N18 not started.

Regression repair: Portable on the prior whitespace-fix head `c305889`, run [46843931516](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/46843931516), passed, as did Linux and Windows/macOS platform-policy jobs; OpenCode was still running at review. The earlier run 46843314159's OpenCode log exposed a second N16 test error: direct native MCP tool execution returns its output value directly, whereas Code Mode execute returns an envelope. Compare the direct value to the Code Mode output field in the matched-operation fixture. Pinned `Tool.Snapshot.execute` and `McpTool` source confirm the distinction; both native operations, permission-denial, revocation, call-count and byte comparisons remain. No security gate weakened.

Tests prepared: native storage fixture across registrations, independent on/off and explicit apply, denied confirmation, running native session rejection, validated account limits and scope consent, config preview without application; Python supervisor handoff validation including invalid types/extra fields, refusal on scoped routes, mocked original-to-source-to-original launcher with no session replay or provider access. Static inspection checked new file endings and absence of added trailing whitespace. No local Bun/real TUI or full suite executed; exact new head CI is required. Rollback reverts this commit without changing upstream pins or user configs; saved preferences do not authorize a dispatch.


## N16 — opt-in native token economy and measured request/usage boundaries

Base `70c06e4`; unchanged OpenCode v2.3.2 pin `c0ad18b402eb2827fc1ee71c171b1177b3fc02d1`. No new inference, tokenizer dependency, session engine, permission registry, provider, credentials, memory store or compactor. Preserve ordinary native launch and all existing F0–F7/N01–N15 boundaries. Prior exact-head CI [46841749658](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/46841749658) completed successfully in Portable, Linux, OpenCode, Windows and macOS platform-policy jobs. This is not a qualification of real cross-platform supervised isolation.

Activation: prepare the new exact patched candidate with `bin/cli-open n09-prepare --install-dependencies` (explicit dependency installation by the operator); then `bin/cli-open tui --native-token-economy --native-token-metrics`. Both flags independently opt into the existing native source TUI; they may also be combined with the existing N09 budget profile and exact authorized session. Metrics alone leaves economy off and enables matched baseline observation. The verified source patch set changes its identity and uses a new detached candidate; old worktrees and the original pinned binary remain untouched. Launcher-selected flags only affect the process environment; stale inherited values are cleared or rejected, and N15 ordinary upstream archive launch cannot silently accept these flags. No persistent settings changed; N17 not started. Native source supervision remains Linux x86_64 candidate only. The existing separately configured N05 server plugin remains available on the original engine; its conservative adjacent plain system-part rule is reused in the native source request pipeline, and repeated application is idempotent. The source path does not claim that the original preview, all account-specific modes or unqualified other OS backends receive this optimization.

`SessionModelRequest.prepare` applies the policy to the already-shaped system array for primary, compaction, title and generate; it removes only adjacent identical nonempty plain text parts with no cache, metadata or additional fields. Native history, tool definitions and execution identity, permissions, messages, model, output cap and cache boundaries are retained. No arbitrary history truncation, automatic instruction rewriting, hidden summarizer or private source injection. The native SessionCompaction.precompute gate suppresses speculative background compaction when economy is selected; automatic/foreground native compaction and configured bounds remain in force. Suppression can trade latency for fewer speculative calls; a net reduction is not guaranteed. Existing N12 progressive Code Mode discovery remains native, permission-scoped and bounded; no second MCP registry or new discovery transport. A matched native direct-versus-progressive fixture uses the same permitted operation and includes the extra exact discovery call and its output in the projection comparison.

Measurement: native system JSON array projection (including metadata) before/after, removed part count, heuristic 4 bytes/token estimate (not tokenized provider usage), message/tool counts; capped measurement returns unknown rather than a fabricated value. Native HTTP body contentLength is observed without cloning; unknown body lengths stay null, and WS frame length is explicitly a prepared frame, not network framing or a successful dispatch. For N09 the existing durable reservation logs the actual admitted body size and output reservation, not a second reservation. Native LLM route stream/compaction observes terminal decoder usage by request kind, without consuming the response twice. Missing usage and reported zero are distinguished; input/output, reasoning, cache and endpoint-reported cost are separate, native catalog pricing remains the fallback in unchanged SessionUsage. No invoice, subscription cost, entitlement, exact aggregate token savings or verified billing is claimed. On the guarded route a terminal event reaches observation only after the existing N09 settlement; on ordinary routes it is an observation, not a durable settlement or proof of stream completion. Logs contain numeric counters and fixed categories only, not prompts, paths, credentials, IDs or raw payloads. No additional calls are made by the optimizer or measurement. Per-request logs are not a complete ledger on unsupported adapter/transport paths.

Tests prepared and registered in existing exact-pin CI: portable explicit flags and no-fallback; native request preparation across all four kinds, equality of task/model/messages/tools/output bound, preserved cache/metadata and opt-out; synthetic native response and dispatch-count equality with metrics off/on, missing vs zero usage/cost, denied admission; native foreground compaction with speculative precompute disabled; existing N12 fixture expanded with matched direct/progressive MCP operation and discovery overhead. Static checks of 26 patch hunks completed: existing upstream old sides unchanged, hunk lengths consistent, new compaction-test context matches the exact pin. No Bun/runtime test executed by this editor; actual N16 CI, real TUI, other adapters and equivalent provider/model workload comparisons remain pending. N16 remains PARTIAL until those tests and real effectiveness evidence are available; no advance to N17. Roll back by reverting this commit and selecting the previous candidate, not by changing pins or relaxing protections.


## N15 — platform policy, pinned ordinary native launch and Linux resource admission

Base `3b93bd8`; upstream tag v2.3.2 resolves to unchanged revision `c0ad18b402eb2827fc1ee71c171b1177b3fc02d1`. GitHub release metadata supplies the exact archive size and SHA-256 for Windows x64/ARM64, macOS x64/ARM64 and Linux ARM64; Linux x64 archive identity matches the existing pins. No pin, dependency lock, credential, provider, shell configuration or original Linux native launch target changed.

`platform_policy.py` centralizes automatic native Linux, WSL, macOS, Windows and architecture classification. A WSL kernel marker or WSL environment hint only restricts the supervisor; it never grants authority. `doctor` reports the selected native archive, advisory CPU/memory observations and the separate supervised qualification state, without granting execution or claiming isolation. The actual CLI dispatch, native TUI, N09 source startup, task owner and resource governor reject unsupported supervised platforms. Existing native Linux x86_64 supervision remains the candidate backend, still requiring the existing unprivileged, pinned runtime and namespace checks. PLAN and portable configuration diagnostics remain available on other systems.

The standard POSIX launcher now resolves its checkout on Linux/macOS without GNU readlink; `bin/cli-open.cmd` and `bin/cli-open.ps1` use the Windows Python launcher. On Windows, macOS, Linux ARM64 or WSL, an ordinary TUI invocation selects the matching upstream release archive automatically. Provide the official unmodified archive at `.fase1/releases/ASSET` or use `tui --native-only --native-release-archive ABSOLUTE_ARCHIVE --project PROJECT`. On native Linux x86_64 the existing launcher is unchanged unless an archive is explicitly requested. `doctor` gives the asset URL and hash. Python 3.11 or newer and a non-elevated interactive terminal are required. Nothing downloads, installs or changes shell configuration automatically. The archive is copied to a private temporary snapshot, checked against exact size/digest, and only its fixed regular executable member is extracted. Launch with direct argv, original project directory, environment and native session arguments; no PATH binary fallback. Native EnvironmentLocal and ShellSelect at the pin retain the original OS-native filesystem and shell semantics (including PowerShell/CMD and macOS zsh), configuration, providers and sessions. The ordinary release path explicitly lacks the CLI_OPEN supervisor, extension overlay, governed resource enforcement and process-tree guarantees; it is not equivalent to the full enhanced native-source candidate. Any requested nondefault supervised/extension option or inherited N09/N10/N11 descriptor prevents this launch rather than silently degrading.

Resource policy: reuse the existing task governor, sampled accounting, rlimits, cgroup and owner lifecycle; effective Linux CPU and memory observations now account for affinity and readable cgroup-v2 ancestor quota/headroom before deriving default budgets/concurrency. Observations are advisory and do not prove a hard quota; missing readings are not invented. Inherited finite soft/hard rlimits are never increased. The stricter platform policy source joins the existing recovery policy fingerprint; older pending states with a different policy digest must not be redispatched. Windows memory observations use the native read-only GlobalMemoryStatusEx API; macOS reports available CPU count and physical memory when readable, not a fabricated free-memory value. Windows Job Objects/ACL/network/filesystem isolation, macOS sandbox/process isolation, WSL-specific host filesystem/interop isolation and cancellation/limits are NOT implemented or qualified. No privileged changes or unsafe fallback to ordinary execution on those supervised paths.

CI evidence from prior exact head: [46840429678](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/46840429678) passed Portable and Linux; OpenCode log explicitly passed the new N14 native text Session fixture, then failed the older Pair Device assertion in tests/fase6-interactive.py because N13 now includes scope lifecycle fields and returns 401 for a revoked observer credential. Update that fixture to assert exact new fields, bounded expiration, no extra fields and revoked denial; no runtime permission changes and no test removed.

Tests prepared: platform classification and WSL deny, exact release identity, synthetic ZIP/TAR extraction and digest mismatch, regular member and symlink rejection, direct argv and session forwarding, ordinary-mode rejection of supervised options, cgroup ancestor capacity and inherited rlimit tightening. Existing Portable discovery runs the Linux fixture; separate Windows/macOS CI jobs exercise real host diagnostics, native launcher entry point and synthetic archive/policy regressions without login or inference. No new tests were executed in the editor (local repository clone unavailable; network DNS blocked, pinned Bun not installed). Actual official archive startup, Windows/macOS/WSL isolation, resource/cancellation and interactive native TUI qualification remain pending. N15 stays PARTIAL: ordinary cross-platform launch and Linux resource changes are implemented and connected; equivalent supervised non-Linux backends remain incomplete. N16 not started. Rollback by reverting this commit, not by changing the upstream pin or relaxing the policy.



## N13 — scoped native Pair Device supervision

Base `065696f`; pinned OpenCode `c0ad18b402eb2827fc1ee71c171b1177b3fc02d1`. Prior N12 exact-head CI run [46838011985](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/46838011985) completed successfully. N13 preserves ordinary upstream pairing, its CLI command, TUI Pair dialog, remote consent and native code service. The existing supervised text host now delegates its scope/lease policy to `pair_scope.mjs`; issue and consume remain calls to the pinned ServerPairing.Service, not a new pairing code protocol or service. One outstanding code and one scoped device capability per host, monotonic deadlines, channel bound at issuance, one-use redemption, invalidation on reissue/revoke/shutdown, and generation checks after asynchronous issue/consume/status. Revocation does not cancel work already admitted. Observer credentials cannot be used on the mobile channel, and mobile codes cannot be redeemed by the local observer route. Existing local observer Basic capability format remains accepted; Bearer is also supported. Status is a projection of native active-session state and lease state only, with no messages, paths, tokens, provider credentials or owner password. The existing TLS mobile companion retains text-session scope, gains status and explicit disconnect/revocation, and receives no shell, write, native owner API or additional tool authority. No new remote tunnel, public binding, account access or provider request.

Owner controls: the existing supervised native TUI plugin adds `/cli-open-pair-status` and `/cli-open-pair-revoke` only when a pairing scope was explicitly enabled. The controls use fixed authenticated loopback routes and the existing temporary native UI lease; no credential is put in plugin configuration or status reports. Revocation asks for confirmation; errors fail closed and do not claim success. Pair creation continues through the native Pair dialog. Existing opt-in launch flags and TLS/private-LAN validation remain unchanged; loopback observer remains local-only. Consent is host-lifetime scoped, not a durable authorization surviving restart. A new code may be explicitly issued within the original consent deadline. Ordinary upstream mode remains unchanged; no claim that its unscoped clients inherit this supervisor policy.

Tests: portable scope fixtures cover owner-only issuance, one-use consumption, cross-channel denial, no secret in status, expiration, revocation including during issue/consume, and fixed loopback UI control routes. Python regression validates scoped display metadata and rejects arbitrary ports/scopes/credentials. Existing mobile and native TUI regressions remain registered. These new tests are prepared but not executed in the editor. Exact-head CI, actual native Pair dialog/lease availability in the loaded plugin, authorized real device TLS qualification, and broader supervised remote access remain unverified; no remote access was enabled by this change. N13 remains PARTIAL until the native end-to-end gates pass. Rollback: revert this commit; no upstream pin, credentials or native settings changed. N14 not started.



## N12 — progressive native MCP Code Mode (implementation candidate)

Base `498d62a`, upstream pin `c0ad18b402eb2827fc1ee71c171b1177b3fc02d1`. Operator authorized N12 without closing N09/N10/N11. The earlier catalog and interpreter limit patches are now included in exact-source preparation and disposable CI application/reversal, along with `n12-mcp-discovery.patch`. Reuse native Tool.Service, McpTool, Mcp.Service, CodeModeInstructions and the existing interpreter/search; no second MCP client, executor, registry, provider integration or permission store. Catalogs above 128 operations/namespaces or 3,800 rendered UTF-8 bytes use compact discovery guidance; compact catalog updates supersede previous guidance. Search is paginated (at most 32 results and 16 KiB estimated serialized page, including envelope allowance); an individual signature that cannot fit is rejected rather than silently altered. Preserve exact signatures, native search ranking, direct mode and explicit codemode:false. Native permission.assert still runs before MCP calls; live catalog identity is rechecked after authorization, refusing stale registrations before dispatch. The latter is a point-in-time check, not an atomic remote revocation transaction. Existing N09 admission remains independent when enabled. No permissions or network access added.

Native execute now uses its existing interpreter with 16,384 source bytes, 16 host tool calls per program (including search in this pin), 60-second wall-time limit and 16,384-byte output/log budget. Final formatted text is capped with an explicit truncation notice. The cap does not guarantee a bound on remote response transfer, intermediate objects, attachments or all native metadata; no hard CPU/network/provider token quota is claimed. These are conservative candidate defaults; the user can still use ordinary native direct mode. No automatic retries or extra inference.

Activation: prepare the separate exact-pin source worktree with `bin/cli-open n09-prepare` (explicit `--install-dependencies` only when needed and authorized), then `bin/cli-open tui --native-code-mode --project /absolute/project`. Existing native connections/configuration, providers, sessions and TUI are reused; ordinary unbound native permissions apply. Combine with an explicitly supplied `--native-budget-profile` for the existing budget candidate, or with N11 selected skills. The ordinary installed binary is untouched. This is explicit source-mode activation, not default binary activation. Rollback by reverting this commit and preparing the prior exact-source worktree.

CI now includes existing native Code Mode and MCP-default regression tests, the large-catalog instruction fixture and a native in-memory MCP fixture with 2,500 harmless registered operations. The latter checks compact initial context, bounded discovery page and pagination, exact search, allowed execution, denied operation, native direct fallback and refusal from an old snapshot after attachment closure. Records initial/discovery/observed response UTF-8 bytes; not final provider payload bytes or billed tokens. Native pin patch hunk context and counts were checked against source; Bun/integration tests have not run in the editor. Previous run 46836493546 passed Portable and Linux; OpenCode failed at N11 test missing Skill.Service in the test layer. Fixed that fixture to expose both native Skill.Service and SkillInstructions.Service with a location binding; no N11 runtime change. New exact-head CI and interactive qualification remain pending. N12 implementation is integrated into the opt-in source candidate, not yet verified or qualified for release. N12 remains PARTIAL pending observed evidence, including complete output/attachment bounds and provider-wire measurement. No N13 work.



## N11 native selected skills — implementation candidate

Base `8b69c2a`, pin `c0ad18b402eb2827fc1ee71c171b1177b3fc02d1`. Operator explicitly authorized advancing N11 while leaving N09/N10 open. Reuse native Skill.Service / ConfigSkillPlugin / SkillInstructions and native explicit skill activation, original Agent and Plugin registries and lifecycle. No new registry, agent, permissions, automatic plugin/skill installation or provider changes. The selected-documents adapter captures only explicit regular UTF-8 documents, applies existing sensitive path/content checks, four-document/per-document/aggregate limits and SHA-256 evidence. Native private standalone startup reads the owner-only snapshot before locations start; native config skill transformation adds manual-only immutable virtual entries scoped to the exact local project directory (not remote workspace), with content-bound aliases. Ordinary native registrations win collisions; no sidecars or model-driven load through native skill/read tools. Explicit native user attachments must originate in the original prompt and respect the existing merged agent/session deny rules; direct user activation applies the same deny check. Existing supervised selected-skill plugin retains its authorized native on-demand tool path but rejects reserved IDs, oversized input and collisions already present at registration. No automatic permission changes. Native plugin reload and normal skills continue using the original mechanisms; same-user trusted plugins and ordinary filesystem reads remain outside this snapshot boundary.

Activate: prepare the pinned source candidate with `bin/cli-open n09-prepare` (use `--install-dependencies` only with approval); run `bin/cli-open tui --project /absolute/project --native-selected-skill /absolute/skill/SKILL.md --approve-native-skills`. Repeat the flag for up to four documents. Use the original native skill picker to select the snapshot. Native source activation is independent of N09, or combine explicitly with an existing N09 profile; unbound mode has ordinary native permission policy, not durable N09 budget guarantees. Closing the TUI removes the private snapshot file, not existing native session history; selected content may be disclosed to the selected provider upon explicit activation. Ordinary default binary and native skills are unchanged. The snapshot name displayed is the original skill name, alias is content-bound. No N10 runtime logic changed; existing source patch registration extended. Prior CI run 46835349637 passed Portable and Linux; OpenCode failed solely at the reported missing bun:test import in n10-review.test.ts (the actual native route fixture passed). Corrected that test-only import without disabling any test; exact-head results pending.

Portable snapshot regression and pinned Skill.Service/SkillInstructions fixture registered in existing CI; full TUI/skill tool/user activation and plugin reload integration qualification remain pending. Code is a native integration candidate, not yet verified or production-qualified. N11 remains PARTIAL until those gates are satisfied. Rollback: revert this commit and prepare the prior exact source tree; no pin, credentials or existing configuration changed. No N12 work.



## N10 native Job and TUI candidate

Prior exact-head run [46834036755](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/46834036755) passed Portable, Linux and OpenCode for `4ead6d7`. This increment adds the pinned native server Session command handler and native TUI palette/slash actions `/n10-review` and `/n10-cancel`. The trusted launcher provisions one private, preapproved plan outside the project; the ordinary TUI is unchanged. The reserved command names are intercepted before model dispatch, checked against the exact session and a one-shot private capability, and run through existing Job.Service.start/wait/cancel and N09 effect reservation/settlement. The worker calls the independent existing sandbox validator, never passes raw feedback into a model or native job log, and writes an owner-only evidence file. No automatic retry, recovery descriptor, publication or provider request. The local TUI shows fixed pass/fail/uncertain status; cancellation is uncertain. Same-user plugins are not isolated by a private file; explicit operator plan approval is the authority, not the capability or database. N09 resource and transport limits remain unchanged.

Activation: prepare the exact pinned source again (`n09-prepare --install-dependencies` only with dependency-install approval). Use the existing `native-review --plan` command to obtain the exact command approval, then create an owner-only (0600) JSON plan outside the runtime/worktree with exactly `database`, `session`, `base`, `approval`, `command` (argv array), `seconds`, `command_approval`, `proposal` (the same reviewed edits object). Set `OPENCODE_DB` to the canonical absolute path of the existing native database, not a new account or database. Start the existing governed TUI with `--native-budget-profile FILE --native-review-plan PLAN --session SESSION --project WORKTREE`. The plan must match the saved idle root and registered Git worktree. The launcher prints the private evidence path. Use the native palette or `/n10-review` once; `/n10-cancel` cancels the active job. Restart requires a new explicit plan; no queued or synthetic correction. A test failure is definite only within the independent validator's existing classification; a report is local validation evidence, not proof of settled native accounting.

New patch is included in the exact-tree verification and disposable OpenCode CI application/reversal; three native Job fixtures cover authorized definite failure, denied reservation and cancellation with uncertain settlement and no replay. A native loopback server fixture also exercises the real command endpoint, denied token, one-shot execution and duplicate denial using a synthetic local worker. Prior portable N10 regressions passed. New exact-head CI, actual TUI interaction with approved review, actual isolated worker integration and safe automatic correction remain unverified; N10 stays PARTIAL while N09 remains incomplete. No N11 work. Rollback by reverting this increment; no upstream pin, credentials or existing provider changes.


### N10 operator-bound review (partial)

Use `native-review --plan` to bind a previously approved proposal and fixed validation command to a saved native root session in a registered linked Git worktree. Repeat with `--approve-command` and the same proposal on stdin to run the existing isolated validator. See [the native integration register](docs/INTEGRACION_NATIVA.md). No automatic correction or publication; native Job/TUI qualification remains pending.


### N09 private native budget candidate (not production-qualified)

Prepare a separate exact-pin source worktree with `bin/cli-open n09-prepare --install-dependencies` only after explicitly approving frozen dependency installation. The original OpenCode executable stays untouched. To opt in, select an existing root session and an owner-only JSON file outside the runtime and project: `bin/cli-open tui --project /absolute/project --session EXACT_ROOT --native-budget-profile /private/n09.json`. The profile has exactly `state` (absolute private SQLite path) and `profile` (the NativeFamily profile with root, location_digest, targets, requests, input_bytes, output_tokens, effects, seconds, create and optional max_inflight). The target entries bind exact catalog provider, model and SHA-256 of the final destination; never enter credentials into this file. The native SessionStore resolves ancestry at dispatch. This is a narrow candidate, not a guarantee for all providers or every native action. Do not use with live accounts until the qualification gates are satisfied. No silent fallback to the ordinary binary, no automatic provider changes. See docs/N09_NATIVE_BOUNDARIES.md.

CLI_OPEN adapts a pinned OpenCode engine for supervised local development. The current checkout provides isolated workspace review and Git publication, an authenticated loopback inference gateway with persistent task budgets, and selective project memory. It is a development checkout with an explicit, unqualified HTTPS read candidate. A general-purpose installable agent is still pending.

## Mandatory native integration target

The required end state is complete OpenCode with CLI_OPEN extensions integrated in the ordinary native execution path. See the [mandatory implementation contract (N01–N18)](docs/INTEGRACION_NATIVA.md) and the [canonical final audit prompt](docs/PROMPT_AUDITORIA_FINAL.md). MCP must include Cloudflare-inspired progressive discovery and bounded Code Mode composition while preserving existing connections and permissions. These are completion requirements, not claims of current qualification.

## Prepare on CachyOS

From a trusted checkout, as a normal user:

```sh
bash scripts/setup-cachyos.sh
bin/cli-open doctor --check
bin/cli-open plan
```

If dependencies are missing, explicitly opt in to the Arch package installation with `bash scripts/setup-cachyos.sh --install-system-deps`. The script preserves an existing pinned SDK and known local executable, refuses incompatible tracked changes, and never changes host-wide sandbox settings. The launcher is checkout-local; optionally add its bin directory to PATH. The bootstrap fetches only the pinned SDK revision into a temporary sibling directory, preserves existing checkouts, and fails if dependency installation or the readiness check fails. On Arch, keep the system fully updated; the optional package step does not refresh the package databases separately. A GitHub dependency download error is not proof of rate limiting. The doctor check verifies pinned binaries and attempts a fixed namespace probe; this is not full integration qualification. Use `doctor --require-ready` for a nonzero exit when prerequisites are missing. Run all profiles below.

The remote smoke fixture is opt-in only. It requires a locally supplied key, the exact HTTPS endpoint, model and operator approval. It sends only a synthetic marker for qualification. TLS uses the system trust store; proxies and custom CA environment overrides are not inherited. Token/byte limits do not guarantee a monetary limit. A missing usage field does not itself invalidate a complete SSE stream. No automatic retries or remote recovery are provided.

## Run a supervised file task

With a local Chat Completions server already listening on loopback, select its port and exact model ID.

```sh
bin/cli-open run ./README.md --port 8080 --model local-model \
  --prompt 'Summarize the setup steps in this file.'
```

Use `--prompt-stdin` for a multiline instruction. Each run opens a fresh native session and prints JSON. The gateway and isolated file worker start automatically. `--state` selects a new private state directory for the session and budget ledger. See `run --help` for cumulative budgets, the task deadline and `--upstream-timeout`. The deadline bounds the gateway even if the local model needs a longer inactivity timeout.

For a single tracked text file of up to 4096 bytes, add `--propose-edit "$PWD"` and save the JSON report. Examine the proposed changes and approval digest before passing the `proposal` object on stdin to `bin/cli-open apply-workspace "$PWD" --approve DIGEST`. The approved commit is created on a separate review branch.

For a local provider with Chat Completions JSON-schema support, add `--structured-proposal` to constrain the final replacement after the tool reads the full file. The CLI still validates the replacement and requires approval before publication.

Save the local port and model in a JSON file such as `{"port":8080,"model":"local-model"}`. Pass it with `--local-profile ~/.config/cli-open/provider.json` in place of `--port` and `--model`. The profile accepts only those two fields and always uses loopback.

Pass a project root as the source and repeat `--include` to select up to eight relative source files. OpenCode can glob, grep and read that local snapshot. The selected UTF-8 files share a 128 KiB limit. To request replacements in the selected files, use `--propose-edit` with the same root. Replacement inputs share a 4096-byte limit.

```sh
bin/cli-open run "$PWD" --include README.md --include implementacion/pins.json \
  --local-profile ~/.config/cli-open/provider.json --prompt 'Find the pinned engine version.'
```

After creating an approved local review ref, run an explicit validation command against that commit:

```sh
bin/cli-open validate-review --approve "$digest" --seconds 90 "$PWD" -- \
  python3 -I -B -m unittest discover -s tests
```

Validation reports the tested commit, exit code and bounded output. It uses a disposable writable copy of the Git archive with a private network. The validation command can use system binaries and committed project files.

Run `bin/cli-open find-skills` for the catalog address or `bin/cli-open find-skills 'Python tests'` to send that public search term to Vercel. Results provide names and sources. Installing or loading a skill is a separate action. [Vercel Skills Directory](https://skills.sh/)

The checkout launcher follows the Git revision in its checkout. To update a clean checkout on the release branch, use a fast-forward Git update, then rerun setup and `bin/cli-open doctor --require-ready`. To stop using the launcher, remove its bin directory from your PATH if you added it. Keep any state directories, local model files and Git reviews you want to retain.

## Native OpenCode TUI control center (preview)

Start from a clean, prepared CachyOS checkout:

```sh
bin/cli-open tui --project "$PWD" --profile "$HOME/.cli-open-chatgpt" \
  --local-profile "$HOME/.config/cli-open/provider.json"
```

Both provider profiles are optional. Use the existing terminal login command if the private OAuth profile is not connected. The launcher verifies the pinned runtime, starts OpenCode's original standalone TUI with a separate temporary home and working directory, and loads the local TUI-only plugin. Press Ctrl+P and select **CLI_OPEN control center**, or type `/cli-open`. Use `/cli-open-cancel` to request cancellation of the current supervisor operation.

The menu invokes existing supervisor commands for diagnostics, model catalog, bounded text questions and conversations, local selected-file tasks (including Responses, bounded Code Mode, one selected skill and serial delegated reads), isolated reviewed Python development candidates, memory context and public skill search. Every account-backed inference requires a confirmation; correction feedback and previous history are separately described. It never installs skills or automatically applies/pushes a candidate. Prompts for inference use stdin. The full successful JSON report is saved with owner-only permissions in the private report directory printed by the launcher. This directory persists until the operator removes it; do not share it. The preview is bounded and labels shortened content.

**Boundary:** the default standalone TUI composer, provider login and native tools outside the CLI_OPEN menu remain outside the qualified supervised boundary. The menu calls the existing supervisor. An explicit experimental local text candidate attaches the original TUI to a supervisor-owned native session and durable gateway:

```bash
bin/cli-open tui --project "$PWD" --local-profile "$HOME/.cli-open-local.json" --native-composer
```

Use an existing loopback model profile containing exactly `port` and `model`; the external model server must already be running. No account profile or parallel chat page can be combined with this mode. The candidate has a fixed model/port, text-only scope, private native history and budget ledger, no tool activation, no provider fallback and no automatic recovery. Default admission lifetime 300 seconds (explicit maximum 1800); 16 requests and 8192 output tokens, configurable via `--native-session-seconds`, `--native-session-requests` and `--native-session-output-tokens`. Each dispatch reserves its ceiling; only a fully validated complete stream with provider-reported usage settles the unused amount. Failed or uncertain work retains its full reservation. The footer reports charged, reported and held output tokens, not billing, and warns about the last truncated response. A prior operator report at d09c6a8 observed one real local native text turn; new exact-SHA qualification remains required. Production isolation, remote accounts and tool admission remain unqualified. See [the decision](docs/DECISIONES.md#r4-guarded-native-text-composer--interactive-candidate).

### Native selective memory candidate

Add `--native-memory` to the existing local `--native-composer` command to authorize selective retrieval from the selected project's private memory store. Existing entries are retrieved per turn without another model request; the bounded envelope is labelled untrusted and included only in the outgoing user message. No automatic memory writes, project path discovery, tool activation, or remote disclosure. The original native conversation remains unchanged. Retrieval failures omit memory, and the existing gateway budget still applies. This is a candidate, not evidence of a successful live run.

### Native local memory and history candidate (R4 follow-up)

The new opt-in `--native-memory-persist` saves only project-scoped retrieval consent, so later native local sessions for that project need no memory flag. `--no-native-memory` revokes consent without deleting entries. History selection keeps complete recent pairs and favors lexically relevant older pairs under an eight-pair / 16 KiB text budget; the latest question and native instructions remain intact. This is a lexical heuristic, not a tokenizer or semantic compression. Specify actual local model limits using `--native-context-tokens` and `--native-generation-tokens`. Reasoning variants remain unqualified. Native tools, delegation, Pair Device and remote OAuth are not enabled by these flags.

`--native-memory-write` separately opts in to saving explicit one-line user statements beginning with `Remember:` or `Recuerda:` after a validated complete stop. No assistant text or automatic transcript storage. Repeated statements are deduplicated; obvious credential text is rejected, not a comprehensive secret detector. The local gateway stderr reports save success/failure without content. This is not an autonomous memory summarizer.

### Native response-depth guidance and scoped workflows

`--native-reasoning auto` chooses low/medium/high response-depth guidance from explicit intent words; manual levels are also available. This does not reduce the output ceiling, choose a model, or make an additional inference. No reasoning parameter is sent unless `--native-provider-effort` explicitly declares a supported value. Actual provider support, especially Qwen/llama.cpp, must be verified separately.

The original TUI command palette now offers `/cli-open-code-mode`, `/cli-open-skill`, `/cli-open-delegate` and `/cli-open-delegate-auto` with optional instruction text. They invoke existing supervised native read-only task workflows, require selected files and explicit approval, and have separate bounded task ledgers. Auto delegation requires two distinct user-approved tasks. They do not activate model-driven tools inside the persistent text composer and do not merge histories. Responses and tool calling must be supported by the actual local provider.

### Pair Device observer protocol candidate

`--native-pair-observer` opts in to a loopback-only observer proof on the supervised native host. It reuses the pinned OpenCode single-use code service; the owner issues a code, the JSON client redeems it once, and receives a separate short-lived credential permitting only a fixed status endpoint. The owner can revoke it; issuing a new code invalidates the old observer. It cannot see prompts, history, files, credentials or provider settings, submit messages, run tools or change permissions. No LAN bind, tunnel, native browser app or phone-client integration is provided. This is not full native Pair Device support; the deterministic SDK test checks its boundary without remote connectivity.

### Local provider qualification (R6)

`bin/cli-open provider-probe --local-profile /absolute/provider.json --approve-local --llama-thinking`
sends only fixed synthetic loopback fixtures (at most seven requests, no retries, no real tools).
It checks actual structured tool calls and an opaque returned marker on Chat Completions and Responses.
A successful HTTP status or a textual tool suggestion is not a pass. The optional thinking comparison records
only byte counts, finish reason, fixed model-identity diagnostics and exact-answer flags, not reasoning text. A reasoning-only length result is not a final answer; never convert reasoning into user-visible content. This is an explicit diagnostic outside the production
task ledger, with a per-request timeout and requested output ceiling, not a hard upstream token guarantee.
No successful probe automatically grants permission.

For a confirmed compatible llama.cpp template, `--native-llama-thinking auto` controls
`chat_template_kwargs.enable_thinking` in the existing supervised local composer.
It requires a native reasoning mode and is mutually exclusive with declared provider effort values.
Default behavior is unchanged; the model cannot supply arbitrary template parameters.
Verify the switch on the installed server first. See the upstream llama.cpp server documentation for template
and tool parsing requirements. Unsupported tool calling remains blocked; no text-to-command fallback.

### R6 acceptance routes

The original TUI now exposes `/cli-open-provider-probe` and `/cli-open-chatgpt-probe`.
The second reuses the existing native OAuth synthetic read gate; it requires an explicitly supplied private account profile,
model selection and separate consent for up to two account-backed calls. It is **not** ChatGPT in the ordinary native composer.
Run it from the original non-composer TUI with the account profile; the local native composer still rejects account profiles.
The pairing SDK fixture now also checks replacement and revocation of unredeemed codes.
This is a loopback observer test, not evidence of a mobile app or remote-control integration.
Autonomous tool calls inside the persistent native composer, full mobile pairing, and ordinary account composer remain blocked.
Do not treat synthetic menu tests or provider HTTP status as end-to-end feature acceptance.

### R7 native account composer qualification

`bin/cli-open tui --native-account-read-test --profile /absolute/private-profile --native-account-model EXACT_CATALOG_ID --approve-chatgpt --accept-plan-output --native-session-seconds 300`

This is a one-turn qualification of automatic native tool invocation, not a general account chat mode. Select `--native-account-fixture read|skill|batch` at launch (default read). The natural question displayed at startup contains no native tool ID. It requires the existing dedicated OAuth profile with no native sessions, locks it, uses the same pinned SDK and original TUI, and admits only the natural fixture question `Devuelve únicamente la línea que contiene el archivo input.txt.` in the ordinary composer (no slash command and no tool name in the question). It allows exactly one fixture tool on the wire: native `read` on an in-memory marker file, the existing native skill plugin with a synthetic inventory document, or the existing bounded `run_read_batch` read-only Code Mode. The batch can only use the fixture read tool under its original time and call limits. The transport never forwards arbitrary local tool result text, only the independently observed marker. The existing OAuth read guard admits at most two account-backed requests with durable dispatch evidence and verifies the marker. No project files, shell, writes, tool delegation, pairing, arbitrary prompts or automatic retries. The profile path and credentials do not enter the UI. The report records observed native and transport results; cleanup must be independently verified. No hard upstream token cap. This candidate needs CI and independent real account qualification; other autonomous tools remain unconnected.

### R8 ordinary native account text and automatic analysis workers

`bin/cli-open tui --native-account-composer --profile /absolute/private-profile --native-account-model EXACT_CATALOG_ID --approve-chatgpt --accept-plan-output --native-session-requests 8 --native-session-output-tokens 8192 --native-account-delegate`

The original native composer accepts ordinary consecutive text questions with verified recent conversation history. No slash command, Qwen dependency or project file disclosure. Optional automatic delegation uses two independent **text-only** analysis requests on the selected model for complex comparison/audit prompts, then synthesizes their observations in the native turn. All requests share the same durable dispatch count, stop threshold for reported output, and deadline; no retries, recursive workers or automatic tools. This is not native subagent-session delegation. The upstream account route does not guarantee a strict output cap. An uncertain dispatch blocks subsequent work. The private account host cleans up its owned session and workspace at exit. Reports contain reservation/settlement metadata, not conversation content. Existing isolated tool qualification remains a separate mode.

### R8 mobile text-session pairing

An opt-in HTTPS browser companion uses the original Pair Device dialog's one-time code. Add `--native-pair-mobile --native-pair-bind PRIVATE_IPV4 --native-pair-cert CERT_PEM --native-pair-key PRIVATE_KEY_PEM` to either native text composer. The certificate must already be trusted on the mobile device and match the address; never bypass certificate errors. Only the specified private LAN address is bound. The administrative SDK stays on loopback. The paired browser may see recent text, submit ordinary messages to the same owned native session and interrupt its response; all existing admission and account budgets remain in force. Pairing is time-limited and reissuing a code or closing the host revokes access. No shell, file access, arbitrary APIs, tunnels or automatic model requests. This is a scoped browser companion, not the full upstream mobile client. It requires independent HTTPS/phone validation.

### R9 ordinary account composer with scoped native tools

The ordinary account composer now also accepts `--native-account-include RELATIVE_FILE` and `--native-account-skill /absolute/SKILL.md` (repeatable) with `--approve-account-context`. It captures only selected UTF-8 text snapshots, with path, credential-pattern and byte checks. Native read, skill and bounded read-only Code Mode are offered together when their resources are authorized. The model selects tools normally; it cannot enlarge the selection. All rounds share the existing account request and reported-usage budgets; at most three tool calls per turn, no retries or general shell/write authority. Tool results are untrusted and can be disclosed to the chosen account provider. These are candidate integrations pending SDK/live validation.

### R9 supervised account menu

Run `bin/cli-open` (or `bin/cli-open tui`) for the ordinary pinned OpenCode TUI, using the operator's existing HOME, XDG configuration, integrations, models, sessions, project, and native permission policy. The launcher adds only **CLI_OPEN settings** (`/cli-open-settings`) to the normal palette; it preserves native `/connect`, `/models`, settings, Pair Device, and other commands. No startup scope questions. Existing CLI plugin directives are retained; user config files and credentials are not copied or edited. Use `bin/cli-open tui --native-only` to launch without the additive CLI_OPEN overlay. Ordinary native turns are NOT governed by the separate CLI_OPEN gateway/budgets; native permissions remain authoritative. In CLI_OPEN settings, toggle diagnostics, preferred remote memory, and optional analysis workers, configure selected read/Code Mode files or skills separately, or open the existing advanced control center. The supervised ChatGPT option still requires separate explicit session consent and a dedicated OAuth profile; source disclosure is never automatic. The explicit legacy `--account-menu` and `/cli-open-connect`, `/cli-open-models` paths remain available without shadowing native commands. General cross-provider supervision, native hook integration of all improvements, and live account/device qualification are still incomplete.

### Guided local task (experimental)

The control center offers **Inspect capabilities** (deterministic profile template, no inference) and **Guided local task (preview)**. The latter requests approval for one local informational planning dispatch, validates a fixed profile recommendation, asks before continuing and requires the existing explicit selected-file and budget approval for read tasks. Model text never supplies command arguments or permissions. Each dispatch has a fresh state; there is no in-session activation or persistent grant. A malformed recommendation fails closed; use the manual menu. Only existing read-only local profiles are eligible. No shell, arbitrary MCP, installation, privilege elevation, or native composer integration is enabled. Planning adds a separate bounded inference request and is optional.

## Local v1 acceptance candidate

Use a prepared local loopback model profile. The opt-in acceptance command checks identity, exact active tool count, conditional capabilities and permission authority, then two grounded read tasks. It stops at the first failure. With `--self-improve`, only after all four checks pass, it uses the existing ChatGPT OAuth text development route to improve a disposable copy of the existing skill catalog, reviews the proposal and runs fixed mocked unit tests in the existing isolated candidate validator. The production catalog and Git refs are unchanged. Reports are private; no real inference is run by ordinary CI.

```sh
bin/cli-open qualify-v1 --local-profile "$HOME/.config/cli-open/provider.json" \
  --approve-local --model-context-tokens 8192 --model-output-tokens 768
```

To request the separate account-backed self-improvement after the local gate, add `--self-improve --profile "$HOME/.cli-open-chatgpt" --chatgpt-model MODEL --approve-chatgpt --accept-plan-output`. Choose the exact model from the existing catalog. Optionally approve bounded correction with `--oauth-attempts 2 --approve-test-feedback`. No OAuth request is made if a local check fails.

The model must return the requested JSON. Failure is evidence, not a reason to relax permission checks or automatically retry. The command reports provider usage from the task ledger where available. The self-improvement candidate is review-only and must be independently evaluated before a separate publication decision. For an operator-selected small tracked Python change, `local-develop` or the Local development candidate TUI menu uses the same existing review and isolated unittest validator. No administrative privileges or account access are involved. Native composer integration, in-session activation, persistent authorization, local conversational continuity and general Codex parity are not qualified by this workflow.

### Local conversation and correction preview

Type `/cli-open-chat your question` in the native OpenCode composer. The native slash extension dispatches to CLI_OPEN, not the ordinary OpenCode provider. Choose a new or existing private conversation; the supervisor persists bounded text history and requires user approval for every turn and selected file scope. File-derived turns are not carried forward. `/cli-open-revoke` clears carried context; `/cli-open-new` switches conversation. Private reports are not deleted. The ordinary unsuffixed composer remains outside the supervised boundary; this is not native session projection. The optional guided scope asks the local model for a fixed read-only profile recommendation in one separately approved planning request; it never authorizes the profile. Read/search, selected skills, Code Mode and serial workers still require explicit scope confirmation for the current turn. No privileges persist across turns. No administrative privileges are enabled.

Local development is single-attempt only. Automatic correction is exclusive to the explicitly authorized `chatgpt-develop` OAuth route, with at most three bounded attempts and separate feedback approval. Local inference and validation each run in a fresh managed child so hard CPU limits cannot leak into later stages. No application, fallback to OAuth, or publication occurs automatically.

### Native capability observation

The supervisor observes the private pinned SDK tool registry and its permission-filtered snapshot for fresh supervised tasks. It never imports the ordinary user's global OpenCode configuration or starts external MCP servers for inventory. Every successful provider request is also inspected at the existing filter boundary. Reports contain bounded names, first/last accepted exposure, counts, filtered names, and authorized names not advertised; a final structured answer with tool_choice=none reports no callable tools. Registry entries and configured profile policy are not effective per-resource permission grants. The native execution checks remain authoritative. A registry unavailable result is explicit, not a fabricated inventory. Recovery continues to use its existing admission path. `capabilities` without a task is still a deterministic profile template. Local chat reports forward the observation and the TUI displays its last exposure. No credentials, raw prompts, schemas, paths or MCP server configuration are recorded by this inspector.

The compact system identity is refreshed with actual filtered names and count; tool definitions remain native. External MCP lifecycle, full native Code Mode catalog activation, ordinary composer routing, saved per-resource permission inspection and administrative authentication remain separate qualification gates. This change does not upgrade OpenCode or authorize tools.

## Develop and test

Use Git and Python 3.11 or later. The portable profile also uses Node.js 18 or later and ripgrep for its JavaScript and path-discovery fixtures. The full Linux and OpenCode profiles require an unprivileged Linux x86-64 user, working Bubblewrap namespaces, loopback sockets, and the tools reported by the supervisor. The suspended-restart fixture uses Linux PID file descriptors to signal only the synthetic native process it owns.

```sh
python3 -I -B implementacion/supervisor doctor
python3 -I -B tests/run-suite.py portable
python3 -I -B tests/run-suite.py linux
python3 -I -B tests/run-suite.py opencode
```

The OpenCode profile pins OpenCode v2.3.2 at revision `c0ad18b402eb2827fc1ee71c171b1177b3fc02d1` and Bun 1.4.4. It checks executable SHA-256 values before running either executable. The prepared source belongs at `.fase1/opencode`, the CLI at `.fase1/opencode/packages/cli/dist/cli-linux-x64/bin/opencode`, and Bun at `.fase1/tools/bun-linux-x64-baseline/bun`. For a fresh Linux test checkout, run:

```sh
git clone --no-checkout https://github.com/anomalyco/opencode.git .fase1/opencode
git -C .fase1/opencode checkout --detach c0ad18b402eb2827fc1ee71c171b1177b3fc02d1
python3 -I -B tests/provision-engine.py
(
  cd .fase1/opencode
  test "$(git hash-object bun.lock)" = 0ea44ccaa17fcfccbc057839ae8aa8fe31e38af3
  ../tools/bun-linux-x64-baseline/bun install --frozen-lockfile --ignore-scripts
)
```

The provisioner verifies archive sizes and SHA-256 checksums before extraction. It verifies the executable hashes before installation. The embedded SDK fixture uses the pinned source and its frozen dependency graph. See [acquisition and build evidence](docs/PRUEBAS.md) for the original pinned build and [the upstream release](https://github.com/anomalyco/opencode/releases/tag/v2.3.2) for distribution artifacts.

The test profiles use synthetic inputs and providers. The Linux profile exercises the private namespace and real HTTP clients on loopback. The OpenCode profile also exercises the CLI and the native SDK when its dependencies are present. Hosted runner capabilities and real model inference have separate acceptance criteria.

### Optional supervised tools

Use `run --responses --code-mode` with a compatible local Responses endpoint to enable the native read batch tool. Each batch reserves three slots from `--max-tool-calls` before execution and may attempt up to two native reads of the selected snapshot. The final answer still requires a direct read.

Use `run --responses --skill path/to/skill-id/SKILL.md` to authorize a local document for native skill lookup. Up to four documents of 4,096 bytes each may be selected. The provider sees the selected skill catalog and receives the document when the model invokes the skill tool.

Use `run --delegation manual --delegate 'Read task'` with local Chat Completions to run one or two operator-supplied tasks. AUTO starts workers when two distinct instructions were supplied. OFF is the default. Workers run serially under the same gateway budget and read-only workspace as the primary session.

The fixed synthetic MCP receipt probe can be enabled with `run-read-task --synthetic-mcp allow`. Set `--max-mcp-calls` to cap its lifetime effects. Use the same explicit limit when reopening an eligible interrupted probe.

## Gateway deadlines

The HTTP listener defaults to five seconds of client inactivity and ten seconds for the entire request to be parsed. Set `CLI_OPEN_GATEWAY_CLIENT_IDLE_SECONDS` and `CLI_OPEN_GATEWAY_PARSE_SECONDS` independently. The upstream inactivity timeout is configured with `CLI_OPEN_GATEWAY_TIMEOUT_SECONDS`. An authenticated task still has its own absolute deadline and cumulative budget. Its streaming request is cancelled when the downstream disconnects.

## Project documentation

- [Current state](ESTADO.md) and [continuity](CONTINUAR.md)
- [Roadmap and acceptance gates](PLAN_PARA_CODEX.md)
- [Technical report](INFORME_TECNICO.md) and [architecture decisions](docs/DECISIONES.md)
- [Regression evidence](docs/PRUEBAS.md) and [change history](docs/CAMBIOS.md)
- [Threat model and supported boundaries](SECURITY.md)

## Experimental ChatGPT text proposal

The text proposal command uses the pinned native OpenCode OAuth service in a dedicated private profile. Select up to eight existing source files with a combined limit of 4096 bytes. Each invocation requires approval to disclose those files and acknowledgment that the plan has no strict upstream output-token cap. It admits one stateless Responses dispatch and hands the resulting replacements to the existing Git review workflow.

```sh
profile="$HOME/.cli-open-chatgpt"
bin/cli-open chatgpt-check --profile "$profile"
bin/cli-open chatgpt-login --profile "$profile"
bin/cli-open chatgpt-models --profile "$profile"
bin/cli-open chatgpt-propose /absolute/isolated/project --profile "$profile" \
  --include example.py --model MODEL_SLUG --prompt 'Improve the selected file without changing unrelated code.' \
  --approve-chatgpt --accept-plan-output
```

Open the official authorization URL in a browser on the same CachyOS machine. Keep the URL private. Use the same profile across invocations, outside the runtime checkout and any reviewed repository. OpenCode stores authorization in that profile and handles renewal when a generation needs it. An existing connection skips browser consent. If the provider rejects a revoked connection, use a fresh private profile for new consent. Press Ctrl-C to cancel.

`chatgpt-check` verifies SDK startup and method registration. `chatgpt-models` shows the pinned catalog after sign-in. Live model eligibility is determined at dispatch. Use an exact catalog ID; the native catalog resolves supported aliases to the upstream model. A proposal can fail local size or review checks after consuming quota. Inspect the diff before using the existing explicit approval and validation commands. The text bridge creates a fresh generation for each request and reuses the OAuth profile. Persistent supervised OAuth tool sessions remain pending.

Reference: https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations

## Experimental bounded text chat

These commands reuse the dedicated native text bridge without enabling native tools. Each inference requires explicit disclosure and plan-usage approval; the provider's strict upstream output-token cap is still unavailable. The stateless `chatgpt-ask` accepts a question, optionally with a small explicitly selected file snapshot. `chatgpt-chat` stores a bounded local transcript in a separate private directory and selects recent complete turns for the next request. It is not a persistent native SDK session.

```sh
# Reuse an already connected private profile.
profile="$HOME/.cli-open-chatgpt"
state="$HOME/.cli-open-conversation-demo"
bin/cli-open chatgpt-ask --profile "$profile" --model MODEL_ID \
  --prompt 'Answer in one sentence.' --approve-chatgpt --accept-plan-output

# New conversation; directory must not already exist.
bin/cli-open chatgpt-chat --profile "$profile" --state "$state" \
  --model MODEL_ID --new-session --max-requests 2 --prompt 'Remember blue.' \
  --approve-chatgpt --accept-plan-output
bin/cli-open chatgpt-chat-status --profile "$profile" --state "$state" --model MODEL_ID
bin/cli-open chatgpt-chat --profile "$profile" --state "$state" \
  --model MODEL_ID --prompt 'Which color?' --approve-history \
  --approve-chatgpt --accept-plan-output
```

The conversation budget is immutable (1–12 requests). Each invocation persists its reservation before dispatch. An explicit zero-dispatch report releases the reservation; an uncertain outcome blocks continuation until the operator acknowledges the reservation as consumed using `chatgpt-chat-resolve` with the same profile, model and state and `--confirm-consumed`. This does not refund a reservation, retry a request or contact the provider. The status command returns only counters and readiness, without loading the provider. Prior turns are resent only with separate approval; the local transcript is not encrypted and is stored with owner-only permissions. Do not put private material in a conversation or share its state file. The stored history is bounded, not a complete archive. Potential credential-like answer text is returned locally but withheld from history. Long turns are truncated for history with a marker; the full verified answer is returned. If final persistence fails, the answer still returns with `history_persisted: false`; inspect status before continuing. For prompts that should not appear in process arguments, use `--prompt-stdin` instead of `--prompt`. If initialization fails before any state file is written, use a new directory or remove only the confirmed empty directory with `rmdir`. Status intentionally refuses while another owner holds the conversation lock. The provider profile and conversation directory must be disjoint. A model change requires a new conversation; the profile binding is to the canonical local path, not a verified account identity.

For a stateless selected-source question, provide `--source /absolute/project --include example.py` with `chatgpt-ask`. Selected regular UTF-8 files share the explicit text source budget described below. Native tools, arbitrary commands, edits, and publication are unavailable in either text command. Offline tests and live qualification are tracked separately in the project evidence.

## Bounded reviewed development candidate

The new `validate-proposal` command takes the same approved proposal JSON as `apply-workspace`, constructs its prospective Git tree with a temporary index, and runs an operator-selected command inside the existing Bubblewrap boundary. It writes candidate Git objects but creates no ref and changes neither the checkout nor its index. Validation reads tracked blobs directly; export-ignore and export-subst do not change the tested bytes. Symlinks, submodules, oversized trees and unsupported snapshots are rejected.

`chatgpt-develop` combines the native ChatGPT text proposal bridge with review, isolated testing and opt-in correction. It is not native interactive chat, a general tool loop, or a replacement for the supervised OAuth transport. It requires an explicitly selected project snapshot, model, test command and disclosure approval. One request is the default; up to three attempts require separate approval for bounded test-feedback disclosure. An uncertain inference, rejected review, stale base, duplicate proposal or failed validation environment stops the loop. There is no automatic application or push.

```sh
# Run from the stable runtime checkout, against a separate synthetic Git repo.
profile="$HOME/.cli-open-chatgpt"
bin/cli-open chatgpt-check --profile "$profile"
bin/cli-open chatgpt-login --profile "$profile"
bin/cli-open chatgpt-models --profile "$profile"

bin/cli-open chatgpt-develop --profile "$profile" --model MODEL_SLUG \
  --include example.py --create test_example.py \
  --prompt 'Correct the selected function and add a focused test.' \
  --approve-chatgpt --accept-plan-output \
  --attempts 1 --seconds 300 --test-seconds 45 \
  /absolute/synthetic/project -- python3 -B -m unittest test_example
```

Open the official local OAuth URL in Brave on the same CachyOS machine and confirm consent personally. Do not copy profile databases or credentials into the target repository. Start with a one-attempt synthetic test. Selected existing sources must be clean tracked UTF-8 files and fit the text source and request budgets; a new path must be explicitly authorized and absent in an existing directory. The combined selection is limited to eight paths. The full-replacement proposal must fit the text answer budget. The upstream plan-usage route has no strict output-token control. The test command is chosen by the operator, never the model. Tests run with network and host mounts restricted by the existing sandbox; dependencies are not installed automatically. Test feedback may contain sensitive information, so do not authorize its transmission for private data; heuristic credential screening is not a guarantee. Git approval is still a separate human action.

The self-development mission (native `find-skills` integration) is deliberately not implemented here. Native Code Mode, general MCP/skills invocation, persistent native chat and supervised OAuth tool sessions retain their separate qualification gates.

### Local text budgets

The text commands accept per-invocation byte and event budgets. The selected source budget applies to `chatgpt-ask`, `chatgpt-propose` and `chatgpt-develop`.

| Option | Default | Maximum |
| --- | ---: | ---: |
| `--request-bytes` | 256 KiB | 1 MiB |
| `--stream-bytes` | 16 MiB | 64 MiB |
| `--answer-bytes` | 256 KiB | 256 KiB |
| `--event-bytes` | 2 MiB | 2 MiB |
| `--max-events` | 131,072 | 131,072 |
| `--source-bytes` | 128 KiB | 128 KiB |

The serialized request must also fit after JSON escaping and SDK framing. Proposal preflight reserves one quarter of the answer budget for growth. The stream budget is further bounded by the enforced per-file resource limit. The bridge checks complete SSE frames incrementally, keeps a private anonymous temporary copy of the wire stream, and streams it to the native SDK after valid completion. Successful reports include byte counts, event count, elapsed transport time, Bun process RSS and provider-reported token usage when present. Failures report fixed diagnostic codes and observed counters. Local cancellation may occur after the provider has charged plan usage. [Transport audit and separate limits](docs/DECISIONES.md#bounded-extended-text-transport)

Chat-only credential heuristics also screen common credential-shaped text; they are incomplete and cannot replace explicit disclosure approval. Private abandoned staging files are cleaned on an authorized state mutation; read-only status does not modify them.


For the experimental local Responses read-only profile, `bin/cli-open run PROJECT --include FILE --port PORT --model MODEL --responses --prompt 'Explain the selected file.'` uses the existing native SDK and isolated snapshot. It is fresh-only, loopback-only and not a ChatGPT sign-in tool session. No automatic publication. Qualification pending; the existing default Chat Completions path is unchanged.

### Audit follow-up: local recovery and SDK source preflight

`run` checks the pinned SDK revision, lockfile and tracked source before gateway admission, using the same read-only check as doctor. This does not attest installed dependencies or prevent concurrent local changes; full dependency integrity remains pending.

`local-chat-status` reports counters only; `local-chat-resolve --confirm-consumed` acknowledges an uncertain turn without refund or inference. Both require the same `--local-profile` and `--state`. `local-chat --without-history` explicitly omits prior text for that turn (no deletion); do not combine with `--approve-history`. TUI commands: /cli-open-status, /cli-open-resolve, /cli-open-chat-no-history. Local coordinated inference uses one captured port/model pair; a changed profile requires a new conversation. No automatic retries. Qualification has an explicit `--upstream-timeout` (default 120, max 300, within task deadline); record any different timeout when comparing results.

### Output termination diagnostics

The native host records the pinned SDK's normalized finish reason. A verified output-token cutoff is terminal and cannot be parsed as a proposal or added to local chat history; the reservation is retained. No output budget is automatically increased and no retry is triggered. Resource reports distinguish sampled aggregate CPU monitoring from a hard aggregate quota (not implemented).

The same terminal policy distinguishes a matching incomplete Responses event with reason max_output_tokens in the local Responses gateway and the ChatGPT text transport. OAuth correction preserves the preceding tested candidate if its correction is cut; the diagnostic is not evidence of real OAuth qualification.

Chat Completions output-length detection now also observes the authenticated gateway SSE at the SDK fetch boundary. A length finish for the selected choice is sticky and blocks a later native continuation before another reservation, even with spare request budget. The original stream is unchanged; the terminal task cannot accept a partial answer. The synthetic correction fixture's outer watchdog exceeds its own internal deadline; this does not change production budgets.

The real OAuth text bridge prefixes the shared CLI_OPEN identity at its dispatch boundary, with an explicit text-only scope. This metadata is carried in the existing single user input, not a new privileged system message, and counts against the existing serialized request budget. It describes other approved profiles without advertising them as current tools or copying the local registry count. The local and OAuth source checks share the same pinned SDK verifier; dependency attestation is still separate. No extra inference, automatic budget increase or new OAuth capability is introduced.

Incomplete recovery states are rejected before expensive pinned SDK verification and resource admission when the private ledger is missing or shorter than a SQLite database header. Valid-looking ledgers still require all existing recovery checks after admission. No state is repaired, initialized or dispatched as a side effect of this early rejection.

Recovery preflight shares the gateway's read-only persisted task/budget predicate after authenticating the saved binding. Exhausted request/byte/output reservations, inconsistent budgets, closed/expired tasks and unresolved operations reject before SDK setup. Native scope/binding and owner-lock checks precede expensive recovery runtime preparation; the gateway still repeats its original locked admission and credential transaction. No refund, extra request, state repair or cached integrity waiver. The multi-case synthetic recovery fixture uses a longer test-only lifetime to distinguish exhaustion from expiration, logs rejection latency, and preserves all state and network assertions.

For structured read-only answers, `run --json-answer-after RELATIVE_FILE` requests a JSON object only after the selected file's complete content is verified in the native provider transcript. A single-file task uses input.txt; a project must explicitly include the named file. This is local Chat Completions only, not Responses, remote, delegation, or proposal mode. The final generation retains the exposed schema names for audit but forbids further tool selection and provider continuation. The provider must support JSON object mode; this is not a guarantee of semantic correctness. Qualification preserves the original answer and strict parsing, verifies delivery and all marker/identity/tool/count fields, and never repairs invalid JSON or retries a failed gate. The first two informational checks are unchanged in format.

Structured read finalization now uses a separate text-only provider transcript: verified, digest-matched merged file text as untrusted data, no native tool definitions or historical tool-call syntax, and an explicit previous read-phase inventory. The `--json-read-report` option selects a schema for marker/agent/tools/count without pre-filling values. Qualification checks those values and the read-phase evidence, not the final zero-tool count. A protocol tool call in the final stream is rejected before the SDK receives that frame. The report's result contains the verified merged required file, not merely the last read page. No model retries or budget increases. This changes the read-gate protocol; compare consumption accordingly.

An independent audit of b46b10e confirmed the deterministic layer (CI, focused checks, Portable/Linux/OpenCode suites) and the pinned sampling protocol, but the real Qwen3-1.7B gate still fails `optional_capabilities`: the model returns an empty capability list instead of the five inventory IDs, so the grounded file and project read controls are not reached and OAuth/self-improvement stay blocked. V1 is not qualified. Evidence, per-question answers, consumption and next steps are in `docs/AUDITORIA_V1_b46b10e.md`. A local llama.cpp server must be started with `--alias` matching the profile model name, because the gateway rejects streams that echo a filesystem path as the model.

Qualification protocol structured-local-v2 explicitly requests temperature 0 and seed 42 (override seed with qualify-v1 --local-seed). These are requested wire settings, not a guarantee of deterministic GPU/CPU execution or correctness. Fresh local Chat Completions run accepts --local-temperature and --local-seed; ordinary calls without them are unchanged. Informational identity/capability gates use a type-only JSON schema: no enum, const, expected answer or automatic repair. The semantic checks and stop-on-failure remain unchanged. The verified page merger has direct Bun regression tests. SDK symlink rejection has a distinct diagnostic; source integrity checks remain unchanged.

Independent model diagnosis: `qualify-v1 --diagnostic-only` collects independent local semantic failures without qualifying V1 or authorizing OAuth development. A standalone, explicitly approved `chatgpt-ask` can evaluate the same nine questions in one request, even when a local semantic gate failed. See [model diagnosis protocol](docs/DIAGNOSTICO_MODELOS_V1.md). The shared identity now explicitly distinguishes other-profile optional capabilities, current callable tools and unimplemented features. Official qualification remains fail-fast and unchanged in its semantic requirements.

### Native capability discovery (R1 experimental)

Inspect the installed pinned native registry without a model request or opening the account database:

```sh
bin/cli-open chatgpt-capabilities --profile "$profile" --seconds 60
```

Then, with explicit approval to disclose bounded tool names and consume one eligible plan request:

```sh
bin/cli-open chatgpt-ask --profile "$profile" --model MODEL_ID \
  --discover-capabilities --approve-chatgpt --accept-plan-output --seconds 240 \
  --prompt "Distinguish observed registered tools, current callable tools and optional profiles. Recommend an existing profile for a read-only task; do not execute."
```

The clean native probe uses a disposable session and DB, deny-all rules, a memory workspace and no network. The reported registry is a reference observation, not the authenticated OAuth tool registry; the current text invocation has zero exposed/callable tools. The optional flag does not accept source files. The one-request stream/replay gate is unchanged. The normal text mode remains unchanged. A native OAuth execution profile and dynamic capability grants require separate qualification.

### Selective capabilities and guided tasks (R1 preview)

Ordinary OAuth questions do not include the full native registry. For a compact answer-or-request recommendation:

```sh
bin/cli-open chatgpt-ask --profile "$profile" --model MODEL_ID \
  --guided --approve-chatgpt --accept-plan-output --seconds 240 \
  --prompt "Explain this project; request selected-file context only if needed."
```

A structured request is not an action or permission. The **ChatGPT guided task** entry in /cli-open can ask the operator to select exact project files, then request explicit approval for a second and final account-backed text request. If the model recommends reviewed development, the operator starts that existing workflow separately. There is no automatic execution or provider switch. Full registry and profile requirements are sent only with explicit `--discover-capabilities`.

For actual local native project reads, narrow the provider tool schemas and native permissions with `--search-tools none` (read only), `glob`, `grep`, or `both` (default existing search behavior when omitted). For example:

```sh
bin/cli-open run /absolute/project --include example.py --local-profile /absolute/provider.json \
  --search-tools none --prompt "Explain the selected file."
```

This option does not widen file scope and cannot be combined with remote, batch, delegation, MCP, recovery or proposals. Native OAuth tool execution remains unqualified; guided OAuth uses bounded text snapshots, not tool calls.

Run the deterministic portable suite from the repository root using `python3 -I -B tests/run-suite.py portable`. Do not rely on dotted `tests.*` imports with isolated Python mode; the runner uses unittest discovery and the existing Node fixtures. For the full pinned native integration use `python3 -I -B tests/run-suite.py opencode --skip-oauth` on the qualified Linux host with the prepared dependencies. Neither command performs a real model inference.

### Experimental native OAuth read qualification

This is a separate fixed synthetic experiment, not a general project agent. Only after the exact commit's CI and the pinned SDK fixture pass, explicitly authorize one probe:

```sh
python3 -I -B tests/run-suite.py portable
python3 -I -B tests/d079-sdk-admission.py
# Use an existing dedicated canonical OAuth profile and a NEW private evidence path.
bin/cli-open chatgpt-read-probe --profile "$profile" --model MODEL_ID \
  --state "$HOME/.local/state/cli-open-probe-unique" --seconds 240 \
  --approve-chatgpt --accept-plan-output --approve-native-probe
```

The evidence parent directory must already exist and be trusted. No user files, shell, network tools, writes or additional permissions are supplied to the model. At most two account inference dispatches: native read selection and final answer; each reserved durably before dispatch. There is no strict provider output-token cap. Do not repeat a failed or uncertain probe. Inspect the private reservation files and fixed diagnostic. Success requires verified native tool completion, two complete stream replays, exact marker and cleanup. Account support and V1 remain unqualified until independently observed. Keep the account profile private and use only the current runtime; text hosts now disable native startup recovery.

The read probe now reports fixed transport stage/check, HTTP status, classified Content-Type, byte and event counts, completion/validation/replay states, and native read count. Known SSE-compatible labels are candidates, never evidence of success by themselves. The private `probe-owner.json` contains only generated resource IDs; the owner checks exact IDs read-only after normal host exit. A success must include `cleanup_verified: "verified-absent"`. Report cleanup as unverified after a hard interruption unless independently checked. Do not share the profile, raw headers, response bodies, or credentials. Never reuse a failed probe's evidence directory.

## R3.1 — native TUI report integration (candidate)

Reuse the existing supervised TUI control center and slash commands. The native task report's existing native_capabilities section now carries bounded first/last measurements of the accepted policy objects, using the same original/final objects as exposure observations. The panel displays the last byte delta and clearly labeled rough token estimate separately from actual provider usage. Legacy/missing/malformed measurements are omitted or explicitly unavailable. No new UI, process, transport, permission, model selection, or inference. The ordinary native composer remains outside the qualified supervised boundary; no claim of metrics coverage on that path or on every account route. Synthetic panel tests added; not executed in this editing environment. Exact new head CI and independent validation required before merging. Interactive rendering remains a separate acceptance gate.

## R3.2a — compact local chat context (candidate)

Native-first classification: EXTENSIBLE P1. The pinned OpenCode SessionContext.select/load and SessionHistory entriesForRunner consume native session storage; SessionCompaction.Service can start a billed summary inference. Reuse the existing supervised fresh-turn bridge until the native persistent-session admission and lifetime-budget gate (R4) is qualified. No extra native summary call, duplicate history engine, or core patch. Local owner: local_chat.py; reuse chatgpt_chat.py's existing compact UTF-8 JSON encode. Preserve the exact prior newest contiguous suffix, admission byte cap, history consent, order, values, reservation, no-history/revoke behavior and file-derived exclusion. Smaller encoding never admits extra old pairs. Emit only before/after/saved local prompt bytes in the existing report; the existing TUI panel displays them separately from provider usage. This is lossless JSON representation of the selected data, not a model-token or quality guarantee. Focused offline tests cover Unicode, escape/whitespace preservation, selection boundary, no-history, private numeric reports and panel rendering. No live inference, no provider or R2 change. Roll back by reverting this candidate. R3.1 parent ee50c35 has portable/Linux hosted success and OpenCode pending at time of preparation; R3.2 must pass its own exact-head gates before integration. Tests not executed in the editing environment.

## Optional TUI context diagnostics (R3.2a follow-up)

The existing native CLI_OPEN panel hides R3.1 request measurements and R3.2 local prompt byte savings by default, including the structured preview. Open /cli-open > Display settings to show or hide them for the current TUI session; launch with `bin/cli-open tui --show-context-metrics` to opt in from startup. The launcher passes a boolean via the existing private plugin options. This is a presentation preference, not persisted across launches, and does not disable measurement, private reports, provider usage, warnings, approvals or controls. No inference or child process on settings changes. No new configuration store or TUI. Tests cover default hidden, opt-in, on/off switching, private report preservation and launcher options. New tests and exact-head CI pending; no live inference or local test execution claimed.

## R3 efficiency batch — candidate after R3.2a

R3.2a was integrated at 3539897 after local operator report (29/29 TUI) and exact-head hosted run 46603651321 (all three jobs passed). R3.2b candidate counts legacy history JSON bytes incrementally rather than serializing the entire retained suffix per iteration; identical admission, chronology, selected pairs and output. R3.3a candidate avoids intermediate duplicate request measurement in the native host, which already observes the accepted final projection, and attributes in-place developer additional_tools declarations to the existing tool catalog partition; strict Responses guard and native tool schema/permission enforcement remain unchanged. R3.5a preparation reuses one validated memory envelope and encoded prompt for rendering and measurement; no cache, persistence, filter, authority, budget or prompt-content changes. Native-first: existing owners local_chat.py, context.py, task_request_policy.mjs and task_run.ts; pinned SessionContext/SessionHistory/SessionCompaction and native tool service remain the owners of native sessions/catalog; no new agent, TUI, transport, inference, compaction or cache. TUI uses existing optional context diagnostics for tool catalog bytes; hidden by default and no new dispatch. New deterministic regression tests compare old selection, exact memory prompt, disjoint byte accounting, deferred measurement equivalence and optional panel display. These changes reduce redundant local preparation work or improve measurement, not proven additional provider token savings. R3.4 native compaction, remaining R3.3/R3.5 work, R3.6 real comparison and R4-R7 not qualified by this batch. No tests run in editing environment; require exact-head hosted CI and independent validation. Roll back by reverting batch; no changes to R2.

## Consolidated validation checkpoint on main

The R3 efficiency batch e97a179 was integrated after operator-reported portable PASS (213 tests, one skipped) and exact-SHA hosted run 46689818841 (all three jobs passed). All four historical development branches are ancestors of main or identical; no outstanding branch changes. Do not merge old revisions again. Subsequent compatible work uses main without force updates, with rollback commits and explicit qualification status.

This follow-up adds a matched R3 local-history benchmark (one/four pairs, ES/EN, exact legacy UTF-8 byte comparison), R4 pending/revocation negative regressions for the existing supervised continuity, R5/R6 native panel selection membership validation (no change to provider routing, security policy or model authorization), and R7 one-command deterministic validation using the existing three profiles. Run `python3 -I -B tests/run-suite.py all` on a clean checkout; all profiles run sequentially with OAuth fixtures skipped, and the final numeric/status summary includes the tested SHA, pinned SDK, timings and checkout cleanliness. Nonzero/timeout/unavailable profiles are not passes. Run `python3 -I -B tests/r3_1_benchmark.py` for synthetic context metrics. No live inference, new provider, persistent native session, remote connection, cache or automatic compaction. No new TUI controls or diagnostic clutter. This is a preparation/validation increment, not completion of R3–R7. Native session/compaction, catalog integration, routing, platform/pairing, real performance and strict V1 gates still require qualification. Tests on this commit pending; no execution claimed by the editor.

## Native catalog and session facts integration on main

Base 50f27e0 (runtime b2a804b, verified hosted run 46691963034). R3/R5/R6: existing task_sdk.ts now uses pinned Tool.Snapshot.codeModeCatalog and CodeModeCatalog.summarize (packages/core/src/tool.ts and codemode/catalog.ts) to report numeric catalog coverage without descriptions, signatures or additional permissions. The full execute catalog remains absent when execute is denied; bounded read batches continue using native Tool.check. R5: native Model.Info (packages/schema/src/model.ts) is projected from the existing host.model.list, with bounded variant IDs and catalog context/input/output limits; neither entitlement nor variant activation is inferred. Explicit model selection and transport remain unchanged. R4/R7: reuse existing host.sessions.get terminal Session.Info tokens (packages/schema/src/session.ts; session/usage.ts native normalization) for primary-session observations, never substitute these for the independent ledger, include child spend, or claim verified billing. Existing optional TUI display setting hides new technical counters by default; old reports and account discovery's strict public shape remain compatible. Tests extend pinned d079 synthetic native catalog permissions and session/model metadata plus portable report/panel checks. No upstream edits, new branch, provider request, broad Code Mode, compaction dispatch, persistent session or Pair Device remote integration. Remaining gates: native persistent session and scoped compaction admission, native variant execution/routing, platform and pairing qualification, real matched performance and V1. No test execution claimed in editor environment; require exact-SHA CI and local focused validation. Revert this commit for rollback.

## Integrated TUI validation and native continuity candidate

Validated base 54618b5: operator reports 35/35 TUI, Portable and Linux pass; hosted run 46706405264 independently verified all three profiles and exact SHA in the portable checkout log. Local all-run remains unconfirmed after external timeout. No inference was made.

R3: use the pinned SessionCompaction.node / native State.transform configuration to disable speculative background summaries only for the existing supervised task host. Native foreground compaction and existing gateway checks remain; no new manual compaction command or automatic retry. R4: exercise the native Session synthetic/inbox API in an isolated no-provider fixture, reopening the same SDK database, verifying queued inert context and cancelling it. This does not yet migrate production local chat to a persistent native session. Existing private chat transaction now also supports account history omission and revocation; preserve binding, pending status, reservations, independent locks and private reports. R5: optional TUI catalog capacity advice filters known input/context/output bounds and lists advertised variants; no model switch, cost/quality inference, entitlement claim or variant activation. R6: existing Diagnostics reports platform prerequisites and the explicit upstream-only Pair Device boundary; do not start a listener or claim remote supervisor support. The TUI's independent model diagnosis reads the existing fixed nine-question interview from the trusted installation, with explicit approval for exactly one existing informational local or account text route; no file/tool disclosure, no automatic fallback. R7: reuse existing menus, native SDK, storage, diagnostic document and test harness; add targeted portable and pinned-native fixtures; no duplicate session runtime, transport, pairing, scheduler or registry. No inference or local test execution by editor. Require exact-SHA CI and independent validation. Rollback by reverting the commit.

Next: test local model interview and conversational continuity from /cli-open before selected-file tools; then compare via the same ChatGPT interview, separately consented; reviewed development only after the existing qualification gates pass. Manual native compaction, production persistent native session migration, active variant routing, supervised Pair Device, macOS/Windows/WSL isolation qualification and real matched resource measurements remain unqualified. Do not represent this candidate as complete R3–R7 or V1.

## Guarded composer UX — quick local slash candidate

Validated base 091d797: hosted run 46714407509 independently confirmed all three profiles and the exact portable/OpenCode checkout, with native inert inbox persistence/cancellation and compaction precompute prevention PASS. Operator reported TUI 39/39. Real local TUI launch and model catalog endpoint observed, inference semantics pending.

Classification EXTENSIBLE/PARCIAL: pinned packages/plugin/src/tui/context.ts exposes keymap argument slash commands, UI slots and model read/variant selection, but no public prompt-submit interception or model selection setter. Native packages/tui/src/component/prompt/index.tsx submitInner dispatches argument slash commands before native model selection and submission. Reuse that supported boundary in implementacion/tui/panel.mjs rather than route native composer directly to llama.cpp or patch the pinned binary. New /cli-open-ask <message> uses the existing local_chat transaction and one session-scoped consent for submitted informational turns with bounded approved history. Bind exact launcher-captured profile port/model on every quick turn; existing state and budgets remain authoritative. The first turn answers or produces inert selected-files guidance via existing strict parse_guidance; no extra planner call. Valid text answers retain the original question only, requests and malformed guidance are not retained. A file request requires user-chosen paths and separate approval for one more reserved read-only turn; no search, writes, arbitrary tool activation, retries, model-supplied argv, or remote fallback. Existing /cli-open-chat manual path remains. Model label in launch/notification and result title refers only to supervised profile. New tests cover guidance, admission, fixed scope, lifetime budget and no dispatch on denial. No new engine, TUI, history store, transport, upstream edit or inference in editor. Exact-SHA CI and real interactive checks required; full native Enter interception, inline transcript and bottom model selector remain pending a separately reviewed pinned extension. Rollback by reverting this commit. Do not claim full composer or V1 qualification.

## Native direct local chat page (interactive candidate)

Base 1019a8b: operator reported TUI 43/43 and hosted run 46724859555 all three profiles successful; job conclusions independently checked. Actual Qwen quick question produced tool-free answer and declined README access (one request per observed turn). A tool-free first pass is not evidence of tool usability. The direct local page uses pinned native TUI plugin API (packages/plugin/src/tui/context.ts UI.router.register/navigate, packages/tui/src/plugin/api.tsx, packages/tui/src/plugin/runtime-plugin-support.bun.ts) and the native OpenTUI textarea/scrollbox components, not a separate TUI application or agent. The pinned public plugin API does not expose native Prompt.submitInner interception or an arbitrary model selection setter; no upstream binary change, pin change or claim that the original composer is now supervised. With --local-profile, plugin opens the native conversation page automatically; ordinary text submission calls existing local-chat directly, inline transcript and actual configured alias, no slash or result dialog. First submitted message prompts for explicit scope, default recommended read/search selected files; read-only, Responses optional selected skill/batch and text also offered. Every subsequent explicit submission reauthorizes the exact approved fixed scope for a bounded task, no extra planner inference. Scope changes and new conversation require explicit consent; revocation clears conversation grant. File-derived responses are displayed but not carried into model history under the existing policy; private reports remain. The view is ephemeral, not a new durable session or memory engine. Native subagent workflows remain available separately through the existing operator menu; general shell/write, arbitrary external MCP, self-modification, remote fallback and account chat in this page are not enabled. Controller tests use synthetic reports, not real inference. Rendering/keyboard/focus, actual local read calls and exact new-SHA CI pending; no execution claimed in editor. Original composer/selector integration and production native session persistence remain separate gates. Rollback by reverting this candidate.

## Original native TUI default — integration boundary

Operator evidence at 3578a22: 47/47 panel tests and reported CI run 46728651231 successful; actual custom page rendered, but the first selected-file turn did not complete. Supplied ledger indicates two completed operations (656 and 575 output tokens) and a third reserved operation at the 240-second deadline, with a foreground compaction in between. The profile alias matched /v1/models; the prefixed conversation identity is not the upstream alias. The exact failure classification remains based on operator-provided logs. The operator prefers an account-backed comparison and explicitly requests the original OpenCode UI. Original interface is now the default for both profile types; --preview-chat-page retains the experimental local page only for explicit diagnostic use. Existing supervisor routes, credentials isolation, deny rules, bounds and private reports remain unchanged. No new inference, deadline increase or compaction policy change.

Native integration remains EXTENSIBLE/PARCIAL, not qualified: pinned packages/tui/src/component/prompt/index.tsx submitInner and packages/tui/src/context/local.tsx already own original composer/model selection; packages/tui/src/routes/session/index.tsx renders data.session.message.list. The public TUI plugin context has no normal-submit interception or native assistant append API. packages/plugin/src/effect/session.ts exposes prompt/context/model.request/http.request/http.response/retry hooks, not a replacement assistant session runner; packages/sdk/src/effect/opencode.ts uses EmbeddedHost.create and the host's in-process fetch. Next architectural candidate must connect the original TUI to a supervisor-owned native session host, with one session runtime and admission before any provider dispatch. Preserve exact provider binding, approved file snapshots, sandboxed tool admission, durable reservation including auxiliary requests, cancellation and native event/history rendering. Map existing safe local and account routes separately; OAuth text qualification is not OAuth tool qualification. Verify original Enter, selector, history and permissions with no-provider fixtures before real requests. Never simply point the native composer at raw llama.cpp or import account credentials into the UI host. Do not count a cosmetic change as integration. The current commit only restores original UI default and preserves the existing control center; plain native composer remains unqualified. New launch and native plugin resolver regressions are included; exact-SHA CI pending. No local build/test or upstream edit claimed. Rollback by reverting this commit.
