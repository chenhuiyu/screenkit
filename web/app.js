/* ScreenKit demo UI — thin client over the MCP tools. */

const $ = (s) => document.querySelector(s);
let screenId = null;
let busy = false;

async function api(path, opts) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  return res.json();
}

function addMsg(who, text, cls) {
  const div = document.createElement("div");
  div.className = "msg " + (cls || "");
  const w = document.createElement("span");
  w.className = "who";
  w.textContent = who;
  div.appendChild(w);
  div.appendChild(document.createTextNode(text));
  $("#chat").appendChild(div);
  $("#chat").scrollTop = $("#chat").scrollHeight;
}

function setStatus(t) { $("#status").textContent = t || ""; }

async function refreshLog() {
  const data = await api("/api/tool-log");
  const ol = $("#tool-log");
  ol.innerHTML = "";
  (data.tool_calls || []).slice().reverse().forEach((c) => {
    const li = document.createElement("li");
    const code = document.createElement("code");
    code.textContent = c.tool;
    li.appendChild(code);
    li.appendChild(document.createTextNode(
      ` ${c.ms}ms ${c.ok ? "ok" : "ERROR"} ${JSON.stringify(c.arguments).slice(0, 80)}`));
    ol.appendChild(li);
  });
}

function renderSummary(summary) {
  const el = $("#summary");
  const rec = summary.recommendation;
  const recCls = rec === "Strong yes" ? "strong" : rec === "Yes" ? "yes" : "no";
  let html = `<p><span class="score-big">${summary.overall_score} / 5</span>
    <span class="rec ${recCls}">${rec}</span></p>
    <p class="muted small">Candidate: ${summary.candidate_name} · Role: ${summary.role_title}
    · Scored by: ${summary.scored_by}</p>`;
  for (const [id, d] of Object.entries(summary.dimension_scores)) {
    html += `<div class="dim"><b>${d.name}</b> — ${d.score} / 5
      <div class="bar"><div style="width:${d.score * 20}%"></div></div></div>`;
  }
  html += `<p><b>Strengths:</b> ${summary.strengths.join("; ")}</p>
    <p><b>Risks:</b> ${summary.risks.join("; ")}</p>`;
  if (summary.next_step_questions) {
    html += `<p><b>Next-step questions for the human interviewer:</b></p><ol>${
      summary.next_step_questions.map((q) => `<li>${q}</li>`).join("")}</ol>`;
  }
  if (summary.note) html += `<p class="muted small">${summary.note}</p>`;
  el.innerHTML = html;
}

async function loadRoles() {
  const data = await api("/api/roles");
  const sel = $("#role-select");
  (data.roles || []).forEach((r) => {
    const o = document.createElement("option");
    o.value = r.id;
    o.textContent = `${r.title} — ${r.team}`;
    sel.appendChild(o);
  });
  const tools = await api("/api/tools");
  $("#tool-list").innerHTML = (tools.tools || []).map((t) =>
    `<li><code>${t.name}</code> — ${t.description}</li>`).join("");
}

async function startScreen() {
  if (busy) return;
  busy = true;
  setStatus("Starting screen (tool: start_screen)…");
  const data = await api("/api/screens", {
    method: "POST",
    body: JSON.stringify({
      candidate_name: $("#candidate-name").value || "Demo candidate",
      role_id: $("#role-select").value,
    }),
  });
  busy = false;
  if (data.error) { setStatus("Error: " + data.error); return; }
  screenId = data.screen_id;
  $("#chat").innerHTML = "";
  addMsg("Interviewer", `Screen started for ${data.candidate_name} — ${data.role_title}.`, "sys");
  addMsg("Interviewer", data.question.text, "q");
  $("#answer-input").disabled = false;
  $("#send-btn").disabled = false;
  $("#answer-input").focus();
  setStatus(`Question ${data.question_number} of ${data.total_questions} · screen ${screenId}`);
  refreshLog();
}

async function sendAnswer() {
  const input = $("#answer-input");
  const answer = input.value.trim();
  if (!answer || !screenId || busy) return;
  busy = true;
  input.value = "";
  addMsg("Candidate", answer, "a");
  setStatus("Recording answer (tool: submit_answer)…");
  const data = await api(`/api/screens/${screenId}/answers`, {
    method: "POST", body: JSON.stringify({ answer }),
  });
  busy = false;
  if (data.error) { setStatus("Error: " + data.error); return; }
  if (data.followup) {
    addMsg("Interviewer (follow-up)", data.followup.question, "followup");
    setStatus(`Follow-up — ${data.followup.reason || ""}`);
  } else if (data.status === "done") {
    addMsg("Interviewer", "That was the last question. Scoring the screen now…", "sys");
    $("#answer-input").disabled = true;
    $("#send-btn").disabled = true;
    await scoreScreen();
    return;
  } else if (data.question) {
    addMsg("Interviewer", data.question.text, "q");
    setStatus(`Question ${data.question_number} of ${data.total_questions}`);
  }
  refreshLog();
}

async function scoreScreen() {
  setStatus("Scoring (tool: score_screen)…");
  const data = await api(`/api/screens/${screenId}/score`, { method: "POST", body: "{}" });
  if (data.error) { setStatus("Error: " + data.error); return; }
  renderSummary(data.summary);
  addMsg("Interviewer", `Done. Overall ${data.summary.overall_score}/5 — ${data.summary.recommendation}.`, "sys");
  setStatus("Screen scored.");
  refreshLog();
}

async function runDemo(persona) {
  if (busy) return;
  busy = true;
  $("#chat").innerHTML = "";
  addMsg("System", `Running one-click demo (${persona} persona) — the agent drives the whole screen through MCP tools.`, "sys");
  setStatus("Running demo screen… (5 answers + scoring, ~30–60s)");
  const data = await api("/api/demo/run", {
    method: "POST",
    body: JSON.stringify({ persona, role_id: $("#role-select").value }),
  });
  busy = false;
  if (data.error) { setStatus("Error: " + data.error); return; }
  screenId = data.screen_id;
  const questions = [];
  (data.transcript || []).forEach((step, i) => {
    const res = step.tool_result || {};
    if (res.recorded) questions.push(res.recorded);
    addMsg("Candidate", step.answer, "a");
    if (res.followup) addMsg("Interviewer (follow-up)", res.followup.question, "followup");
    else if (res.question) addMsg("Interviewer", res.question.text, "q");
  });
  if (data.scored && data.scored.summary) {
    renderSummary(data.scored.summary);
    addMsg("Interviewer", `Done. Overall ${data.scored.summary.overall_score}/5 — ${data.scored.summary.recommendation}.`, "sys");
    setStatus(`Demo complete — ${persona} persona scored ${data.scored.summary.overall_score}/5 (${data.scored.summary.recommendation}).`);
  } else {
    setStatus("Demo finished but no summary came back: " + JSON.stringify(data.scored || {}).slice(0, 200));
  }
  refreshLog();
}

$("#start-btn").addEventListener("click", startScreen);
$("#send-btn").addEventListener("click", sendAnswer);
$("#answer-input").addEventListener("keydown", (e) => {
  if (e.key === "Enter") sendAnswer();
});
document.querySelectorAll("[data-persona]").forEach((b) =>
  b.addEventListener("click", () => runDemo(b.dataset.persona)));
$("#refresh-log").addEventListener("click", refreshLog);

loadRoles();
refreshLog();
