# CLI_OPEN current checkpoint

## N07 guarded completion

Candidate `opencode-n09-197f200232afe652`, base `cba432a`. With real OpenRouter and manual delegation, an approved Explore child and its parent both settled `succeeded`; all four N09 reservations are `complete` and the child returned `A`. A separate cancellation run left the interrupted child `uncertain` with no replay after a guarded restart. The earlier invalid-request failure was traced to an `uncertain` settlement being treated as an owner failure, which killed admission for an in-flight child; the owner client and abort path are repaired. Automatic delegation remains blocked.

## N07 guarded parent cancellation

OpenRouter verified an explicitly approved child using the shared ledger, parent-triggered interruption and no ledger replay on guarded restart. The separate normal-completion path is now verified on the repaired candidate. Automatic delegation remains blocked.

Guarded native Node and Fetch servers now skip automatic restart recovery. The guarded Node server also skips the automation scheduler. The new local evidence verifies cancellation of a running direct child and its retained cancellation record. Concurrent child admission and the live provider interruption gate remain open.

Base `4565850`, source pin `c0ad18b`. The N07 cancellation candidate passed two native synthetic tests. A guarded parent interrupt cancels its running direct child without cancelling an unrelated job. Ordinary OpenCode preserves its native behavior. Automatic delegation remains blocked.

Base `433b8fb`. Release verdict **NO-GO for full N01–N18 integration**. The ordinary TUI is ready for the observed read-only workflow. Use [CONTINUAR.md](CONTINUAR.md) for the remaining work.

## Verified on the CachyOS Linux x86_64 workstation

- OpenCode v2.3.2 source and SDK pin `c0ad18b402eb2827fc1ee71c171b1177b3fc02d1`, lock blob `0ea44ccaa17fcfccbc057839ae8aa8fe31e38af3`, and Bun 1.4.4. The native-source candidate and frozen dependencies are installed. The global OpenCode v2.4.3 binary is a separate reference.
- Ordinary patched TUI opened, rendered the command palette and model picker, applied and persisted a Settings preference, and closed cleanly in isolation. A separately authorized real turn used OpenAI and performed one native read. The ordinary route has no N09 budget. One configured MCP connection failed to start during the real check.
- N09 TUI startup and shutdown, owner release, unavailable root denial, HTTP/WS admission, durable cap and uncertainty behavior passed local fixtures.
- N10 native command/Job fixtures and the real Bubblewrap validator passed separately. The Linux suite includes a focused regression for validation of the exact approved Git tree without modifying worktree files or publishing Git refs.
- N12 synthetic catalog discovery and execution passed against 2,500 operations. N16's historical missing-usage regression passed. N18's two simulated adapters passed. These results do not establish measured savings or real-provider coverage.
- Linux namespace probe passed. The user has no delegated cgroup. Other platforms are not qualified for equivalent supervised enforcement.

## Open gates

The [real N09 OpenRouter checks](docs/PRUEBAS.md#n09-real-openrouter-rate-limit-result) verified rate-limit handling and successful settlement on the native private server. The successful request used 1,042 input and 40 output tokens with a 96-token output cap. The complete interactive TUI and live recovery checks remain open.

See the [focused N07, N09 and N10 recheck](docs/PRUEBAS.md#n07-n09-and-n10-focused-recheck).

- **N09:** complete a guarded TUI turn and cancellation/reopen with a compatible provider. The pinned OpenAI plugin documents that ChatGPT OAuth rejects requested output limits, while N09 requires a positive cap in the final request. Keep admission fail-closed. No real ChatGPT OAuth request was made for N09.
- **N10:** a real OpenRouter proposal passed the native command and real Bubblewrap worker under N09. Interactive `/n10-review` and automatic correction remain unverified. **N07:** a real OpenRouter subagent call was explicitly denied in auto mode and created zero child sessions. Successful automatic delegation remains gated on durable parent/child limits and cancellation/recovery.
- See the [local evidence and remaining requirements](docs/PRUEBAS.md#n01n18-local-follow-up) and [mandatory contract](docs/INTEGRACION_NATIVA.md#contrato-obligatorio-de-implementación-bloqueante-para-el-cierre).

CI [46847376377](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/46847376377) passed for `50fd113`. Run results for a published checkpoint must be matched to that commit. Earlier checkpoints remain in [Git history](https://github.com/njua4551-commits/CLI_OPEN/blob/54599a2/ESTADO.md).
