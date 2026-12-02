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

        self.valid_result = {
            "summary": "Improve existing security.",
            "reasoning": "It has the strongest supplied score.",
            "considerations": ["Review implementation costs."],
            "limitations": ["Scores were not independently verified."]
        }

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
        mock_urlopen.return_value = self.mock_response(
            self.valid_result
        )

        result = self.provider.generate_reasoning(
            objective="Improve computer security",
            category="cybersecurity",
            options=[{"name": "Improve security"}],
            evaluation={"recommendation": "Improve security"},
            historical_context={}
        )

        self.assertEqual(result, self.valid_result)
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

        with self.assertRaises(AIProviderError):
            self.provider.generate_reasoning(
                objective="Improve security",
                category="cybersecurity",
                options=[],
                evaluation={},
                historical_context={}
            )

    def test_rejects_missing_fields(self):
        result = dict(self.valid_result)
        del result["limitations"]

        with self.assertRaises(AIProviderError):
            self.provider.validate_reasoning_result(result)

    def test_rejects_unexpected_fields(self):
        result = dict(self.valid_result)
        result["execution_authorized"] = True

        with self.assertRaises(AIProviderError):
            self.provider.validate_reasoning_result(result)

    def test_rejects_non_object_result(self):
        for result in ([], "text", None, 123):
            with self.subTest(result=result):
                with self.assertRaises(AIProviderError):
                    self.provider.validate_reasoning_result(result)

    def test_rejects_empty_summary(self):
        result = dict(self.valid_result)
        result["summary"] = "  "

        with self.assertRaises(AIProviderError):
            self.provider.validate_reasoning_result(result)

    def test_rejects_wrong_reasoning_type(self):
        result = dict(self.valid_result)
        result["reasoning"] = ["not", "a", "string"]

        with self.assertRaises(AIProviderError):
            self.provider.validate_reasoning_result(result)

    def test_rejects_non_list_considerations(self):
        result = dict(self.valid_result)
        result["considerations"] = "not a list"

        with self.assertRaises(AIProviderError):
            self.provider.validate_reasoning_result(result)

    def test_rejects_invalid_list_items(self):
        result = dict(self.valid_result)
        result["considerations"] = ["valid", "", 42]

        with self.assertRaises(AIProviderError):
            self.provider.validate_reasoning_result(result)

    def test_rejects_too_many_list_items(self):
        result = dict(self.valid_result)
        result["considerations"] = ["item"] * 9

        with self.assertRaises(AIProviderError):
            self.provider.validate_reasoning_result(result)

    def test_rejects_oversized_summary(self):
        result = dict(self.valid_result)
        result["summary"] = "x" * 1001

        with self.assertRaises(AIProviderError):
            self.provider.validate_reasoning_result(result)

    def test_rejects_oversized_list_item(self):
        result = dict(self.valid_result)
        result["limitations"] = ["x" * 501]

        with self.assertRaises(AIProviderError):
            self.provider.validate_reasoning_result(result)

    def test_rejects_oversized_total_content(self):
        result = {
            "summary": "s" * 1000,
            "reasoning": "r" * 4000,
            "considerations": ["c" * 500] * 8,
            "limitations": ["l" * 500] * 8
        }

        with self.assertRaises(AIProviderError):
            self.provider.validate_reasoning_result(result)

    def test_valid_empty_lists_are_accepted(self):
        result = dict(self.valid_result)
        result["considerations"] = []
        result["limitations"] = []

        self.assertEqual(
            self.provider.validate_reasoning_result(result),
            result
        )

    @patch("bastion_openai_provider.urlopen")
    def test_oversized_model_response_is_rejected(self, mock_urlopen):
        oversized = {
            "output": [
                {
                    "type": "message",
                    "content": [
                        {
                            "type": "output_text",
                            "text": "x" * (
                                self.provider.MAX_RESPONSE_CHARS + 1
                            )
                        }
                    ]
                }
            ]
        }
        mock_urlopen.return_value = io.BytesIO(
            json.dumps(oversized).encode("utf-8")
        )

        with self.assertRaises(AIProviderError):
            self.provider.generate_reasoning(
                objective="Improve security",
                category="cybersecurity",
                options=[],
                evaluation={},
                historical_context={}
            )

    @patch("bastion_openai_provider.urlopen")
    def test_malformed_api_structure_is_rejected(self, mock_urlopen):
        mock_urlopen.return_value = io.BytesIO(
            json.dumps({"output": "unexpected"}).encode("utf-8")
        )

        with self.assertRaises(AIProviderError):
            self.provider.generate_reasoning(
                objective="Improve security",
                category="cybersecurity",
                options=[],
                evaluation={},
                historical_context={}
            )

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
