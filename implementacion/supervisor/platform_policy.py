"""N15 platform policy. Native OpenCode owns shell, path and process semantics.

Detection and resource observations never grant supervised execution. Windows,
macOS and WSL may run the exact upstream release in ordinary native mode only;
the existing Linux supervisor is not a cross-platform sandbox.
"""
from contextlib import contextmanager
import ctypes
import hashlib
import os
from pathlib import Path
import platform
import stat
import subprocess
import tarfile
import tempfile
import zipfile

# Official v2.3.2 release assets, whose tag resolves to the existing SDK pin.
# Archive size and SHA-256 are recorded from the GitHub release API.
RELEASE = "v2.3.2"
REVISION = "c0ad18b402eb2827fc1ee71c171b1177b3fc02d1"
ASSETS = {
    ("linux", "x86_64"): ("opencode-linux-x64-baseline.tar.gz", 122641607, "563b5d663637226b6e3bb4bb6803281bc39b0d2cd88db06d674b6420aab009b0", "opencode"),
    ("linux", "arm64"): ("opencode-linux-arm64.tar.gz", 121172970, "9d10185acdb72336e086e699ca363a6065f410fd3c1caed0dc8046e95ac06ccb", "opencode"),
    ("macos", "x86_64"): ("opencode-darwin-x64-baseline.zip", 114496820, "6dc5deb4554df035d27dbb3a4663d96954969a33079aeb6b01dd9de2d9092545", "opencode"),
    ("macos", "arm64"): ("opencode-darwin-arm64.zip", 109126744, "31ab5a06a29edc7e49b895f35c2b64ebfe7c7f0437b0f2581b006efcd79fee1a", "opencode"),
    ("windows", "x86_64"): ("opencode-windows-x64-baseline.zip", 125643830, "8dcfe392a79412bf908de4c0cf5338c52589147eff54f1a46c25fb24a94708e7", "opencode.exe"),
    ("windows", "arm64"): ("opencode-windows-arm64.zip", 118889090, "13dabbf6874c8abfc7ff44bee0e64c3758e918a0e27f56f74173c353d56a842d", "opencode.exe"),
}
MAX_BINARY_BYTES = 350_000_000
PORTABLE_COMMANDS = frozenset({"doctor", "plan", "capabilities", "inject-context",
    "native-context-config", "native-reasoning-config", "native-delegation-config"})


def classify(system, machine, release, environ=None):
    """Pure classification; an environment hint can restrict, never authorize."""
    environ = os.environ if environ is None else environ
    arch = {"amd64": "x86_64", "x64": "x86_64", "x86_64": "x86_64",
            "aarch64": "arm64", "arm64": "arm64"}.get(machine.casefold(), "unknown")
    kernel = release.casefold()
    wsl = system == "Linux" and ("microsoft" in kernel or "wsl" in kernel or
          bool(environ.get("WSL_DISTRO_NAME") or environ.get("WSL_INTEROP")))
    family = {"Linux": "wsl" if wsl else "linux", "Darwin": "macos",
              "Windows": "windows"}.get(system, "unknown")
    generation = None
    if wsl:
        generation = 2 if "wsl2" in kernel or "microsoft-standard" in kernel else "unknown"
    return {"family": family, "architecture": arch, "wsl": wsl, "wsl_generation": generation,
            "supervised_candidate": family == "linux" and arch == "x86_64"}


def current():
    return classify(platform.system(), platform.machine(), platform.release())


def release_asset(host):
    family = "linux" if host["family"] == "wsl" else host["family"]
    return ASSETS.get((family, host["architecture"]))


def archive_path(root, asset):
    return Path(root) / ".fase1" / "releases" / asset[0]


def policy_report(root, host=None):
    host = current() if host is None else host
    asset = release_asset(host)
    candidate = host["supervised_candidate"]
    family = host["family"]
    backend = {"linux": "Bubblewrap + Linux governor (separate qualification required)",
               "wsl": "WSL-specific filesystem, network and process isolation not qualified",
               "windows": "Job Objects and filesystem/network isolation not implemented",
               "macos": "macOS sandbox and process isolation not implemented"}.get(family, "unsupported")
    return {**host, "supervised_backend": backend,
            "supervised_qualification": "required" if candidate else "unsupported",
            "native_mode": "existing-linux-launcher" if candidate else "ordinary-upstream-only" if asset else "unsupported",
            "native_shell_and_paths": "OpenCode EnvironmentLocal / ShellSelect",
            "resources": resource_facts(host),
            "release": None if asset is None else {
                "tag": RELEASE, "revision": REVISION, "asset": asset[0],
                "url": "https://github.com/anomalyco/opencode/releases/download/" + RELEASE + "/" + asset[0],
                "archive_bytes": asset[1], "archive_sha256": asset[2],
                "local_archive_present": archive_path(root, asset).is_file(),
                "verified": False},
            "native_process_tree_supervised": False}


def cpu_count():
    try:
        value = len(os.sched_getaffinity(0))
    except (AttributeError, OSError):
        value = os.cpu_count()
    return max(1, value or 1)


def linux_capacity(cpus, available, *, root=Path("/sys/fs/cgroup"), membership=None):
    """Advisory effective capacity, never a claim of isolation or a hard quota.

    Inspect the current unified cgroup and its ancestors; missing controllers
    are unknown. The caller retains existing governor enforcement.
    """
    try:
        if membership is None:
            membership = next(line[3:] for line in Path("/proc/self/cgroup").read_text(
                encoding="ascii").splitlines() if line.startswith("0::"))
        parts = membership.split("/")
        if not membership.startswith("/") or any(p in (".", "..") for p in parts):
            return cpus, available
        root = root.resolve(strict=True)
        node = (root / membership.lstrip("/")).resolve(strict=True)
        if not node.is_relative_to(root):
            return cpus, available
    except (OSError, ValueError, RuntimeError, StopIteration):
        return cpus, available
    for path in (node, *node.parents):
        if not path.is_relative_to(root):
            break
        try:
            quota, period = (path / "cpu.max").read_text(encoding="ascii").split()
            if quota != "max" and int(quota) > 0 and int(period) > 0:
                cpus = max(1, min(cpus, int(quota) // int(period)))
        except (OSError, ValueError):
            pass
        try:
            maximum = (path / "memory.max").read_text(encoding="ascii").strip()
            used = int((path / "memory.current").read_text(encoding="ascii").strip())
            if maximum != "max" and int(maximum) >= 0 and used >= 0:
                headroom = max(0, int(maximum) - used)
                available = headroom if available is None else min(available, headroom)
        except (OSError, ValueError):
            pass
    return cpus, available


def resource_facts(host=None):
    host = current() if host is None else host
    cpus = cpu_count()
    available = None
    total = None
    if host["family"] in ("linux", "wsl"):
        try:
            for line in Path("/proc/meminfo").read_text(encoding="ascii").splitlines():
                fields = line.split()
                if len(fields) == 3 and fields[2] == "kB":
                    if fields[0] == "MemAvailable:":
                        available = int(fields[1]) * 1024
                    elif fields[0] == "MemTotal:":
                        total = int(fields[1]) * 1024
        except (OSError, ValueError):
            pass
        cpus, available = linux_capacity(cpus, available)
    elif host["family"] == "windows" and os.name == "nt":
        class MemoryStatus(ctypes.Structure):
            _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
                (name, ctypes.c_ulonglong) for name in
                ("total_phys", "avail_phys", "total_page", "avail_page",
                 "total_virtual", "avail_virtual", "avail_extended")]
        try:
            info = MemoryStatus()
            info.length = ctypes.sizeof(info)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(info)):
                total, available = info.total_phys, info.avail_phys
        except (AttributeError, OSError):
            pass
    elif host["family"] == "macos" and platform.system() == "Darwin":
        try:
            total = int(subprocess.check_output(["/usr/sbin/sysctl", "-n", "hw.memsize"],
                stderr=subprocess.DEVNULL, timeout=3).strip())
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
    return {"cpus": cpus, "mem_available_bytes": available, "mem_total_bytes": total,
            "kind": "advisory", "limits_enforced": False}


def ordinary_options(options, defaults):
    """A supervised selection must never degrade to ordinary native launch."""
    permitted = {"command", "project", "session_id", "continue_session", "native_only",
                 "native_release_archive"}
    return all(key in permitted or value == vars(defaults).get(key)
               for key, value in vars(options).items())


def _copy_exact(source, target, size, expected):
    digest = hashlib.sha256()
    copied = 0
    with source.open("rb") as incoming, target.open("xb") as outgoing:
        if not stat.S_ISREG(os.fstat(incoming.fileno()).st_mode):
            raise ValueError("Native release archive must be a regular file")
        while chunk := incoming.read(1024 * 1024):
            copied += len(chunk)
            if copied > size:
                raise ValueError("Native release archive exceeds pinned size")
            digest.update(chunk)
            outgoing.write(chunk)
    if copied != size or digest.hexdigest() != expected:
        raise ValueError("Native release archive size or SHA-256 mismatch")


def _copy_binary(source, destination, size):
    if not 0 < size < MAX_BINARY_BYTES:
        raise ValueError("Invalid native binary size")
    copied = 0
    with destination.open("xb") as output:
        while chunk := source.read(1024 * 1024):
            copied += len(chunk)
            if copied > size:
                raise ValueError("Native binary exceeds archive member size")
            output.write(chunk)
    if copied != size:
        raise ValueError("Incomplete native binary")
    if os.name != "nt":
        destination.chmod(0o700)


@contextmanager
def verified_native_binary(archive, asset):
    """Verify a private snapshot, extract only one fixed regular member.

    No archive entry path is used as an output path, and no extraction occurs
    before the entire archive matches the pinned release digest.
    """
    name, size, digest, member = asset
    archive = Path(archive).expanduser()
    if archive.is_symlink() or not archive.is_file():
        raise ValueError("Provide the matching official native release archive")
    with tempfile.TemporaryDirectory(prefix="cli-open-native-release-") as directory:
        directory = Path(directory)
        snapshot = directory / "archive"
        _copy_exact(archive, snapshot, size, digest)
        binary = directory / member
        if name.endswith(".zip"):
            with zipfile.ZipFile(snapshot) as package:
                matches = [entry for entry in package.infolist() if entry.filename == member]
                if len(matches) != 1:
                    raise ValueError("Missing or ambiguous native binary")
                entry = matches[0]
                kind = stat.S_IFMT(entry.external_attr >> 16)
                if entry.is_dir() or kind not in (0, stat.S_IFREG):
                    raise ValueError("Native archive member is not a regular file")
                with package.open(entry) as source:
                    _copy_binary(source, binary, entry.file_size)
        else:
            with tarfile.open(snapshot, "r:gz") as package:
                matches = [entry for entry in package.getmembers() if entry.name == member]
                if len(matches) != 1 or not matches[0].isfile():
                    raise ValueError("Missing or unsafe native binary")
                entry = matches[0]
                with package.extractfile(entry) as source:
                    _copy_binary(source, binary, entry.size)
        snapshot.unlink()
        yield binary


def launch_native(root, options, session_args, *, host=None):
    host = current() if host is None else host
    asset = release_asset(host)
    if asset is None:
        raise ValueError("No pinned upstream release for this platform")
    project = options.project.resolve(strict=True)
    if not project.is_dir():
        raise ValueError("Select an existing project directory")
    archive = getattr(options, "native_release_archive", None) or archive_path(root, asset)
    if not Path(archive).expanduser().is_file():
        raise ValueError("Native release archive missing. Use doctor to find the exact release asset and --native-release-archive to select it.")
    # Ordinary native mode retains the user's existing configuration, sessions,
    # providers and shell selection. It has no CLI_OPEN supervision guarantee.
    with verified_native_binary(archive, asset) as binary:
        try:
            return subprocess.run([str(binary), *session_args], cwd=project,
                                  env=dict(os.environ), shell=False, check=False).returncode
        except KeyboardInterrupt:
            return 130
