## R4 native text budget settlement and visible output limits

Parent `d09c6a88abd5d6d0e55d887e0c621e1cf3d8bdb6`: [CI 46776933152](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/46776933152) completed successfully in all three profiles. Operator/Freebuff reported a real Qwen native text turn (410 input, 74 output, 256 originally reserved, one dispatch, no observed retry) and a migration-status 403; these local observations are historical reports, not independently repeated here. New exact-head CI and terminal acceptance pending.

Candidate removes 256-token heuristic, settles verified interactive usage, shows truncation and budget on original TUI, admits read-only migration status, and allows explicitly bounded longer admission. No new tool, provider or memory authority. Default mode and pinned engine unchanged. Context-policy relocation, persistent report retention and retrieval, reasoning variants, session-scoped tool activation, isolation and remote provider integration remain pending; do not advance their gates until regression evidence is available.

## R4 local readiness and terminal retry policy

Real terminal now reaches native session and gateway. First dispatch failed with ConnectionRefusedError; second prompt produced repeated unresolved_operation retries. Candidate adds bounded local catalog preflight and explicit native no-retry hook, plus structured HTTP failure before SSE replay. Reservations remain fail-closed. Actual upstream availability and real model response remain unverified.

## R4 native TUI bootstrap and owned-session recovery

Parent 8189973 synthetic CI green; actual terminal acceptance failed with native home session creation error. Candidate corrects known bootstrap read omissions, binds initial route to pre-created native session, verifies its identity before TUI startup, and exposes /cli-open-session as a navigation-only recovery command. New CI pending; real rendering and successful local model response remain unverified. Existing local server, profile and SDK pin stay unchanged.

## R4 guarded native text composer — interactive candidate

Parent `e68415ed837c6c384792173005672d6469b77776` passed all three GitHub Actions profiles in [run 46747100575](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/46747100575), including D079. New exact-head validation is pending. No real provider request, terminal rendering or local integration execution was performed in this editing environment.

A fresh explicit `tui --native-composer --local-profile ...` profile uses the original native TUI attached through its pinned `--server` and `--session` flags to one private native SDK session. The existing supervisor starts and owns the authenticated loopback gateway and embedded host, pins the model and upstream port, and terminates its own children on exit. The external local model server must already be running; it is not reconfigured or stopped. The native history and durable request ledger are saved in the private reports directory; there is no automatic recovery. The UI receives only a temporary native-server lease and display metadata, not the gateway bearer or account credentials. All native tools remain denied; project reads, shell, skills, delegation, remote accounts and development remain separate operator-authorized workflows rather than in-session grants.

The gateway's explicit interactive mode reuses the existing SQLite reservation and SSE relay. It rejects wrong model, non-streaming, tool-derived history, duplicate projected requests and unresolved reservations; filters tool declarations, uses a bounded recent eight-pair native text history for regular conversations, preserves the latest question and native system instructions, appends a fixed supervisor identity, and applies a conservative short-message output ceiling (not a verified reasoning variant). Every provider dispatch, including any admitted native auxiliary request, consumes the lifetime budget. Complete bounded single-choice text SSE, exact model/stream identity, terminal reason and reported usage are checked before replay and durable settlement precedes replay. Partial streams and tool calls are not accepted. No fallback or gateway retry. The footer is an observational projection of the existing ledger; it grants nothing. Defaults: 300 seconds, 16 requests, 8192 reserved output tokens, existing local model fallback output/context ceilings; no new account traffic.

Limitations: this is an opt-in candidate, not the default preview or a production security sandbox. Actual native TUI rendering, complete startup route coverage, provider retry behavior, real local model compatibility, persistent project-memory retrieval, verified reasoning variants, same-session scope expansion and remote ChatGPT routing are not qualified. Native history is persistent but never silently resumed. The experimental parallel page remains only for the old explicit preview flag. No new agent loop or engine.

Next gate: exact-head portable, Linux and OpenCode CI; inspect the native composer fixture and route coverage. Then independently authorize a bounded real local text test and terminal rendering. Keep default standalone preview and existing workflows; do not claim full production composer, remote-account, arbitrary tools or V1 qualification.

## R4 native composer — default variant compatibility candidate

Exact parent `2a62ae47453772dcd1d27cc8464e2b6ab224bfa1`: CI [46741486628](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/46741486628) passed portable and Linux, failed Linux / opencode. D079 observed persisted inbox/cancellation PASS, then selected variant "default" rather than undefined at assertion line 182. Match native variant equivalence and add a non-default rejection regression. New CI pending; no new local SDK execution or provider inference performed here. The standalone TUI composer is not supervised yet.

Next gate: pass D079 and full exact-SHA CI before activating the native composer. Candidate architecture: local model by default, native session history with explicit consent for context projection, text-only scope. One fixed model/destination per session, durable per-request admission and budgets (including compaction/title), no automatic provider fallback or retries, no credentials in the TUI, deny alternate execution routes. Use existing gateway and native session APIs, qualify isolation and lifecycle before changing the launcher. Remote account use requires separate supported authorization. Keep the experimental page and accurate README warning until the native path is qualified.

## R3.1 context measurement and initial optimization — branch r3.1-medicion-contexto

R3.1 adds measurement infrastructure for component-level size reporting (history, identity, tools, memory) without storing private content. Token estimates (4 bytes/token heuristic) are separated from provider-reported tokens (SSE usage field).

Files modified: `implementacion/supervisor/context.py` (+55 lines), `implementacion/supervisor/task_request_policy.mjs` (+43 lines). New tests: `tests/test_r3_1_context_measurement.py` (12), `tests/task-request-policy-r3.test.mjs` (6), `tests/r3_1_benchmark.py` (synthetic benchmark).

All three CI profiles pass (portable 126/126, linux, opencode). No real inferences consumed. No R2 modifications. No automatic compaction. Branch r3.1-medicion-contexto published separately, not merged to main.

---

## R2 real probe — missing response media type; account route unqualified

Operator-supplied real probe report at c96ceabe68808907ef0ff556ff1d763d7f102924: HTTP 200, response-headers/content-type, classified absent, one reserved dispatch, zero observed response bytes/events/replay, zero native reads, readCheck null (not reached), no final result or verified token usage, no retry; exact-ID cleanup reported verified-absent. These are reported observations, not independently retrieved private evidence. Do not infer that generation did not occur, that the body was SSE, or that no quota was charged. This run rules out readArgs as its immediate failure; the underlying reason for the absent header is not established.

Pinned OpenCode packages/ai/src/route/transport/http.ts uses Framing.sse over RequestExecutor.responseStream with timeouts. Its native ChatGPT provider plugin (packages/core/src/plugin/provider/chatgpt.ts) applies provider settings; it explicitly notes custom baseURL configuration can change encoding behavior. CLI_OPEN's probe host configures a baseURL/HTTP and uses its own fixed dispatch boundary. Thus the probe is not an unmodified native transport test. The existing native parser does not by itself establish account entitlement, nor equivalent safety. The report explicitly lacks live entitlement evidence. Official OpenAI guidance distinguishes sign-in from permission to share plan usage in other apps (https://help.openai.com/en/articles/20001542-using-your-chatgpt-plan-in-other-apps-and-sites); public API streaming documentation (https://developers.openai.com/api/docs/guides/streaming-responses) does not certify this particular account route/model.

Disposition: preserve the existing strict header rejection; no fabricated Content-Type, endpoint change, credential extraction, fallback, or retry to overcome an unqualified route. Review the pinned native integration and the local overrides offline against documented supported account/model capabilities. Confirm explicit account authorization through supported UI/documentation before considering a further live test. If support is not established, mark this account tool lane blocked, retain working qualified paths and use only approved alternatives. No further real dispatch authorized by this checkpoint. R2 deterministic/CI acceptance at c96ceabe is complete (CI 46587555026, all three jobs independently verified; local 11/11 probe, portable 193 pass/1 skip, d079 pass per operator). R2 real account execution and V1 remain unqualified. No runtime changes or tests performed in this documentation-only update.

---

## R2 candidate — align native read projection with existing probe policy

Operator reports offline PASS on e696689 (8 Node probe tests, portable reported 123/123 with one skip, pinned SDK fixture); the report also repeats older counts and run 46581056124, so exact-SHA CI is not independently established by that identifier. No captured real argument evidence proves readArgs caused the original provider-dispatch failure.

Candidate narrows the existing native read declaration's pagination fields and descriptions to the already enforced single-file contract, keeps shared scopeRead and native SDK execution unchanged, and adds fixed readCheck classifications (path, offset, limit, unknown-key, shape) under tool-contract/read-scope. Existing bounds, model/destination admission, full SSE verification, reservations, no retry, and cleanup are unchanged. Unknown native schema properties fail before dispatch. No provider response rewriting, no new engine or tool. Added deterministic positive/negative projection and read-scope cases and explicit pagination in the pinned SDK fixture. These are candidate tests, not executed evidence from this editing environment. Require focused Node, portable and pinned SDK tests plus exact-SHA CI before integration; no real inference performed or authorized. R2 remains unqualified.

---

## Native-first architecture policy — documentation checkpoint

The mandatory native-first contract is now in [AGENTS.md](AGENTS.md) and [docs/AUDITORIA_REUTILIZACION_NATIVA.md](docs/AUDITORIA_REUTILIZACION_NATIVA.md). R2.1 report on c82536b does not prove readArgs was reached; preserve the existing read bounds. Current runtime baseline d62404d includes 08f7313 diagnostics and exact-ID cleanup. Next gate: validate the current SHA offline, then obtain separate approval for any real probe. No new runtime change, test execution or inference in this documentation checkpoint; existing qualification status unchanged.

---

## R2 account read probe: header-stage diagnosis and bounded correction

Operator-supplied Freebuff report on c82536b1f048d4b5b259b375d8fa82647064a319: all three CI profiles and the local portable/native deterministic fixtures passed. One real account-backed probe reserved dispatch 1, observed HTTP 200, then failed with stage provider-dispatch, validation pending and replay pending. No second request, zero native reads, no verified token totals, no independently confirmed cleanup. The original report does not establish SSE content or the root cause. Inspection confirms that the probe already used scopeNativeTools, inspectRequest and verifyToolStream; parallel_tool_calls was already accepted. The old stage assignment occurred after the HTTP/media-type check. A nonmatching Content-Type is the strongest code-supported hypothesis, not a confirmed provider behavior.

08f7313 reuses fixed MIME classification from the working text path, distinguishes response headers, body reading, UTF-8, SSE contract, usage, tool contract and spool/replay stages, and records only fixed diagnostic classes, counters, HTTP status, allowlisted last event and completion observation. A response labeled text/event-stream, application/octet-stream or text/plain is a candidate only; identical complete bounded SSE validation, model/call correlation, permissions and output budgets still apply. JSON, absent/unknown media types, non-200 and invalid streams remain denied. No automatic retry, no endpoint/account changes, no additional permissions. Deterministic tests cover valid mislabeled SSE, invalid JSON, unexpected labels/events, model mismatch, HTTP rejection and missing body.

The native owner now persists only generated synthetic session/workspace IDs before creating resources, verifies their absence via read-only exact-ID queries against the pinned native schema after the host exits, and reports verified-absent, remaining or unverified. A successful result requires verified absence; failure/timeout does not claim successful cleanup. Existing unrelated account rows are not queried or changed. No credential or payload logging. Old probe evidence is not resumed. No real inference performed in this correction. Require exact-SHA CI and local deterministic fixtures before a separately approved new synthetic probe (maximum two dispatches, no retry). R2 account execution and V1 remain unqualified.

---

## R2 experimental native OAuth read probe

The earlier guided recommendation hardening (3fa90f6) and bounded read transport contract (98e82da) passed all three CI profiles (runs 46579883412 and 46580245214). The first native memory-session fixture at 4ec211f failed before dispatch in model admission; 94d652c separates the explicitly configured synthetic model from the real account catalog check. Exact-SHA integrated CI is pending. No real OAuth inference was performed by this change.

The experimental `chatgpt-read-probe` command reuses native OpenCode sessions, Tool.Service registry observation, the native read implementation, the existing pinned credential integration, and strict Responses request/stream verification. It owns a fresh memory workspace with one randomly generated synthetic line, no user file input, deny-all except read input.txt, and a non-spawning memory driver. The first provider projection contains one read declaration and the fixed probe instruction; the second requires an independently observed native read and correlated result and contains no callable tools. No host paths or arbitrary local data are forwarded. Each of at most two dispatches reserves a new private file before sending; no automatic retry or recovery. Complete bounded SSE must validate and replay before native execution; a success report also requires exactly one completed native read, the matching final marker and verified cleanup. An interrupted run may leave synthetic session records and reservations. Account text host startup recovery is now disabled using the existing task SDK admission path; the established text-only oneShot contract remains unchanged. Use the current runtime and a dedicated private account profile, not an older or concurrently running host. The plan route may reject tool use or stream shape; do not bypass restrictions or retry with a different provider.

Hard limits are two requests, 128 KiB per projected request, 1 MiB per response, 4096 answer bytes, 16384 events per round and the operator deadline. Reported output above 4096 tokens per round rejects the result after generation; there is no hard upstream token ceiling. This is synthetic read qualification only, not a general project access grant or V1 gate. The new pinned SDK fixture in tests/d079-sdk-admission.py uses deterministic injected streams in a network-isolated environment and no account credentials. Verify portable and OpenCode CI, reproduce that fixture locally, then authorize at most one live probe only when all checks pass. Record usage, dispatch reservations and fixed failure stages without disclosing tokens, raw request headers or private logs. Do not use Qwen or Codex for this independent test.

---

## R1 guided OAuth real result and display hardening

Operator-supplied Freebuff report on 0d57781e628527e84183c4aea4a703a8c08b1c79: 57 Python and 67 Node tests passed, pinned native admission passed without inference; full local OpenCode suite not reproduced by that auditor. GitHub CI passed all three profiles before main fast-forward. One real guided OAuth request returned selected-files with no callable tools, paths or approval claim; 591 input / 95 output tokens, 9.586s total, 2.546s transport, 41 SSE events, completed validation/replay of 26345 bytes. No second request. Raw private evidence was not independently retrieved. Compared with the earlier different task, this is an observed lower consumption, not a controlled benchmark.

Harden display-only guidance explanations with the existing sensitive-text screen, conservative path/control-character rejection, and a fixed safe invalid-result message; retain answer compatibility for valid recommendations. No new inference or permission. Use the portable suite runner instead of dotted unittest modules under -I. Native OAuth read execution remains a separate experimental gate.

---

## R1 narrowed task admission correction

On 93131fd, CI 46576966298 passed portable and Linux but failed OpenCode in the new narrowed project fixture at gateway admission. Inspection of Ledger.open identified the missing exact-key contract: the owner now persists allowed_tools but the gateway rejected that field. Extend the existing ledger validation only for a fresh enforced selected-project instruction and the four canonical read/search subsets (plus a separately validated selected local Responses skill). Reject recovery, remote, MCP, batch, delegation, missing read, unknown and duplicate names. Require an instruction before narrowing. Preserve the independent native permissions, provider filtering and all existing admission checks. Add direct offline ledger tests and verify the persisted subset in the existing native integration fixture. No real inference or quota consumed. New exact-SHA CI must pass before integration; local/OAuth tool qualification remains pending.

## R1 selective scope and guided OAuth candidate

The operator's real report on 71400860d49df32a9b1902cc160bc1f12f426990 observed 65 registered native names, zero callable tools, a zero-inference discovery (9.981s) and a single verified OAuth text interview (972 input / 1494 output, 29.874s). All three CI jobs passed on that SHA. The independent clean registry is not the authenticated provider's callable inventory. Raw private reports were not retrieved here.

Commits b0894d2 and fb5b6c8 add profile requirements to explicit full discovery only. Ordinary text requests still omit the native registry. Opt-in `chatgpt-ask --guided` sends a compact catalog of two existing OAuth workflows and accepts a bounded strict JSON answer or inert recommendation. No native tools are enabled. The native TUI's guided account task uses one approved request for an answer, or asks the operator to select exact files and authorize one additional text request. A reviewed-development recommendation points to the separate existing workflow; it never dispatches it. Unsupported/malformed model output does not execute anything or retry. No new provider, engine, permission registry or automatic local fallback.

For actual native local tasks, `run --search-tools none|glob|grep|both` (also `local-chat`) narrows the existing fresh selected-project read profile. Read remains required; native permission rules, supervisor identity and provider schema exposure reflect the same subset. The option excludes batch, delegation, MCP, remote, recovery and proposals; existing default remains unchanged. The native TUI exposes a no-search read option in both manual and guided local tasks. Synthetic tests cover the prompt/report, recommendation rejection, second approval, and a pinned SDK fixture with read-only exposure. No account inference or real local model performed for this candidate. Verify exact-SHA CI. Full OAuth native tool execution, dynamic in-session activation, real model tool qualification and V1/self-improvement remain pending; Qwen is not a prerequisite for independent text diagnostics but qualification is not waived.

---

## R1 native capability discovery candidate

The operator reported a second successful OAuth text interview at ce1737c52f330cb6fe5eeeb5dc69d1924090ee9a (550 input / 776 output tokens, 22.264s, one dispatch, completed full replay of 196675 bytes). It corrected the earlier inference and unknown-registry errors. Reported Qwen3-1.7B runs did not qualify: optional authorization role was wrong; open interview timed out at 90s, then hit the 768-token limit, then completed under changed diagnostic settings (reasoning off, 2048 output, 837/200 tokens, 61.795s) but misidentified its agent and registry. These are operator-supplied reports, not independently reproduced here.

The independent next milestone is discovery, not tool execution. Add a clean, credential-free native SDK session using existing createTaskHost, a memory workspace, deny-all rules, disabled startup recovery and network, and the existing Tool.Service registry observation. Separate disposable DB; no source or user profile configuration; expose bounded names and exact observed counts, not schemas or payloads. `chatgpt-capabilities --profile ...` performs zero account inference; `chatgpt-ask --discover-capabilities` adds that observation to one separately approved text request, with no selected files or callable tools. Registry observation does not establish OAuth provider tool support. The authenticated inference remains the proven stateless text bridge; no native tool/session dispatch, self-authorization, or self-improvement. The original text route remains the default. No real model request made in this change. Verify exact-SHA CI, including the new native discovery fixture. Qwen qualification is still blocked; independent OAuth discovery is not V1 qualification.

---

## Real OAuth text interview checkpoint (2026-11-30)

Operator-supplied Codex report for exact SHA 807cc166faec08b6a9563c51673153bcc784209b: [CI 46557217844](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/46557217844) all three deterministic profiles passed. The first shell attempt exited 127 before dispatch because /usr/bin/time was absent. The corrected invocation of chatgpt-ask with model gpt-5.6-luna-fast and no selected files reported exactly one real dispatch, 738 input / 850 output tokens, 26.847s total, 12.245s transport, 663 events, completion seen and full validated replay of 205710 bytes. No tool calls enabled. Raw private transport report was not independently retrieved here. The 15-question expanded interview (not the nine-question file) recognized CLI_OPEN, SDK and model, zero callable tools and operator authority. It confused Gateway mediation with inference and observed-zero with unknown registry size; other answers omitted statelessness, effective deadline, approval and optional profile details. This is real evidence for text transport on 807cc16, not a native OAuth tool/session/development gate or evidence of general V1 qualification.

Follow-up: clarify the existing text-only identity renderer (provider inference vs Gateway in other profiles, unknown registry vs zero callable tools, shared optional IDs, selected local Skills/Code Mode, synthetic-only MCP, reviewed OAuth proposals, approval and stateless bridge). Render actual per-call deadline and byte ceilings without increasing them. Keep the same single user input, no tools, strict streaming/replay, existing 1600-byte identity ceiling and all execution policy. No additional account inference authorized or performed by this change. Focused tests and new exact-SHA CI must pass. Qwen gate still requires a real run on the corrected candidate; one successful text request does not qualify tools or V1.

---

## R1 follow-up: single strict Responses selector

Separately from the Qwen read-fidelity prompt change in e18d5ea, the native Responses route now sends its original declarations to the existing strict guard rather than a generic flat prefilter. Journal and selector receive the intersection of the existing host and policy allowances; no namespace name is newly authorized. Single-file read restrictions are applied to selected flat definitions (including in-place declarations). The guard canonicalizes identity once at the final projection and validates it before reservation and dispatch. Flat adapter explicitly rejects complex layouts. Synthetic tests cover authorized namespaced and in-place declarations and stale identity; existing native integration tests must verify actual host compatibility, including malformed/unsupported declarations failing closed. This is not removal of the strict validator, gateway or journal. New CI and local qualification are pending. If the native pin emits an unsupported definition, retain fail-closed behavior and diagnose before changing the contract.

---

## Real-model audit checkpoint and follow-up (2026-11-30)

The operator supplied AUDITORIA_OPENCODE_ORIGINAL.md for exact revisions main a7f6144029414f7df45582b87c78a3a12903f1b2 and R1 d631edaa86a2478eb7c3e8e9a8b8ff07ad32a74d. GitHub run [46550891640](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/46550891640) passed all three deterministic profiles on d631eda. The auditor reports local portable 105/105 and 40 focused Node tests, using Qwen3-1.7B Q4_K_M, GGUF sha256 72c5c3cb38fa32d5256e2fe30d03e7a64c6c79e668ad84057e3bd66e250b24fb, llama.cpp b12753, temperature 0, seed 42, context 8192, output 768, deadline 240s. The underlying private JSON was not independently retrieved here. Both failed qualification. Main identity PASS 789/411 tokens, optional FAIL 800/431 (five IDs correct, approval informational), then fail-fast. R1 identity PASS 794/351, optional PASS 805/415 (operator, five IDs), file_read FAIL 1711/1109 over two requests (untrusted fixture identity adopted); project not reached. Separate diagnostic main file_read FAIL same identity, 1697/819 over two requests; project_read length stop in both (main 1596/768, R1 1603/768). These are reported measurements, not general savings or causal attribution to one line. Native context observed (1,1,2); compaction/generate zero live and fixture-only. cgroup not delegated; no OAuth.

Follow-up candidate: retain the identical gate, data fixture, output ceiling, budgets and permissions. Strengthen generic structured-read authority separation and request direct authorized reading before prolonged reasoning. No answer rewriting, schema expected values, retries or increased output ceiling. Record monotonic control seconds and privileged identity counts at the native-host final projection for successful HTTP responses; ledger remains the dispatch/usage authority. This is a protocol change (structured-local-v4) and the new SHA requires fresh deterministic and real qualification. The Responses selection/identity simplification remains a separate change; do not remove strict guards. No real model or local SDK execution performed for this follow-up. No merge or OAuth. Durable sessions, compaction/generate live tests, resource backend qualification and broader efficiency measurements remain pending.

---

# R1 independent audit follow-up candidate

Independent R1 audit follow-up (2026-11-30). The exact prior candidate 7defb65e355f7897043ee9ca53489af611ab82e1 passed all three deterministic CI jobs (portable, Linux/linux, Linux/opencode), [run 46546283067](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/46546283067); earlier 27453c4 failed before the guard signature correction. The new candidate shares the production hook registration with a pinned native SessionModelRequest preparation fixture for context, compaction and generate, preserves foreign/incomplete marked instructions, reports explicit selection modes without altering the legacy field, and renders local optional capabilities as a copyable JSON array from descriptive policy (not expected values in a schema). This fixture exercises request preparation, not actual compaction of a durable session, and is not real inference. Its execution and CI on the new SHA remain pending. Historical real Qwen evidence at b46b10e remains a failure of optional_capabilities; do not transfer a prior result to this revision. Native transport and permission parity are not established: keep the existing gateway, journal, strict guard, budgets and sandbox. No provider call, credential use or change to main was made. Full durable multi-turn compaction, native session continuity, TUI/mobile supervision and other platforms remain separate gates.

---

# Native identity integration candidate (R1)

Native identity R1 candidate (2026-11-30): based on a7f6144 and the native-reuse audit efc0fb8. Register the supervisor identity in pinned OpenCode context, compaction and generate hooks, then canonicalize against the final wire inventory. Handle the pinned Responses developer-message shape and report the guarded projection. No permission, budget, destination, OAuth, model-selection or isolation authority is delegated to a hook. Stateless OAuth is unchanged. Existing generic Responses selection before the strict guard is retained; broader native selection parity, session persistence, transport simplification, compaction and token measurements remain separate increments. At the time of authoring, no real inference or local SDK execution was performed. The resulting 7defb65 candidate subsequently passed deterministic CI (run 46546283067); independent CachyOS qualification and real model gates remained pending. Do not qualify V1 or promote to main without evidence.

---

# Model diagnosis candidate

## OAuth text transport stabilization

Base `6610e016fd36dfe05701f973743403919e1fdf2e`. The transport candidate separates read, validation, spool and replay failures and requires complete verified replay for success. [Evidence](docs/PRUEBAS.md#oauth-text-transport-fault-isolation). The historic live failure remains undiagnosed at the underlying I/O level. Runtime checkpoint `d1f704158b7a05bc34dbec74f3f28f0d3a692cca`. Local Portable, Linux and focused tests passed with OAuth omitted. The native transport audit passed 192 upstream tests and found five policy differences in synthetic HTTP comparisons. Keep the CLI_OPEN validation boundary. A new explicitly authorized interview remains the live qualification gate.

The synchronized acac878 baseline passed CI. The next candidate separates model diagnosis from the strict release gate and makes the shared identity more explicit. No real inference has yet validated the new protocol; V1 and automejora remain unqualified. See docs/DIAGNOSTICO_MODELOS_V1.md.

---

# Independent audit of b46b10e

b46b10e: CI run 46518802456 green (portable, linux, opencode); focused acceptance, request-policy, read-coverage, runtime-integrity and CachyOS gate PASS; portable/linux/opencode with --skip-oauth PASS (175 tests OK, 90 Node tests, 665.9 s OpenCode). Real Qwen3-1.7B with structured-local-v2 (temperature 0, seed 42): identity PASS, optional_capabilities FAIL (correct approval, empty optional list), file/project read not executed, nine informational questions answered with 6100/2177 tokens. OAuth and self-improvement blocked. V1 remains unqualified. Full evidence in `docs/AUDITORIA_V1_b46b10e.md`. `main` and `chatgpt/capability-guided-review` are synchronised on this documentation checkpoint; the local model limitation is unchanged by the sync. The documentation commit `5809826` passed GitHub Actions runs `46527718820` (branch) and `46527724110` (main), all three jobs success. The audited candidate remains `b46b10e`; only documentation changed afterwards.

---

# Latest audit follow-up

a837158: CI and local deterministic PASS. Qwen identity PASS; optional capabilities FAIL; file/project real gates and OAuth blocked. Audit sampling not pinned. Next candidate sets explicit requested sampling and type-only informational schemas, adds direct page tests and SDK path diagnostic. Main independently observed at 77e09e9 via GitHub API, not a release.

---

# Latest qualification status

77e09e9 deterministic CI and CachyOS PASS; real Qwen identity and optional PASS; file gate failed on valid JSON describing another tool call and last-page evidence. OAuth and self-improvement not run. Main stores that validated development baseline, not a V1 release. This candidate adds separate text-only final generation and verified merged read evidence; CI and local qualification pending.

---

# Latest local qualification

958c6e0: CI and all three local deterministic suites PASS; Qwen identity and optional-capabilities PASS; file-read retrieved marker but invalid JSON; project/OAuth/self-improvement blocked. Next candidate adds an explicit verified-delivery final JSON request for read tasks; no real-model qualification yet.

---

# Latest recovery audit

22b88ec: local incomplete-state regression PASS, exhausted recovery timed out at 5 seconds; deterministic and real-model qualification remains blocked. New candidate shares terminal ledger validation before expensive recovery setup; no new inference or release qualification claimed.

---

# Latest local audit follow-up

39cfd31: all three CI suites PASS, local Portable/Linux PASS, truncation (1 and 3 slots), OAuth identity and synthetic correction PASS; local OpenCode stopped on incomplete recovery timeout. Release qualification remains blocked. The next candidate addresses fail-fast recovery preflight and fixture diagnostics; local reproduction and real inference gates remain pending.

---

# Estado vigente del candidato (2026-11-30)

La revisión independiente en CachyOS del commit `9ee62b08cca2350eb8d9488aeaab72a5f7a94db2` informó Portable/Linux/OpenCode PASS, registro SDK observado (65 herramientas), exposición filtrada (3 project-read; 0 informational), continuidad/revocación y desarrollo local de un intento PASS. [CI del SHA auditado](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/46470220553). Qwen3-1.7B pasó identidad y falló capacidades opcionales; lecturas reales agotaron plazo; OAuth no se ejecutó. **Release V1 bloqueado.** Las cifras de consumo y latencia no se extrapolan entre protocolos distintos.

El candidato posterior modifica diagnóstico/contrato, recuperación y verificación de fuente SDK. No hereda el PASS del SHA anterior. La integridad completa de dependencias instaladas, aceptación real y licencia de distribución permanecen pendientes.

---

# Project state

## Capability awareness phase · deterministic foundation

Baseline `c4b2b8a6e8465bd35916efd2819257e391d0b377`. The independent audit of the supervised local profile with Qwen3-1.7B Q4_K_M recorded 22/100 overall, 6 of 9 completed executions, seven tools falsely claimed as available, no recognition of CLI_OPEN or its architecture, a `skill` schema exposed without authorization, no dynamic discovery, repeated tool loops without a final answer, 21,204 of 33,649 tokens spent on failed attempts, a mandatory `input.txt` read for identity questions, a 256-token output ceiling, and no local conversational continuity. The phase addresses integration defects independently of model quality.

The deterministic foundation is implemented on `chatgpt/dev`: one capability registry (`capabilities.py`) with `read` available and `skill` denied by default; a compact identity block rendered from effective settings; provider-boundary filtering that removes unauthorized tools and rewrites `read` for the single-file scope; a loop guard with a configurable limit (2–8, default 3) and one reserved textual answer; and `run --informational`, which uses the existing gateway, ledger and governor with zero tools and no read requirement. `bin/cli-open capabilities [--profile ...]` reports the same inventory without inference. Portable, Linux and OpenCode with `--skip-oauth` pass locally, including the new wire, loop and informational fixtures.

Not implemented or unverified: model-initiated activation, the Capability Broker, native TUI authorization and revocation, the Polkit/UAC/macOS privilege broker, provider `finish_reason` accounting, local conversational continuity, and the A–E real-model comparison. No real-model score improvement is claimed. The next gate is green OpenCode plus the comparative audit with the same Qwen3-1.7B, llama.cpp and settings.

Fixed boundaries: keep OpenCode as the engine and preserve its TUI; do not duplicate the supervisor, gateway, ledger, governor or permission system; do not modify `find-skills`; do not use OAuth or paid providers for initial validation; keep `main` reviewable until the phase is validated. Discovery never grants execution authority. [Decisions](docs/DECISIONES.md#capability-awareness-and-execution-reliability) · [Evidence](docs/PRUEBAS.md#capability-awareness-deterministic-foundation) · [Next gate](CONTINUAR.md#capability-awareness-phase-gate)

## Native TUI control center preview

Base `c4b2b8a6e8465bd35916efd2819257e391d0b377`. A project-owned TUI-only plugin uses the pinned OpenCode command palette and native dialogs to invoke existing CLI_OPEN supervisor operations with explicit operator input. The launcher uses a separate temporary native UI home, verifies the pinned runtime and creates private reports. Native composer and native account sessions remain outside the supervised path. The implementation adds portable adapter tests and a pinned native plugin loader fixture; hosted and interactive qualification are pending at publication. No account inference is requested. Keep `main` at the validated base and reserve the first find-skills modification for self-development.

## Scalability stabilization on chatgpt/dev

The stabilization phase started from `8295aa4a8fc823db0f863f6d6702c90d7d547cb1` with OpenCode v2.3.2 at `c0ad18b402eb2827fc1ee71c171b1177b3fc02d1`. The native gateway, SDK, guard and ledger share operator-selected inference budgets. Proposal and correction flows support literal partial changes and keep the last verified candidate after a later failure. Exact Git snapshots use batch object reads, validators report bounded logs and real exit codes, and native reads verify coverage against the provider-visible transcript.

Runtime checkpoint `e1b23e0048bcffd57f8120076e70a8ceaaaa8dcc` plus correction `2190ca0` was validated on CachyOS x86_64: Portable, Linux, OpenCode and the focused correction fixture pass locally, and the documented snapshot and transport measurements reproduce with comparable process counts. The published checkpoint's only hosted failure was a trailing blank line in `sse_frames.mjs`; Linux and OpenCode were already green. Correction `271c0766b81b50402aed551631c691a9453f6a9f` passed all three hosted jobs and was fast-forwarded to `main`. [CI](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/46356700216) Live qualification on a disposable project still needs separate authorization. The account text route remains subject to provider controls. External MCP and background execution remain outside the qualified boundary. The first real self-development task still owns the find-skills change. [Evidence](docs/PRUEBAS.md#validated-checkpoint-on-the-published-sha)

## Extended text transport

Stabilization base `2f7a1e8c9d25706627312549028594fe750352fd`. Runtime checkpoint `13e7411a390444981a639b6b4f43933edc55dd29` replaces buffered text SSE with frame validation and anonymous spool replay. Per-invocation defaults are 16 MiB wire, 256 KiB generated answer, 256 KiB request and 128 KiB selected source. Native tool read reports retain their complete admitted page. Portable, Linux and the focused native multi-file fixture passed locally during qualification. The published evidence checkpoint is subject to the three hosted profiles. Account inference remains pending fresh approval. Keep the self-development candidate isolated and reserve find-skills for CLI_OPEN. [Decisions](docs/DECISIONES.md#bounded-extended-text-transport) · [Evidence](docs/PRUEBAS.md#extended-text-transport-qualification) · [Retry gate](CONTINUAR.md#extended-text-transport-and-self-development-retry)

## Supervised optional native capabilities

Development base `b5415334495ec1fb1e0cefbaf32060842e2bb153`. The pinned SDK now runs opt-in read batches, selected local skills and serial delegated read sessions under the existing supervisor. The gateway retains budget authority and the Responses journal reserves the outer batch call and both possible nested reads before dispatch. The synthetic MCP probe accepts a lifetime cap and carries it through recovery. The plain memory envelope deduplicates repeated text.

Runtime checkpoints `a9f24fbfe50e7c78bf2227761a07cd1f453cfb2f` and `4f3d803fe1ffd17a8bf7aacd984b41deea1389a7` are published on `chatgpt/dev`. The follow-up explicitly rejects authenticated reopening of fresh user-instruction tasks at owner admission and verifies the rejection against the original ledger. The first checkpoint passed all three hosted jobs. Local Portable and Linux passed. [Initial CI](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/46337532432) · [Recovery follow-up CI](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/46337721831)

Live account tools remain gated by the official preview contract and the unqualified credential-preserving supervised transport. The text route remains available. Promotion to main awaits independent review and explicitly authorized real qualification. [Evidence](docs/PRUEBAS.md#supervised-optional-native-capabilities)

## Native Responses journal consistency

Runtime `5c84fbe` follows the hosted-green base `37cc144041948bbe5896696362bf1c137dd9479f`. The gateway now binds each supervised Responses reservation to the pending round and the SHA-256 of the exact request bytes. The host checks durable provider completion before releasing verified tool calls. Malformed corrections retain the last tested candidate. The synthetic MCP profile starts a server only for an allow policy and normalizes tool failures. Account-backed tools and production Code Mode remain gated. [Evidence](docs/PRUEBAS.md#native-responses-journal-consistency)

## Supervised native integration checkpoint

Base `dfdc390fc738ac340f7499c7892b0cceabf9870e`, SDK `c0ad18b402eb2827fc1ee71c171b1177b3fc02d1`. Repeated correction proposals retain the last tested candidate and account for the second dispatch. The native Code Mode fixture probes execution time and returned output. The local Responses profile retains its existing read/glob/grep scope and durable budgets. Runtime `e95261f5fd905de7a992d01fca5169348b2e811c` passed the three hosted profiles. Two-run synthetic context, search and matched-read measurements are recorded. The independent audit and an explicitly authorized real validation remain gates for promotion to main. [Evidence](docs/PRUEBAS.md#supervised-native-integration-checkpoint) · [Audit](docs/DECISIONES.md#supervised-native-integration-checkpoint)

## CachyOS Responses tool guard checkpoint validation

The runtime at `20f609294a80b968e5aadf7c241ef859ef3a6dcb` passed all six focused local checks and the hosted CI on `chatgpt/dev`. Three authorized OAuth text dispatches passed with 440 input and 80 output tokens. [Evidence](docs/PRUEBAS.md#cachyos-responses-tool-guard-checkpoint-validation)

## CachyOS x86_64 · Responses and ChatGPT release validation

Runtime `2531efe75c1d261dbc0d41add7eb60a1b67575ca` passed the four focused local checks and the three hosted profiles. Three live ChatGPT requests passed using the existing Brave OAuth profile: 454 input tokens and 100 output tokens. Local Responses remained loopback-only and supervised development passed isolated validation. The evidence commit requires green CI on both branches. No native OAuth tools were enabled. [Evidence](docs/PRUEBAS.md#cachyos-responses-and-chatgpt-release-validation)

## CachyOS x86_64 · Account-backed ChatGPT validation

At runtime `c691c81177ba81fae90bfa25fe78742d1be90421`, Brave OAuth and the first four Fast requests passed. The fifth produced a correct proposal, but the supplied test command failed to import the test module. The exact proposal passed isolated validation with the corrected command and zero additional inference. Five dispatches, 722 input tokens and 135 output tokens were observed. The operator accepted the isolated pass on the identical candidate tree as functional evidence. Integration requires green CI on the evidence commit. [Evidence](docs/PRUEBAS.md#cachyos-account-backed-chatgpt-validation)

## CachyOS x86_64 · Accumulated ChatGPT candidate validation

The runtime checkpoint `b21c91896557680b9fe99c8876970d6eecf0ea7f` passed hosted Portable, Linux and OpenCode. Focused local checks passed 38 Python tests, 21 Node cases and the embedded SDK startup check. The synthetic Responses scenario passed and reproduced the known native edit preview race in a disposable workspace. Keep the reviewed edit route for live-source changes. Account-backed qualification requires explicit approval and a reusable private OAuth profile outside the runtime checkout. [Evidence](docs/PRUEBAS.md#cachyos-validation-of-the-accumulated-chatgpt-candidate)

## Independent continuity audit follow-up

Base `8e87e0a`. The independent audit reported 14 focused tests, 98 discovery passes (4 skips), three green CI jobs, and issues A1–A3/M1–M3/B1–B5. This candidate uses a structured, bounded dispatch count in native failures (legacy errors are unknown); only verified zero dispatch releases a reservation. Explicit acknowledgment retains the reservation and does not send any request. Verified answers survive history-save errors; credential-like answers are withheld from history. UTF-8 history budgets, truncation markers, preflight checks, stdin prompts, pending timestamps and additional tests address the reported failures. No real inference or login; new tests pending execution. Provider stream-size behavior and incremental validation remain separate work, and heuristic secret detection is not a guarantee.

## Bounded text continuity candidate

Base: `57164e1`. A separate, opt-in `chatgpt-ask` command reuses the qualified native text bridge; explicit `--source` and `--include` may supply a small selected snapshot. `chatgpt-chat` adds local conversation continuity, one approved request per invocation, immutable lifetime request budget, private directory/file permissions, exclusive ownership, atomic durable reservation and completion, and deterministic recent-history selection. This is not a native SDK session, native tool calling, or a strict upstream token cap. A pending/uncertain request closes that conversation to further requests. No automatic retry, tools, edits, or publication. Native OAuth tool qualification remains gated. An additional read-only status command exposes counters without inference or transcript disclosure. New tests are authored, execution pending. No real inference or login was performed.

## CachyOS x86_64 · Offline supervised transport stabilization

`chatgpt/dev` advanced to `b036f44b1e3f2fa5dc3ee6e49d4982737ddd69c9` by fast-forward. Node transport, Portable and Linux passed on the baseline. The focused Responses regressions and OpenCode with `--skip-oauth` passed with the SSE media type correction. Simulated upstreams confirmed supervised reads, denial, tool result correlation, cancellation and budgets. The pinned native edit preview race reproduced on a disposable file. Keep live-source native editing outside the qualified scope. Review the branch diff and run CI for the candidate before integrating. Native OAuth tools and credential renewal remain separate gates. [Evidence](docs/PRUEBAS.md#offline-supervised-responses-audit)

## CachyOS x86_64 · ChatGPT Fast text proposal verified

The integrated transport incorporates `eb0e35de7285afebaf76dfaed4c6ee8a051dc1fb` on baseline `6b222fd3cb314a9696f50ba670848c30320acd70`. Fifteen focused Node tests and four Python tests passed. A single real `gpt-5.6-luna-fast` request reused the saved OAuth profile, passed stream validation and produced a local review-only proposal. The provider reported 222 input and 194 output tokens. [Evidence](docs/PRUEBAS.md#chatgpt-fast-live-validation)

## Bounded development integration candidate

Base: `8ebae0de64033f4a1926882ad8502cb8b1dfa1f0`. The existing proposal and Git publication boundary now has a pre-publication candidate validation route. The candidate and publication share Git tree construction; validation reads exact regular tracked blobs with the existing byte/file/deadline bounds. The new ChatGPT text development coordinator supports one to three explicitly approved inference rounds, fixed operator-selected tests, authorized new paths and bounded feedback. Inference and validation run in independent subprocesses to avoid reapplying inherited hard rlimits in a long-lived coordinator. The original checkout and index remain unchanged; no refs are created by candidate validation. The account-backed gate remains pending. The candidate is not native general tool calling or interactive chat. `find-skills` implementation remains reserved for the self-development mission. New tests are registered through Portable discovery and the existing project integration fixture. Execution on CachyOS and CI remains pending; no real quota was consumed during authoring.


## CachyOS x86_64 · Embedded ChatGPT OAuth

Integrated `chatgpt/dev` at `23308e4ddb033fdd06c52c2f54dedd6798092797` by fast-forward from `b0494eb39092b73b99a5f62547f1e241c433ce8d`. Runtime checkpoint `a9e556e746fcb88c2022f91da80b6537bfbacf2a` fixes a native plugin startup race, isolates SDK configuration, reuses a connected profile, and improves safe diagnostics and cancellation. The pinned SDK dependencies, local binaries and configuration, and stash `943cc63e2394633be6f67d62a941d1029f18103b` were preserved.

Portable, Linux and OpenCode passed locally on CachyOS x86_64. The offline fixture confirmed embedded SDK initialization, native OAuth method availability, callback timeout and cleanup, and private credential storage permissions. Real requests consumed in this qualification checkpoint: zero.

The account-backed gate requires browser consent, persistence across authenticated invocations, credential renewal and revocation evidence, live model eligibility, and explicitly authorized inference. The text bridge admits one approved stateless Responses dispatch and applies the existing local review. The upstream plan does not provide a strict output-token limit. The supervised tool path remains blocked on a credential-preserving transport with durable admission. The self-development exercise is deferred. [Evidence](docs/PRUEBAS.md#embedded-chatgpt-qualification-on-cachyos) · [Transport decision](docs/DECISIONES.md#chatgpt-oauth-transport-boundary)

## ChatGPT bridge audit follow-up

An independent reviewer reported five passing Node tests and three passing Python tests for `dbaa74b`. The Python tests already run through unittest discovery in Portable. The pinned SDK fallback set contains 22 slugs, including GPT-6.2; it is not a live account entitlement check. This follow-up adds native SDK startup/OAuth-method qualification without login, a non-inference pinned model catalog command, stage-only diagnostics, an input size preflight accounting for JSON escaping, and bounded request-body reads. Local browser callback is the supported CachyOS path; remote/headless OAuth is deferred. Live sign-in and inference remain unqualified. The new offline SDK check is registered in the existing OpenCode profile, not a paid request.

## Candidate · Native ChatGPT reviewed text proposal

The qualified baseline is `b0494eb`. This candidate adds an opt-in dedicated native SDK OAuth profile and one stateless text proposal using explicitly selected source content, followed by the existing isolated review. No OAuth credential is copied into a task database, environment variable, gateway or tool process. The public Responses fetch guard checks the exact model, submitted content, destination and completed SSE; it rejects tools, redirects, retries and incomplete output. Native login/refresh remain owned by the pinned SDK and are not mediated by the model fetch guard. The native text route is separate from the persistent supervised tool gateway. The upstream plan preview lacks a strict output-token cap, and the operator must explicitly accept that limitation. The account-backed path, SDK binding, and self-development qualification are pending execution. No remote inference runs automatically in CI.

## CachyOS qualification handoff

Published checkpoint `e4469ad269dab6b3cc1e048e68f8b2803476d8e7`. The three deterministic profiles passed on runtime `db6c761a1e3c4bc10f8e1ca5a018dd73140d21c3`. The previous provider configuration checkpoint `12e05bc5843f707faaf08565f8a5e7edf514582f` also passed hosted CI. [Prior CI](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/46287541662) · [Project checkpoint CI](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/46289217284)

Qwen's real project search and reading passed. Its real two-file proposal exhausted the request budget, while the synthetic two-file review, publication and bounded validation passed. Full daily-use qualification remains open. Pending gates include interactive session continuity, automatic local model startup, native skill activation, general F8.3 qualification, and separately authorized external inference.

The self-development exercise was handed to the operator on an isolated clone at runtime revision `db6c761a1e3c4bc10f8e1ca5a018dd73140d21c3`. The original model proposal was rejected because it removed `MAX_FILE` and left the defect intact. A retry generated a proposal, and neither proposal was applied or published. Operator review and validation remain open.

## ChatGPT OAuth connection status

Native inference passed using the installed OpenCode v2.4.2 and `openai/gpt-6.2-sol`. The synthetic answer passed its three tests in a temporary directory. It changed the return contract of the existing predicate, so no proposal was applied. The visual launcher prepared for this exercise is a local-only prototype in the ignored exercise directory. Its GUI was not qualified end to end.

Supervised ChatGPT OAuth remains **BLOCKED** at the transport boundary. The native provider owns account login, refresh and its Responses-compatible request flow. CLI_OPEN admits external inference through an explicitly approved HTTPS Chat Completions destination with a separate API credential. Its Responses fixture exercises the local synthetic path. There was no attempted supervised OAuth request and no observed HTTP or TLS failure at the gateway. [Transport decision](docs/DECISIONES.md#chatgpt-oauth-transport-boundary) · [Native comparison](docs/PRUEBAS.md#native-chatgpt-comparison)

## CachyOS selected project task checkpoint

Runtime checkpoint `db6c761a1e3c4bc10f8e1ca5a018dd73140d21c3`. The supervised SDK can search and read an explicit project snapshot. Model proposals can replace selected files through the existing review workflow. The operator can run a bounded validation command on the exact reviewed commit. The synthetic regression verifies denied unselected files, a two-file review commit, an isolated writable validation copy and deadline enforcement.

Qwen3-1.7B observed native grep, native read and a grounded final answer on selected project files. Interactive continuity, native skill activation, additional F8.3 capabilities and authorized external inference remain open.

## CachyOS local provider profiles and skills discovery

`run --local-profile` selects a stored loopback port and model using a bounded JSON file with exactly two fields. `find-skills` reports the Vercel catalog address and accepts a public search term for metadata lookup. Discovery runs without skill installation. Interactive continuity, multi-file supervision and native skill activation remain open.

The prior published checkpoint `0bc1c7e6954d86bd99c9714ec9962b6c1b496244` passed hosted CI. [GitHub Actions](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/46232917957)

## CachyOS x86_64 · Supervised run checkpoint

Fast-forwarded `fase-1` from `8d515127c987513a90a7e911fc15ac12db9624a4` to the fetched `chatgpt/dev` candidate `36915a85398a0027775959f85532c4f32c1df71f`. The runtime checkpoint is `11e3284891fe0541104636b2896100a928345c57`. The pinned SDK, dependencies, launcher artifacts and stash `943cc63e2394633be6f67d62a941d1029f18103b` were preserved.

Portable, Linux and OpenCode passed. Strict doctor readiness passed on the host. The supervised `run` path qualifies synthetic user-directed reading, single-file proposals, persistent request and token reservations, stale-source denial and digest-approved publication. Chat Completions streaming delivers a small complete event before the upstream closes. Cancellation remains qualified. The host uses rlimits and the process monitor fallback.

Local CPU inference with Qwen3-1.7B completed a supervised native read and returned the correct random value with two completed gateway operations. A focused structured proposal also passed exact replacement checks and isolated review. Llama 3.2 1B exercised the same read path and failed the grounded answer check. Live external inference awaits explicit approval and a locally configured credential.

Daily-use qualification remains open. The current user-facing run creates a fresh single-file session. Interactive continuity, model-directed project search, multi-file editing, bounded project builds and tests, persistent provider selection, automatic model startup, F8.3 activation and native skill loading remain pending. The self-development exercise requires those project tool and validation boundaries. [Qualification evidence](docs/PRUEBAS.md#cachyos-supervised-run-qualification)

## CachyOS x86_64 · Consolidated release checkpoint

Fast-forwarded `fase-1` from baseline `20131f691e8d9b44aa1e752a603e48ab9ca598f1` to `chatgpt/dev` at `6d5f3530beaf3b20420c7d4628b59aee90e668d4`. The implementation checkpoint is `5eb41016214bcccd16178479c75003edf8b35526`. Stash `943cc63e2394633be6f67d62a941d1029f18103b` was preserved.

The launcher and setup scripts pass shell syntax. Doctor passes with the already provisioned binaries and SDK after restoring matching SDK Git metadata from the local pinned upstream. The existing artifact identities, SDK files and dependencies were preserved. Setup rejects an incomplete existing SDK. This host qualifies Bubblewrap and reports `rlimits+monitor` because cgroup v2 is not delegated.

Portable, Linux and OpenCode passed on the final implementation. Synthetic qualification covers supervised reading, native search and pagination, disposable editing with reviewed Git publication, persistent reservations, and production read and synthetic MCP recovery. The upstream direct editor still reproduces the concurrent stale-preview overwrite within its disposable fixture.

Fixed and adaptive admission each completed four of four reads, with exactly two provider requests and one tool result per task. The median two-task batch took 11.57 s fixed and 14.42 s adaptive. The adaptive cap fell to one and the queued tasks waited about 6.88 s. Adaptive admission stays opt-in.

The HTTPS streaming helper passed a real local TLS exchange with synthetic credentials. The offline tests cover destination validation, rejection of redirects, SSE completion, durable budgets and uncertainty. Live remote inference awaits a provider, model, credential, disclosure approval and budget. The physical local model was unavailable in the prepared paths. Real-model search, reviewed editing, general supervised chat, optional Code Mode, MCP and skill activation, and the self-development exercise remain pending. [Qualification evidence](docs/PRUEBAS.md#cachyos-x86_64--consolidated-qualification)

## Second audit follow-up · bootstrap correctness

The independent review of `ed3a5cd` reported Portable passing (59 passed, three skipped), shell syntax checks and verified Bun/OpenCode release downloads. The SDK dependency install returned nonzero due to a GitHub dependency HTTP 403, so it was not fully successful. This follow-up introduces a single pin manifest for the main Python provisioner, test runner, supervisor doctor and task owner, shallow staged SDK acquisition, explicit failure for incomplete existing SDK checkouts, dependency diagnostics and strict readiness exit status. It preserves the Linux x86_64 scope and does not qualify cgroups, external inference or an interactive general-purpose agent. Native qualification and current CI evidence are still required.

## Audit follow-up · CachyOS usability

The `050fe0c` candidate was externally reviewed: Portable passed (58 passing tests, 3 skipped as reported by the reviewer); Linux/OpenCode and real HTTPS were not exercised. The follow-up adds a checkout launcher, optional package/bootstrap script, fixed doctor checks and controlled environment diagnostics. The existing cgroup backend remains unqualified; diagnostics report a possible parent delegation without migrating processes or changing controllers. This checkpoint requires CI and native qualification. No cross-platform expansion is attempted.

## Candidate · CachyOS first-release priorities

The qualified baseline is `20131f691e8d9b44aa1e752a603e48ab9ca598f1`. The release target is now CachyOS Linux x86_64; other platform qualification remains deferred, not removed. This candidate adds bounded pre-dispatch admission waiting and an explicit fresh, read-only HTTPS Chat Completions path inside the existing trusted gateway. Real inference, TLS integration, billing, and performance are not qualified by source inspection. No remote call is part of CI. Remote tasks require explicit operator approval, enforced resources and an API credential; remote recovery and MCP remain blocked. The gateway retains reservations on uncertainty, checks the destination and model, and reports actual token usage only if supplied. A read result alone is insufficient: the smoke fixture requires the final model answer to reproduce a random synthetic marker. The existing local zero-cost response check remains in place; paid provider compatibility is not established. The byte and output reservation budgets are not monetary ceilings. Verify provider price, quota, terms and disclosure before enabling a live run.

The optional admission wait is bounded, re-evaluates PSI, and runs before task state creation or provider contact. It is not a durable queue or native subagent scheduler. Compare equal successful task counts with the existing fixed policy. F8.3, general real-model editing, installation and self-development remain separate acceptance items. Policy-source changes invalidate historical recovery digests.

## F8.1/F8.2 · Production admission correction

Fetched `chatgpt/dev` at `a72b640c15cafe213d5f52d24187f598e7425a18`, a fast-forward from base `2a8fd3f214a6718a68f0c01a6ab8668cac366729`. The local branch already contained the fetched commit. Stash `943cc63e2394633be6f67d62a941d1029f18103b` is preserved. The implementation checkpoint `f3737277c8445343a7867a171f2105cdcedb9263` fixes the gateway ledger schema, which had rejected the resource-mode field and prevented fresh production tasks. The shared cap also counts occupied slots above a newly lowered limit.

Portable, Linux and OpenCode passed. Production fixtures passed cancellation, native read recovery in 7.064 s and synthetic MCP recovery in 6.115 s. Changed resource mode and the historical policy digest were rejected. A combined sampled CPU breach reaped both managed test workers and released the slot. The test host used `rlimits+monitor`. Delegated cgroup attachment, effective limits and cleanup require real evidence.

Fixed serial and parallel batches each completed four of four reads, with median batch wall times of 16.027 s and 8.055 s. Adaptive parallel completed two of four reads and rejected two before contacting the provider. Its lower sampled RSS accompanied fewer completions. The evidence does not establish a reduction in contention at equal throughput. The adaptive policy remains opt-in, and native subagent coordination and F8.3 remain gated. [Qualification evidence](docs/PRUEBAS.md#f81f82--production-admission-and-adaptive-qualification)

## Current checkpoint · F8.0 activation and F8.1 governor

Work continued at `1c4fa1a4ed86d022bd1ea09909dceda2ef0358bd` on `fase-1` and integrated `chatgpt/f8-sdk-activation` as a fast-forward to `30e83ee8ce86c0311f27547ab75f7d279ed7ca53`. Preserved stash `943cc63e` is unchanged. `implementacion/supervisor/task_limits.py` is now reviewed, tracked and integrated; the previous request to keep it untracked is superseded by the F8.1 milestone.

Fresh read tasks no longer stage or load the optional MCP module: a polled task stage contained `input.txt`, `node_modules`, `task_run.ts`, `task_sdk.ts` and `task_trace.ts` but no `task_mcp.ts`, and the read completed. Production MCP allow, deny, forged permission, interruption, recovery and reconciliation still pass. The new `--startup-trace` flag emits only `{event, pid, ms}` on stderr and is off by default; without it the report is unchanged.

Three traced fresh reads attribute the supervised first provider request at 5.28 s from the task-host start: 1.85 s runtime boot, 0.31 s static SDK imports, 0.45 s SDK creation, 0.02 s admission and recovery checks, 0.06 s workspace and session creation, 2.18 s prompt dispatch and 0.09 s to the first read. Traced and untraced wall times were 7.14 s and 7.25 s, so tracing overhead is not observable. Against the `1c4fa1a` baseline, fresh read was 7.42 → 7.87 s, restart 14.55 → 13.68 s, reviewed edit 2.60 → 2.72 s with identical 18-byte output, parallel two reads 6.33 → 5.14 s, and production MCP recovery 6.39 → 7.23 s. Lazy MCP loading is therefore an isolation improvement, not a measured speedup, and MCP recovery pays the deferred module load.

F8.1 is implemented in `implementacion/supervisor/resource_limits.py` and enabled by default as `--resource-limits enforce`. One admission point applies inherited CPU, file-size and core rlimits, takes one of at most four concurrency slots, runs a sampled tree monitor that terminates on a shared CPU, RSS or process breach, and joins a delegated cgroup v2 hierarchy when available. `RLIMIT_AS` stays unset because Bun reserves large virtual memory while RSS is bounded. On this host the hierarchy is not delegated, so the reported isolation is `rlimits+monitor`; PSI and sampled peaks are advisory. A parallel pair was admitted on slots 0 and 1 and completed in 5.295 s. The recovery digest now covers the governor sources, so pre-F8.1 task state is rejected.

Portable passed with the new tests and one skip, Linux passed, and the full OpenCode profile passed, including production read recovery at 6.125 s and production MCP recovery at 6.558 s. `tests/test_resource_limits.py` adds eleven deterministic regressions. [Measurements](docs/PRUEBAS.md#f80--lazy-mcp-activation-startup-tracing-and-f81-resource-governor)

F8.1's enforced path is qualified, but the delegated cgroup path could not be exercised on this host, the performance evidence remains three trials on a shared host, and the MCP recovery regression needs watching. F8.2 can continue from the bounded concurrency and the measured parallel pair; F8.3 remains downstream and unstarted.

## F8.0 · Matched workloads (previous checkpoint)

Work continued from the local D07.14 checkpoint on `fase-1`, two commits ahead of `origin/main` at `4d922eda5d4e3d6a25de8e38b3bb87ccbb146455`. Preserved stash `943cc63e` is unchanged. Implementation is at `ce93544c9e69cc013fb8ea08b6505ce218b19ef2`.

`tests/f8-measure.py` runs a matched pair in one invocation for fresh read, cancellation, restart and reviewed edit, validates each result through `tests/f8_comparison.py`, and records startup and recovery per process role. At `aa92081`, three trials of each pair ran in both a fresh-HOME (cold) and a reused-HOME (warm) condition on CachyOS x86_64. Supervised first request stayed near 6.0–6.3 s against 1.9–2.1 s natively, and recovery stayed near 6.0–6.8 s against 1.6–1.9 s. Supervisor and gateway start within about one second and account for about 0.8 s of CPU, while the embedded SDK dominates sampled CPU. Warm conditions did not narrow the gap, so page cache and reused HOME do not explain it. Reviewed edit remained within noise of native with identical validated output. Three trials on a shared host cannot separate the remaining cost from variance, so F8.1–F8.3 stay gated. Portable passed with 32 unit tests and one skip. [Measurements](docs/PRUEBAS.md#f80--automated-matched-workloads-cold-and-warm)

An untracked `implementacion/supervisor/task_limits.py` scratch module was present at that checkpoint. It was reviewed and integrated in the F8.1 work above.

## D07.14 · Production recovery

Work started at `8aba46f3fdf312eff44a3e86ffae0c76a4bb94f6` on `fase-1`, matching `origin/main`. Preserved stash `943cc63e`. GitHub Actions passed all three profiles at the starting SHA. This checkpoint is local.

Production read recovery and the fixed synthetic MCP receipt profile passed focused native tests. The supervisor retains the original ledger, reservations and deadline, checks native permission and verifies the committed receipt before opening the SDK sweep. Native direct editing remains **CONTAINED** in disposable workspaces. Native read, pagination, glob and grep interruption passed at their I/O boundaries. Remote inference remains separately blocked. The local evidence permits F8.0 measurement with synthetic workloads. [D07.14 evidence](docs/PRUEBAS.md#d0714--production-mcp-authorization-and-reconciliation)

D07.14 implementation is recorded at `471fcf32078bbfb7d6a7326b644f52657cea49d3`. F8.0 has initial matched read and cancellation measurements, aggregate F7.2 request costs, and a verified removal of auxiliary title requests from supervised tasks. Further matched workloads and startup attribution are pending, so F8.1–F8.3 have not entered implementation. [F8.0 measurements](docs/PRUEBAS.md#f80--initial-one-read-comparison-and-f72-request-cost)

## D07.13 preparation

Work started at `9a1982b20a2cd7560456aab756c18a61738b47fe` on `fase-1`. Public `main` matched. GitHub reported no public `fase-1` branch. Preserved stash `943cc63e`.

Workspace, gateway and memory audit regressions passed locally. The v2 production read owner binding supports authenticated reopening and restart of an eligible suspended read with complete gateway accounting. Interrupted tasks with unresolved work are denied, with their reservations preserved. The native SDK sweep is released only for the validated, dedicated read profile. Native direct editing remains contained. The pinned OpenCode integration profile and official binary provisioning passed locally. Hosted CI, production MCP reconciliation, supervised remote inference, and F8 entry remain open. [Current test evidence](docs/PRUEBAS.md#d0712--external-audit-regressions-and-production-read-recovery)

D07.13 started at `d99d815a91f7d9bdae13cda44febb2a404506275`. Native MCP hooks preserve invocation IDs in the composed fixture. Production still requires authorized invocation-to-receipt binding and supervisor-level reconciliation. On the published D07.12 SHA, hosted Portable and Linux passed and OpenCode failed at the glob interruption barrier after pinned provisioning and SDK admission. A local CI change makes system ripgrep explicit. [D07.13 evidence](docs/PRUEBAS.md#d0713--execution-environment-native-mcp-hooks-and-hosted-ci)

<details>
<summary>Earlier checkpoints</summary>

The stabilization directive covers gateway limits, streaming, concurrency, APIs, sandbox connectivity, real editing, CI, and reproducible tests. Real local inference and secure remote integration have separate gates. Computer Use remains deferred. [Agent instructions](AGENTS.md)

The historical public reference is `dfcdd822b358b96f19be2d64c0ad1b61d1404f6a`. The real-client HTTP checkpoint is `5335b70c2bece3a3d8c0256358e1d16e19c88350`, following `242c3b1`. The working branch is `fase-1` and tracks `origin/main`.

## Documentation map

- Architecture and decisions D01–D24. [Technical report](INFORME_TECNICO.md) · [Decisions](docs/DECISIONES.md)
- Phase order, acceptance gates, and reuse. [Roadmap](PLAN_PARA_CODEX.md) · [F7 matrix](docs/MATRIZ_F7.md)
- Audit, patches, and qualification. [Changes](docs/CAMBIOS.md) · [Test evidence](docs/PRUEBAS.md)
- Reproduction and next steps. [Continuity](CONTINUAR.md)

## F0–F5 · Qualified on Linux x86_64

The qualification environment was CachyOS Linux x86_64. OpenCode `v2.3.2` at `c0ad18b402eb2827fc1ee71c171b1177b3fc02d1` supplies the engine. PLAN, the DIAG MCP broker, and Bubblewrap are qualified. The workspace supervisor edits a disposable copy, traverses nested paths through `snapshot` and `openat` with `O_NOFOLLOW` and `O_DIRECTORY`, supports real code extensions with `MAX_FILE` at 256 KiB, and publishes approved changes to a separate Git ref transactionally.

## F6 · Gateway and local inference

The OpenAI-compatible gateway has bounded concurrency via `CLI_OPEN_GATEWAY_MAX_CONCURRENCY`. At saturation it returns HTTP 503 without queueing a worker. `model_matches` accepts exact IDs and explicit `alias=canonical` pairs. `complete_streaming` forwards SSE incrementally, validates lines, and forwards errors before closing. The socket timeout uses `CLI_OPEN_GATEWAY_TIMEOUT_SECONDS` with `CLI_OPEN_GATEWAY_TIMEOUT` as a legacy alias. Supported request fields include `frequency_penalty`, `presence_penalty`, `seed`, `stop`, `parallel_tool_calls`, `reasoning_effort`, and `response_format`.

Both the HTTP and CLI fixtures passed. The real-client load in `tests/fase6-concurrencia.py` reached a peak of two concurrent streams at a configured limit of two. It rejected excess clients with 503 and observed the configured one-second timeout.

The physical CPU fixture passed chat, SSE, and tool calls through the gateway using llama.cpp `b12753` and Llama 3.2 1B Instruct Q4_K_M (~771 MiB), with artifacts isolated in `/tmp/opencode`. Check for existing temporary artifacts before considering another download. In the full OpenCode session, the permitted read succeeded and the out-of-scope read was denied. The final response was empty, so full-session qualification remains open. [Test evidence](docs/PRUEBAS.md)

## F7 · Persistent memory and selective context

Project memory uses JSONL outside the repository and invalidates referenced files by SHA-256. Token-aware ranking is covered by `tests/fase7-memoria.py`. The supervisor includes memory in an `authority: none` envelope and verifies its byte limit. The loopback fixture observed no privilege increase. The shared budget across memory, code, web, and tool output remains open.

F7.1 records reuse classifications and a deterministic baseline. The pinned engine has 36 `highlights.scm` grammars and ripgrep. The environment lacked symbol queries, an LSP service, a usable Tree-sitter runtime, and `.wasm` grammars. D24 keeps structural Repo Map blocked. The preserved stash contains an independent AST and regex indexer and was left unapplied. The shipped F7.2 increment discovers paths on demand with ripgrep. The optional `contexto-selectivo` preset qualifies path discovery, matches with line numbers, paginated reading, and a final answer under Bubblewrap. Structural symbol extraction for Python, JS, TS, Java, and C# remains unqualified. [F7 matrix](docs/MATRIZ_F7.md)

The native web audit and isolated HTML baseline are complete. The opt-in HTML filter passed deterministic fixtures. External retrieval, additional format conversion, and relevance-based section selection remain deferred. The latter requires an explicit relevance query. [Decisions](docs/DECISIONES.md) · [Measurements](docs/PRUEBAS.md)

## Reproducibility and CI

GitHub Actions has separate Portable and Linux jobs. The OpenCode profile verifies binary versions and SHA-256 before running. CI qualification of a clean engine build and its artifacts remains open.

Historically, `f74ab48` passed Portable and failed Linux during Bubblewrap loopback setup. The workflow correction loads Ubuntu's packaged AppArmor profile. `810af0c` passed loopback setup and failed Python startup in the separated ELF library layout. The F4 mount change prepared the next remote qualification. [CI evidence](docs/PRUEBAS.md)

## D07 · Local admission and remote inference

**BLOCKED** for real remote inference. The public catalog showed a free Gemma endpoint with tools, but authenticated OpenRouter quota and account access were unverified. Native OpenCode OAuth exists. The effective ChatGPT model catalog and a zero-cost supervised API route for the fixture remain unverified. Free OpenCode Console chat is restricted to its native client. Remote scenarios A–D were not run. The Llama 3.2 1B comparison remains **INCONCLUSIVE**. [Remote fixture plan](CONTINUAR.md)

Early testing passed destination, per-request limits, and local isolation, with **FAIL** for cancellation during stalled SSE. The corrected cancellation regression passed with a synthetic upstream. The authenticated private listener qualifies per-task reservations, cancellation, strict SSE termination, and expiration. Its SQLite ledger preserves reservations and the original deadline on restart, rejects corrupted state, and records reported usage separately.

The opt-in Responses listener uses the existing authenticated ledger against a synthetic upstream under Bubblewrap. Chat Completions remains available in its own profile. The engine's direct native ChatGPT transport has no qualified official interface through the supervised gateway. D07 remains blocked pending that transport and explicit content and destination authorization.

## D07.2 · Partial recovery under Bubblewrap

At public checkpoint `a3fbcf4`, the local fixture recovered a completed read and a shell operation interrupted after an observable effect but before its recorded result. It also tested complete SSE without usage and rejection of an unapproved model. Later D07.3 evidence extends that scope.

## D07.3 · Local recovery qualification

The initial qualification started at `aca792ea24d7b4d1a28e110252465a1c8e3fb95b`, confirmed on GitHub at the time. It distinguished incomplete input, interrupted shell effects, denied edits, stale and ambiguous replacements, and completed results. The native stdio MCP fixture covered interruption before an effect, interruption after an effect but before reply, and recorded completion. The follow-up at `054456c00f8c0fa542853cb870d706806604917c` qualified a distinct equivalent call after a completed result. [Earlier MCP evidence](docs/PRUEBAS.md#d073--native-mcp-interruption-under-bubblewrap)

## D07.3 · Authorization and publication checkpoint

Work started at `054456c00f8c0fa542853cb870d706806604917c` on `fase-1`. The local OpenCode profile passed the pending native MCP permission boundary and equivalent new calls after an uncertain result. The workspace tests passed the concurrent revision check before reviewed Git publication. Active native read/search interruption, the final native edit-write interval, and the full supervisor restart remain open. D07 real remote inference and the F8 entry gate remain blocked. [Test evidence](docs/PRUEBAS.md#d073--permission-dispatch-and-equivalent-calls-after-an-uncertain-effect)

## English engineering migration

The quickstart, bootstrap guidance, agent policy, selective context preset, memory envelope guidance, implementation diagnostics, roadmap, continuity documents, and architectural decisions use English. Spanish input and fixture data are preserved. The earlier runtime benchmark measured 466 estimated tokens before the change and 426 afterward. The current documentation edits do not change those inputs. The technical report's current reuse section and the D07.3 evidence matrix also use English. Earlier report sections and historical change and test entries still contain Spanish. [Benchmark](docs/PRUEBAS.md#english-engineering-text-benchmark)

## Resume work

Read `AGENTS.md`, `CONTINUAR.md`, `ESTADO.md`, and `docs/DECISIONES.md`. Verify Git status and compare HEAD to the public reference, then run the regression commands applicable to the change.

```sh
python3 -B -m unittest discover -s tests
python3 -I -B implementacion/supervisor qualify-linux
python3 -I -B tests/fase6-gateway.py
python3 -I -B tests/fase6-concurrencia.py
python3 -I -B tests/fase7-lineabase.py
python3 -I -B tests/fase7-repomap.py
git diff --check
```

The phase gate and authorized next steps are in the continuity guide. [CONTINUAR.md](CONTINUAR.md)

## D07.4 · Launcher recovery

Starting SHA `d3ec56fbb08742b259a846ddb1b5d97187d03771` on `fase-1`, verified as the public `main` at the start of the work. The composed launcher fixture observed the same OpenCode session and SQLite task after a crash, no automatic MCP effect replay, one newly denied operation, one explicitly authorized new operation, retained reservations and deadline, and cleanup of seven observed descendants. Product task orchestration still requires qualification. The native edit preview probe reproduced a stale overwrite. The read/search result-persistence cases passed. The exact final write interval and interruption during filesystem or ripgrep work remain open, so the F8 entry gate stays closed. [Lifecycle evidence](docs/PRUEBAS.md#d074--launcher-restart-with-native-session-and-task-budget)

## D07.4 · Native ChatGPT diagnostic

The pinned acquisition path passed preparation and cancellation before browser authorization. Account consent, available subscription models, and native inference remain unverified. The supervised gateway has synthetic Responses evidence only. Real D07 remains blocked pending a supported provider and tool isolation boundary with trusted egress and durable task budgeting. [Diagnostic evidence](docs/PRUEBAS.md#d074--native-chatgpt-pre-browser-diagnostics)

## D07.5 · Version-bound supervised editing

Starting SHA `0cd96c733a4f503a5e3c4cce772a402672cf237b`, confirmed on public `main`. The supervisor now checks source identity and metadata in addition to bytes during approval and final publication. The public review report keeps its existing fields and earlier approvals require a fresh review. The native editor still lacks a supported post-approval, pre-write validation hook. Its known overwrite and the production lifecycle with a separately protected budget remain open. F8 stays gated. [Evidence](docs/PRUEBAS.md#d075--version-bound-workspace-approval)

### Disposable edit containment

Starting SHA `a851751e02a7880d0995548b87d0c65a2b2d5107`. The supervised editor operates on a disposable copy with permission only for proposed paths. The host rejects linked or changed output before issuing a review, and preserves version-bound approval and a separate publication ref. Direct native editing still has the stale-preview race. Production restart with separate trusted state and native in-flight I/O cancellation remain open. [Test evidence](docs/PRUEBAS.md#d075--disposable-edit-containment)

### Native ChatGPT account recognition

The user completed native consent in the installed Brave browser. The pinned OpenCode integration reported a connection and exposed 18 OpenAI model IDs in the temporary profile. Native inference was not requested. Supervised D07 remains blocked on the trusted transport. [Test evidence](docs/PRUEBAS.md#d075--brave-account-diagnostic)

## D07.6 · Review stop and native search I/O

Starting SHA `791c2b3e3caa16dfab4cf2a34be8962e61c664e0` was verified on public `main`. Production `review-workspace` passed SIGTERM cleanup and restart as a fresh review. `glob` and literal `grep` passed at their native libc I/O result boundaries. The native reader has only result-persistence evidence. The full supervised session-and-budget restart with trusted state outside the tools remains open. Native edit containment still passes and F8 stays gated. [D07.6 evidence](docs/PRUEBAS.md#d076--production-review-stop-and-restart)

### Native authentication continuity

The previous Brave consent succeeded with 18 exposed model IDs, and that temporary profile has been removed. No credential is currently available to CLI_OPEN from that run. The native diagnostic can now retain a newly created profile in an explicitly selected private directory after fresh user consent and metadata verification. The retained success path awaits that consent. Native inference and supervised D07 remain separate and unqualified.

## D07.7 · Starting point and gateway recovery

The clean initial branch and public tracking reference were at `196c3a98278b46083bf5ec28b31acbc129045cf1`. GitHub Actions confirmed success. The native checkout remains pinned to OpenCode v2.3.2 at `c0ad18b402eb2827fc1ee71c171b1177b3fc02d1`. The gateway passed additional task identity, bearer rotation, and state-directory rejection tests. Full production task ownership and native read I/O qualification still gate F8. Real D07 stays blocked. [Evidence](docs/PRUEBAS.md#d077--gateway-restart-negative-cases)

### F7.2 budget and preliminary F8 measurements

The regression reduced a 1,268-byte envelope to 204 bytes under a 256-byte limit and preserved the memory entry. The independent F8 harness measured context, pinned search, reviewed editing, and composed recovery sequentially on Linux. No full baseline comparison, governor, worker coordination, concurrency adjustment, or automatic tool activation was enabled. [Measurement evidence](docs/PRUEBAS.md#f8--bounded-preliminary-measurements)

## D07.8 preparation and preliminary F8 measurements

Work started at `ea66e91c6a974dfd0777b5a74c375eb308337c6c` on `fase-1`, matching remote `main`. The Repo Map stash remains at `943cc63e`. Published CI succeeded for the starting SHA. [CI run](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/46088689868)

The pinned SDK passed workspace-driver registration and first-tool gating with an in-memory driver. Checkpoint `366a444` adds the late hard-link containment case and makes the native I/O fixture reject unsupported case selectors. The tool trust boundary still requires production integration. Direct editing remains **CONTAINED**. Native read and paginated read interruption at the actual I/O boundary remain unqualified. The standalone gateway and the composed restart fixture are narrower evidence than full production recovery. Supervised remote inference stays blocked. [Driver and containment evidence](docs/PRUEBAS.md#d078--workspace-driver-and-containment-evidence)

Repeated synthetic trials now record variability and sampler CPU. The production F8 gate still requires D07.8 recovery and native read I/O. The next eligible D07.8 task is a deterministic workspace-driver proof using the production gateway and a Bubblewrap worker with separately protected task state. [Measurement evidence](docs/PRUEBAS.md#f8--sampler-overhead-and-trial-variability)

The portable, Linux and pinned OpenCode profiles passed locally. The focused native search I/O fixture and two SDK tests passed independently. The OpenCode profile reproduced the known native edit overwrite and passed its separate result-persistence read cases. [Test evidence](docs/PRUEBAS.md#d078--workspace-driver-and-containment-evidence)

## D07.9 · SDK recovery barrier qualified in isolation

Started at `bfc1185a9b0f4ecf2fb04478340c58ab385ac44f` on `fase-1`, two local commits ahead of confirmed remote `ea66e91c6a974dfd0777b5a74c375eb308337c6c`. Stash `943cc63e` remains preserved. The internal SDK adapter passed startup ordering against a native suspended-session claim. Portable, Linux, OpenCode, and the standalone native search I/O fixture passed. D07.9 production task ownership, separate trusted gateway and state, and the in-flight native file reads remain open. The F8 entry gate remains closed. [Evidence](docs/PRUEBAS.md#d079--native-sdk-startup-admission)

## D07.9 · Native file-read interruption qualified

At base `46377d4`, both native file-read cases passed at successful `pread64` before userspace delivery. Search remains qualified at its libc result boundaries. Full production task ownership and restart with a separate trusted ledger and authentication still block F8. [Evidence](docs/PRUEBAS.md#d079--native-file-read-syscall-boundary)

## D07.9 · Gateway ownership binding qualified

At base `a5382c5`, the standalone gateway passed native ID binding and credential rotation, including recovery of an active reservation after gateway termination. The SDK sweep gate and gateway binding now have separate executable regression coverage. Production ownership still needs one supervisor lifecycle for both components, a restricted workspace driver, and uncertain-MCP reconciliation across a full restart. The F8 entry gate remains closed. [Evidence](docs/PRUEBAS.md#d079--bound-gateway-admission)

## D07.10 · Production fresh read

Started at `4330cf77af03a5b2045c3a20bdcf0b09dfef1882`, synchronized with `origin/main` at initial inspection. The new production supervisor command integrates the persistent authenticated gateway, SDK admission, private native session storage, and Bubblewrap worker for a single authorized file read. Recovery is denied for an existing state directory. Full production restart and MCP effect reconciliation still gate F8. [Evidence](docs/PRUEBAS.md#d0710--production-read-task)

## D07.11 · Atomic ledger initialization

Started at `65ff8e6a0d4a93d14460429116a4a86182935230` on `fase-1`. The ledger commits its schema, task, owner and first listener credential together. Initialization failure leaves an incomplete file that fails closed. The ledger rejects paths with symlinked ancestors. Production reopening and MCP reconciliation still gate D07 acceptance and F8. [Evidence](docs/PRUEBAS.md#d0711--ledger-initialization-and-trusted-path)

</details>


### Incremental text stream validation

The text bridge now applies the same SSE validator incrementally while consuming bounded response bytes. A malformed event or oversized answer cancels the reader before waiting for completion; a complete validated stream is still required before SDK replay. This is local cancellation, not a guarantee of provider-side token or billing interruption. Split UTF-8/CRLF, early cancellation and late/malformed events have synthetic regressions. No native tools or new provider authority are introduced. Execution of these new tests is pending.


### Audit regression completion candidate

Freeze native fetch admission before reporting dispatch counts; an asynchronous validation cannot start a later dispatch after a zero-dispatch report. Add subprocess CLI status/lock and stdin rejection fixtures, conservative chat-only outbound screening, and scoped cleanup of abandoned private staging files. Status intentionally remains locked during a turn. An empty failed initialization requires a new state directory or manual removal of the confirmed empty one. These tests are pending; the baseline `8e87e0a` CI passed all three jobs (run 46318111001). Do not infer billing behavior from local cancellation or treat heuristic screening as complete protection.


### Portable UTF-8 diagnostic regression

The `0e6b7fc` CI run 46319541495 passed Linux and OpenCode. Portable passed 110 of 112 Python tests (2 environment skips) and the F7/webfetch checks, then failed one Node assertion: final malformed UTF-8 was correctly rejected and recorded as `invalid-stream-encoding`, but the thrown exception retained the runtime-specific TextDecoder message. Normalize non-StreamRejection decoder failures to the fixed diagnostic, preserving the existing rejection, cancellation, byte caps, and one-dispatch boundary. The existing regression now also asserts the recorded diagnostic, absent answer, and request count. No test is disabled. New CI execution pending; no account-backed inference or login was performed.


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

## Native catalog and session facts integration on main

Base 50f27e0 (runtime b2a804b, verified hosted run 46691963034). R3/R5/R6: existing task_sdk.ts now uses pinned Tool.Snapshot.codeModeCatalog and CodeModeCatalog.summarize (packages/core/src/tool.ts and codemode/catalog.ts) to report numeric catalog coverage without descriptions, signatures or additional permissions. The full execute catalog remains absent when execute is denied; bounded read batches continue using native Tool.check. R5: native Model.Info (packages/schema/src/model.ts) is projected from the existing host.model.list, with bounded variant IDs and catalog context/input/output limits; neither entitlement nor variant activation is inferred. Explicit model selection and transport remain unchanged. R4/R7: reuse existing host.sessions.get terminal Session.Info tokens (packages/schema/src/session.ts; session/usage.ts native normalization) for primary-session observations, never substitute these for the independent ledger, include child spend, or claim verified billing. Existing optional TUI display setting hides new technical counters by default; old reports and account discovery's strict public shape remain compatible. Tests extend pinned d079 synthetic native catalog permissions and session/model metadata plus portable report/panel checks. No upstream edits, new branch, provider request, broad Code Mode, compaction dispatch, persistent session or Pair Device remote integration. Remaining gates: native persistent session and scoped compaction admission, native variant execution/routing, platform and pairing qualification, real matched performance and V1. No test execution claimed in editor environment; require exact-SHA CI and local focused validation. Revert this commit for rollback.

## Integrated TUI validation and native continuity candidate

Validated base 54618b5: operator reports 35/35 TUI, Portable and Linux pass; hosted run 46706405264 independently verified all three profiles and exact SHA in the portable checkout log. Local all-run remains unconfirmed after external timeout. No inference was made.

R3: use the pinned SessionCompaction.node / native State.transform configuration to disable speculative background summaries only for the existing supervised task host. Native foreground compaction and existing gateway checks remain; no new manual compaction command or automatic retry. R4: exercise the native Session synthetic/inbox API in an isolated no-provider fixture, reopening the same SDK database, verifying queued inert context and cancelling it. This does not yet migrate production local chat to a persistent native session. Existing private chat transaction now also supports account history omission and revocation; preserve binding, pending status, reservations, independent locks and private reports. R5: optional TUI catalog capacity advice filters known input/context/output bounds and lists advertised variants; no model switch, cost/quality inference, entitlement claim or variant activation. R6: existing Diagnostics reports platform prerequisites and the explicit upstream-only Pair Device boundary; do not start a listener or claim remote supervisor support. The TUI's independent model diagnosis reads the existing fixed nine-question interview from the trusted installation, with explicit approval for exactly one existing informational local or account text route; no file/tool disclosure, no automatic fallback. R7: reuse existing menus, native SDK, storage, diagnostic document and test harness; add targeted portable and pinned-native fixtures; no duplicate session runtime, transport, pairing, scheduler or registry. No inference or local test execution by editor. Require exact-SHA CI and independent validation. Rollback by reverting the commit.

Next: test local model interview and conversational continuity from /cli-open before selected-file tools; then compare via the same ChatGPT interview, separately consented; reviewed development only after the existing qualification gates pass. Manual native compaction, production persistent native session migration, active variant routing, supervised Pair Device, macOS/Windows/WSL isolation qualification and real matched resource measurements remain unqualified. Do not represent this candidate as complete R3–R7 or V1.

## Guarded composer UX — quick local slash candidate

Validated base 091d797: hosted run 46714407509 independently confirmed all three profiles and the exact portable/OpenCode checkout, with native inert inbox persistence/cancellation and compaction precompute prevention PASS. Operator reported TUI 39/39. Real local TUI launch and model catalog endpoint observed, inference semantics pending.

Classification EXTENSIBLE/PARCIAL: pinned packages/plugin/src/tui/context.ts exposes keymap argument slash commands, UI slots and model read/variant selection, but no public prompt-submit interception or model selection setter. Native packages/tui/src/component/prompt/index.tsx submitInner dispatches argument slash commands before native model selection and submission. Reuse that supported boundary in implementacion/tui/panel.mjs rather than route native composer directly to llama.cpp or patch the pinned binary. New /cli-open-ask <message> uses the existing local_chat transaction and one session-scoped consent for submitted informational turns with bounded approved history. Bind exact launcher-captured profile port/model on every quick turn; existing state and budgets remain authoritative. The first turn answers or produces inert selected-files guidance via existing strict parse_guidance; no extra planner call. Valid text answers retain the original question only, requests and malformed guidance are not retained. A file request requires user-chosen paths and separate approval for one more reserved read-only turn; no search, writes, arbitrary tool activation, retries, model-supplied argv, or remote fallback. Existing /cli-open-chat manual path remains. Model label in launch/notification and result title refers only to supervised profile. New tests cover guidance, admission, fixed scope, lifetime budget and no dispatch on denial. No new engine, TUI, history store, transport, upstream edit or inference in editor. Exact-SHA CI and real interactive checks required; full native Enter interception, inline transcript and bottom model selector remain pending a separately reviewed pinned extension. Rollback by reverting this commit. Do not claim full composer or V1 qualification.

## Quick local TUI regression fixture correction

Base 6a72067: the operator-provided Portable log reports Python 226 tests (two skipped), Node 155 tests (152 pass, two fail, one skip). Both failing quick-turn panel tests shared a fixture error: the mock matched any --guided argv, including local-chat, and synchronously attempted JSON.parse("ok") in the account-only branch. The recorded dispatch was not a successful mock result, so the first turn never reached the existing freshness transition or scope approval. Restrict the account-specific mock to chatgpt-ask; local-chat receives its already-parsed report fixture. Preserve all previous assertions and add alert/error checks for successful turns, exhausted or unsupported requests and malformed guidance so tests cannot pass merely because the mock threw. No production permission, lifetime budget, provider, conversation state or routing behavior is changed. Require fresh exact-SHA CI and real TUI validation; the editor has not executed the full suite. Rollback by reverting the fixture correction.

## Native direct local chat page (interactive candidate)

Base 1019a8b: operator reported TUI 43/43 and hosted run 46724859555 all three profiles successful; job conclusions independently checked. Actual Qwen quick question produced tool-free answer and declined README access (one request per observed turn). A tool-free first pass is not evidence of tool usability. The direct local page uses pinned native TUI plugin API (packages/plugin/src/tui/context.ts UI.router.register/navigate, packages/tui/src/plugin/api.tsx, packages/tui/src/plugin/runtime-plugin-support.bun.ts) and the native OpenTUI textarea/scrollbox components, not a separate TUI application or agent. The pinned public plugin API does not expose native Prompt.submitInner interception or an arbitrary model selection setter; no upstream binary change, pin change or claim that the original composer is now supervised. With --local-profile, plugin opens the native conversation page automatically; ordinary text submission calls existing local-chat directly, inline transcript and actual configured alias, no slash or result dialog. First submitted message prompts for explicit scope, default recommended read/search selected files; read-only, Responses optional selected skill/batch and text also offered. Every subsequent explicit submission reauthorizes the exact approved fixed scope for a bounded task, no extra planner inference. Scope changes and new conversation require explicit consent; revocation clears conversation grant. File-derived responses are displayed but not carried into model history under the existing policy; private reports remain. The view is ephemeral, not a new durable session or memory engine. Native subagent workflows remain available separately through the existing operator menu; general shell/write, arbitrary external MCP, self-modification, remote fallback and account chat in this page are not enabled. Controller tests use synthetic reports, not real inference. Rendering/keyboard/focus, actual local read calls and exact new-SHA CI pending; no execution claimed in editor. Original composer/selector integration and production native session persistence remain separate gates. Rollback by reverting this candidate.

## Original native TUI default — integration boundary

Operator evidence at 3578a22: 47/47 panel tests and reported CI run 46728651231 successful; actual custom page rendered, but the first selected-file turn did not complete. Supplied ledger indicates two completed operations (656 and 575 output tokens) and a third reserved operation at the 240-second deadline, with a foreground compaction in between. The profile alias matched /v1/models; the prefixed conversation identity is not the upstream alias. The exact failure classification remains based on operator-provided logs. The operator prefers an account-backed comparison and explicitly requests the original OpenCode UI. Original interface is now the default for both profile types; --preview-chat-page retains the experimental local page only for explicit diagnostic use. Existing supervisor routes, credentials isolation, deny rules, bounds and private reports remain unchanged. No new inference, deadline increase or compaction policy change.

Native integration remains EXTENSIBLE/PARCIAL, not qualified: pinned packages/tui/src/component/prompt/index.tsx submitInner and packages/tui/src/context/local.tsx already own original composer/model selection; packages/tui/src/routes/session/index.tsx renders data.session.message.list. The public TUI plugin context has no normal-submit interception or native assistant append API. packages/plugin/src/effect/session.ts exposes prompt/context/model.request/http.request/http.response/retry hooks, not a replacement assistant session runner; packages/sdk/src/effect/opencode.ts uses EmbeddedHost.create and the host's in-process fetch. Next architectural candidate must connect the original TUI to a supervisor-owned native session host, with one session runtime and admission before any provider dispatch. Preserve exact provider binding, approved file snapshots, sandboxed tool admission, durable reservation including auxiliary requests, cancellation and native event/history rendering. Map existing safe local and account routes separately; OAuth text qualification is not OAuth tool qualification. Verify original Enter, selector, history and permissions with no-provider fixtures before real requests. Never simply point the native composer at raw llama.cpp or import account credentials into the UI host. Do not count a cosmetic change as integration. The current commit only restores original UI default and preserves the existing control center; plain native composer remains unqualified. New launch and native plugin resolver regressions are included; exact-SHA CI pending. No local build/test or upstream edit claimed. Rollback by reverting this commit.

## R4 native composer admission and deadline diagnostics — offline candidate

Base 47deb50: operator reported launcher 4/4, original UI default; complete CI was not independently confirmed. User requests grouped native integration without custom UI. Implemented a narrow Session.node replacement in task_sdk.ts, scoped exclusively to a private no-provider fixture. It exercises the same native session.prompt endpoint as the original TUI (pinned packages/server/src/handlers/session.ts and packages/core/src/session.ts), using OpenCode's native durable inbox with resume:false, queue delivery, exact session/model/text grant, denied extra metadata/attachments, one-use consumption before admission, blocked alternative execution methods, and native cancellation across SDK restarts. The grant is in-process and cannot authorize inference. No production TUI path uses this override; no new listener, transport, duplicated transcript, or upstream edit. The real provider reservation, adaptive permission grants, live wake/settlement, native TUI attachment, selector and streaming remain unqualified; the test must pass before a live integration candidate. Do not count inert admission as complete native chat.

Also propagate the fixed NativeTaskDeadline diagnostic through the existing task owner, private development stage, local acceptance and chat. Separate gateway exit from an elapsed deadline; do not increase time/token limits, retry or release an uncertain reservation. Qualification stops on deadline even in diagnostic mode; reviewed development cannot validate a failed result. Operator-supplied earlier evidence had two completed requests and a third reserved at the 240s deadline. New focused Python and pinned SDK regressions supplied, no live inference or local test run by editor. Changes to task_owner/task_sdk change the recovery policy digest; old interrupted task recovery is not claimed compatible. Existing pending conversation may be inspected without replay. Exact-SHA CI and offline fixture validation remain required; revert candidate for rollback.
