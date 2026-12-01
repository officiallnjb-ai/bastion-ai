
import tempfile
import unittest
from pathlib import Path

from bastion_executor import ControlledExecutor


class TestControlledExecutor(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.executor = ControlledExecutor(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_rejects_unknown_tool(self):
        with self.assertRaises(PermissionError):
            self.executor.execute("run_shell", "test.txt")

    def test_rejects_empty_tool(self):
        with self.assertRaises(ValueError):
            self.executor.execute("", "test.txt")

    def test_blocks_path_traversal(self):
        with self.assertRaises(PermissionError):
            self.executor.execute("read_file", "../secret.txt")

    def test_blocks_absolute_paths(self):
        with self.assertRaises(PermissionError):
            self.executor.execute("read_file", "/tmp/secret.txt")

    def test_requires_approval_for_file_creation(self):
        result = self.executor.execute(
            "create_file",
            "report.txt",
            content="BASTION test"
        )

        self.assertEqual(result["status"], "approval_required")
        self.assertFalse(
            Path(self.temp_dir.name, "report.txt").exists()
        )

    def test_creates_file_after_approval(self):
        result = self.executor.execute(
            "create_file",
            "report.txt",
            content="BASTION test",
            approved=True
        )

        self.assertTrue(result["success"])
        self.assertEqual(
            Path(self.temp_dir.name, "report.txt").read_text(),
            "BASTION test"
        )

    def test_reads_existing_file(self):
        Path(self.temp_dir.name, "sample.txt").write_text("Hello")

        result = self.executor.execute(
            "read_file", "sample.txt"
        )

        self.assertEqual(result["content"], "Hello")

    def test_lists_workspace_files(self):
        Path(self.temp_dir.name, "sample.txt").touch()

        result = self.executor.execute(
            "list_files", "."
        )

        self.assertIn("sample.txt", result["files"])

    def test_records_audit_entries(self):
        self.executor.execute(
            "create_file", "sample.txt", content="test"
        )

        log = self.executor.get_audit_log()

        self.assertEqual(len(log), 1)
        self.assertEqual(log[0]["status"], "approval_required")

    def test_rejects_duplicate_file_creation(self):
        self.executor.execute(
            "create_file",
            "sample.txt",
            content="first",
            approved=True
        )

        with self.assertRaises(FileExistsError):
            self.executor.execute(
                "create_file",
                "sample.txt",
                content="second",
                approved=True
            )


if __name__ == "__main__":
    unittest.main()

