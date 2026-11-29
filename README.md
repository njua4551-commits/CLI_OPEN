# CLI_OPEN

CLI_OPEN adapts a pinned OpenCode engine for supervised local development. The current checkout provides isolated workspace review and Git publication, an authenticated loopback inference gateway with persistent task budgets, and selective project memory. It is a development checkout with an explicit, unqualified HTTPS read candidate. A general-purpose installable agent is still pending.

## Prepare on CachyOS

From a trusted checkout, as a normal user:

```sh
bash scripts/setup-cachyos.sh
bin/cli-open doctor --check
bin/cli-open plan
```

If dependencies are missing, explicitly opt in to the Arch package installation with `bash scripts/setup-cachyos.sh --install-system-deps`. The script preserves an existing pinned SDK and known local executable, refuses incompatible tracked changes, and never changes host-wide sandbox settings. The launcher is checkout-local; optionally add its bin directory to PATH. The bootstrap fetches only the pinned SDK revision into a temporary sibling directory, preserves existing checkouts, and fails if dependency installation or the readiness check fails. On Arch, keep the system fully updated; the optional package step does not refresh the package databases separately. A GitHub dependency download error is not proof of rate limiting. The doctor check verifies pinned binaries and attempts a fixed namespace probe; this is not full integration qualification. Use `doctor --require-ready` for a nonzero exit when prerequisites are missing. Run all profiles below.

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

## Gateway deadlines

The HTTP listener defaults to five seconds of client inactivity and ten seconds for the entire request to be parsed. Set `CLI_OPEN_GATEWAY_CLIENT_IDLE_SECONDS` and `CLI_OPEN_GATEWAY_PARSE_SECONDS` independently. The upstream inactivity timeout is configured with `CLI_OPEN_GATEWAY_TIMEOUT_SECONDS`. An authenticated task still has its own absolute deadline and cumulative budget. Its streaming request is cancelled when the downstream disconnects.

## Project documentation

- [Current state](ESTADO.md) and [continuity](CONTINUAR.md)
- [Roadmap and acceptance gates](PLAN_PARA_CODEX.md)
- [Technical report](INFORME_TECNICO.md) and [architecture decisions](docs/DECISIONES.md)
- [Regression evidence](docs/PRUEBAS.md) and [change history](docs/CAMBIOS.md)
- [Threat model and supported boundaries](SECURITY.md)

## Experimental ChatGPT text proposal

This candidate uses the pinned native OpenCode OAuth service in a separate private profile. It is not the general supervised tool session. The operator chooses up to eight small existing source files (4096 total input bytes), approves their disclosure, and accepts the plan preview's lack of an upstream hard output-token cap. One stateless generation proposes replacements; the established Git review and validation workflow remains unchanged. No automatic publication, tools, remote recovery or API-key fallback are enabled.

```sh
bin/cli-open chatgpt-login --profile /absolute/private/new-profile
bin/cli-open chatgpt-propose /absolute/isolated/project --profile /absolute/private/new-profile \
  --include example.py --model MODEL_SLUG --prompt 'Improve the selected file without changing unrelated code.' \
  --approve-chatgpt --accept-plan-output
```

Open the official browser authorization URL only after initiating login yourself, on a browser on the same CachyOS machine. Remote/headless callback submission is intentionally not implemented. Before login, `chatgpt-check --profile /absolute/private/test-profile` checks the pinned embedded SDK and OAuth method without sign-in or inference. After login, `chatgpt-models --profile /absolute/private/new-profile` lists the pinned SDK's locally available model IDs, not live account entitlement. Use a listed ID whose upstream slug matches, and respect any provider eligibility or quota rejection. The selected source also has a preflight JSON-escaping size check with reserved growth room; a larger generated result may still fail after consuming quota. Never put the OAuth profile in the repository. Native credential storage is managed by OpenCode, not exported or copied by CLI_OPEN. Inspect the returned review and use the existing explicit approval and validation commands only after checking the diff. The model request guard is not an OS-wide egress sandbox or a durable tool budget. Native OAuth integration has not yet been run against a live account in this candidate.

Reference: https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations
