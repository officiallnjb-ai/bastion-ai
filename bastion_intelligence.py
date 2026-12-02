"""
BASTION AI
Adaptive Decision Intelligence
Phase 3.3 / AI Integration Phase 6.4
"""

from bastion_evaluator import DecisionEvaluator
from bastion_learning import AdaptiveMemory


class DecisionIntelligence:
    VERSION = "0.2.0"

    def __init__(
        self,
        evaluator=None,
        memory=None,
        ai_provider=None
    ):
        self.evaluator = evaluator or DecisionEvaluator()
        self.memory = memory or AdaptiveMemory()
        self.ai_provider = ai_provider

    def decide(self, category, objective, options):
        """
        Evaluate alternatives using deterministic scoring,
        historical experience, and optional AI reasoning.

        AI reasoning is supplemental and cannot authorize execution
        or modify deterministic evaluation results.
        """

        if not isinstance(category, str) or not category.strip():
            raise ValueError("Category must be a non-empty string.")

        if not isinstance(objective, str) or not objective.strip():
            raise ValueError("Objective must be a non-empty string.")

        experiences = self.memory.retrieve_relevant_experiences(
            category=category,
            objective=objective,
            limit=5
        )

        # Deterministic evaluation remains the source of scores.
        result = self.evaluator.compare(options)

        outcome_summary = self.memory.summarize_outcomes(category)

        unsuccessful = [
            experience for experience in experiences
            if experience.get("outcome") == "unsuccessful"
        ]

        historical_context = {
            "memory_used": bool(experiences),
            "relevant_experience_count": len(experiences),
            "category_outcome_summary": outcome_summary,
            "relevant_experiences": experiences,
            "warnings": [
                {
                    "previous_decision": item.get("decision"),
                    "previous_feedback": item.get("feedback"),
                    "relevance_score": item.get("relevance_score")
                }
                for item in unsuccessful
            ]
        }

        result["historical_context"] = historical_context

        result["intelligence_version"] = self.VERSION

        result["decision_note"] = (
            "Historical experiences provide additional context. "
            "They do not automatically change evaluation scores "
            "or authorize execution."
        )

        # AI reasoning is optional and remains separate
        # from the deterministic evaluation.
        if self.ai_provider is not None:
            ai_reasoning = self.ai_provider.generate_reasoning(
                objective=objective,
                category=category,
                options=options,
                evaluation=result,
                historical_context=historical_context
            )

            result["ai_reasoning"] = ai_reasoning

        # Explicitly preserve the security boundary.
        result["execution_authorized"] = False

        return result
