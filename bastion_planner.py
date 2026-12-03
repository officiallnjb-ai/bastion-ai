
"""
BASTION AI
Contextual Intelligence and Decision Planning
Phase 2.2
"""

import re
from datetime import datetime


class DecisionPlanner:

    def __init__(self):
        self.version = "0.2.0"

        self.risk_keywords = {
            "high": [
                "delete", "destroy", "transfer money",
                "disable security", "expose password",
                "erase", "format", "unauthorized"
            ],
            "medium": [
                "install", "modify", "change settings",
                "share", "upload", "download",
                "access account", "restart"
            ]
        }

        self.categories = {
            "cybersecurity": [
                "cybersecurity", "computer security",
                "network security", "information security",
                "system security", "security files",
                "security protections", "security controls",
                "malware", "virus", "firewall",
                "system protection", "cyber attack",
                "data breach"
            ],
            "account_recovery": [
                "recover account", "compromised account",
                "hacked account", "account recovery",
                "stolen account", "account hacked"
            ],
            "computer_troubleshooting": [
                "computer", "pc", "laptop", "desktop",
                "slow computer", "slow pc", "slow laptop",
                "computer problem", "computer issue",
                "computer troubleshooting"
            ],
            "mathematics": [
                "calculate", "calculation", "equation",
                "mathematics", "maths", "solve",
                "gross profit", "total revenue",
                "percentage", "multiply", "divided by"
            ],
            "business": [
                "business", "company", "sales",
                "customers", "profit", "marketing",
                "revenue"
            ]
        }

        self.strategies = {
            "cybersecurity": [
                "Identify systems and digital assets",
                "Assess vulnerabilities and possible threats",
                "Prioritize security weaknesses",
                "Recommend appropriate security controls",
                "Verify protection and monitor results"
            ],

            "account_recovery": [
                "Identify the affected account and its provider",
                "Secure the associated email and recovery channels",
                "Use the provider's official recovery process",
                "Reset credentials and revoke unknown sessions",
                "Enable additional authentication and verify access"
            ],

            "computer_troubleshooting": [
                "Identify the affected device and document its symptoms",
                "Check resource usage, storage and recent system changes",
                "Investigate software, startup processes and hardware causes",
                "Compare safe corrective actions and their likely costs",
                "Apply an approved solution and verify system performance"
            ],

            "mathematics": [
                "Identify the mathematical quantities and known values",
                "Select the appropriate mathematical operations",
                "Calculate the result carefully",
                "Verify the calculation and units",
                "Explain the result in the context of the question"
            ],

            "business": [
                "Define the business objective",
                "Gather relevant business information",
                "Identify challenges and opportunities",
                "Compare possible business strategies",
                "Measure results against the objective"
            ],

            "general": [
                "Understand the objective",
                "Gather relevant information",
                "Evaluate possible approaches",
                "Select a suitable course of action",
                "Verify the outcome"
            ]
        }

    def validate_goal(self, goal):
        return isinstance(goal, str) and bool(goal.strip())

    def identify_goal(self, goal):
        return re.sub(r"\s+", " ", goal.strip())

    def classify_goal(self, goal):
        text = goal.lower()

        # Specific security and recovery intents take priority.
        # General computer references must not imply cybersecurity.
        for category in [
            "account_recovery",
            "cybersecurity",
            "mathematics",
            "computer_troubleshooting",
            "business"
        ]:
            keywords = self.categories[category]

            if any(word in text for word in keywords):
                return category

        return "general"

    def assess_risk(self, goal):
        text = goal.lower()

        high = [
            word for word in self.risk_keywords["high"]
            if word in text
        ]

        medium = [
            word for word in self.risk_keywords["medium"]
            if word in text
        ]

        if high:
            level = "HIGH"
        elif medium:
            level = "MEDIUM"
        else:
            level = "LOW"

        return {
            "level": level,
            "approval_required": level != "LOW",
            "detected_risks": high + medium
        }

    def create_plan(self, goal):

        if not self.validate_goal(goal):
            return {
                "success": False,
                "error": "A valid goal is required."
            }

        objective = self.identify_goal(goal)
        category = self.classify_goal(objective)
        risk = self.assess_risk(objective)

        descriptions = self.strategies[category]

        steps = [
            {
                "step": index + 1,
                "action": description
            }
            for index, description in enumerate(descriptions)
        ]

        if risk["level"] == "HIGH":
            recommendation = (
                "High-risk objective detected. "
                "Pause execution and conduct security "
                "and authorization checks."
            )

        elif risk["level"] == "MEDIUM":
            recommendation = (
                "Review the potential consequences and "
                "obtain appropriate approval before execution."
            )

        else:
            recommendation = (
                "Proceed with controlled planning and "
                "verify each outcome."
            )

        return {
            "success": True,
            "system": "BASTION",
            "engine": "Contextual Decision Planner",
            "version": self.version,
            "objective": objective,
            "category": category,
            "risk_assessment": risk,
            "recommendation": recommendation,
            "execution_authorized": False,
            "steps": steps,
            "created_at": datetime.now().isoformat()
        }


if __name__ == "__main__":

    planner = DecisionPlanner()

    print("=" * 45)
    print("BASTION CONTEXTUAL INTELLIGENCE")
    print("=" * 45)

    goal = input("Enter your objective: ")
    result = planner.create_plan(goal)

    if result["success"]:

        print("\nOBJECTIVE:", result["objective"])
        print("CATEGORY:", result["category"])
        print("RISK:", result["risk_assessment"]["level"])
        print("RECOMMENDATION:", result["recommendation"])

        print("\nBASTION'S DECISION PLAN:")

        for step in result["steps"]:
            print(f'{step["step"]}. {step["action"]}')

        print("\nEXECUTION AUTHORIZED:",
              result["execution_authorized"])

    else:
        print("ERROR:", result["error"])

"""
BASTION AI
Decision Planning and Risk Analysis Engine
Phase 2 - Intelligence Core
"""

import re
from datetime import datetime


