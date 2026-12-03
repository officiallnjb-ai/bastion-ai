import io
import json
import unittest
from unittest.mock import patch

from bastion_ai_provider import AIProvider, AIProviderError
from bastion_openai_provider import OpenAIProvider


class TestNaturalLanguageProvider(unittest.TestCase):
    def setUp(self):
        self.valid_result = {
            "answer": "Start by identifying the main objective.",
            "intent": "instructional",
            "steps": [
                "Write down the objective.",
                "Evaluate possible approaches."
            ],
            "alternatives": [],
            "clarifying_questions": [],
            "limitations": [],
        }

    def api_response(self, result):
        body = {
            "output": [{
                "type": "message",
                "content": [{
                    "type": "output_text",
                    "text": json.dumps(result),
                }],
            }]
        }
        return io.BytesIO(json.dumps(body).encode("utf-8"))

    def test_base_provider_fails_safely_without_capability(self):
        class ExistingProvider(AIProvider):
            def generate_reasoning(self, **kwargs):
                return {}

        provider = ExistingProvider()
        with self.assertRaises(AIProviderError):
            provider.understand_and_solve(
                objective="Explain photosynthesis"
            )

    def test_missing_api_key_is_rejected(self):
        provider = OpenAIProvider(api_key="")
        with self.assertRaisesRegex(AIProviderError, "not configured"):
            provider.understand_and_solve(
                objective="Explain photosynthesis"
            )

    @patch("bastion_openai_provider.urlopen")
    def test_valid_natural_language_response_is_returned(self, mocked_urlopen):
        mocked_urlopen.return_value = self.api_response(self.valid_result)
        provider = OpenAIProvider(api_key="test-key")

        result = provider.understand_and_solve(
            objective="Explain how photosynthesis works"
        )

        self.assertEqual(result, self.valid_result)
        mocked_urlopen.assert_called_once()

        request = mocked_urlopen.call_args.args[0]
        payload = json.loads(request.data.decode("utf-8"))
        self.assertIn("photosynthesis", payload["input"])

    @patch("bastion_openai_provider.urlopen")
    def test_invalid_model_response_is_rejected(self, mocked_urlopen):
        invalid = dict(self.valid_result)
        invalid["unexpected"] = "not allowed"
        mocked_urlopen.return_value = self.api_response(invalid)

        provider = OpenAIProvider(api_key="test-key")
        with self.assertRaisesRegex(AIProviderError, "failed validation"):
            provider.understand_and_solve(
                objective="Explain photosynthesis"
            )

    @patch("bastion_openai_provider.urlopen")
    def test_invalid_json_from_model_is_rejected(self, mocked_urlopen):
        body = {
            "output": [{
                "type": "message",
                "content": [{
                    "type": "output_text",
                    "text": "not-json"
                }],
            }]
        }
        mocked_urlopen.return_value = io.BytesIO(
            json.dumps(body).encode("utf-8")
        )

        provider = OpenAIProvider(api_key="test-key")
        with self.assertRaisesRegex(AIProviderError, "not valid JSON"):
            provider.understand_and_solve(
                objective="Explain photosynthesis"
            )


if __name__ == "__main__":
    unittest.main()
