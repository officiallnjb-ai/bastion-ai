
import os
import tempfile
import unittest

from bastion_learning import AdaptiveMemory


class TestAdaptiveMemory(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.memory_file = os.path.join(
            self.temp_dir.name, "test_memory.json"
        )
        self.memory = AdaptiveMemory(self.memory_file)

    def tearDown(self):
        self.temp_dir.cleanup()

    def add_experience(self, category, objective, outcome="successful"):
        return self.memory.record_experience(
            category, objective, "Apply security controls",
            outcome, "Recorded feedback."
        )

    def test_records_experience(self):
        result = self.add_experience(
            "cybersecurity", "Improve network security"
        )
        self.assertEqual(result["outcome"], "successful")

    def test_persists_experience(self):
        self.add_experience("business", "Improve sales")
        reloaded = AdaptiveMemory(self.memory_file)
        self.assertEqual(len(reloaded.experiences), 1)

    def test_retrieves_by_category(self):
        self.add_experience("business", "Increase sales")
        self.add_experience("cybersecurity", "Secure accounts")
        self.assertEqual(
            len(self.memory.retrieve_experiences("business")), 1
        )

    def test_category_is_normalized(self):
        self.add_experience("BUSINESS", "Increase sales")
        self.assertEqual(
            len(self.memory.retrieve_experiences("business")), 1
        )

    def test_rejects_invalid_outcome(self):
        with self.assertRaises(ValueError):
            self.memory.record_experience(
                "business", "Increase sales", "Advertise",
                "maybe", "Uncertain."
            )

    def test_rejects_empty_objective(self):
        with self.assertRaises(ValueError):
            self.memory.record_experience(
                "business", "", "Advertise",
                "successful", "Positive result."
            )

    def test_summarizes_outcomes(self):
        self.add_experience("business", "Task A", "successful")
        self.add_experience("business", "Task B", "unsuccessful")
        self.add_experience("business", "Task C", "unknown")

        summary = self.memory.summarize_outcomes("business")

        self.assertEqual(summary["total"], 3)
        self.assertEqual(summary["successful"], 1)
        self.assertEqual(summary["unsuccessful"], 1)
        self.assertEqual(summary["unknown"], 1)

    def test_empty_memory(self):
        self.assertEqual(
            self.memory.summarize_outcomes()["total"], 0
        )

    def test_finds_relevant_experiences(self):
        self.add_experience(
            "cybersecurity", "Improve network security"
        )

        results = self.memory.retrieve_relevant_experiences(
            "cybersecurity", "Improve network security"
        )

        self.assertEqual(len(results), 1)
        self.assertGreater(results[0]["relevance_score"], 0)

    def test_ignores_unrelated_experiences(self):
        self.add_experience(
            "cybersecurity", "Improve network security"
        )

        results = self.memory.retrieve_relevant_experiences(
            "cybersecurity", "Manage property tenants"
        )

        self.assertEqual(results, [])

    def test_retrieves_only_matching_category(self):
        self.add_experience(
            "business", "Improve network security"
        )

        results = self.memory.retrieve_relevant_experiences(
            "cybersecurity", "Improve network security"
        )

        self.assertEqual(results, [])

    def test_respects_result_limit(self):
        for number in range(4):
            self.add_experience(
                "business", f"Improve business sales {number}"
            )

        results = self.memory.retrieve_relevant_experiences(
            "business", "Improve business sales", limit=2
        )

        self.assertEqual(len(results), 2)

    def test_rejects_invalid_limit(self):
        with self.assertRaises(ValueError):
            self.memory.retrieve_relevant_experiences(
                "business", "Improve sales", limit=0
            )


if __name__ == "__main__":
    unittest.main()
