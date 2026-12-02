import io
import json
import unittest
from unittest.mock import patch

from bastion_openai_provider import OpenAIProvider
from bastion_ai_provider import AIProviderError


class TestOpenAIProvider(unittest.TestCase):

    def setUp(self):
        self.provider = OpenAIProvider(
            api_key="test-key",
            model="test-model"
        )

    def mock_response(self, result):
        body = {
            "output": [
                {
                    "type": "message",
                    "content": [
                        {
                            "type": "output_text",
                            "text": json.dumps(result)
                        }
                    ]
                }
            ]
        }
        return io.BytesIO(json.dumps(body).encode("utf-8"))

    def test_provider_configuration(self):
        self.assertEqual(self.provider.PROVIDER_NAME, "openai")
        self.assertEqual(self.provider.model, "test-model")

    def test_missing_api_key_is_rejected(self):
        provider = OpenAIProvider(api_key="")

        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaises(AIProviderError):
                provider.generate_reasoning(
                    objective="Improve security",
                    category="cybersecurity",
                    options=[],
                    evaluation={},
                    historical_context={}
                )

    @patch("bastion_openai_provider.urlopen")
    def test_successful_responses_api_request(self, mock_urlopen):
        expected = {
            "summary": "Improve existing security.",
            "reasoning": "It has the strongest supplied score.",
            "considerations": ["Review implementation costs."],
            "limitations": ["Scores were not independently verified."]
        }

        mock_urlopen.return_value = self.mock_response(expected)

        result = self.provider.generate_reasoning(
            objective="Improve computer security",
            category="cybersecurity",
            options=[{"name": "Improve security"}],
            evaluation={"recommendation": "Improve security"},
            historical_context={}
        )

        self.assertEqual(result, expected)
        mock_urlopen.assert_called_once()

        request = mock_urlopen.call_args[0][0]
        self.assertEqual(request.full_url, self.provider.API_URL)
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(
            request.get_header("Authorization"),
            "Bearer test-key"
        )

        payload = json.loads(request.data.decode("utf-8"))
        self.assertEqual(payload["model"], "test-model")
        self.assertNotIn("tools", payload)

    @patch("bastion_openai_provider.urlopen")
    def test_invalid_model_output_is_rejected(self, mock_urlopen):
        mock_urlopen.return_value = self.mock_response(
            {"unexpected": "shape"}
        )

        result = self.provider.generate_reasoning(
            objective="Improve security",
            category="cybersecurity",
            options=[],
            evaluation={},
            historical_context={}
        )

        self.assertEqual(result, {"unexpected": "shape"})

    @patch("bastion_openai_provider.urlopen")
    def test_connection_failure_is_safe(self, mock_urlopen):
        from urllib.error import URLError

        mock_urlopen.side_effect = URLError("network unavailable")

        with self.assertRaises(AIProviderError):
            self.provider.generate_reasoning(
                objective="Improve security",
                category="cybersecurity",
                options=[],
                evaluation={},
                historical_context={}
            )

    def test_empty_objective_is_rejected(self):
        with self.assertRaises(ValueError):
            self.provider.generate_reasoning(
                objective=" ",
                category="cybersecurity",
                options=[],
                evaluation={},
                historical_context={}
            )


if __name__ == "__main__":
    unittest.main()
