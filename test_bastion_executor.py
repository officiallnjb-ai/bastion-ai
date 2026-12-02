import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from bastion_executor import ControlledExecutor


class TestControlledExecutor(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.workspace = Path(self.temp_dir.name) / "workspace"
        self.audit_file = Path(self.temp_dir.name) / "audit.json"
        self.executor = ControlledExecutor(
            workspace=self.workspace,
            audit_file=self.audit_file
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def get_token(self, tool, filename, content):
        request = self.executor.request_approval(
            tool, filename, content
        )
        return self.executor.approve_request(
            request["request_id"],
            approver_id="test-operator"
        )

    def test_rejects_unknown_tool(self):
        with self.assertRaises(PermissionError):
            self.executor.execute("unknown_tool", "test.txt")

    def test_blocks_path_traversal(self):
        with self.assertRaises(PermissionError):
            self.executor.execute("read_file", "../outside.txt")

    def test_blocks_file_symlink(self):
        outside = self.workspace.parent / "outside.txt"
        outside.write_text("outside", encoding="utf-8")
        link = self.workspace / "linked.txt"

        try:
            link.symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("File symlinks are unavailable.")

        with self.assertRaises(PermissionError):
            self.executor.validate_path("linked.txt")

    def test_blocks_directory_symlink(self):
        outside = self.workspace.parent / "outside_dir"
        outside.mkdir()
        (outside / "secret.txt").write_text("secret", encoding="utf-8")
        link = self.workspace / "linked_dir"

        try:
            link.symlink_to(outside, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("Directory symlinks are unavailable.")

        with self.assertRaises(PermissionError):
            self.executor.validate_path("linked_dir/secret.txt")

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
            self.executor.approve_request("invalid-request", "test-operator")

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


    def test_approval_requires_valid_approver_id(self):
        request = self.executor.request_approval(
            "create_file", "identity.txt", "Identity test"
        )

        with self.assertRaises(ValueError):
            self.executor.approve_request(request["request_id"], "")

        self.assertIn(request["request_id"], self.executor.pending_requests)

    def test_approver_identity_is_recorded_in_audit(self):
        token = self.get_token(
            "create_file", "identity.txt", "Identity test"
        )

        self.executor.execute(
            "create_file", "identity.txt",
            content="Identity test", approval_token=token
        )

        audit = self.executor.get_audit_log()
        self.assertIn("test-operator", audit[1]["details"])
        self.assertIn("test-operator", audit[2]["details"])
        self.assertIn("test-operator", audit[3]["details"])

    def test_can_reject_request(self):
        request = self.executor.request_approval(
            "create_file", "test.txt", "Hello"
        )
        result = self.executor.reject_request(request["request_id"])
        self.assertTrue(result)

        with self.assertRaises(ValueError):
            self.executor.approve_request(request["request_id"], "test-operator")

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



    def test_audit_log_persists_after_restart(self):
        self.executor.record_audit(
            "read_file", "sample.txt", "executed", "Test record"
        )

        restarted = ControlledExecutor(
            workspace=self.workspace,
            audit_file=self.audit_file
        )

        self.assertEqual(len(restarted.get_audit_log()), 1)
        self.assertTrue(restarted.verify_audit_log())

    def test_audit_log_detects_modified_record(self):
        self.executor.record_audit(
            "read_file", "sample.txt", "executed", "Original details"
        )

        import json
        records = json.loads(self.audit_file.read_text(encoding="utf-8"))
        records[0]["details"] = "Modified details"
        self.audit_file.write_text(json.dumps(records), encoding="utf-8")

        with self.assertRaises(RuntimeError):
            ControlledExecutor(
                workspace=self.workspace,
                audit_file=self.audit_file
            )

    def test_audit_log_detects_deleted_record(self):
        self.executor.record_audit(
            "read_file", "first.txt", "executed", "First"
        )
        self.executor.record_audit(
            "read_file", "second.txt", "executed", "Second"
        )

        import json
        records = json.loads(self.audit_file.read_text(encoding="utf-8"))
        records.pop(0)
        self.audit_file.write_text(json.dumps(records), encoding="utf-8")

        with self.assertRaises(RuntimeError):
            ControlledExecutor(
                workspace=self.workspace,
                audit_file=self.audit_file
            )

    def test_audit_records_are_hash_linked(self):
        first = self.executor.record_audit(
            "read_file", "first.txt", "executed", "First"
        )
        second = self.executor.record_audit(
            "read_file", "second.txt", "executed", "Second"
        )

        self.assertEqual(second["previous_hash"], first["entry_hash"])
        self.assertTrue(self.executor.verify_audit_log())


    def test_expired_approval_request_is_removed(self):
        with patch("bastion_executor.time.time", return_value=1000):
            request = self.executor.request_approval(
                "create_file", "expired.txt", "content"
            )

        with patch(
            "bastion_executor.time.time",
            return_value=1000 + self.executor.APPROVAL_TTL
        ):
            with self.assertRaises(PermissionError):
                self.executor.approve_request(
                    request["request_id"], "test-operator"
                )

        self.assertNotIn(
            request["request_id"], self.executor.pending_requests
        )

    def test_expired_approval_token_cannot_execute(self):
        with patch("bastion_executor.time.time", return_value=1000):
            token = self.get_token(
                "create_file", "expired-token.txt", "content"
            )

        with patch(
            "bastion_executor.time.time",
            return_value=1000 + self.executor.APPROVAL_TTL
        ):
            with self.assertRaises(PermissionError):
                self.executor.execute(
                    "create_file",
                    "expired-token.txt",
                    "content",
                    token
                )

        self.assertNotIn(token, self.executor.approval_tokens)
        self.assertFalse(
            (self.workspace / "expired-token.txt").exists()
        )

    def test_audit_failure_does_not_leave_pending_request(self):
        with patch.object(
            self.executor,
            "_persist_audit_log",
            side_effect=OSError("Audit storage unavailable.")
        ):
            with self.assertRaises(OSError):
                self.executor.request_approval(
                    "create_file", "audit-fail.txt", "content"
                )

        self.assertEqual(self.executor.pending_requests, {})

    def test_audit_failure_does_not_issue_approval_token(self):
        request = self.executor.request_approval(
            "create_file", "approval-audit-fail.txt", "content"
        )

        with patch.object(
            self.executor,
            "_persist_audit_log",
            side_effect=OSError("Audit storage unavailable.")
        ):
            with self.assertRaises(OSError):
                self.executor.approve_request(
                    request["request_id"], "test-operator"
                )

        self.assertEqual(self.executor.approval_tokens, {})
        self.assertIn(
            request["request_id"], self.executor.pending_requests
        )

    def test_audit_failure_preserves_pending_rejection(self):
        request = self.executor.request_approval(
            "create_file", "rejection-audit-fail.txt", "content"
        )

        with patch.object(
            self.executor,
            "_persist_audit_log",
            side_effect=OSError("Audit storage unavailable.")
        ):
            with self.assertRaises(OSError):
                self.executor.reject_request(request["request_id"])

        self.assertIn(
            request["request_id"], self.executor.pending_requests
        )

    def test_recovery_advice_for_existing_file(self):
        advice = self.executor.get_recovery_advice(
            FileExistsError("File already exists.")
        )
        self.assertEqual(advice["failure_type"], "file_exists")
        self.assertFalse(advice["retry_allowed"])
        self.assertTrue(advice["requires_human_review"])

    def test_recovery_advice_for_permission_error(self):
        advice = self.executor.get_recovery_advice(
            PermissionError("Access denied.")
        )
        self.assertEqual(advice["failure_type"], "permission_denied")
        self.assertFalse(advice["retry_allowed"])

    def test_recovery_advice_for_verification_mismatch(self):
        advice = self.executor.get_recovery_advice(
            RuntimeError("Verification mismatch detected.")
        )
        self.assertEqual(
            advice["failure_type"], "verification_mismatch"
        )
        self.assertFalse(advice["retry_allowed"])

    def test_recovery_advice_for_storage_error(self):
        import errno
        error = OSError(errno.ENOSPC, "No space left on device")
        advice = self.executor.get_recovery_advice(error)
        self.assertEqual(advice["failure_type"], "storage_error")
        self.assertFalse(advice["retry_allowed"])

    def test_recovery_advice_does_not_create_approval_tokens(self):
        before = self.executor.approval_tokens.copy()
        self.executor.get_recovery_advice(
            RuntimeError("Unknown failure.")
        )
        self.assertEqual(self.executor.approval_tokens, before)

    def test_recovery_advice_for_unknown_failure(self):
        advice = self.executor.get_recovery_advice(
            RuntimeError("Unexpected condition.")
        )
        self.assertEqual(advice["failure_type"], "unknown_failure")
        self.assertTrue(advice["requires_human_review"])

if __name__ == "__main__":
    unittest.main()
