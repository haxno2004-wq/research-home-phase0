/* HAXNO Research Hub — frontend (vanilla JS, no frameworks, no build step).
   Every piece of data comes from the local FastAPI backend. Nothing is
   simulated in the UI: placeholders for future phases say so explicitly. */

"use strict";

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];

const esc = (s) => String(s ?? "").replace(/[&<>"']/g,
  c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

async function api(path, opts = {}) {
  const init = { headers: { "Content-Type": "application/json" }, ...opts };
  if (init.body && typeof init.body !== "string") init.body = JSON.stringify(init.body);
  const res = await fetch(path, init);
  if (!res.ok) {
    let detail = "";
    try {
      const d = await res.json();
      detail = typeof d.detail === "string" ? d.detail : JSON.stringify(d.detail || d);
    } catch { /* non-JSON error body */ }
    throw new Error(detail || ("Request failed (HTTP " + res.status + ")"));
  }
  return res.json();
}

/* ---------- lifecycle metadata (served by the backend) ---------- */

let LIFECYCLE = [], LABELS = {}, BUCKETS = {};

const STATUS_CLASS = {
  idea: "s-prep", literature_review: "s-prep", manuscript_draft: "s-prep",
  internal_review: "s-prep", journal_selection: "s-prep", preparing_submission: "s-prep",
  submitted: "s-sub", technical_check: "s-sub", with_editor: "s-sub",
  under_review: "s-rev", revision_requested: "s-edit", revised_submitted: "s-edit",
  accepted: "s-ok", rejected: "s-bad", withdrawn: "s-bad", published: "s-pub",
};

async function loadLifecycle() {
  const meta = await api("/api/lifecycle");
  LIFECYCLE = meta.statuses;
  LABELS = meta.labels;
  BUCKETS = meta.buckets;
}
const label = (s) => LABELS[s] || s || "";
const badge = (s) => s ? `<span class="badge ${STATUS_CLASS[s] || ""}">${esc(label(s))}</span>` : "";
const demoBadge = (p) => p && p.is_demo ? ` <span class="badge s-demo" title="This record is demonstration data">DEMO</span>` : "";
const fmtDate = (d) => d ? String(d).slice(0, 10) : "—";

/* ---------- theme ---------- */

function applyTheme(t) {
  document.documentElement.dataset.theme = t;
  localStorage.setItem("rh_theme", t);
  const b = $("#themeToggle");
  if (b) b.textContent = t === "dark" ? "☀️" : "🌙";
}
$("#themeToggle").addEventListener("click", () =>
  applyTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark"));
applyTheme(localStorage.getItem("rh_theme") || "light");

/* ---------- sidebar (mobile) ---------- */

$("#menuBtn").addEventListener("click", () => $("#sidebar").classList.toggle("open"));
document.addEventListener("click", (e) => {
  if (window.innerWidth <= 940 && $("#sidebar").classList.contains("open") &&
      !e.target.closest("#sidebar") && !e.target.closest("#menuBtn")) {
    $("#sidebar").classList.remove("open");
  }
});
$$("#sidebar nav a").forEach(a => a.addEventListener("click", () =>
  $("#sidebar").classList.remove("open")));

/* ---------- toasts & modals ---------- */

function toast(msg, kind = "ok") {
  const el = document.createElement("div");
  el.className = "toast " + kind;
  el.textContent = msg;
  $("#toastHost").appendChild(el);
  setTimeout(() => { el.classList.add("gone"); setTimeout(() => el.remove(), 350); }, 3200);
}

function openModal(html) {
  $("#modalHost").innerHTML =
    `<div class="modal" id="modalBack"><div class="panel">${html}</div></div>`;
  $("#modalBack").addEventListener("mousedown", (e) => {
    if (e.target.id === "modalBack") closeModal();
  });
  return $("#modalBack");
}
function closeModal() { $("#modalHost").innerHTML = ""; }
document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeModal(); });

/* ---------- shared actions ---------- */

const papersState = { q: "", status: "" };

function paperForm(existing) {
  const p = existing || {};
  const statusOptions = LIFECYCLE.map(s =>
    `<option value="${s}" ${p.status === s ? "selected" : ""}>${esc(label(s))}</option>`).join("");
  openModal(`
    <h3>${existing ? "Edit paper" : "Add paper"}</h3>
    <form id="paperForm" class="form">
      <label>Title *<input name="title" required value="${esc(p.title || "")}"></label>
      <label>Authors<input name="authors" value="${esc(p.authors || "")}"
        placeholder="A. Researcher, D. Scholar"></label>
      <div class="row">
        <label>Year<input name="year" type="number" min="1900" max="2100" value="${p.year ?? ""}"></label>
        <label>Current stage<select name="status">${statusOptions}</select></label>
      </div>
      <div class="row">
        <label>Journal (target / actual)<input name="journal_name" value="${esc(p.journal_name || "")}"></label>
        <label>DOI<input name="doi" value="${esc(p.doi || "")}" placeholder="10.xxxx/xxxxx"></label>
      </div>
      <div class="row">
        <label>Manuscript ID<input name="manuscript_id" value="${esc(p.manuscript_id || "")}"></label>
        <label>Venue (conference etc.)<input name="venue" value="${esc(p.venue || "")}"></label>
      </div>
      <div class="row">
        <label>Submission date<input name="submission_date" type="date" value="${esc(p.submission_date || "")}"></label>
        <label>Revision deadline<input name="revision_deadline" type="date" value="${esc(p.revision_deadline || "")}"></label>
      </div>
      <label>Notes<textarea name="notes" rows="3">${esc(p.notes || "")}</textarea></label>
      <div class="form-actions">
        <button type="button" class="btn" id="cancelBtn">Cancel</button>
        <button type="submit" class="btn btn-primary">${existing ? "Save changes" : "Create paper"}</button>
      </div>
    </form>`);
  $("#cancelBtn").addEventListener("click", closeModal);
  $("#paperForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = new FormData(e.target);
    const val = (k) => (f.get(k) || "").toString().trim();
    const body = {};
    for (const k of ["title", "authors", "status", "journal_name", "doi",
                     "manuscript_id", "venue", "submission_date",
                     "revision_deadline", "notes"]) body[k] = val(k);
    const y = val("year");
    body.year = y === "" ? null : Number(y);
    if (!body.title) { toast("Title is required", "err"); return; }
    try {
      if (existing) {
        const newStatus = body.status; delete body.status;
        await api("/api/papers/" + existing.id, { method: "PATCH", body });
        if (newStatus && newStatus !== existing.status) {
          await api("/api/papers/" + existing.id + "/status",
            { method: "POST", body: { status: newStatus, note: "Changed while editing details" } });
        }
        toast("Paper updated");
      } else {
        await api("/api/papers", { method: "POST", body });
        toast("Paper created");
      }
      closeModal();
      render();
    } catch (err) { toast(err.message, "err"); }
  });
}

function statusModal(p) {
  const options = LIFECYCLE.map(s =>
    `<option value="${s}" ${s === p.status ? "selected" : ""}>${esc(label(s))}</option>`).join("");
  openModal(`
    <h3>Update status</h3>
    <form id="stForm" class="form">
      <p class="muted small">Every change is recorded in this paper's history with
      a timestamp and your user identity.</p>
      <label>New status<select name="status">${options}</select></label>
      <label>Note (optional)<input name="note" placeholder="e.g. response to reviewer 2 sent"></label>
      <div class="form-actions">
        <button type="button" class="btn" id="cancelBtn">Cancel</button>
        <button type="submit" class="btn btn-primary">Record status change</button>
      </div>
    </form>`);
  $("#cancelBtn").addEventListener("click", closeModal);
  $("#stForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = new FormData(e.target);
    try {
      await api(`/api/papers/${p.id}/status`, {
        method: "POST",
        body: { status: f.get("status"), note: (f.get("note") || "").toString().trim() },
      });
      toast("Status change recorded");
      closeModal();
      render();
    } catch (err) { toast(err.message, "err"); }
  });
}

/* ---------- pages ---------- */

function errBox(msg) {
  return `<div class="card error-box"><h3>Something went wrong</h3>
    <p>${esc(msg)}</p><p class="muted small">If a service was just restarted,
    reload this page.</p></div>`;
}

async function renderDashboard() {
  const s = await api("/api/summary");
  const cards = [
    ["Total papers", s.total_papers, "across the full research lifecycle"],
    ["In preparation", s.buckets.preparing, "idea → journal selection"],
    ["Submitted / In review", s.buckets.submitted + s.buckets.revision, "currently with journals"],
    ["Decided / Published", s.buckets.decided + s.buckets.published, "outcomes recorded"],
  ];
  $("#view").innerHTML = `
    <div class="page-head">
      <div><h2>Welcome back</h2>
        <p class="muted">Your research command center ·
          ${new Date().toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "short" })}</p>
      </div>
      <div class="head-actions">
        <a class="btn btn-primary" href="#/papers">Manage papers</a>
      </div>
    </div>
    <div class="stat-grid">
      ${cards.map(c => `<div class="card stat"><span>${esc(c[0])}</span><b>${c[1]}</b>
        <p class="muted small">${esc(c[2])}</p></div>`).join("")}
    </div>
    <div class="two-col">
      <div class="card"><h3>Upcoming deadlines</h3>
        ${s.upcoming_deadlines.length ? `<div class="deadline-list">
          ${s.upcoming_deadlines.map(d => `
            <a class="deadline" href="#/papers/${d.id}">
              <div><b>${esc(d.title)}</b>
                <div class="muted small">${esc(d.journal_name || "Journal not set")}</div></div>
              <span class="due">${esc(fmtDate(d.revision_deadline))}</span>
            </a>`).join("")}</div>`
          : `<p class="empty">No recorded deadlines. Set a revision deadline on a paper
             and it will appear here.</p>`}
      </div>
      <div class="card"><h3>Recent activity</h3>
        ${s.recent_activity.length ? `<div class="timeline">
          ${s.recent_activity.map(e => `
            <div class="tl-item"><div class="tl-dot t-${esc(e.event_type)}"></div>
              <div><b>${esc(e.title || "(deleted paper)")}</b> —
                <span class="muted">${esc(e.note || e.event_type)}</span>
                <div class="muted small">${esc(fmtDate(e.created_at))} · by ${esc(e.actor)}</div>
                ${e.from_status ? `<div class="small">${badge(e.from_status)} → ${badge(e.to_status)}</div>` : ""}
              </div></div>`).join("")}</div>`
          : `<p class="empty">No activity yet.</p>`}
      </div>
    </div>`;
}

async function updatePaperTable() {
  const params = new URLSearchParams();
  if (papersState.status) params.set("status", papersState.status);
  if (papersState.q) params.set("q", papersState.q);
  const papers = await api("/api/papers?" + params.toString());
  $("#tableArea").innerHTML = papers.length ? `
    <div class="card table-wrap"><table class="data">
      <thead><tr><th>Title</th><th>Authors</th><th>Journal</th><th>Status</th><th>Updated</th></tr></thead>
      <tbody>${papers.map(p => `
        <tr class="row-link" data-id="${p.id}">
          <td><b>${esc(p.title)}</b>${demoBadge(p)}</td>
          <td>${esc(p.authors || "—")}</td>
          <td>${esc(p.journal_name || "—")}</td>
          <td>${badge(p.status)}</td>
          <td class="muted">${esc(fmtDate(p.updated_at))}</td>
        </tr>`).join("")}</tbody></table></div>`
    : `<div class="card empty-state"><h3>No papers found</h3>
       <p class="muted">Try clearing the search or add a new paper.</p></div>`;
  $$(".row-link").forEach(tr => tr.addEventListener("click",
    () => { location.hash = "#/papers/" + tr.dataset.id; }));
}

async function renderPapers(arg) {
  if (arg) return renderPaperDetail(arg);
  const fresh = $("#view").dataset.page !== "papers" || !$("#tableArea");
  if (fresh) {
    const options = [`<option value="">All statuses</option>`].concat(
      LIFECYCLE.map(s => `<option value="${s}" ${papersState.status === s ? "selected" : ""}>${esc(label(s))}</option>`)).join("");
    $("#view").innerHTML = `
      <div class="page-head"><h2>Papers</h2>
        <button class="btn btn-primary" id="addPaper">+ Add paper</button></div>
      <div class="toolbar">
        <input id="q" placeholder="Search title, authors, journal, DOI…" value="${esc(papersState.q)}">
        <select id="statusFilter">${options}</select>
      </div>
      <div id="tableArea"></div>`;
    $("#addPaper").addEventListener("click", () => paperForm(null));
    $("#statusFilter").addEventListener("change", (e) => {
      papersState.status = e.target.value; render();
    });
    let deb;
    $("#q").addEventListener("input", (e) => {
      clearTimeout(deb);
      deb = setTimeout(() => { papersState.q = e.target.value.trim(); updatePaperTable(); }, 250);
    });
  }
  await updatePaperTable();
}

async function renderPaperDetail(id) {
  let p;
  try { p = await api("/api/papers/" + id); }
  catch (e) { $("#view").innerHTML = errBox("Paper not found."); return; }
  $("#view").innerHTML = `
    <a class="back" href="#/papers">← All papers</a>
    <div class="card">
      <div class="detail-head">
        <div><h2>${esc(p.title)}${demoBadge(p)}</h2>
          <div class="meta-chips">${badge(p.status)}</div></div>
        <div class="head-actions">
          <button class="btn" id="editBtn">Edit details</button>
          <button class="btn btn-primary" id="statusBtn">Update status</button>
          <button class="btn btn-danger" id="delBtn">Delete</button>
        </div>
      </div>
      <div class="meta-grid">
        ${[["Authors", p.authors], ["Journal", p.journal_name], ["Manuscript ID", p.manuscript_id],
           ["DOI", p.doi], ["Venue", p.venue], ["Year", p.year],
           ["Submission date", fmtDate(p.submission_date)],
           ["Revision deadline", fmtDate(p.revision_deadline)],
           ["Decision date", fmtDate(p.decision_date)],
           ["Publication date", fmtDate(p.publication_date)]]
          .map(([k, v]) => `<div><span>${esc(k)}</span><b>${esc(v ?? "") || "—"}</b></div>`).join("")}
      </div>
      ${p.notes ? `<div class="notes"><span class="muted small">NOTES</span><p>${esc(p.notes)}</p></div>` : ""}
    </div>
    <div class="card"><h3>Status history</h3>
      ${p.events.length ? `<div class="timeline">${p.events.map(e => `
        <div class="tl-item"><div class="tl-dot t-${esc(e.event_type)}"></div>
          <div><b>${esc({ created: "Created", status_change: "Status change", update: "Details updated" }[e.event_type] || e.event_type)}</b>
            ${e.from_status ? ` — ${badge(e.from_status)} → ${badge(e.to_status)}`
              : (e.event_type === "created" ? ` — ${badge(e.to_status)}` : "")}
            ${e.note ? `<div class="muted small">${esc(e.note)}</div>` : ""}
            <div class="muted small">${esc(e.created_at)} · by ${esc(e.actor)}</div>
          </div></div>`).join("")}</div>`
        : `<p class="empty">No history recorded.</p>`}
    </div>`;
  $("#editBtn").addEventListener("click", () => paperForm(p));
  $("#statusBtn").addEventListener("click", () => statusModal(p));
  $("#delBtn").addEventListener("click", async () => {
    if (!confirm(`Delete "${p.title}" and its full history? This cannot be undone.`)) return;
    try {
      await api("/api/papers/" + p.id, { method: "DELETE" });
      toast("Paper deleted");
      location.hash = "#/papers";
    } catch (e) { toast(e.message, "err"); }
  });
}

const KANBAN = [
  ["preparing", "Preparing"],
  ["submitted", "Submitted / With journal"],
  ["revision", "Revision cycle"],
  ["decided", "Decision made"],
  ["published", "Published"],
];

async function renderSubmissions() {
  const papers = await api("/api/papers");
  $("#view").innerHTML = `
    <div class="page-head"><div><h2>Submission board</h2>
      <p class="muted">Manual tracking (Level 1 workflow) — you record each stage as the
      journal reports it. Assisted submission arrives with Phase 6.</p></div>
      <a class="btn" href="#/papers">Manage papers</a></div>
    <div class="kanban">
      ${KANBAN.map(([key, title]) => {
        const items = papers.filter(p => (BUCKETS[key] || []).includes(p.status));
        return `<div class="kcol">
          <div class="kcol-head"><b>${esc(title)}</b><span class="count">${items.length}</span></div>
          ${items.map(p => `
            <a class="kcard" href="#/papers/${p.id}">
              <b>${esc(p.title)}${demoBadge(p)}</b>
              <span class="muted small">${esc(p.journal_name || "No journal yet")}</span>
              <span class="muted small">${p.submission_date ? "Submitted " + esc(fmtDate(p.submission_date))
                : (p.revision_deadline ? "Revision due " + esc(fmtDate(p.revision_deadline)) : "")}</span>
              ${badge(p.status)}
            </a>`).join("") || `<div class="kcard empty">No papers in this stage</div>`}
        </div>`;
      }).join("")}
    </div>`;
}

function soonPage(phase, title, items) {
  return async () => {
    $("#view").innerHTML = `
      <div class="card empty-state">
        <span class="badge phase-badge2">Phase ${esc(phase)} — planned</span>
        <h2>${esc(title)}</h2>
        <p class="muted">This workspace is specified and scheduled, not yet implemented.
        It is shown as an honest placeholder — no fake data or non-functional buttons.</p>
        <ul>${items.map(i => `<li>${esc(i)}</li>`).join("")}</ul>
        <p class="muted small notes-doc">Build order and current status:
        <b>PROJECT_STATUS.md</b> in the repository. Data-source permissions for this
        module are tracked in <b>DATA_SOURCES.md</b>.</p>
      </div>`;
  };
}

async function renderSettings() {
  const s = await api("/api/summary");
  $("#view").innerHTML = `
    <h2>Settings</h2>
    <div class="card"><h3>Appearance</h3>
      <div class="row-set">
        <button class="btn" id="tLight">☀️ Light</button>
        <button class="btn" id="tDark">🌙 Dark</button>
      </div>
    </div>
    <div class="card"><h3>Demonstration data</h3>
      <p class="muted small">Demo papers let you explore the interface before adding
      real research. They are labelled <b>DEMO DATA — NOT REAL</b> everywhere they
      appear, stored in their own flagged records, and clearing them removes only
      demo rows — never your real data.</p>
      <div class="row-set">
        ${s.has_demo
          ? `<button class="btn btn-danger" id="demoClear">Clear demo data</button>`
          : `<button class="btn" id="demoLoad">Load demo data</button>`}
      </div>
    </div>
    <div class="card"><h3>Services</h3>
      <div class="table-wrap"><table class="data"><tbody>
        <tr><td>Research Hub (this app)</td><td>http://127.0.0.1:8001</td></tr>
        <tr><td>Command Center dashboard</td><td>
          <a href="http://127.0.0.1:8501" target="_blank" rel="noopener">http://127.0.0.1:8501</a></td></tr>
        <tr><td>Command Center API</td><td>
          <a href="http://127.0.0.1:8000/docs" target="_blank" rel="noopener">http://127.0.0.1:8000/docs</a></td></tr>
      </tbody></table></div>
    </div>
    <div class="card"><h3>Data &amp; privacy</h3>
      <p class="muted small">All research data is stored locally in
      <b>data/research_hub.db</b>. Nothing leaves this machine. When AI-assisted
      features arrive (Phase 3+), manuscripts will never be sent to an external
      provider without your explicit consent, and organisation-level AI restrictions
      are planned. See <b>SECURITY_AND_COMPLIANCE.md</b> for the full posture.</p>
    </div>`;
  $("#tLight").addEventListener("click", () => applyTheme("light"));
  $("#tDark").addEventListener("click", () => applyTheme("dark"));
  const dl = $("#demoLoad"), dc = $("#demoClear");
  if (dl) dl.addEventListener("click", async () => {
    try { const r = await api("/api/demo/load", { method: "POST" });
      toast(`Loaded ${r.loaded} demo papers`); render(); }
    catch (e) { toast(e.message, "err"); }
  });
  if (dc) dc.addEventListener("click", async () => {
    if (!confirm("Remove all demo papers? Real records are never touched.")) return;
    try { const r = await api("/api/demo/clear", { method: "POST" });
      toast(`Cleared ${r.cleared} demo papers`); render(); }
    catch (e) { toast(e.message, "err"); }
  });
}

/* ---------- router ---------- */

const titles = {
  dashboard: "Dashboard", papers: "Papers", submissions: "Submissions",
  documents: "Documents", literature: "Literature Survey",
  journals: "Journal Finder", similarity: "Similarity Analysis", settings: "Settings",
};

const routes = {
  dashboard: renderDashboard,
  papers: renderPapers,
  submissions: renderSubmissions,
  documents: soonPage("2", "Documents", [
    "Central document library: manuscripts, references, notes, datasets",
    "PDF / DOCX upload with file-type and size validation",
    "Folders, tags, search and version tracking",
    "Confidentiality controls for unpublished manuscripts",
  ]),
  journals: soonPage("3", "Journal Finder", [
    "Manuscript-aware journal recommendations with real metadata only",
    "Impact metrics, quartiles and indexing shown with source + retrieval date",
    "Never invented: acceptance rates, metrics or indexing are displayed only when verified",
    "Filters: subject area, quartile, indexing, APC, open access, review time",
  ]),
  literature: soonPage("4", "Literature Survey", [
    "Academic literature discovery with source-linked results",
    "Literature comparison matrix (author, method, dataset, findings, gaps)",
    "Research-gap analysis across your collected papers",
    "Source-linked review drafts — every claim traceable to a real document",
  ]),
  similarity: soonPage("5", "Similarity Analysis", [
    "Local comparison of your documents (uploaded corpora only)",
    "Matching passages, percentages and downloadable reports — only from actual comparisons",
    "Clearly differentiated from commercial plagiarism databases",
    "Optional authorised external integrations later, never simulated results",
  ]),
  settings: renderSettings,
};

function setActiveNav(page) {
  $$("#sidebar nav a").forEach(a =>
    a.classList.toggle("active", a.dataset.nav === page));
}

async function render() {
  const hash = location.hash.replace(/^#\/?/, "");
  const [page, arg] = hash.split("/");
  const current = routes[page] ? page : "dashboard";
  setActiveNav(current);
  $("#pageTitle").textContent = titles[current] || "HAXNO Research Hub";
  $("#view").dataset.page = current;
  $("#view").innerHTML = `<div class="loading">Loading…</div>`;
  try {
    const s = await api("/api/summary");
    $("#demoBanner").classList.toggle("hidden", !s.has_demo);
    await routes[current](arg);
  } catch (e) {
    $("#view").innerHTML = errBox(e.message);
  }
}

$("#demoClearTop").addEventListener("click", async () => {
  if (!confirm("Remove all demo papers? Real records are never touched.")) return;
  try {
    const r = await api("/api/demo/clear", { method: "POST" });
    toast(`Cleared ${r.cleared} demo papers`);
    render();
  } catch (e) { toast(e.message, "err"); }
});

(async function boot() {
  await loadLifecycle();
  render();
  window.addEventListener("hashchange", render);
})();
