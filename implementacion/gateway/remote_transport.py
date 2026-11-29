"""Explicit, fixed HTTPS Chat Completions destination for the trusted gateway.

No model-selected destination, proxy, redirect, retry, or credential forwarding
from the downstream request. The operator authorizes disclosure and any charges.
Only the trusted gateway receives the remote API key.
"""
import http.client
import re
import ssl
from urllib.parse import urlsplit

KEY_ENV = "CLI_OPEN_REMOTE_API_KEY"
HOST = re.compile(r"(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z](?:[a-z0-9-]{0,61}[a-z0-9])?", re.ASCII)
ROUTE = re.compile(r"/(?:[A-Za-z0-9_-]+/)*chat/completions", re.ASCII)


def destination(value):
    """Require a canonical DNS name, HTTPS/443, exact endpoint, no URL secrets."""
    if not isinstance(value, str) or len(value) > 512 or not value.isascii():
        raise ValueError("invalid remote endpoint")
    if any(ord(char) <= 32 or ord(char) >= 127 for char in value):
        raise ValueError("invalid remote endpoint")
    parsed = urlsplit(value)
    if (parsed.scheme != "https" or not parsed.hostname or not HOST.fullmatch(parsed.hostname)
            or parsed.netloc != parsed.hostname or not ROUTE.fullmatch(parsed.path)
            or parsed.query or parsed.fragment or value != f"https://{parsed.hostname}{parsed.path}"):
        raise ValueError("expected a canonical HTTPS Chat Completions endpoint")
    return parsed.hostname, parsed.path


def credential(value):
    if not isinstance(value, str) or not re.fullmatch(r"[\x21-\x7e]{8,4096}", value):
        raise ValueError("missing or invalid remote API credential")
    return value


def connection(url, key, timeout):
    host, path = destination(url)
    context = ssl.create_default_context()
    return (http.client.HTTPSConnection(host, 443, timeout=timeout, context=context), path,
            {"Content-Type": "application/json", "Authorization": "Bearer " + credential(key)})
