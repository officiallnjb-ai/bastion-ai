import tempfile
import unittest
from pathlib import Path

from bastion_web import create_app


from bastion_ai_provider import AIProviderError


class TestBastionWeb(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.app = create_app({
            "TESTING": True,
            "BASTION_DATA_DIR": self.temp.name
        })
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp.cleanup()

    def options(self):
        return [
            {
                "name": "Strengthen existing security controls",
                "impact": 5, "feasibility": 5, "cost": 2, "risk": 1
            },
            {
                "name": "Replace the entire system",
                "impact": 4, "feasibility": 2, "cost": 5, "risk": 4
            }
        ]

    def test_health_endpoint(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json["success"])
        self.assertEqual(
            response.json["execution_policy"],
            "human_approval_required"
        )

    def test_assessment_uses_real_engine_without_authorizing_execution(self):
        response = self.client.post("/api/assess", json={
            "objective": "Improve computer security",
            "options": self.options()
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json["success"])
        self.assertFalse(response.json["execution_authorized"])
        self.assertIn("decision", response.json)

    def test_write_requires_approval_and_is_verified(self):
        response = self.client.post("/api/actions", json={
            "filename": "demo.txt",
            "content": "BASTION controlled execution test"
        })
        self.assertEqual(response.status_code, 200)
        request_id = response.json["request_id"]

        workspace = Path(self.temp.name) / "workspace"
        target = workspace / "demo.txt"
        self.assertFalse(target.exists())

        approved = self.client.post(
            f"/api/actions/{request_id}/approve",
            json={"approver_id": "demo-reviewer"}
        )
        self.assertEqual(approved.status_code, 200)
        self.assertTrue(approved.json["result"]["success"])
        self.assertEqual(target.read_text(), "BASTION controlled execution test")

    def test_rejection_prevents_file_creation(self):
        response = self.client.post("/api/actions", json={
            "filename": "rejected.txt",
            "content": "This must not be written"
        })
        request_id = response.json["request_id"]

        rejected = self.client.post(
            f"/api/actions/{request_id}/reject"
        )
        self.assertEqual(rejected.status_code, 200)
        self.assertFalse(
            (Path(self.temp.name) / "workspace" / "rejected.txt").exists()
        )

    def test_unsafe_filename_is_rejected(self):
        response = self.client.post("/api/actions", json={
            "filename": "../outside.txt",
            "content": "Unsafe"
        })
        self.assertEqual(response.status_code, 400)

    def test_audit_chain_is_valid(self):
        response = self.client.get("/api/audit")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json["chain_valid"])


    def test_public_demo_blocks_privileged_endpoints_and_audit(self):
        public_app = create_app({
            "TESTING": True,
            "BASTION_DATA_DIR": str(Path(self.temp.name) / "public-demo"),
            "BASTION_PUBLIC_DEMO": True
        })
        client = public_app.test_client()

        health = client.get("/api/health")
        self.assertEqual(health.status_code, 200)
        self.assertTrue(health.json["public_demo"])
        self.assertEqual(
            health.json["execution_policy"],
            "disabled_public_demo"
        )

        action = client.post("/api/actions", json={
            "filename": "public.txt",
            "content": "Must not be created"
        })
        approval = client.post(
            "/api/actions/fake-request/approve",
            json={"approver_id": "invented-reviewer"}
        )
        rejection = client.post("/api/actions/fake-request/reject")
        audit = client.get("/api/audit")

        self.assertEqual(action.status_code, 403)
        self.assertEqual(approval.status_code, 403)
        self.assertEqual(rejection.status_code, 403)
        self.assertEqual(audit.status_code, 403)


if __name__ == "__main__":
    unittest.main()


class TestNaturalLanguageAssessment(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.app = create_app({
            "TESTING": True,
            "BASTION_DATA_DIR": self.temp.name
        })
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp.cleanup()

    def test_problem_description_generates_alternatives_without_manual_scores(self):
        response = self.client.post("/api/assess", json={
            "objective": "My computer is not going past the booting phase"
        })

        self.assertEqual(response.status_code, 200)
        data = response.json
        self.assertTrue(data["success"])
        self.assertFalse(data["execution_authorized"])

        analysis = data["problem_analysis"]
        self.assertEqual(analysis["analysis_mode"], "simulated")
        self.assertGreaterEqual(len(analysis["alternatives"]), 2)
        self.assertIn("follow_up_questions", analysis)

        decision = data["decision"]
        self.assertFalse(decision["execution_authorized"])

    def test_natural_language_assessment_rejects_empty_problem(self):
        response = self.client.post("/api/assess", json={"objective": "  "})
        self.assertEqual(response.status_code, 400)

    def test_natural_language_assessment_rejects_oversized_problem(self):
        response = self.client.post("/api/assess", json={
            "objective": "x" * 1501
        })
        self.assertEqual(response.status_code, 400)

    def test_offline_mode_reports_natural_language_unavailable(self):
        response = self.client.post("/api/assess", json={
            "objective": "My computer is not going past the booting phase"
        })
        self.assertEqual(response.status_code, 200)
        data = response.json
        self.assertIsNone(data["natural_language_response"])
        self.assertEqual(data["natural_language_status"]["state"], "unavailable")
        self.assertEqual(data["natural_language_status"]["mode"], "offline")
        self.assertFalse(data["execution_authorized"])

    def test_live_natural_language_response_is_returned_without_authorizing_execution(self):
        expected = {
            "answer": "Start with basic power and memory checks.",
            "intent": "troubleshooting",
            "steps": ["Check power connections.", "Inspect the memory modules."],
            "alternatives": [{
                "name": "Hardware inspection",
                "description": "Check internal components systematically."
            }],
            "clarifying_questions": ["Do you hear any beep codes?"],
            "limitations": ["A physical inspection may be necessary."],
        }
        system = self.app.config["BASTION_SYSTEM"]
        system.ai_provider.understand_and_solve = lambda **kwargs: expected

        response = self.client.post("/api/assess", json={
            "objective": "My computer is not going past the booting phase"
        })
        self.assertEqual(response.status_code, 200)
        data = response.json
        self.assertEqual(data["natural_language_response"], expected)
        self.assertEqual(data["natural_language_status"]["state"], "available")
        self.assertEqual(data["natural_language_status"]["mode"], "live")
        self.assertFalse(data["execution_authorized"])
        self.assertFalse(data["decision"]["execution_authorized"])

    def test_natural_language_provider_failure_does_not_break_assessment(self):
        system = self.app.config["BASTION_SYSTEM"]

        def fail(**kwargs):
            raise AIProviderError("Simulated provider outage")

        system.ai_provider.understand_and_solve = fail
        response = self.client.post("/api/assess", json={
            "objective": "My computer is not going past the booting phase"
        })
        self.assertEqual(response.status_code, 200)
        data = response.json
        self.assertTrue(data["success"])
        self.assertIsNone(data["natural_language_response"])
        self.assertEqual(data["natural_language_status"]["state"], "error")
        self.assertIn("Simulated provider outage", data["natural_language_status"]["message"])
        self.assertFalse(data["execution_authorized"])
