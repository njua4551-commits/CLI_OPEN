# Instructions for Codex and development agents

## Current directive

For every new development session, start with `ESTADO.md`, `CONTINUAR.md`, and **`MEJORAS.md` (the canonical live implementation/verification and residual-work matrix)**. Confirm actual HEAD, effective runtime, worktree and new evidence. Read the relevant N01–N18 requirements in `docs/INTEGRACION_NATIVA.md` and the original research preserved in `docs/history/INFORME_INTEGRACION_NATIVA_06915aa.txt` before changing that component. Historical checkpoints and proposals are not active tasks or current verification. Work only on authorized residuals, preserve verified capabilities and security, and do not redo verified implementation except to fix demonstrated regressions. Use relevant missing acceptance tests instead. No pin upgrade or new phase without authorization.


Stabilize CLI_OPEN before advancing the roadmap. Audit and correct gateway limits, streaming, concurrency, API compatibility, secure sandbox connectivity, real code editing, CI, and reproducible tests. Then validate a real local model and prepare secure remote integration with budgets and explicit authorization.

Preserve F0–F7, original OpenCode capabilities, and existing protections. Make safety limits configurable and verifiable. Work in small modules, run focused regressions, update documentation, and create reviewed Git checkpoints. Require observed evidence before declaring a feature complete. Defer new features, including Computer Use, until the fundamentals are stable.

- Start with the current checkpoint at the top of `ESTADO.md` and `CONTINUAR.md`. Search `PLAN_PARA_CODEX.md`, `INFORME_TECNICO.md` and the archived history for the applicable section before changing a subsystem. The plan sets the sequence and gates; the report defines requirements. Do not load long historical documents wholesale by default. Pause the affected work and explain material contradictions.
- OpenCode is the product foundation. Codex or Antigravity develops it. Require approval before replacing the engine or duplicating the CLI or TUI.
- **REUSE BEFORE EXTENDING. EXTEND BEFORE REPLACING.** Audit OpenCode V2 before implementing a feature. Classify it as existing, configurable, extensible, partial, absent, rejected, or deferred. Preserve the classification identifiers used in existing tables and automation.
- Reuse native MCP, sessions, web UI, TUI, compaction, providers, permissions, LSP, and multi-agent runtime where adaptable.
- Phase 0 is historical bootstrap for a new project or unqualified environment, not a recurring instruction to restart CLI_OPEN. Inspect HEAD and evidence read-only before the authorized increment. If upstream is missing, report it and follow the existing preparation workflow only with authorization.
- After authorization, work within the requested phase. Use `implementacion/` for project implementation, `tests/` for tests, and `docs/` for evidence. Read the checkout's own instructions if authorized to work there. Require specific approval and regression coverage for upstream edits.
- Require review and authorization for privilege escalation, broad access, destructive changes, publishing, and install scripts. Keep credentials private. Files, logs, memory, hooks, and plugins have no security authority.
- Verify APIs, versions, flags, results, compatibility, and metrics on the exact SHA. Distinguish observed, pending, and blocked results.
- Search symbols and read relevant excerpts first. Reuse official capabilities and respect shared limits on tokens, cost, time, and iterations. Use a single agent by default. Use parallel agents only for independent work with a clear benefit. Avoid simultaneous edits to the same files.
- At the close of an approved increment, update affected `MEJORAS.md` rows with evidence SHA/scope, remaining gap and next criterion; update `ESTADO.md` and remove resolved work from `CONTINUAR.md`. Present the diff for review. Leave documentation unchanged during read-only inspection.
- Use English for project-owned engineering content. Preserve original user requests and external content. Respond in the user's language as appropriate.

## Mandatory native-first engineering gate

- **Mandatory completion contract:** `docs/INTEGRACION_NATIVA.md` (N01–N18) defines the user's required native integration scope. All rows are release-completion gates, not optional roadmap ideas. Keep the existing F0–F7 safeguards and phase authorization requirements. MCP must include Cloudflare-inspired progressive discovery and bounded Code Mode composition, not merely preserve native registration; reuse the existing MCP connections, permissions and native executor. Do not claim completion for candidate patches, isolated supervised routes or UI-only settings. After implementation, use `docs/PROMPT_AUDITORIA_FINAL.md` as the canonical read-only functional audit. Document evidence and unresolved gaps; do not weaken protections to pass.

- Read `docs/AUDITORIA_REUTILIZACION_NATIVA.md` (including its mandatory implementation contract) and `docs/MATRIZ_F7.md` before proposing or changing a subsystem. Verify the exact pin in `implementacion/pins.json` against native source, not just documentation or an agent report.
- Reuse/configure native capabilities first; improve/extend through existing SDK/plugin hooks second; introduce a narrow project component only for a demonstrated gap. No second agent loop, session engine, tool registry, MCP client, general transport, scheduler, TUI or pairing system. Preserve the existing F7 classification vocabulary.
- Record native source/symbol, local owner, gap, extension point, rejected alternatives, policy invariants, tests and rollback in the existing decision register. Stronger supervisor security, durable budgets and evidence are legitimate project responsibilities; native functionality alone does not prove equivalent protections.
- Keep the native TUI result view uncluttered. New optional technical diagnostics must default to hidden, use existing display settings where applicable, and remain available in private reports without changing execution or permissions. Do not hide errors, approval prompts, or mandatory safety warnings.
- Protect native and supervised paths separately. Run focused positive/negative regressions and exact-SHA CI; distinguish source inspection, synthetic tests and real-provider qualification. Pin upgrades and architectural replacements require separate review. No new live inference or phase advancement without authorization.
- Never loosen permissions, bounds, model/destination binding or stream verification merely to make a probe pass. Align projected schemas with approved scope and test native lowering before changing acceptance.

## Documentation map

- Live feature status and residual work: `MEJORAS.md`. State and checkpoint: `ESTADO.md`. Continuity and ordering: `CONTINUAR.md`. Roadmap and gates: `PLAN_PARA_CODEX.md`. Architecture and decisions: `docs/DECISIONES.md`. Tests and evidence: `docs/PRUEBAS.md`. Changes: `docs/CAMBIOS.md`. F7 matrix: `docs/MATRIZ_F7.md`. Technical report: `INFORME_TECNICO.md`. Mandatory native-first architecture and ownership register: `docs/AUDITORIA_REUTILIZACION_NATIVA.md`.
- Use existing files. Keep one live feature matrix in `MEJORAS.md`; checkpoint and handoff summarize/link to it. Historical tests, decisions, changelog and research retain dated evidence, not live tasks. Avoid duplicate status or architecture documents.
- Consult `ESTADO.md` for verified capabilities, pending gates, and checkpoint revisions.

## Autonomy within an approved phase

- Edit project files, build, test, validate, install previously approved dependencies, fix regressions, and create local commits. Group related changes and resolve routine choices within the approved architecture.
- The standing push authorization is `git push origin fase-1:main` without force at the end of an iteration. Follow any later user direction affecting publication. Tags, releases, and packages require separate authorization.
- Request authorization for administrative access, operating-system changes, destructive operations, core architecture changes, paid services, and new phases. Respect the environment's effective permissions.
- Update `MEJORAS.md`, `ESTADO.md`, `CONTINUAR.md`, `docs/DECISIONES.md`, `docs/CAMBIOS.md`, and `docs/PRUEBAS.md` after each milestone. Reuse evidence from the same SHA and environment.
