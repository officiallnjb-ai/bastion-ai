from pathlib import Path
import tempfile
import unittest

from bastion_ai_provider import AIProviderError
from bastion_executor import ControlledExecutor
from bastion_intelligence import DecisionIntelligence
from bastion_learning import AdaptiveMemory
from bastion_orchestrator import BastionOrchestrator
from bastion_planner import DecisionPlanner


class StubAIProvider:
    def __init__(self, fail=False):
        self.fail = fail
        self.calls = 0

    def generate_reasoning(self, **kwargs):
        self.calls += 1
        if self.fail:
            raise AIProviderError("Simulated provider outage.")

        return {
            "summary": "The proposed security approach was reviewed.",
            "reasoning": "The deterministic assessment remains the source of truth.",
            "considerations": ["Review the proposed changes before execution."],
            "limitations": ["This reasoning does not inspect the live environment."]
        }


class TestBastionEndToEndIntegration(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        root = Path(self.temp_dir.name)

        self.workspace = root / "workspace"
        self.memory = AdaptiveMemory(str(root / "memory.json"))
        self.executor = ControlledExecutor(
            workspace=str(self.workspace),
            audit_file=str(root / "audit.json")
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def options(self):
        return [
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

    def make_system(self, plan_provider=None, decision_provider=None):
        intelligence = DecisionIntelligence(
            memory=self.memory,
            ai_provider=decision_provider
        )

        return BastionOrchestrator(
            intelligence=intelligence,
            planner=DecisionPlanner(),
            executor=self.executor,
            ai_provider=plan_provider
        )

    def test_full_assessment_approval_execution_and_audit_workflow(self):
        self.memory.record_experience(
            category="cybersecurity",
            objective="Improve computer security",
            decision="Enable endpoint protection",
            outcome="unsuccessful",
            feedback="Previous endpoint controls did not fully address the risk."
        )

        plan_ai = StubAIProvider()
        decision_ai = StubAIProvider()
        system = self.make_system(plan_ai, decision_ai)

        assessment = system.assess(
            "Improve computer security",
            self.options()
        )

        self.assertTrue(assessment["success"])
        self.assertEqual(assessment["plan"]["category"], "cybersecurity")
        self.assertFalse(assessment["execution_authorized"])
        self.assertFalse(assessment["plan"]["execution_authorized"])
        self.assertFalse(assessment["decision"]["execution_authorized"])
        self.assertEqual(assessment["plan_ai_reasoning_status"], "success")
        self.assertEqual(assessment["decision"]["ai_reasoning_status"], "success")
        self.assertTrue(
            assessment["decision"]["historical_context"]["memory_used"]
        )
        self.assertEqual(plan_ai.calls, 1)
        self.assertEqual(decision_ai.calls, 1)

        target = self.workspace / "security-review.txt"

        request = system.request_action(
            "create_file",
            "security-review.txt",
            "Security review approved by the designated operator."
        )

        self.assertEqual(request["status"], "pending_approval")
        self.assertFalse(target.exists())

        execution = system.approve_action(
            request["request_id"],
            approver_id="competition-demo-operator"
        )

        self.assertTrue(execution["success"])
        self.assertEqual(execution["status"], "verified")
        self.assertEqual(
            target.read_text(encoding="utf-8"),
            "Security review approved by the designated operator."
        )

        audit = self.executor.get_audit_log()
        statuses = [entry["status"] for entry in audit]

        self.assertIn("pending_approval", statuses)
        self.assertIn("approved", statuses)
        self.assertIn("executed", statuses)
        self.assertIn("verified", statuses)
        self.assertTrue(self.executor.verify_audit_log())

        approved = next(
            entry for entry in audit
            if entry["status"] == "approved"
        )
        self.assertIn("competition-demo-operator", approved["details"])

        with self.assertRaises(ValueError):
            system.approve_action(
                request["request_id"],
                approver_id="competition-demo-operator"
            )

    def test_ai_provider_failure_preserves_deterministic_assessment(self):
        failing_plan_ai = StubAIProvider(fail=True)
        failing_decision_ai = StubAIProvider(fail=True)
        system = self.make_system(
            failing_plan_ai,
            failing_decision_ai
        )

        result = system.assess(
            "Improve computer security",
            self.options()
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["plan"]["category"], "cybersecurity")
        self.assertEqual(result["plan_ai_reasoning_status"], "error")
        self.assertEqual(result["decision"]["ai_reasoning_status"], "error")
        self.assertIn(
            "Simulated provider outage",
            result["plan_ai_reasoning_error"]
        )
        self.assertIn(
            "Simulated provider outage",
            result["decision"]["ai_reasoning_error"]
        )
        self.assertFalse(result["execution_authorized"])
        self.assertFalse(result["plan"]["execution_authorized"])
        self.assertFalse(result["decision"]["execution_authorized"])

    def test_rejected_action_never_creates_file_and_is_audited(self):
        system = self.make_system()
        target = self.workspace / "rejected.txt"

        request = system.request_action(
            "create_file",
            "rejected.txt",
            "This content must not be written."
        )

        self.assertTrue(system.reject_action(request["request_id"]))
        self.assertFalse(target.exists())

        with self.assertRaises(ValueError):
            system.approve_action(
                request["request_id"],
                approver_id="competition-demo-operator"
            )

        statuses = [
            entry["status"]
            for entry in self.executor.get_audit_log()
        ]

        self.assertIn("pending_approval", statuses)
        self.assertIn("rejected", statuses)
        self.assertTrue(self.executor.verify_audit_log())


if __name__ == "__main__":
    unittest.main()
