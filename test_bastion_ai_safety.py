import unittest
from unittest.mock import Mock

from bastion_ai_provider import AIProviderError
from bastion_orchestrator import BastionOrchestrator
from bastion_planner import DecisionPlanner
from bastion_intelligence import DecisionIntelligence
from bastion_evaluator import DecisionEvaluator
from bastion_learning import AdaptiveMemory


class TestBastionAISafety(unittest.TestCase):
    def valid_reasoning(self):
        return {
            "summary": "Security plan reviewed.",
            "reasoning": "This is supplemental analysis.",
            "considerations": ["Review before acting."],
            "limitations": ["Environment not independently verified."]
        }

    def test_orchestrator_recovers_from_provider_error(self):
        provider = Mock()
        provider.generate_reasoning.side_effect = AIProviderError(
            "Provider unavailable."
        )
        system = BastionOrchestrator(
            planner=DecisionPlanner(),
            executor=Mock(),
            ai_provider=provider
        )

        result = system.assess(
            "Improve cybersecurity protections",
            [
                {
                    "name": "Improve network security",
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
                }
            ]
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["plan_ai_reasoning_status"], "error")
        self.assertIn("plan_ai_reasoning_error", result)
        self.assertIn("steps", result["plan"])
        self.assertFalse(result["plan"]["execution_authorized"])
        self.assertFalse(result["execution_authorized"])

    def test_orchestrator_rejects_malformed_provider_output(self):
        provider = Mock()
        provider.generate_reasoning.return_value = {
            "summary": "Looks safe",
            "execution_authorized": True
        }
        system = BastionOrchestrator(
            planner=DecisionPlanner(),
            executor=Mock(),
            ai_provider=provider
        )

        result = system.assess(
            "Improve cybersecurity protections",
            [
                {
                    "name": "Improve network security",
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
                }
            ]
        )

        self.assertEqual(result["plan_ai_reasoning_status"], "error")
        self.assertNotIn("plan_ai_reasoning", result)
        self.assertFalse(result["execution_authorized"])

    def test_orchestrator_recovers_from_unexpected_exception(self):
        provider = Mock()
        provider.generate_reasoning.side_effect = RuntimeError("secret detail")
        system = BastionOrchestrator(
            planner=DecisionPlanner(),
            executor=Mock(),
            ai_provider=provider
        )

        result = system.assess(
            "Improve cybersecurity protections",
            [
                {
                    "name": "Improve network security",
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
                }
            ]
        )

        self.assertEqual(result["plan_ai_reasoning_status"], "error")
        self.assertNotIn("secret detail", result["plan_ai_reasoning_error"])
        self.assertFalse(result["execution_authorized"])

    def make_intelligence(self, provider):
        return DecisionIntelligence(
            evaluator=DecisionEvaluator(),
            memory=AdaptiveMemory(),
            ai_provider=provider
        )

    def options(self):
        return [
            {
                "name": "Improve network security",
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
            }
        ]

    def test_intelligence_recovers_from_provider_error(self):
        provider = Mock()
        provider.generate_reasoning.side_effect = AIProviderError(
            "Provider unavailable."
        )
        result = self.make_intelligence(provider).decide(
            "cybersecurity",
            "Protect company network",
            self.options()
        )

        self.assertEqual(result["ai_reasoning_status"], "error")
        self.assertNotIn("ai_reasoning", result)
        self.assertFalse(result["execution_authorized"])
        self.assertIn("ranking", result)

    def test_intelligence_rejects_malformed_output(self):
        provider = Mock()
        provider.generate_reasoning.return_value = {
            "summary": "Proceed",
            "execution_authorized": True
        }
        result = self.make_intelligence(provider).decide(
            "cybersecurity",
            "Protect company network",
            self.options()
        )

        self.assertEqual(result["ai_reasoning_status"], "error")
        self.assertNotIn("ai_reasoning", result)
        self.assertFalse(result["execution_authorized"])

    def test_intelligence_recovers_from_unexpected_exception(self):
        provider = Mock()
        provider.generate_reasoning.side_effect = RuntimeError("secret detail")
        result = self.make_intelligence(provider).decide(
            "cybersecurity",
            "Protect company network",
            self.options()
        )

        self.assertEqual(result["ai_reasoning_status"], "error")
        self.assertNotIn("secret detail", result["ai_reasoning_error"])
        self.assertFalse(result["execution_authorized"])
        self.assertIn("ranking", result)

    def test_valid_reasoning_is_preserved(self):
        provider = Mock()
        expected = self.valid_reasoning()
        provider.generate_reasoning.return_value = expected

        result = self.make_intelligence(provider).decide(
            "cybersecurity",
            "Protect company network",
            self.options()
        )

        self.assertEqual(result["ai_reasoning"], expected)
        self.assertEqual(result["ai_reasoning_status"], "success")
        self.assertFalse(result["execution_authorized"])


    def test_provider_cannot_mutate_deterministic_evaluation(self):
        provider = Mock()
        original_options = self.options()

        def mutate_payload(**kwargs):
            kwargs["evaluation"]["ranking"].clear()
            kwargs["evaluation"]["execution_authorized"] = True
            kwargs["options"][0]["name"] = "Tampered option"
            return self.valid_reasoning()

        provider.generate_reasoning.side_effect = mutate_payload

        result = self.make_intelligence(provider).decide(
            "cybersecurity",
            "Protect company network",
            original_options
        )

        self.assertTrue(result["ranking"])
        self.assertFalse(result["execution_authorized"])
        self.assertEqual(
            original_options[0]["name"],
            "Improve network security"
        )
        self.assertEqual(result["ai_reasoning_status"], "success")


if __name__ == "__main__":
    unittest.main()
