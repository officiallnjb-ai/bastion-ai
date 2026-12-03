import io
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from bastion_gemini_provider import GeminiProvider
from bastion_ai_provider import AIProviderError


VALID_NL = {
    "answer": "A computer uses memory to hold active working data.",
    "intent": "informational",
    "steps": [],
    "alternatives": [],
    "clarifying_questions": [],
    "limitations": []
}

VALID_REASONING = {
    "summary": "The proposal is reasonable.",
    "reasoning": "The available information supports this approach.",
    "considerations": ["Verify the assumptions."],
    "limitations": ["The assessment uses supplied information."]
}


def fake_response(data):
    return io.BytesIO(json.dumps(data).encode("utf-8"))


class TestGeminiProvider(unittest.TestCase):

    def setUp(self):
        self.provider = GeminiProvider(
            api_key="test-secret",
            model="gemini-2.5-flash"
        )

    @patch.dict("os.environ", {}, clear=True)
    def test_missing_api_key_is_rejected(self):
        provider = GeminiProvider()
        with self.assertRaises(AIProviderError):
            provider.understand_and_solve(
                objective="Explain computer memory"
            )

    @patch("bastion_gemini_provider.urlopen")
    def test_successful_natural_language_response(self, mocked):
        mocked.return_value = fake_response({
            "candidates": [{
                "content": {
                    "parts": [{"text": json.dumps(VALID_NL)}]
                }
            }]
        })

        result = self.provider.understand_and_solve(
            objective="Explain computer memory"
        )

        self.assertEqual(result, VALID_NL)
        request = mocked.call_args.args[0]
        self.assertEqual(
            request.get_header("X-goog-api-key"),
            "test-secret"
        )

    @patch("bastion_gemini_provider.urlopen")
    def test_successful_structured_reasoning(self, mocked):
        mocked.return_value = fake_response({
            "candidates": [{
                "content": {
                    "parts": [{"text": json.dumps(VALID_REASONING)}]
                }
            }]
        })

        result = self.provider.generate_reasoning(
            objective="Choose a backup strategy",
            category="general",
            options=[],
            evaluation={},
            historical_context=[]
        )

        self.assertEqual(result, VALID_REASONING)

    @patch("bastion_gemini_provider.urlopen")
    def test_invalid_natural_language_response_is_rejected(self, mocked):
        mocked.return_value = fake_response({
            "candidates": [{
                "content": {"parts": [{"text": '{"answer":"bad"}'}]}
            }]
        })

        with self.assertRaises(AIProviderError):
            self.provider.understand_and_solve(
                objective="Explain computer memory"
            )

    @patch("bastion_gemini_provider.urlopen")
    def test_invalid_json_is_rejected(self, mocked):
        mocked.return_value = fake_response({
            "candidates": [{
                "content": {"parts": [{"text": "not json"}]}
            }]
        })

        with self.assertRaises(AIProviderError):
            self.provider.understand_and_solve(
                objective="Explain computer memory"
            )

    @patch("bastion_gemini_provider.time.sleep")
    @patch("bastion_gemini_provider.urlopen")
    def test_temporary_503_is_retried(self, mocked, mocked_sleep):
        mocked.side_effect = [
            HTTPError(
                "https://example.invalid", 503,
                "Unavailable", {}, None
            ),
            fake_response({
                "candidates": [{
                    "content": {
                        "parts": [{"text": json.dumps(VALID_NL)}]
                    }
                }]
            })
        ]

        result = self.provider.understand_and_solve(
            objective="Explain computer memory"
        )

        self.assertEqual(result, VALID_NL)
        self.assertEqual(mocked.call_count, 2)
        mocked_sleep.assert_called_once_with(1)

    @patch("bastion_gemini_provider.urlopen")
    def test_http_error_is_handled(self, mocked):
        mocked.side_effect = HTTPError(
            "https://example.invalid", 429, "Rate limited", {}, None
        )

        with self.assertRaisesRegex(AIProviderError, "429"):
            self.provider.understand_and_solve(
                objective="Explain computer memory"
            )

    def test_invalid_model_name_is_rejected(self):
        with self.assertRaises(ValueError):
            GeminiProvider(api_key="test", model="../invalid")


if __name__ == "__main__":
    unittest.main()
