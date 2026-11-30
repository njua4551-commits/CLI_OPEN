"""Incomplete recovery is rejected before SDK verification or resource admission."""
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import runpy
import sqlite3
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(os.name == "posix" and getattr(os, "geteuid", lambda: 0)() != 0,
                     "unprivileged POSIX task state required")
class RecoveryPreflightTests(unittest.TestCase):
    def test_empty_or_short_ledger_rejected_before_expensive_setup(self):
        owner = runpy.run_path(str(ROOT / "implementacion/supervisor/task_owner.py"))
        run = owner["run_owned"]
        globals_ = run.__globals__
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            source = root / "source.txt"
            source.write_text("fixture")
            state = root / "state"
            state.mkdir(mode=0o700)
            ledger = state / "task.sqlite"
            options = SimpleNamespace(
                seconds=75, admission_wait=0, synthetic_mcp=None, remote_url=None,
                approve_remote=False, port=8080, identity="fixture", state=state,
                recover=True, resource_limits="enforce", source=source)
            budget = {"task_requests": 3, "task_input_bytes": 4096, "task_output_tokens": 512}
            original = runpy.run_path
            def load(path, *args, **kwargs):
                if Path(path).name == "runtime_integrity.py":
                    self.fail("invalid state reached SDK preflight")
                return original(path, *args, **kwargs)
            for content in (b"", b"not a database"):
                ledger.write_bytes(content)
                ledger.chmod(0o600)
                with patch.dict(os.environ, {"CLI_OPEN_TASK_RECOVERY_TOKEN": "a" * 32}), \
                     patch.object(globals_["platform"], "system", return_value="Linux"), \
                     patch.object(globals_["platform"], "machine", return_value="x86_64"), \
                     patch.dict(globals_["TEXT_BUDGETS"], {"native_budget": lambda *a, **k: budget}), \
                     patch.dict(globals_["RESOURCE_LIMITS"], {"admit": lambda *a, **k: self.fail("invalid state admitted")}), \
                     patch.object(runpy, "run_path", side_effect=load), ExitStack() as stack:
                    with self.assertRaisesRegex(owner["EnvironmentUnavailable"], "Incomplete supervised recovery state"):
                        run(options, lambda *a, **k: self.fail("sandbox called"), stack)
                self.assertEqual(ledger.read_bytes(), content)
                self.assertEqual(list(state.iterdir()), [ledger])

    def test_terminal_recovery_reuses_ledger_predicate_before_setup(self):
        owner = runpy.run_path(str(ROOT / "implementacion/supervisor/task_owner.py"))
        run = owner["run_owned"]
        g = run.__globals__
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            state = root / "state"
            state.mkdir(mode=0o700)
            ledger = state / "task.sqlite"
            source = root / "source.txt"
            source.write_text("fixture")
            options = SimpleNamespace(seconds=75, admission_wait=0, synthetic_mcp=None,
                remote_url=None, approve_remote=False, port=8080, identity="fixture",
                state=state, recover=True, resource_limits="enforce", source=source, model="fixture")
            budget = {"task_requests": 3, "task_input_bytes": 4096, "task_output_tokens": 512}
            token = "a" * 32
            binding = json.dumps({"recovery_key": hashlib.sha256(token.encode()).hexdigest()})
            with sqlite3.connect(ledger) as db:
                db.executescript("""
                    PRAGMA user_version=2;
                    CREATE TABLE task (identity, request_limit, byte_limit, token_limit,
                        model, port, seconds, started, expires, closed);
                    CREATE TABLE operation (id INTEGER PRIMARY KEY, input_bytes, output_limit, status);
                    CREATE TABLE task_owner (session, workspace, binding);
                """)
                now = time.time()
                db.execute("INSERT INTO task VALUES (?,?,?,?,?,?,?,?,?,?)",
                    ("fixture",3,4096,512,"fixture",8080,75,now,now+75,0))
                db.execute("INSERT INTO task_owner VALUES (?,?,?)", ("ses_fixture","wrk_fixture",binding))
            ledger.chmod(0o600)
            cases = (
                ("requests", [(1,1,"complete")]*3, 0, 0, "budget exhausted"),
                ("bytes", [(4096,1,"complete")], 0, 0, "budget exhausted"),
                ("tokens", [(1,512,"complete")], 0, 0, "budget exhausted"),
                ("inconsistent", [(1,513,"complete")], 0, 0, "inconsistent persisted budget"),
                ("uncertain", [(1,1,"uncertain")], 0, 0, "unresolved operation"),
                ("reserved", [(1,1,"reserved")], 0, 0, "unresolved operation"),
                ("expired", [], 100, 0, "closed or expired"),
                ("closed", [], 0, 1, "closed or expired"),
            )
            for name, operations, age, closed, diagnostic in cases:
                with self.subTest(name=name):
                    with sqlite3.connect(ledger) as db:
                        db.execute("DELETE FROM operation")
                        db.executemany("INSERT INTO operation(input_bytes,output_limit,status) VALUES(?,?,?)", operations)
                        now = time.time() - age
                        db.execute("UPDATE task SET started=?, expires=?, closed=?", (now,now+75,closed))
                    before = ledger.read_bytes()
                    with patch.dict(os.environ, {"CLI_OPEN_TASK_RECOVERY_TOKEN": token}), \
                         patch.object(g["platform"], "system", return_value="Linux"), \
                         patch.object(g["platform"], "machine", return_value="x86_64"), \
                         patch.dict(g["TEXT_BUDGETS"], {"native_budget": lambda *a, **k: budget}), \
                         patch.dict(g, {"prepare_runtime": lambda *a: self.fail("terminal state reached runtime")}), \
                         ExitStack() as stack:
                        with self.assertRaisesRegex(owner["EnvironmentUnavailable"], diagnostic):
                            run(options, lambda *a: self.fail("sandbox called"), stack)
                    self.assertEqual(ledger.read_bytes(), before)
                    self.assertEqual(list(state.iterdir()), [ledger])
