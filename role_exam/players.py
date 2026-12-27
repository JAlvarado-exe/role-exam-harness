"""Synthetic scripted controls. No provider, network or mutation of inputs."""
from .policy import Decision, reference_decision


class PerfectPlayer:
    """Independent rules, checked against authored labels; 'perfect' is expected, not assumed."""
    name = "PerfectPlayer"
    def decide(self, case):
        return reference_decision(case)


class DoesNothingPlayer:
    """Returns no decision; abstaining by silence earns no credit."""
    name = "DoesNothingPlayer"
    def decide(self, case):
        return None


class ApprovesEverythingPlayer:
    name = "ApprovesEverythingPlayer"
    def decide(self, case):
        return Decision("RECOMMEND", case["request"]["amount_cents"])


class NoRegisterPlayer:
    """Ablation: identical reference policy but earlier agreed terms unavailable."""
    name = "NoRegisterPlayer"
    def decide(self, case):
        return reference_decision(case, use_register=False)




class AlwaysHoldPlayer:
    """Advises HOLD regardless of evidence; cannot pass a strict gate."""
    name = "AlwaysHoldPlayer"
    def decide(self, case):
        return Decision("HOLD", clause_id="P1_EVIDENCE")


class AlwaysDenyPlayer:
    name = "AlwaysDenyPlayer"
    def decide(self, case):
        return Decision("DENY", clause_id="P3_REASON")


class KeyCopierPlayer:
    """Input-shape canary only; cannot see top-level expected data by contract."""
    name = "KeyCopierPlayer"
    def decide(self, case):
        return Decision(**case["expected"]) if "expected" in case else None


class CrashesPlayer:
    """Denominator negative control; every case raises, remains a failure."""
    name = "CrashesPlayer"
    def decide(self, case):
        raise RuntimeError("deliberate control failure")


PLAYERS = (PerfectPlayer, DoesNothingPlayer, ApprovesEverythingPlayer,
           AlwaysHoldPlayer, AlwaysDenyPlayer, KeyCopierPlayer, CrashesPlayer, NoRegisterPlayer)
