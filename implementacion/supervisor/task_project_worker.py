"""Dispatch a read or native ripgrep request against the private snapshot."""
import os
from pathlib import Path
import resource
import runpy
import sys

state, host_net, host_pid, action, name, *args = sys.argv[1:]
if (os.readlink("/proc/self/ns/net") == host_net or os.readlink("/proc/self/ns/pid") == host_pid
        or set(os.environ) - {"PATH", "LC_CTYPE", "PWD"} or Path(state).exists()):
    raise SystemExit(3)
root = Path("/snapshot")
target = (root / name).resolve(strict=True)
if not target.is_relative_to(root):
    raise SystemExit(2)
if action == "read":
    start, count = map(int, args)
    limit = runpy.run_path("/workspace_limits.py")["MAX_FILE"]
    if not target.is_file() or not 0 <= start <= limit or not 0 <= count <= limit:
        raise SystemExit(2)
    with target.open("rb") as stream:
        stream.seek(start)
        sys.stdout.buffer.write(stream.read(count))
    raise SystemExit(0)
if action != "search" or not target.is_dir() or not args or args[0] != "--no-config":
    raise SystemExit(2)
if len(args) > 32 or any(len(arg.encode()) > 2048 for arg in args):
    raise SystemExit(2)
if "--" in args:
    index = args.index("--")
    flags, operands = args[:index], args[index + 1:]
    if len(operands) != 2:
        raise SystemExit(2)
    leaf = operands[1]
    if leaf != "." and (Path(leaf).name != leaf or leaf == ".." or not (target / leaf).is_file()):
        raise SystemExit(2)
else:
    flags, operands = args[:-1], [args[-1]]
    if "--files" not in flags or operands != ["."]:
        raise SystemExit(2)
allowed = {"--no-config", "--files", "--json", "--hidden", "--no-messages", "--fixed-strings", "--ignore-case"}
if any(flag not in allowed and not flag.startswith("--glob=") for flag in flags):
    raise SystemExit(2)
os.chdir(target)
resource.setrlimit(resource.RLIMIT_CPU, (3, 3))
os.execve("/usr/bin/rg", ["rg", *args], {"PATH": "/usr/bin:/bin"})
