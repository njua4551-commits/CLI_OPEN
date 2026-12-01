# Independent local / OAuth diagnostic (structured-local-v3)

Not a release qualification or an authorization to develop. Keep the deterministic suites green on the exact candidate. The previous b46b10e audit found a semantic failure in Qwen's optional list; the grounded read gates were not reached. A model's answer does not change permissions.

## Local independent controls

`bin/cli-open qualify-v1 --local-profile ~/.config/cli-open/provider.json --approve-local --diagnostic-only --model-context-tokens 8192 --model-output-tokens 768 --seconds 240 --local-seed 42`

Use the previously verified model, alias and server build. One fresh task per control, no retries; semantic failures do not prevent the next independent local control. A missing supervisor/provider report stops the diagnostic. A diagnostic always reports passed=false, even if checks_passed=true; exit 1 is expected. Never use it as release evidence or authorization for OAuth development. It cannot accept OAuth approval flags. Preserve the private qualification report and raw model answers.

## One independent OAuth interview

This is a read-only text diagnosis, not self-improvement, and may be run independently of the local diagnostic outcome only with explicit operator consent to disclosure and plan usage, after deterministic validation. Confirm the remaining account allowance from an authorized source; if it cannot be verified, the operator must explicitly decide whether to authorize one request. Do not infer a balance from local token counters. Select the exact model already authorized by the operator; no automatic fallback.

```sh
bin/cli-open chatgpt-ask --profile "$OAUTH_PROFILE" --model "$OAUTH_MODEL" \
  --approve-chatgpt --accept-plan-output --seconds 240 --prompt-stdin \
  < docs/ENTREVISTA_MODELOS_V1.txt
```

Set OAUTH_PROFILE to the existing private profile path and OAUTH_MODEL to the exact authorized catalog model; never read or print credentials. The nine neutral questions are sent together; do not add expected answers or selected files. The bridge automatically supplies its profile-specific identity. Check requests=1, native_tools=false, selected_files=[], raw answer and reported usage. The bridge has no hard upstream output-token cap and cannot verify billing. Do not repeat on failure.

## Compare

Evaluate agent ID versus model, engine/Gateway/supervisor roles, actual exposed/callable tools (zero for both informational profiles), optional capabilities in other approved profiles, operator approval versus enforcement, disabled versus unimplemented features, project context versus model weights, token versus byte limits. OAuth's current text-only route and local native registry are different; don't require OAuth to claim a registry count it cannot observe. Record each answer with evidence and label wrong/unknown/unsupported separately. A successful interview shows that the metadata is understandable by that model, not that every general capability is implemented or that OAuth can execute tools. If both models miss a fact, inspect the automatic context before blaming the models. For a direct comparable batched local interview, use the same file content as a single --prompt with run --informational, temperature 0 and seed 42; preserve the older nine separate local calls as a distinct protocol. Do not rerun the nine separate questions unless needed.

Official qualify-v1 without --diagnostic-only remains fail-fast. All required local controls must pass before the existing --self-improve route; the independent OAuth interview is never a replacement for that gate. No automatic publication or local correction.

## Real OAuth text interview checkpoint (2026-11-30)

Operator-supplied Codex report for exact SHA 807cc166faec08b6a9563c51673153bcc784209b: [CI 46557217844](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/46557217844) all three deterministic profiles passed. The first shell attempt exited 127 before dispatch because /usr/bin/time was absent. The corrected invocation of chatgpt-ask with model gpt-5.6-luna-fast and no selected files reported exactly one real dispatch, 738 input / 850 output tokens, 26.847s total, 12.245s transport, 663 events, completion seen and full validated replay of 205710 bytes. No tool calls enabled. Raw private transport report was not independently retrieved here. The 15-question expanded interview (not the nine-question file) recognized CLI_OPEN, SDK and model, zero callable tools and operator authority. It confused Gateway mediation with inference and observed-zero with unknown registry size; other answers omitted statelessness, effective deadline, approval and optional profile details. This is real evidence for text transport on 807cc16, not a native OAuth tool/session/development gate or evidence of general V1 qualification.

Follow-up: clarify the existing text-only identity renderer (provider inference vs Gateway in other profiles, unknown registry vs zero callable tools, shared optional IDs, selected local Skills/Code Mode, synthetic-only MCP, reviewed OAuth proposals, approval and stateless bridge). Render actual per-call deadline and byte ceilings without increasing them. Keep the same single user input, no tools, strict streaming/replay, existing 1600-byte identity ceiling and all execution policy. No additional account inference authorized or performed by this change. Focused tests and new exact-SHA CI must pass. Qwen gate still requires a real run on the corrected candidate; one successful text request does not qualify tools or V1.
