# Security model

## Stage 2 Block 20 updater boundary

Ordinary managed update checks use a fixed HTTPS GitHub repository, no credential forwarding, redirects, proxy, arbitrary URL or model tool. The API receives checkout SHA for ancestry comparison; no project paths, prompts or session data are sent. Eligibility requires clean checkout, exact descendant, identical engine pins and the exact main push workflow with all five expected jobs successful. CI is evidence, not a cryptographic release signature or review guarantee. Preparation requires explicit exact-SHA operator consent and rechecks eligibility, clones in a separate private directory with isolated Git config, verifies target and pins before checkout, and never executes candidate code, installs dependencies, replaces an executable or changes native state. A changed main, unavailable API, failed CI or pin change blocks preparation. Retain original checkout; a killed process may leave an incomplete separate directory to inspect, not an activated runtime. The pinned binary's manual upstream updater remains outside this policy; use the managed source route for `/update` replacement. Native-only is unchanged.

## Stage 2 Block 19 mobile observation boundary

The existing explicit text-session lease is required for mobile snapshots. Only bounded native user/assistant text and allowlisted numeric budget/lease observations are projected; no raw status record, model ID, session ID, tool names, provider credentials or owner password is added to the snapshot metadata. Authorized conversation text is not a secret-redaction guarantee. Local status is identity-bound, private and freshness-checked; invalid or missing observations are unavailable, not zero. Account output is a reported stop threshold, not a hard cap. Authorization is rechecked after async snapshot collection; revocation and expiry stop future reads. Browser reconnect retries reads only, never mutations, and retains no persistent credential. An already admitted effect cannot be recalled by revocation. No remote approvals, filesystem/diff access, automatic listener, tunnel or new permission is granted.

## N18 compatibility boundary

A catalog model explicitly declaring tools=false cannot inherit tool definitions, tool choice or a callable tool snapshot in the patched native preparation path. A guarded request must use an eligible native transport and pass existing exact owner scope/target, wire-size, output-cap and usage gates. Conflicting URL model/deployment identifiers are rejected even when the body model matches; an unsupported adapter never falls back to ordinary execution. Transport eligibility and synthetic fixtures do not certify real provider compatibility, billing, or equivalent platform isolation. The original upstream native route remains distinct from the supervised route.


## N17 settings boundary

Native preferences are operator UI intent, never an authorization or a model-accessible security authority. Runtime policy changes require the ordinary native launcher, a confirmed private one-shot handoff, strict typed fields, and the verified runtime; no scoped N09/N10/N11 session may degrade to ordinary execution. Account limit preferences are checked again by the launcher and can only narrow its authorized ceiling. Source/skill selections, pairing credentials, permissions, account login and memory disclosure are not persisted as grants. Review fragments do not change server configuration. Ordinary native startup and permissions remain the responsibility of OpenCode; saved preferences and launcher-selected settings are not qualification evidence.


## N16 token-economy boundary

The opt-in native source optimizer only removes adjacent identical plain nonempty system text parts; metadata, cache boundaries, permissions, user messages, tool calls and native foreground compaction are retained. Speculative background precompute may be disabled by the owner; no new inference or budget bypass is authorized. Numeric observations of prepared/encoded payloads and terminal usage are not verified billing. Missing usage is unknown, not zero. The N09 reservation and settlement authority is unchanged. The ordinary upstream release launcher rejects supervised or N16 flags rather than dropping them. Do not infer real token savings from synthetic fixture or JSON byte counts.


## N15 platform boundary

Native release selection is not a sandbox or a qualification. Only the existing native Linux x86_64 supervisor is a supported candidate for governed execution; WSL, Windows, macOS and other architectures are denied supervised operations. Ordinary upstream native release execution is explicitly ungoverned by CLI_OPEN, preserves native permissions and requires the verified exact release archive and non-elevated interactive operator. Supervised options and inherited native admission descriptors cannot fall back to this mode. CPU and memory observations are advisory. Do not assume a Windows Job Object, macOS process limit or WSL environment supplies equivalent filesystem/network isolation, process cancellation or aggregate resource enforcement.


The supervisor, authenticated gateway, bundled policy code, pinned OpenCode SDK, and protected state belong to the trusted host. Prompts, inferred plans, memory entries, path hints, workspace files, and tool results are input data. An untrusted memory envelope carries zero authority. Its framing helps distinguish data in prompts. Permission enforcement and filesystem isolation remain outside that framing.

The qualified supervisor profile requires an unprivileged Linux x86-64 user and Bubblewrap with private user, PID, network, IPC and UTS namespaces. The read worker sees a read-only staged input and bounded runtime mounts. Workspace editing uses a disposable copy. Reviewed publication verifies the source revision and stages the result in a private Git index. Native direct editing has a known validation-to-write race and remains contained in supervised review.

The inference gateway accepts IPv4 loopback traffic and uses a configured local destination. An authenticated production task uses an ephemeral listener bearer. SQLite records cumulative reservations, the original deadline and ownership. The recovery token is supplied separately in the supervisor environment and only its digest is persisted. A new authenticated listener receives a fresh bearer. Protected state stays outside worker mounts.

The read-only supervisor can reopen an eligible terminal native session for an explicitly authorized new read. It checks the original source and workspace identities, source bytes, native database identity, scope, policy and remaining budget. A suspended read may use the native sweep only in the dedicated single-session profile with complete gateway accounting and no jobs or automation. Unresolved operations and changed bindings are denied. General production MCP reconciliation remains pending.

Memory uses owner-only storage and a stable advisory lock for cooperating processes. It validates records, caps each store at 4 MiB, and atomically replaces the file after syncing the new bytes. Existing memory directories with group or world permissions are rejected. An owner can inspect and correct permissions before reopening the same data. A failed update preserves the previous store. A killed writer can leave an owner-only temporary file.

Threats outside this model include arbitrary processes with the same host UID, privileged host users, compromised kernel or runtime binaries, and an untrusted clock or host filesystem. SQLite reopens by pathname within trusted ancestors and checks the file identity. This is a cooperative host boundary. Linux namespace support depends on the actual kernel and runner policy. macOS, Windows, WSL2 and hosted CI require separate qualification for the isolated production profile. Remote provider transport and authorization are separate gates.

OpenCode v2.3.2 is MIT-licensed. Preserve its copyright and license text with any redistributed OpenCode artifact. Before packaging, inventory licenses for the bundled runtime and libraries and retain their applicable notices. The project owner decides the CLI_OPEN license.
