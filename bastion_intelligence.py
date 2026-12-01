
"""
BASTION AI
Adaptive Decision Intelligence
Phase 3.3
"""

from bastion_evaluator import DecisionEvaluator
from bastion_learning import AdaptiveMemory


class DecisionIntelligence:

    VERSION = "0.1.0"

    def __init__(self, evaluator=None, memory=None):
        self.evaluator = evaluator or DecisionEvaluator()
        self.memory = memory or AdaptiveMemory()

    def decide(self, category, objective, options):
        """
        Evaluate alternatives using the existing evaluator
        and provide relevant historical experience as context.
        """

        if not isinstance(category, str) or not category.strip():
            raise ValueError("Category must be a non-empty string.")

        if not isinstance(objective, str) or not objective.strip():
            raise ValueError("Objective must be a non-empty string.")

        # Retrieve relevant historical experiences.
        experiences = self.memory.retrieve_relevant_experiences(
            category=category,
            objective=objective,
            limit=5
        )

        # Preserve the existing weighted evaluation.
        result = self.evaluator.compare(options)

        # Summarize the historical outcomes in this category.
        outcome_summary = self.memory.summarize_outcomes(category)

        unsuccessful = [
            experience for experience in experiences
            if experience.get("outcome") == "unsuccessful"
        ]

        result["historical_context"] = {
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

        result["intelligence_version"] = self.VERSION

        result["decision_note"] = (
            "Historical experiences provide additional context. "
            "They do not automatically change evaluation scores "
            "or authorize execution."
        )

        return result

