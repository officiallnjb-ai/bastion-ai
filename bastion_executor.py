
"""
BASTION AI
Controlled Tool Execution Engine
Phase 4.2
"""

import hashlib
import secrets
import time
from pathlib import Path
from datetime import datetime


class ControlledExecutor:

    VERSION = "0.2.0"
    APPROVAL_TTL = 300

    ALLOWED_TOOLS = {
        "read_file",
        "list_files",
        "create_file",
        "write_file"
    }

    WRITE_TOOLS = {"create_file", "write_file"}

    def __init__(self, workspace="bastion_workspace"):
        self.workspace = Path(workspace).resolve()
        self.workspace.mkdir(parents=True, exist_ok=True)

        self.pending_requests = {}
        self.approval_tokens = {}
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

        if requested.is_absolute() or ".." in requested.parts:
            raise PermissionError("Unsafe path is not permitted.")

        target = (self.workspace / requested).resolve()

        if not target.is_relative_to(self.workspace):
            raise PermissionError("Access outside workspace is blocked.")

        return target

    def fingerprint(self, tool, filename, content):
        payload = "\0".join([
            tool,
            filename,
            content
        ])

        return hashlib.sha256(
            payload.encode("utf-8")
        ).hexdigest()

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

    def request_approval(self, tool, filename, content):
        self.validate_tool(tool)

        if tool not in self.WRITE_TOOLS:
            raise PermissionError(
                "Approval requests are only for write operations."
            )

        self.validate_path(filename)

        if not isinstance(content, str):
            raise ValueError("File content must be a string.")

        request_id = secrets.token_urlsafe(16)

        request = {
            "tool": tool,
            "filename": filename,
            "content": content,
            "fingerprint": self.fingerprint(
                tool, filename, content
            ),
            "expires_at": time.time() + self.APPROVAL_TTL
        }

        self.pending_requests[request_id] = request

        self.record_audit(
            tool, filename, "pending_approval",
            "Approval request created."
        )

        return {
            "request_id": request_id,
            "status": "pending_approval",
            "expires_in_seconds": self.APPROVAL_TTL
        }

    def approve_request(self, request_id):
        request = self.pending_requests.get(request_id)

        if request is None:
            raise ValueError("Approval request does not exist.")

        if time.time() >= request["expires_at"]:
            del self.pending_requests[request_id]
            raise PermissionError("Approval request has expired.")

        del self.pending_requests[request_id]

        token = secrets.token_urlsafe(32)

        self.approval_tokens[token] = {
            "fingerprint": request["fingerprint"],
            "expires_at": time.time() + self.APPROVAL_TTL
        }

        self.record_audit(
            request["tool"],
            request["filename"],
            "approved",
            "One-time approval token issued."
        )

        return token

    def reject_request(self, request_id):
        request = self.pending_requests.pop(request_id, None)

        if request is None:
            raise ValueError("Approval request does not exist.")

        self.record_audit(
            request["tool"],
            request["filename"],
            "rejected",
            "Approval request rejected."
        )

        return True

    def execute(
        self,
        tool,
        filename,
        content=None,
        approval_token=None
    ):
        self.validate_tool(tool)
        target = self.validate_path(filename)

        if tool in self.WRITE_TOOLS:

            if not isinstance(content, str):
                raise ValueError("File content must be a string.")

            if tool == "create_file" and target.exists():
                raise FileExistsError("File already exists.")

            if approval_token is None:
                self.record_audit(
                    tool, filename, "approval_required",
                    "A valid approval token is required."
                )

                return {
                    "success": False,
                    "status": "approval_required"
                }

            approval = self.approval_tokens.get(approval_token)

            if approval is None:
                raise PermissionError(
                    "Approval token is invalid or already used."
                )

            if time.time() >= approval["expires_at"]:
                del self.approval_tokens[approval_token]
                raise PermissionError("Approval token has expired.")

            expected = self.fingerprint(tool, filename, content)

            if approval["fingerprint"] != expected:
                raise PermissionError(
                    "Approval does not match this operation."
                )

            # Consume token before performing the operation.
            del self.approval_tokens[approval_token]

            target.parent.mkdir(parents=True, exist_ok=True)

            if tool == "create_file":
                with target.open("x", encoding="utf-8") as file:
                    file.write(content)
            else:
                with target.open("w", encoding="utf-8") as file:
                    file.write(content)

            try:
                actual_content = target.read_text(encoding="utf-8")

                if actual_content != content:
                    self.record_audit(
                        tool, filename, "failed",
                        "Written content did not match intended content."
                    )
                    return {
                        "success": False,
                        "status": "failed"
                    }

                self.record_audit(
                    tool, filename, "executed",
                    "Approved operation completed."
                )

                self.record_audit(
                    tool, filename, "verified",
                    "Written content independently verified."
                )

                return {
                    "success": True,
                    "status": "verified"
                }

            except Exception as error:
                self.record_audit(
                    tool, filename, "failed",
                    str(error)
                )
                return {
                    "success": False,
                    "status": "failed"
                }

        if tool == "read_file":
            if not target.is_file():
                raise FileNotFoundError("File does not exist.")

            result = target.read_text(encoding="utf-8")

            self.record_audit(
                tool, filename, "executed",
                "Read operation completed."
            )

            return {
                "success": True,
                "status": "executed",
                "content": result
            }

        if tool == "list_files":
            if not target.is_dir():
                raise NotADirectoryError("Directory does not exist.")

            result = sorted(item.name for item in target.iterdir())

            self.record_audit(
                tool, filename, "executed",
                "Directory listing completed."
            )

            return {
                "success": True,
                "status": "executed",
                "files": result
            }

    def get_audit_log(self):
        return self.audit_log.copy()

"""
BASTION AI
Controlled Tool Execution Engine
Phase 4.1
"""

import os
from pathlib import Path
from datetime import datetime


