"""Private, single-owner SQLite ledger for one authorized loopback task."""
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import time


def validate_ancestors(path):
    if path.resolve(strict=True) != path:
        raise ValueError("unsafe task state path")
    system_owner = Path(path.anchor).stat().st_uid
    for ancestor in (path, *path.parents):
        info = ancestor.lstat()
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid not in (system_owner, os.geteuid())
                or (info.st_mode & 0o022 and not info.st_mode & stat.S_ISVTX)):
            raise ValueError("untrusted task state ancestor")


def connect(path, expected):
    def check():
        info = path.lstat()
        if ((info.st_dev, info.st_ino) != expected or not stat.S_ISREG(info.st_mode)
                or info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o600 or info.st_nlink != 1):
            raise ValueError("task state identity changed")

    check()
    db = sqlite3.connect(path.absolute().as_uri() + "?mode=rw", uri=True)
    try:
        check()
    except BaseException:
        db.close()
        raise
    return db


class Ledger:
    @classmethod
    @contextmanager
    def open(cls, path, identity, settings, seconds, *, create=False, owner=None, credential=None, binding=None):
        if owner is not None and (
            not re.fullmatch(r"ses_[A-Za-z0-9_-]{1,128}", owner[0])
            or not re.fullmatch(r"wrk_[A-Za-z0-9_-]{1,128}", owner[1])
            or not isinstance(credential, bytes)
        ):
            raise ValueError("invalid task owner profile")
        if binding is not None:
            scope = binding.get("scope") if isinstance(binding, dict) else None
            fields = {"source", "source_directory", "source_version", "source_digest",
                      "workspace_directory", "native_database", "policy", "scope", "recovery_key", "resource_mode"}
            if isinstance(binding, dict) and "inference_budget" in binding:
                fields.add("inference_budget")
            if isinstance(binding, dict) and "loop_guard" in binding:
                fields.add("loop_guard")
                guard = binding["loop_guard"]
                if (not isinstance(guard, list) or len(guard) != 2 or type(guard[0]) is not int
                        or not 2 <= guard[0] <= 8 or type(guard[1]) is not bool):
                    raise ValueError("invalid loop guard binding")
            if scope in ("synthetic-mcp:allow", "synthetic-mcp:deny"):
                fields.add("receipts")
                if "max_mcp_calls" in binding:
                    limit = binding["max_mcp_calls"]
                    if type(limit) is not int or not 1 <= limit <= 8:
                        raise ValueError("invalid synthetic MCP call limit")
                    fields.add("max_mcp_calls")
            if isinstance(binding, dict) and "prompt_sha256" in binding:
                if (not create or scope not in ("read:input.txt", "project:read") or binding.get("resource_mode") != "enforce"
                        or not isinstance(binding["prompt_sha256"], str)
                        or not re.fullmatch(r"[0-9a-f]{64}", binding["prompt_sha256"])):
                    raise ValueError("invalid fresh user-instruction binding")
                fields.add("prompt_sha256")
            if isinstance(binding, dict) and any(key in binding for key in ("skills_sha256", "delegation", "read_batch")):
                if "prompt_sha256" not in fields or "remote_url" in binding:
                    raise ValueError("invalid optional local task binding")
                if "read_batch" in binding:
                    if not settings[3].endswith("|responses") or binding["read_batch"] is not True:
                        raise ValueError("invalid local read batch binding")
                    fields.add("read_batch")
                    if "read_batch_output_bytes" in binding:
                        limit = binding["read_batch_output_bytes"]
                        if type(limit) is not int or not 512 <= limit <= 32768:
                            raise ValueError("invalid local read batch output limit")
                        fields.add("read_batch_output_bytes")
                if "skills_sha256" in binding:
                    digest = binding["skills_sha256"]
                    if (not settings[3].endswith("|responses") or not isinstance(digest, str)
                            or not re.fullmatch(r"[0-9a-f]{64}", digest)):
                        raise ValueError("invalid local skill binding")
                    fields.add("skills_sha256")
                if "delegation" in binding:
                    delegation = binding["delegation"]
                    if (settings[3].endswith("|responses") or not isinstance(delegation, dict)
                            or set(delegation) not in ({"mode", "instructions_sha256"},
                                                       {"mode", "instructions_sha256", "observation_bytes"})
                            or delegation["mode"] not in ("auto", "manual")
                            or not isinstance(delegation["instructions_sha256"], str)
                            or not re.fullmatch(r"[0-9a-f]{64}", delegation["instructions_sha256"])
                            or type(delegation.get("observation_bytes", 1024)) is not int
                            or not 1 <= delegation.get("observation_bytes", 1024) <= 16384):
                        raise ValueError("invalid local delegation binding")
                    fields.add("delegation")
            if isinstance(binding, dict) and "allowed_tools" in binding:
                # This optional binding records a narrowed fresh project profile.
                # Never accept it for recovery, remote, MCP, batch or delegation.
                tools = binding["allowed_tools"]
                skill = ["skill"] if "skills_sha256" in fields else []
                expected = [list(search) + ["read"] + skill
                            for search in ((), ("glob",), ("grep",), ("glob", "grep"))]
                if (not create or scope != "project:read" or "prompt_sha256" not in fields
                        or binding.get("resource_mode") != "enforce"
                        or any(key in binding for key in ("remote_url", "delegation", "read_batch",
                                                         "read_batch_output_bytes", "receipts", "max_mcp_calls"))
                        or not isinstance(tools, list) or tools not in expected):
                    raise ValueError("invalid narrowed project tool binding")
                fields.add("allowed_tools")
            if isinstance(binding, dict) and "remote_url" in binding:
                if (not create or scope != "read:input.txt" or binding.get("resource_mode") != "enforce"
                        or not isinstance(binding["remote_url"], str)
                        or not binding["remote_url"].startswith("https://")
                        or len(binding["remote_url"]) > 512
                        or not settings[3].endswith("|https|" + binding["remote_url"]) or settings[4] != 443):
                    raise ValueError("invalid remote task binding")
                fields.add("remote_url")
            if (owner is None or not isinstance(binding, dict)
                    or set(binding) != fields
                    or binding["resource_mode"] not in ("off", "advisory", "enforce")
                    or scope not in ("read:input.txt", "synthetic-mcp:allow", "synthetic-mcp:deny", "project:read")
                    or (scope == "project:read" and "prompt_sha256" not in binding)):
                raise ValueError("invalid supervised task binding")
            binding = json.dumps(binding, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
            if len(binding) > 8192:
                raise ValueError("supervised task binding too large")
        path = Path(path).absolute()
        validate_ancestors(path.parent)
        parent = path.parent.lstat()
        if (not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", identity)
                or not stat.S_ISDIR(parent.st_mode)
                or parent.st_uid != os.geteuid() or parent.st_mode & 0o077):
            raise ValueError("invalid task identity or state directory")
        flags = os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK
        fd = os.open(path, flags | (os.O_CREAT | os.O_EXCL if create else 0), 0o600)
        try:
            info = os.fstat(fd)
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
                    or stat.S_IMODE(info.st_mode) != 0o600 or info.st_nlink != 1):
                raise ValueError("unsafe task state file")
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            signature = (info.st_dev, info.st_ino)
            db = connect(path, signature)
            try:
                ledger = cls(db, identity, settings, seconds, create, owner, credential, binding)
            finally:
                db.close()
            ledger.path = path
            ledger.signature = signature
            yield ledger
        finally:
            os.close(fd)

    def __init__(self, db, identity, settings, seconds, create, owner, credential, binding=None):
        self.requests, self.input_bytes, self.output_tokens, self.model, self.port = settings
        self.fresh_instruction = binding is not None and "prompt_sha256" in json.loads(binding)
        self.interactive = self.model.endswith("|interactive")
        self.native_family = self.model.startswith("native-family:")
        self.native_inflight = 1
        if self.native_family:
            profile = re.fullmatch(r"native-family:[a-f0-9]{64}(?::([0-9]{1,2}))?", self.model)
            if owner is not None or binding is not None or profile is None:
                raise ValueError("invalid native family ledger profile")
            if profile[1] is not None:
                self.native_inflight = int(profile[1])
                if not 2 <= self.native_inflight <= 32:
                    raise ValueError("invalid native inflight limit")
        if self.interactive and (not create or owner is None or binding is not None):
            raise ValueError("interactive ledger must be fresh, owned and local")
        if db.execute("PRAGMA quick_check").fetchone() != ("ok",):
            raise ValueError("invalid task database")
        version = 2 if binding is not None else int(owner is not None)
        if create:
            now = time.time()
            # Include schema creation in the admission transaction.
            db.executescript("""
                BEGIN IMMEDIATE;
                CREATE TABLE task (
                    identity TEXT PRIMARY KEY, request_limit INTEGER NOT NULL,
                    byte_limit INTEGER NOT NULL, token_limit INTEGER NOT NULL,
                    model TEXT NOT NULL, port INTEGER NOT NULL, seconds INTEGER NOT NULL,
                    started REAL NOT NULL, expires REAL NOT NULL,
                    closed INTEGER NOT NULL DEFAULT 0 CHECK(closed IN (0, 1))
                );
                CREATE TABLE operation (
                    id INTEGER PRIMARY KEY,
                    input_bytes INTEGER NOT NULL CHECK(input_bytes > 0),
                    output_limit INTEGER NOT NULL CHECK(output_limit > 0),
                    status TEXT NOT NULL CHECK(status IN
                        ('reserved', 'uncertain', 'failed', 'cancelled', 'complete')),
                    prompt_tokens INTEGER CHECK(prompt_tokens >= 0),
                    completion_tokens INTEGER CHECK(completion_tokens >= 0)
                );
            """)
            if self.native_family:
                db.execute("""CREATE TABLE native_family_request (
                    operation INTEGER PRIMARY KEY REFERENCES operation(id),
                    request_key TEXT NOT NULL UNIQUE,
                    session_id TEXT NOT NULL,
                    kind TEXT NOT NULL
                )""")
                db.execute("""CREATE TABLE native_family_effect (
                    effect_key TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('reserved','complete','uncertain'))
                )""")
            if self.interactive:
                db.execute("CREATE TABLE interactive_request (digest TEXT PRIMARY KEY NOT NULL)")
                # Only a fully validated SSE settlement can release unused output.
                db.execute("""CREATE TABLE interactive_completion (
                    operation INTEGER PRIMARY KEY REFERENCES operation(id),
                    finish_reason TEXT NOT NULL CHECK(finish_reason IN ('stop','length'))
                )""")
            db.execute("INSERT INTO task VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)",
                       (identity, *settings, seconds, now, now + seconds))
            if owner is not None:
                if binding is None:
                    db.execute("PRAGMA user_version = 1")
                    db.execute("CREATE TABLE task_owner (session TEXT NOT NULL, workspace TEXT NOT NULL)")
                    db.execute("INSERT INTO task_owner VALUES (?, ?)", owner)
                else:
                    db.execute("PRAGMA user_version = 2")
                    db.execute("""CREATE TABLE task_owner (
                        session TEXT NOT NULL, workspace TEXT NOT NULL, binding TEXT NOT NULL
                    )""")
                    db.execute("INSERT INTO task_owner VALUES (?, ?, ?)", (*owner, binding))
                db.execute("CREATE TABLE listener_credential (digest BLOB NOT NULL PRIMARY KEY)")
        if self.native_family:
            tables = db.execute("SELECT name FROM sqlite_schema WHERE type='table' AND name IN ('native_family_request','native_family_effect')").fetchall()
            if len(tables) != 2:
                raise ValueError("native family ledger schema missing")
        if db.execute("PRAGMA user_version").fetchone() != (version,):
            raise ValueError("task ownership mode mismatch")
        expires = self.validate_persisted(db, identity, settings, seconds,
                                          recovery=binding is not None and not create)
        self.expires = expires
        with db:
            if owner is not None:
                expected = tuple(owner) if binding is None else (*owner, binding)
                if db.execute("SELECT * FROM task_owner LIMIT 2").fetchall() != [expected]:
                    raise ValueError("task owner mismatch")
                digest = hashlib.sha256(credential).digest()
                if db.execute("INSERT OR IGNORE INTO listener_credential VALUES (?)", (digest,)).rowcount != 1:
                    raise ValueError("task listener credential was already used")
            db.execute("UPDATE operation SET status = 'uncertain' WHERE status = 'reserved'")
            if self.native_family:
                db.execute("UPDATE native_family_effect SET status='uncertain' WHERE status='reserved'")

    @classmethod
    def validate_persisted(cls, db, identity, settings, seconds, *, recovery=False):
        """Read-only predicate shared with supervisor preflight.

        A positive result is not admission: Ledger.open still performs its
        integrity, ownership and listener transaction under the existing lock.
        """
        rows = db.execute("SELECT * FROM task").fetchall()
        if len(rows) != 1:
            raise ValueError("invalid task state")
        *saved, started, expires, closed = rows[0]
        if (tuple(saved) != (identity, *settings, seconds)
                or closed != 0 or expires != started + seconds or not started <= time.time() < expires):
            raise ValueError("task profile mismatch, closed or expired")
        if any(used > limit for used, limit in zip(cls.reserved(db), settings[:3])):
            raise ValueError("inconsistent persisted budget")
        if recovery:
            if any(used >= limit for used, limit in zip(cls.reserved(db), settings[:3])):
                raise ValueError("supervised task budget exhausted")
            if db.execute("SELECT 1 FROM operation WHERE status != 'complete' LIMIT 1").fetchone():
                raise ValueError("supervised task has an unresolved operation")
        return expires

    @staticmethod
    def reserved(db):
        # Keep historical/noninteractive accounting unchanged. For fresh
        # interactive ledgers, complete validated usage replaces the held cap;
        # missing, inconsistent, failed and uncertain outcomes retain it.
        if db.execute("SELECT 1 FROM sqlite_schema WHERE type='table' AND name='interactive_completion'").fetchone():
            return db.execute("""
                SELECT count(*), coalesce(sum(input_bytes), 0),
                       coalesce(sum(CASE WHEN o.status='complete'
                           AND c.operation IS NOT NULL
                           AND typeof(o.completion_tokens)='integer'
                           AND o.completion_tokens BETWEEN 0 AND o.output_limit
                           THEN o.completion_tokens ELSE o.output_limit END), 0)
                FROM operation o LEFT JOIN interactive_completion c ON c.operation=o.id
            """).fetchone()
        return db.execute("""
            SELECT count(*), coalesce(sum(input_bytes), 0), coalesce(sum(output_limit), 0)
            FROM operation
        """).fetchone()

    @contextmanager
    def connection(self):
        db = connect(self.path, self.signature)
        try:
            with db:
                yield db
        finally:
            db.close()

    def reserve(self, size, tokens, *, responses_body=None, request_key=None, denied=lambda _: None):
        if self.native_family:
            raise ValueError("native family requires bound admission")
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            requests, input_bytes, output_tokens = self.reserved(db)
            # Standalone Responses clients have no native journal. When the
            # supervisor installed one, bind this reservation to its exact wire
            # payload in the same transaction that consumes the provider budget.
            if responses_body is not None and db.execute(
                    "SELECT 1 FROM sqlite_schema WHERE type = 'table' AND name = 'native_tool_round'").fetchone():
                pending = db.execute(
                    "SELECT id, request_hash FROM native_tool_round WHERE status = 'pending' LIMIT 2"
                ).fetchall()
                if pending != [(requests + 1, hashlib.sha256(responses_body).hexdigest())]:
                    return denied("journal_binding")
            # Never dispatch another remote operation after uncertainty.
            if ("|https|" in self.model or self.fresh_instruction or self.interactive) and db.execute(
                    "SELECT 1 FROM operation WHERE status != 'complete' LIMIT 1").fetchone():
                return denied("unresolved_operation")
            if db.execute("SELECT closed FROM task").fetchone() != (0,) or time.time() >= self.expires:
                return denied("task_lifetime")
            for field, used, maximum in (("task_requests", requests + 1, self.requests),
                                         ("task_input_bytes", input_bytes + size, self.input_bytes),
                                         ("task_output_tokens", output_tokens + tokens, self.output_tokens)):
                if used > maximum:
                    return denied(field)
            if self.interactive:
                if not isinstance(request_key, str) or not re.fullmatch(r"[a-f0-9]{64}", request_key):
                    return denied("interactive_request_identity")
                if db.execute("SELECT 1 FROM interactive_request WHERE digest = ?", (request_key,)).fetchone():
                    return denied("duplicate_request")
                db.execute("INSERT INTO interactive_request VALUES (?)", (request_key,))
            return db.execute(
                "INSERT INTO operation (input_bytes, output_limit, status) VALUES (?, ?, 'reserved')",
                (size, tokens),
            ).lastrowid

    def finish(self, operation, status, usage, *, finish_reason=None):
        if self.native_family:
            raise ValueError("native family requires bound settlement")
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            if self.interactive and status == "complete":
                row = db.execute("SELECT output_limit FROM operation WHERE id=? AND status='reserved'",
                                 (operation,)).fetchone()
                if (row is None or finish_reason not in ("stop", "length")
                        or len(usage) != 2 or any(type(n) is not int or not 0 <= n < 2**31 for n in usage)
                        or usage[1] > row[0]):
                    raise ValueError("interactive completion has no validated usage")
                db.execute("INSERT INTO interactive_completion VALUES (?, ?)", (operation, finish_reason))
            elif finish_reason is not None:
                raise ValueError("unexpected interactive terminal reason")
            if db.execute(
                """UPDATE operation SET status = ?, prompt_tokens = ?, completion_tokens = ?
                   WHERE id = ? AND status = 'reserved'""", (status, *usage, operation)
            ).rowcount != 1:
                raise ValueError("operation is not reserved")
            if usage[1] is not None and db.execute(
                "SELECT completion_tokens > output_limit FROM operation WHERE id = ?", (operation,)
            ).fetchone() == (1,):
                db.execute("UPDATE task SET closed = 1")


    def native_reserve(self, session_id, kind, request_key, size, tokens):
        """Reserve before dispatch; the caller must bind identity via NativeFamily."""
        if not self.native_family or kind not in ("primary", "title", "generate", "compaction"):
            raise ValueError("invalid native admission")
        if (not re.fullmatch(r"ses_[A-Za-z0-9_-]{1,128}", session_id)
                or not re.fullmatch(r"[a-f0-9]{64}", request_key)
                or type(size) is not int or type(tokens) is not int or size <= 0 or tokens <= 0):
            raise ValueError("invalid native reservation")
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            self.native_check(db)
            if db.execute("SELECT 1 FROM native_family_request WHERE request_key=?", (request_key,)).fetchone():
                raise ValueError("duplicate native request")
            used = self.reserved(db)
            if any(a + b > c for a, b, c in zip(used, (1, size, tokens),
                                                   (self.requests, self.input_bytes, self.output_tokens))):
                raise ValueError("native budget exhausted")
            operation = db.execute(
                "INSERT INTO operation(input_bytes,output_limit,status) VALUES(?,?,'reserved')",
                (size, tokens)).lastrowid
            db.execute("INSERT INTO native_family_request VALUES(?,?,?,?)",
                       (operation, request_key, session_id, kind))
            return operation

    def native_check(self, db):
        if not self.native_family or db.execute("SELECT closed FROM task").fetchone() != (0,) or time.time() >= self.expires:
            raise ValueError("native family closed or expired")
        # Every pending operation holds its full budget. Uncertain operations
        # permanently close admission, including abandoned work after restart.
        if (db.execute("SELECT 1 FROM operation WHERE status NOT IN ('complete','reserved') LIMIT 1").fetchone()
                or db.execute("SELECT 1 FROM native_family_effect WHERE status NOT IN ('complete','reserved') LIMIT 1").fetchone()):
            raise ValueError("unresolved native operation")
        active = db.execute("SELECT count(*) FROM operation WHERE status='reserved'").fetchone()[0]
        active += db.execute("SELECT count(*) FROM native_family_effect WHERE status='reserved'").fetchone()[0]
        if active >= self.native_inflight:
            raise ValueError("unresolved native operation: inflight limit")

    def native_settle(self, operation, session_id, request_key, usage):
        if not self.native_family:
            raise ValueError("not a native family")
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("""SELECT o.output_limit FROM operation o JOIN native_family_request n
                ON n.operation=o.id WHERE o.id=? AND n.session_id=? AND n.request_key=? AND o.status='reserved'""",
                             (operation, session_id, request_key)).fetchone()
            if row is None:
                raise ValueError("native reservation identity mismatch")
            valid = (isinstance(usage, (tuple, list)) and len(usage) == 2
                     and all(type(n) is int and 0 <= n < 2**31 for n in usage)
                     and usage[1] <= row[0])
            if valid:
                db.execute("UPDATE operation SET status='complete',prompt_tokens=?,completion_tokens=? WHERE id=?",
                           (*usage, operation))
            else:
                db.execute("UPDATE operation SET status='uncertain' WHERE id=?", (operation,))
            # Even successful native settlements retain the original cap.
            return valid

    def native_reserve_effect(self, session_id, key, limit):
        if (not self.native_family or type(limit) is not int or not 1 <= limit <= 1024
                or not re.fullmatch(r"ses_[A-Za-z0-9_-]{1,128}", session_id)
                or not re.fullmatch(r"[a-f0-9]{64}", key)):
            raise ValueError("invalid native effect")
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            self.native_check(db)
            if db.execute("SELECT count(*) FROM native_family_effect").fetchone()[0] >= limit:
                raise ValueError("native effect budget exhausted")
            if db.execute("INSERT OR IGNORE INTO native_family_effect VALUES(?,?,'reserved')",
                          (key, session_id)).rowcount != 1:
                raise ValueError("duplicate native effect")

    def native_settle_effect(self, session_id, key, *, completed):
        if not self.native_family or type(completed) is not bool:
            raise ValueError("invalid native effect settlement")
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("""UPDATE native_family_effect SET status=? WHERE effect_key=?
                AND session_id=? AND status='reserved'""",
                          ("complete" if completed else "uncertain", key, session_id)).rowcount != 1:
                raise ValueError("native effect identity mismatch")
