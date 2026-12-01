
"""
BASTION AI
Controlled Tool Execution Engine
Phase 4.1
"""

import os
from pathlib import Path
from datetime import datetime


class ControlledExecutor:

    VERSION = "0.1.0"

    ALLOWED_TOOLS = {
        "read_file",
        "list_files",
        "create_file",
        "write_file"
    }

    READ_ONLY_TOOLS = {
        "read_file",
        "list_files"
    }

    def __init__(self, workspace="bastion_workspace"):
        self.workspace = Path(workspace).resolve()
        self.workspace.mkdir(parents=True, exist_ok=True)
        self.audit_log = []

    def validate_tool(self, tool):
        if not isinstance(tool, str) or not tool.strip():
            raise ValueError("Tool name must be a non-empty string.")

        if tool not in self.ALLOWED_TOOLS:
            raise PermissionError("Tool is not authorized.")

        return True

    def validate_path(self, filename):
        if not isinstance(filename, str) or not filename.strip():
            raise ValueError("Filename must be a non-empty string.")

        requested = Path(filename)

        if requested.is_absolute():
            raise PermissionError("Absolute paths are not permitted.")

        if ".." in requested.parts:
            raise PermissionError("Path traversal is not permitted.")

        target = (self.workspace / requested).resolve()

        if not target.is_relative_to(self.workspace):
            raise PermissionError("Access outside workspace is blocked.")

        return target

    def record_audit(self, tool, filename, status, details):
        entry = {
            "tool": tool,
            "filename": filename,
            "status": status,
            "details": details,
            "timestamp": datetime.now().isoformat()
        }

        self.audit_log.append(entry)
        return entry

    def execute(
        self,
        tool,
        filename,
        content=None,
        approved=False
    ):
        self.validate_tool(tool)
        target = self.validate_path(filename)

        if tool in {"create_file", "write_file"}:
            if not approved:
                self.record_audit(
                    tool, filename, "approval_required",
                    "Explicit human approval is required."
                )

                return {
                    "success": False,
                    "status": "approval_required",
                    "message": "This operation requires explicit approval."
                }

            if not isinstance(content, str):
                raise ValueError("File content must be a string.")

            if tool == "create_file" and target.exists():
                raise FileExistsError("File already exists.")

            target.parent.mkdir(parents=True, exist_ok=True)

            if tool == "create_file":
                with target.open("x", encoding="utf-8") as file:
                    file.write(content)
            else:
                with target.open("w", encoding="utf-8") as file:
                    file.write(content)

            self.record_audit(
                tool, filename, "executed",
                "Approved file operation completed."
            )

            return {
                "success": True,
                "status": "executed",
                "message": "File operation completed."
            }

        if tool == "read_file":
            if not target.is_file():
                raise FileNotFoundError("Requested file does not exist.")

            content = target.read_text(encoding="utf-8")

            self.record_audit(
                tool, filename, "executed",
                "Read-only operation completed."
            )

            return {
                "success": True,
                "status": "executed",
                "content": content
            }

        if tool == "list_files":
            if not target.is_dir():
                raise NotADirectoryError("Requested path is not a directory.")

            files = sorted(
                item.name for item in target.iterdir()
            )

            self.record_audit(
                tool, filename, "executed",
                "Directory listing completed."
            )

            return {
                "success": True,
                "status": "executed",
                "files": files
            }

    def get_audit_log(self):
        return self.audit_log.copy()

