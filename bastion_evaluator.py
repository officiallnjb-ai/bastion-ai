
"""
BASTION AI
Adaptive Decision Evaluation Engine
Phase 2.3
"""

from datetime import datetime


class DecisionEvaluator:

    VERSION = "0.1.0"

    # Weights represent the relative importance of each criterion.
    WEIGHTS = {
        "impact": 0.35,
        "feasibility": 0.30,
        "affordability": 0.20,
        "safety": 0.15
    }

    def validate_options(self, options):
        """Validate decision alternatives and their scores."""

        if not isinstance(options, list) or len(options) < 2:
            raise ValueError(
                "At least two decision alternatives are required."
            )

        names = set()

        for option in options:
            if not isinstance(option, dict):
                raise ValueError("Each alternative must be a dictionary.")

            name = option.get("name")

            if not isinstance(name, str) or not name.strip():
                raise ValueError("Every alternative needs a name.")

            normalized_name = name.strip().lower()

            if normalized_name in names:
                raise ValueError("Alternative names must be unique.")

            names.add(normalized_name)

            for criterion in [
                "impact", "feasibility", "cost", "risk"
            ]:
                value = option.get(criterion)

                if isinstance(value, bool) or not isinstance(value, int):
                    raise ValueError(
                        f"{name}: {criterion} must be an integer."
                    )

                if not 1 <= value <= 5:
                    raise ValueError(
                        f"{name}: {criterion} must be between 1 and 5."
                    )

        return True

    def evaluate_option(self, option):
        """Calculate a transparent weighted decision score."""

        impact = option["impact"]
        feasibility = option["feasibility"]

        # Lower cost and risk scores are preferable.
        affordability = 6 - option["cost"]
        safety = 6 - option["risk"]

        score = (
            impact * self.WEIGHTS["impact"]
            + feasibility * self.WEIGHTS["feasibility"]
            + affordability * self.WEIGHTS["affordability"]
            + safety * self.WEIGHTS["safety"]
        )

        return {
            "name": option["name"].strip(),
            "score": round(score, 2),
            "criteria": {
                "impact": impact,
                "feasibility": feasibility,
                "affordability": affordability,
                "safety": safety
            },
            "strengths": self.identify_strengths(option),
            "tradeoffs": self.identify_tradeoffs(option)
        }

    def identify_strengths(self, option):
        """Identify the strongest characteristics."""

        strengths = []

        if option["impact"] >= 4:
            strengths.append("High expected impact")

        if option["feasibility"] >= 4:
            strengths.append("High implementation feasibility")

        if option["cost"] <= 2:
            strengths.append("Relatively affordable")

        if option["risk"] <= 2:
            strengths.append("Relatively low risk")

        if not strengths:
            strengths.append(
                "No criterion achieved the high-strength threshold"
            )

        return strengths

    def identify_tradeoffs(self, option):
        """Identify weaknesses and potential disadvantages."""

        tradeoffs = []

        if option["impact"] <= 2:
            tradeoffs.append("Limited expected impact")

        if option["feasibility"] <= 2:
            tradeoffs.append("Difficult to implement")

        if option["cost"] >= 4:
            tradeoffs.append("High cost")

        if option["risk"] >= 4:
            tradeoffs.append("High potential risk")

        if not tradeoffs:
            tradeoffs.append(
                "No major weakness identified by the supplied scores"
            )

        return tradeoffs

    def compare(self, options):
        """Rank alternatives and explain the recommendation."""

        self.validate_options(options)

        results = [
            self.evaluate_option(option)
            for option in options
        ]

        results.sort(
            key=lambda item: item["score"],
            reverse=True
        )

        top_score = results[0]["score"]

        tied_options = [
            item for item in results
            if item["score"] == top_score
        ]

        if len(tied_options) > 1:
            recommendation = None
            explanation = (
                "The leading alternatives have equal scores. "
                "More information or additional criteria are needed."
            )
        else:
            recommendation = results[0]["name"]
            explanation = (
                f"{recommendation} ranks highest based on the "
                "weighted impact, feasibility, affordability "
                "and safety scores supplied."
            )

        return {
            "success": True,
            "system": "BASTION",
            "engine": "Adaptive Decision Evaluator",
            "version": self.VERSION,
            "ranking": results,
            "recommendation": recommendation,
            "explanation": explanation,
            "execution_authorized": False,
            "scoring_weights": self.WEIGHTS.copy(),
            "evaluation_note": (
                "Scores are based on supplied assessments, "
                "not independently verified facts."
            ),
            "evaluated_at": datetime.now().isoformat()
        }


if __name__ == "__main__":

    evaluator = DecisionEvaluator()

    print("=" * 45)
    print("BASTION DECISION EVALUATOR")
    print("=" * 45)

    alternatives = [
        {
            "name": "Improve existing security",
            "impact": 4,
            "feasibility": 5,
            "cost": 2,
            "risk": 1
        },
        {
            "name": "Replace the entire system",
            "impact": 5,
            "feasibility": 2,
            "cost": 5,
            "risk": 4
        },
        {
            "name": "Outsource security monitoring",
            "impact": 4,
            "feasibility": 4,
            "cost": 3,
            "risk": 2
        }
    ]

    result = evaluator.compare(alternatives)

    for position, option in enumerate(result["ranking"], 1):
        print(f"\nRANK {position}: {option['name']}")
        print("Score:", option["score"], "/ 5")
        print("Strengths:", ", ".join(option["strengths"]))
        print("Tradeoffs:", ", ".join(option["tradeoffs"]))

    print("\nRECOMMENDATION:", result["recommendation"])
    print("REASON:", result["explanation"])
    print("EXECUTION AUTHORIZED:", result["execution_authorized"])
