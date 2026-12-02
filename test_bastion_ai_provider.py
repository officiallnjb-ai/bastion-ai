import unittest

from bastion_ai_provider import AIProvider


class TestAIProviderInterface(unittest.TestCase):

    def test_base_provider_cannot_be_instantiated(self):
        with self.assertRaises(TypeError):
            AIProvider()

    def test_provider_implementation_obeys_interface(self):

        class FakeProvider(AIProvider):
            PROVIDER_NAME = "test"

            def generate_reasoning(
                self,
                *,
                objective,
                category,
                options,
                evaluation,
                historical_context
            ):
                return {
                    "summary": "Test summary",
                    "reasoning": "Test reasoning",
                    "considerations": [],
                    "limitations": []
                }

        provider = FakeProvider(model="test-model")

        result = provider.generate_reasoning(
            objective="Improve security",
            category="cybersecurity",
            options=[],
            evaluation={},
            historical_context={}
        )

        self.assertEqual(provider.PROVIDER_NAME, "test")
        self.assertEqual(provider.model, "test-model")
        self.assertEqual(result["summary"], "Test summary")
        self.assertIn("reasoning", result)
        self.assertIn("considerations", result)
        self.assertIn("limitations", result)


if __name__ == "__main__":
    unittest.main()
