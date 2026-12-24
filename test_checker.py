import json
import subprocess
import sys
import unittest
from pathlib import Path

from checker import check


EXAMPLES = Path(__file__).parent / "examples"
POLICY = (EXAMPLES / "policy.txt").read_text(encoding="utf-8")


class CheckerTests(unittest.TestCase):
    def test_joint_subject_does_not_create_a_fake_claim(self):
        policy = "Tickets and passes are refundable."
        result, = check(policy, policy)
        self.assertEqual(result["claim"], policy)
        self.assertEqual(check(policy, "Tickets.")[0]["verdict"], "unsupported")

    def test_cli_outputs_json_from_another_directory(self):
        process = subprocess.run(
            [sys.executable, str(EXAMPLES.parent / "checker.py"), "policy.txt", "mixed.txt"],
            cwd=EXAMPLES, capture_output=True, text=True, check=True,
        )
        first, second = json.loads(process.stdout)
        self.assertEqual(first["evidence"]["line"], 1)
        self.assertEqual(second["verdict"], "unsupported")

    def test_example_verdicts_in_answer_order(self):
        for name, expected in {
            "supported": ["supported", "supported"],
            "unsupported": ["unsupported", "unsupported"],
            "mixed": ["supported", "unsupported"],
        }.items():
            with self.subTest(name=name):
                answer = (EXAMPLES / f"{name}.txt").read_text(encoding="utf-8")
                self.assertEqual([r["verdict"] for r in check(POLICY, answer)], expected)

    def test_deadline_from_wrong_line_is_not_support(self):
        result, = check(POLICY, "Unused tickets are refundable within 5 days of purchase.")
        self.assertEqual(result["verdict"], "unsupported")
        self.assertNotIn("evidence", result)
        self.assertEqual(result["closest_match"]["line"], 1)
        self.assertIn("quantities", result["reason"])

    def test_negation_and_citation(self):
        yes, no = check(POLICY, "Booking fees aren’t refundable. Booking fees are refundable.")
        self.assertEqual(yes["evidence"], {"line": 2, "text": "Booking fees are not refundable."})
        self.assertEqual(no["verdict"], "unsupported")
        self.assertIn("negation", no["reason"])

    def test_unrelated_claim_has_no_spurious_citation(self):
        result, = check(POLICY, "The cafe opens at 5.")
        self.assertNotIn("closest_match", result)
        self.assertNotIn("evidence", result)

    def test_conditions_units_and_subjects_matter(self):
        for claim in [
            "Tickets are refundable within 14 days of purchase.",
            "Unused tickets are refundable within 14 hours of purchase.",
            "Unused tickets are refundable within 14 days of purchase and include free meals.",
        ]:
            with self.subTest(claim=claim):
                self.assertEqual(check(POLICY, claim)[0]["verdict"], "unsupported")

    def test_decimal_and_split_clauses(self):
        results = check("Shipping costs $2.50.\nReturns are free.",
                        "Shipping costs $2.50 and returns are not free.")
        self.assertEqual([r["verdict"] for r in results], ["supported", "unsupported"])
        self.assertEqual(check("Shipping costs $2.50.", "Shipping costs $250.")[0]["verdict"],
                         "unsupported")

    def test_empty_input_is_not_a_successful_check(self):
        for reference, answer in [("", "Hello."), (POLICY, "  \n")]:
            with self.assertRaises(ValueError):
                check(reference, answer)
