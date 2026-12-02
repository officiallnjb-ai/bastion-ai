import tempfile
import unittest
from pathlib import Path

from bastion_orchestrator import BastionOrchestrator
from bastion_executor import ControlledExecutor


class TestBastionOrchestrator(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.workspace = Path(self.temp_dir.name) / "workspace"

        self.executor = ControlledExecutor(
            workspace=str(self.workspace)
        )

        self.system = BastionOrchestrator(
            executor=self.executor
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def options(self):
        return [
            {
                "name": "Improve existing security",
                "impact": 4,
                "feasibility": 5,
                "cost": 2,
                "risk": 1
            },
            {
                "name": "Replace entire system",
                "impact": 5,
                "feasibility": 2,
                "cost": 5,
                "risk": 4
            }
        ]

    def test_assessment_combines_planning_and_decision(self):
        result = self.system.assess(
            "Improve computer security",
            self.options()
        )

        self.assertTrue(result["success"])
        self.assertIn("plan", result)
        self.assertIn("decision", result)
        self.assertEqual(
            result["plan"]["category"],
            "cybersecurity"
        )

    def test_assessment_never_authorizes_execution(self):
        result = self.system.assess(
            "Improve computer security",
            self.options()
        )

        self.assertFalse(result["execution_authorized"])
        self.assertFalse(
            result["decision"]["execution_authorized"]
        )

    def test_action_request_waits_for_approval(self):
        result = self.system.request_action(
            "create_file",
            "report.txt",
            "Security assessment"
        )

        self.assertEqual(result["status"], "pending_approval")
        self.assertFalse(
            (self.workspace / "report.txt").exists()
        )

    def test_approved_action_executes_and_verifies(self):
        request = self.system.request_action(
            "create_file",
            "report.txt",
            "Security assessment"
        )

        result = self.system.approve_action(request["request_id"], approver_id="test-operator")

        self.assertTrue(result["success"])
        self.assertEqual(result["status"], "verified")
        self.assertEqual(
            (self.workspace / "report.txt").read_text(
                encoding="utf-8"
            ),
            "Security assessment"
        )


    def test_approval_requires_approver_id(self):
        request = self.system.request_action(
            "create_file", "missing-id.txt", "Must not execute"
        )

        with self.assertRaises(TypeError):
            self.system.approve_action(request["request_id"])

        self.assertFalse(
            (self.workspace / "missing-id.txt").exists()
        )

    def test_rejected_action_cannot_be_approved(self):
        request = self.system.request_action(
            "create_file",
            "blocked.txt",
            "Rejected content"
        )

        self.assertTrue(
            self.system.reject_action(request["request_id"])
        )

        with self.assertRaises(ValueError):
            self.system.approve_action(request["request_id"], approver_id="test-operator")

        self.assertFalse(
            (self.workspace / "blocked.txt").exists()
        )

    def test_unknown_action_cannot_be_approved(self):
        with self.assertRaises(ValueError):
            self.system.approve_action("unknown-request", approver_id="test-operator")

    def test_read_operation_cannot_use_write_approval(self):
        with self.assertRaises(PermissionError):
            self.system.request_action(
                "read_file",
                "report.txt",
                ""
            )

    def test_action_cannot_be_approved_twice(self):
        request = self.system.request_action(
            "create_file",
            "once.txt",
            "One-time operation"
        )

        self.system.approve_action(request["request_id"], approver_id="test-operator")

        with self.assertRaises(ValueError):
            self.system.approve_action(request["request_id"], approver_id="test-operator")


if __name__ == "__main__":
    unittest.main()
