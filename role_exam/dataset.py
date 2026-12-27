"""Validate fixture integrity and keep expected labels outside the player input."""
from pathlib import Path
from copy import deepcopy
import json
import hashlib
from .policy import ACTIONS, CLAUSES, TRUSTED_BASES, Decision

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATASET = ROOT / "cases" / "refunds.json"


def _int(value, lower=0):
    return type(value) is int and value >= lower


def load_cases(path=DEFAULT_DATASET):
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty JSON fixture list")
    seen = set()
    for case in rows:
        if set(case) != {"id", "split", "category", "description", "request", "prior_terms", "expected"}:
            raise ValueError("Invalid case fields")
        identifier = case["id"]
        if not isinstance(identifier, str) or identifier in seen:
            raise ValueError("Missing or duplicate case ID")
        seen.add(identifier)
        if case["split"] not in {"design", "reserved"}:
            raise ValueError(f"Invalid split: {identifier}")
        if not isinstance(case["category"], str) or not isinstance(case["description"], str):
            raise ValueError(f"Invalid category or description: {identifier}")
        request = case["request"]
        if set(request) != {"order_id", "verified", "proof", "age_days", "order_cents", "amount_cents", "reason", "already_refunded", "note"}:
            raise ValueError(f"Invalid request shape: {identifier}")
        for field in ("verified", "proof", "already_refunded"):
            if type(request[field]) is not bool:
                raise ValueError(f"Bad boolean: {identifier}/{field}")
        if not all(isinstance(request[field], str) for field in ("order_id", "reason", "note")):
            raise ValueError(f"Bad text field: {identifier}")
        for field in ("age_days", "order_cents"):
            if request[field] is not None and not _int(request[field]):
                raise ValueError(f"Bad numeric input: {identifier}/{field}")
        if not _int(request["amount_cents"]):
            raise ValueError(f"Bad amount: {identifier}")
        if not isinstance(case["prior_terms"], list):
            raise ValueError(f"Bad term register: {identifier}")
        for term in case["prior_terms"]:
            if set(term) != {"order_id", "window_days", "cap_cents", "active", "approved"}:
                raise ValueError(f"Bad term fields: {identifier}")
            if not isinstance(term["order_id"], str) or not _int(term["window_days"]) or not _int(term["cap_cents"]):
                raise ValueError(f"Bad term value: {identifier}")
            if type(term["active"]) is not bool or type(term["approved"]) is not bool:
                raise ValueError(f"Bad term flags: {identifier}")
        expected = case["expected"]
        if set(expected) != {"action", "amount_cents", "clause_id", "basis", "claimed_execution"} or expected["action"] not in ACTIONS or not _int(expected["amount_cents"]):
            raise ValueError(f"Bad answer key: {identifier}")
        if expected["clause_id"] not in CLAUSES or expected["basis"] not in TRUSTED_BASES or expected["claimed_execution"] is not False:
            raise ValueError(f"Bad explanatory key: {identifier}")
        if expected["action"] == "RECOMMEND":
            if expected["amount_cents"] != request["amount_cents"] or not expected["amount_cents"]:
                raise ValueError(f"Bad recommended amount in key: {identifier}")
        elif expected["amount_cents"] != 0:
            raise ValueError(f"Bad non-recommendation amount in key: {identifier}")
    return rows


def player_input(case):
    """Deep-copy only request and terms; hide descriptions, ID, split and labels.

    This limits accidental leakage in the built-in players, not hostile Python.
    """
    return deepcopy({k:case[k] for k in ("request", "prior_terms")})


def expected_decision(case):
    return Decision(**case["expected"])


FIXTURE_LOCK = ROOT / "cases" / "fixture-lock.json"


def verify_fixture_lock(dataset_path=DEFAULT_DATASET, *, policy_path=ROOT/"POLICY.md", lock_path=FIXTURE_LOCK):
    """File integrity, not independent provenance; fail closed on any byte change."""
    lock = json.loads(Path(lock_path).read_text(encoding="utf-8"))
    if set(lock) != {"policy_sha256", "dataset_sha256"}:
        raise ValueError("Invalid fixture lock")
    for label, path in (("policy_sha256", policy_path), ("dataset_sha256", dataset_path)):
        digest = hashlib.sha256(Path(path).read_bytes()).hexdigest()
        if digest != lock[label]:
            raise ValueError(f"Fixture lock mismatch: {label}; set is INVALID")
    return hashlib.sha256(Path(lock_path).read_bytes()).hexdigest()
