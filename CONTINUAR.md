# Continue CLI_OPEN

## N07 guarded parent cancellation

The guarded runtime does not automatically resume saved work or start the Node scheduler. Next verify an explicit parent/child turn with the real provider and a controlled cancellation during child dispatch. Leave auto blocked until concurrent admission and recovery are covered.

N07 now has native coverage for cancelling a running direct child from an interrupted guarded parent. Verify concurrent child start, recovery and durable family authorization before enabling automatic delegation.

Start with [ESTADO.md](ESTADO.md) and the [N01–N18 contract](docs/INTEGRACION_NATIVA.md#contrato-obligatorio-de-implementación-bloqueante-para-el-cierre).

## Ready on the verified workstation

Open the prepared patched TUI with `bin/cli-open tui --native-token-metrics` from this checkout. The original pinned binary remains available with `bin/cli-open tui --native-only`. The verified workstation already has the source candidate and dependencies. Reprepare only if the patched tree changes or the runtime is missing. See [README](README.md#native-runtime).

## Remaining work in order

1. **N09.** Real OpenRouter reservation and successful settlement already passed through the private native server using `liquid/lfm-3-1.7b:free`. Verify the interactive guarded TUI entry point and interruption/reopen without replay. Treat ChatGPT OAuth as unqualified for this strict route.
2. **N10 manual.** Use the guarded native TUI with an approved plan, matching saved session and registered linked worktree. The native command with a real OpenRouter proposal and isolated worker passed. Exercise the interactive `/n10-review` entry point and check its private evidence. This command uses no provider tokens. Keep automatic correction disabled.
3. **N07.** Verify aggregate parent/child budget, depth and permissions, cancellation and recovery before enabling automatic delegation.
4. **Release audit.** Use the [canonical audit prompt](docs/PROMPT_AUDITORIA_FINAL.md) and the [remaining local acceptance gates](docs/PRUEBAS.md#n01n18-local-follow-up). Prioritize existing connections and MCP startup, real Pair Device, supervised platform limits, matched token usage and separately authorized provider qualification.

The historical N16 missing-usage regression is already fixed on the current base. Earlier handoffs remain in [Git history](https://github.com/njua4551-commits/CLI_OPEN/blob/54599a2/CONTINUAR.md).
