## R4 native text budget settlement and visible output limits

After CI passes, use existing Qwen server and profile, original `--native-composer` command; optionally set `--native-session-seconds 1800`. Check footer charged/reported/held values and no retries; verify migration warning and length termination. Do not infer real success from synthetic tests. Next gated block: move context shaping into native extension points, connect authorized selective memory, and qualify native model variants. Parent `d09c6a88abd5d6d0e55d887e0c621e1cf3d8bdb6`: [CI 46776933152](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/46776933152) completed successfully in all three profiles. Operator/Freebuff reported a real Qwen native text turn (410 input, 74 output, 256 originally reserved, one dispatch, no observed retry) and a migration-status 403; these local observations are historical reports, not independently repeated here. New exact-head CI and terminal acceptance pending.

## R4 local readiness and terminal retry policy

Check configured local profile port (operator reports 8099) and curl --max-time 5 http://127.0.0.1:8099/v1/models; ensure exact qwen alias is present. Stop old TUI, leave the working model server running, and launch a fresh native-composer session after updating. If the model endpoint is unavailable, do not change pins or clear ledger. Exact-head CI and actual terminal response remain pending.

## R4 native TUI bootstrap and owned-session recovery

Retest after exact-head CI. Launch existing local model and `bin/cli-open tui --project "$PWD" --local-profile "$HOME/.config/cli-open/provider.json" --native-composer`. Expect existing native session rather than home; if home appears use /cli-open-session once, then one text message. If failure persists, capture terminal error and private interactive status counters (no prompt or credentials required). Do not enable session creation, change pins, or bypass supervisor. Real TUI acceptance is still pending.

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

All three CI profiles pass. No real inferences consumed. No R2 modifications. No automatic compaction. Branch r3.1-medicion-contexto published separately, not merged to main.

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

# Next: after real OAuth text success

The exact 807cc16 candidate passed deterministic CI and the operator reports a successful one-request OAuth text interview. See the checkpoint in ESTADO.md. Review the metadata-only follow-up and check CI on the new SHA. Do not reopen the validated transport or repeat the live interview merely to obtain a better score. If a later independently approved interview is needed, keep the same 15 questions and distinguish it from the older nine-question protocol. Next run one real Qwen qualification with the fixed parameters described below; do not relax the gate. OAuth tool execution remains a separate future qualification with native SDK capabilities and explicit policy; do not enable it by changing descriptive metadata. No automatic merge, self-improvement or account inference.

---

# Next: verify native Responses selector consolidation

The read-fidelity change is in e18d5ea; the subsequent change routes Responses directly through the existing strict selector. Check both commits separately if CI regresses. Do not silently weaken validation, permissions, path restriction, journal or transport. All three deterministic suites and exact-SHA local Qwen qualification remain required. See the next section for the fixed model protocol.

---

# Next: real-model read-fidelity follow-up

Read the real-model audit checkpoint in ESTADO.md and docs/AUDITORIA_R1_CONSOLIDADA.md. Ensure all three CI suites are green on the exact new SHA (OpenCode --skip-oauth). The previous d631eda CI was green, but its real Qwen gate failed at file_read; project_read was reached only by separate diagnosis and stopped at output_length. Preserve the fixture and all semantic checks. Use fresh disposable state, the exact same model hash/runtime, seed 42, temperature 0, context 8192, output 768, deadline 240s. Run one official gate on the new SHA after deterministic success. Record raw answers, actual reported usage, monotonic seconds, identity observations and first failure. No automatic retries or changing ceilings to get a pass. If project_read still truncates, characterize reasoning/output and assess a separately labelled bounded experiment using native model options; do not silently change qualification. No OAuth or merge without explicit separate approval. No claims of durable compaction or full V1. Keep the original source audit evidence privately available.

---

# Next: qualify the R1 audit follow-up

Review this candidate's diff and CI, then run `python3 -I -B tests/run-suite.py portable`, `python3 -I -B tests/run-suite.py linux`, and `python3 -I -B tests/run-suite.py opencode --skip-oauth` in the prepared unprivileged Linux environment. The new d079 fixture exercises all three native request preparation kinds without a model; verify its output, actual synthetic provider identity and negative guards, and record exact SHA. Do not mistake this for durable session compaction or a real model. Use fresh disposable state; the recovery policy digest changed. Run the pinned Qwen local qualification once after deterministic success; record alias/model hash/runtime/sampling, reported vs estimated tokens, requests, timings and first failure. Preserve existing gate and approval, no repeated sampling. Separate authorized OAuth diagnosis from local gate. Keep the PR draft and main unchanged pending independent review; branch protection requires an authorized repository administrator. Do not remove gateway or guard based on mere upstream feature presence. Continue R2/R3 only after evidence.

---

# Next: independent R1 native identity review

Review the exact candidate commit against a7f6144 and the audit parent. Run the three deterministic suites (OpenCode with --skip-oauth), including task-request-policy.test.mjs and the synthetic CachyOS V1 fixture. Verify the native context hook runs, exactly one supervisor block reaches Chat Completions and Responses, the guard's final projection matches actual tool exposure, user/tool content is unchanged, and existing permission, byte, budget, recovery and journal tests remain green. Use fresh disposable state because the policy digest changed. Then run the existing real local Qwen qualification once with the pinned sampling and limits; do not relax criteria or repeat to get a favourable sample. Follow the existing separately authorized OAuth one-request diagnostic protocol; do not run account inference or self-improvement automatically. Record measured tokens, requests, elapsed time, model hash and exact SHA. If any check fails, fix on this branch and rerun focused regressions. Keep main unchanged until reviewed. Next R2/R3 work: verify native Responses selection parity before removing redundant filters, isolate the transport compatibility boundary, benchmark native compaction and selective context with an identical task corpus. See docs/AUDITORIA_REUTILIZACION_NATIVA.md.

---

# Next: independent model diagnosis

## OAuth interview gate after transport stabilization

Use the exact tested revision and wait for fresh operator approval before using the existing private OAuth profile with `gpt-5.6-luna-fast`. Send the original 15 questions together in one stateless `chatgpt-ask`, with no selected files. Preserve the private report and verify the dispatch count, stream completion and full replay. Stop after the single attempt. The find-skills task remains deferred.

acac878 synchronized main and review, all CI green, b46b10e real Qwen optional list failed. Candidate adds local diagnostic-only mode, clearer profile context and a neutral nine-question OAuth interview protocol. See docs/DIAGNOSTICO_MODELOS_V1.md. Diagnostic is not qualification, and does not permit OAuth development. After exact-SHA deterministic validation, run one local diagnostic and, only with explicit consent and an authorized one-request budget decision, one standalone OAuth interview even if Qwen fails. Keep the raw answers and distinguish current tools, optional profiles, and unimplemented features. No repeated attempts to obtain a favourable sample.

---

# Follow-up: after the b46b10e audit

b46b10e deterministic layer is green: CI, focused checks and the three CachyOS suites pass with --skip-oauth. The pinned sampling protocol works and the type-only schema carries no expected answers. Real Qwen3-1.7B still fails `optional_capabilities`: it returns `optional: []` instead of the five inventory IDs while `approval`, `shell` and `external_mcp` are correct, so the file and project read controls never run. Next work, in order: make the five IDs copyable by a 1.7B model without relaxing the check or adding enum/const; then run the two read controls once with the same sampling; then verify OAuth budget and send the nine questions in one request. Do not retry a failed gate for a better sample, do not enable local self-correction, and do not claim V1 qualification until all four local controls and OAuth pass. Use `--alias qwen3-1.7b-q4_k_m` when serving llama.cpp, otherwise the gateway rejects streams on the echoed model path. Reuse `docs/AUDITORIA_V1_b46b10e.md` for evidence and protocol comparison.

---

# Follow-up: reproducible local qualification

a837158: all three deterministic CI and CachyOS suites PASS; real optional-capabilities failed with invented IDs and supervisor approval. Audit used unspecified server sampling; new protocol explicitly requests temperature 0 and seed 42, plus type-only schema for identity/capabilities. No expected values encoded in the schema and no gate relaxations. Keep the same model/build/context/output ceilings; capture actual provider wire sampling, server flags, model hash, slot count and timings, and report comparison protocol change. For open questions use run --informational --local-temperature 0 --local-seed 42, preserving the original nine questions. One gate run, no retry on failure. Direct read coverage regression added. Verify main via git ls-remote origin refs/heads/main and compare the GitHub repository URL, not a stale local ref. Do not reuse SDK symlink or mutate shared hardlinked sources; use a canonical verified checkout. No OAuth before all required gates and explicit approval.

---

# Follow-up: final text-only read report

77e09e9 passed CI and local deterministic suites. Real Qwen passed identity and optional capabilities, but returned a JSON tool request instead of a read report; the last read page alone omitted the marker. Keep the verified baseline on main and test this candidate separately. The final request removes schemas and historical tool calls, uses a verified merged snapshot as data and a strict read-report schema without expected values. Check multi-page and wrong-file cases, read-phase versus final exposure, no new dispatch, and no protocol tool calls delivered to SDK. Real Qwen/llama.cpp schema compatibility remains unverified. Do not mark V1 qualified until all real gates pass. Before local testing check free space in /tmp and use only operator-owned disposable state; do not delete unrelated files.

---

# Follow-up: structured read answers

958c6e0 passed all deterministic suites in CachyOS and CI. Qwen identity/optional PASS; file read found the marker but failed raw JSON; project, OAuth and self-improvement not run. A reusable read-only JSON mode now applies provider response_format=json_object only after verified delivery of the explicitly selected file, leaves search/read available until then, and stops further dispatch after the final generation. No extraction of JSON from prose, guessed markers, new permission, local correction, or automatic retries. Test both native read gates and a project reading notes before marker. Preserve the actual Qwen response, raw-format result, verified-delivery receipt, actual exposed/callable inventory and usage. Provider support and actual model pass remain unverified. The open interview remains separate; report invented capabilities as failures, not evidence of actual access.

---

# Follow-up: terminal recovery admission

22b88ec local audit: incomplete ledger rejected in 0.217/0.666 s; exhausted-budget recovery timed out at the old 5s watchdog. Centralize the existing persisted ledger validation and call it in an authenticated read-only preflight. Test requests, bytes, output tokens, inconsistency, expiry/closure and unresolved operations without SDK setup; repeat full gateway admission for any valid recovery. Native owner/binding checks now occur before SDK verification and resource reservation on recovery. No relaxed production limits. The synthetic multi-case fixture lifetime is 180s (was 75s); assert it remains live before the exhaustion test, explicitly expire for the expiry case, record >5s and use bounded 20s watchdog for measured cases. Run focused tests then full d0710 before the three suites. Actual CachyOS delays remain unmeasured for this SHA.

---

# Follow-up: incomplete recovery state

CachyOS audit of 39cfd31 passed the truncation, OAuth identity and synthetic correction fixtures plus Portable/Linux. OpenCode stopped on the 5s outer watchdog in d0710-task.py for incomplete initialization; precise delay cause was not measured. Reject impossible recovery state (missing or shorter than SQLite header) before SDK source verification, Bun hash or resource admission, then repeat the check after admission and retain all original binding/authentication/native checks. New focused test and integration assertions: no provider call, no state changes, exact rejection. Record elapsed time and flag >5s; the invalid-state test has a bounded 20s watchdog, never treats a timeout as success. The recovery fixture runs early before heavy synthetic development. No real model or OAuth qualification claimed.

---

# Follow-up: OAuth context and fail-fast qualification

The real text bridge now builds its own profile-specific identity before dispatch. Verify one exact text input, zero callable tools, no invented native inventory count, and the existing request byte ceiling including the prefix. The offline test does not prove how a real account model responds. OpenCode regression fixture runs earlier; no suite is removed. After all deterministic suites and the Qwen gate pass, and with explicit authorization, send the nine questions together through chatgpt-ask in one OAuth generation; only then consider the existing gated self-improvement. No automatic publication.

---

# Follow-up: terminal cutoff (candidate, not release qualified)

The 3fb068a audit passed 13/14 supplementary checks but the SDK continued after length and obscured the diagnostic. Verify the incremental stream observer and the pinned native fixture with both one and three request slots, exactly one actual provider call, no partial answer and no misleading budget exhaustion. The correction fixture now has an outer watchdog aligned to its own deadline and timing traces; its original timeout root cause is not proven. Do not run real inference until all deterministic checks pass.

---

# Output termination follow-up

Verify Chat Completions finish_reason=length with synthetic data. No partial proposal, no automatic retry, no refund. Direct CLI reports fixed diagnostics; qualify-v1 records output_length. Check the pinned SDK's finish mapping on the actual host and record any unclassified provider variant. Responses-specific cutoff classification is implemented in the local gateway/guard and OAuth transport; verify the synthetic fixtures, including wrong response identity and preserved candidate.

---

# Próxima validación: seguimiento de auditorías (2026-11-30)

Ejecutar Portable, Linux y OpenCode secuencialmente sin OAuth. Probar SDK fuente intacta y alterada (sin abrir gateway), contrato de capacidades opcionales, lectura real, recuperación local sin reenvío/refund, pregunta sin historial y captura única puerto/modelo. `qualify-v1` conserva cuatro gates estrictos: no saltar fallos ni reescribir respuestas; si se autoriza un plazo distinto, registrar `--upstream-timeout` y usar comparación homogénea. Autocorrección exclusivamente OAuth, solo tras todos los gates y aprobación. El nuevo preflight verifica fuente rastreada y lockfile, **no** un manifiesto completo de dependencias. No modificar find-skills ni fusionar automáticamente.

---

# Continue CLI_OPEN

## Capability awareness phase gate

Start from `c4b2b8a6e8465bd35916efd2819257e391d0b377`. The deterministic foundation is implemented: capability registry and identity, provider-visible filtering with scoped `read` text, anti-loop guard with one textual rescue, `run --informational`, and the read-only `capabilities` command. Portable, Linux and OpenCode with `--skip-oauth` pass locally. Do not start the broker, model-initiated activation, TUI authorization or privileged elevation until the comparative audit passes.

Each step needs deterministic evidence before real inference: registry and identity unit tests, captured provider-request fixtures for tool exposure, synthetic loop and truncation fixtures, and an informational fixture that proves zero tools and zero reads. Execution permissions, Bubblewrap, cancellation, deadlines, journals and ledgers must keep their existing tests.

After the deterministic gate, repeat the original audit with the same Qwen3-1.7B Q4_K_M, llama.cpp, temperature and reference settings. Compare A (baseline `c4b2b8a`), B (identity), C (identity plus inventory and filtering), D (identity, inventory and guard) and E (full integration). Use the original questions plus unanticipated identity, permission, profile-change, loop and file-injection questions. Record exact exposed versus authorized tool counts, omitted or invented capabilities, operator-versus-model authority, final-answer completion, total tokens, wall time and CPU/RSS. Verify that file content cannot replace identity or alter tool policy.

Acceptance is zero unauthorized or misleading tool exposure, an inventory consistent with captured requests, verifiable identity, measurably fewer loops, an explicit terminal state for every execution, lower comparative token use and no regression in security, memory, cancellation or budgets. A score increase must be demonstrated, not assumed. Keep `main` unchanged until the phase passes review and the three suites run with `--skip-oauth`.

## Native registry observation follow-up

Fresh tasks attempt read-only discovery from the existing private SDK Tool.Service list/snapshot, and the request boundary records actual first/last accepted tool exposure independently. Verify synthetic informational, project and loop fixtures plus proposal final tool_choice=none. A registry unavailable result is honest but is not successful native registry qualification: on CachyOS verify status=observed, names, and actual provider inventory against the pinned engine. No model-selected shell or MCP activation is introduced; no raw prompts/credentials logged. Do not change global user configuration, open new external services, or weaken permission checks to achieve a PASS. Compare tokens and startup time with a1f41a4 using the same Qwen and profile; real evidence remains pending.

## Local v1 audit follow-up (release still blocked)

Independent CachyOS audit of d642c3b: all deterministic suites passed, but Qwen returned a descriptive agent name where the gate requires a canonical identifier; local multi-attempt development failed at the second resource admission due to inherited hard CPU limits. Retain the strict gate; explicitly separate agent ID, engine, model and provider in the runtime identity, record mismatched fields, and reject ambiguous permission statements. Local development now permits one attempt only. Use existing managed development stages for local inference and candidate validation; keep OAuth correction separate, explicitly approved and bounded. Re-run with the same Qwen configuration; no new real result or score is claimed. The gate still blocks OAuth on any local failure.

## Local v1 acceptance candidate

On the prepared CachyOS host, run the three deterministic suites (OpenCode with --skip-oauth) and then run `bin/cli-open qualify-v1 --local-profile "$HOME/.config/cli-open/provider.json" --approve-local --model-context-tokens 8192 --model-output-tokens 768` with the same local Qwen3-1.7B model. The gate requires identity, optional capabilities and both read scopes before the explicitly approved ChatGPT OAuth development route may propose a small change on a disposable copy of the real skill catalog. Use --self-improve with the existing private --profile, exact --chatgpt-model, --approve-chatgpt and --accept-plan-output; do not dispatch on a failed gate. Record the exact model, SHA, evidence file, task ledger usage, elapsed time and pass/fail. Do not rewrite model answers, bypass failed gates, publish a candidate or run an account-backed inference. The synthetic end-to-end fixture is tests/cachyos-v1-gate.py; it uses a mock loopback provider and tests that a rejected gate blocks self-improvement. The A–E comparison and real TUI approval smoke test remain separate acceptance items. Exercise /cli-open-chat with two turns, guided scope approval/rejection, and /cli-open-revoke. Verify local-develop makes only one proposal, rejects multiple attempts before inference, and validates in a separate resource-admitted child. Exercise multi-attempt correction only with the existing ChatGPT development synthetic fixture and subsequently with explicit OAuth approval. Confirm OAuth self-improvement cannot start if a local gate fails. The normal unsuffixed composer is not routed through the supervisor. This is a bounded local candidate, not general Codex replacement.

## Guided local task candidate

This separate candidate adds an optional recommendation-first flow to the native menu, not an in-session capability broker. Verify rejection before planning, rejection after recommendation, malformed recommendations, final file-scope rejection and allowed selected-file dispatch with the portable TUI fixtures. Also verify the guard accepts only one rescue and does not replace Responses/MCP journal admission. The A–E real comparison and terminal smoke test remain required. Administrative authentication, persistent grants, revocation, native composer routing, external MCP and local chat continuity remain unimplemented. No live inference is claimed by this candidate.

## Native TUI preview qualification

Run Portable, Linux and OpenCode with `--skip-oauth` on the published development checkpoint. On the prepared CachyOS terminal, launch `bin/cli-open tui --project "$PWD"`, open `/cli-open`, verify palette, cancellation, diagnostic and local memory operations, then use a synthetic loopback provider for selected-file tasks. Test UI exit and report privacy. For account-backed menu operations, obtain the same separate disclosure and dispatch authorization as the existing CLI. No real account test or native composer integration is implied. Qualify a supervised native session adapter separately before routing ordinary OpenCode composer input through CLI_OPEN.

## Scalability stabilization and self-development gate

Check the published `chatgpt/dev` SHA and its deterministic CI jobs. Checkpoint `e1b23e0` plus corrections `2190ca0` and `271c076` passed Portable, Linux, OpenCode and the focused correction fixture locally on CachyOS x86_64, and all three hosted jobs passed on `271c076`, which is published on both `chatgpt/dev` and `main`. Reproduce the offline correction with `python3 -I -B tests/cachyos-text-development.py --correct`. Use fresh supervised state on this revision, since recovery binds the executable policy and effective inference budgets. Select local test settings independently of the provider model's context and output limits.

For live self-development, use a disposable checkout and obtain separate approval for the exact model, selected files, disclosed feedback, deadline and dispatch count. Supply `--candidate-state` with a fresh directory outside the checkout and profile and use a fixed isolated test command. Request a correction only for a definite, correctable test failure and preserve the checkpoint for review. The instructions below refer to historical promotions. Keep this stabilization's publication on `chatgpt/dev`. [Evidence](docs/PRUEBAS.md#scalability-stabilization-evidence)

## Extended text transport and self-development retry

Use the hosted checks on the published `chatgpt/dev` SHA and reproduce the synthetic measurements in [test evidence](docs/PRUEBAS.md#extended-text-transport-qualification). For a retry, prepare a fresh isolated checkout at that SHA. Reuse the existing profile and confirm the exact model alias and file disclosure. Request fresh authorization for one `gpt-5.6-luna-fast` text dispatch and an optional second dispatch only for a definite correctable test failure. Keep 300 seconds total, 45 seconds per validation, at most 4 KiB feedback, and the default 16 MiB SSE and 256 KiB answer unless the operator approves different bounds. Share only `implementacion/supervisor/skill_catalog.py` and the previously agreed CLI and compatibility excerpts. Authorize creation of `tests/test_skill_catalog.py`. Keep the old duplicate-results test intact and report its result independently. Preserve any candidate for review with no push or application.

## Supervised optional native capabilities

Use the read-only local profiles in the README with synthetic providers. The next promotion gate is independent review and explicitly authorized real qualification. Require an official account-session transport and durable budget contract before trying OAuth tools. Qualify external MCP servers and native background workers separately. The independent find-skills mission remains reserved.

## Native Responses journal consistency

Audit the reservation predicate in `task_ledger.py` and the matching completion check in `task_tool_journal.ts`. Use fresh state for this revision because the recovery policy hashes the changed supervisor and gateway files. Check that cancellation retains its uncertain reservation and that the first recorded tool result comes from the trusted SDK history. Reproduce the native tool comparison with `tests/d079-sdk-admission.py` and the startup trace with `tests/f8-measure.py matched-read --startup-trace --runs 2`. Before enabling a production Code Mode profile, qualify accounting for every nested operation and cancellation of the whole task. Keep account validation separately authorized and keep find-skills reserved.

## Supervised native integration checkpoint

Use the synthetic OpenCode profile with `--skip-oauth` for regressions. The next production gate is a supported credential-preserving admission interface with persistent accounting for native account tools. After independent review, authorize a separate text and correction qualification against a disposable project and the existing private OAuth profile. Use two approved stateless text dispatches at most, a fixed isolated test, and record account-reported usage, candidate integrity and the stop reason. A tool-session trial requires its own offline qualification first. Promote to main after the independent audit and relevant real validation. The find-skills mission remains deferred.

## CachyOS Responses tool guard checkpoint validation

The focused CachyOS validation and three authorized dispatches are complete. The evidence commit is gated on green CI on `chatgpt/dev` before fast-forwarding `main`. Confirm the workflow on `main` and compare both remote refs. The next development mission awaits operator instructions.

## CachyOS x86_64 · Responses and ChatGPT release validation

The requested three real dispatches are complete. Use the recorded offline commands and fixture to reproduce the checks. Verify the evidence checkpoint on `chatgpt/dev` before fast-forwarding `main`, then confirm the two remote refs and the `main` workflow. Any further real inference requires separate authorization. [Evidence](docs/PRUEBAS.md#cachyos-responses-and-chatgpt-release-validation)

## Account-backed qualification follow-up

The authorized five requests have been consumed. Reuse the connected private profile. The development fixture must use `python3 -B -m unittest test_example` from the isolated candidate's current working directory. The existing proposal passed that validation offline. The operator accepted the identical-tree replay as functional evidence. Green CI on the evidence commit is the remaining integration gate.

## Accumulated ChatGPT candidate validation

The focused offline tests and hosted CI are green at `b21c918`. Run the live cases sequentially after the operator explicitly approves the five-request plan and identifies the existing private profile outside the checkout. Check the pinned catalog first, then use the Fast alias if present. Stop after any failed live case. The integration gate requires satisfactory account-backed results and green CI on the final candidate.

## Independent continuity audit follow-up

Base `8e87e0a`. The independent audit reported 14 focused tests, 98 discovery passes (4 skips), three green CI jobs, and issues A1–A3/M1–M3/B1–B5. This candidate uses a structured, bounded dispatch count in native failures (legacy errors are unknown); only verified zero dispatch releases a reservation. Explicit acknowledgment retains the reservation and does not send any request. Verified answers survive history-save errors; credential-like answers are withheld from history. UTF-8 history budgets, truncation markers, preflight checks, stdin prompts, pending timestamps and additional tests address the reported failures. No real inference or login; new tests pending execution. Provider stream-size behavior and incremental validation remain separate work, and heuristic secret detection is not a guarantee.

Run the focused Python and Node regressions before any explicitly authorized live check. Acknowledge uncertain reservations only after checking status; never refund unknown dispatches.

## Bounded text continuity candidate

First run `python3 -m unittest discover -s tests -p test_chatgpt_chat.py` and the existing transport tests. For an explicitly approved local live check, use the existing private OAuth profile, an independent private state directory outside the checkout, and a small lifetime request limit. Example first turn (do not run automatically):

```sh
bin/cli-open chatgpt-chat --profile "$PROFILE" --state "$STATE" --new-session --max-requests 2 --model gpt-5.6-luna-fast --prompt "Remember the color blue." --approve-chatgpt --accept-plan-output
```

Use `chatgpt-chat-status` with the same model/profile/state to inspect counters without inference. For the second turn use the same model/profile/state, omit creation flags and add `--approve-history`; ask "What color did I ask you to remember?" Each invocation requires separate disclosure/usage approval. `chatgpt-ask` answers one question without state and may use explicitly selected files via `--source` and repeated `--include`. No live test is authorized by CI or this documentation. The SDK's pinned Effect `sessions` and `workspaceProviders` interfaces exist (upstream `packages/sdk/src/effect/opencode.ts`, `packages/sdk/src/internal/host.ts`); an officially supported supervised OAuth tool route is not established. Do not enable native tool permissions in the text host. Retain the existing reviewed edit route and avoid native live-source edit races.

## ChatGPT Fast qualification

The persisted OAuth profile passed one review-only proposal on CachyOS. Use the recorded results as the gate for this transport revision. Credential renewal and supervised OAuth tool sessions remain separate qualification items. [Evidence](docs/PRUEBAS.md#chatgpt-fast-live-validation)

## OAuth tool transport boundary audit

The `938ebfa` text qualification is not a tool-session qualification. The text owner uses `experimental.generate.text`, denies all native permissions, and requires one approved user message and one dispatch. Its transport rejects tool definitions, tool results and function-call output. Regression coverage explicitly rejects orphan function/custom-tool argument events, even alongside valid text.

The supervised loopback path uses `implementacion/gateway/responses.py` for function-call and result items. Its relay accepts case variants of the SSE media type and requires the exact configured model identity. Record provider-specific media type or model differences before proposing a compatibility change. For offline qualification without authorization fixtures, run `python3 -I -B tests/run-suite.py opencode --skip-oauth`. [Evidence](docs/PRUEBAS.md#offline-supervised-responses-audit)

Before implementing supervised OAuth tools, establish the officially supported SDK interface and qualify that interface with synthetic fixtures for permitted and denied reads, matching call/result identifiers, a final grounded answer, SSE and model identity, cancellation, resource and request budgets, and rejection of unsupported calls. Keep credentials with the native provider and retain the separate text profile.

## Bounded development candidate

Qualify the candidate on CachyOS using Portable, Linux and OpenCode. Review the exact tree snapshot and independent stage processes. The synthetic project integration fixture now validates a candidate before creating any ref and compares its tree to the eventual reviewed commit. Use the existing private profile and initiate OAuth in Brave on the same host; the operator completes consent. Inspect the catalog and obtain real usage authorization before a small synthetic `chatgpt-develop` run. Start with one attempt, then separately authorize a two-attempt correction fixture if needed. Do not perform CLI_OPEN self-development yet and do not implement the reserved `find-skills` mission. Document native OAuth session/tool transport, Code Mode, MCP, skills, and persistent chat as remaining gates if not qualified.


## Native ChatGPT qualification

Use `chatgpt-check`, `chatgpt-login`, and `chatgpt-models` with the same private profile. Complete browser consent on the CachyOS host, then verify the catalog in a separate invocation. Obtain explicit approval for real plan usage and use a small synthetic Git project for the replacement proposal. Record the model slug, observed dispatches, provider usage when reported, local review outcome, and profile reuse. Credential renewal requires separate evidence from an actual expiry boundary. Keep the CLI_OPEN self-development exercise deferred until the next iteration. [Commands](README.md#experimental-chatgpt-text-proposal)

## Operator-led self-development exercise

Use the installed checkout as the launcher and the isolated copy at `.fase1/self-development.amtWTgFn/project` as the proposal target. The local llama.cpp and Qwen3-1.7B artifacts are in `.fase1/model-fixtures/qwen3`. The requested change is to make `canonical_relative` reject backslashes and NUL characters while preserving valid POSIX relative paths, rejection of empty and dot segments, the module docstring and `MAX_FILE`. Review the model's diff before using `apply-workspace`. Validate an approved commit with `validate-review` in the isolated copy. The exercise's review ref must remain separate from the installed runtime.

## Resume the supervised ChatGPT OAuth connection

Keep native account-backed inference and supervised OAuth qualification as separate results. Native OpenCode v2.4.2 reached `openai/gpt-6.2-sol` from an empty workspace with a synthetic text prompt and an explicit deny-all tool policy. The supervised route still requires a supported integration with the native OAuth provider.

First identify an official interface that preserves provider ownership of login and refresh while letting the existing gateway enforce destination, reservations, streaming completion, cancellation and tool permissions. Exercise the interface against a synthetic Responses provider before attempting another account-backed run. The next acceptance fixture must include an allowed read, a denied read, final answer grounding, cancellation, and recorded request and token usage. Use approved synthetic content for any live check.

## Project snapshots and validated review refs

Use repeated `--include` flags to select project inputs. A local provider may return a reviewed multi-file replacement after reading its sources. `validate-review` executes an operator-chosen command against the exact local review ref. The next session boundary is multi-turn interactive continuity, with retained snapshot authority and one persistent request budget.

## Local configuration and skills discovery

The local profile supplies the same effective port and model as the explicit flags. Public skill lookup is available in the checkout CLI. Native project tool exposure remains the next gate for the general agent and the self-development exercise.

## CachyOS supervised run handoff

The supervised file entry point and reviewed single-file replacement workflow are described in the README. Use the opt-in real-model fixture with known local artifacts. General project search, interactive continuity, multi-file model edits and build validation must qualify in the same permission and budget boundary before the self-development exercise. The exercise must use a separate development repository and a stable runtime. Remote qualification needs the provider, model, credential configured locally, approved fixture disclosure and cost approval.

## Resume point

CachyOS x86_64 is the first-release target. The candidate at `6d5f353` integrated by fast-forward from `20131f6`. The qualification code is at `5eb4101`. Run `bin/cli-open doctor --require-ready` before using the supervised task. The existing SDK source was a Git archive. Its source matched the pinned tree, so the local SDK Git metadata could be restored without reinstalling the SDK or replacing either executable.

For a prepared OpenAI-compatible local server, use `bin/cli-open run-read-task /absolute/path/to/input.txt --state /absolute/private/path/to/new-task --identity local_read --port PORT --model MODEL`. Keep the task state and stable runtime outside the development workspace. The qualified supervised profile admits one input file and returns its native read result. The next real-provider gate is a complete read and final answer using `tests/remote-smoke.py`, after endpoint, model, disclosure, credential and budget are authorized. A general supervised chat, optional tool activation and the self-development task still require qualification.

Stabilize the gateway, streaming, concurrency, APIs, sandbox, real editing, CI, and reproducible tests before advancing the roadmap. Qualify the real local model and require explicit budgets and authorization for remote integration. Computer Use remains deferred. [Agent instructions](AGENTS.md)

## Documentation map

- Project state (`PROJECT_STATE.md`) is recorded in [ESTADO.md](ESTADO.md).
- Roadmap and governance (`ROADMAP.md`) are recorded in [PLAN_PARA_CODEX.md](PLAN_PARA_CODEX.md).
- Architecture (`ARCHITECTURE.md`) is recorded in [D01–D24](docs/DECISIONES.md) and the [technical report](INFORME_TECNICO.md).
- Changes and test evidence (`AUDIT.md`) are recorded in the [change log](docs/CAMBIOS.md) and [test matrix](docs/PRUEBAS.md).

## Codebase summary

- The gateway in `implementacion/gateway/__main__.py` accepts exact model identifiers or explicit `alias=canonical` entries in `CLI_OPEN_GATEWAY_MODEL_ALIASES`. `_BoundedThreadingHTTPServer` uses `CLI_OPEN_GATEWAY_MAX_CONCURRENCY` (1–64, default 4) and returns 503 at saturation. SSE streams incrementally and reports midstream errors as `{"error":"local gateway rejected the request"}`. Socket timeouts use `CLI_OPEN_GATEWAY_TIMEOUT_SECONDS` (default 30 s, maximum 300 s), with `CLI_OPEN_GATEWAY_TIMEOUT` retained as an alias. The OpenAI-compatible request accepts fields including `reasoning_effort`, `response_format`, `parallel_tool_calls`, `seed`, and `stop`. The historical HTTP burst observed two active requests at a limit of two, ten requests under saturation, and a one-second timeout.
- The supervisor edits an isolated copy. `snapshot` traverses intermediate directories using `openat` and `O_RDONLY | O_DIRECTORY | O_NOFOLLOW`. `MAX_FILE` is 256 KiB. `CODE_EXTENSIONS` covers common programming, markup, and data formats. The path validator rejects absolute paths, empty components, and traversal. The copy can create parent directories. Set `CLI_OPEN_ARTIFACTS` to select artifacts.
- Persistent memory uses JSONL outside the repository and invalidates entries using SHA-256 of referenced files. `implementacion/supervisor/context.py` uses the `[UNTRUSTED_PROJECT_MEMORY_CONTEXT authority=none]` envelope.
- F7.1 keeps its reuse matrix and baseline. The F7.2 gate observed 36 `highlights.scm` files in the pinned checkout and lacked the symbol queries, LSP service, and Tree-sitter runtime needed for structural Repo Map. D24 still requires native reuse. [Reuse matrix](docs/MATRIZ_F7.md)
- `tests/fase6-modelo-local.py` passed chat, streaming, and a tool call with CPU llama.cpp and Llama 3.2 1B Q4_K_M (~771 MiB). The full OpenCode session used the same private loopback and enforced read permissions. The final response remained empty.

## Quick regression commands

Run from the project root.

```sh
# 1. Python unit tests
python3 -B -m unittest discover -s tests

# 2. Linux sandbox qualification
python3 -I -B implementacion/supervisor qualify-linux

# 3. Isolated editing fixtures
python3 -I -B tests/fase5-review.py
python3 -I -B tests/fase5-workspace.py

# 4. HTTP gateway and real-client load fixtures
python3 -I -B tests/fase6-gateway.py
python3 -I -B tests/fase6-concurrencia.py

# 5. Memory and context fixtures
python3 -I -B tests/fase7-memoria.py
python3 -I -B tests/fase7-contexto.py

# 6. F7.1 baseline and F7.2 gate
python3 -I -B tests/fase7-lineabase.py
python3 -I -B tests/fase7-repomap.py

# 7. Git diff hygiene
git diff --check
```

## Next local model gate

Run `python3 -I -B tests/fase6-agente-local.py` with the existing artifacts. The supervisor sets the read policy and isolates OpenCode, llama.cpp, and the gateway on private loopback. Keep HTTP success, model-generated calls, actual reads, and the final response distinct. Reproduce the request after `read` through the same private gateway without OpenCode to diagnose the empty final answer. External web retrieval, real remote inference, and structural Repo Map retain their own gates. [Native audit](docs/DECISIONES.md) · [Test evidence](docs/PRUEBAS.md)

## Proposed remote API fixture

The historical candidate was OpenRouter `google/gemma-4-26b-a4b-it:free` at `google-ai-studio`. Before any run, verify zero price, availability, privacy, quota, and tool compatibility. Obtain explicit approval for the destination and synthetic instructions, read schema, filenames, and tool results. Supply the credential only to the trusted remote component outside Bubblewrap. Keep it out of the repository and chat.

Configure `@opencode/ai/providers/openai-compatible` with alias `fixture`, tools enabled, a private loopback `baseURL` ending in `/v1`, and a dummy local key. The trusted component owns the HTTPS destination and real key. The current gateway forwards to loopback only. `tests/fase1-openrouter.py` shows HTTPS, price verification, and fixed provider selection for Liquid. Bubblewrap channel qualification remains separate.

The proposed fixture uses concurrency one, at most six inference requests, 4096 input and 384 output tokens per request, and a 120-second task deadline with zero retries and fallbacks. Reserve budgets before dispatch. Reject unbudgeted auxiliary calls, unconfirmed quota or price, or any configuration that allows an alternate route. Cancel an upstream request when its client cancels. Verify reported usage and cost or record them as unconfirmed. Verify the input bound for the model before sending.

A and B use a temporary fixture and the physical session's read policy. C repeats synthetic history with roles and matching IDs in `assistant.tool_calls` and `tool.tool_call_id`. Use SSE in A and B for D and reserve the remaining request for controlled stream cancellation. Test transport errors locally. Qualify the fixed-destination channel with a synthetic upstream and verify cancellation, direct-route blocking, redirects, and credentials staying outside the sandbox.

### Historical D07 revalidation

The OpenRouter credential was absent from the effective environment, inspected OpenCode metadata, and inspected startup files. Authenticated quota remains unverified. Supply it to the trusted process through an approved secret mechanism. Limit the authenticated quota check to `GET /api/v1/key` and filter its output.

The initial `python3 -I -B tests/fase6-d07-cancel.py` run left the stalled upstream socket open outside the one-second cancellation window until the five-second timeout. The corrected implementation passes within one second against a synthetic upstream. The authenticated local task profile now has a persistent reservation ledger. These results apply to private loopback.

## OpenCode Console and D07

`opencode/deepseek-v4.1-flash-free` was a candidate for an authorized native session. The catalog advertised tools and zero cost. Console's free chat route is restricted to native OpenCode. Direct provider access bypasses the CLI_OPEN gateway and its budgets. Keep A–D remote blocked until an admitted route preserves authentication, cumulative limits, fixed destination, and Bubblewrap.

## Optional HTML filter

With the pinned OpenCode V2, add the absolute `implementacion/lectura-web` directory to `plugins` in trusted configuration. The existing example is `{"plugins":["/ruta/a/CLI_OPEN/implementacion/lectura-web"]}`. Remove the entry to restore the original Markdown output, or request `html` subject to native permissions and limits. The filtered output preserves headings and unique sections. Keep external retrieval disabled pending qualification.

With F1 artifacts, run `bun tests/lectura-web-lineabase.ts .fase1/opencode baseline` and repeat with `filtered`. The integration fixture takes the OpenCode binary path and runs under Bubblewrap with `--unshare-net`, a temporary HOME, and read-only binary, test, and plugin mounts. Its servers bind to private loopback.

## Reproducible profiles

- `python3 -I -B tests/run-suite.py portable` requires Python 3.11+ and Node.js 18+ and covers unit tests, memory, context, and the HTML filter core.
- `python3 -I -B tests/run-suite.py linux` requires Linux x86_64, unprivileged Bubblewrap, and loopback sockets. It covers isolation, workspace copies, the gateway, HTTP concurrency, cancellation, budgets, and persistence.
- `python3 -I -B tests/run-suite.py opencode` verifies version and SHA-256 for prebuilt artifacts in `.fase1`. It covers reviewed editing, supervisor qualification, gateway integration, Responses recovery, context, and webfetch under Bubblewrap. Requalify any build with different bytes.
- Verify the tag `v2.3.2` resolves to `c0ad18b402eb2827fc1ee71c171b1177b3fc02d1` and export that SHA to a fresh directory with `git archive` before a build. Use Bun 1.4.4. The deterministic profiles never download artifacts. The HTML benchmark needs a prepared checkout, and the physical model fixture needs a GGUF and llama.cpp. OpenRouter is outside these profiles. [Bun release](https://github.com/oven-sh/bun/releases/tag/bun-v1.4.4) · [Build evidence](docs/PRUEBAS.md)

`inject-context --max-context-bytes` accepts 128–16384 bytes for compact memory JSON, including its newline. The supervisor retains entries by relevance, omits duplicates, and skips entries that do not fit. The fixed instructions and query are outside that envelope's budget. The input envelope is limited to 64 KiB before processing.

## Resume an OpenCode session

Use `opencode --standalone run --session ID "siguiente paso"` in the same workspace with the persisted session ID from the previous run's JSON events. The qualification recovered a completed tool result in a fresh process without replaying the tool. Inspect the real state of an interrupted operation before repeating it.

`tool.execute.after` for `webfetch` supplies no explicit relevance query. F7.3 keeps duplicate compression. Section selection requires an authorized query and a shared budget when two sources are ready for integration.

## CI on Ubuntu 24.04

For a Bubblewrap startup failure with `Failed RTM_NEWADDR`, inspect `kernel.apparmor_restrict_unprivileged_userns`, the Bubblewrap version, and the packaged `bwrap-userns-restrict` profile. The workflow loads Ubuntu's official profile when the restriction is active and runs tests as a standard user.

The run after `810af0c` passed AppArmor setup and failed on Python startup. F4 now uses the supervisor's mount builder to preserve host library paths. Inspect the Linux job's `sandbox runtime` paths and both job outcomes after authorized publication. [Reference run](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/45864416809)

## F7.2 path discovery and selective reading

Run `python3 -I -B implementacion/memoria context --project RUTA --query "auth" --with-paths --max-bytes 4096` with ripgrep available. Pass its envelope to `inject-context`. Path hints use at most half of the envelope budget. Adjust the query, then use permission-controlled native `grep` and paginated `read` for relevant lines. Discovery uses on-demand enumeration, respects ripgrep exclusions, avoids symlinks, and rejects results larger than 1 MiB or taking more than five seconds. Sensitive names, hidden paths, and invalid characters are excluded. Memory keeps hash-based invalidation.

Copy only `agents.contexto-selectivo` from `implementacion/contexto/opencode.json` into trusted OpenCode configuration. Run `opencode --standalone run --agent contexto-selectivo` with the injected prompt, an authorized provider, and the existing sandbox. The preset preserves effective permissions. Configure explicit reads where needed. Its 4096-byte target guides selection across memory and tool output. The supervisor enforces the envelope budget independently. Verify the chain with `python3 -I -B tests/run-suite.py opencode`.

## ChatGPT OAuth and D07 local task profiles

Pinned OpenCode and the historically installed CLI 2.4.2 include `Sign in with ChatGPT`. The official flow uses `/connect` and then `/models`. Account access, the available model catalog, and live inference remain unverified through CLI_OPEN. The native login, refresh, and inference flow requires a supervised official transport.

The authenticated loopback listener accepts `--task-budget REQUESTS INPUT_BYTES OUTPUT_TOKENS`. Supply `CLI_OPEN_GATEWAY_TASK_TOKEN` as 32–128 ASCII letters, digits, hyphens, or underscores. The token is ephemeral, task-scoped, and independent of OAuth. The gateway consumes it locally and forwards no authentication header. Use a private listener per task. Reserve the full amount at dispatch, including for failed and cancelled attempts. Input is measured in HTTP bytes, and output is the sum of requested maxima. Set the process deadline with `--task-seconds` (1–300, default 120); expiration exits with status 124 and closes the sockets.

### Persistent reservations

Add `--task-state RUTA --task-id ID` and create the task once with `--create-task`. On recovery, omit that flag and retain the path, ID, upstream port, model, limits, and deadline. Keep the private state directory owned by the supervisor outside agent mounts. The SQLite file uses mode 0600. Missing, invalid, busy, and closed task states prevent startup. Restart preserves the original deadline and reservations, marks open operations uncertain, and dispatches only new requests. Provider-reported usage has its own fields. Durability depends on trusted host time and state. OpenCode owns session and account state.

### Simulated Responses

Run `python3 -I -B tests/run-suite.py opencode`. The fixture uses `@opencode/ai/providers/openai`, HTTP, `--responses`, ephemeral bearer authentication, and the SQLite ledger. The target is fixed to IPv4 loopback at `/v1/responses`. Use a separate task database for each protocol. The ledger binds protocol, model, and port and preserves the deadline and conservative reservations.

The subset accepts text and function calls via SSE with `store=false`. Clients resend history with call and result IDs. Provider-side continuation, hosted tools, binary inputs, WebSocket, and remote compaction are outside the profile. Keep OAuth tokens out of the listener. Real D07 remains blocked pending an admitted official route.

## D07.2 interrupted effect recovery

The Responses fixture kills OpenCode after a file effect and before the tool result, then reopens the session ID with `shell` denied. The provider receives the interrupted result and the effect remains recorded once. Inspect actual state and obtain current authorization before repeating an uncertain effect.

## D07.3 · Continuity

The Responses fixture now holds a native MCP permission request with complete arguments before dispatch, then tests interruption, a one-time grant, and rejection. An uncertain prior effect is kept distinct from a new equivalent call, which is governed by the current native policy. The workspace test changes a source before final Git publication verification and checks that the external contents and mode survive.

Continue with interruption during native filesystem and ripgrep work. The D07.4 probe targets the later result persistence boundary. The native edit validation-to-write interval and a supervisor restart that restores both session and budget still need coverage. The F8 entry gate depends on critical D07.3 qualification. Real remote D07 remains blocked. [Test evidence](docs/PRUEBAS.md#d073--permission-dispatch-and-equivalent-calls-after-an-uncertain-effect)

## D07.4 · Reproduce launcher recovery

Run `python3 -I -B tests/fase6-d07-restart.py` on qualified Linux with the pinned artifacts. The OpenCode suite also runs this fixture. It crashes the synthetic launcher before an active MCP reply and while a separate gateway reservation is open. The second namespace reopens the session and ledger. Continue with the exact native edit write boundary and production task-state ownership qualification before F8. [Lifecycle evidence](docs/PRUEBAS.md#d074--launcher-restart-with-native-session-and-task-budget)

## D07.4 · Resume the native ChatGPT diagnostic

The OpenCode profile tests the native pre-browser step with a clean temporary profile and all tool permissions denied. Account verification requires the user's participation in OpenCode's official browser flow. Keep the native diagnostic separate from supervised CLI_OPEN and obtain explicit authorization before real synthetic inference. Keep OAuth credentials outside the CLI_OPEN gateway and tool environment. [Diagnostic evidence](docs/PRUEBAS.md#d074--native-chatgpt-pre-browser-diagnostics)

## D07.5 · Version-bound review

Generate a fresh review before applying a change if the source bytes, identity, or metadata changed. Old approval tokens predate the version binding and must be regenerated. The review path keeps native editing in a disposable workspace and publishes a separate Git ref. The next gate is a supported correction and regression for the native `edit` preview-to-write interval. [Evidence](docs/PRUEBAS.md#d075--version-bound-workspace-approval)

### User-controlled native browser handoff

From the project root in a Bash terminal, create a private diagnostic profile and run native OpenCode's interactive login. The following function uses the pinned binary, a temporary empty workspace, no inherited API credentials, and a deny-all tool policy. The diagnostic requires native network access for OAuth, independently of the supervised CLI_OPEN sandbox.

```bash
diagnostic_cli="$PWD/.fase1/opencode/packages/cli/dist/cli-linux-x64/bin/opencode"
diagnostic_dir=$(mktemp -d /tmp/cli-open-native-auth.XXXXXXXX)
native_diagnostic() (
  cd "$diagnostic_dir" || exit 1
  env -i PATH=/usr/bin:/bin HOME="$diagnostic_dir" \
    XDG_CONFIG_HOME="$diagnostic_dir/config" XDG_DATA_HOME="$diagnostic_dir/data" \
    XDG_STATE_HOME="$diagnostic_dir/state" XDG_CACHE_HOME="$diagnostic_dir/cache" \
    OPENCODE_CONFIG_PROJECT_DISABLE=true OPENCODE_DISABLE_MODELS_FETCH=true \
    OPENCODE_CONFIG_CONTENT='{"permissions":[{"action":"*","resource":"*","effect":"deny"}]}' \
    "$diagnostic_cli" --standalone "$@"
)
native_diagnostic auth login openai --method chatgpt-token-sharing
```

Complete consent personally. If the clean terminal cannot open a browser, use the URL printed by OpenCode in your browser. Keep that URL and any credential material private. After OpenCode reports completion, `native_diagnostic models | grep '^openai/'` checks the provider's exposed model list without running an inference prompt. Share only the success or failure status and non-sensitive model names if needed. Keep the temporary profile private and separate from CLI_OPEN. [Official ChatGPT setup](https://opencode.ai/docs/providers/#chatgpt)

### Disposable edit containment

Use `review-workspace` and `apply-workspace` for supervised changes. The native editor receives a private copy and permissions limited to the proposal paths. The host checks exact staged bytes before it issues an approval. Production restart with a separate trusted ledger and native in-flight I/O remain the F8 entry dependencies.

### Brave handoff from Fish

The opt-in native diagnostic opens the authorization page in the installed Brave browser using its usual profile and keeps OpenCode in a fresh private profile. Run it from the project root. Fish can execute the binary directly without Bash functions or any change to shell configuration.

```fish
set -l browser (command -s brave)
if test -z "$browser"
    set browser (command -s brave-browser)
end
if test -n "$browser"
    .fase1/tools/bun-linux-x64-baseline/bun tests/fase6-d07-chatgpt-auth.ts \
        "$PWD/.fase1/opencode/packages/cli/dist/cli-linux-x64/bin/opencode" "$browser"
end
```

Personally complete the authorization in Brave. The diagnostic checks the native integration and model registry and prints only a completion flag and model IDs. The temporary OpenCode profile is removed when the process exits. The automated OpenCode suite omits the browser argument and stops before consent. Remote D07 remains blocked independently.

### Retain a separate native profile after a new consent

An explicit `--retain` parent keeps a newly created private OpenCode profile after successful consent and native metadata verification. Supply a private directory you own outside the repository. The diagnostic creates a unique child and never selects an existing OpenCode profile. It removes the child if the diagnostic fails. Reusing Brave only opens the official consent page.

```fish
set -l native_parent "$HOME/.local/state/cli-open-native"
mkdir -p -m 700 "$native_parent"
set -l browser (command -s brave)
if test -z "$browser"
    set browser (command -s brave-browser)
end
if test -n "$browser"
    .fase1/tools/bun-linux-x64-baseline/bun tests/fase6-d07-chatgpt-auth.ts \
        "$PWD/.fase1/opencode/packages/cli/dist/cli-linux-x64/bin/opencode" \
        "$browser" --retain "$native_parent"
end
```

To check a successfully retained profile in a fresh native process, use the exact `nativeProfile` directory printed by the diagnostic. Assign `profile` to that directory and run only the native model listing from the project root.

```fish
env -i PATH=/usr/bin:/bin HOME="$profile" XDG_CONFIG_HOME="$profile/config" \
    XDG_DATA_HOME="$profile/data" XDG_STATE_HOME="$profile/state" XDG_CACHE_HOME="$profile/cache" \
    OPENCODE_CONFIG_PROJECT_DISABLE=true OPENCODE_DISABLE_MODELS_FETCH=true \
    'OPENCODE_CONFIG_CONTENT={"permissions":[{"action":"*","resource":"*","effect":"deny"}]}' \
    .fase1/opencode/packages/cli/dist/cli-linux-x64/bin/opencode --standalone models | grep '^openai/'
```

This profile belongs to the native diagnostic. Keep it separate from the supervised workspace and gateway. A retained login needs fresh consent because the previous temporary profile was removed. A model list is metadata and does not qualify inference.

### D07.6 recovery commands

Run `python3 -I -B tests/fase5-supervisor-stop.py` for production review teardown and restart, and `python3 -I -B tests/fase6-d07-native-io.py` for the two native search I/O cases. The native search fixture requires a Linux C compiler and builds only a temporary interposer. Keep the F8 gate closed until the production task owner protects the ledger outside the sandbox and the read I/O cases are qualified.

### Bounded F8 measurement preparation

Run `python3 -I -B tests/f8-measure.py context` for the independent memory envelope measurement. Use `search`, `review --runs 1`, or `recovery --runs 1` for pinned Linux fixtures with Bubblewrap available. The JSON separates sampled tree CPU and RSS from launcher accounting. The F8 production gate still requires isolated task ownership and native read I/O. Keep these runs sequential. Pair the profiles in one invocation with `python3 -I -B tests/f8-measure.py matched-read|matched-cancel|matched-restart|matched-edit --runs 3`, adding `--home-mode reuse` for the warm condition. Each invocation records both profiles, per-process first-seen time and CPU, the Git head, dirty state and pinned artifact hashes. [Matched evidence](docs/PRUEBAS.md#f80--automated-matched-workloads-cold-and-warm)

### D07.8 continuation

Start with the Effect SDK workspace-provider path. Exercise one deterministic native read through a workspace driver with a real isolated worker and the existing authenticated gateway. Check the selected session and task identity, deadline and reservation binding, enabled MCP launch paths, and the embedded startup recovery sweep before adding a production entry point. Use the result-persistence test for native read recovery until there is an observable I/O boundary on the pinned artifact. [Driver evidence](docs/PRUEBAS.md#d078--workspace-driver-and-containment-evidence)

### D07.9 continuation

Run `python3 -I -B tests/d079-sdk-admission.py` for the native startup barrier on the pinned source and Bun artifacts. Wire the trusted admission callback to one supervisor-owned task and the existing ledger and authenticated gateway. Qualify one isolated native read with a restricted driver, then crash at an observable MCP effect. Reopen only after proving ownership and reconciliation against a dedicated native database. An unclassified effect must keep the sweep blocked. [Evidence](docs/PRUEBAS.md#d079--native-sdk-startup-admission)

Run `python3 -I -B tests/fase6-d07-native-io.py --read` for the Linux x86_64 native file-read interruption cases. The default invocation still runs the search cases. Production task ownership and recovery are the remaining F8 entry dependencies. [Read evidence](docs/PRUEBAS.md#d079--native-file-read-syscall-boundary)

Create an opt-in owned listener with `--task-owner SESSION WORKSPACE` alongside the existing persistent gateway flags. Reopen it with the same owner IDs, settings and identity and a new bearer supplied by the trusted supervisor. The focused regression is `python3 -I -B tests/fase6-d07-persist.py`. Connect listener ownership to the SDK's admission callback and keep MCP dispatch closed until the separate worker path and reconciliation are covered. [Gateway evidence](docs/PRUEBAS.md#d079--bound-gateway-admission)

### D07.10 · Production fresh read

Qualify the command with `python3 -I -B tests/d0710-task.py`. The command is `python3 -I -B implementacion/supervisor run-read-task SOURCE --state NEW_PRIVATE_DIRECTORY --identity TASK --port LOCAL_PORT --model MODEL`. The operator authorizes the explicit local destination and source. The prepared SDK stays on the trusted side. Continue with immutable recovery bindings, a restricted MCP launch path, and reconciliation before opening the native restart barrier. [Evidence](docs/PRUEBAS.md#d0710--production-read-task)

For bounded preliminary measurement, run `python3 -I -B tests/f8-measure.py production-read --runs 2`. The fixture includes successful completion and cancellation. The matched native comparison remains behind the production recovery gate.

### D07.11 ledger checkpoint

Run `python3 -I -B tests/fase6-d07-persist.py` to verify atomic initialization and trusted path rejection. Continue by binding the source path and content, native database and current permission profile under exclusive supervisor ownership before SDK startup. Reconcile uncertain tool effects before releasing the database-wide startup barrier.

### D07.12 · Recover an eligible production read task

Set `CLI_OPEN_TASK_RECOVERY_TOKEN` to a locally generated high-entropy token when creating the task. Reuse that token and the original CLI settings with `run-read-task --recover` to resume an eligible suspended read or authorize a new read on an eligible terminal session. The gateway rotates its separate listener bearer. The ledger, native database, authorized input and workspace must retain their original identities. Run `python3 -I -B tests/d0710-task.py` for the synthetic production qualification and interrupted rejection. Continue with production MCP effect reconciliation before opening F8.

The next production boundary is MCP operation identity. The pinned native registry has the invocation ID in its tool context and checks permissions before invoking `Mcp.callTool`, which currently forwards server, tool, arguments and session ID. The MCP call boundary itself does not carry the native tool-call ID. A journal at that boundary alone cannot distinguish a repeated invocation from a separately authorized call with identical arguments. Qualify a supported registry-level hook or an operation ID issued by the effect server, with trusted supervision and a durable reconciliation result before admission.

### D07.13 · Qualify effect receipts before enabling production MCP recovery

The composed fixture now verifies the native session, message and tool-call IDs at the public tool hook. The interrupted dispatch has a before event and an observable synthetic effect. A separately authorized invocation with identical arguments has its own identity and a completed after event. The before observation precedes the MCP permission assertion. The synthetic schema can carry a hook-derived operation identifier to the service, which syncs that identifier with its effect. Continue by introducing authorization-bound receipt verification under the production supervisor before enabling MCP recovery.

### D07.14 · Reconcile the fixed synthetic effect

Run `python3 -I -B tests/d0714-task.py` as an ordinary user with working host loopback and Bubblewrap. The OpenCode profile runs it automatically. The opt-in supervisor scope uses `run-read-task --synthetic-mcp allow|deny` with the existing local destination and private state arguments. Keep the same permission choice, recovery credential and paths when reopening. Inspect any unresolved operation on the trusted side. A staged or missing receipt keeps the SDK sweep closed, and the recovery run never dispatches a fresh synthetic effect. [Architecture](docs/DECISIONES.md#d0714--reconcile-a-supervisor-owned-synthetic-mcp-append)

### F8.0/F8.1 · Trace activation and govern resources

The F8.1/F8.2 production correction is `f3737277c8445343a7867a171f2105cdcedb9263`. Reproduce fixed and adaptive synthetic batches with `CLI_OPEN_TASK_CONCURRENCY=2 CLI_OPEN_TASK_ADAPTIVE=0 python3 -I -B tests/f8-measure.py supervised-read --batch parallel --runs 2`, then repeat with `CLI_OPEN_TASK_ADAPTIVE=1` and with `--batch serial` for both modes. The adaptive policy remains disabled by default. Require evidence from a delegated cgroup and compare contention at equal completion counts before the native subagent and F8.3 work. [Qualification evidence](docs/PRUEBAS.md#f81f82--production-admission-and-adaptive-qualification)

Run `python3 -I -B tests/f8-measure.py supervised-read --runs 3 --startup-trace` for the stage attribution and `python3 -I -B tests/f8-measure.py matched-read --runs 3 --batch parallel` to exercise two admitted slots. The supervisor accepts `--resource-limits off|advisory|enforce`; `enforce` is the default and reports `rlimits+monitor` unless a delegated cgroup v2 hierarchy is available. `python3 -I -B -m unittest discover -s tests -p 'test_resource_limits.py'` runs the governor regressions. Historical task state created before the governor sources were added to the recovery digest is expected to be rejected. [Measurements](docs/PRUEBAS.md#f80--lazy-mcp-activation-startup-tracing-and-f81-resource-governor)


### Incremental text stream validation

The text bridge now applies the same SSE validator incrementally while consuming bounded response bytes. A malformed event or oversized answer cancels the reader before waiting for completion; a complete validated stream is still required before SDK replay. This is local cancellation, not a guarantee of provider-side token or billing interruption. Split UTF-8/CRLF, early cancellation and late/malformed events have synthetic regressions. No native tools or new provider authority are introduced. Execution of these new tests is pending.


### Audit regression completion candidate

Freeze native fetch admission before reporting dispatch counts; an asynchronous validation cannot start a later dispatch after a zero-dispatch report. Add subprocess CLI status/lock and stdin rejection fixtures, conservative chat-only outbound screening, and scoped cleanup of abandoned private staging files. Status intentionally remains locked during a turn. An empty failed initialization requires a new state directory or manual removal of the confirmed empty one. These tests are pending; the baseline `8e87e0a` CI passed all three jobs (run 46318111001). Do not infer billing behavior from local cancellation or treat heuristic screening as complete protection.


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
