"""
BASTION AI
Intelligence-to-Execution Orchestration
Phase 4.4
"""

import copy

from bastion_intelligence import DecisionIntelligence
from bastion_planner import DecisionPlanner
from bastion_executor import ControlledExecutor
from bastion_ai_provider import AIProviderError, validate_reasoning_result


class BastionOrchestrator:

    VERSION = "0.1.0"

    def __init__(self, intelligence=None, planner=None, executor=None, ai_provider=None):
        self.intelligence = intelligence or DecisionIntelligence()
        self.planner = planner or DecisionPlanner()
        self.executor = executor or ControlledExecutor()
        self.ai_provider = ai_provider

        # Tracks actions submitted through this orchestrator.
        self.pending_actions = {}

    def assess(self, objective, options):
        """Combine deterministic security planning with decision evaluation."""
        plan = self.planner.create_plan(objective)

        if not plan["success"]:
            return {
                "success": False,
                "error": plan["error"],
                "execution_authorized": False
            }

        plan_ai_reasoning = None
        plan_ai_error = None

        if self.ai_provider is not None:
            try:
                candidate = self.ai_provider.generate_reasoning(
                    objective=plan["objective"],
                    category=plan["category"],
                    options=copy.deepcopy(plan["steps"]),
                    evaluation=copy.deepcopy(plan),
                    historical_context={
                        "source": "deterministic_security_plan",
                        "memory_used": False,
                        "relevant_experiences": []
                    }
                )
                plan_ai_reasoning = validate_reasoning_result(candidate)
            except AIProviderError as error:
                plan_ai_error = str(error)
            except Exception:
                plan_ai_error = "AI reasoning provider failed unexpectedly."

        decision = self.intelligence.decide(
            category=plan["category"],
            objective=plan["objective"],
            options=options
        )

        result = {
            "success": True,
            "system": "BASTION",
            "orchestrator_version": self.VERSION,
            "plan": plan,
            "decision": decision,
            "execution_authorized": False,
            "execution_note": (
                "A recommendation is not execution permission. "
                "Actions require a separate request and explicit approval."
            )
        }

        if plan_ai_reasoning is not None:
            result["plan_ai_reasoning"] = plan_ai_reasoning
            result["plan_ai_reasoning_status"] = "success"
        elif self.ai_provider is not None:
            result["plan_ai_reasoning_status"] = "error"
            result["plan_ai_reasoning_error"] = plan_ai_error

        # AI output can never authorize execution.
        result["execution_authorized"] = False
        plan["execution_authorized"] = False

        return result

    def request_action(self, tool, filename, content):
        """Submit a permitted write operation for human approval."""

        request = self.executor.request_approval(
            tool=tool,
            filename=filename,
            content=content
        )

        self.pending_actions[request["request_id"]] = {
            "tool": tool,
            "filename": filename,
            "content": content
        }

        return request

    def approve_action(self, request_id, approver_id):
        """Explicitly approve and execute a previously requested action."""
        action = self.pending_actions.get(request_id)

        if action is None:
            raise ValueError(
                "Action was not submitted through this orchestrator."
            )

        token = self.executor.approve_request(
            request_id,
            approver_id=approver_id
        )

        # Remove the action before execution to prevent repeat approval.
        del self.pending_actions[request_id]

        return self.executor.execute(
            tool=action["tool"],
            filename=action["filename"],
            content=action["content"],
            approval_token=token
        )

    def reject_action(self, request_id):
        """Reject a pending action."""

        if request_id not in self.pending_actions:
            raise ValueError("Action request does not exist.")

        result = self.executor.reject_request(request_id)
        del self.pending_actions[request_id]

        return result
