def test_weighted_score(self):
    result = self.evaluator.evaluate_option(
        self.options[0]
    )

    self.assertEqual(result["score"], 4.45)
import unittest

from bastion_evaluator import DecisionEvaluator


class TestDecisionEvaluator(unittest.TestCase):

    def setUp(self):
        self.evaluator = DecisionEvaluator()

        self.options = [
            {
                "name": "Improve existing security",
                "impact": 4,
                "feasibility": 5,
                "cost": 2,
                "risk": 1
            },
            {
                "name": "Replace entire system",
                "impact": 5,
                "feasibility": 2,
                "cost": 5,
                "risk": 4
            },
            {
                "name": "Outsource monitoring",
                "impact": 4,
                "feasibility": 4,
                "cost": 3,
                "risk": 2
            }
        ]

    def test_valid_alternatives(self):
        self.assertTrue(
            self.evaluator.validate_options(self.options)
        )

    def test_requires_two_alternatives(self):
        with self.assertRaises(ValueError):
            self.evaluator.compare(self.options[:1])

    def test_rejects_missing_name(self):
        invalid = [
            {"impact": 4, "feasibility": 4, "cost": 2, "risk": 1},
            self.options[0]
        ]

        with self.assertRaises(ValueError):
            self.evaluator.compare(invalid)

    def test_rejects_invalid_score(self):
        invalid = [
            {
                "name": "Option A",
                "impact": 6,
                "feasibility": 4,
                "cost": 2,
                "risk": 1
            },
            self.options[0]
        ]

        with self.assertRaises(ValueError):
            self.evaluator.compare(invalid)

    def test_rejects_duplicate_names(self):
        invalid = [
            self.options[0],
            {
                **self.options[1],
                "name": "Improve existing security"
            }
        ]

        with self.assertRaises(ValueError):
            self.evaluator.compare(invalid)

    def test_best_option_is_ranked_first(self):
        result = self.evaluator.compare(self.options)

        self.assertEqual(
            result["ranking"][0]["name"],
            "Improve existing security"
        )

    def test_weighted_score(self):
        result = self.evaluator.evaluate_option(
            self.options[0]
        )

        self.assertEqual(result["score"], 4.45)

    def test_identifies_strengths(self):
        result = self.evaluator.evaluate_option(
            self.options[0]
        )

        self.assertIn(
            "High expected impact",
            result["strengths"]
        )

    def test_identifies_tradeoffs(self):
        result = self.evaluator.evaluate_option(
            self.options[1]
        )

        self.assertIn("High cost", result["tradeoffs"])
        self.assertIn(
            "High potential risk",
            result["tradeoffs"]
        )

    def test_explains_recommendation(self):
        result = self.evaluator.compare(self.options)

        self.assertIn(
            "ranks highest",
            result["explanation"]
        )

    def test_tie_requires_more_information(self):
        identical = [
            {
                "name": "Option A",
                "impact": 4,
                "feasibility": 4,
                "cost": 2,
                "risk": 2
            },
            {
                "name": "Option B",
                "impact": 4,
                "feasibility": 4,
                "cost": 2,
                "risk": 2
            }
        ]

        result = self.evaluator.compare(identical)

        self.assertIsNone(result["recommendation"])

    def test_never_authorizes_execution(self):
        result = self.evaluator.compare(self.options)

        self.assertFalse(result["execution_authorized"])


if __name__ == "__main__":
    unittest.main()

