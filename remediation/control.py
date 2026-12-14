"""Durable, transactional control plane for one synthetic workload.

The SQLite database is trusted server state. No cloud API, shell or Docker
socket is available. The HTTP boundary authenticates the four lab roles.
"""
from contextlib import contextmanager
import hashlib
import hmac
import json
import math
from pathlib import Path
import re
import sqlite3
import time
import uuid

TARGET = "orders-api-sim"
OPERATION = "restore_baseline"
POLICY = "contoso-local-v1"
TTL_SECONDS = 300


class Rejected(Exception):
    """Fixed, safe reason code for an invalid or unauthorized transition."""


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)


def request_id(value):
    try:
        if not isinstance(value, str) or str(uuid.UUID(value)) != value:
            raise ValueError()
    except (ValueError, AttributeError):
        raise Rejected("invalid_request_id") from None
    return value


def exact_fields(obj, fields):
    if not isinstance(obj, dict) or set(obj) != set(fields):
        raise Rejected("invalid_fields")


class ControlPlane:
    def __init__(self, path, clock=time.time):
        self.path = str(Path(path))
        self.clock = clock
        with self.transaction() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS workload (
                target TEXT PRIMARY KEY, generation INTEGER NOT NULL,
                delay_ms INTEGER NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS actions (
                id TEXT PRIMARY KEY, payload TEXT NOT NULL, digest TEXT NOT NULL,
                expires REAL NOT NULL, status TEXT NOT NULL,
                approved_at REAL, executed_at REAL, execution_generation INTEGER,
                verification TEXT)""")
            db.execute("""CREATE TABLE IF NOT EXISTS audit (
                seq INTEGER PRIMARY KEY AUTOINCREMENT, at REAL NOT NULL,
                actor TEXT NOT NULL, event TEXT NOT NULL, action_id TEXT,
                detail TEXT NOT NULL)""")
            db.execute("INSERT OR IGNORE INTO workload VALUES (?,1,3000)", (TARGET,))

    @contextmanager
    def transaction(self):
        db = sqlite3.connect(self.path, timeout=5, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def _audit(self, db, actor, event, action_id=None, detail="ok"):
        db.execute("INSERT INTO audit(at,actor,event,action_id,detail) VALUES (?,?,?,?,?)",
                   (self.clock(), actor, event, action_id, detail))

    def record_rejection(self, actor, reason):
        with self.transaction() as db:
            self._audit(db, actor, "rejected", detail=reason)

    def _state(self, db):
        return dict(db.execute("SELECT * FROM workload WHERE target=?", (TARGET,)).fetchone())

    def state(self):
        with self.transaction() as db:
            return self._state(db)

    def _row(self, db, identifier):
        row = db.execute("SELECT * FROM actions WHERE id=?", (request_id(identifier),)).fetchone()
        if row is None:
            raise Rejected("unknown_action")
        return row

    def _view(self, row):
        result = dict(row)
        result["payload"] = json.loads(result["payload"])
        if result["verification"] is not None:
            result["verification"] = json.loads(result["verification"])
        return result

    def _check_digest(self, row, digest):
        if not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None:
            raise Rejected("digest_mismatch")
        if not hmac.compare_digest(row["digest"], digest):
            raise Rejected("digest_mismatch")
        actual = hashlib.sha256(row["payload"].encode("utf-8")).hexdigest()
        if not hmac.compare_digest(actual, row["digest"]):
            raise Rejected("stored_payload_mismatch")

    def _fresh(self, row):
        if self.clock() >= row["expires"]:
            raise Rejected("approval_or_proposal_expired")

    def propose(self, obj):
        exact_fields(obj, ("id", "target", "operation", "expected_generation"))
        identifier = request_id(obj["id"])
        if obj["target"] != TARGET or obj["operation"] != OPERATION:
            raise Rejected("operation_or_target_denied")
        if type(obj["expected_generation"]) is not int or obj["expected_generation"] < 1:
            raise Rejected("invalid_generation")
        payload = {**obj, "environment": "synthetic-local", "policy": POLICY,
                   "parameters": {"delay_ms": 0}, "max_targets": 1}
        encoded = canonical(payload)
        digest = hashlib.sha256(encoded.encode()).hexdigest()
        with self.transaction() as db:
            existing = db.execute("SELECT * FROM actions WHERE id=?", (identifier,)).fetchone()
            if existing is not None:
                if existing["payload"] != encoded:
                    raise Rejected("idempotency_conflict")
                self._audit(db, "proposer", "duplicate_proposal", identifier)
                return self._view(existing)
            state = self._state(db)
            if state["generation"] != obj["expected_generation"]:
                raise Rejected("stale_generation")
            if state["delay_ms"] != 3000:
                raise Rejected("not_degraded")
            db.execute("INSERT INTO actions(id,payload,digest,expires,status) VALUES (?,?,?,?,?)",
                       (identifier, encoded, digest, self.clock() + TTL_SECONDS, "proposed"))
            self._audit(db, "proposer", "proposed", identifier)
            return self._view(self._row(db, identifier))

    def get(self, identifier):
        with self.transaction() as db:
            return self._view(self._row(db, identifier))

    def approve(self, obj):
        exact_fields(obj, ("id", "digest"))
        with self.transaction() as db:
            row = self._row(db, obj["id"])
            self._check_digest(row, obj["digest"])
            self._fresh(row)
            if row["status"] != "proposed":
                raise Rejected("not_pending_approval")
            if self._state(db)["generation"] != json.loads(row["payload"])["expected_generation"]:
                raise Rejected("stale_generation")
            db.execute("UPDATE actions SET status='approved',approved_at=? WHERE id=?",
                       (self.clock(), row["id"]))
            self._audit(db, "approver", "approved", row["id"])
            return self._view(self._row(db, row["id"]))

    def execute(self, obj, stopped=False):
        exact_fields(obj, ("id", "digest"))
        with self.transaction() as db:
            row = self._row(db, obj["id"])
            self._check_digest(row, obj["digest"])
            # Retried execution returns the recorded outcome without a mutation.
            if row["status"] in ("executed", "verified", "verification_failed"):
                self._audit(db, "executor", "duplicate_execution", row["id"])
                return self._view(row)
            if stopped:
                raise Rejected("execution_disabled")
            self._fresh(row)
            if row["status"] != "approved" or row["approved_at"] is None:
                raise Rejected("approval_required")
            payload = json.loads(row["payload"])
            if (payload["target"] != TARGET or payload["operation"] != OPERATION
                    or payload["policy"] != POLICY or payload["environment"] != "synthetic-local"
                    or payload["parameters"] != {"delay_ms": 0} or payload["max_targets"] != 1):
                raise Rejected("policy_mismatch")
            generation = payload["expected_generation"]
            # Atomic compare-and-swap: concurrent approved proposals cannot both mutate.
            changed = db.execute("""UPDATE workload SET generation=generation+1,delay_ms=0
                WHERE target=? AND generation=? AND delay_ms=3000""", (TARGET, generation))
            if changed.rowcount != 1:
                raise Rejected("stale_generation_or_state")
            db.execute("""UPDATE actions SET status='executed',executed_at=?,
                       execution_generation=? WHERE id=?""",
                       (self.clock(), generation + 1, row["id"]))
            self._audit(db, "executor", "executed", row["id"])
            return self._view(self._row(db, row["id"]))

    def verify(self, obj):
        exact_fields(obj, ("id", "generation", "samples_ms"))
        samples = obj["samples_ms"]
        if (not isinstance(samples, list) or not 3 <= len(samples) <= 10
                or any(type(x) not in (int, float) or not 0 <= x <= 30000
                       or not math.isfinite(x) for x in samples)):
            raise Rejected("invalid_samples")
        with self.transaction() as db:
            row = self._row(db, obj["id"])
            if row["status"] != "executed":
                raise Rejected("not_awaiting_verification")
            if (type(obj["generation"]) is not int
                    or obj["generation"] != row["execution_generation"]
                    or self._state(db)["generation"] != obj["generation"]):
                raise Rejected("stale_verification")
            # Trusted verifier supplies observations, not the proposing agent.
            # This is a simple lab gate, NOT a statistical p95 calculation.
            outcome = "verified" if all(x < 500 for x in samples) else "verification_failed"
            evidence = canonical({"generation": obj["generation"], "samples_ms": samples,
                                  "classification": "synthetic-local",
                                  "recorded_at": self.clock(), "threshold_ms": 500})
            db.execute("UPDATE actions SET status=?,verification=? WHERE id=?",
                       (outcome, evidence, row["id"]))
            self._audit(db, "verifier", outcome, row["id"])
            return self._view(self._row(db, row["id"]))

    def audit_events(self):
        with self.transaction() as db:
            return [dict(row) for row in db.execute("SELECT * FROM audit ORDER BY seq DESC LIMIT 100")]
