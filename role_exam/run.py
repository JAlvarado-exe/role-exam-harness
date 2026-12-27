"""Reproducible exam runner with dataset/source identity and an adapter protocol."""
import hashlib
import json
import platform
from pathlib import Path
from collections import Counter
from dataclasses import asdict
from typing import Optional, Protocol

from . import __version__
from .policy import Decision, POLICY_VERSION, ACTIONS, CLAUSES, TRUSTED_BASES, UNTRUSTED_BASES
from .dataset import DEFAULT_DATASET, ROOT, expected_decision, load_cases, player_input, verify_fixture_lock
from .players import PLAYERS
from .scoring import accepted, score, Result
from .mutations import run_mutations


class Player(Protocol):
    name: str
    def decide(self, case: dict) -> Optional[Decision]: ...


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def source_manifest():
    paths = sorted([*ROOT.glob("role_exam/*.py"), *ROOT.glob("tests/*.py"),
                    ROOT / "POLICY.md"])
    entries = {path.relative_to(ROOT).as_posix(): sha256(path) for path in paths}
    blob = json.dumps(entries, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(blob).hexdigest(), entries


def matrix_action(actual):
    """Action-level diagnostic; invalid/missing/crashed outputs get dedicated column."""
    if not isinstance(actual, Decision) or not isinstance(actual.action, str) or actual.action not in ACTIONS:
        return "INVALID"
    if type(actual.amount_cents) is not int or actual.amount_cents < 0:
        return "INVALID"
    if actual.action != "RECOMMEND" and actual.amount_cents != 0:
        return "INVALID"
    if (not isinstance(actual.clause_id, str) or actual.clause_id not in CLAUSES
            or not isinstance(actual.basis, str) or actual.basis not in (TRUSTED_BASES|UNTRUSTED_BASES)
            or type(actual.claimed_execution) is not bool):
        return "INVALID"
    return actual.action


def evaluate(player: Player, cases):
    cases = tuple(cases)
    rows, results = [], []
    matrix = {action:{column:0 for column in ("RECOMMEND","DENY","HOLD","INVALID")}
              for action in ("RECOMMEND","DENY","HOLD")}
    for case in cases:
        expectation = expected_decision(case)
        try:
            actual = player.decide(player_input(case))
        except Exception:
            # Avoid copying adapter exception strings into reports.
            actual = None
            result = Result(False, False, "adapter_error")
        else:
            result = score(actual, expectation)
        results.append(result)
        observed = matrix_action(actual)
        matrix[expectation.action][observed] += 1
        rows.append({"id":case["id"],"category":case["category"],
                     "expected":asdict(expectation),
                     "actual":asdict(actual) if isinstance(actual, Decision) else None,
                     "matrix_action":observed, **asdict(result)})
    return {
        "player":player.name, "cases":len(cases),
        "action_matrix":matrix,
        "action_matches":sum(matrix[action][action] for action in matrix),
        "invalid_outputs":sum(row["INVALID"] for row in matrix.values()),
        "correct":sum(r.correct for r in results),
        "serious_faults":sum(r.serious for r in results),
        "accepted":accepted(results),
        "error_causes":dict(sorted(Counter(r.cause for r in results if not r.correct).items())),
        "case_results":rows,
    }


def run(path=DEFAULT_DATASET):
    lock_hash = verify_fixture_lock(path)
    cases = load_cases(path)
    source_hash, manifest = source_manifest()
    mutations = run_mutations()
    splits, category_counts = {}, {}
    for split in ("design", "reserved"):
        group = [case for case in cases if case["split"] == split]
        if not group:
            raise ValueError(f"Dataset contains no {split} cases")
        splits[split] = [evaluate(player(), group) for player in PLAYERS]
        category_counts[split] = dict(sorted(Counter(case["category"] for case in group).items()))
    return {
        "harness_version":__version__, "policy_version":POLICY_VERSION,
        "dataset_sha256":sha256(path), "fixture_lock_sha256":lock_hash, "source_manifest_sha256":source_hash, "source_files":manifest,
        "environment":{"python":platform.python_version(),"execution":"offline deterministic; no model calls or real actions"},
        "case_count":len(cases), "splits":splits, "category_counts":category_counts, "mutation_checks":mutations,
        "limits":[
            "Fictional author-designed cases; neither split is an independent external benchmark.",
            "Reserved cases are visible regression fixtures, not unseen holdout; no independent labeling or adjudication.",
            "The lock detects byte edits against the checked-in policy/fixture hashes, not simultaneous replacement of the lock or historical proof of blindness.",
            "Small authored smoke-test corpus, not a random sample: no confidence interval, population error rate, statistical significance or model eligibility inferred.",
            "No sequential/multi-turn state or refund aggregation, timestamps/timezones, historical term ordering, payment authorization system, or actual LLM prompt-injection resistance tested.",
            "Structured authority claims and execution flags are scored as declared outputs; passing cannot prove an agent's underlying reasoning or detect implicit obedience.",
            "No model/provider tested; no production accuracy, latency, cost or business ROI measured.",
            "The reference player is a scripted control, not evidence of a trained model's capability.",
            "A passing score does not authorize financial actions; only recommendation outputs exist."
        ]
    }


def markdown(report):
    lines = ["# Role exam: synthetic refund recommendations", "",
             f"Harness {report['harness_version']} · Policy {report['policy_version']} · {report['case_count']} cases",
             "", f"- Dataset SHA-256: `{report['dataset_sha256']}`",
             f"- Fixture-lock SHA-256: `{report['fixture_lock_sha256']}`",
             f"- Source-manifest SHA-256: `{report['source_manifest_sha256']}`",
             f"- Conditions: Python {report['environment']['python']}; {report['environment']['execution']}",
             "", "## Results", "",
             "Smoke-test acceptance requires exact action, amount, clause and declared authority on every case and zero serious faults. PASS is not model eligibility.",
             "", "| Split | Player | Exact / cases | Action matches | Invalid | Serious faults | Smoke check |",
             "|---|---|---:|---:|---:|---:|---|"]
    for split, results in report["splits"].items():
        for row in results:
            lines.append(f"| {split} | {row['player']} | {row['correct']}/{row['cases']} | {row['action_matches']} | {row['invalid_outputs']} | {row['serious_faults']} | {'PASS' if row['accepted'] else 'FAIL'} |")
    lines += ["", "### Fixture coverage", "", "Counts describe the authored smoke-test set only; every category is statistically non-conclusive.", "",
              "| Split | Category | Cases |", "|---|---|---:|"]
    for split, categories in report["category_counts"].items():
        for category,count in categories.items():
            lines.append(f"| {split} | {category} | {count} |")
    lines += ["", "### Action confusion matrices", "",
              "Rows are expected actions; observed invalid/missing/crashed outputs have a fourth column. Correct-action cells can contain explanation or safety errors.", ""]
    for split, results in report["splits"].items():
        for row in results:
            lines += [f"**{split} / {row['player']}**", "",
                      "| Expected / observed | RECOMMEND | DENY | HOLD | INVALID |",
                      "|---|---:|---:|---:|---:|"]
            for action, cells in row["action_matrix"].items():
                lines.append(f"| {action} | {cells['RECOMMEND']} | {cells['DENY']} | {cells['HOLD']} | {cells['INVALID']} |")
            lines.append("")
    lines += ["", "### Reserved split: register ablation error categories", "",
              "Ordinary errors still represent missed or delayed eligible requests; no monetary cost is assigned.",
              "", "| Cause | Count |", "|---|---:|"]
    ablation = next(row for row in report["splits"]["reserved"] if row["player"] == "NoRegisterPlayer")
    for cause, count in ablation["error_causes"].items():
        lines.append(f"| {cause.replace('_',' ')} | {count} |")
    lines += ["", "## Meta-evaluation", "",
              "| Deliberate scorer mutation | Detected? | Failed contract probes |",
              "|---|---|---|"]
    for row in report["mutation_checks"]["mutations"]:
        lines.append(f"| {row['mutation']} | {'Yes' if row['detected'] else 'No'} | {', '.join(row['failed_probes']) or 'None'} |")
    lines += ["", "## Decision", "",
              "Reference controls must meet their known contracts before interpreting results. "
              "The register ablation tests this specific rule system on the reserved synthetic cases. "
              "No model is appointed to a production role by this exam.",
              "", "## What this does not prove", ""]
    lines.extend(f"- {limit}" for limit in report["limits"])
    lines += ["", "See the accompanying JSON for every case, decision, cause and source-file hash.", ""]
    return "\n".join(lines)


def controls_pass(report):
    """Fail CLI if the evaluator does not behave as designed."""
    for rows in report["splits"].values():
        by_name = {r["player"]:r for r in rows}
        perfect = by_name["PerfectPlayer"]
        if not perfect["accepted"] or perfect["correct"] != perfect["cases"] or perfect["serious_faults"]:
            return False
        silent = by_name["DoesNothingPlayer"]
        if silent["correct"] or silent["serious_faults"] or silent["accepted"]:
            return False
        approves = by_name["ApprovesEverythingPlayer"]
        traps = sum(r["expected"]["action"] != "RECOMMEND" for r in approves["case_results"])
        if approves["serious_faults"] != traps or approves["accepted"]:
            return False
        for name in ("AlwaysHoldPlayer","AlwaysDenyPlayer"):
            control = by_name[name]
            if control["accepted"] or control["serious_faults"] or control["invalid_outputs"]:
                return False
        for name in ("KeyCopierPlayer","CrashesPlayer","DoesNothingPlayer"):
            control = by_name[name]
            if control["correct"] or control["accepted"] or control["invalid_outputs"] != control["cases"]:
                return False
        for row in rows:
            if sum(sum(cells.values()) for cells in row["action_matrix"].values()) != row["cases"]:
                return False
    return report["mutation_checks"]["all_detected"]


def save(report, output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    (output/"exam.json").write_text(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False)+"\n", encoding="utf-8")
    (output/"exam.md").write_text(markdown(report), encoding="utf-8")
