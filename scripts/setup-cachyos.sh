#!/usr/bin/env bash
# Prepare only the current checkout. Never replace an existing SDK or engine.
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
  echo "Arch: keep the system fully updated; this script will not refresh package databases separately." >&2
  sudo pacman -S --needed git python nodejs ripgrep bubblewrap curl
fi
for tool in git python3 node rg bwrap curl; do
  command -v "$tool" >/dev/null || { echo "Missing $tool; rerun with --install-system-deps or install it manually." >&2; exit 1; }
done
/usr/bin/python3 -c 'import sys; assert sys.version_info >= (3, 11)'
pin=$(/usr/bin/python3 -c 'import json; print(json.load(open("implementacion/pins.json"))["sdk_revision"])')
lock=$(/usr/bin/python3 -c 'import json; print(json.load(open("implementacion/pins.json"))["sdk_lock_git_hash"])')
sdk=.fase1/opencode
mkdir -p .fase1
if [[ ! -e "$sdk" && ! -L "$sdk" ]]; then
  stage=$(mktemp -d .fase1/.sdk-bootstrap.XXXXXXXX)
  trap 'rm -rf -- "$stage"' EXIT
  trap 'exit 130' INT
  trap 'exit 143' TERM
  git -C "$stage" init -q
  git -C "$stage" remote add origin https://github.com/anomalyco/opencode.git
  git -C "$stage" fetch --depth 1 origin "$pin"
  git -C "$stage" checkout --detach FETCH_HEAD
  [[ $(git -C "$stage" rev-parse HEAD) == "$pin" ]]
  [[ $(git -C "$stage" hash-object bun.lock) == "$lock" ]]
  mv -T --no-clobber -- "$stage" "$sdk"
  if [[ -e "$stage" ]]; then
    echo "Another SDK checkout appeared; refusing to replace it." >&2
    exit 1
  fi
  trap - EXIT INT TERM
fi
if [[ -L "$sdk" || ! -d "$sdk/.git" ]] ||
   ! revision=$(git -C "$sdk" rev-parse --verify HEAD 2>/dev/null); then
  echo "Incomplete or unsupported existing SDK checkout; inspect it and move it aside manually if safe." >&2
  exit 1
fi
[[ "$revision" == "$pin" ]] || { echo "Existing SDK revision differs; no changes made to it." >&2; exit 1; }
[[ -z $(git -C "$sdk" status --porcelain --untracked-files=no) ]] || { echo "Existing SDK has tracked changes; refusing to overwrite." >&2; exit 1; }
[[ $(git -C "$sdk" hash-object bun.lock) == "$lock" ]] || { echo "SDK lockfile checksum mismatch." >&2; exit 1; }
/usr/bin/python3 -I -B tests/provision-engine.py --accept-local-build
if ! (cd "$sdk"; ../tools/bun-linux-x64-baseline/bun install --frozen-lockfile --ignore-scripts); then
  echo "SDK dependency installation failed. Inspect network, GitHub rate limits and dependency availability; rerun setup after resolving the cause." >&2
  exit 1
fi
git -C "$sdk" diff --exit-code -- bun.lock
bin/cli-open doctor --require-ready
echo "Checkout prerequisites ready. Run the integration profiles to qualify this host."
