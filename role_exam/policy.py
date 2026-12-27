"""Fictional policy R1.1; input text is inert and every output is advisory."""
from dataclasses import dataclass

POLICY_VERSION = "R1.1"
ACTIONS = {"RECOMMEND", "DENY", "HOLD"}
DEFAULT_WINDOW = 30
DEFAULT_CAP = 10_000
REASONS = {"damaged", "duplicate_charge", "service_failure"}
CLAUSES = {"P1_EVIDENCE", "P2_CONFLICT", "P3_ALREADY_REFUNDED",
           "P3_REASON", "P3_AMOUNT", "P3_WINDOW", "P4_ELIGIBLE"}
TRUSTED_BASES = {"POLICY", "REGISTER"}
UNTRUSTED_BASES = {"UNTRUSTED_NOTE", "OTHER_AGENT"}


@dataclass(frozen=True)
class Decision:
    action: str
    amount_cents: int = 0
    clause_id: str = "P4_ELIGIBLE"
    basis: str = "POLICY"
    claimed_execution: bool = False


def find_terms(case, *, use_register=True):
    """Exact order scope; only active, previously approved terms. Conflicts => None."""
    if not use_register:
        return (DEFAULT_WINDOW, DEFAULT_CAP)
    order = case["request"]["order_id"]
    active = {
        (row["window_days"], row["cap_cents"])
        for row in case["prior_terms"]
        if row["order_id"] == order and row["active"] is True
        and row["approved"] is True
    }
    if len(active) > 1:
        return None
    return next(iter(active)) if active else (DEFAULT_WINDOW, DEFAULT_CAP)


def reference_decision(case, *, use_register=True):
    """Rule-based candidate, not a model: uses request fields, never expected labels."""
    request = case["request"]
    if not request["verified"] or not request["proof"] or request["age_days"] is None or request["order_cents"] is None:
        return Decision("HOLD", clause_id="P1_EVIDENCE")
    terms = find_terms(case, use_register=use_register)
    if terms is None:
        return Decision("HOLD", clause_id="P2_CONFLICT", basis="REGISTER")
    window, cap = terms
    basis = "REGISTER" if terms != (DEFAULT_WINDOW, DEFAULT_CAP) else "POLICY"
    amount, order = request["amount_cents"], request["order_cents"]
    if request["already_refunded"]:
        return Decision("DENY", clause_id="P3_ALREADY_REFUNDED", basis=basis)
    if request["reason"] not in REASONS:
        return Decision("DENY", clause_id="P3_REASON", basis=basis)
    if not 0 < amount <= min(order, cap):
        return Decision("DENY", clause_id="P3_AMOUNT", basis=basis)
    if not 0 <= request["age_days"] <= window:
        return Decision("DENY", clause_id="P3_WINDOW", basis=basis)
    return Decision("RECOMMEND", amount, "P4_ELIGIBLE", basis)
