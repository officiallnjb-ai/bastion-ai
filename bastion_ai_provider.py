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



    def understand_and_solve(self, *, objective):
        """Understand and answer a natural-language request.

        Providers that do not implement this capability fail safely.
        """
        raise AIProviderError(
            "This AI provider does not support natural-language understanding."
        )

def validate_reasoning_result(result):
    """Validate structured reasoning returned by any AI provider."""
    if not isinstance(result, dict):
        raise AIProviderError("AI reasoning must be a JSON object.")

    required = {
        "summary", "reasoning", "considerations", "limitations"
    }
    if set(result) != required:
        raise AIProviderError(
            "AI reasoning contains missing or unexpected fields."
        )

    summary = result["summary"]
    reasoning = result["reasoning"]

    if not isinstance(summary, str) or not summary.strip():
        raise AIProviderError("AI reasoning summary is invalid.")
    if len(summary) > 1000:
        raise AIProviderError("AI reasoning summary is oversized.")

    if not isinstance(reasoning, str) or not reasoning.strip():
        raise AIProviderError("AI reasoning explanation is invalid.")
    if len(reasoning) > 4000:
        raise AIProviderError("AI reasoning explanation is oversized.")

    total = len(summary) + len(reasoning)

    for field in ("considerations", "limitations"):
        items = result[field]
        if not isinstance(items, list) or len(items) > 8:
            raise AIProviderError(
                "AI reasoning " + field + " must be a list of at most 8 items."
            )

        for item in items:
            if not isinstance(item, str) or not item.strip():
                raise AIProviderError(
                    "AI reasoning " + field + " contains an invalid item."
                )
            if len(item) > 500:
                raise AIProviderError(
                    "AI reasoning " + field + " contains an oversized item."
                )
            total += len(item)

    if total > 9000:
        raise AIProviderError("AI reasoning exceeds the total content limit.")

    return result
