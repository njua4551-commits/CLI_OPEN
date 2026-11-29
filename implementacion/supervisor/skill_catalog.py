"""Search the Vercel catalog without installing packages or skills."""
import json
import re
import subprocess
from urllib.parse import urlencode

CATALOG = "https://skills.sh"
MAX_RESPONSE = 65536
MAX_RESULTS = 10


def discover(query):
    if query is None:
        return {"catalog": CATALOG}
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 +_.#-]{0,79}", query):
        raise ValueError("Use a public topic of up to 80 characters.")
    url = CATALOG + "/api/search?" + urlencode({"q": query, "limit": MAX_RESULTS})
    result = subprocess.run(
        ["/usr/bin/curl", "--disable", "--fail", "--silent", "--noproxy", "*",
         "--proto", "=https", "--max-time", "10", "--max-filesize", str(MAX_RESPONSE), url],
        env={"PATH": "/usr/bin:/bin"}, stdin=subprocess.DEVNULL,
        capture_output=True, timeout=12,
    )
    if result.returncode or len(result.stdout) > MAX_RESPONSE:
        raise ValueError("Skills catalog lookup failed.")
    try:
        data = json.loads(result.stdout)
    except (ValueError, RecursionError):
        raise ValueError("Skills catalog returned invalid JSON.") from None
    if not isinstance(data, dict) or not isinstance(data.get("skills"), list):
        raise ValueError("Skills catalog returned an unexpected response.")
    matches = []
    for item in data["skills"][:MAX_RESULTS]:
        if not isinstance(item, dict):
            continue
        entry = {key: item.get(key) for key in ("id", "name", "source")}
        if all(isinstance(value, str) and 0 < len(value) <= 256 for value in entry.values()):
            matches.append(entry)
    return {"catalog": CATALOG, "skills": matches}
