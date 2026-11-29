"""Load an explicitly selected, data-only loopback provider profile."""
import json
import os
import re
import stat


class InvalidProfile(ValueError):
    """A local profile could not be used."""


def load(path):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise InvalidProfile("Local provider profile must be a regular file.")
            raw = stream.read(2049)
    except OSError:
        raise InvalidProfile("Could not open the local provider profile.") from None
    if len(raw) > 2048:
        raise InvalidProfile("Local provider profile exceeds 2048 bytes.")
    try:
        pairs = json.loads(raw, object_pairs_hook=tuple)
    except (ValueError, RecursionError):
        raise InvalidProfile("Local provider profile must contain valid JSON.") from None
    if not isinstance(pairs, tuple) or len(pairs) != 2 or {key for key, _ in pairs} != {"port", "model"}:
        raise InvalidProfile("Local provider profile requires exactly port and model.")
    profile = dict(pairs)
    port, model = profile["port"], profile["model"]
    if type(port) is not int or not 1 <= port <= 65535:
        raise InvalidProfile("Local provider port must be an integer from 1 to 65535.")
    if not isinstance(model, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,127}", model):
        raise InvalidProfile("Local provider model ID is invalid.")
    return port, model
