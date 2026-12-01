
"""
BASTION AI
Adaptive Experience Memory
Phase 3.2
"""

import json
import os
import re
from datetime import datetime


class AdaptiveMemory:

    STOPWORDS = {
        "the", "a", "an", "and", "or", "to", "of", "in",
        "for", "on", "with", "is", "are", "my", "our",
        "improve", "better", "using", "use"
    }

    def __init__(self, memory_file="bastion_experiences.json"):
        self.memory_file = memory_file
        self.experiences = self.load_experiences()

    def load_experiences(self):
        if not os.path.exists(self.memory_file):
            return []

        try:
            with open(self.memory_file, "r", encoding="utf-8") as file:
                data = json.load(file)
            return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            return []

    def save_experiences(self):
        temporary_file = self.memory_file + ".tmp"

        with open(temporary_file, "w", encoding="utf-8") as file:
            json.dump(self.experiences, file, indent=4)

        os.replace(temporary_file, self.memory_file)

    def record_experience(
        self, category, objective, decision, outcome, feedback
    ):
        fields = {
            "category": category,
            "objective": objective,
            "decision": decision,
            "feedback": feedback
        }

        for field, value in fields.items():
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be a non-empty string.")

        if outcome not in ["successful", "unsuccessful", "unknown"]:
            raise ValueError(
                "Outcome must be successful, unsuccessful, or unknown."
            )

        experience = {
            "category": category.strip().lower(),
            "objective": objective.strip(),
            "decision": decision.strip(),
            "outcome": outcome,
            "feedback": feedback.strip(),
            "timestamp": datetime.now().isoformat()
        }

        self.experiences.append(experience)
        self.save_experiences()

        return experience

    def retrieve_experiences(self, category=None):
        if category is None:
            return self.experiences.copy()

        if not isinstance(category, str) or not category.strip():
            raise ValueError("Category must be a non-empty string.")

        normalized = category.strip().lower()

        return [
            item for item in self.experiences
            if item.get("category") == normalized
        ]

    def tokenize(self, text):
        words = re.findall(r"[a-z0-9]+", text.lower())
        return {
            word for word in words
            if word not in self.STOPWORDS and len(word) > 1
        }

    def retrieve_relevant_experiences(
        self, category, objective, limit=5
    ):
        if not isinstance(category, str) or not category.strip():
            raise ValueError("Category must be a non-empty string.")

        if not isinstance(objective, str) or not objective.strip():
            raise ValueError("Objective must be a non-empty string.")

        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise ValueError("Limit must be a positive integer.")

        requested_terms = self.tokenize(objective)

        if not requested_terms:
            return []

        matches = []

        for experience in self.retrieve_experiences(category):
            previous_terms = self.tokenize(
                experience.get("objective", "")
            )

            shared_terms = requested_terms.intersection(previous_terms)

            if not shared_terms:
                continue

            union = requested_terms.union(previous_terms)
            relevance = len(shared_terms) / len(union)

            result = experience.copy()
            result["relevance_score"] = round(relevance, 3)
            matches.append(result)

        matches.sort(
            key=lambda item: (
                item["relevance_score"],
                item.get("timestamp", "")
            ),
            reverse=True
        )

        return matches[:limit]

    def summarize_outcomes(self, category=None):
        experiences = self.retrieve_experiences(category)

        summary = {
            "total": len(experiences),
            "successful": 0,
            "unsuccessful": 0,
            "unknown": 0
        }

        for experience in experiences:
            outcome = experience.get("outcome")

            if outcome in summary:
                summary[outcome] += 1

        return summary


if __name__ == "__main__":
    memory = AdaptiveMemory()

    print("BASTION ADAPTIVE MEMORY")
    print("=" * 40)
    print("Recorded experiences:", len(memory.experiences))
    print("Outcome summary:", memory.summarize_outcomes())

