"""BASTION AI web application: isolated, approval-controlled demo."""
import os
import re
import tempfile
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

from bastion_ai_provider import AIProviderError
from bastion_executor import ControlledExecutor
from bastion_intelligence import DecisionIntelligence
from bastion_learning import AdaptiveMemory
from bastion_openai_provider import OpenAIProvider
from bastion_gemini_provider import GeminiProvider
from bastion_orchestrator import BastionOrchestrator
from bastion_planner import DecisionPlanner
from bastion_problem_analysis import analyze_problem, validate_problem_analysis


class DemoAIProvider:
    PROVIDER_NAME = "simulated"

    def generate_reasoning(self, **kwargs):
        return {
            "summary": "The proposal has been reviewed using simulated AI reasoning.",
            "reasoning": (
                "This offline demonstration provides supplementary reasoning. "
                "The deterministic BASTION assessment remains authoritative."
            ),
            "considerations": [
                "Review the proposed actions.",
                "Confirm the target environment before execution."
            ],
            "limitations": [
                "Simulated reasoning does not inspect a live environment."
            ]
        }


def build_system(root):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)

    memory = AdaptiveMemory(str(root / "experiences.json"))
    executor = ControlledExecutor(
        workspace=str(root / "workspace"),
        audit_file=str(root / "audit.json")
    )

    selected_provider = os.getenv(
        "BASTION_AI_PROVIDER", "auto"
    ).strip().lower()

    if selected_provider == "auto":
        if os.getenv("GEMINI_API_KEY"):
            selected_provider = "gemini"
        elif os.getenv("OPENAI_API_KEY"):
            selected_provider = "openai"
        else:
            selected_provider = "simulated"

    if selected_provider == "gemini":
        if not os.getenv("GEMINI_API_KEY"):
            raise AIProviderError(
                "Gemini was selected, but GEMINI_API_KEY is not configured."
            )
        provider_class = GeminiProvider

    elif selected_provider == "openai":
        if not os.getenv("OPENAI_API_KEY"):
            raise AIProviderError(
                "OpenAI was selected, but OPENAI_API_KEY is not configured."
            )
        provider_class = OpenAIProvider

    elif selected_provider in ("simulated", "offline", "demo"):
        provider_class = DemoAIProvider

    else:
        raise AIProviderError(
            "Unknown BASTION_AI_PROVIDER. Choose auto, gemini, openai, or simulated."
        )

    plan_ai = provider_class()
    decision_ai = provider_class()
    ai_mode = (
        "simulated"
        if selected_provider in ("simulated", "offline", "demo")
        else "live"
    )

    intelligence = DecisionIntelligence(
        memory=memory,
        ai_provider=decision_ai
    )

    system = BastionOrchestrator(
        intelligence=intelligence,
        planner=DecisionPlanner(),
        executor=executor,
        ai_provider=plan_ai
    )
    return system, memory, executor, ai_mode


def create_app(test_config=None):
    app = Flask(__name__, static_folder="static")
    app.config.update(test_config or {})
    if "BASTION_PUBLIC_DEMO" not in app.config:
        app.config["BASTION_PUBLIC_DEMO"] = (
            os.getenv("BASTION_PUBLIC_DEMO", "false").strip().lower()
            in ("1", "true", "yes", "on")
        )

    def public_demo_blocked():
        if app.config["BASTION_PUBLIC_DEMO"]:
            return jsonify({
                "success": False,
                "error": "Privileged actions are disabled in the public demonstration."
            }), 403
        return None

    root = app.config.get("BASTION_DATA_DIR")
    if root is None:
        root = tempfile.mkdtemp(prefix="bastion_web_")

    system, memory, executor, ai_mode = build_system(root)
    app.config["BASTION_SYSTEM"] = system
    app.config["BASTION_MEMORY"] = memory
    app.config["BASTION_EXECUTOR"] = executor
    app.config["BASTION_AI_MODE"] = ai_mode

    @app.get("/")
    def dashboard():
        return send_from_directory(app.static_folder, "index.html")

    @app.get("/api/health")
    def health():
        return jsonify({
            "success": True,
            "system": "BASTION AI",
            "ai_mode": ai_mode,
            "execution_policy": ("disabled_public_demo" if app.config["BASTION_PUBLIC_DEMO"] else "human_approval_required"),
            "public_demo": app.config["BASTION_PUBLIC_DEMO"],
            "allowed_demo_operation": ("none" if app.config["BASTION_PUBLIC_DEMO"] else "create_file")
        })

    @app.post("/api/assess")
    def assess():
        data = request.get_json(silent=True) or {}
        objective = data.get("objective")

        if not isinstance(objective, str) or not objective.strip():
            return jsonify({"success": False, "error": "Describe the problem you want BASTION to analyze."}), 400

        if len(objective) > 1500:
            return jsonify({"success": False, "error": "Problem description is too long."}), 400

        try:
            # Backward compatibility for existing API clients and tests.
            # The new dashboard will submit only the problem description.
            supplied_options = data.get("options")

            if supplied_options is not None:
                if not isinstance(supplied_options, list) or not 2 <= len(supplied_options) <= 5:
                    return jsonify({
                        "success": False,
                        "error": "Provide between two and five alternatives."
                    }), 400
                result = system.assess(objective.strip(), supplied_options)
                result["problem_analysis"] = {
                    "analysis_mode": "user_supplied",
                    "summary": "Alternatives were supplied by the API caller.",
                    "follow_up_questions": [],
                    "limitations": [
                        "The caller supplied the alternatives and their scores."
                    ]
                }
            else:
                analysis = validate_problem_analysis(
                    analyze_problem(objective.strip())
                )
                result = system.assess(
                    objective.strip(),
                    analysis["alternatives"]
                )
                result["problem_analysis"] = analysis

                natural_language_response = None
                natural_language_status = {
                    "state": "unavailable",
                    "mode": "offline",
                    "message": (
                        "Live natural-language reasoning is unavailable. "
                        "This assessment uses the offline analysis engine."
                    ),
                }

                understand = getattr(
                    system.ai_provider, "understand_and_solve", None
                )
                if callable(understand):
                    try:
                        natural_language_response = understand(
                            objective=objective.strip()
                        )
                        natural_language_status = {
                            "state": "available",
                            "mode": "live",
                            "message": "Live natural-language response received.",
                        }
                    except AIProviderError as error:
                        natural_language_status = {
                            "state": "error",
                            "mode": "live",
                            "message": str(error),
                        }
                    except Exception:
                        app.logger.exception("Natural-language reasoning failed")
                        natural_language_status = {
                            "state": "error",
                            "mode": "live",
                            "message": "Natural-language reasoning failed safely.",
                        }

            if supplied_options is not None:
                natural_language_response = None
                natural_language_status = {
                    "state": "not_requested",
                    "mode": "not_applicable",
                    "message": "Natural-language reasoning was not requested for supplied alternatives.",
                }

            result["natural_language_response"] = natural_language_response
            result["natural_language_status"] = natural_language_status
            result["execution_authorized"] = False
            return jsonify(result), 200 if result.get("success") else 400

        except (ValueError, TypeError) as error:
            return jsonify({"success": False, "error": str(error)}), 400
        except Exception:
            app.logger.exception("Assessment failed")
            return jsonify({"success": False, "error": "Assessment failed safely."}), 500

    @app.post("/api/actions")
    def request_action():
        blocked = public_demo_blocked()
        if blocked is not None:
            return blocked
        data = request.get_json(silent=True) or {}
        filename = data.get("filename")
        content = data.get("content")

        if not isinstance(filename, str) or not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", filename
        ):
            return jsonify({
                "success": False,
                "error": "Use a simple filename with letters, numbers, dots, hyphens or underscores."
            }), 400

        if filename in {".", ".."}:
            return jsonify({"success": False, "error": "Invalid filename."}), 400

        if not isinstance(content, str) or not content.strip():
            return jsonify({"success": False, "error": "File content is required."}), 400

        if len(content) > 4000:
            return jsonify({"success": False, "error": "Content exceeds 4,000 characters."}), 400

        try:
            result = system.request_action("create_file", filename, content)
            return jsonify({"success": True, **result})
        except (ValueError, PermissionError) as error:
            return jsonify({"success": False, "error": str(error)}), 400
        except Exception:
            app.logger.exception("Action request failed")
            return jsonify({"success": False, "error": "Action request failed safely."}), 500

    @app.post("/api/actions/<request_id>/approve")
    def approve_action(request_id):
        blocked = public_demo_blocked()
        if blocked is not None:
            return blocked
        data = request.get_json(silent=True) or {}
        approver_id = data.get("approver_id")

        try:
            result = system.approve_action(request_id, approver_id)
            return jsonify({"success": True, "result": result})
        except (ValueError, PermissionError) as error:
            return jsonify({"success": False, "error": str(error)}), 400
        except Exception:
            app.logger.exception("Approval execution failed")
            return jsonify({"success": False, "error": "Execution failed safely."}), 500

    @app.post("/api/actions/<request_id>/reject")
    def reject_action(request_id):
        blocked = public_demo_blocked()
        if blocked is not None:
            return blocked
        try:
            result = system.reject_action(request_id)
            return jsonify({"success": True, "result": result})
        except (ValueError, PermissionError) as error:
            return jsonify({"success": False, "error": str(error)}), 400
        except Exception:
            app.logger.exception("Action rejection failed")
            return jsonify({"success": False, "error": "Rejection failed safely."}), 500

    @app.get("/api/audit")
    def audit():
        blocked = public_demo_blocked()
        if blocked is not None:
            return blocked
        return jsonify({
            "success": True,
            "entries": executor.get_audit_log(),
            "chain_valid": executor.verify_audit_log()
        })

    return app


if __name__ == "__main__":
    app = create_app()
    port = int(os.getenv("PORT", "3000"))
    app.run(host="0.0.0.0", port=port, debug=False)
