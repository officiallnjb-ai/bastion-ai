import os
import tempfile
import unittest
from unittest.mock import patch

from bastion_ai_provider import AIProviderError
from bastion_gemini_provider import GeminiProvider
from bastion_openai_provider import OpenAIProvider
from bastion_web import build_system


class TestProviderSelection(unittest.TestCase):
    def build_with_env(self, values):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        with patch.dict(os.environ, values, clear=True):
            return build_system(temporary.name)

    def test_auto_selects_gemini_when_key_exists(self):
        system, _, _, mode = self.build_with_env({
            "GEMINI_API_KEY": "test-gemini-key"
        })
        self.assertIsInstance(system.ai_provider, GeminiProvider)
        self.assertEqual(mode, "live")

    def test_auto_selects_openai_when_only_openai_key_exists(self):
        system, _, _, mode = self.build_with_env({
            "OPENAI_API_KEY": "test-openai-key"
        })
        self.assertIsInstance(system.ai_provider, OpenAIProvider)
        self.assertEqual(mode, "live")

    def test_auto_uses_simulated_mode_without_keys(self):
        system, _, _, mode = self.build_with_env({})
        self.assertEqual(
            system.ai_provider.PROVIDER_NAME, "simulated"
        )
        self.assertEqual(mode, "simulated")

    def test_explicit_gemini_without_key_fails_clearly(self):
        with self.assertRaisesRegex(AIProviderError, "GEMINI_API_KEY"):
            self.build_with_env({"BASTION_AI_PROVIDER": "gemini"})

    def test_explicit_openai_without_key_fails_clearly(self):
        with self.assertRaisesRegex(AIProviderError, "OPENAI_API_KEY"):
            self.build_with_env({"BASTION_AI_PROVIDER": "openai"})

    def test_unknown_provider_is_rejected(self):
        with self.assertRaisesRegex(AIProviderError, "Unknown"):
            self.build_with_env({"BASTION_AI_PROVIDER": "unknown"})


if __name__ == "__main__":
    unittest.main()
