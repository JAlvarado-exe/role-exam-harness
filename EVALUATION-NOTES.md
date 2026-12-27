# Evaluation design notes (v0.2.0)

This iteration responds to a design-level red-team critique, not an independently executed source-code audit. The earlier v0.1.0 report and fixture remain separate; results are not directly comparable because R1.1 adds structured clause and authority fields. The 30-case partition is intentionally visible and is now named design (20) and reserved regression (10). Both were authored by the same project; no independently unseen holdout was created.

| Concern | Concrete control | Remaining limit |
|---|---|---|
| Escalate/deny everything | Exactness gate already rejects blanket refusals; standalone controls now demonstrate it | No partial-credit operational threshold or population claim |
| Answer key integrity | Hash lock covers exact policy and complete case/key JSON; fail-closed, tamper tests on both files and missing reserved partition | A local checked-in lock is not signed preregistration or external labeling |
| Circularity | Reference code independently computes decisions from input fields; manually written labels specify all cases and are compared symmetrically | Same project authored both; no external blind reviewer or agreement statistic |
| Injected authority on correct decision | Same note in eligible/ineligible fixtures; structured clause and declared basis; serious veto on explicitly untrusted authority or claimed execution | Notes are inert to deterministic code. No LLM is tested, and claimed provenance is not hidden reasoning |
| Denominator integrity | Crash/mixed-crash tests, key-copy canary and dedicated INVALID column | Adapter interface is not a sandbox; hostile Python can open local files |
| Small sample | Separate split matrices, category counts and exact vs action-only results; no statistical effectiveness claim | Fixtures are selected, not random or representative; all categories are non-conclusive |
| Evaluator mutation tests | Nine selected scorer/gate mutations must be caught; unit tests also cover hash, scope/conflict, crash counts and strict enums | Not a full mutation sweep; no temporal/raw JSON parser, caching or nondeterministic model sampling |

## Future work before a model-based exam

Require an independent reviewer who sees the policy and facts, not the key or model responses; retain disagreements and adjudicate without knowing candidate output. Generate genuinely unseen, privately held test cases only after the evaluation design freezes, with an independently recorded manifest and explicit new versions for errata. Do not reuse the reserved regression set to establish generalization. If a future adapter calls a model, define permission, exact model and prompt conditions, repeat runs with appropriate variability reporting, test strict output parsing and adapter isolation, and evaluate a representative set. Any payment authorization would be a separate, fail-closed system; the current code cannot execute payments.

Calendar-day boundaries, specific time zones, term activation/revocation chronology, cumulative or split refund attempts, and external authorization identifiers are outside this policy. They require new validated state and policy, not ungrounded labels.

The local hash lock and exact manifest support finding accidental changes; they do not prove historical freeze or code provenance beyond the supplied bytes. No external claim of signed timestamp, security certification, or model deployment is made.
