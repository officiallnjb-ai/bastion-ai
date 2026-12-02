import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from bastion_executor import ControlledExecutor


class TestControlledExecutor(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.workspace = Path(self.temp_dir.name)
        self.executor = ControlledExecutor(
            workspace=self.workspace
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def get_token(self, tool, filename, content):
        request = self.executor.request_approval(
            tool, filename, content
        )
        return self.executor.approve_request(
            request["request_id"]
        )

    def test_rejects_unknown_tool(self):
        with self.assertRaises(PermissionError):
            self.executor.execute("unknown_tool", "test.txt")

    def test_blocks_path_traversal(self):
        with self.assertRaises(PermissionError):
            self.executor.execute("read_file", "../outside.txt")

    def test_requires_approval(self):
        result = self.executor.execute(
            "create_file", "test.txt", content="Hello"
        )
        self.assertFalse(result["success"])
        self.assertEqual(result["status"], "approval_required")

    def test_creates_file_with_approved_token(self):
        token = self.get_token("create_file", "test.txt", "Hello")
        result = self.executor.execute(
            "create_file", "test.txt",
            content="Hello", approval_token=token
        )
        self.assertTrue(result["success"])
        self.assertTrue((self.workspace / "test.txt").exists())

    def test_successful_write_returns_verified_status(self):
        token = self.get_token("create_file", "verified.txt", "BASTION verified")

        result = self.executor.execute(
            "create_file",
            "verified.txt",
            content="BASTION verified",
            approval_token=token
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["status"], "verified")

        actual = (self.workspace / "verified.txt").read_text(
            encoding="utf-8"
        )
        self.assertEqual(actual, "BASTION verified")

    def test_verification_mismatch_records_failure(self):
        token = self.get_token(
            "create_file", "mismatch.txt", "Expected content"
        )

        with patch.object(Path, "read_text", return_value="Corrupted content"):
            result = self.executor.execute(
                "create_file",
                "mismatch.txt",
                content="Expected content",
                approval_token=token
            )

        self.assertFalse(result["success"])
        self.assertEqual(result["status"], "failed")

        audit = self.executor.get_audit_log()
        self.assertEqual(audit[-1]["status"], "failed")

    def test_token_cannot_be_reused(self):
        token = self.get_token("create_file", "test.txt", "Hello")
        first = self.executor.execute(
            "create_file", "test.txt",
            content="Hello", approval_token=token
        )
        self.assertTrue(first["success"])

        with self.assertRaises(PermissionError):
            self.executor.execute(
                "create_file", "another.txt",
                content="Hello", approval_token=token
            )

    def test_token_cannot_authorize_different_content(self):
        token = self.get_token("create_file", "test.txt", "Approved")
        with self.assertRaises(PermissionError):
            self.executor.execute(
                "create_file", "test.txt",
                content="Different", approval_token=token
            )

    def test_token_cannot_authorize_different_tool(self):
        token = self.get_token("create_file", "test.txt", "Hello")
        with self.assertRaises(PermissionError):
            self.executor.execute(
                "write_file", "test.txt",
                content="Hello", approval_token=token
            )

    def test_rejects_unknown_approval_request(self):
        with self.assertRaises(ValueError):
            self.executor.approve_request("invalid-request")

    def test_pending_request_id_is_not_approval_token(self):
        request = self.executor.request_approval(
            "create_file", "test.txt", "Hello"
        )
        with self.assertRaises(PermissionError):
            self.executor.execute(
                "create_file", "test.txt",
                content="Hello",
                approval_token=request["request_id"]
            )

    def test_can_reject_request(self):
        request = self.executor.request_approval(
            "create_file", "test.txt", "Hello"
        )
        result = self.executor.reject_request(request["request_id"])
        self.assertTrue(result)

        with self.assertRaises(ValueError):
            self.executor.approve_request(request["request_id"])

    def test_rejects_approval_for_read_operation(self):
        with self.assertRaises(PermissionError):
            self.executor.request_approval(
                "read_file", "test.txt", None
            )

    def test_reads_existing_file_and_lists_files(self):
        file_path = self.workspace / "existing.txt"
        file_path.write_text("BASTION test", encoding="utf-8")

        result = self.executor.execute("read_file", "existing.txt")
        self.assertTrue(result["success"])
        self.assertEqual(result["content"], "BASTION test")

        listing = self.executor.execute("list_files", ".")
        self.assertTrue(listing["success"])
        self.assertIn("existing.txt", listing["files"])

    def test_records_approval_and_execution(self):
        token = self.get_token("create_file", "audit.txt", "Audit test")
        self.executor.execute(
            "create_file", "audit.txt",
            content="Audit test", approval_token=token
        )

        audit = self.executor.get_audit_log()
        self.assertEqual(len(audit), 4)
        self.assertEqual(audit[0]["status"], "pending_approval")
        self.assertEqual(audit[1]["status"], "approved")
        self.assertEqual(audit[2]["status"], "executed")
        self.assertEqual(audit[3]["status"], "verified")


if __name__ == "__main__":
    unittest.main()
