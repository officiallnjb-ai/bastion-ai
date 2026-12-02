
import tempfile
import unittest
import os

from bastion_learning import AdaptiveMemory
from bastion_evaluator import DecisionEvaluator
from bastion_intelligence import DecisionIntelligence


class TestDecisionIntelligence(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        memory_file = os.path.join(
            self.temp_dir.name,
            "test_experiences.json"
        )

        self.memory = AdaptiveMemory(memory_file)
        self.evaluator = DecisionEvaluator()

        self.intelligence = DecisionIntelligence(
            evaluator=self.evaluator,
            memory=self.memory
        )

        self.options = [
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

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_uses_relevant_experiences(self):
        self.memory.record_experience(
            "cybersecurity",
            "Protect company network from ransomware attacks",
            "Improve network security",
            "unsuccessful",
            "Previous security improvements did not stop ransomware."
        )

        result = self.intelligence.decide(
            "cybersecurity",
            "Protect company network against ransomware",
            self.options
        )

        self.assertTrue(
            result["historical_context"]["memory_used"]
        )

    def test_identifies_previous_failures(self):
        self.memory.record_experience(
            "cybersecurity",
            "Protect company network from ransomware attacks",
            "Improve network security",
            "unsuccessful",
            "Previous security improvements did not stop ransomware."
        )

        result = self.intelligence.decide(
            "cybersecurity",
            "Protect company network against ransomware",
            self.options
        )

        self.assertGreater(
            len(result["historical_context"]["warnings"]),
            0
        )

    def test_history_does_not_change_weighted_scores(self):
        direct = self.evaluator.compare(self.options)

        integrated = self.intelligence.decide(
            "cybersecurity",
            "Protect company network",
            self.options
        )

        self.assertEqual(
            direct["ranking"],
            integrated["ranking"]
        )

    def test_never_authorizes_execution(self):
        result = self.intelligence.decide(
            "cybersecurity",
            "Protect company network",
            self.options
        )

        self.assertFalse(result["execution_authorized"])



    def test_ai_provider_receives_historical_context(self):
        from unittest.mock import Mock

        provider = Mock()
        provider.generate_reasoning.return_value = {
            "summary": "Improve existing security.",
            "reasoning": "Historical experience supports this approach.",
            "considerations": ["Review previous failures."],
            "limitations": ["Past results are not guarantees."]
        }

        self.memory.record_experience(
            "cybersecurity",
            "Protect company network from ransomware attacks",
            "Improve network security",
            "unsuccessful",
            "Previous improvements did not stop ransomware."
        )

        intelligence = DecisionIntelligence(
            evaluator=self.evaluator,
            memory=self.memory,
            ai_provider=provider
        )

        result = intelligence.decide(
            "cybersecurity",
            "Protect company network against ransomware",
            self.options
        )

        provider.generate_reasoning.assert_called_once()

        supplied = provider.generate_reasoning.call_args.kwargs

        self.assertEqual(
            supplied["objective"],
            "Protect company network against ransomware"
        )
        self.assertEqual(supplied["category"], "cybersecurity")
        self.assertTrue(
            supplied["historical_context"]["memory_used"]
        )
        self.assertGreater(
            len(supplied["historical_context"]["warnings"]),
            0
        )
        self.assertIn("evaluation", supplied)

        self.assertIn("ai_reasoning", result)

    def test_ai_reasoning_does_not_change_deterministic_scores(self):
        from unittest.mock import Mock

        provider = Mock()
        provider.generate_reasoning.return_value = {
            "summary": "Alternative recommendation.",
            "reasoning": "Additional contextual analysis.",
            "considerations": [],
            "limitations": []
        }

        direct = self.evaluator.compare(self.options)

        intelligence = DecisionIntelligence(
            evaluator=self.evaluator,
            memory=self.memory,
            ai_provider=provider
        )

        integrated = intelligence.decide(
            "cybersecurity",
            "Protect company network",
            self.options
        )

        self.assertEqual(direct["ranking"], integrated["ranking"])

        for direct_item, integrated_item in zip(
            direct["ranking"],
            integrated["ranking"]
        ):
            self.assertEqual(
                direct_item["score"],
                integrated_item["score"]
            )

    def test_ai_provider_is_optional(self):
        result = self.intelligence.decide(
            "cybersecurity",
            "Protect company network",
            self.options
        )

        self.assertNotIn("ai_reasoning", result)
        self.assertFalse(result["execution_authorized"])

    def test_ai_reasoning_cannot_authorize_execution(self):
        from unittest.mock import Mock

        provider = Mock()
        provider.generate_reasoning.return_value = {
            "summary": "Action recommended.",
            "reasoning": "The AI recommends proceeding.",
            "considerations": [],
            "limitations": []
        }

        intelligence = DecisionIntelligence(
            evaluator=self.evaluator,
            memory=self.memory,
            ai_provider=provider
        )

        result = intelligence.decide(
            "cybersecurity",
            "Protect company network",
            self.options
        )

        self.assertFalse(result["execution_authorized"])

    def test_ai_reasoning_is_stored_separately(self):
        from unittest.mock import Mock

        ai_result = {
            "summary": "Supplementary reasoning.",
            "reasoning": "Independent explanation.",
            "considerations": [],
            "limitations": []
        }

        provider = Mock()
        provider.generate_reasoning.return_value = ai_result

        intelligence = DecisionIntelligence(
            evaluator=self.evaluator,
            memory=self.memory,
            ai_provider=provider
        )

        result = intelligence.decide(
            "cybersecurity",
            "Protect company network",
            self.options
        )

        self.assertEqual(result["ai_reasoning"], ai_result)
        self.assertIn("historical_context", result)
        self.assertIn("ranking", result)
        self.assertIn("recommendation", result)
        self.assertFalse(result["execution_authorized"])

if __name__ == "__main__":
    unittest.main()

