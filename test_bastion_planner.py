
import unittest

from bastion_planner import DecisionPlanner


class TestDecisionPlanner(unittest.TestCase):

    def setUp(self):
        self.planner = DecisionPlanner()

    def test_valid_goal(self):
        self.assertTrue(
            self.planner.create_plan("Improve security")["success"]
        )

    def test_empty_goal(self):
        self.assertFalse(
            self.planner.create_plan("")["success"]
        )

    def test_invalid_goal_type(self):
        self.assertFalse(
            self.planner.create_plan(None)["success"]
        )

    def test_high_risk(self):
        result = self.planner.assess_risk(
            "Delete important files"
        )
        self.assertEqual(result["level"], "HIGH")

    def test_medium_risk(self):
        result = self.planner.assess_risk(
            "Install new software"
        )
        self.assertEqual(result["level"], "MEDIUM")

    def test_low_risk(self):
        result = self.planner.assess_risk(
            "Improve my knowledge"
        )
        self.assertEqual(result["level"], "LOW")

    def test_cybersecurity_classification(self):
        result = self.planner.create_plan(
            "Improve computer security"
        )
        self.assertEqual(result["category"], "cybersecurity")

    def test_account_recovery_classification(self):
        result = self.planner.create_plan(
            "Recover my compromised account"
        )
        self.assertEqual(result["category"], "account_recovery")

    def test_business_classification(self):
        result = self.planner.create_plan(
            "Improve my business sales"
        )
        self.assertEqual(result["category"], "business")

    def test_general_classification(self):
        result = self.planner.create_plan(
            "Organize my personal schedule"
        )
        self.assertEqual(result["category"], "general")

    def test_different_strategies(self):
        cyber = self.planner.create_plan(
            "Improve computer security"
        )
        business = self.planner.create_plan(
            "Improve my business sales"
        )

        self.assertNotEqual(
            cyber["steps"],
            business["steps"]
        )

    def test_five_steps(self):
        result = self.planner.create_plan(
            "Improve my business"
        )
        self.assertEqual(len(result["steps"]), 5)

    def test_execution_not_authorized(self):
        result = self.planner.create_plan(
            "Improve computer security"
        )
        self.assertFalse(result["execution_authorized"])

    def test_normalized_objective(self):
        result = self.planner.create_plan(
            "  Improve    system security  "
        )
        self.assertEqual(
            result["objective"],
            "Improve system security"
        )


if __name__ == "__main__":
    unittest.main()

import unittest

from bastion_planner import DecisionPlanner


class TestDecisionPlanner(unittest.TestCase):

    def setUp(self):
        self.planner = DecisionPlanner()

    def test_valid_goal(self):
        result = self.planner.create_plan(
            "Improve computer security"
        )
        self.assertTrue(result["success"])

    def test_empty_goal(self):
        result = self.planner.create_plan("")
        self.assertFalse(result["success"])

    def test_invalid_goal_type(self):
        result = self.planner.create_plan(None)
        self.assertFalse(result["success"])

    def test_low_risk(self):
        result = self.planner.assess_risk(
            "Improve computer security"
        )
        self.assertEqual(result["level"], "LOW")

    def test_high_risk(self):
        result = self.planner.assess_risk(
            "Delete important system files"
        )
        self.assertEqual(result["level"], "HIGH")
        self.assertTrue(result["approval_required"])

    def test_medium_risk(self):
        result = self.planner.assess_risk(
            "Install new software"
        )
        self.assertEqual(result["level"], "MEDIUM")

    def test_plan_has_five_steps(self):
        result = self.planner.create_plan(
            "Improve network security"
        )
        self.assertEqual(len(result["steps"]), 5)

    def test_execution_not_automatically_authorized(self):
        result = self.planner.create_plan(
            "Restart the server"
        )
        self.assertFalse(result["execution_authorized"])

    def test_objective_is_normalized(self):
        result = self.planner.create_plan(
            "  Improve    system security  "
        )
        self.assertEqual(
            result["objective"],
            "Improve system security"
        )


if __name__ == "__main__":
    unittest.main()

