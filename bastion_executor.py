
"""
BASTION AI
Controlled Tool Execution Engine
Phase 4.2
"""

import errno
import hashlib
import json
import os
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

    def __init__(self, workspace="bastion_workspace", audit_file=None):
        self.workspace = Path(workspace).resolve()
        self.workspace.mkdir(parents=True, exist_ok=True)

        self.pending_requests = {}
        self.approval_tokens = {}

        self.audit_file = (
            Path(audit_file).resolve()
            if audit_file is not None
            else self.workspace.parent / f"{self.workspace.name}.audit.json"
        )
        self.audit_file.parent.mkdir(parents=True, exist_ok=True)

        self.audit_log = self._load_audit_log()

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

        candidate = self.workspace

        for part in requested.parts:
            candidate = candidate / part

            if candidate.is_symlink():
                raise PermissionError(
                    "Symbolic links are not permitted in workspace paths."
                )

        target = candidate.resolve()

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

    def _audit_digest(self, entry):
        payload = {
            key: value
            for key, value in entry.items()
            if key != "entry_hash"
        }

        encoded = json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False
        )

        return hashlib.sha256(encoded.encode("utf-8")).hexdigest()

    def verify_audit_log(self):
        previous_hash = "0" * 64

        for entry in self.audit_log:
            if entry.get("previous_hash") != previous_hash:
                return False

            if entry.get("entry_hash") != self._audit_digest(entry):
                return False

            previous_hash = entry["entry_hash"]

        return True

    def _load_audit_log(self):
        if not self.audit_file.exists():
            return []

        try:
            with self.audit_file.open("r", encoding="utf-8") as file:
                records = json.load(file)
        except (OSError, json.JSONDecodeError) as error:
            raise RuntimeError("Audit ledger cannot be loaded safely.") from error

        if not isinstance(records, list):
            raise RuntimeError("Audit ledger has an invalid format.")

        previous_hash = "0" * 64

        for entry in records:
            if not isinstance(entry, dict):
                raise RuntimeError("Audit ledger contains an invalid record.")

            if entry.get("previous_hash") != previous_hash:
                raise RuntimeError("Audit ledger integrity check failed.")

            if entry.get("entry_hash") != self._audit_digest(entry):
                raise RuntimeError("Audit ledger integrity check failed.")

            previous_hash = entry["entry_hash"]

        return records

    def _persist_audit_log(self):
        temporary_file = self.audit_file.with_suffix(
            self.audit_file.suffix + ".tmp"
        )

        try:
            with temporary_file.open("w", encoding="utf-8") as file:
                json.dump(self.audit_log, file, indent=2, ensure_ascii=False)
                file.flush()
                os.fsync(file.fileno())

            os.replace(temporary_file, self.audit_file)

        finally:
            if temporary_file.exists():
                temporary_file.unlink()

    def record_audit(self, tool, filename, status, details):
        previous_hash = (
            self.audit_log[-1]["entry_hash"]
            if self.audit_log
            else "0" * 64
        )

        entry = {
            "tool": tool,
            "filename": filename,
            "status": status,
            "details": details,
            "timestamp": datetime.now().isoformat(),
            "previous_hash": previous_hash
        }

        entry["entry_hash"] = self._audit_digest(entry)
        self.audit_log.append(entry)

        try:
            self._persist_audit_log()
        except Exception:
            self.audit_log.pop()
            raise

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
            "fingerprint": self.fingerprint(tool, filename, content),
            "expires_at": time.time() + self.APPROVAL_TTL
        }

        self.pending_requests[request_id] = request

        try:
            self.record_audit(
                tool, filename, "pending_approval",
                "Approval request created."
            )
        except Exception:
            self.pending_requests.pop(request_id, None)
            raise

        return {
            "request_id": request_id,
            "status": "pending_approval",
            "expires_in_seconds": self.APPROVAL_TTL
        }

    def approve_request(self, request_id, approver_id):
        if (
            not isinstance(approver_id, str)
            or not approver_id.strip()
            or len(approver_id.strip()) > 128
            or any(ord(char) < 32 for char in approver_id)
        ):
            raise ValueError(
                "A valid approver ID of 1-128 characters is required."
            )

        approver_id = approver_id.strip()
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
            "approver_id": approver_id,
            "expires_at": time.time() + self.APPROVAL_TTL
        }

        try:
            self.record_audit(
                request["tool"],
                request["filename"],
                "approved",
                f"One-time approval token issued. Approver ID: {approver_id}."
            )
        except Exception:
            self.approval_tokens.pop(token, None)
            self.pending_requests[request_id] = request
            raise

        return token

    def reject_request(self, request_id):
        request = self.pending_requests.pop(request_id, None)

        if request is None:
            raise ValueError("Approval request does not exist.")

        try:
            self.record_audit(
                request["tool"],
                request["filename"],
                "rejected",
                "Approval request rejected."
            )
        except Exception:
            self.pending_requests[request_id] = request
            raise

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

            approver_id = approval["approver_id"]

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
                        f"Written content did not match intended content. Approver ID: {approver_id}."
                    )
                    return {
                        "success": False,
                        "status": "failed"
                    }

                self.record_audit(
                    tool, filename, "executed",
                    f"Approved operation completed. Approver ID: {approver_id}."
                )

                self.record_audit(
                    tool, filename, "verified",
                    f"Written content independently verified. Approver ID: {approver_id}."
                )

                return {
                    "success": True,
                    "status": "verified"
                }

            except Exception as error:
                self.record_audit(
                    tool, filename, "failed",
                    f"{error} Approver ID: {approver_id}."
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

    def get_recovery_advice(self, error):
        """Recommend safe recovery steps without retrying execution."""

        message = str(error).lower()

        if isinstance(error, FileExistsError):
            failure_type = "file_exists"
            recommendation = (
                "Inspect the existing file. If replacement is intended, "
                "submit a new operation and obtain fresh human approval."
            )

        elif isinstance(error, FileNotFoundError):
            failure_type = "file_not_found"
            recommendation = (
                "Check the requested path and confirm that the file exists "
                "inside the workspace before requesting another operation."
            )

        elif isinstance(error, PermissionError):
            failure_type = "permission_denied"
            recommendation = (
                "Check workspace permissions and access restrictions. "
                "Do not bypass the permission controls."
            )

        elif isinstance(error, OSError) and error.errno == errno.ENOSPC:
            failure_type = "storage_error"
            recommendation = (
                "Check available storage and resolve the storage problem "
                "before requesting a fresh approved operation."
            )

        elif "verification" in message or "corrupted" in message:
            failure_type = "verification_mismatch"
            recommendation = (
                "Inspect the target file and audit history. Do not retry "
                "until a human has reviewed the failed operation."
            )

        elif isinstance(error, OSError):
            failure_type = "system_error"
            recommendation = (
                "Inspect the operating-system error and workspace state "
                "before requesting another approved operation."
            )

        else:
            failure_type = "unknown_failure"
            recommendation = (
                "Preserve the audit history and request human review "
                "before attempting another operation."
            )

        return {
            "failure_type": failure_type,
            "retry_allowed": False,
            "requires_human_review": True,
            "recommendation": recommendation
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


