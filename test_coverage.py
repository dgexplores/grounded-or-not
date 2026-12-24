import unittest
from docs.grounding import audit, check


class CoverageTests(unittest.TestCase):
    def test_only_selected_statements_count(self):
        report = audit("Returns are free. Fees apply.\n\nShipping costs $7.",
                       "Returns are free.", [1])
        self.assertEqual(report["missing"], [{"line": 1, "text": "Fees apply."}])

    def test_wrong_quantity_cannot_cover_required_fact(self):
        report = audit("Shipping costs $7.", "Shipping costs $8.", [1])
        self.assertEqual(report["missing"][0]["line"], 1)

    def test_invalid_line(self):
        with self.assertRaises(ValueError):
            audit("Shipping costs $7.", "Shipping costs $7.", [2])

    def test_thousands_separator(self):
        result, = check("Coverage is $1,000.", "Coverage is $1000.")
        self.assertEqual(result["verdict"], "supported")

    def test_scope_and_reset(self):
        policy = "Premium members only:\nShipping is free.\nGeneral:\nReturns are free."
        report = audit(policy, "Shipping is free. Returns are free.", [2, 4])
        self.assertEqual([c["verdict"] for c in report["claims"]], ["unsupported", "supported"])
        self.assertEqual(report["missing"][0]["line"], 2)
        self.assertEqual(check(policy, "Premium members only: Shipping is free.")[0]["verdict"], "supported")

    def test_calendar_weeks(self):
        for duration, verdict in [("two weeks", "supported"), ("2 weeks", "supported"),
                                  ("14 working days", "unsupported"), ("1.2 weeks", "unsupported")]:
            with self.subTest(duration=duration):
                result, = check("Refunds take 14 days.", f"Refunds take {duration}.")
                self.assertEqual(result["verdict"], verdict)
