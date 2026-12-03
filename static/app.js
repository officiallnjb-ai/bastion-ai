const $ = id => document.getElementById(id);
let pendingRequest = null;
let busy = false;

async function api(url, options = {}) {
  const response = await fetch(url, {
    ...options,
    headers: {"Content-Type": "application/json", ...(options.headers || {})}
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Request failed.");
  return data;
}

function setMessage(id, message, error = false) {
  const el = $(id);
  el.textContent = message;
  el.style.color = error ? "#ff8293" : "#65d5ff";
}

function score(prefix, key) {
  const value = Number($(key + "-" + prefix).value);
  if (!Number.isInteger(value) || value < 1 || value > 5) {
    throw new Error("Every decision score must be a whole number from 1 to 5.");
  }
  return value;
}

function getOptions() {
  return ["a", "b"].map(key => {
    const name = $("name-" + key).value.trim();
    if (!name) throw new Error("Alternative names cannot be empty.");
    return {
      name,
      impact: score(key, "impact"),
      feasibility: score(key, "feasibility"),
      cost: score(key, "cost"),
      risk: score(key, "risk")
    };
  });
}

async function refreshHealth() {
  try {
    const data = await api("/api/health");
    $("system-status").textContent = "SYSTEM ONLINE";
    $("ai-mode").textContent = data.ai_mode.toUpperCase();
    $("ai-mode").className = data.ai_mode === "live" ? "green" : "";
    const actionPanel = $("request-btn").closest(".panel");
    actionPanel.style.display = data.public_demo ? "none" : "";
    $("audit").style.display = data.public_demo ? "none" : "";
    await refreshAudit();
  } catch {
    $("system-status").textContent = "CONNECTION ERROR";
  }
}

$("assess-btn").addEventListener("click", async () => {
  if (busy) return;
  const button = $("assess-btn");
  try {
    const objective = $("objective").value.trim();
    if (!objective) throw new Error("Enter an objective first.");
    busy = true;
    button.disabled = true;
    button.textContent = "ANALYSING...";
    setMessage("assessment-message", "BASTION intelligence engine is evaluating your objective...");
    const data = await api("/api/assess", {
      method: "POST",
      body: JSON.stringify({objective})
    });
    renderAssessment(data);
    setMessage("assessment-message", "Assessment completed successfully.");
  } catch (error) {
    setMessage("assessment-message", error.message, true);
  } finally {
    busy = false;
    button.disabled = false;
    button.innerHTML = 'RUN SECURITY ASSESSMENT <span>→</span>';
  }
});

function renderAssessment(data) {
  const plan = data.plan;
  const decision = data.decision;
  $("assessment-results").classList.remove("hidden");
  $("category").textContent = plan.category.replaceAll("_", " ").toUpperCase();
  $("risk-level").textContent = plan.risk_assessment.level;
  $("risk-level").style.color = plan.risk_assessment.level === "HIGH" ? "#ff657b" :
    plan.risk_assessment.level === "MEDIUM" ? "#f1bd61" : "#50d6a0";
  $("recommendation").textContent = plan.recommendation;

  const analysis = data.problem_analysis || {};
  $("problem-summary").textContent =
    analysis.summary || "No additional problem summary was provided.";

  const nl = data.natural_language_response;
  const nlStatus = data.natural_language_status || {};
  $("natural-language-status").textContent = nlStatus.message ||
    "Natural-language reasoning status was not provided.";
  $("natural-language-answer").textContent = nl?.answer ||
    "A live natural-language answer is not available in this assessment.";

  const nlSteps = $("natural-language-steps");
  nlSteps.replaceChildren();
  (nl?.steps || []).forEach(step => {
    const item = document.createElement("li");
    item.textContent = step;
    nlSteps.append(item);
  });

  const nlAlternatives = $("natural-language-alternatives");
  nlAlternatives.replaceChildren();
  (nl?.alternatives || []).forEach(option => {
    const item = document.createElement("div");
    item.className = "rank-item";
    const heading = document.createElement("strong");
    heading.textContent = option.name;
    const description = document.createElement("p");
    description.textContent = option.description;
    item.append(heading, description);
    nlAlternatives.append(item);
  });

  const nlQuestions = $("natural-language-questions");
  nlQuestions.replaceChildren();
  (nl?.clarifying_questions || []).forEach(question => {
    const item = document.createElement("li");
    item.textContent = question;
    nlQuestions.append(item);
  });
  $("natural-language-limitations").textContent =
    (nl?.limitations || []).join(" · ");

  const solutions = $("generated-solutions");
  solutions.replaceChildren();

  (analysis.alternatives || []).forEach((option, index) => {
    const card = document.createElement("div");
    card.className = "rank-item";

    const details = document.createElement("div");
    const heading = document.createElement("strong");
    heading.textContent = `${index + 1}. ${option.name}`;

    const description = document.createElement("p");
    description.textContent = option.description || "";

    details.append(heading, description);
    card.append(details);
    solutions.append(card);
  });

  const questions = $("follow-up-questions");
  questions.replaceChildren();

  (analysis.follow_up_questions || []).forEach(question => {
    const item = document.createElement("li");
    item.textContent = question;
    questions.append(item);
  });

  $("ranking").replaceChildren();
  (decision.ranking || decision.ranked_options || []).forEach((item, index) => {
    const row = document.createElement("div");
    row.className = "rank-item";
    const name = document.createElement("span");
    name.textContent = `${index + 1}. ${item.name}`;
    const score = document.createElement("strong");
    score.textContent = `${item.score.toFixed(2)} / 5`;
    row.append(name, score);
    $("ranking").append(row);
  });

  $("plan-steps").replaceChildren();
  plan.steps.forEach(step => {
    const li = document.createElement("li");
    li.textContent = step.action;
    $("plan-steps").append(li);
  });

  const reasoning = decision.ai_reasoning || data.plan_ai_reasoning;
  $("ai-summary").textContent = reasoning?.summary || "AI reasoning unavailable";
  $("ai-reasoning").textContent = reasoning?.reasoning ||
    "The deterministic assessment remains available. AI reasoning was not returned.";
  $("ai-disclaimer").textContent =
    `Decision AI: ${decision.ai_reasoning_status || "not configured"} · Plan AI: ${data.plan_ai_reasoning_status || "not configured"}`;
  $("memory-info").textContent =
    `HISTORICAL MEMORY: ${decision.historical_context?.memory_used ? "RELEVANT EXPERIENCE FOUND" : "NO RELEVANT EXPERIENCE FOUND"} · EXECUTION AUTHORIZED: NO`;
}

$("request-btn").addEventListener("click", async () => {
  try {
    const filename = $("filename").value.trim();
    const content = $("file-content").value;
    if (!filename || !content.trim()) throw new Error("Enter a filename and file content.");
    const data = await api("/api/actions", {
      method: "POST",
      body: JSON.stringify({filename, content})
    });
    pendingRequest = data.request_id;
    $("pending-action").classList.remove("hidden");
    $("pending-description").textContent =
      `Create ${filename}. Request ID: ${pendingRequest}. Expires in ${data.expires_in_seconds} seconds.`;
    $("execution-result").textContent = "";
    setMessage("action-message", "Request recorded. No file has been created yet.");
    $("pending-action").scrollIntoView({behavior: "smooth", block: "center"});
    await refreshAudit();
  } catch (error) {
    setMessage("action-message", error.message, true);
  }
});

$("approve-btn").addEventListener("click", async () => {
  if (!pendingRequest) return;
  const approver_id = $("approver-id").value.trim();
  if (!approver_id) {
    setMessage("execution-result", "Enter an approver identification.", true);
    return;
  }
  try {
    $("approve-btn").disabled = true;
    const data = await api(`/api/actions/${pendingRequest}/approve`, {
      method: "POST",
      body: JSON.stringify({approver_id})
    });
    setMessage("execution-result",
      `Execution result: ${data.result.status.toUpperCase()}. The operation was ${data.result.success ? "successfully verified." : "not verified."}`,
      !data.result.success);
    pendingRequest = null;
    $("pending-action").classList.add("hidden");
    await refreshAudit();
  } catch (error) {
    setMessage("execution-result", error.message, true);
  } finally {
    $("approve-btn").disabled = false;
  }
});

$("reject-btn").addEventListener("click", async () => {
  if (!pendingRequest) return;
  try {
    const data = await api(`/api/actions/${pendingRequest}/reject`, {method: "POST"});
    setMessage("execution-result", data.success ?
      "Action rejected. No file was created." : "Rejection failed.", !data.success);
    pendingRequest = null;
    $("pending-action").classList.add("hidden");
    await refreshAudit();
  } catch (error) {
    setMessage("execution-result", error.message, true);
  }
});

async function refreshAudit() {
  try {
    const data = await api("/api/audit");
    $("audit-status").textContent = data.chain_valid ? "VERIFIED" : "WARNING";
    $("audit-status").className = data.chain_valid ? "green" : "";
    $("audit-list").replaceChildren();

    if (!data.entries.length) {
      const empty = document.createElement("p");
      empty.className = "muted";
      empty.textContent = "No audit events recorded yet.";
      $("audit-list").append(empty);
      return;
    }

    [...data.entries].reverse().forEach(entry => {
      const row = document.createElement("div");
      row.className = "audit-entry";
      const detail = document.createElement("div");
      const title = document.createElement("strong");
      title.textContent = `${entry.tool || "SYSTEM"} · ${entry.filename || "—"}`;
      const meta = document.createElement("small");
      meta.textContent = entry.timestamp || entry.created_at || "Recorded event";
      detail.append(title, meta);
      const status = document.createElement("span");
      status.className = "audit-status";
      status.textContent = String(entry.status || "RECORDED").toUpperCase();
      row.append(detail, status);
      $("audit-list").append(row);
    });
  } catch {
    $("audit-status").textContent = "UNAVAILABLE";
  }
}

$("refresh-audit").addEventListener("click", refreshAudit);
refreshHealth();
