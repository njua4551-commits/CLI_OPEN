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
