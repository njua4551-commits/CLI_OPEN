"""Run the portable, Linux or prebuilt OpenCode test profile."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import runpy
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
PINS = json.loads((ROOT / "implementacion/pins.json").read_text(encoding="utf-8"))
ARTIFACTS = {
    PINS["bun"]["relative"]: PINS["bun"]["executable_sha"],
    PINS["opencode"]["relative"]: PINS["opencode_local_sha"],
}
OFFICIAL_OPENCODE_SHA = PINS["opencode"]["executable_sha"]


def run(*args, timeout=120):
    print("+", *args, flush=True)
    subprocess.run(args, cwd=ROOT, check=True, timeout=timeout)


def python(*args):
    run(sys.executable, "-I", "-B", *args)


def chatgpt_preflight():
    with tempfile.TemporaryDirectory(prefix="cli-open-chatgpt-check-") as directory:
        profile = Path(directory) / "profile"

        def invoke(command, *args):
            return subprocess.run(
                [ROOT / "bin/cli-open", command, "--profile", str(profile), *args],
                cwd=ROOT, capture_output=True, text=True, timeout=45,
            )

        check = invoke("chatgpt-check")
        assert check.returncode == 0, "Embedded SDK check failed"
        assert json.loads(check.stdout) == {"sdk": "ready", "oauth_method": True, "inference_requests": 0}
        login = invoke("chatgpt-login", "--seconds", "12")
        assert login.returncode == 1 and "timed out" in login.stderr
        attempt = re.search(r"https://auth\.openai\.com/\S+", login.stderr)
        assert attempt, "Native browser handoff unavailable"
        query = parse_qs(urlsplit(attempt.group()).query)
        callback = urlsplit(query["redirect_uri"][0])
        assert callback.hostname == "127.0.0.1" and callback.port and callback.path == "/auth/callback"
        with socket.socket() as probe:
            assert probe.connect_ex(("127.0.0.1", callback.port)) != 0, "OAuth callback remained open"
        models = invoke("chatgpt-models")
        assert models.returncode == 1 and "authentication is missing" in models.stderr
        assert profile.stat().st_mode & 0o777 == 0o700
        assert (profile / "native.sqlite").stat().st_mode & 0o777 == 0o600
    print("PASS embedded OAuth check, browser preparation, timeout cleanup and private profile", flush=True)


def native_discovery_preflight():
    # No login, model provider, credential data or model request. The existing
    # owner validates the empty private profile but the probe opens a fresh DB.
    with tempfile.TemporaryDirectory(prefix="cli-open-discovery-check-") as directory:
        profile = Path(directory) / "profile"
        profile.mkdir(mode=0o700)
        (profile / "native.sqlite").touch(mode=0o600)
        result = subprocess.run([ROOT / "bin/cli-open", "chatgpt-capabilities",
                                 "--profile", str(profile), "--seconds", "60"],
                                cwd=ROOT, capture_output=True, text=True, timeout=75)
        assert result.returncode == 0, "Native capability discovery failed: " + result.stderr[-2048:]
        report = json.loads(result.stdout)
        assert report["inference_requests"] == 0
        registry = report["native_discovery"]
        assert registry["source"] == "clean-native-sdk-session"
        assert registry["registered_count"] == len(registry["registered"]) > 0
        assert registry["exposed"] == registry["callable"] == []
        assert registry["discovery_inference_requests"] == 0
        assert (profile / "native.sqlite").stat().st_size == 0, "Probe opened the account database"
    print("PASS clean native capability discovery without inference or account DB access", flush=True)


def preflight(skip_oauth=False):
    if not shutil.which("rg", path="/usr/bin:/bin"):
        raise SystemExit("BLOCKED: OpenCode search fixtures require ripgrep inside the Bubblewrap PATH")
    for relative, expected in ARTIFACTS.items():
        path = ROOT / ".fase1" / relative
        if not path.is_file():
            raise SystemExit(f"BLOCKED: missing {path.relative_to(ROOT)}")
        with path.open("rb") as binary:
            digest = hashlib.file_digest(binary, "sha256").hexdigest()
            official = path.name == "opencode" and digest == OFFICIAL_OPENCODE_SHA
            if digest != expected and not official:
                raise SystemExit(f"BLOCKED: SHA-256 mismatch for {path.relative_to(ROOT)}")
    bun, cli = (ROOT / ".fase1" / name for name in ARTIFACTS)
    with tempfile.TemporaryDirectory() as home:
        env = {"HOME": home, "PATH": "/usr/bin:/bin"}
        for binary, version in ((bun, "1.4.4"), (cli, "opencode v2.3.2")):
            reported = subprocess.check_output([binary, "--version"], env=env, text=True, timeout=10)
            if reported.strip() != version:
                raise SystemExit(f"BLOCKED: expected {binary.name} {version}, got {reported.strip()!r}")
    python("implementacion/supervisor", "qualify-linux")
    mounts = [(bun, "/fixture/bun"), (cli, "/fixture/opencode"),
              (ROOT / "tests", "/tests"), (ROOT / "implementacion", "/implementacion")]
    # Fail fast on the regression blocking this release before larger fixtures.
    if (ROOT / ".fase1/opencode/packages/sdk/node_modules/effect").is_dir():
        python("tests/cachyos-consult.py")
        # Run the recovery regression before the expensive development fixtures.
        # The fixture has multiple independent bounded child deadlines.
        run(sys.executable, "-I", "-B", "tests/d0710-task.py", timeout=300)
    python("tests/fase5-review.py")
    run("/usr/bin/env", "CLI_OPEN_TEST_NATIVE_REVIEW_SANDBOX=1",
        sys.executable, "-I", "-B", "tests/test_native_review.py",
        "NativeReviewTests.test_bound_validation_executes_exact_candidate_in_sandbox")
    python("tests/cachyos-text-development.py")
    # Outer fixture timeout must exceed its bounded 180-second internal deadline.
    run(sys.executable, "-I", "-B", "tests/cachyos-text-development.py", "--correct", timeout=210)
    run(bun, "test", "tests/chatgpt-text-transport.test.mjs")
    python("tests/fase5-supervisor-stop.py")
    python("tests/fase6-d07-restart.py")
    if (ROOT / ".fase1/opencode/packages/sdk/node_modules/effect").is_dir():
        run(bun, "--no-install", "tests/task-read-coverage.ts")
        run(bun, "--no-install", "tests/task-tool-journal.ts")
        run(bun, "--no-install", "tests/tui-native-loader.ts")
        python("tests/d079-sdk-admission.py")
        python("tests/fase6-interactive.py")
        native_discovery_preflight()
        python("tests/cachyos-run.py")
        python("tests/cachyos-loop.py")
        run(sys.executable, "-I", "-B", "tests/cachyos-v1-gate.py", timeout=150)
        python("tests/cachyos-project.py")
        python("tests/cachyos-responses-project.py")
        python("tests/cachyos-delegation.py")
        python("tests/cachyos-delegation.py", "--cancel")
        python("tests/d0714-task.py")
        if not skip_oauth:
            chatgpt_preflight()
    elif os.environ.get("CI") == "true":
        raise SystemExit("BLOCKED: OpenCode CI requires pinned SDK dependencies")
    else:
        print("SKIP production SDK task: prepared SDK dependencies are missing", flush=True)
    supervisor = runpy.run_path(str(ROOT / "implementacion/supervisor/__main__.py"))
    fixtures = (
        ("fase6-cli-gateway",), ("fase6-d07-responses",), ("fase6-d07-responses", "--read-results"),
        ("fase7-contexto-loopback",), ("fase7-contexto-selectivo",), ("lectura-web-loopback",),
        ("fase6-d07-chatgpt-auth",),
    )
    for fixture, *options in fixtures:
        if skip_oauth and fixture == "fase6-d07-chatgpt-auth":
            print("SKIP OAuth authorization fixtures (--skip-oauth)", flush=True)
            continue
        run(*supervisor["bubblewrap_command"](
            shutil.which("bwrap"), mounts, [
                "/usr/bin/env", "HOME=/tmp", "/fixture/bun", f"/tests/{fixture}.ts", "/fixture/opencode",
                *options,
            ],
        ))


def native_budget_candidate(bun):
    """Check the exact pin; execute the candidate only in disposable hosted CI."""
    sdk = ROOT / ".fase1/opencode"
    patches = [str(ROOT / "implementacion/native-integration" / name) for name in
               ("n09-tool-admission.patch", "n09-wire-admission.patch", "n09-host-admission.patch", "n10-native-review.patch", "n11-selected-skills.patch", "codemode-catalog.patch", "codemode-execution.patch", "n12-mcp-discovery.patch", "n16-token-economy.patch", "n18-compatibility.patch", "n04-memory-request.patch")]
    if not (sdk / ".git").exists():
        print("SKIP N09 candidate patch: Git SDK checkout unavailable", flush=True)
        return
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=sdk,
                                       text=True, timeout=10).strip()
    if revision != PINS["sdk_revision"]:
        raise SystemExit("BLOCKED: N09 candidate requires the exact SDK pin")
    subprocess.run(["git", "apply", "--check", *patches], cwd=sdk, check=True, timeout=20)
    print("PASS N09 candidate patch context at the pinned SHA", flush=True)
    if os.environ.get("GITHUB_ACTIONS") != "true":
        print("SKIP N09 patched native tests outside disposable hosted CI", flush=True)
        return
    def status():
        return subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=normal"],
                                       cwd=sdk, timeout=20)
    before = status()
    if before:
        raise SystemExit("BLOCKED: N09 candidate needs a clean disposable SDK checkout")
    matched = runpy.run_path(str(ROOT / "tests/n18_benchmark.py"))
    baseline = matched["run_side"](sdk, bun)
    if status() != before:
        raise SystemExit("BLOCKED: N18 baseline fixture changed the SDK checkout")
    subprocess.run(["git", "apply", *patches], cwd=sdk, check=True, timeout=20)
    try:
        verify = runpy.run_path(str(ROOT / "implementacion/native-integration/n09/runtime.py"))["verify_tree"]
        verify(sdk)
        candidate = matched["run_side"](sdk, bun)
        verify(sdk)
        matched["report"](baseline, candidate)
        with tempfile.TemporaryDirectory() as home:
            subprocess.run([str(bun), "check", "--no-script", "-b"],
                           cwd=sdk / "packages/cli",
                           env={"HOME": home, "PATH": "/usr/bin:/bin", "CI": "true"},
                           check=True, timeout=120)
            subprocess.run([str(bun), "test", "test/n04-memory-target.test.ts"],
                           cwd=sdk / "packages/server",
                           env={"HOME": home, "PATH": "/usr/bin:/bin", "CI": "true"},
                           check=True, timeout=120)
            subprocess.run([str(bun), "test", "test/n04-project-memory-request.test.ts"],
                           cwd=sdk / "packages/tui",
                           env={"HOME": home, "PATH": "/usr/bin:/bin", "CI": "true"},
                           check=True, timeout=120)
            subprocess.run([str(bun), "test", "test/n07-guarded-cancellation.test.ts"],
                           cwd=sdk / "packages/core",
                           env={"HOME": home, "PATH": "/usr/bin:/bin", "CI": "true"},
                           check=True, timeout=120)
            # Independent cross-adapter compatibility checks run before the
            # older feature-specific regressions, on the exact patched pin.
            subprocess.run([str(bun), "test", "test/n18-native-compatibility.test.ts"],
                           cwd=sdk / "packages/core",
                           env={"HOME": home, "PATH": "/usr/bin:/bin", "CI": "true"},
                           check=True, timeout=120)
            subprocess.run([str(bun), "test", "test/n18-adapter-compatibility.test.ts"],
                           cwd=sdk / "packages/ai",
                           env={"HOME": home, "PATH": "/usr/bin:/bin", "CI": "true"},
                           check=True, timeout=120)
            subprocess.run([str(bun), "test", "--test-name-pattern", "N09",
                            "test/tool-registry.test.ts"], cwd=sdk / "packages/core",
                           env={"HOME": home, "PATH": "/usr/bin:/bin", "CI": "true"},
                           check=True, timeout=120)
            subprocess.run([str(bun), "test", "test/n09-wire-admission.test.ts"],
                           cwd=sdk / "packages/ai",
                           env={"HOME": home, "PATH": "/usr/bin:/bin", "CI": "true"},
                           check=True, timeout=120)
            subprocess.run([str(bun), "test", "--test-name-pattern", "N09",
                            "test/session-model-transport.test.ts"], cwd=sdk / "packages/core",
                           env={"HOME": home, "PATH": "/usr/bin:/bin", "CI": "true"},
                           check=True, timeout=120)
            subprocess.run([str(bun), "test", "--test-name-pattern", "N09",
                            "test/aisdk.test.ts"], cwd=sdk / "packages/core",
                           env={"HOME": home, "PATH": "/usr/bin:/bin", "CI": "true"},
                           check=True, timeout=120)
            subprocess.run([str(bun), "test", "--test-name-pattern", "N09",
                            "test/plugin/provider-github-copilot.test.ts"], cwd=sdk / "packages/core",
                           env={"HOME": home, "PATH": "/usr/bin:/bin", "CI": "true"},
                           check=True, timeout=120)
            subprocess.run([str(bun), "test", "test/n09-compaction.test.ts"],
                           cwd=sdk / "packages/ai",
                           env={"HOME": home, "PATH": "/usr/bin:/bin", "CI": "true"},
                           check=True, timeout=120)
            subprocess.run([sys.executable, "-I", "-B", str(ROOT / "tests/n09-cli-startup.py"),
                            str(bun), str(sdk)], cwd=ROOT, check=True, timeout=160)
            # The actual native composer uses a disposable PTY, isolated local
            # state and a loopback-only synthetic provider. Do not substitute
            # the panel mocks for this acceptance gate.
            subprocess.run([sys.executable, "-I", "-B", str(ROOT / "tests/n04-tui-memory.py"),
                            str(bun), str(sdk)], cwd=ROOT, check=True, timeout=480)
            subprocess.run([str(bun), "test", "test/codemode.test.ts", "test/codemode/instructions.test.ts",
                            "test/plugin/mcp-codemode-defaults.test.ts"], cwd=sdk / "packages/core",
                           env={"HOME": home, "PATH": "/usr/bin:/bin", "CI": "true"},
                           check=True, timeout=180)
            subprocess.run([str(bun), "test", "--test-name-pattern", "N12", "test/mcp-attach.test.ts"],
                           cwd=sdk / "packages/core", env={"HOME": home, "PATH": "/usr/bin:/bin", "CI": "true"},
                           check=True, timeout=180)
            subprocess.run([str(bun), "test", "--test-name-pattern", "N16", "test/session-compaction.test.ts"],
                           cwd=sdk / "packages/core", env={"HOME": home, "PATH": "/usr/bin:/bin", "CI": "true"},
                           check=True, timeout=120)
            subprocess.run([str(bun), "test", "test/tool-todo.test.ts"], cwd=sdk / "packages/core",
                           env={"HOME": home, "PATH": "/usr/bin:/bin", "CI": "true"},
                           check=True, timeout=120)
            subprocess.run([str(bun), "test", "--test-name-pattern", "stage 2 block 11",
                            "test/session-runner.test.ts"], cwd=sdk / "packages/core",
                           env={"HOME": home, "PATH": "/usr/bin:/bin", "CI": "true"},
                           check=True, timeout=180)
            subprocess.run([str(bun), "test", "test/n16-chunk-cache.test.ts", "test/tool-read-filesystem.test.ts"], cwd=sdk / "packages/core",
                           env={"HOME": home, "PATH": "/usr/bin:/bin", "CI": "true"},
                           check=True, timeout=180)
            subprocess.run([str(bun), "test", "test/n16-native-economy.test.ts"], cwd=sdk / "packages/core",
                           env={"HOME": home, "PATH": "/usr/bin:/bin", "CI": "true"},
                           check=True, timeout=120)
            subprocess.run([str(bun), "test", "test/n16-usage-observation.test.ts"], cwd=sdk / "packages/ai",
                           env={"HOME": home, "PATH": "/usr/bin:/bin", "CI": "true"},
                           check=True, timeout=120)
            subprocess.run([str(bun), "test", "test/n11-selected-skills.test.ts"], cwd=sdk / "packages/core",
                           env={"HOME": home, "PATH": "/usr/bin:/bin", "CI": "true"},
                           check=True, timeout=120)
            subprocess.run([str(bun), "test", "test/n10-review.test.ts", "test/n10-review-route.test.ts"], cwd=sdk / "packages/server",
                           env={"HOME": home, "PATH": "/usr/bin:/bin", "CI": "true"},
                           check=True, timeout=120)
            subprocess.run([str(bun), "test", "test/n09-host.test.ts"], cwd=sdk / "packages/server",
                           env={"HOME": home, "PATH": "/usr/bin:/bin", "CI": "true",
                                "CLI_OPEN_N09_TEST_ROOT": str(ROOT),
                                "CLI_OPEN_N09_TEST_PYTHON": str(Path(sys.executable).resolve())},
                           check=True, timeout=120)
    finally:
        subprocess.run(["git", "apply", "-R", *patches], cwd=sdk, check=True, timeout=20)
        if status() != before:
            raise SystemExit("BLOCKED: N09 candidate did not restore the pinned SDK checkout")


def checkout_identity():
    """Report only the revision and cleanliness, never paths or diff content."""
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                  text=True, timeout=10).strip()
    dirty = bool(subprocess.check_output(
        ["git", "status", "--porcelain", "--untracked-files=normal"], cwd=ROOT, timeout=20))
    return {"sha": sha, "dirty": dirty}


def run_all():
    """Reuse the existing independent deterministic profiles; no OAuth login."""
    before = checkout_identity()
    if before["dirty"]:
        print("BLOCKED: unified validation requires a clean checkout.")
        return 1
    results = {}
    for profile in ("portable", "linux", "opencode"):
        start = time.monotonic()
        try:
            result = subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve()),
                                     profile, "--skip-oauth"], cwd=ROOT, timeout=1800)
            status = "pass" if result.returncode == 0 else "nonzero"
        except subprocess.TimeoutExpired:
            status = "timeout"
        except OSError:
            status = "unavailable"
        results[profile] = {"status": status, "seconds": round(time.monotonic() - start, 3)}
    after = checkout_identity()
    unchanged = before == after
    passed = unchanged and all(item["status"] == "pass" for item in results.values())
    print(json.dumps({"validation": "deterministic-all", "sha": before["sha"],
                      "checkout_unchanged": unchanged, "sdk_revision": PINS["sdk_revision"],
                      "oauth_fixtures_skipped": True, "profiles": results,
                      "result": "GO" if passed else "NO-GO"}, sort_keys=True), flush=True)
    return 0 if passed else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=("portable", "linux", "opencode", "all"))
    parser.add_argument("--skip-oauth", action="store_true", help="omit OAuth authorization fixtures")
    args = parser.parse_args()
    profile = args.profile
    if profile == "all":
        return run_all()
    if profile == "portable":
        python("-m", "unittest", "discover", "-s", "tests")
        for fixture in ("fase7-memoria", "fase7-contexto", "fase7-lineabase"):
            python(f"tests/{fixture}.py")
        run("node", "tests/lectura-web-unit.mjs")
        run("node", "--test", "tests/chatgpt-text-transport.test.mjs", "tests/responses-tool-guard.test.mjs",
            "tests/tui-panel.test.mjs", "tests/task-request-policy.test.mjs",
            "tests/task-request-policy-r3.test.mjs", "tests/native-context-policy.test.mjs", "tests/native-adaptive-reasoning.test.mjs", "tests/native-delegation-policy.test.mjs",
            "tests/native-owner.test.mjs", "tests/chat-finish.test.mjs", "tests/oauth-read-probe.test.mjs", "tests/account-conversation.test.mjs","tests/mobile-pair.test.mjs","tests/pair-scope.test.mjs","tests/account-tool-turn.test.mjs")
    else:
        if platform.system() != "Linux" or platform.machine() != "x86_64":
            raise SystemExit("BLOCKED: this profile requires Linux x86_64")
        if os.geteuid() == 0:
            raise SystemExit("BLOCKED: Linux integration profiles require an unprivileged user")
        if not shutil.which("bwrap"):
            raise SystemExit("BLOCKED: Bubblewrap is required")
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
                probe.bind(("127.0.0.1", 0))
        except OSError as error:
            raise SystemExit(f"BLOCKED: test launcher cannot open an IPv4 loopback socket ({error.strerror})") from None
        if profile == "linux":
            for fixture in ("fase4-linux", "fase5-workspace", "fase6-gateway",
                            "fase6-concurrencia", "fase6-d07-cancel", "fase6-d07-budget", "fase6-d07-persist"):
                python(f"tests/{fixture}.py")
        else:
            preflight(args.skip_oauth)
            native_budget_candidate(ROOT / ".fase1/tools/bun-linux-x64-baseline/bun")
    print(f"PASS profile: {profile}")


if __name__ == "__main__":
    sys.exit(main())
