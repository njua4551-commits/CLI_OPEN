# CLI_OPEN

CLI_OPEN extends OpenCode's native TUI, sessions, models and tools with explicit scopes, durable budgets, private evidence and reviewed validation. See [current status](ESTADO.md), [next steps](CONTINUAR.md), the **[live feature and residual-work matrix](MEJORAS.md)** and the [N01–N18 contract](docs/INTEGRACION_NATIVA.md). Full integration remains NO-GO; the observed ordinary read-only workflow is usable on the verified CachyOS workstation.


## Quick installation on another PC

The integrated CLI_OPEN source runtime currently targets **native Linux x86_64** (CachyOS is the observed workstation). Run the following once as a normal user, from a Bash terminal. You need Git, network access and enough disk space for the pinned SDK and its dependencies. This installs into your home directory, without replacing system OpenCode or importing another user's credentials.

### Downloadable installer (review candidate)

Download [CLI_OPEN-linux-x86_64.run](install/CLI_OPEN-linux-x86_64.run) using GitHub's Download raw file option. In your downloads directory run:

```bash
bash CLI_OPEN-linux-x86_64.run
```

The file installs the exact previously green review candidate `d449f6af6b4ef1a067321ba50c290f1a3ee0aba1`, not an arbitrary moving branch. It downloads the pinned engine and dependencies, checks readiness, prepares the integrated TUI and creates `~/.local/bin/cliopen` only after successful setup. It prompts before installing missing system packages or editing supported shell PATH configuration. For explicitly approved noninteractive setup, use `--install-system-deps --add-path`; otherwise answer the prompts or decline. Open a fresh terminal and run `cliopen`, or use `"$HOME/.local/bin/cliopen"`. Existing unrelated installations are refused rather than upgraded or replaced. A same-revision clean checkout can resume. This is not a signed stable release; installation requires network access and native Linux x86_64. Full install on other distributions remains unqualified.

### CachyOS / Arch Linux

If Git is missing, install it first using your normal fully updated Arch package workflow. The following block explicitly opts into the existing system dependency installer (pacman may request sudo). If the dependencies are already installed or you do not authorize system package installation, remove `--install-system-deps` from the setup line.

```bash
(
  set -e
  mkdir -p "$HOME/.local/opt" "$HOME/.local/bin"
  git clone https://github.com/njua4551-commits/CLI_OPEN.git "$HOME/.local/opt/CLI_OPEN"
  cd "$HOME/.local/opt/CLI_OPEN"

  bash scripts/setup-cachyos.sh --install-system-deps
  bin/cli-open doctor --require-ready
  bin/cli-open n09-prepare --install-dependencies

  # The existing launcher resolves symlinks to its real checkout.
  # Never overwrite an existing cliopen command or link.
  ln -s "$HOME/.local/opt/CLI_OPEN/bin/cli-open" "$HOME/.local/bin/cliopen"
)
```

Then start the ordinary integrated TUI with:

```bash
cliopen
```

If the shell cannot find the command, run `"$HOME/.local/bin/cliopen"` directly. Add `$HOME/.local/bin` to PATH once if necessary: Bash/Zsh can use `export PATH="$HOME/.local/bin:$PATH"` in the appropriate shell startup file; Fish can use `fish_add_path "$HOME/.local/bin"`. Open a new terminal and run `cliopen` from any project directory. Select your provider/model and sign in inside the native TUI as needed. Installation does not create paid subscriptions, approve tools, or transfer account state.

The block is for a fresh checkout. If cloning, setup or preparation was interrupted, keep the existing checkout and rerun its setup, doctor and preparation commands after resolving the error; do not clone over it. If `cliopen` already exists, inspect it instead of overwriting it. A failed step stops the block before installing the command. To prepare an approved updated revision, use the existing updater workflow described below; never reset or replace a dirty checkout.

### Other operating systems

| Platform | Installation scope |
|---|---|
| CachyOS / Arch, native x86_64 | Existing bootstrap and integrated source candidate; host readiness is required. |
| Ubuntu / Debian / Fedora, native x86_64 | Candidate only: install the equivalent dependencies below, then use the same quick-install block **without** `--install-system-deps`. Host and distro qualification remain required. |
| Windows, macOS, WSL, other supported upstream architectures | Original pinned OpenCode release path only where an asset exists; no equivalent integrated source or supervised-runtime qualification. Do not run the CachyOS bootstrap here. |

On other native Linux distributions, the bootstrap's default path requires `git`, `/usr/bin/python3` (3.11+), `node`, `rg`, `bwrap`, `curl`, and standard Linux shell tools. Example package names (subject to the distribution release):

```bash
# Ubuntu / Debian (choose only on an apt-based system)
sudo apt install git python3 nodejs ripgrep bubblewrap curl

# Fedora (choose only on a dnf-based system)
sudo dnf install git python3 nodejs ripgrep bubblewrap curl
```

Package installation is an explicit operator choice. Python and Node versions must satisfy the existing setup and SDK requirements. If doctor rejects the host's namespace or runtime prerequisites, stop; do not disable host security or treat the original-only mode as a fully integrated installation. The non-Arch examples are source-inspected preparation guidance, not tested installation guarantees. See [current qualification](ESTADO.md) and [platform policy](implementacion/supervisor/platform_policy.py). For a supported original-only release, use the matching verified archive indicated by doctor; this is not the CLI_OPEN integration.


## Native runtime

Integral ordinary startup candidate: after the existing one-time source preparation (`bin/cli-open n09-prepare --install-dependencies`), plain `bin/cli-open` or `bin/cli-open tui` selects the verified patched native engine with Token economy and progressive source discovery enabled. No per-task slash command or flag is necessary for the connected native request/tool/event features. Explicit launch selections and explicitly remembered applied settings take precedence, including all-off. Missing or invalid source preparation stops rather than silently starting an unintegrated engine. `--native-only` remains an explicit original-engine bypass. No memory disclosure, provider switch, resource governor, guarded budget/family/review or mobile consent is created by this default. Ordinary permissions remain native; real TUI qualification and guarded/manual-only residuals remain open.

Stage 2 Block 20 candidate: CLI_OPEN checks only `njua4551-commits/CLI_OPEN` main at ordinary extension startup and every 15 minutes when idle. `CLI_OPEN updates` in Settings reports current revision, target, ancestry, pins and exact CI status. The patched ordinary source uses `/update` for CLI_OPEN; the pinned binary uses `/cli-open-update` and suppresses upstream background checks, but its original manual `/update` still exists. A clean descendant with identical pins and all five exact-push CI jobs successful is eligible for explicit preparation, not a signed release or installation. The operator may also run `bin/cli-open update-check` and, after review, `bin/cli-open update-prepare --sha EXACT_SHA --approve`. Preparation clones only the exact eligible main revision into a private sibling checkout; it does not run setup, replace binaries, change active files or migrate sessions. Review and qualify the candidate before manually selecting it. Retain the old checkout for rollback; anonymous API or private-repository restrictions fail closed. No automatic activation.

Stage 2 Block 19 candidate: the existing explicitly enabled private-LAN TLS mobile text companion adds automatic session activity, lease countdown, local reserved/reported or account reported-threshold budget counters and an in-page idle notice. Reconnect refreshes read-only state using the same live memory-only capability; never resubmits prompts or interrupts. **Pair Device supervision** in Settings explains policy or reuses owner status/revoke controls. Native Pair Device unchanged; no public exposure, new grants or remote approval/diff scope.

Stage 2 Block 18 candidate: ordinary Token economy favors one agent; authorized native N09 automatic Explore uses bounded declared non-overlapping relative scopes, existing shared family budget and native Jobs. The private ledger rejects declared path overlap across restart. **Coordinated parallel research** in Settings exposes policy and the existing guarded handoff. No automatic parallel writing, new scheduler or ordinary unbudgeted auto-delegation. Scope declarations are not a filesystem sandbox; existing permissions remain authoritative.

Stage 2 Block 17 candidate: applied ordinary Token economy enables a bounded native local text paging analysis cache (numeric chunk summaries only, exact fresh bytes, 64 entries per location, 60-second TTL). Native file reads and permissions are still required every time. **Local analysis cache** in Settings describes the policy; native metrics/debug logging exposes aggregate counters. No disk/raw-content/result cache or proven speedup.

Stage 2 Block 16 candidate: applied ordinary Token economy extends the native local environment instruction with OS/WSL, allowlisted Linux distro, architecture, default-compatible shell hint, fixed root stack markers and executable names found by native lookup. These are advisory hints; actual shell selection, authorization, dependency/service verification and N15 platform qualification remain native or existing supervised responsibilities. Settings > Execution environment describes the active policy; existing doctor handles resource diagnostics.

Stage 2 Block 15 candidate: ordinary Token economy adds compact development, debugging, refactoring, documentation, audit and validation guidance and suggests an applicable native Skill only when the skill tool is advertised. Native permissions and existing skill discovery/activation remain authoritative. **Smart workflows / native Skills** in Settings searches cached native metadata locally; no installation or extra inference.

Stage 2 Block 14 candidate: **Native project memory** includes reviewed project patterns (conventions, architecture, implementation, build/test, solutions, recurrent errors and decisions). Review bounded local suggestions or enter a note, bind current file hashes and choose expiry before explicit save. Inspect latest IDs, forget entries or revoke existing automatic disclosure consent. The same N04 ranking and exact-session/provider/model/destination gate apply; no automatic persistence or command execution.

Stage 2 Block 13 candidate: **Quality evidence** in ordinary CLI_OPEN Settings observes cached native edits, snapshots, conventional validator exits, errors and incomplete plans after execution. Economy enables the notice by default; it never executes a validator or correction. Recorded evidence is not proof of acceptance or the current workspace. Authorized N10 isolated review remains separate. See [qualification](docs/PRUEBAS.md#stage-2-block-13-acceptance).

Stage 2 Block 12 candidate: **Model routing advice** in CLI_OPEN Settings uses the native catalog and cached ordinary root-session history to suggest a next-turn model after execution. Economy mode enables advice by default; choose off/economy/balanced/advanced, an advisory per-step cost ceiling, and optionally an exact preferred provider. No model change or automatic failover is performed. The original native model selector, permissions and N09 admission remain authoritative; estimates are not billing or quota guarantees. See [tests and qualification](docs/PRUEBAS.md#stage-2-block-12-acceptance).

Block 7 candidate: `/cli-open-settings` offers ordinary runtime presets and **Remember applied runtime on startup**. Stage preferences, explicitly apply, and subsequent ordinary `bin/cli-open tui` launches may restore the approved selection from the native preference store. Draft changes alone do not apply; disabling restore clears its saved approval. Explicit launch options take priority; `--native-only` bypasses this extension. Ordinary release and patched source use the same native TUI channel by default (explicit operator channel preserved); old source-local preferences are not migrated. **Open existing guarded budget / review session** accepts an existing private N09 profile and optional N10 plan from an idle local root with explicit approval, then uses the existing guarded launcher. No profile, consent, credential, permission or review execution is created by Settings. See [tests](docs/PRUEBAS.md).

Block 6 candidate: the patched source runtime adds bounded evidence-oriented repository research guidance on relevant prompts when native read/search tools and context headroom are available. Ordinary prompts remain unchanged unless economy guidance is selected. An explicitly authorized N09 Explore family also rejects exact duplicate delegated tasks within its durable child admission ledger and asks for source references; no additional search/indexing engine, model classifier or provider switch. Native MCP and Skills remain available according to existing configuration and permissions. LSP/semantic deduplication and real research quality are not qualified.

Block 5 candidate: choose **Adaptive Linux resources** in `/cli-open-settings` and apply, or launch `bin/cli-open tui --native-resource-governor`. The ordinary source UI runs under the existing governor in a dedicated process for up to one hour, with adaptive admission and inherited resource limits. When the current cgroup v2 subtree is delegated and controllers are enabled, CPU rate, memory and process bounds are applied and read back; otherwise the existing sampled fallback is reported. `CLI_OPEN_TASK_CPU_PERCENT` selects 10–400 percent of one logical CPU, capped by visible capacity. No OS changes or N09 budget authorization is implied. Linux candidate only; see [tests](docs/PRUEBAS.md).

Block 3 candidate: automatic native Explore work is available only in an explicitly authorized **new private N09 budget profile**. Add `max_children: 1` or `2` inside its `profile` object, with exactly one authorized target and `max_inflight` at least 3. Retain existing exact root/location/target and aggregate request/byte/output/effect/time caps. Use the existing guarded `--native-budget-profile` and exact `--session` launch. Native permission decisions remain; automatic children are direct, same-model, bounded read-only research and consume lifetime slots. Root cancellation closes further admission in this ledger. Never reset an uncertain/exhausted ledger or enable automatic work in ordinary mode. The original manual path is unchanged. See [tests](docs/PRUEBAS.md) for qualification.


Block 2 candidate: in `/cli-open-settings` select **Adaptive reasoning**, enter the exact native provider/model IDs and maximum automatic effort, then **Apply native runtime preferences**. Alternatively add `--native-adaptive-reasoning PROVIDER MODEL medium` to the prepared source TUI launch. Only compatible declared native variants are selected for primary requests without a manual variant; no provider/model switching, additional classifier call, or config file modification. `--native-token-metrics` now also observes bounded final prepared system/message/tool bytes and terminal elapsed time. Compare actual provider usage separately from estimates. Scope is ordinary source TUI; strict N09 is not automatically enabled. See [tests](docs/PRUEBAS.md) for qualification.


For the Block 1 source candidate, use `bin/cli-open tui --native-token-economy --native-token-metrics` after preparing it. In an existing native session, `/cli-open-settings` > **Native project memory** supports saving notes and explicitly granting, inspecting or revoking automatic retrieval for one hour, scoped to the exact session, project, provider, model and full credential-free inference HTTP URL. Optional lexical path hints are separately approved. Supported direct HTTP primary requests revalidate the grant and exact target before dispatch; excluded routes continue without automatic memory. No notes are automatically written. Context is request-only, uses native model headroom and compaction, and does not change native tool permissions. Exact-head CI and workstation qualification are required; see [tests](docs/PRUEBAS.md).


- `bin/cli-open` opens the integrated ordinary source TUI by default after preparation, unless explicitly remembered settings select another ordinary policy. `bin/cli-open tui --native-only` opens the pinned original without extensions.
- `bin/cli-open tui --native-token-metrics` opens the verified source candidate. Add `--native-token-economy` for the matched economy comparison or use `--native-code-mode` to select the source runtime for progressive MCP discovery. Native tools and permission configuration still govern availability.
- If the candidate is missing or the patch set changed, run `bin/cli-open n09-prepare`. Use `--install-dependencies` only when the frozen dependencies need installation and that installation is approved.

### N09 guarded session and N10 review

N09 is an explicit candidate. Launch it with `bin/cli-open tui --project PROJECT --session ROOT --native-budget-profile FILE`. Use an existing authorized root session and an owner-only JSON file outside the project and runtime. The file has `state` (an absolute private SQLite path) and `profile` (root, location_digest, targets, requests, input_bytes, output_tokens, effects, seconds, create and optional max_inflight). Each target binds a provider, model and SHA-256 of the final destination. The launcher retains native session and provider resolution with an additional admission check. ChatGPT OAuth is unqualified for strict N09 admission because support for the required final-wire output cap has not been established. See [N09 boundaries](docs/N09_NATIVE_BOUNDARIES.md).

For N10 manual validation, generate approval with `bin/cli-open native-review --plan`. Use an owner-only plan outside the runtime and worktree containing exactly `database`, `session`, `base`, `approval`, `command` (argv), `seconds`, `command_approval` and `proposal`. Set `OPENCODE_DB` to the existing native database's canonical absolute path. Add `--native-review-plan PLAN` to the guarded launch for that same saved session and Git worktree. Use `/n10-review` once or `/n10-cancel` for active work. By default this validation does not invoke inference or publish changes. Block 4 opt-in candidate: add `"correction":{"approve_feedback":true,"max_attempts":2}` to the private plan only if you authorize disclosure of bounded failed-test evidence and one native correction generation under the exact N09 target. A single target and at least two effect slots are required. After definite failure, the same native Job can request one correction and independently validate only the same paths/operations with the original command; original and corrected reports remain private, and neither is published. `/n10-review` is the explicit start, `/n10-cancel` remains available. No ordinary-mode automatic activation; CI/workstation qualification pending. See the [N10 integration record](docs/INTEGRACION_NATIVA.md#n10-native-job-and-tui-candidate).

[Historical checkpoint details](https://github.com/njua4551-commits/CLI_OPEN/blob/54599a2/README.md) remain available in Git.

## Mandatory native integration target

The required end state is complete OpenCode with CLI_OPEN extensions integrated in the ordinary native execution path. See the [mandatory implementation contract (N01–N18)](docs/INTEGRACION_NATIVA.md) and the [canonical final audit prompt](docs/PROMPT_AUDITORIA_FINAL.md). MCP must include Cloudflare-inspired progressive discovery and bounded Code Mode composition while preserving existing connections and permissions. These are completion requirements, not claims of current qualification.

## Prepare on CachyOS

From a trusted checkout, as a normal user:

```sh
bash scripts/setup-cachyos.sh
bin/cli-open doctor --check
bin/cli-open plan
```

If dependencies are missing, explicitly opt in to the Arch package installation with `bash scripts/setup-cachyos.sh --install-system-deps`. The script preserves an existing pinned SDK and known local executable, refuses incompatible tracked changes, and never changes host-wide sandbox settings. The launcher is checkout-local; the quick installation above creates a non-overwriting user-local command that resolves to this checkout. The bootstrap fetches only the pinned SDK revision into a temporary sibling directory, preserves existing checkouts, and fails if dependency installation or the readiness check fails. On Arch, keep the system fully updated; the optional package step does not refresh the package databases separately. A GitHub dependency download error is not proof of rate limiting. The doctor check verifies pinned binaries and attempts a fixed namespace probe; this is not full integration qualification. Use `doctor --require-ready` for a nonzero exit when prerequisites are missing. Run all profiles below.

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

## Historical and experimental runtime references

The following checkpoint and preview instructions describe their respective implementation stages. They are retained for reproduction and reference, not the current work queue or proof of qualification. Start with Native runtime above and the live matrix; use older commands only after confirming they still apply to the exact runtime.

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

### N18/B18 offline matched adapter benchmark

After preparing the pinned baseline SDK and the verified candidate with their frozen dependencies, run `python3 -I -B tests/n18_benchmark.py`. Both source trees are checked; the same temporary fixture is removed after each run. The report separates synthetic usage and observed request body bytes from actual billing and does not establish full agent or TUI performance. No account or external inference is used.
