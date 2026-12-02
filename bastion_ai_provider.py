"""
BASTION AI
Provider-independent AI integration interface
Phase 6.1
"""

from abc import ABC, abstractmethod


class AIProviderError(RuntimeError):
    """Raised when an AI provider encounters an error."""


class AIProvider(ABC):
    """
    Common interface for all AI providers.

    Providers must return structured reasoning.
    They must never authorize or execute actions.
    """

    PROVIDER_NAME = "base"

    def __init__(self, model=None):
        self.model = model

    @abstractmethod
    def generate_reasoning(
        self,
        *,
        objective,
        category,
        options,
        evaluation,
        historical_context
    ):
        """
        Generate additional reasoning for a decision.

        Expected response structure:

        {
            "summary": str,
            "reasoning": str,
            "considerations": list,
            "limitations": list
        }
        """
        raise NotImplementedError
