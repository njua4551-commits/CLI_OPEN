"""N09 candidate adapter to the existing durable task ledger (POSIX only).

A trusted native host must supply verified ancestry, final destination and
operation identity. This module does not authenticate a provider or dispatch.
"""
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import re
import runpy

Ledger = runpy.run_path(str(Path(__file__).with_name("task_ledger.py")))["Ledger"]
SESSION = re.compile(r"ses_[A-Za-z0-9_-]{1,128}")
DIGEST = re.compile(r"[a-f0-9]{64}")


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                                     separators=(",", ":")).encode()).hexdigest()


class NativeFamily:
    @classmethod
    @contextmanager
    def open(cls, path, *, root, location_digest, targets, requests, input_bytes,
             output_tokens, effects, seconds, create=False, max_inflight=1):
        if (not isinstance(root, str) or not SESSION.fullmatch(root)
                or not isinstance(location_digest, str) or not DIGEST.fullmatch(location_digest)
                or not isinstance(targets, (tuple, list)) or not 1 <= len(targets) <= 32
                or any(not isinstance(t, (tuple, list)) or len(t) != 3
                       or any(not isinstance(v, str) or not v.strip() or len(v) > 256 for v in t[:2])
                       or not isinstance(t[2], str) or not DIGEST.fullmatch(t[2]) for t in targets)):
            raise ValueError("invalid native family scope")
        allowed = frozenset(tuple(t) for t in targets)
        if len(allowed) != len(targets):
            raise ValueError("duplicate native target")
        for value, maximum in ((requests, 1024), (input_bytes, 2**31-1),
                               (output_tokens, 2**31-1), (effects, 1024), (seconds, 86400)):
            if type(value) is not int or not 1 <= value <= maximum:
                raise ValueError("invalid native family budget")
        if type(max_inflight) is not int or not 1 <= max_inflight <= 32:
            raise ValueError("invalid native inflight limit")
        identity = [root, location_digest, sorted(allowed), effects]
        if max_inflight != 1:
            identity.append(max_inflight)
        fingerprint = digest(identity)
        mode = "native-family:" + fingerprint
        if max_inflight != 1:
            mode += ":" + str(max_inflight)
        settings = (requests, input_bytes, output_tokens, mode, 0)
        with Ledger.open(path, fingerprint, settings, seconds, create=create) as ledger:
            yield cls(ledger, root, location_digest, allowed, effects)

    def __init__(self, ledger, root, location_digest, targets, effects):
        self.ledger = ledger
        self.root = root
        self.location_digest = location_digest
        self.targets = targets
        self.effects = effects

    def member(self, ancestry, location_digest):
        # Root-to-leaf chain must be resolved from native storage by the host,
        # never taken from model text or headers. Bound depth and reject cycles.
        if (not isinstance(ancestry, (tuple, list)) or not 1 <= len(ancestry) <= 8
                or any(not isinstance(s, str) or not SESSION.fullmatch(s) for s in ancestry)
                or ancestry[0] != self.root or len(set(ancestry)) != len(ancestry)
                or location_digest != self.location_digest):
            raise ValueError("native family scope mismatch")
        return ancestry[-1]

    def authorize(self, ancestry, location_digest, target=None):
        """Read-only preflight; dispatch still needs a separate durable reservation."""
        self.member(ancestry, location_digest)
        if target is not None and (not isinstance(target, (tuple, list)) or len(target) != 3
                or any(not isinstance(v, str) for v in target) or tuple(target) not in self.targets):
            raise ValueError("native destination not authorized")
        with self.ledger.connection() as db:
            self.ledger.native_check(db)
            if target is not None and any(
                used >= limit for used, limit in zip(
                    self.ledger.reserved(db),
                    (self.ledger.requests, self.ledger.input_bytes, self.ledger.output_tokens),
                )
            ):
                raise ValueError("native request budget exhausted")

    def reserve(self, ancestry, location_digest, *, target, kind, attempt_key, size, tokens):
        member = self.member(ancestry, location_digest)
        if (not isinstance(target, (tuple, list)) or len(target) != 3
                or any(not isinstance(v, str) for v in target) or tuple(target) not in self.targets
                or not isinstance(attempt_key, str) or not DIGEST.fullmatch(attempt_key)):
            raise ValueError("native destination or attempt not authorized")
        # Attempt digest comes from trusted dispatch; never persist payloads.
        key = digest([member, kind, list(target), attempt_key])
        operation = self.ledger.native_reserve(member, kind, key, size, tokens)
        return operation, member, key

    def settle(self, receipt, *, validated_usage):
        return self.ledger.native_settle(*receipt, validated_usage)

    def reserve_effect(self, ancestry, location_digest, effect_key):
        member = self.member(ancestry, location_digest)
        if not isinstance(effect_key, str) or not DIGEST.fullmatch(effect_key):
            raise ValueError("invalid native effect key")
        key = digest([member, effect_key])
        self.ledger.native_reserve_effect(member, key, self.effects)
        return member, key

    def settle_effect(self, receipt, *, completed):
        self.ledger.native_settle_effect(*receipt, completed=completed)


    @contextmanager
    def dispatch(self, ancestry, location_digest, *, target, kind, attempt_key, size, tokens):
        """Trusted transport boundary: reserve before I/O, settle only verified terminal usage.

        The caller must keep this scope open through stream completion.
        Exceptions, cancellation and missing terminal evidence fail closed.
        """
        receipt = self.reserve(ancestry, location_digest, target=target, kind=kind,
                               attempt_key=attempt_key, size=size, tokens=tokens)
        usage = None
        reported = False
        invalid = False

        def terminal(validated_usage):
            nonlocal usage, reported, invalid
            if reported:
                invalid = True
                usage = None
                raise ValueError("duplicate terminal usage")
            reported = True
            # Snapshot terminal counters so mutable caller data cannot change evidence.
            if (not isinstance(validated_usage, (tuple, list))
                    or len(validated_usage) != 2
                    or any(type(n) is not int or not 0 <= n < 2**31 for n in validated_usage)):
                invalid = True
                raise ValueError("invalid terminal usage")
            usage = tuple(validated_usage)

        try:
            yield terminal
        except BaseException:
            self.settle(receipt, validated_usage=None)
            raise
        else:
            if not self.settle(receipt, validated_usage=None if invalid else usage):
                raise ValueError("native dispatch terminal evidence uncertain")

    @contextmanager
    def effect(self, ancestry, location_digest, effect_key):
        """Reserve a trusted tool effect before execution; exceptions fail closed."""
        receipt = self.reserve_effect(ancestry, location_digest, effect_key)
        try:
            yield
        except BaseException:
            self.settle_effect(receipt, completed=False)
            raise
        else:
            self.settle_effect(receipt, completed=True)
