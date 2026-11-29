#!/usr/bin/env bash
# Prepare the current checkout; do not replace an existing engine or install
# system packages without the operator requesting it.
set -euo pipefail
case "$*" in
  "") install_deps=0 ;;
  --install-system-deps) install_deps=1 ;;
  *) echo "Usage: $0 [--install-system-deps]" >&2; exit 2 ;;
esac
if [[ $(id -u) == 0 || $(uname -s) != Linux || $(uname -m) != x86_64 ]]; then
  echo "Run as an unprivileged Linux x86_64 user." >&2
  exit 1
fi
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
cd "$root"
if (( install_deps )); then
  command -v pacman >/dev/null || { echo "This package option requires Arch/CachyOS." >&2; exit 1; }
  sudo pacman -S --needed git python nodejs ripgrep bubblewrap curl
fi
for tool in git python3 node rg bwrap curl; do
  command -v "$tool" >/dev/null || { echo "Missing $tool; rerun with --install-system-deps or install it manually." >&2; exit 1; }
done
/usr/bin/python3 -c 'import sys; assert sys.version_info >= (3, 11)'
pin=c0ad18b402eb2827fc1ee71c171b1177b3fc02d1
sdk=.fase1/opencode
if [[ ! -e "$sdk" ]]; then
  git clone --no-checkout https://github.com/anomalyco/opencode.git "$sdk"
  git -C "$sdk" checkout --detach "$pin"
fi
[[ $(git -C "$sdk" rev-parse HEAD) == "$pin" ]] || { echo "Existing SDK revision differs; no changes made to it." >&2; exit 1; }
[[ -z $(git -C "$sdk" status --porcelain --untracked-files=no) ]] || { echo "Existing SDK has tracked changes; refusing to overwrite." >&2; exit 1; }
[[ $(git -C "$sdk" hash-object bun.lock) == 0ea44ccaa17fcfccbc057839ae8aa8fe31e38af3 ]]
/usr/bin/python3 -I -B tests/provision-engine.py --accept-local-build
(cd "$sdk"; ../tools/bun-linux-x64-baseline/bun install --frozen-lockfile --ignore-scripts; git diff --exit-code -- bun.lock)
bin/cli-open doctor --check
echo "Checkout prepared. Run bin/cli-open plan or tests/run-suite.py via Python to qualify it."
