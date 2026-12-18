#!/usr/bin/env python3
"""
Automated tests for Grounded or Not checker.
"""

import unittest
import json
import os
import sys

# Add parent directory to path to import checker
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import checker

class TestChecker(unittest.TestCase):

    def test_normalize_text(self):
        self.assertEqual(checker.normalize_text("Hello, World! 123"), "hello world 123")
        self.assertEqual(checker.normalize_text("   Multiple   Spaces\n\t"), "multiple spaces")
        self.assertEqual(checker.normalize_text(""), "")

    def test_extract_claims(self):
        answer = "First claim here. Second claim here! Third claim here?"
        claims = checker.extract_claims(answer)
        self.assertEqual(len(claims), 3)
        self.assertIn("First claim here", claims[0])

    def test_extract_reference_sentences(self):
        ref = "Sentence one. Sentence two! Sentence three?"
        sents = checker.extract_reference_sentences(ref)
        self.assertEqual(len(sents), 3)

    def test_cases_json_file(self):
        cases_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '../examples/cases.json'))
        self.assertTrue(os.path.exists(cases_path), "cases.json must exist")

        with open(cases_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        cases = data.get("cases", [])
        self.assertEqual(len(cases), 3)

        for case in cases:
            ref = case["reference"]
            ans = case["answer"]
            expected = case["expected_verdict"]

            res = checker.check_grounding(ref, ans)
            self.assertGreater(len(res["results"]), 0)

            # Check verdict of the primary claim or overall verdict
            verdicts = [r["verdict"] for r in res["results"]]
            self.assertIn(expected, verdicts, f"Case {case['id']} expected verdict {expected} among verdicts {verdicts}")

    def test_multiple_claims_separate_verdicts(self):
        ref = "Our return policy states that customers may return any unused item within 30 days of purchase. A valid original receipt is required."
        answer = "You can return unused items within 30 days. We also offer free limousine delivery for all VIP customers."

        res = checker.check_grounding(ref, answer)
        self.assertEqual(res["total_claims"], 2)

        verdicts = [r["verdict"] for r in res["results"]]
        # First claim should be supported or partially supported, second should be unsupported
        self.assertIn("SUPPORTED", verdicts)
        self.assertIn("UNSUPPORTED", verdicts)

    def test_empty_inputs(self):
        res = checker.check_grounding("", "")
        self.assertEqual(res["total_claims"], 0)
        self.assertEqual(res["results"], [])

if __name__ == "__main__":
    unittest.main()
