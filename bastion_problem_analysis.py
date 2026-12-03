"""
BASTION AI
Natural-Language Problem Analysis
Phase 8.1 - Safe offline analysis foundation
"""

class ProblemAnalysisError(ValueError):
    pass


def analyze_problem(objective):
    """Generate conservative, structured alternatives from a problem description."""

    if not isinstance(objective, str) or not objective.strip():
        raise ProblemAnalysisError("Describe the problem first.")

    text = " ".join(objective.lower().split())

    if len(objective) > 1500:
        raise ProblemAnalysisError("Problem description is too long.")

    if any(word in text for word in (
        "calculate", "calculation", "equation", "mathematics",
        "maths", "solve", "gross profit", "total revenue"
    )):
        import re

        match = re.search(
            r"(\d[\d,]*)\s+products?.*?"
            r"(?:at|for)\s+(?:₦|naira\s*)?([\d,]+).*?"
            r"(?:sells?|selling)\s+(?:each\s+)?"
            r"(?:product\s+)?(?:at|for)\s+"
            r"(?:₦|naira\s*)?([\d,]+)",
            text
        )

        alternatives = []

        if match:
            quantity, unit_cost, unit_price = [
                int(value.replace(",", "")) for value in match.groups()
            ]
            total_cost = quantity * unit_cost
            total_revenue = quantity * unit_price
            gross_profit = total_revenue - total_cost

            summary = (
                f"Calculation verified: total cost is {total_cost:,}, "
                f"total revenue is {total_revenue:,}, and gross profit "
                f"is {gross_profit:,}. These figures use the supplied "
                f"quantity, purchase price and selling price."
            )
            alternatives = [
                {
                    "name": "Calculate total purchase cost",
                    "description": (
                        f"{quantity} x {unit_cost:,} = {total_cost:,}."
                    ),
                    "impact": 5, "feasibility": 5, "cost": 1, "risk": 1
                },
                {
                    "name": "Calculate total sales revenue",
                    "description": (
                        f"{quantity} x {unit_price:,} = {total_revenue:,}."
                    ),
                    "impact": 5, "feasibility": 5, "cost": 1, "risk": 1
                },
                {
                    "name": "Calculate gross profit",
                    "description": (
                        f"{total_revenue:,} - {total_cost:,} "
                        f"= {gross_profit:,}."
                    ),
                    "impact": 5, "feasibility": 5, "cost": 1, "risk": 1
                }
            ]
        else:
            summary = (
                "The problem requires mathematical reasoning. "
                "Identify the known values, select the correct operation "
                "and verify the result before drawing a conclusion."
            )
            alternatives = [
                {
                    "name": "Identify known values",
                    "description": "Extract the quantities and units supplied.",
                    "impact": 4, "feasibility": 5, "cost": 1, "risk": 1
                },
                {
                    "name": "Choose and perform the calculation",
                    "description": "Apply the appropriate mathematical operation.",
                    "impact": 5, "feasibility": 5, "cost": 1, "risk": 1
                }
            ]

        questions = [
            "Are all the quantities and units supplied?",
            "Would you like the calculation explained step by step?"
        ]

    elif any(word in text for word in (
        "sales have declined", "sales declined", "declining sales",
        "losing customers", "sales are falling",
        "business growth", "increase sales"
    )):
        summary = (
            "The business problem suggests a sales-performance challenge. "
            "Possible causes include reduced customer traffic, weak "
            "customer retention, limited product visibility or changes "
            "in customer demand. These should be investigated before "
            "committing additional capital."
        )
        alternatives = [
            {
                "name": "Review sales and customer patterns",
                "description": (
                    "Compare recent sales, customer visits, repeat purchases "
                    "and best-selling products to identify where demand "
                    "has weakened."
                ),
                "impact": 5, "feasibility": 5, "cost": 1, "risk": 1
            },
            {
                "name": "Re-engage existing customers",
                "description": (
                    "Use low-cost customer follow-ups, referral incentives "
                    "and feedback to encourage repeat purchases."
                ),
                "impact": 4, "feasibility": 5, "cost": 1, "risk": 1
            },
            {
                "name": "Run small marketing experiments",
                "description": (
                    "Test targeted promotions and product visibility "
                    "improvements with a limited budget. Measure results "
                    "before increasing spending."
                ),
                "impact": 4, "feasibility": 4, "cost": 2, "risk": 2
            }
        ]
        questions = [
            "Which products or services have experienced the largest sales decline?",
            "Have customer visits or repeat purchases decreased?",
            "Which marketing channels currently bring in customers?"
        ]

    elif any(word in text for word in (
        "boot", "booting", "startup", "start up",
        "won't start", "wont start", "not starting",
        "stuck on logo", "operating system"
    )):
        summary = (
            "The description suggests a computer startup problem. "
            "The exact cause cannot be confirmed without diagnostic information."
        )
        alternatives = [
            {
                "name": "Perform safe startup diagnosis",
                "description": (
                    "Record the displayed error, disconnect unnecessary "
                    "peripherals, and check whether the computer can reach "
                    "its firmware or recovery screen."
                ),
                "impact": 4, "feasibility": 5, "cost": 1, "risk": 1
            },
            {
                "name": "Use recovery tools or technician diagnosis",
                "description": (
                    "If basic checks fail, use the operating system's "
                    "official recovery tools or have a qualified technician "
                    "check storage, memory and other hardware."
                ),
                "impact": 5, "feasibility": 4, "cost": 3, "risk": 2
            },
            {
                "name": "Reinstall the operating system",
                "description": (
                    "Consider reinstalling only after diagnosing the cause "
                    "and protecting important files. Reinstallation can erase data."
                ),
                "impact": 4, "feasibility": 3, "cost": 3, "risk": 4
            }
        ]
        questions = [
            "What exactly appears on the screen when the computer starts?",
            "Does it show an error message, remain on the manufacturer's logo, or restart repeatedly?",
            "Did this begin after an update, power interruption, or hardware change?"
        ]

    elif any(word in text for word in (
        "slow computer", "computer is slow", "computer running slowly",
        "running slowly", "runs slowly", "slow pc", "slow laptop",
        "sluggish", "freezing", "keeps freezing", "high cpu",
        "high memory usage", "high ram usage", "disk usage",
        "low disk space", "slow performance", "computer performance"
    )):
        summary = (
            "The description suggests a computer performance problem. "
            "The cause could involve resource usage, storage, software, "
            "startup processes or hardware and needs to be investigated."
        )
        alternatives = [
            {
                "name": "Check system resource usage",
                "description": (
                    "Use Task Manager on Windows or Activity Monitor on macOS "
                    "to identify unusually high CPU, memory or disk usage. "
                    "Record the processes consuming the most resources."
                ),
                "impact": 5, "feasibility": 5, "cost": 1, "risk": 1
            },
            {
                "name": "Investigate storage and startup applications",
                "description": (
                    "Check available storage, review unnecessary startup "
                    "applications and identify recently installed software "
                    "or updates that may have affected performance."
                ),
                "impact": 4, "feasibility": 5, "cost": 1, "risk": 1
            },
            {
                "name": "Run hardware diagnostics if needed",
                "description": (
                    "If software checks do not explain the slowdown, "
                    "check drive health and memory using appropriate "
                    "diagnostic tools or a qualified technician."
                ),
                "impact": 5, "feasibility": 4, "cost": 3, "risk": 2
            }
        ]
        questions = [
            "Is the computer running Windows or macOS, and approximately how old is it?",
            "Is it slow all the time or only when particular applications are running?",
            "Have you noticed high CPU, memory or disk usage?"
        ]

    elif any(word in text for word in (
        "hack", "hacked", "malware", "virus", "cybersecurity",
        "computer security", "network security"
    )):
        summary = (
            "The description indicates a possible security concern. "
            "The affected system and evidence still need to be established."
        )
        alternatives = [
            {
                "name": "Contain and investigate the issue",
                "description": (
                    "Preserve relevant evidence, identify affected devices "
                    "and accounts, and isolate a confirmed compromised device "
                    "where appropriate."
                ),
                "impact": 5, "feasibility": 4, "cost": 2, "risk": 2
            },
            {
                "name": "Strengthen existing security controls",
                "description": (
                    "Review updates, authentication, access permissions, "
                    "backups and security monitoring."
                ),
                "impact": 4, "feasibility": 5, "cost": 2, "risk": 1
            }
        ]
        questions = [
            "Which device, account or network is affected?",
            "What unusual activity or warning have you observed?"
        ]

    elif any(word in text for word in (
        "account", "password", "login", "logged out", "recover access"
    )):
        summary = (
            "The description suggests an account-access problem. "
            "The account provider and reason for the access failure are unknown."
        )
        alternatives = [
            {
                "name": "Use the official account recovery process",
                "description": (
                    "Visit the provider's official recovery page and follow "
                    "its identity-verification steps."
                ),
                "impact": 5, "feasibility": 5, "cost": 1, "risk": 1
            },
            {
                "name": "Secure recovery channels",
                "description": (
                    "Check the security of the associated email and phone, "
                    "and contact the provider through its official support channel."
                ),
                "impact": 4, "feasibility": 4, "cost": 2, "risk": 1
            }
        ]
        questions = [
            "Which service or account are you trying to access?",
            "What message appears when you try to log in?"
        ]

    else:
        summary = (
            "BASTION has received the problem description, but more context "
            "is needed to identify a reliable solution."
        )
        alternatives = [
            {
                "name": "Gather evidence and identify the cause",
                "description": (
                    "Document the symptoms, identify what changed recently, "
                    "and collect relevant information before making changes."
                ),
                "impact": 4, "feasibility": 5, "cost": 1, "risk": 1
            },
            {
                "name": "Compare targeted solutions",
                "description": (
                    "Use the findings to compare a focused corrective action "
                    "with specialist assistance where necessary."
                ),
                "impact": 4, "feasibility": 4, "cost": 2, "risk": 2
            }
        ]
        questions = [
            "What outcome are you trying to achieve?",
            "What have you already tried, and what happened?"
        ]

    return {
        "summary": summary,
        "alternatives": alternatives,
        "follow_up_questions": questions,
        "analysis_mode": "simulated",
        "limitations": [
            "Offline analysis uses predefined problem patterns.",
            "Scores are preliminary estimates, not measurements of your environment.",
            "No device inspection or action has been performed."
        ]
    }


def validate_problem_analysis(result):
    if not isinstance(result, dict):
        raise ProblemAnalysisError("Problem analysis must be an object.")

    if not isinstance(result.get("summary"), str) or not result["summary"].strip():
        raise ProblemAnalysisError("Analysis summary is invalid.")

    alternatives = result.get("alternatives")
    if not isinstance(alternatives, list) or not 2 <= len(alternatives) <= 4:
        raise ProblemAnalysisError("Analysis must contain two to four alternatives.")

    allowed = {"name", "description", "impact", "feasibility", "cost", "risk"}
    names = set()

    for option in alternatives:
        if not isinstance(option, dict) or set(option) != allowed:
            raise ProblemAnalysisError("An alternative has an invalid structure.")

        name = option["name"]
        description = option["description"]

        if not isinstance(name, str) or not name.strip() or len(name) > 100:
            raise ProblemAnalysisError("Alternative name is invalid.")

        if name.strip().lower() in names:
            raise ProblemAnalysisError("Alternative names must be unique.")
        names.add(name.strip().lower())

        if not isinstance(description, str) or not description.strip() or len(description) > 700:
            raise ProblemAnalysisError("Alternative description is invalid.")

        for key in ("impact", "feasibility", "cost", "risk"):
            value = option[key]
            if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 5:
                raise ProblemAnalysisError("Alternative scores must be integers from 1 to 5.")

    questions = result.get("follow_up_questions", [])
    if not isinstance(questions, list) or len(questions) > 5:
        raise ProblemAnalysisError("Follow-up questions are invalid.")

    if any(not isinstance(q, str) or not q.strip() or len(q) > 300 for q in questions):
        raise ProblemAnalysisError("A follow-up question is invalid.")

    return result
