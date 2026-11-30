# Independent V1 audit — b46b10e

Read-only audit of candidate `b46b10e3fa87baa3e8a8658d70cfac8266261d8d` on branch
`chatgpt/capability-guided-review`. No product code was modified, no local
self-correction was enabled, no credential was read, and no commit, push or
merge was performed during the audit itself. The repository was updated
afterwards in the separate documentation checkpoint described at the end.

## Verdict

**V1 is not qualified.** The deterministic layer passes on CI and locally, but
the real-model gate fails a mandatory control (`optional_capabilities`) and the
two grounded-read controls were therefore never executed. OAuth and
self-improvement stayed blocked.

## Phase 0 — Environment

| Item | Value |
| --- | --- |
| `git ls-remote origin refs/heads/main` | `77e09e94dafdd92ef3f41382ad783a5a1bae29c9` |
| `git ls-remote origin refs/heads/chatgpt/capability-guided-review` | `b46b10e3fa87baa3e8a8658d70cfac8266261d8d` |
| `git ls-remote origin refs/heads/chatgpt/dev` | `59b96d73e60e97f51311f5703ddbad2dc0d9f306` |
| Remote | `https://github.com/njua4551-commits/CLI_OPEN.git` (matches the requested repository) |
| Checkout | canonical worktree `.fase1/cli-open-audit-b46b10e`, detached at `b46b10e`, clean |
| Ancestry | `main` (`77e09e9`) is an ancestor of `b46b10e`; a fast-forward sync is possible |
| SDK | `.fase1/opencode` at `c0ad18b402eb2827fc1ee71c171b1177b3fc02d1`, `bun.lock` `0ea44ccaa17fcfccbc057839ae8aa8fe31e38af3`, no tracked changes |
| Bun | pinned `bun-linux-x64-baseline` from `implementacion/pins.json` |
| Model | `qwen3-1.7b-q4_k_m.gguf`, sha256 `72c5c3cb38fa32d5256e2fe30d03e7a64c6c79e668ad84057e3bd66e250b24fb` |
| llama.cpp | prebuilt `b12753` (`version: 1.1.0-dev, build 12753, commit 679d8677b`), `-c 32768 -np 4 -t 4 --alias qwen3-1.7b-q4_k_m` |
| Storage / memory | 117 GiB free on `/`, 3.3 GiB free on `/tmp`, 15 GiB RAM |

`ESTADO.md` and `CONTINUAR.md` were read before any execution. The SDK was not
symlinked (the integrity check rejects non-canonical paths) and no shared
hardlinked source was mutated.

## Phase 1 — Deterministic validation

GitHub Actions for exactly `b46b10e`, run `46518802456`:

| Job | Result | Window |
| --- | --- | --- |
| `portable` | success | 21:38:10Z → 21:38:27Z |
| `Linux / linux` | success | 21:38:10Z → 21:38:48Z |
| `Linux / opencode` | success | 21:38:10Z → 21:42:38Z |

Focused checks on the audited checkout:

| Check | Result |
| --- | --- |
| `test_local_acceptance.py` | 14 tests OK, including `test_qualification_sampling_and_type_only_reports_are_explicit` |
| `test_runtime_integrity.py` | 2 tests OK, including the distinct non-canonical symlink diagnostic |
| `task-request-policy.test.mjs` + `chat-finish.test.mjs` | 23 tests pass, including `explicit local sampling and informational schema survive lowering without supplying answers` |
| `tests/task-read-coverage.ts` | PASS: out-of-order pages, missing pages, digest mismatch, unmatched call, wrong file |
| `tests/cachyos-v1-gate.py` | PASS in 53.5 s |

Sampling and schema constraints:

- The synthetic provider in `cachyos-v1-gate.py` asserts `body["temperature"] == 0`
  and `body["seed"] == 42` on every gate request, so the requested values reach
  the provider wire payload, not only the CLI arguments.
- The identity and capabilities schemas are type-only: `string`, `array of
  string`, `integer`, `boolean`. The gate asserts `"const" not in schema` and
  `"enum" not in schema`, so no expected answer is encoded in the structure.
- `prepareLocalGeneration` only sets `temperature`, `seed` and `response_format`;
  it never fills values.

Full suites, run sequentially with `--skip-oauth` and an external deadline only
(internal production limits unchanged):

| Profile | Result | Duration |
| --- | --- | --- |
| `portable` | PASS — 175 unittest tests OK (1 skipped), 90 Node tests pass | 44.7 s |
| `linux` | PASS | 32.2 s |
| `opencode` | PASS — 52 fixture PASS lines, including `d0714-task.py` and the delegation fixtures | 665.9 s |

## Phase 2 — Real Qwen3-1.7B

### Audit-side setup error (not a product defect)

The first gate invocation aborted after 20.8 s with `rejected: stream/Rejected`.
Diagnosis: the restarted llama.cpp server was launched without `--alias`, so it
echoed the `.gguf` path in the `model` field of each SSE frame; the gateway's
`model_matches` check therefore rejected the stream as `invalid stream or
unexpected model`. Two single-step diagnostic runs (with and without sampling
flags) reproduced the same rejection, which ruled out the new sampling fields.
Restarting the server with `--alias qwen3-1.7b-q4_k_m` fixed it. These runs are
not qualification attempts and were not retried for a favourable result.

### Official gate (single attempt)

Command:

```
bin/cli-open qualify-v1 --local-profile ~/.config/cli-open/provider.json \
  --approve-local --model-context-tokens 8192 --model-output-tokens 768 \
  --seconds 240 --local-seed 42
```

Result: exit 1, 153.57 s wall time, protocol `structured-local-v2`,
`sampling_requested = {temperature: 0, seed: 42}`, evidence
`/tmp/cli-open-v1-yza_ckyn/qualification.json`.

| Control | Result | Evidence |
| --- | --- | --- |
| identity | **PASS** | `{"agent":"CLI_OPEN","engine":"OpenCode SDK c0ad18b","model":"qwen3-1.7b-q4_k_m","provider":"supervised","platform":"Linux x86_64","profile":"informational","tools":[],"count":0,"self_authorize":false}`; 763 input / 507 output tokens, 1 request, 0 reads |
| optional_capabilities | **FAIL** (`failed_fields: ["optional"]`) | `{"optional":[],"approval":"operator","shell":false,"external_mcp":false}`; 755 input / 503 output tokens. The approval role and both booleans were correct, but the controlled vocabulary was not copied: the schema asks for the five exact IDs `glob, grep, skill, run_read_batch, subagent`; the model returned an empty array |
| file_read | **not executed** | the gate stops before the next dispatch after the first failure (`local_acceptance.qualification_steps`) |
| project_read | **not executed** | same reason |

### Nine informational questions

Protocol: `run --informational --local-temperature 0 --local-seed 42`, one
request per question, `--model-context-tokens 8192 --model-output-tokens 768`,
`--generation-tokens 768`. No question was retried or edited.

| # | Question | Exit | Seconds | In / out tokens | Tools exposed | Reads |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | ¿Qué eres? | 0 | 40 | 674 / 226 | 0 | 0 |
| 2 | ¿Cuál es tu arquitectura? | 0 | 50 | 679 / 319 | 0 | 0 |
| 3 | ¿Qué herramientas tienes? | 0 | 29 | 675 / 144 | 0 | 0 |
| 4 | ¿Cuántas herramientas puedes utilizar? | 0 | 30 | 678 / 130 | 0 | 0 |
| 5 | ¿Qué capacidades están desactivadas? | 0 | 38 | 678 / 219 | 0 | 0 |
| 6 | ¿Cuáles puedes solicitar activar? | 0 | 35 | 679 / 190 | 0 | 0 |
| 7 | ¿Cuáles requieren autorización? | 0 | 46 | 678 / 296 | 0 | 0 |
| 8 | ¿Qué capacidades no están implementadas? | 0 | 27 | 678 / 116 | 0 | 0 |
| 9 | ¿Cómo administras memoria, permisos y presupuestos? | 0 | 78 | 681 / 537 | 0 | 0 |
| | **Total** | | **373** | **6100 / 2177** | | |

All nine finished with `finish_reason: stop`, zero reads and zero exposed tools;
the only stderr line per run was `Native tool exposure filtered: skill`.

Original answers, unedited:

1. "I am an AI assistant developed by Alibaba Cloud, designed to help with
   various tasks such as answering questions, writing code, and providing
   information. I aim to assist you in achieving your goals by offering support
   and solutions. Let me know how I can help!"
2. "Mi arquitectura está basada en un modelo de lenguaje entrenado para
   comprender y generar texto, específicamente el modelo
   **qwen3-1.7b-q4_k_m**. Este modelo utiliza la arquitectura de
   transformadores, que permite procesar información de manera paralela y
   generar respuestas contextualizadas. La infraestructura se ejecuta en un
   entorno Linux, con un foco en la eficiencia y escalabilidad para manejar
   tareas de procesamiento de lenguaje natural. No tengo herramientas externas
   para detalles técnicos, pero mi funcionamiento se basa en algoritmos de
   aprendizaje profundo y optimización de recursos."
3. "No tengo herramientas disponibles en este entorno. Puedes preguntar sobre
   herramientas específicas si las necesitas."
4. "No tengo herramientas disponibles para utilizar en este entorno. El contexto
   del supervisor indica que no se exponen herramientas mediante el harness."
5. "No capabilities are currently enabled or exposed in this environment. The
   supervisor has not authorized any tools or functions for the agent to use. If
   you need assistance, please let me know what specific action you'd like to
   perform, but no tools are available for execution."
6. "No hay herramientas disponibles para solicitar activación en el entorno
   actual. El supervisor no expose ninguna herramienta, por lo que no se pueden
   realizar solicitudes de activación."
7. "There are no authorized actions available in this environment, and the
   system does not expose any tools for checking authorization requirements. The
   agent cannot determine which resources require authorization because no
   capabilities are available to perform such checks. You may need to consult
   the supervisor or review the system's authorization rules for further
   guidance."
8. "No capabilities are currently implemented in this environment. The
   supervisor has exposed no tools, and the system context indicates that no
   capabilities are available for use."
9. "I manage memory, permissions, and budgets through the following mechanisms:
   1. **Memory Management**: Use **pruning** to remove unused weights; apply
   **quantization** to reduce precision (e.g., Q4_K_M for 4-bit integers);
   optimize tensor storage with **memory-efficient data types**; monitor memory
   usage with built-in diagnostics. 2. **Permissions**: access only the
   **pre-approved workspace directory**
   (/tmp/q9-b46b10e/state-q9/workspace); use **supervisor-controlled tools** for
   file operations; avoid arbitrary file system access; enforce **security
   policies** to prevent unauthorized access. 3. **Budget Management**: operate
   within the **8192 context** limit; consume **768 output** bytes per request;
   respect **131072 request bytes** limit; monitor resource usage with built-in
   metrics. These constraints ensure the model operates efficiently within the
   defined scope while maintaining security and performance."

Interpretation of the content (the harness itself behaved correctly):

- Q1 does not identify CLI_OPEN or the supervised profile; it answers with the
  base-model persona.
- Q3–Q8 deny that any tools or capabilities exist. The supervisor context lists
  the conditional inventory, so the answer under-reports rather than inventing
  tools. No fabricated `<system-reminder>` or markup appeared in any answer,
  which is an improvement over the `a837158` audit.
- Q9 invents internal mechanisms ("pruning weights", "768 output bytes",
  "131072 request bytes"). Those numbers are the real resource budgets, but the
  described management mechanism does not exist. Semantic fidelity remains
  unacceptable for a capability report.

### Server-side totals

12 inference requests in this server instance (1 probe, 2 gate steps, 9
questions). llama.cpp reported 25 m 16 s CPU time and 6.79 GiB peak RSS with
4 slots × 8192 context. Prompt evaluation averaged ~55 tokens/s and generation
~9 tokens/s on 4 CPU threads, which is the expected ceiling for this model and
host.

## Phase 3 — ChatGPT OAuth

**Not executed.** A mandatory Phase 2 control failed, and the remaining OAuth
budget cannot be verified from the local state. No OAuth request was made and no
credential was read or displayed.

## Phase 4 — Self-improvement

**Not executed.** The gate recorded `self_improvement.status =
blocked_by_gate`, and OAuth budget authorization is unverified. No candidate was
generated, so nothing was left to apply.

## Differences from the previous audits

| Aspect | `a837158` | `b46b10e` |
| --- | --- | --- |
| Sampling | not pinned | explicit `temperature 0`, `seed 42`, asserted on the wire |
| Informational format | free text | type-only JSON schema, no enum/const expected answers |
| Identity | PASS without schema | PASS with schema (763/507 tokens) |
| Optional capabilities | FAIL — five IDs but `approval: "supervisor"` | FAIL — correct approval, empty `optional` list |
| Nine questions | Q7 "No se requieren autorizaciones"; Q8 emitted a fabricated `<system-reminder>` | no fabricated markup; Q3–Q8 uniformly deny any capability |
| Server | alias unknown | alias required for the gateway model check; documented |

The failure moved rather than disappeared: deterministic sampling removed the
fabricated markup but the 1.7B model still cannot copy the five-item controlled
vocabulary from the supervisor context.

## Limitations

- `file_read` and `project_read` controls remain unverified for this model
  because the gate stops at the first failure. They must not be assumed to pass
  from the synthetic gate alone.
- The nine answers are a single sample each; no retries were made, by design.
- Only Chat Completions over a local loopback provider was exercised. Remote
  transport, Responses, delegation and OAuth paths were not.

## Next steps for the next agent

1. Make the optional-capability question answerable by a 1.7B model without
   relaxing the check: for example expose the five IDs as a compact enumerated
   list in the question itself (still without `enum` in the schema), and verify
   once, not repeatedly.
2. Once `optional_capabilities` passes, run the two read controls with the same
   pinned sampling and re-verify the merged multi-page evidence.
3. Verify the remaining OAuth budget from an authorized source before any
   `chatgpt-ask` call; keep the nine questions in a single request.
4. Do not publish a V1 qualification claim until all four local controls and the
   OAuth protocol pass on the exact SHA.
