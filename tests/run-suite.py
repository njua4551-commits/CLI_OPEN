"""Run the portable, Linux or prebuilt OpenCode test profile."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import runpy
import shutil
import socket
import subprocess
import sys
import tempfile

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


def preflight():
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
    python("tests/fase5-review.py")
    python("tests/fase5-supervisor-stop.py")
    python("tests/fase6-d07-restart.py")
    if (ROOT / ".fase1/opencode/packages/sdk/node_modules/effect").is_dir():
        python("tests/d079-sdk-admission.py")
        python("tests/d0710-task.py")
        python("tests/cachyos-run.py")
        python("tests/cachyos-project.py")
        python("tests/d0714-task.py")
        with tempfile.TemporaryDirectory(prefix="cli-open-chatgpt-check-") as directory:
            python("implementacion/supervisor", "chatgpt-check", "--profile", str(Path(directory) / "profile"))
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
        run(*supervisor["bubblewrap_command"](
            shutil.which("bwrap"), mounts, [
                "/usr/bin/env", "HOME=/tmp", "/fixture/bun", f"/tests/{fixture}.ts", "/fixture/opencode",
                *options,
            ],
        ))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=("portable", "linux", "opencode"))
    profile = parser.parse_args().profile
    if profile == "portable":
        python("-m", "unittest", "discover", "-s", "tests")
        for fixture in ("fase7-memoria", "fase7-contexto", "fase7-lineabase"):
            python(f"tests/{fixture}.py")
        run("node", "tests/lectura-web-unit.mjs")
        run("node", "--test", "tests/chatgpt-text-transport.test.mjs")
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
            preflight()
    print(f"PASS profile: {profile}")


if __name__ == "__main__":
    main()
