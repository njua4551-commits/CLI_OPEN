# Continue from the current R9 checkpoint

Read [ESTADO.md](ESTADO.md) first. The baseline `c07583c` passed all three CI profiles; the current stabilization changes need their own exact-head CI. No live ChatGPT inference was performed by the update.

## Next operator steps

1. Update main with a fast-forward pull. Confirm the exact commit and CI.
2. Open `bin/cli-open` from a normal-user Linux terminal. Choose the supervised ChatGPT connection in the native TUI and complete OAuth in the browser. Catalog selection does not spend model requests.
3. Select the model and only the specific small, non-sensitive source snapshots and skills needed for the test. Explicitly decide whether remote memory disclosure and analysis workers are allowed.
4. Use a single ordinary prompt for the combined test. Check the live request counter, actual tool call evidence and private report. Never treat an asserted capability as execution proof.
5. Do not retry uncertain reservations or change the pinned runtime to conceal a failure. Distinguish provider, environment and CLI errors.

Use the historical [CONTINUAR through c07583c](docs/history/CONTINUAR-through-c07583c.md) for prior phase commands and evidence. The architecture and roadmap gates are unchanged.

## Native-first usage

Use `bin/cli-open` to see your existing native providers and models. `/cli-open-settings` opens the optional extensions, and `bin/cli-open tui --native-only` bypasses the additive extension. Do not run account inference just to verify menu layout. The earlier separate supervised account launcher remains available, but native provider switching must not prompt for its source scope.


## N03 native session increment

Use `bin/cli-open tui --continue` or `bin/cli-open tui --session ID` for native session selection. Open CLI_OPEN Settings > Native session and history to inspect cached counts without copying history. No inference is required to inspect the UI. Do not run the final audit yet: N03 is partially integrated, not verified, and other N01–N18 gates remain open.


## N04 memory increment

Open CLI_OPEN Settings > Native project memory in the original local project. Retrieve a bounded draft, save a note explicitly or forget by entry ID. Review and manually submit only authorized text in the original composer. Do not treat this as an automatic memory hook or provider qualification.
