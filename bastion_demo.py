"""
BASTION AI - Competition Demonstration
Offline demo using simulated AI providers and temporary files.
"""

import json
import tempfile
from pathlib import Path

from bastion_ai_provider import AIProviderError
from bastion_executor import ControlledExecutor
from bastion_intelligence import DecisionIntelligence
from bastion_learning import AdaptiveMemory
from bastion_orchestrator import BastionOrchestrator
from bastion_planner import DecisionPlanner


class DemoAIProvider:
    def __init__(self, fail=False):
        self.fail = fail

    def generate_reasoning(self, **kwargs):
        if self.fail:
            raise AIProviderError("Demonstration provider unavailable.")

        return {
            "summary": "The security proposal has been reviewed.",
            "reasoning": (
                "Strengthening existing protections avoids unnecessary "
                "system-wide replacement."
            ),
            "considerations": [
                "Review each proposed change.",
                "Confirm the target environment."
            ],
            "limitations": [
                "Simulated reasoning does not inspect a live environment."
            ]
        }


def build_system(root, plan_ai, decision_ai):
    memory = AdaptiveMemory(str(root / "experiences.json"))
    executor = ControlledExecutor(
        workspace=str(root / "workspace"),
        audit_file=str(root / "audit.json")
    )
    intelligence = DecisionIntelligence(
        memory=memory,
        ai_provider=decision_ai
    )
    system = BastionOrchestrator(
        intelligence=intelligence,
        planner=DecisionPlanner(),
        executor=executor,
        ai_provider=plan_ai
    )
    return system, memory, executor


def main():
    print("=" * 60)
    print("BASTION AI | CONTROLLED SECURITY DECISION DEMO")
    print("=" * 60)
    print("Mode: OFFLINE")
    print("AI: Simulated provider responses")
    print("Execution: Temporary isolated workspace")
    print("Safety: Human approval required")

    with tempfile.TemporaryDirectory(prefix="bastion_demo_") as directory:
        root = Path(directory)

        system, memory, executor = build_system(
            root, DemoAIProvider(), DemoAIProvider()
        )

        memory.record_experience(
            category="cybersecurity",
            objective="Improve computer security",
            decision="Strengthen existing security controls",
            outcome="successful",
            feedback="A staged improvement approach was effective."
        )

        options = [
            {
                "name": "Strengthen existing security controls",
                "impact": 5,
                "feasibility": 5,
                "cost": 2,
                "risk": 1
            },
            {
                "name": "Replace the entire system",
                "impact": 4,
                "feasibility": 2,
                "cost": 5,
                "risk": 4
            }
        ]

        objective = "Improve computer security"

        print("\n[1] SECURITY ASSESSMENT")
        assessment = system.assess(objective, options)

        if not assessment["success"]:
            print("Assessment failed:", assessment["error"])
            return 1

        print("Objective:", assessment["plan"]["objective"])
        print("Category:", assessment["plan"]["category"])
        print("Risk assessment:", assessment["plan"]["risk_assessment"])
        print("Execution authorized:", assessment["execution_authorized"])

        print("\n[2] DETERMINISTIC SECURITY PLAN")
        for number, step in enumerate(assessment["plan"]["steps"], 1):
            print(f"{number}. {step}")

        print("\n[3] INTELLIGENCE AND AI REASONING")
        print(
            "Historical memory used:",
            assessment["decision"]["historical_context"]["memory_used"]
        )
        print("Plan AI:", assessment.get("plan_ai_reasoning_status"))
        print(
            "Decision AI:",
            assessment["decision"].get("ai_reasoning_status")
        )
        print(
            "Recommendation:",
            assessment["decision"].get("recommendation", "See full assessment")
        )

        print("\nAI PLAN REASONING:")
        print(json.dumps(assessment.get("plan_ai_reasoning"), indent=2))

        print("\nAI DECISION REASONING:")
        print(json.dumps(
            assessment["decision"].get("ai_reasoning"), indent=2
        ))

        print("\n[4] CONTROLLED ACTION REQUEST")
        filename = "security_review.txt"
        content = (
            "BASTION AI demonstration\n"
            "Objective: Improve computer security\n"
            "Action: Strengthen existing security controls\n"
            "Execution: Approved by human operator\n"
        )

        request = system.request_action(
            "create_file", filename, content
        )

        target = root / "workspace" / filename

        print("Request:", request["status"])
        print("File exists before approval:", target.exists())

        print("\n[5] HUMAN APPROVAL")
        print("Review the requested operation.")
        try:
            decision = input(
                "Type APPROVE to authorize execution; anything else rejects: "
            ).strip()
        except EOFError:
            decision = ""

        if decision.upper() == "APPROVE":
            print("\n[6] APPROVED EXECUTION")
            result = system.approve_action(
                request["request_id"],
                approver_id="competition-demo-operator"
            )
            print(json.dumps(result, indent=2))
        else:
            print("\n[6] ACTION REJECTED")
            system.reject_action(request["request_id"])
            print("No file was created.")

        print("\n[7] VERIFICATION AND AUDIT")
        print("File exists:", target.exists())

        if target.exists():
            print(
                "Content verified:",
                target.read_text(encoding="utf-8") == content
            )

        for entry in executor.get_audit_log():
            print(
                entry.get("status"),
                "|",
                entry.get("tool"),
                "|",
                entry.get("filename")
            )

        print("Audit chain valid:", executor.verify_audit_log())

        print("\n[8] AI FAILURE RESILIENCE")
        failure_root = root / "failure_demo"
        failure_root.mkdir()

        failing_system, _, _ = build_system(
            failure_root,
            DemoAIProvider(fail=True),
            DemoAIProvider(fail=True)
        )

        fallback = failing_system.assess(objective, options)

        print("Deterministic assessment succeeded:", fallback["success"])
        print("Plan AI status:", fallback.get("plan_ai_reasoning_status"))
        print(
            "Decision AI status:",
            fallback["decision"].get("ai_reasoning_status")
        )
        print("Execution authorized:", fallback["execution_authorized"])

        print("\n" + "=" * 60)
        print("BASTION DEMONSTRATION COMPLETED")
        print("Temporary demo files will be cleaned up.")
        print("=" * 60)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
