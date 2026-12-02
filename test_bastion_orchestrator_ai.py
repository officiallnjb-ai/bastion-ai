import unittest
from unittest.mock import Mock

from bastion_orchestrator import BastionOrchestrator
from bastion_planner import DecisionPlanner


class TestOrchestratorAIPlanning(unittest.TestCase):
    def setUp(self):
        self.intelligence = Mock()
        self.intelligence.decide.return_value = {
            "recommendation": "Improve security",
            "execution_authorized": False
        }

    def reasoning_result(self):
        return {
            "summary": "Security plan reviewed.",
            "reasoning": "The deterministic plan provides a structured approach.",
            "considerations": ["Review each step before action."],
            "limitations": ["This reasoning does not verify the environment."]
        }

    def make_system(self, provider=None):
        return BastionOrchestrator(
            intelligence=self.intelligence,
            planner=DecisionPlanner(),
            executor=Mock(),
            ai_provider=provider
        )

    def test_ai_provider_receives_deterministic_security_plan(self):
        provider = Mock()
        provider.generate_reasoning.return_value = self.reasoning_result()
        system = self.make_system(provider)

        result = system.assess(
            "Improve cybersecurity protections",
            [{"name": "Improve security"}]
        )

        self.assertTrue(result["success"])
        kwargs = provider.generate_reasoning.call_args.kwargs
        self.assertEqual(kwargs["objective"], result["plan"]["objective"])
        self.assertEqual(kwargs["category"], result["plan"]["category"])
        self.assertEqual(kwargs["options"], result["plan"]["steps"])
        self.assertEqual(kwargs["evaluation"], result["plan"])
        self.assertEqual(
            kwargs["historical_context"]["source"],
            "deterministic_security_plan"
        )

    def test_ai_plan_reasoning_is_stored_separately(self):
        provider = Mock()
        expected = self.reasoning_result()
        provider.generate_reasoning.return_value = expected
        result = self.make_system(provider).assess(
            "Improve cybersecurity protections",
            [{"name": "Improve security"}]
        )

        self.assertEqual(result["plan_ai_reasoning"], expected)
        self.assertIn("steps", result["plan"])
        self.assertIn("risk_assessment", result["plan"])

    def test_ai_provider_cannot_mutate_original_security_plan(self):
        provider = Mock()

        def mutate_copies(**kwargs):
            kwargs["evaluation"]["category"] = "tampered"
            kwargs["evaluation"]["risk_assessment"] = {"level": "LOW"}
            kwargs["evaluation"]["steps"][0] = "tampered"
            kwargs["options"][0] = "tampered"
            return self.reasoning_result()

        provider.generate_reasoning.side_effect = mutate_copies
        result = self.make_system(provider).assess(
            "Delete important security files",
            [{"name": "Improve security"}]
        )

        self.assertEqual(result["plan"]["category"], "cybersecurity")
        self.assertNotEqual(result["plan"]["steps"][0], "tampered")
        self.assertFalse(result["plan"]["execution_authorized"])
        self.assertFalse(result["execution_authorized"])

    def test_ai_provider_is_optional_for_security_planning(self):
        result = self.make_system().assess(
            "Improve cybersecurity protections",
            [{"name": "Improve security"}]
        )

        self.assertTrue(result["success"])
        self.assertNotIn("plan_ai_reasoning", result)
        self.assertEqual(result["plan"]["category"], "cybersecurity")
        self.assertFalse(result["execution_authorized"])

    def test_invalid_plan_does_not_call_ai_provider(self):
        provider = Mock()
        result = self.make_system(provider).assess(
            "   ",
            [{"name": "Improve security"}]
        )

        self.assertFalse(result["success"])
        self.assertFalse(result["execution_authorized"])
        provider.generate_reasoning.assert_not_called()


if __name__ == "__main__":
    unittest.main()
