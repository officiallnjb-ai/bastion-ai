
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


if __name__ == "__main__":
    unittest.main()

