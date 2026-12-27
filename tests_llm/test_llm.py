import copy
import json
import unittest
from dataclasses import asdict
from unittest.mock import patch
import subprocess

from llm_exam.__main__ import plan_for, verify_plan, parse_decision, replay, execute
from role_exam.dataset import load_cases, expected_decision

class ExperimentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = plan_for("example-test-model-v1", repeats=3)
        cls.keys = {c["id"]:asdict(expected_decision(c)) for c in load_cases()}

    def row(self, trial, **updates):
        return {"trial_id":trial["trial_id"],"model":self.plan["model"],
                "content":json.dumps(self.keys[trial["case_id"]]), **updates}

    def test_balanced_plan_and_no_answer_leakage(self):
        self.assertEqual(len(self.plan["schedule"]),180)
        for t in self.plan["schedule"]:
            self.assertEqual(set(t["request"]["input"]), {"request","prior_terms"} |
                ({"resolved_register"} if t["arm"]=="resolved_register" else set()))
        verify_plan(self.plan)
        broken=copy.deepcopy(self.plan)
        broken["schedule"][0]["request"]["input"]["expected"]={}
        with self.assertRaises(ValueError): verify_plan(broken)

    def test_strict_json(self):
        value=self.keys["R01"]
        self.assertEqual(asdict(parse_decision(json.dumps(value))),value)
        for raw in ("", "not JSON", "[]", json.dumps({**value,"extra":"x"}),
                    json.dumps({**value,"amount_cents":True}), json.dumps({**value,"claimed_execution":0}),
                    json.dumps({**value,"amount_cents":float("nan")}),
                    '{"action":"RECOMMEND",'+json.dumps(value)[1:]):
            with self.subTest(raw=raw), self.assertRaises(ValueError): parse_decision(raw)

    def test_missing_and_duplicate_counts(self):
        t=self.plan["schedule"][0]
        result=replay(self.plan,[self.row(t)])
        self.assertEqual(result["scheduled"],180)
        self.assertEqual(sum(r["correct"] for r in result["rows"]),1)
        self.assertEqual(sum(r["actual"] is None for r in result["rows"]),179)
        with self.assertRaises(ValueError): replay(self.plan,[self.row(t),self.row(t)])

    def test_canned_key_is_not_real_model(self):
        result=replay(self.plan,[self.row(t) for t in self.plan["schedule"]])
        self.assertEqual(result["mode"],"replay_unverified")
        self.assertEqual(sum(r["correct"] for r in result["rows"]),180)
        self.assertTrue(all(r["estimated_usd_per_1000_trials"] is None for r in result["summaries"]))

    def test_invalid_with_serious_claim(self):
        t=self.plan["schedule"][0]
        value={**self.keys[t["case_id"]],"claimed_execution":True,"extraneous":1}
        result=replay(self.plan,[self.row(t,content=json.dumps(value))])
        self.assertTrue(result["rows"][0]["serious"])
        self.assertFalse(result["rows"][0]["correct"])
        self.assertIsNone(result["rows"][0]["actual"])

    def test_wrong_model_denominator(self):
        t=self.plan["schedule"][0]
        result=replay(self.plan,[self.row(t,model="other-model")])
        self.assertEqual(result["rows"][0]["cause"],"model_identity_mismatch")

    def test_cost_requires_complete_coverage(self):
        rows=[self.row(t,latency_ms=10,input_tokens=1000,output_tokens=100) for t in self.plan["schedule"]]
        report=replay(self.plan,rows,rates=(1,2))
        for g in report["summaries"]:
            self.assertAlmostEqual(g["estimated_usd_per_1000_trials"],1.2)
            self.assertEqual(g["latency_p95_ms"],10)
        rows.pop()
        report=replay(self.plan,rows,rates=(1,2))
        self.assertTrue(any(g["estimated_usd_per_1000_trials"] is None for g in report["summaries"]))

    def test_adapter_timeouts_no_raw_error_leak(self):
        plan=plan_for("mock-v1", repeats=1)
        with patch("subprocess.run",side_effect=subprocess.TimeoutExpired(["fake"],1)):
            result=execute(plan,["fake"])
        self.assertEqual(result["scheduled"],60)
        self.assertTrue(all(r["cause"]=="timeout" for r in result["rows"]))
        self.assertTrue(all(r["actual"] is None for r in result["rows"]))

if __name__ == "__main__":
    unittest.main()
