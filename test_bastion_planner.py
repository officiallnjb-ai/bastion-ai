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
        self.assertFalse(self.planner.create_plan("")["success"])

    def test_invalid_goal_type(self):
        self.assertFalse(self.planner.create_plan(None)["success"])

    def test_high_risk(self):
        self.assertEqual(
            self.planner.assess_risk("Delete important files")["level"],
            "HIGH"
        )

    def test_medium_risk(self):
        self.assertEqual(
            self.planner.assess_risk("Install new software")["level"],
            "MEDIUM"
        )

    def test_low_risk(self):
        self.assertEqual(
            self.planner.assess_risk("Improve my knowledge")["level"],
            "LOW"
        )

    def test_cybersecurity_classification(self):
        result = self.planner.create_plan("Improve computer security")
        self.assertEqual(result["category"], "cybersecurity")

    def test_network_security_classification(self):
        result = self.planner.create_plan("Improve network security")
        self.assertEqual(result["category"], "cybersecurity")

    def test_account_recovery_classification(self):
        result = self.planner.create_plan("Recover my compromised account")
        self.assertEqual(result["category"], "account_recovery")

    def test_business_classification(self):
        result = self.planner.create_plan("Improve my business sales")
        self.assertEqual(result["category"], "business")

    def test_general_classification(self):
        result = self.planner.create_plan("Organize my personal schedule")
        self.assertEqual(result["category"], "general")

    def test_slow_business_computer_classification(self):
        result = self.planner.create_plan(
            "A small business computer is running slowly"
        )
        self.assertEqual(result["category"], "computer_troubleshooting")

    def test_slow_computer_classification(self):
        result = self.planner.create_plan("My laptop is very slow")
        self.assertEqual(result["category"], "computer_troubleshooting")

    def test_computer_troubleshooting_has_five_steps(self):
        result = self.planner.create_plan("Troubleshoot my desktop computer")
        self.assertEqual(len(result["steps"]), 5)
        self.assertEqual(result["category"], "computer_troubleshooting")

    def test_different_strategies(self):
        cyber = self.planner.create_plan("Improve computer security")
        business = self.planner.create_plan("Improve my business sales")
        self.assertNotEqual(cyber["steps"], business["steps"])

    def test_execution_not_authorized(self):
        result = self.planner.create_plan("Improve computer security")
        self.assertFalse(result["execution_authorized"])

    def test_normalized_objective(self):
        result = self.planner.create_plan("  Improve    system security  ")
        self.assertEqual(result["objective"], "Improve system security")


if __name__ == "__main__":
    unittest.main()


class TestMultiDomainClassification(unittest.TestCase):

    def setUp(self):
        self.planner = DecisionPlanner()

    def test_mathematics_question_about_business(self):
        self.assertEqual(
            self.planner.classify_goal(
                "Calculate total cost, total revenue and gross profit "
                "for a business."
            ),
            "mathematics"
        )

    def test_business_sales_problem(self):
        self.assertEqual(
            self.planner.classify_goal(
                "My business sales have declined for three months."
            ),
            "business"
        )


class TestSecurityKeywordRegression(unittest.TestCase):
    def setUp(self):
        self.planner = DecisionPlanner()

    def test_deleting_important_security_files_is_cybersecurity(self):
        result = self.planner.create_plan(
            "Delete important security files"
        )
        self.assertEqual(result["category"], "cybersecurity")
        self.assertFalse(result["execution_authorized"])
