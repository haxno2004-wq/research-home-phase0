/* Researca Command Center — live operational dashboard.
   Reads /api/admin/command-center/snapshot; writes only audited owner decisions
   and the allowlisted handoff validation. No framework, no remote assets. */
"use strict";

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[ch]));
}

function fmtDate(value) {
  if (!value) return "Unavailable";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Unavailable";
  return date.toLocaleString(undefined, {
    day: "2-digit", month: "short", year: "numeric",
    hour: "2-digit", minute: "2-digit",
  });
}

function fmtRelative(value) {
  if (!value) return "Unavailable";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Unavailable";
  const seconds = Math.round((Date.now() - date.getTime()) / 1000);
  if (seconds < -30) {
    const ahead = Math.abs(seconds);
    if (ahead < 3600) return `in ${Math.round(ahead / 60)}m`;
    if (ahead < 86400) return `in ${Math.round(ahead / 3600)}h`;
    return `in ${Math.round(ahead / 86400)}d`;
  }
  if (seconds < 45) return "just now";
  if (seconds < 3600) return `${Math.round(seconds / 60)}m ago`;
  if (seconds < 86400) return `${Math.round(seconds / 3600)}h ago`;
  return `${Math.round(seconds / 86400)}d ago`;
}

function fmtBytes(value) {
  const number = Number(value);
  if (!Number.isFinite(number) || number < 0) return "Unavailable";
  if (number < 1024) return `${number} B`;
  if (number < 1024 * 1024) return `${(number / 1024).toFixed(1)} KB`;
  return `${(number / (1024 * 1024)).toFixed(1)} MB`;
}

function fmtUptime(seconds) {
  const total = Number(seconds);
  if (!Number.isFinite(total) || total < 0) return "Unavailable";
  const days = Math.floor(total / 86400);
  const hours = Math.floor((total % 86400) / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  if (days) return `${days}d ${hours}h`;
  if (hours) return `${hours}h ${minutes}m`;
  return `${minutes}m`;
}

function titleCase(value) {
  return String(value || "").toLowerCase().replace(/[_-]/g, " ")
    .replace(/\b\w/g, (ch) => ch.toUpperCase());
}

function badge(text, tone = "is-muted") {
  return `<span class="cc-badge ${tone}">${esc(text)}</span>`;
}

const TASK_TONES = {
  APPROVED: "is-ok", FAILED: "is-bad", BLOCKED: "is-bad",
  NEEDS_REVISION: "is-warn", CANCELLED: "is-muted",
  IN_PROGRESS: "is-info", REVIEW: "is-info", VERIFICATION: "is-info",
  PLANNED: "is-muted", ASSIGNED: "is-muted",
};

const AGENT_TONES = {
  working: "is-info", reviewing: "is-info", verifying: "is-info",
  watching: "is-ok", running: "is-ok", online: "is-ok",
  stale: "is-warn", idle: "is-muted", inactive: "is-muted",
  offline: "is-bad", unknown: "is-muted",
};

const REVIEW_TONES = {
  approved: "is-ok", "workflow-approved": "is-brand", "in-review": "is-info",
  "needs-revision": "is-warn", failed: "is-bad", blocked: "is-bad",
  unlinked: "is-muted",
};

const CHECK_TONES = { pass: "is-ok", fail: "is-bad", error: "is-bad", unavailable: "is-muted" };

function taskBadge(status) {
  return badge(status || "UNKNOWN", TASK_TONES[status] || "is-muted");
}
function priorityBadge(value) {
  const tone = value === "P0" ? "is-bad" : value === "P1" ? "is-warn"
    : value === "P2" ? "is-info" : "is-muted";
  return value ? badge(value, tone) : badge("No priority", "is-muted");
}
function ownerBadge(value) {
  if (value === "GRANTED") return badge("Owner granted", "is-ok");
  if (value === "REJECTED") return badge("Owner rejected", "is-bad");
  return badge("Owner pending", "is-warn");
}
function reviewBadge(value) {
  return badge(value || "unlinked", REVIEW_TONES[value] || "is-muted");
}
function checkBadge(value) {
  return badge(value || "unavailable", CHECK_TONES[value] || "is-muted");
}

function emptyState(message) {
  return `<div class="cc-empty">${message}</div>`;
}

function safeDetail(detail) {
  try {
    const text = JSON.stringify(detail ?? {}, null, 2);
    return text && text !== "{}" ? text : "";
  } catch {
    return "";
  }
}

/* ------------------------------------------------------------------ */
/* state                                                              */
/* ------------------------------------------------------------------ */

const CC = {
  snapshot: null,
  section: "overview",
  taskView: localStorage.getItem("rh_cc_task_view") || "board",
  filters: {
    taskQuery: "", taskStatus: "", taskPriority: "",
    activityQuery: "", activitySeverity: "",
  },
  liveState: "connecting",
  pollTimer: null,
  eventSource: null,
  loading: false,
  pendingLoad: false,
  deferred: false,
  lastLoaded: 0,
  toastTimer: null,
};

const SECTIONS = ["overview", "agents", "tasks", "workflow", "activity",
                  "deliverables", "qa", "approvals", "settings"];

const RENDERERS = {
  overview: renderOverview,
  agents: renderAgents,
  tasks: renderTasks,
  workflow: renderWorkflow,
  activity: renderActivity,
  deliverables: renderDeliverables,
  qa: renderQa,
  approvals: renderApprovals,
  settings: renderSettings,
};

/* ------------------------------------------------------------------ */
/* transport                                                          */
/* ------------------------------------------------------------------ */

function csrfToken() {
  const match = document.cookie.match(/(?:^|;\s*)rh_csrf=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : "";
}

async function api(path, options = {}) {
  const init = { credentials: "same-origin", ...options };
  init.headers = { Accept: "application/json", ...(options.headers || {}) };
  if (init.body && typeof init.body !== "string") {
    init.headers["Content-Type"] = "application/json";
    init.body = JSON.stringify(init.body);
  }
  const method = String(init.method || "GET").toUpperCase();
  if (method !== "GET" && method !== "HEAD") {
    const token = csrfToken();
    if (token) init.headers["X-CSRF-Token"] = token;
  }
  const response = await fetch(path, init);
  if (response.status === 401) {
    window.location.assign("/");
    throw new Error("Session expired");
  }
  let payload = {};
  try {
    payload = await response.json();
  } catch {
    payload = {};
  }
  if (!response.ok) {
    const detail = typeof payload.detail === "string" ? payload.detail
      : `Request failed (${response.status})`;
    throw new Error(detail);
  }
  return payload;
}

/* ------------------------------------------------------------------ */
/* theme / chrome                                                     */
/* ------------------------------------------------------------------ */

function applyTheme(theme) {
  const next = theme === "dark" ? "dark" : "light";
  document.documentElement.dataset.theme = next;
  localStorage.setItem("rh_theme", next);
  $("#ccThemeIcon").textContent = next === "dark" ? "☀" : "☾";
  $("#ccTheme").title = next === "dark" ? "Switch to light theme" : "Switch to dark theme";
  $("#ccTheme").setAttribute("aria-label", $("#ccTheme").title);
}

function setLive(state, text) {
  CC.liveState = state;
  const node = $("#ccLive");
  if (!node) return;
  node.dataset.state = state;
  $("#ccLiveText").textContent = text || state;
}

function updateChrome() {
  const snapshot = CC.snapshot;
  const viewer = snapshot?.meta?.viewer || {};
  $("#ccUser").textContent = viewer.display_name || viewer.username || "Administrator";
  $("#ccUser").title = viewer.username ? `@${viewer.username}` : "Signed-in administrator";
  if (snapshot) {
    $("#ccUpdated").innerHTML = `Updated <b>${esc(fmtDate(snapshot.meta.generated_at))}</b> · ${esc(fmtRelative(snapshot.meta.generated_at))}`;
    $("#ccFooterBuild").textContent = `v${snapshot.settings?.backend?.version || "Unavailable"} · ${snapshot.deliverables?.git?.head || "no git head"}`;
  }
  const overview = snapshot?.overview;
  const nav = {
    ccNavTasks: overview ? `${overview.tasks.approved}/${overview.tasks.total}` : "—",
    ccNavAgents: overview ? `${overview.agents.active}/${overview.agents.total}` : "—",
    ccNavTaskCount: overview ? String(overview.tasks.total) : "—",
    ccNavActive: overview ? String(overview.tasks.active) : "—",
    ccNavEvents: snapshot ? String(snapshot.activity.length) : "—",
    ccNavDeliverables: snapshot ? String(snapshot.deliverables.counts.total) : "—",
    ccNavChecks: snapshot ? String(snapshot.qa.checks.length) : "—",
    ccNavApprovals: snapshot ? String(snapshot.approvals.pending_count) : "—",
  };
  Object.entries(nav).forEach(([id, value]) => {
    const node = document.getElementById(id);
    if (node) node.textContent = value;
  });
  const approvals = $("#ccNavApprovals");
  if (approvals) {
    approvals.style.color = snapshot?.approvals?.pending_count ? "var(--warn)" : "";
    approvals.style.borderColor = snapshot?.approvals?.pending_count ? "var(--warn)" : "";
  }
}

/* ------------------------------------------------------------------ */
/* sections: overview                                                 */
/* ------------------------------------------------------------------ */

function renderOverview() {
  updateChrome();
  const snapshot = CC.snapshot;
  if (!snapshot) {
    ["ccKpis", "ccHealth", "ccFlowMini", "ccRecent", "ccAttention"].forEach((id) => {
      $(`#${id}`).innerHTML = emptyState("Loading operational data…");
    });
    return;
  }
  if (!snapshot.meta.source_available) {
    $("#ccBanner").classList.remove("hidden");
    $("#ccBanner").textContent =
      "The handoff task registry is unavailable at .handoff/tasks. Start the orchestrator to create task contracts.";
  } else {
    $("#ccBanner").classList.add("hidden");
  }
  renderKpis(snapshot);
  renderHealth(snapshot);
  renderFlowMini(snapshot);
  renderRecent(snapshot);
  renderAttention(snapshot);
}

function renderKpis(snapshot) {
  const { agents, tasks, health } = snapshot.overview;
  const cards = [
    {
      label: "Agents active", value: `${agents.active}<small> / ${agents.total}</small>`,
      sub: `${agents.with_heartbeat} heartbeat${agents.with_heartbeat === 1 ? "" : "s"} recorded · ${agents.without_heartbeat} task-derived`,
      tone: agents.active ? "is-ok" : "",
    },
    {
      label: "Tasks approved", value: `${tasks.approved}<small> / ${tasks.total}</small>`,
      sub: `${tasks.completion_pct}% complete · ${tasks.active} active`,
      tone: tasks.approved === tasks.total && tasks.total ? "is-ok" : "is-warn",
    },
    {
      label: "Owner decisions", value: `${tasks.pending_owner}`, sub: `${tasks.owner_granted} granted · ${snapshot.approvals.rejected} rejected`,
      tone: tasks.pending_owner ? "is-warn" : "is-ok",
    },
    {
      label: "Exceptions", value: `${tasks.exceptions}`, sub: "blocked, failed or in revision",
      tone: tasks.exceptions ? "is-bad" : "is-ok",
    },
  ];
  $("#ccKpis").innerHTML = cards.map((card) => `
    <div class="cc-kpi ${card.tone}">
      <div class="cc-kpi-label"><span>${esc(card.label)}</span>${card.tone === "is-warn" ? badge("attention", "is-warn") : ""}</div>
      <div class="cc-kpi-value">${card.value}</div>
      <div class="cc-kpi-sub">${esc(card.sub)}</div>
    </div>`).join("");
  const healthNode = $("#ccHealth");
  healthNode.dataset.health = health.label;
}

function renderHealth(snapshot) {
  const { health } = snapshot.overview;
  if (!snapshot.tasks.length) {
    $("#ccHealth").innerHTML = `<h3>Project health</h3>${emptyState("No task contracts recorded. Health cannot be derived.")}`;
    return;
  }
  const tone = health.score >= 90 ? "" : health.score >= 70 ? "is-warn" : "is-bad";
  const meterTone = health.score >= 90 ? "" : health.score >= 70 ? "is-warn" : "is-bad";
  $("#ccHealth").innerHTML = `
    <h3>Project health</h3>
    <div class="cc-health">
      <div class="cc-health-score"><b>${esc(health.score)}</b><span>${esc(health.label)}</span></div>
      <div class="cc-health-body">
        <div class="cc-meter ${meterTone}" role="img" aria-label="Health score ${esc(health.score)} out of 100"><span style="width:${Math.max(0, Math.min(100, Number(health.score) || 0))}%"></span></div>
        <ul>${health.basis.map((item) => `<li>${esc(item)}</li>`).join("")}</ul>
        <p class="cc-note">Derived from ${esc(health.derived_from)}. Not a test verdict.</p>
      </div>
    </div>`;
}

function renderFlowMini(snapshot) {
  const stages = snapshot.workflow.stages || [];
  if (!stages.length) {
    $("#ccFlowMini").innerHTML = `<h3>Workflow</h3>${emptyState("Workflow state is unavailable.")}`;
    return;
  }
  $("#ccFlowMini").innerHTML = `
    <h3>Workflow</h3>
    <div class="cc-flow-mini">
      ${stages.map((stage) => `<div><b>${esc(stage.count)}</b><span>${esc(stage.label)}</span></div>`).join("")}
    </div>
    <p class="cc-note">Counts come from the task registry; the flow is not animated progress.</p>`;
}

function renderRecent(snapshot) {
  const items = snapshot.overview.recent_activity || [];
  if (!items.length) {
    $("#ccRecent").innerHTML = `<h3>Recent activity</h3>${emptyState("No task or ledger events recorded.")}`;
    return;
  }
  $("#ccRecent").innerHTML = `
    <h3>Recent activity</h3>
    <ul class="cc-list">
      ${items.slice(0, 8).map((item) => `
        <li>
          <span class="cc-list-dot ${item.severity === "error" ? "bad" : item.severity === "warn" ? "warn" : ""}" aria-hidden="true"></span>
          <div class="cc-list-main">
            <b>${esc(titleCase(item.action || item.kind))}${item.task_id ? ` · <button class="cc-linkbtn" type="button" data-action="task-detail" data-id="${esc(item.task_id)}">${esc(item.task_id)}</button>` : ""}</b>
            <span>${esc(item.actor || "system")} · ${esc(item.message || "")}</span>
          </div>
          <span class="cc-list-time" title="${esc(fmtDate(item.at))}">${esc(fmtRelative(item.at))}</span>
        </li>`).join("")}
    </ul>`;
}

function renderAttention(snapshot) {
  const items = snapshot.overview.attention || [];
  if (!items.length) {
    $("#ccAttention").innerHTML = `<h3>Attention required</h3>${emptyState("No blocked, failed or revision tasks.")}`;
    return;
  }
  $("#ccAttention").innerHTML = `
    <h3>Attention required</h3>
    <ul class="cc-list">
      ${items.map((item) => `
        <li>
          <span class="cc-list-dot bad" aria-hidden="true"></span>
          <div class="cc-list-main">
            <b><button class="cc-linkbtn" type="button" data-action="task-detail" data-id="${esc(item.task_id)}">${esc(item.task_id)}</button> · ${esc(item.title)}</b>
            <span>${taskBadge(item.status)} ${priorityBadge(item.priority)} · updated ${esc(fmtRelative(item.updated_at))}</span>
          </div>
        </li>`).join("")}
    </ul>`;
}

/* ------------------------------------------------------------------ */
/* sections: agents                                                   */
/* ------------------------------------------------------------------ */

function renderAgents() {
  const snapshot = CC.snapshot;
  const container = $("#ccAgents");
  if (!snapshot) { container.innerHTML = emptyState("Loading agents…"); return; }
  const agents = snapshot.agents;
  const summary = snapshot.overview.agents;
  $("#ccAgentsMeta").textContent =
    `${summary.total} agents · ${summary.active} active · ${summary.with_heartbeat} with heartbeat`;
  if (!agents.length) {
    container.innerHTML = emptyState("No agents have been observed in the task registry or ops ledger.");
    return;
  }
  const rows = agents.map((agent) => {
    const history = agent.history?.length
      ? `<details><summary>${agent.history.length} recent action${agent.history.length === 1 ? "" : "s"}</summary>
           <ul class="cc-detail-list">${agent.history.map((item) => `
             <li><b>${esc(item.action)}</b> · ${esc(item.task_id || "no task")} · ${esc(fmtDate(item.at))}</li>`).join("")}
           </ul></details>`
      : `<span class="muted">No actions recorded</span>`;
    const current = agent.current_task_id
      ? `<button class="cc-linkbtn" type="button" data-action="task-detail" data-id="${esc(agent.current_task_id)}">${esc(agent.current_task_id)}</button>
         <span class="cc-sub">${esc(agent.current_task_title)} · ${esc(titleCase(agent.current_task_status))}</span>`
      : `<span class="muted">Unassigned</span>`;
    const heartbeat = agent.heartbeat_at
      ? `${esc(fmtDate(agent.heartbeat_at))}<span class="cc-sub">${esc(fmtRelative(agent.heartbeat_at))}</span>`
      : `<span class="muted" title="No runtime heartbeat has been recorded for this agent">Unavailable</span>`;
    const lastSeen = agent.last_observed_at
      ? `${esc(fmtDate(agent.last_observed_at))}<span class="cc-sub">${esc(fmtRelative(agent.last_observed_at))}</span>`
      : `<span class="muted">Unavailable</span>`;
    return `<tr>
      <td><b>${esc(agent.agent_id)}</b><span class="cc-sub">source: ${esc(agent.status_source)}</span></td>
      <td>${esc(agent.role)}</td>
      <td>${badge(agent.status, AGENT_TONES[agent.status] || "is-muted")}</td>
      <td>${current}</td>
      <td class="cc-nowrap">${heartbeat}</td>
      <td class="cc-nowrap">${lastSeen}</td>
      <td>${history}
        <button class="cc-linkbtn" type="button" data-action="filter-agent" data-agent="${esc(agent.agent_id)}">Activity</button>
      </td>
    </tr>`;
  }).join("");
  container.innerHTML = `
    <div class="cc-table-wrap">
      <table class="cc-table">
        <caption>Observed agent identities. Heartbeats are recorded only by running orchestrator processes.</caption>
        <thead><tr><th>Agent</th><th>Role</th><th>Status</th><th>Current task</th><th>Heartbeat</th><th>Last observed</th><th>Execution history</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>
    </div>
    <p class="cc-note"><b>Honesty note:</b> specialist agents are ephemeral sessions. Their rows are derived from task history. <b>Unavailable</b> means no heartbeat was written, not that the agent is idle.</p>`;
}

/* ------------------------------------------------------------------ */
/* sections: tasks                                                    */
/* ------------------------------------------------------------------ */

function filteredTasks() {
  const snapshot = CC.snapshot;
  if (!snapshot) return [];
  const query = CC.filters.taskQuery.trim().toLowerCase();
  return snapshot.tasks.filter((task) => {
    if (CC.filters.taskStatus && task.status !== CC.filters.taskStatus) return false;
    if (CC.filters.taskPriority && task.priority !== CC.filters.taskPriority) return false;
    if (!query) return true;
    const haystack = [
      task.task_id, task.title, task.assigned_agent, task.builder_agent,
      task.reviewer_agent, task.verifier_agent, task.owner_approval,
      (task.dependencies || []).join(" "),
    ].join(" ").toLowerCase();
    return haystack.includes(query);
  });
}

function renderTasks() {
  const snapshot = CC.snapshot;
  const container = $("#ccTasks");
  if (!snapshot) { container.innerHTML = emptyState("Loading tasks…"); return; }
  const tasks = filteredTasks();
  $("#ccTasksMeta").textContent =
    `Showing ${tasks.length} of ${snapshot.tasks.length} tasks · ${snapshot.overview.tasks.approved} approved`;
  const statusSelect = $("#ccTaskStatus");
  const statuses = Array.from(new Set(snapshot.tasks.map((task) => task.status))).sort();
  const currentStatus = statusSelect.value;
  statusSelect.innerHTML = `<option value="">All statuses</option>` +
    statuses.map((status) => `<option value="${esc(status)}">${esc(status)}</option>`).join("");
  statusSelect.value = statuses.includes(currentStatus) ? currentStatus : CC.filters.taskStatus;
  const search = $("#ccTaskSearch");
  if (document.activeElement !== search) search.value = CC.filters.taskQuery;
  const priority = $("#ccTaskPriority");
  if (document.activeElement !== priority) priority.value = CC.filters.taskPriority;
  $$("[data-task-view]").forEach((button) => {
    button.setAttribute("aria-pressed", String(button.dataset.taskView === CC.taskView));
  });
  if (!tasks.length) {
    container.innerHTML = emptyState(snapshot.tasks.length
      ? "No tasks match the current filters."
      : "No task contracts found under .handoff/tasks.");
    return;
  }
  container.innerHTML = CC.taskView === "table" ? taskTable(tasks) : taskBoard(tasks);
}

function taskCard(task) {
  return `<button class="cc-task-card" type="button" data-action="task-detail" data-id="${esc(task.task_id)}">
    <b>${esc(task.task_id)} · ${esc(task.title)}</b>
    <span>${esc(task.assigned_agent || "unassigned")} · updated ${esc(fmtRelative(task.updated_at))}</span>
    <span class="cc-badge-row">${priorityBadge(task.priority)}${ownerBadge(task.owner_approval)}</span>
  </button>`;
}

function taskBoard(tasks) {
  const columns = [
    { label: "Planned", statuses: ["PLANNED"] },
    { label: "Assigned", statuses: ["ASSIGNED"] },
    { label: "In progress", statuses: ["IN_PROGRESS"] },
    { label: "Review", statuses: ["REVIEW"] },
    { label: "Verification", statuses: ["VERIFICATION"] },
    { label: "Approved", statuses: ["APPROVED"] },
    { label: "Exceptions", statuses: ["NEEDS_REVISION", "BLOCKED", "FAILED", "CANCELLED"] },
  ];
  return `<div class="cc-kanban">${columns.map((column) => {
    const items = tasks.filter((task) => column.statuses.includes(task.status));
    return `<section class="cc-column" aria-label="${esc(column.label)} tasks">
      <div class="cc-column-head"><h3>${esc(column.label)}</h3><span>${items.length}</span></div>
      ${items.length ? items.map(taskCard).join("") : `<p class="cc-column-empty">None</p>`}
    </section>`;
  }).join("")}</div>
  <p class="cc-note">Board is read-only. Use <code>python scripts/agent_handoff.py</code> or the master agent for lifecycle changes.</p>`;
}

function taskTable(tasks) {
  const rows = tasks.map((task) => `<tr>
    <td class="cc-nowrap"><button class="cc-linkbtn" type="button" data-action="task-detail" data-id="${esc(task.task_id)}">${esc(task.task_id)}</button></td>
    <td><b>${esc(task.title)}</b><span class="cc-sub">${esc(task.objective ? task.objective.slice(0, 140) : "")}</span></td>
    <td>${taskBadge(task.status)}</td>
    <td>${priorityBadge(task.priority)}</td>
    <td>${esc(task.assigned_agent || "—")}</td>
    <td>${(task.dependencies || []).length ? task.dependencies.map(esc).join(", ") : "—"}</td>
    <td>${ownerBadge(task.owner_approval)}</td>
    <td class="cc-nowrap">${esc(fmtRelative(task.updated_at))}<span class="cc-sub">${esc(fmtDate(task.updated_at))}</span></td>
  </tr>`).join("");
  return `<div class="cc-table-wrap">
    <table class="cc-table">
      <caption>Task contract registry. All ${tasks.length} matching tasks shown.</caption>
      <thead><tr><th>ID</th><th>Task</th><th>Status</th><th>Priority</th><th>Agent</th><th>Dependencies</th><th>Owner</th><th>Updated</th></tr></thead>
      <tbody>${rows}</tbody>
    </table>
  </div>`;
}

/* ------------------------------------------------------------------ */
/* sections: workflow                                                 */
/* ------------------------------------------------------------------ */

function renderWorkflow() {
  const snapshot = CC.snapshot;
  const container = $("#ccWorkflow");
  if (!snapshot) { container.innerHTML = emptyState("Loading workflow…"); return; }
  const workflow = snapshot.workflow;
  $("#ccWorkflowMeta").textContent =
    `${workflow.stages.length} stages · ${workflow.exceptions} exception${workflow.exceptions === 1 ? "" : "s"}`;
  const nodes = workflow.stages.map((stage, index) => {
    let tone = "";
    if (stage.id === "integration" && stage.count) tone = "is-done";
    else if (stage.id === "master") tone = stage.status === "watching" ? "is-done" : "is-warn";
    else if (stage.count) tone = "is-active";
    const chips = stage.tasks?.length
      ? `<div class="cc-badge-row" style="margin-top:8px">${stage.tasks.map((task) =>
          `<button class="cc-badge is-muted" type="button" data-action="task-detail" data-id="${esc(task.task_id)}" title="${esc(task.title)}">${esc(task.task_id)}</button>`).join("")}</div>`
      : "";
    return `${index ? `<span class="cc-flow-arrow" aria-hidden="true">→</span>` : ""}
      <div class="cc-flow-node ${tone}">
        <h3>${esc(stage.label)}</h3>
        <div class="cc-flow-count">${esc(stage.count)}</div>
        <p>${esc(stage.metric)}</p>
        <p class="cc-flow-meta">${esc(stage.description)}</p>
        <p class="cc-flow-meta">${stage.last_at ? `Last: ${esc(fmtRelative(stage.last_at))}` : "Last: Unavailable"}</p>
        ${chips}
      </div>`;
  }).join("");
  const statusRows = Object.entries(workflow.counts).sort((a, b) => a[0].localeCompare(b[0]))
    .map(([status, count]) => `<tr><td>${taskBadge(status)}</td><td class="cc-num">${esc(count)}</td></tr>`).join("");
  const assignmentRows = workflow.assignment.length
    ? workflow.assignment.map((item) => `<tr>
        <td><b>${esc(item.agent_id)}</b><span class="cc-sub">${esc(item.role)}</span></td>
        <td>${badge(item.status, AGENT_TONES[item.status] || "is-muted")}</td>
        <td>${item.task_id
          ? `<button class="cc-linkbtn" type="button" data-action="task-detail" data-id="${esc(item.task_id)}">${esc(item.task_id)}</button><span class="cc-sub">${esc(item.task_title)}</span>`
          : `<span class="muted">Unassigned</span>`}</td>
      </tr>`).join("")
    : `<tr><td colspan="3" class="muted">No agent assignments recorded.</td></tr>`;
  container.innerHTML = `
    <div class="cc-card">
      <h3>Control path</h3>
      <div class="cc-flow">${nodes}</div>
      <p class="cc-note">Master Agent heartbeat: ${workflow.master_agent.heartbeat_at
        ? `${esc(fmtDate(workflow.master_agent.heartbeat_at))} (${esc(fmtRelative(workflow.master_agent.heartbeat_at))})`
        : "<b>Unavailable</b> — no running master agent has written a heartbeat"}.</p>
    </div>
    <div class="cc-split">
      <div class="cc-card">
        <h3>Status distribution</h3>
        <div class="cc-table-wrap"><table class="cc-table"><thead><tr><th>Status</th><th class="cc-num">Tasks</th></tr></thead><tbody>${statusRows}</tbody></table></div>
      </div>
      <div class="cc-card">
        <h3>Current assignments</h3>
        <div class="cc-table-wrap"><table class="cc-table"><thead><tr><th>Agent</th><th>Status</th><th>Task</th></tr></thead><tbody>${assignmentRows}</tbody></table></div>
      </div>
    </div>
    <p class="cc-note">Exception count includes blocked, failed and revision states. Approval requires independent verification evidence in the task contract.</p>`;
}

/* ------------------------------------------------------------------ */
/* sections: activity                                                 */
/* ------------------------------------------------------------------ */

function renderActivity() {
  const snapshot = CC.snapshot;
  const container = $("#ccActivity");
  if (!snapshot) { container.innerHTML = emptyState("Loading activity…"); return; }
  const query = CC.filters.activityQuery.trim().toLowerCase();
  const severity = CC.filters.activitySeverity;
  const items = snapshot.activity.filter((item) => {
    if (severity && item.severity !== severity) return false;
    if (!query) return true;
    return [item.actor, item.kind, item.action, item.task_id, item.task_title, item.message]
      .join(" ").toLowerCase().includes(query);
  });
  $("#ccActivityMeta").textContent =
    `Showing ${Math.min(items.length, 100)} of ${snapshot.activity.length} recorded events`;
  const search = $("#ccActivitySearch");
  if (document.activeElement !== search) search.value = CC.filters.activityQuery;
  const select = $("#ccActivitySeverity");
  if (document.activeElement !== select) select.value = CC.filters.activitySeverity;
  if (!items.length) {
    container.innerHTML = emptyState(snapshot.activity.length
      ? "No events match the current filters."
      : "No activity has been recorded yet.");
    return;
  }
  container.innerHTML = `<div class="cc-card">
    <ul class="cc-timeline">
      ${items.slice(0, 100).map((item) => {
        const detail = safeDetail(item.detail);
        return `<li class="sev-${esc(item.severity || "info")}">
          <time datetime="${esc(item.at)}">${esc(fmtDate(item.at))}<br>${esc(fmtRelative(item.at))}</time>
          <div>
            <b>${esc(titleCase(item.action || item.kind))}${item.task_id ? ` · <button class="cc-linkbtn" type="button" data-action="task-detail" data-id="${esc(item.task_id)}">${esc(item.task_id)}</button>` : ""}</b>
            <span>${esc(item.actor || "system")} · ${esc(item.message || "")}</span>
            ${detail ? `<details><summary>Details</summary><pre>${esc(detail)}</pre></details>` : ""}
          </div>
        </li>`;
      }).join("")}
    </ul>
    <p class="cc-note">Task-contract history and the ops ledger are merged. Duplicate observations in the same minute are collapsed.</p>
  </div>`;
}

/* ------------------------------------------------------------------ */
/* sections: deliverables                                             */
/* ------------------------------------------------------------------ */

function renderDeliverables() {
  const snapshot = CC.snapshot;
  const container = $("#ccDeliverables");
  if (!snapshot) { container.innerHTML = emptyState("Loading deliverables…"); return; }
  const data = snapshot.deliverables;
  const git = data.git;
  $("#ccDeliverablesMeta").textContent =
    `${data.counts.total} files · ${data.counts.linked} linked · ${data.counts.unlinked} unlinked`;
  const fileRows = data.files.length ? data.files.map((file) => `<tr>
    <td><b>${esc(file.name)}</b><span class="cc-sub"><code>${esc(file.path)}</code></span></td>
    <td>${esc(titleCase(file.area))}</td>
    <td>${file.task_id ? `<button class="cc-linkbtn" type="button" data-action="task-detail" data-id="${esc(file.task_id)}">${esc(file.task_id)}</button><span class="cc-sub">${esc(file.task_title)}</span>` : `<span class="muted">Unlinked</span>`}</td>
    <td>${reviewBadge(file.review_status)}</td>
    <td class="cc-num cc-nowrap">${esc(fmtBytes(file.size))}</td>
    <td class="cc-nowrap">${esc(fmtRelative(file.modified_at))}<span class="cc-sub">${esc(fmtDate(file.modified_at))}</span></td>
    <td class="cc-actions"><button class="cc-linkbtn" type="button" data-action="copy-path" data-path="${esc(file.path)}">Copy path</button></td>
  </tr>`).join("") : `<tr><td colspan="7" class="muted">No deliverable files found.</td></tr>`;
  const commits = git.available && git.commits.length
    ? git.commits.map((commit) => `<li>
        <div class="cc-list-main"><b>${esc(commit.subject)}</b><span><code>${esc(commit.sha)}</code> · ${esc(fmtDate(commit.at))}</span></div>
      </li>`).join("")
    : `<li><div class="cc-list-main"><b>Unavailable</b><span>Git metadata could not be read.</span></div></li>`;
  container.innerHTML = `
    <div class="cc-chip-row">
      ${badge(`${data.counts.total} files`, "is-info")}
      ${badge(`${data.counts.approved} approved`, "is-ok")}
      ${badge(`${data.counts.linked} task-linked`, "is-brand")}
      ${badge(`${data.counts.unlinked} unlinked`, "is-muted")}
    </div>
    <div class="cc-split">
      <div class="cc-card">
        <h3>Generated files &amp; reports</h3>
        <div class="cc-table-wrap">
          <table class="cc-table">
            <caption>Files on disk under .handoff/agents and outputs/resarca.</caption>
            <thead><tr><th>File</th><th>Area</th><th>Task</th><th>Review</th><th class="cc-num">Size</th><th>Modified</th><th></th></tr></thead>
            <tbody>${fileRows}</tbody>
          </table>
        </div>
        <p class="cc-note">Unlinked means no task ID appears in the filename or parent folder. It is not a verdict on the file.</p>
      </div>
      <div class="cc-card">
        <h3>Recent code changes</h3>
        <p class="muted small">Branch <code>${esc(git.branch || "Unavailable")}</code> · head <code>${esc(git.head || "Unavailable")}</code></p>
        <ul class="cc-list">${commits}</ul>
        ${git.available ? "" : emptyState("Git history is unavailable in this environment.")}
      </div>
    </div>`;
}

/* ------------------------------------------------------------------ */
/* sections: QA                                                       */
/* ------------------------------------------------------------------ */

function qaCard(label, name, latest) {
  const check = latest[name];
  if (!check) {
    return `<div class="cc-qa-card"><h3>${esc(label)}</h3>${checkBadge("unavailable")}<p class="cc-qa-summary">Not run — no result recorded.</p><p class="cc-qa-value">Run <code>python scripts/record_check.py</code>.</p></div>`;
  }
  return `<div class="cc-qa-card">
    <h3>${esc(label)}</h3>
    ${checkBadge(check.status)}
    <p class="cc-qa-summary">${esc(check.summary || "No summary")}</p>
    <p class="cc-qa-value">${esc(fmtDate(check.at))} · ${esc(fmtRelative(check.at))}<br>${esc(check.duration_ms)} ms · commit ${esc(check.commit_sha || "Unavailable")}</p>
  </div>`;
}

function renderQa() {
  const snapshot = CC.snapshot;
  const container = $("#ccQa");
  if (!snapshot) { container.innerHTML = emptyState("Loading QA results…"); return; }
  const qa = snapshot.qa;
  $("#ccQaMeta").textContent = qa.available
    ? `${qa.checks.length} recorded check${qa.checks.length === 1 ? "" : "s"}`
    : "No checks recorded";
  const latest = qa.latest_by_name || {};
  const rows = qa.checks.length ? qa.checks.map((check) => `<tr>
    <td class="cc-nowrap">${esc(fmtDate(check.at))}<span class="cc-sub">${esc(fmtRelative(check.at))}</span></td>
    <td><b>${esc(check.name)}</b><span class="cc-sub"><code>${esc(check.command || "Unavailable")}</code></span></td>
    <td>${checkBadge(check.status)}</td>
    <td>${esc(check.summary || "—")}</td>
    <td class="cc-num cc-nowrap">${esc(check.duration_ms)} ms</td>
    <td class="cc-nowrap"><code>${esc(check.commit_sha || "Unavailable")}</code></td>
  </tr>`).join("") : `<tr><td colspan="6" class="muted">No check results recorded yet.</td></tr>`;
  container.innerHTML = `
    <div class="cc-card">
      <h3>Latest verification state</h3>
      <div class="cc-qa-grid">
        ${qaCard("Test suite", "pytest", latest)}
        ${qaCard("App JS syntax", "js-syntax-app", latest)}
        ${qaCard("Command Center JS", "js-syntax-command-center", latest)}
        ${qaCard("Handoff validation", "handoff-validate", latest)}
      </div>
      <div class="cc-chip-row" style="margin-top:12px">
        ${badge("Python compile", "is-muted")}
        <span class="cc-chip"><b>${latest["py-compile"] ? esc(String(latest["py-compile"].status).toUpperCase()) : "UNAVAILABLE"}</b> · last compileall result</span>
        <button class="btn btn-mini" type="button" data-action="validate">Run handoff validation</button>
      </div>
      <p class="cc-note"><b>Allowlisted action only:</b> the button runs <code>python scripts/agent_handoff.py validate</code>. No arbitrary command execution is exposed.</p>
    </div>
    <div class="cc-card">
      <h3>Recorded checks</h3>
      <div class="cc-table-wrap">
        <table class="cc-table">
          <caption>Every row is a real executed command with its actual result.</caption>
          <thead><tr><th>When</th><th>Check</th><th>Status</th><th>Summary</th><th class="cc-num">Duration</th><th>Commit</th></tr></thead>
          <tbody>${rows}</tbody>
        </table>
      </div>
      <p class="cc-note">Record new results with <code>python scripts/record_check.py</code>. This dashboard never fabricates a pass or a test count.</p>
    </div>`;
}

/* ------------------------------------------------------------------ */
/* sections: approvals                                                */
/* ------------------------------------------------------------------ */

function renderApprovals() {
  const snapshot = CC.snapshot;
  const container = $("#ccApprovals");
  if (!snapshot) { container.innerHTML = emptyState("Loading approvals…"); return; }
  const approvals = snapshot.approvals;
  $("#ccApprovalsMeta").textContent =
    `${approvals.pending_count} pending · ${approvals.granted} granted · ${approvals.rejected} rejected`;
  const pendingRows = approvals.pending.length ? approvals.pending.map((task) => `<tr>
    <td><button class="cc-linkbtn" type="button" data-action="task-detail" data-id="${esc(task.task_id)}">${esc(task.task_id)}</button></td>
    <td><b>${esc(task.title)}</b><span class="cc-sub">${esc(task.approval_evidence || "No evidence path")}</span></td>
    <td>${priorityBadge(task.priority)}</td>
    <td>${esc(task.builder_agent || "—")}</td>
    <td class="cc-nowrap">${esc(fmtRelative(task.updated_at))}</td>
    <td class="cc-actions">
      <button class="btn btn-mini btn-primary" type="button" data-action="owner-grant" data-id="${esc(task.task_id)}" data-title="${esc(task.title)}">Grant</button>
      <button class="btn btn-mini" type="button" data-action="owner-reject" data-id="${esc(task.task_id)}" data-title="${esc(task.title)}">Reject</button>
    </td>
  </tr>`).join("") : `<tr><td colspan="6" class="muted">No owner decisions are waiting.</td></tr>`;
  const historyRows = approvals.history.length ? approvals.history.map((entry) => {
    const tone = entry.decision === "granted" ? "is-ok" : entry.decision === "rejected" ? "is-bad" : "is-info";
    return `<tr>
      <td class="cc-nowrap">${esc(fmtDate(entry.at))}<span class="cc-sub">${esc(fmtRelative(entry.at))}</span></td>
      <td><button class="cc-linkbtn" type="button" data-action="task-detail" data-id="${esc(entry.task_id)}">${esc(entry.task_id)}</button><span class="cc-sub">${esc(entry.title)}</span></td>
      <td>${badge(entry.decision, tone)}</td>
      <td>${esc(entry.actor || "—")}</td>
      <td>${esc(entry.note || "—")}</td>
    </tr>`;
  }).join("") : `<tr><td colspan="5" class="muted">No approval history recorded.</td></tr>`;
  container.innerHTML = `
    <div class="cc-card">
      <h3>Pending owner decisions <span class="muted small">(${approvals.pending_count})</span></h3>
      <div class="cc-table-wrap">
        <table class="cc-table">
          <caption>Only tasks in APPROVED state can receive an owner decision.</caption>
          <thead><tr><th>Task</th><th>Title / evidence</th><th>Priority</th><th>Builder</th><th>Updated</th><th>Decision</th></tr></thead>
          <tbody>${pendingRows}</tbody>
        </table>
      </div>
      <p class="cc-note">Grant/reject writes an entry to the task contract and the administrator audit log. It is CSRF-protected and cannot be undone silently.</p>
    </div>
    <div class="cc-card">
      <h3>Decision history</h3>
      <div class="cc-table-wrap">
        <table class="cc-table">
          <thead><tr><th>When</th><th>Task</th><th>Decision</th><th>Actor</th><th>Note</th></tr></thead>
          <tbody>${historyRows}</tbody>
        </table>
      </div>
    </div>`;
}

/* ------------------------------------------------------------------ */
/* sections: settings                                                 */
/* ------------------------------------------------------------------ */

function kvRows(rows) {
  return `<dl class="cc-kv">${rows.map(([key, value]) =>
    `<dt>${esc(key)}</dt><dd>${value}</dd>`).join("")}</dl>`;
}

function renderSettings() {
  const snapshot = CC.snapshot;
  const container = $("#ccSettings");
  if (!snapshot) { container.innerHTML = emptyState("Loading settings…"); return; }
  const s = snapshot.settings;
  const db = s.database;
  const orch = s.orchestrator;
  const flags = s.flags;
  const security = s.security;
  const uptime = fmtUptime(s.backend.uptime_seconds);
  $("#ccSettingsMeta").textContent = `v${s.backend.version} · ${s.backend.status}`;
  const opsRows = Object.entries(db.ops_rows || {})
    .map(([table, count]) => `<code>${esc(table)}</code>: ${esc(count)}`).join(" · ");
  container.innerHTML = `
    <div class="cc-settings-grid">
      <div class="cc-card"><h3>Backend</h3>${kvRows([
        ["Status", badge(s.backend.status, "is-ok")],
        ["Version", `<code>${esc(s.backend.version)}</code>`],
        ["Python", esc(s.backend.python)],
        ["Platform", esc(s.backend.platform)],
        ["Started", esc(fmtDate(s.backend.started_at))],
        ["Uptime", esc(uptime)],
      ])}</div>
      <div class="cc-card"><h3>Database</h3>${kvRows([
        ["File", `<code>${esc(db.file)}</code>`],
        ["Reachable", db.reachable ? badge("yes", "is-ok") : badge("no", "is-bad")],
        ["Size", esc(fmtBytes(db.size_bytes))],
        ["Tables", esc(db.tables)],
        ["Journal mode", `<code>${esc(db.journal_mode || "Unavailable")}</code>`],
        ["Ops rows", `<span class="cc-code">${opsRows || "Unavailable"}</span>`],
        ["Error", esc(db.error || "None")],
      ])}</div>
      <div class="cc-card"><h3>Orchestrator</h3>${kvRows([
        ["Task directory", `<code>${esc(orch.task_directory)}</code>`],
        ["Directory exists", orch.task_directory_exists ? badge("yes", "is-ok") : badge("no", "is-bad")],
        ["Task files", esc(orch.task_files)],
        ["Master status", badge(orch.master_status, AGENT_TONES[orch.master_status] || "is-muted")],
        ["Heartbeat", orch.master_heartbeat_at ? `${esc(fmtDate(orch.master_heartbeat_at))} (${esc(fmtRelative(orch.master_heartbeat_at))})` : "<b>Unavailable</b>"],
        ["Current task", esc(orch.master_current_task || "—")],
        ["Watch interval", `${esc(orch.watch_interval_seconds)} s`],
      ])}</div>
      <div class="cc-card"><h3>Connection</h3>${kvRows([
        ["Mode", esc(s.connection.mode)],
        ["Live state", badge(CC.liveState, CC.liveState === "live" ? "is-ok" : CC.liveState === "polling" ? "is-warn" : "is-muted")],
        ["SSE", `<code>${esc(s.connection.sse_endpoint)}</code>`],
        ["Poll fallback", `${esc(s.connection.poll_seconds)} s`],
        ["Snapshot", `<code>${esc(s.connection.snapshot_endpoint)}</code>`],
        ["Last load", CC.lastLoaded ? esc(fmtDate(new Date(CC.lastLoaded).toISOString())) : "Unavailable"],
      ])}</div>
      <div class="cc-card"><h3>Feature flags</h3>${kvRows([
        ["Payment mode", badge(flags.payment_mode, flags.payment_mode === "live" ? "is-warn" : "is-ok")],
        ["Paid mode (ORCID guard)", flags.paid_mode ? badge("on", "is-warn") : badge("off", "is-muted")],
        ["Trust proxy", flags.trust_proxy ? badge("on", "is-warn") : badge("off", "is-muted")],
        ["Razorpay credentials", flags.razorpay_configured ? badge("configured", "is-ok") : badge("not configured", "is-muted")],
        ["Cashfree credentials", flags.cashfree_configured ? badge("configured", "is-ok") : badge("not configured", "is-muted")],
        ["OpenAlex key", flags.openalex_configured ? badge("configured", "is-ok") : badge("not configured", "is-muted")],
      ])}<p class="cc-note">Only booleans are returned. Secret values never leave the server.</p></div>
      <div class="cc-card"><h3>Security posture</h3>${kvRows([
        ["Admin only", security.admin_only ? badge("yes", "is-ok") : badge("no", "is-bad")],
        ["CSRF on actions", security.csrf_on_actions ? badge("yes", "is-ok") : badge("no", "is-bad")],
        ["Audit logging", security.audit_logging ? badge("yes", "is-ok") : badge("no", "is-bad")],
        ["Secret values exposed", security.secret_values_exposed ? badge("yes", "is-bad") : badge("no", "is-ok")],
        ["Commands", esc(security.command_execution)],
      ])}</div>
    </div>
    <p class="cc-note">Database path is shown as a file name only. The dashboard never returns manuscript content, credentials or unrestricted shell access.</p>`;
}

/* ------------------------------------------------------------------ */
/* section routing / rendering                                        */
/* ------------------------------------------------------------------ */

function sectionFromHash() {
  const value = (location.hash || "").replace(/^#\/?/, "").split("/")[0];
  return SECTIONS.includes(value) ? value : "overview";
}

function showSection(name, { focus = false } = {}) {
  const section = SECTIONS.includes(name) ? name : "overview";
  CC.section = section;
  $$(".cc-section").forEach((node) => {
    node.hidden = node.dataset.section !== section;
  });
  $$("#ccNav a").forEach((link) => {
    const active = link.dataset.section === section;
    link.classList.toggle("active", active);
    if (active) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });
  if (location.hash.replace(/^#\/?/, "") !== section) {
    history.replaceState(null, "", `#${section}`);
  }
  renderSection(section, true);
  if (focus) {
    const heading = $(`#section-${section} h1`);
    heading?.focus({ preventScroll: false });
  }
}

function inputIsFocused() {
  const active = document.activeElement;
  return Boolean(active && active.matches("input, textarea, select")
    && active.closest(".cc-section"));
}

function renderSection(name, force = false) {
  if (inputIsFocused() && !force) {
    CC.deferred = true;
    return;
  }
  const renderer = RENDERERS[name];
  if (renderer) renderer();
  CC.deferred = false;
}

function renderAll() {
  updateChrome();
  renderOverview();
  if (CC.section !== "overview") renderSection(CC.section, false);
}

/* ------------------------------------------------------------------ */
/* loading / live updates                                             */
/* ------------------------------------------------------------------ */

function showBanner(message) {
  const banner = $("#ccBanner");
  if (!message) {
    banner.textContent = "";
    banner.classList.add("hidden");
    return;
  }
  banner.textContent = message;
  banner.classList.remove("hidden");
}

function renderLoading() {
  ["ccAgents", "ccTasks", "ccWorkflow", "ccActivity", "ccDeliverables",
   "ccQa", "ccApprovals", "ccSettings"].forEach((id) => {
    const node = document.getElementById(id);
    if (node) node.innerHTML = emptyState("Loading operational data…");
  });
}

async function load({ silent = false } = {}) {
  if (CC.loading) { CC.pendingLoad = true; return; }
  CC.loading = true;
  try {
    const snapshot = await api("/api/admin/command-center/snapshot?limit=150");
    CC.snapshot = snapshot;
    CC.lastLoaded = Date.now();
    showBanner("");
    renderAll();
    if (CC.liveState === "error" || CC.liveState === "connecting") setLive("polling", "Polling");
  } catch (error) {
    if (!silent) showBanner(`Command Center data unavailable: ${error.message}`);
    if (!CC.snapshot) {
      setLive("error", "Disconnected");
      ["ccAgents", "ccTasks", "ccWorkflow", "ccActivity", "ccDeliverables",
       "ccQa", "ccApprovals", "ccSettings"].forEach((id) => {
        const node = document.getElementById(id);
        if (node) node.innerHTML = emptyState("Operational data is unavailable. Refresh to retry.");
      });
    }
  } finally {
    CC.loading = false;
    if (CC.pendingLoad) {
      CC.pendingLoad = false;
      load({ silent: true });
    }
  }
}

function startPolling() {
  if (CC.pollTimer) return;
  CC.pollTimer = window.setInterval(() => load({ silent: true }), 5000);
}

function stopPolling() {
  if (!CC.pollTimer) return;
  window.clearInterval(CC.pollTimer);
  CC.pollTimer = null;
}

function connectLive() {
  if (!("EventSource" in window)) {
    setLive("polling", "Polling");
    startPolling();
    return;
  }
  try {
    const source = new EventSource("/api/admin/command-center/stream");
    CC.eventSource = source;
    source.addEventListener("ready", () => {
      setLive("live", "Live");
      stopPolling();
    });
    source.addEventListener("change", () => load({ silent: true }));
    source.onopen = () => {
      setLive("live", "Live");
      stopPolling();
    };
    source.onerror = () => {
      setLive("polling", "Polling");
      startPolling();
    };
  } catch {
    setLive("polling", "Polling");
    startPolling();
  }
}

/* ------------------------------------------------------------------ */
/* dialogs / actions                                                  */
/* ------------------------------------------------------------------ */

function showDialog({ title, body, actions = [] }) {
  const dialog = $("#ccDialog");
  $("#ccDialogTitle").textContent = title;
  $("#ccDialogBody").innerHTML = body;
  $("#ccDialogActions").innerHTML = actions.map((action) => {
    if (action.decision) {
      return `<button class="btn ${action.primary ? "btn-primary" : ""}" type="button" data-decision="${esc(action.decision)}" data-id="${esc(action.id || "")}">${esc(action.label)}</button>`;
    }
    return `<button class="btn ${action.primary ? "btn-primary" : ""}" type="button" data-action="${esc(action.action || "close-dialog")}">${esc(action.label)}</button>`;
  }).join("");
  if (!dialog.open) dialog.showModal();
  const focusTarget = $("#ccDialogBody textarea, #ccDialogBody button, #ccDialogActions button");
  focusTarget?.focus();
}

function closeDialog() {
  const dialog = $("#ccDialog");
  if (dialog.open) dialog.close();
}

function toast(message, kind = "") {
  const node = $("#ccToast");
  node.textContent = message;
  node.className = `cc-toast show ${kind === "ok" ? "is-ok" : kind === "err" ? "is-err" : ""}`.trim();
  window.clearTimeout(CC.toastTimer);
  CC.toastTimer = window.setTimeout(() => {
    node.className = "cc-toast";
  }, 4600);
}

function findTask(taskId) {
  return (CC.snapshot?.tasks || []).find((task) => task.task_id === taskId);
}

function openTaskDetail(taskId) {
  const task = findTask(taskId);
  if (!task) {
    toast(`${taskId} is not in the current snapshot`, "err");
    return;
  }
  const history = task.history?.length ? task.history.slice().reverse().map((entry) => `
    <li><b>${esc(entry.action)}</b> · ${esc(entry.by || "system")} · ${esc(fmtDate(entry.at))}
      ${entry.from || entry.to ? `<span class="cc-sub">${esc(entry.from || "—")} → ${esc(entry.to || "—")}</span>` : ""}
    </li>`).join("") : `<li>No history recorded.</li>`;
  const criteria = task.acceptance_criteria?.length
    ? `<ul class="cc-detail-list">${task.acceptance_criteria.map((item) => `<li>${esc(item)}</li>`).join("")}</ul>`
    : `<span class="muted">Unavailable</span>`;
  const tests = task.test_requirements?.length
    ? `<ul class="cc-detail-list">${task.test_requirements.map((item) => `<li>${esc(item)}</li>`).join("")}</ul>`
    : `<span class="muted">Unavailable</span>`;
  showDialog({
    title: `${task.task_id} · ${task.title}`,
    body: `
      <dl class="cc-detail-grid">
        <dt>Status</dt><dd>${taskBadge(task.status)} ${priorityBadge(task.priority)} ${ownerBadge(task.owner_approval)}</dd>
        <dt>Objective</dt><dd>${esc(task.objective || "Unavailable")}</dd>
        <dt>Assigned agent</dt><dd>${esc(task.assigned_agent || "—")}</dd>
        <dt>Builder / reviewer / verifier</dt><dd>${esc(task.builder_agent || "—")} / ${esc(task.reviewer_agent || "—")} / ${esc(task.verifier_agent || "—")}</dd>
        <dt>Dependencies</dt><dd>${(task.dependencies || []).length ? task.dependencies.map(esc).join(", ") : "—"}</dd>
        <dt>Verification passed</dt><dd>${task.verification_passed ? badge("yes", "is-ok") : badge("no", "is-warn")}</dd>
        <dt>Approver</dt><dd>${esc(task.approver || "—")}</dd>
        <dt>Approval evidence</dt><dd><code>${esc(task.approval_evidence || "Unavailable")}</code></dd>
        <dt>Builder report</dt><dd><code>${esc(task.builder_report || "Unavailable")}</code></dd>
        <dt>Created / updated</dt><dd>${esc(fmtDate(task.created_at))} · ${esc(fmtDate(task.updated_at))}</dd>
      </dl>
      <h3>Acceptance criteria</h3>${criteria}
      <h3>Test requirements</h3>${tests}
      <h3>History <span class="muted small">(${task.history_count})</span></h3>
      <ul class="cc-detail-list">${history}</ul>`,
    actions: [{ label: "Close", action: "close-dialog", primary: true }],
  });
}

function openDecision(taskId, decision) {
  const task = findTask(taskId);
  const verb = decision === "grant" ? "Grant owner approval" : "Reject owner approval";
  showDialog({
    title: `${verb} · ${taskId}`,
    body: `<p>${esc(task?.title || taskId)}</p>
      <p class="muted small">This writes the decision into the task contract and the administrator audit log.</p>
      <label for="ccDecisionNote">Note (optional, 500 characters)</label>
      <textarea id="ccDecisionNote" maxlength="500" placeholder="Reason or condition for this decision"></textarea>`,
    actions: [
      { label: "Cancel", action: "close-dialog" },
      { label: verb, decision, id: taskId, primary: decision === "grant" },
    ],
  });
}

async function submitDecision(taskId, decision, note) {
  try {
    await api(`/api/admin/command-center/tasks/${encodeURIComponent(taskId)}/owner-approval`, {
      method: "POST",
      body: { decision, note },
    });
    toast(`${taskId} owner approval ${decision === "grant" ? "granted" : "rejected"}`, "ok");
    await load({ silent: true });
  } catch (error) {
    toast(error.message, "err");
  }
}

async function runValidation() {
  const button = $('[data-action="validate"]');
  if (button) { button.disabled = true; button.textContent = "Validating…"; }
  try {
    const result = await api("/api/admin/command-center/validate", { method: "POST" });
    toast(`Handoff validation ${result.status}: ${result.summary}`, result.status === "pass" ? "ok" : "err");
    await load({ silent: true });
  } catch (error) {
    toast(error.message, "err");
  } finally {
    if (button) { button.disabled = false; button.textContent = "Run handoff validation"; }
  }
}

async function copyPath(path) {
  try {
    await navigator.clipboard.writeText(path);
    toast("Path copied to clipboard", "ok");
  } catch {
    toast(path);
  }
}

/* ------------------------------------------------------------------ */
/* event wiring                                                       */
/* ------------------------------------------------------------------ */

document.addEventListener("click", (event) => {
  const taskView = event.target.closest("[data-task-view]");
  if (taskView) {
    CC.taskView = taskView.dataset.taskView;
    localStorage.setItem("rh_cc_task_view", CC.taskView);
    renderTasks();
    return;
  }
  const decisionButton = event.target.closest("[data-decision]");
  if (decisionButton) {
    const note = $("#ccDecisionNote")?.value || "";
    const decision = decisionButton.dataset.decision;
    const taskId = decisionButton.dataset.id;
    closeDialog();
    if (taskId) submitDecision(taskId, decision, note);
    return;
  }
  const target = event.target.closest("[data-action]");
  if (!target) return;
  const action = target.dataset.action;
  if (action === "close-dialog") closeDialog();
  else if (action === "task-detail") openTaskDetail(target.dataset.id);
  else if (action === "owner-grant") openDecision(target.dataset.id, "grant");
  else if (action === "owner-reject") openDecision(target.dataset.id, "reject");
  else if (action === "validate") runValidation();
  else if (action === "copy-path") copyPath(target.dataset.path);
  else if (action === "filter-agent") {
    CC.filters.activityQuery = target.dataset.agent || "";
    location.hash = "#activity";
  } else if (action === "refresh") load();
});

document.addEventListener("input", (event) => {
  const target = event.target;
  if (target.id === "ccTaskSearch") {
    CC.filters.taskQuery = target.value;
    renderTasks();
  } else if (target.id === "ccActivitySearch") {
    CC.filters.activityQuery = target.value;
    renderActivity();
  }
});

document.addEventListener("change", (event) => {
  const target = event.target;
  if (target.id === "ccTaskStatus") {
    CC.filters.taskStatus = target.value;
    renderTasks();
  } else if (target.id === "ccTaskPriority") {
    CC.filters.taskPriority = target.value;
    renderTasks();
  } else if (target.id === "ccActivitySeverity") {
    CC.filters.activitySeverity = target.value;
    renderActivity();
  }
});

document.addEventListener("focusout", () => {
  window.setTimeout(() => {
    if (!inputIsFocused() && CC.deferred) renderSection(CC.section, true);
  }, 120);
});

window.addEventListener("hashchange", () => showSection(sectionFromHash(), { focus: true }));

window.addEventListener("visibilitychange", () => {
  if (!document.hidden) load({ silent: true });
});

window.addEventListener("online", () => load({ silent: true }));
window.addEventListener("offline", () => setLive("polling", "Offline · polling"));

$("#ccRefresh").addEventListener("click", async () => {
  const button = $("#ccRefresh");
  button.disabled = true;
  await load();
  button.disabled = false;
});

$("#ccTheme").addEventListener("click", () => {
  applyTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark");
});

$("#ccDialog").addEventListener("click", (event) => {
  if (event.target === $("#ccDialog")) closeDialog();
});

/* ------------------------------------------------------------------ */
/* boot                                                               */
/* ------------------------------------------------------------------ */

applyTheme(localStorage.getItem("rh_theme") || "light");
renderLoading();
showSection(sectionFromHash());
load();
connectLive();
