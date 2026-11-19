/* HAXNO Research Hub — frontend (vanilla JS, no frameworks, no build step).
   Every piece of data comes from the local FastAPI backend. Nothing is
   simulated in the UI: placeholders for future phases say so explicitly. */

"use strict";

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];

const esc = (s) => String(s ?? "").replace(/[&<>"']/g,
  c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

/* ---------- authentication state (Phase 2) ---------- */

const DOC_TYPES = ["manuscript", "reference", "notes", "dataset", "review",
  "correspondence", "other"];

let AUTH = { setup_required: false, authenticated: false, user: null };

const fmtSize = (n) =>
  n >= 1048576 ? (n / 1048576).toFixed(1) + " MB"
  : n >= 1024 ? (n / 1024).toFixed(1) + " KB" : (n || 0) + " B";

async function api(path, opts = {}) {
  const init = { headers: { "Content-Type": "application/json" }, ...opts };
  if (init.body && typeof init.body !== "string") init.body = JSON.stringify(init.body);
  const res = await fetch(path, init);
  if (res.status === 401 && !path.startsWith("/api/auth/")) {
    AUTH = { setup_required: false, authenticated: false, user: null };
    showAuth();
    throw new Error("Session ended — please sign in again");
  }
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

$("#logoutBtn").addEventListener("click", async () => {
  try { await api("/api/auth/logout", { method: "POST" }); } catch { /* already out */ }
  AUTH = { setup_required: false, authenticated: false, user: null };
  showAuth();
});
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

/* ---------- auth screen (setup on first run, then sign-in) ---------- */

function authFormHTML(mode) {
  if (mode === "setup") return `
    <div class="auth-form-head">
      <p class="eyebrow">First-run setup</p>
      <h2>Create the administrator account</h2>
      <p class="muted small">This account manages this Research Hub installation.
      All research data stays on this machine.</p>
    </div>
    <form id="authForm" class="form">
      <label>Username *<input name="username" required autocomplete="username"></label>
      <label>Display name<input name="display_name" placeholder="Dr. Jane Doe"></label>
      <label>Email<input name="email" type="email" placeholder="you@university.edu"></label>
      <label>Password *<input name="password" type="password" required minlength="8" autocomplete="new-password"></label>
      <label>Confirm password *<input name="confirm" type="password" required autocomplete="new-password"></label>
      <div class="form-actions"><button class="btn btn-primary" type="submit">Create account &amp; sign in</button></div>
    </form>`;
  return `
    <div class="auth-form-head">
      <p class="eyebrow">Invite-only beta</p>
      <h2>Sign in</h2>
      <p class="muted small">Use the username or email address on your invitation.</p>
    </div>
    <form id="authForm" class="form">
      <label>Username or email *<input name="username" required autocomplete="username"></label>
      <label>Password *<input name="password" type="password" required autocomplete="current-password"></label>
      <div class="form-actions"><button class="btn btn-primary" type="submit">Sign in</button></div>
    </form>`;
}

function showAuth() {
  $("#appShell").classList.add("hidden");
  const v = $("#authView");
  v.classList.remove("hidden");
  v.innerHTML = `
    <div class="auth-card">
      <aside class="auth-aside">
        <div class="auth-brand">
          <svg viewBox="0 0 32 32" class="brand-mark" aria-hidden="true">
            <rect x="3" y="5" width="20" height="24" rx="3" fill="#145c5c"/>
            <rect x="9" y="9" width="20" height="18" rx="3" fill="#a3542a"/>
          </svg>
          <div class="brand-text"><b>HAXNO</b><span>Research Hub</span></div>
        </div>
        <p class="eyebrow light">Scholarly workspace</p>
        <h1>Research with the evidence attached.</h1>
        <p class="auth-lead">Journal intelligence, literature discovery and
        integrity checks — built for researchers who need to show where every
        fact came from.</p>
        <ul class="auth-points">
          <li><b>Source-linked</b> journal and literature data</li>
          <li><b>Local-only</b> manuscript similarity checks</li>
          <li><b>ORCID</b> portfolio import after sign-in</li>
        </ul>
        <p class="auth-aside-foot">Private by design. Uploaded manuscripts are
        never sent to external providers.</p>
      </aside>
      <section class="auth-panel">
        ${authFormHTML(AUTH.setup_required ? "setup" : "login")}
        <p class="auth-err hidden" id="authErr"></p>
        <p class="auth-foot">Access is by invitation during the beta. ORCID
        profile import is available after sign-in; institutional SSO is not
        enabled yet.</p>
      </section>
    </div>`;
  $("#authForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = new FormData(e.target);
    const val = (k) => (f.get(k) || "").toString();
    const errEl = $("#authErr");
    errEl.classList.add("hidden");
    try {
      if (AUTH.setup_required && val("password") !== val("confirm")) {
        throw new Error("Passwords do not match");
      }
      const endpoint = AUTH.setup_required ? "/api/auth/setup" : "/api/auth/login";
      const body = AUTH.setup_required
        ? { username: val("username").trim(), password: val("password"),
            display_name: val("display_name").trim(), email: val("email").trim() }
        : { username: val("username").trim(), password: val("password") };
      const r = await api(endpoint, { method: "POST", body });
      AUTH = { setup_required: false, authenticated: true, user: r.user };
      await enterApp();
    } catch (err) {
      errEl.textContent = err.message;
      errEl.classList.remove("hidden");
    }
  });
}

async function enterApp() {
  $("#authView").classList.add("hidden");
  $("#appShell").classList.remove("hidden");
  $("#userChip").textContent =
    (AUTH.user && (AUTH.user.display_name || AUTH.user.username)) || "Signed in";
  await loadLifecycle();
  await render();
}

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
      <label>Keywords<input name="keywords" value="${esc(p.keywords || "")}"
        placeholder="machine learning, genomics (comma-separated)"></label>
      <label>Abstract<textarea name="abstract" rows="4">${esc(p.abstract || "")}</textarea></label>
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
                     "revision_deadline", "abstract", "keywords", "notes"]) body[k] = val(k);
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

/* ---------- researcher portfolio (presentation view) ---------- */

function initialsOf(name) {
  return (name || "?").trim().split(/\s+/).map(w => w[0]).join("")
    .slice(0, 2).toUpperCase() || "?";
}

async function renderPortfolio() {
  const p = await api("/api/portfolio");
  const u = p.user;
  const name = u.display_name || u.username;
  const orcid = (u.orcid || "").trim();
  const cites = p.verified.citations_total;
  const paperRows = p.papers.map(pp => `
    <tr class="row-link" data-id="${pp.id}">
      <td><b>${esc(pp.title)}</b>${demoBadge(pp)}
        <div class="muted small">${esc(pp.authors || "")}</div></td>
      <td class="muted">${esc(pp.year ?? "—")}</td>
      <td>${pp.status ? badge(pp.status) : ""}</td>
      <td>${pp.doi ? `<a href="https://doi.org/${esc(pp.doi)}" target="_blank"
        rel="noopener">${esc(pp.doi)}</a>` : `<span class="muted small">no DOI</span>`}</td>
    </tr>`).join("");
  $("#view").innerHTML = `
    <div class="page-head no-print">
      <div><h2>Researcher portfolio</h2>
        <p class="muted">A presentation-ready view of your records. Externally
        verified numbers carry their source and retrieval date; everything else
        comes from your own entries.</p></div>
      <div class="head-actions">
        <button class="btn" id="printPortfolio">🖨 Print / PDF</button>
      </div>
    </div>
    <div class="card portfolio-head">
      <div class="p-identity">
        <div class="avatar">${esc(initialsOf(name))}</div>
        <div>
          <p class="eyebrow">Research profile</p>
          <h2 style="margin:0">${esc(name)}
            ${orcid ? `<a class="orcid-badge" href="https://orcid.org/${esc(orcid)}"
              target="_blank" rel="noopener" title="Open ORCID record">ORCID iD</a>` : ""}</h2>
          <p class="muted" style="margin:2px 0 0">${esc(u.affiliation || "Affiliation not set")}
            ${u.email ? ` · ${esc(u.email)}` : ""}</p>
          ${orcid ? `<p class="muted small" style="margin:4px 0 0">ORCID:
            <a href="https://orcid.org/${esc(orcid)}" target="_blank"
              rel="noopener">${esc(orcid)}</a> · stored as entered; public profile
            import arrives in Phase 5.</p>`
            : `<p class="muted small" style="margin:4px 0 0">No ORCID iD yet —
               add it in Settings. Public profile import arrives in Phase 5.</p>`}
          ${u.bio ? `<p style="margin:8px 0 0">${esc(u.bio)}</p>` : ""}
        </div>
      </div>
      <div class="stat-grid">
        <div class="stat"><span>Total papers</span><b>${p.stats.total}</b></div>
        <div class="stat"><span>In preparation</span><b>${p.stats.preparing}</b></div>
        <div class="stat"><span>Submitted / in review</span><b>${p.stats.in_pipeline}</b></div>
        <div class="stat"><span>Published</span><b>${p.stats.published}</b></div>
        <div class="stat"><span>Verified citations</span>
          ${cites === null
            ? `<b class="muted" style="font-size:16px">Data unavailable</b>
               <p class="muted small">Verify a paper's DOI to show real counts</p>`
            : `<b>${cites}</b>
               <p class="muted small">Sum over Crossref-verified papers</p>`}</div>
      </div>
      <p class="muted small" style="margin:10px 0 0">DOI recorded on
        ${p.verified.papers_with_doi} paper(s) · ${p.verified.papers_verified}
        verified against Crossref/OpenAlex · ${p.documents.count} document(s)
        (${fmtSize(p.documents.size_bytes)}) in your library</p>
    </div>
    <div class="card"><h3>Publications</h3>
      ${p.papers.length ? `<div class="table-wrap"><table class="data">
        <thead><tr><th>Title</th><th>Year</th><th>Status</th><th>DOI</th></tr></thead>
        <tbody>${paperRows}</tbody></table></div>`
        : `<p class="empty">No papers recorded yet — add your first paper to build the list.</p>`}
    </div>
    <div class="two-col">
      <div class="card"><h3>Recent research activity</h3>
        ${p.activity.length ? `<div class="timeline">${p.activity.map(e => `
          <div class="tl-item"><div class="tl-dot t-${esc(e.event_type)}"></div>
            <div><b>${esc(e.title || "(deleted paper)")}</b> —
              <span class="muted">${esc(e.note || e.event_type)}</span>
              <div class="muted small">${esc(fmtDate(e.created_at))}</div></div>
          </div>`).join("")}</div>`
          : `<p class="empty">No activity recorded.</p>`}
      </div>
      <div class="card"><h3>Upcoming deadlines</h3>
        ${p.deadlines.length ? `<div class="deadline-list">${p.deadlines.map(d => `
          <a class="deadline" href="#/papers/${d.id}">
            <div><b>${esc(d.title)}</b></div>
            <span class="due">${esc(fmtDate(d.revision_deadline))}</span>
          </a>`).join("")}</div>` : `<p class="empty">No upcoming deadlines.</p>`}
      </div>
    </div>
    <p class="muted small no-print" style="margin-top:10px">Printed/exported
    portfolios should keep verification labels: externally verified fields are
    marked with their source and retrieval date; unverified numbers come from
    your own records.</p>`;
  $("#printPortfolio").addEventListener("click", () => window.print());
  $$("#view .row-link").forEach(tr => tr.addEventListener("click",
    () => { location.hash = "#/papers/" + tr.dataset.id; }));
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
  if (arg && arg !== "submissions") return renderPaperDetail(arg);
  const tab = arg === "submissions" ? "board" : "list";
  const options = [`<option value="">All statuses</option>`].concat(
    LIFECYCLE.map(s => `<option value="${s}" ${papersState.status === s ? "selected" : ""}>${esc(label(s))}</option>`)).join("");
  $("#view").innerHTML = `
    <div class="page-head">
      <div><h2>Papers &amp; Submissions</h2>
        <p class="muted">Manuscripts, lifecycle history and every journal
        submission in one workspace. One paper can have many submission attempts.</p></div>
      <button class="btn btn-primary" id="addPaper">+ Add paper</button>
    </div>
    <div class="section-tabs">
      <a class="tab ${tab === "list" ? "active" : ""}" href="#/papers">Manuscripts</a>
      <a class="tab ${tab === "board" ? "active" : ""}" href="#/papers/submissions">Submission board</a>
    </div>
    <div id="papersBody"></div>`;
  $("#addPaper").addEventListener("click", () => paperForm(null));
  if (tab === "board") {
    const papers = await api("/api/papers");
    $("#papersBody").innerHTML = submissionBoardHTML(papers);
    return;
  }
  $("#papersBody").innerHTML = `
    <div class="toolbar">
      <input id="q" placeholder="Search title, authors, journal, DOI…" value="${esc(papersState.q)}">
      <select id="statusFilter">${options}</select>
    </div>
    <div id="tableArea"></div>`;
  $("#statusFilter").addEventListener("change", (e) => {
    papersState.status = e.target.value; render();
  });
  let deb;
  $("#q").addEventListener("input", (e) => {
    clearTimeout(deb);
    deb = setTimeout(() => { papersState.q = e.target.value.trim(); updatePaperTable(); }, 250);
  });
  await updatePaperTable();
}

async function renderPaperDetail(id) {
  let p, refsData;
  try {
    p = await api("/api/papers/" + id);
    refsData = await api(`/api/papers/${id}/references`);
  } catch (e) { $("#view").innerHTML = errBox("Paper not found."); return; }
  const refs = refsData.references || [];
  $("#view").innerHTML = `
    <a class="back" href="#/papers">← Papers &amp; Submissions</a>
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
      ${(p.keywords || "").trim() ? `<div class="meta-chips" style="margin-top:10px">
        ${(p.keywords || "").split(",").filter(k => k.trim()).map(k =>
          `<span class="tag-chip">${esc(k.trim())}</span>`).join("")}</div>` : ""}
      ${p.abstract ? `<div class="notes"><span class="muted small">ABSTRACT</span><p>${esc(p.abstract)}</p></div>` : ""}
      ${p.notes ? `<div class="notes"><span class="muted small">NOTES</span><p>${esc(p.notes)}</p></div>` : ""}
    </div>
    <div class="card"><h3>Verified record &amp; references</h3>
      <p class="muted small">Verification sends only this paper's DOI to
      Crossref and OpenAlex and stores the official record with its retrieval
      date. Your uploaded documents never leave this machine.</p>
      <div class="row-set">
        ${p.doi ? `<button class="btn btn-primary" id="verifyBtn">Verify via Crossref + OpenAlex</button>`
          : `<span class="muted small">Add a DOI (Edit details) to enable verification.</span>`}
      </div>
      ${(p.sources || []).length ? p.sources.map(s => sourceBlock(s)).join("")
        : `<p class="empty">Not verified yet — the official record and its indexed references will appear here.</p>`}
      ${refs.length ? `<div class="notes"><span class="muted small">REFERENCES — AS INDEXED BY OPENALEX (retrieved ${esc(fmtDate(refs[0].retrieved_at))})</span>
        <div class="table-wrap"><table class="data">
          <thead><tr><th>#</th><th>Reference</th><th>Year</th><th>Venue</th><th>DOI</th></tr></thead>
          <tbody>${refs.map(r => `
            <tr><td class="muted">${r.position}</td>
              <td><b>${esc(r.title)}</b>${r.title === "Not indexed in OpenAlex"
                ? ` <span class="badge s-demo" title="This cited work is not in the OpenAlex index">not indexed</span>`
                : `<div class="muted small">${esc(r.authors || "")}</div>`}</td>
              <td class="muted">${esc(r.year ?? "—")}</td>
              <td>${esc(r.venue || "—")}</td>
              <td>${r.doi ? `<a href="https://doi.org/${esc(r.doi)}" target="_blank" rel="noopener">${esc(r.doi)}</a>` : "—"}</td>
            </tr>`).join("")}</tbody></table></div>
        <p class="muted small">Not every reference of every paper is indexed by
        OpenAlex — an absent entry is not evidence of an error. The list is
        stored with its retrieval date and replaced on re-verification.</p>
      </div>` : ""}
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
  const vb = $("#verifyBtn");
  if (vb) vb.addEventListener("click", async () => {
    vb.disabled = true; vb.textContent = "Verifying…";
    try {
      const r = await api(`/api/papers/${p.id}/verify`, { method: "POST" });
      const parts = [];
      for (const key of ["crossref", "openalex", "doaj"]) {
        const st = r[key] && r[key].status;
        if (st === "ok") parts.push({ crossref: "Crossref ✓", openalex: "OpenAlex ✓", doaj: "DOAJ ✓" }[key]);
        else if (st === "not_found") parts.push(`${key}: not found`);
        else if (st === "unavailable") parts.push(`${key}: unavailable`);
      }
      if (r.references && r.references.status === "ok") parts.push(`${r.references.count} references`);
      toast("Verification: " + parts.join(" · "));
      render();
    } catch (e) {
      toast(e.message, "err");
      vb.disabled = false; vb.textContent = "Verify via Crossref + OpenAlex";
    }
  });
  $("#delBtn").addEventListener("click", async () => {
    if (!confirm(`Delete "${p.title}" and its full history? This cannot be undone.`)) return;
    try {
      await api("/api/papers/" + p.id, { method: "DELETE" });
      toast("Paper deleted");
      location.hash = "#/papers";
    } catch (e) { toast(e.message, "err"); }
  });
}

function sourceBlock(s) {
  const names = { crossref: "Crossref", openalex: "OpenAlex", doaj: "DOAJ" };
  const d = s.data || {};
  const rows = [];
  const push = (label, v, link) => {
    if (v === null || v === undefined || v === "") return;
    rows.push(`<div><span>${esc(label)}</span><b>${link
      ? `<a href="${esc(v)}" target="_blank" rel="noopener">${esc(v)}</a>`
      : esc(v)}</b></div>`);
  };
  if (s.source === "crossref") {
    push("Official title", d.title); push("Authors", d.authors);
    push("Year", d.year); push("Venue", d.venue); push("Publisher", d.publisher);
    push("Type", d.type); push("ISSN", d.issn);
    push("Citations counted by Crossref", d.citations_crossref);
  } else if (s.source === "openalex") {
    push("Title", d.title); push("Authors", d.authors);
    push("Year", d.year); push("Venue", d.venue);
    push("Citations counted by OpenAlex", d.citations_openalex);
    push("Open access", d.open_access ? "Yes" : "Not marked as open access");
    push("OA link", d.oa_url, true);
  } else if (s.source === "doaj") {
    push("DOAJ journal listing", d.in_doaj ? "Listed in DOAJ" : "Not found in DOAJ search");
    push("License", d.license);
    push("APC", d.apc ? "Article processing charge applies" : "");
  }
  return `<div class="src-block">
    <p class="src-label"><span class="badge s-ok">✓ Verified</span>
      <b>${esc(names[s.source] || s.source)}</b>
      <span class="muted small">· retrieved ${esc(fmtDate(s.retrieved_at))}</span></p>
    <div class="meta-grid">${rows.join("")}</div>
  </div>`;
}

const KANBAN = [
  ["preparing", "Preparing"],
  ["submitted", "Submitted / With journal"],
  ["revision", "Revision cycle"],
  ["decided", "Decision made"],
  ["published", "Published"],
];

function submissionBoardHTML(papers) {
  return `
    <div class="board-note">
      <p class="muted small">Manual tracking (Level 1 workflow) — you record each
      stage as the journal reports it. Assisted submission arrives with Phase 6.
      <a href="#/papers">Manage manuscripts</a></p>
    </div>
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

/* ---------- document library (Phase 2) ---------- */

const docState = { q: "", folder: "", type: "", tag: "" };

function typeLabel(t) { return t ? t[0].toUpperCase() + t.slice(1) : t; }

async function docFacets() { return api("/api/documents/facets"); }

async function paperOptions(selected) {
  const papers = await api("/api/papers");
  return `<option value="">Not linked to a paper</option>` + papers.map(p =>
    `<option value="${p.id}" ${p.id === selected ? "selected" : ""}>${esc(p.title.slice(0, 70))}${p.is_demo ? " [DEMO]" : ""}</option>`).join("");
}

function readB64(file) {
  return new Promise((resolve, reject) => {
    const r = new FileReader();
    r.onload = () => resolve(String(r.result).split(",")[1] || "");
    r.onerror = () => reject(new Error("Could not read the selected file"));
    r.readAsDataURL(file);
  });
}

async function updateDocTable() {
  const params = new URLSearchParams();
  if (docState.q) params.set("q", docState.q);
  if (docState.folder) params.set("folder", docState.folder);
  if (docState.type) params.set("doc_type", docState.type);
  if (docState.tag) params.set("tag", docState.tag);
  const docs = await api("/api/documents?" + params.toString());
  $("#docTableArea").innerHTML = docs.length ? `
    <div class="card table-wrap"><table class="data">
      <thead><tr><th>Document</th><th>Type</th><th>Folder</th><th>Tags</th><th>Ver</th><th>Size</th><th>Updated</th></tr></thead>
      <tbody>${docs.map(d => `
        <tr class="row-link" data-id="${d.id}">
          <td><b>${esc(d.title)}</b><div class="docfile">${esc(d.filename)}</div></td>
          <td><span class="badge">${esc(typeLabel(d.doc_type))}</span></td>
          <td>${esc(d.folder || "—")}</td>
          <td>${(d.tags || "").split(",").filter(t => t.trim()).map(t =>
                `<span class="tag-chip">${esc(t.trim())}</span>`).join("") || "—"}</td>
          <td>v${d.version}</td>
          <td class="muted">${fmtSize(d.size_bytes)}</td>
          <td class="muted">${esc(fmtDate(d.updated_at))}</td>
        </tr>`).join("")}</tbody></table></div>`
    : `<div class="card empty-state"><h3>No documents</h3>
       <p class="muted">Upload a manuscript, reference paper or note to get started.
       Files are validated, stored privately and version-tracked.</p></div>`;
  $$("#docTableArea .row-link").forEach(tr => tr.addEventListener("click",
    () => { location.hash = "#/documents/" + tr.dataset.id; }));
}

async function renderDocuments(arg) {
  if (arg) return renderDocumentDetail(arg);
  const fresh = $("#view").dataset.page !== "documents" || !$("#docTableArea");
  if (fresh) {
    const facets = await docFacets();
    $("#view").innerHTML = `
      <div class="page-head"><div><h2>Document library</h2>
        <p class="muted">Manuscripts, references, notes and datasets — private to
        your account, stored and version-tracked on this machine.</p></div>
        <button class="btn btn-primary" id="uploadDoc">+ Upload document</button></div>
      <div class="toolbar">
        <input id="dq" placeholder="Search title, file, tags, notes…" value="${esc(docState.q)}">
        <select id="dtype"><option value="">All types</option>${DOC_TYPES.map(t =>
          `<option value="${t}" ${docState.type === t ? "selected" : ""}>${typeLabel(t)}</option>`).join("")}</select>
        <select id="dfolder"><option value="">All folders</option>${facets.folders.map(f =>
          `<option value="${esc(f)}" ${docState.folder === f ? "selected" : ""}>${esc(f)}</option>`).join("")}</select>
        <select id="dtag"><option value="">All tags</option>${facets.tags.map(t =>
          `<option value="${esc(t)}" ${docState.tag === t ? "selected" : ""}>${esc(t)}</option>`).join("")}</select>
      </div>
      <div id="docTableArea"></div>`;
    $("#uploadDoc").addEventListener("click", () => uploadModal(null, false));
    $("#dtype").addEventListener("change", (e) => { docState.type = e.target.value; render(); });
    $("#dfolder").addEventListener("change", (e) => { docState.folder = e.target.value; render(); });
    $("#dtag").addEventListener("change", (e) => { docState.tag = e.target.value; render(); });
    let deb;
    $("#dq").addEventListener("input", (e) => {
      clearTimeout(deb);
      deb = setTimeout(() => { docState.q = e.target.value.trim(); updateDocTable(); }, 250);
    });
  }
  await updateDocTable();
}

async function uploadModal(existing, isVersion) {
  const paperOpts = isVersion ? "" : await paperOptions(existing ? existing.paper_id : "");
  const facets = isVersion ? null : await docFacets();
  openModal(`
    <h3>${isVersion ? "Upload new version" : "Upload document"}</h3>
    <form id="uploadForm" class="form">
      <label>File *<input type="file" id="fileInput" required
        accept=".pdf,.docx,.doc,.txt,.md,.tex,.csv,.bib,.rtf,.zip"></label>
      <p class="docfile" id="fileMeta">Allowed: PDF, DOCX, DOC, TXT, MD, TEX, CSV,
      BIB, RTF, ZIP · up to 25 MB · renamed executables are rejected</p>
      ${isVersion
        ? `<label>Version note<input name="note" placeholder="e.g. addressed reviewer 2 comments"></label>`
        : `<label>Title<input name="title" placeholder="Auto-filled from the file name"></label>
           <div class="row">
             <label>Folder<input name="folder" list="folderList" placeholder="e.g. Manuscripts">
               <datalist id="folderList">${facets.folders.map(f => `<option value="${esc(f)}">`).join("")}</datalist></label>
             <label>Type<select name="doc_type">${DOC_TYPES.map(t =>
               `<option value="${t}">${typeLabel(t)}</option>`).join("")}</select></label>
           </div>
           <label>Tags (comma-separated)<input name="tags" placeholder="machine-learning, survey"></label>
           <label>Linked paper<select name="paper_id">${paperOpts}</select></label>
           <label>Notes<textarea name="notes" rows="2"></textarea></label>`}
      <div class="form-actions">
        <button type="button" class="btn" id="cancelBtn">Cancel</button>
        <button type="submit" class="btn btn-primary">${isVersion ? "Add version" : "Upload"}</button>
      </div>
    </form>`);
  $("#cancelBtn").addEventListener("click", closeModal);
  const fileInput = $("#fileInput");
  let picked = null;
  fileInput.addEventListener("change", () => {
    picked = fileInput.files[0] || null;
    if (picked) {
      $("#fileMeta").textContent = `${picked.name} · ${fmtSize(picked.size)}`;
      if (!isVersion && !$("#uploadForm").title.value.trim()) {
        $("#uploadForm").title.value = picked.name.replace(/\.[^.]+$/, "");
      }
    }
  });
  $("#uploadForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!picked) { toast("Choose a file first", "err"); return; }
    const f = new FormData(e.target);
    const val = (k) => (f.get(k) || "").toString().trim();
    try {
      const content_b64 = await readB64(picked);
      if (isVersion) {
        await api(`/api/documents/${existing.id}/versions`, { method: "POST",
          body: { filename: picked.name, content_b64, note: val("note") } });
        toast("New version added");
      } else {
        await api("/api/documents", { method: "POST", body: {
          filename: picked.name, content_b64, title: val("title"),
          folder: val("folder"), doc_type: val("doc_type"), tags: val("tags"),
          notes: val("notes"), paper_id: val("paper_id") } });
        toast("Document uploaded");
      }
      closeModal();
      render();
    } catch (err) { toast(err.message, "err"); }
  });
}

async function docMetaForm(d) {
  const paperOpts = await paperOptions(d.paper_id);
  openModal(`
    <h3>Edit document details</h3>
    <form id="docMetaForm" class="form">
      <label>Title<input name="title" value="${esc(d.title)}"></label>
      <div class="row">
        <label>Folder<input name="folder" value="${esc(d.folder || "")}"></label>
        <label>Type<select name="doc_type">${DOC_TYPES.map(t =>
          `<option value="${t}" ${d.doc_type === t ? "selected" : ""}>${typeLabel(t)}</option>`).join("")}</select></label>
      </div>
      <label>Tags (comma-separated)<input name="tags" value="${esc(d.tags || "")}"></label>
      <label>Linked paper<select name="paper_id">${paperOpts}</select></label>
      <label>Notes<textarea name="notes" rows="2">${esc(d.notes || "")}</textarea></label>
      <div class="form-actions">
        <button type="button" class="btn" id="cancelBtn">Cancel</button>
        <button type="submit" class="btn btn-primary">Save changes</button>
      </div>
    </form>`);
  $("#cancelBtn").addEventListener("click", closeModal);
  $("#docMetaForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = new FormData(e.target);
    const val = (k) => (f.get(k) || "").toString().trim();
    try {
      await api("/api/documents/" + d.id, { method: "PATCH", body: {
        title: val("title"), folder: val("folder"), doc_type: val("doc_type"),
        tags: val("tags"), notes: val("notes"), paper_id: val("paper_id") } });
      toast("Document updated");
      closeModal();
      render();
    } catch (err) { toast(err.message, "err"); }
  });
}

async function renderDocumentDetail(id) {
  let d;
  try { d = await api("/api/documents/" + id); }
  catch (e) { $("#view").innerHTML = errBox("Document not found."); return; }
  $("#view").innerHTML = `
    <a class="back" href="#/documents">← All documents</a>
    <div class="card">
      <div class="detail-head">
        <div><h2>${esc(d.title)}</h2>
          <div class="meta-chips"><span class="badge">${esc(typeLabel(d.doc_type))}</span>
            ${d.folder ? `<span class="badge">${esc(d.folder)}</span>` : ""}</div>
          <div class="docfile">${esc(d.filename)} · ${fmtSize(d.size_bytes)} ·
            sha256 ${esc((d.sha256 || "").slice(0, 12))}…</div></div>
        <div class="head-actions">
          <a class="btn" href="/api/documents/${d.id}/download" target="_blank" rel="noopener">⬇ Download</a>
          <button class="btn" id="newVer">+ New version</button>
          <button class="btn" id="editDoc">Edit details</button>
          <button class="btn btn-danger" id="delDoc">Delete</button>
        </div>
      </div>
      <div class="meta-grid">
        ${[["Current version", "v" + d.version + " of " + d.versions.length],
           ["Tags", d.tags || "—"], ["Folder", d.folder || "—"],
           ["Uploaded", fmtDate(d.created_at)], ["Updated", fmtDate(d.updated_at)]]
          .map(([k, v]) => `<div><span>${esc(k)}</span><b>${esc(v)}</b></div>`).join("")}
      </div>
      ${d.paper_title ? `<div class="notes"><span class="muted small">LINKED PAPER</span>
        <p><a href="#/papers/${d.paper_id}">${esc(d.paper_title)}</a></p></div>` : ""}
      ${d.notes ? `<div class="notes"><span class="muted small">NOTES</span><p>${esc(d.notes)}</p></div>` : ""}
    </div>
    <div class="card"><h3>Version history</h3>
      <div class="table-wrap"><table class="data">
        <thead><tr><th>Version</th><th>File</th><th>Size</th><th>Note</th><th>Recorded</th><th></th></tr></thead>
        <tbody>${d.versions.map(v => `
          <tr><td><b>v${v.version}</b>${v.version === d.version ? ` <span class="badge s-ok">current</span>` : ""}</td>
            <td>${esc(v.filename)}</td>
            <td class="muted">${fmtSize(v.size_bytes)}</td>
            <td>${esc(v.note || "—")}</td>
            <td class="muted">${esc(fmtDate(v.created_at))} · ${esc(v.created_by)}</td>
            <td><a class="btn btn-mini" href="/api/documents/${d.id}/download?version=${v.version}"
              target="_blank" rel="noopener" title="Download this version">⬇</a></td>
          </tr>`).join("")}</tbody></table></div>
    </div>`;
  $("#newVer").addEventListener("click", () => uploadModal(d, true));
  $("#editDoc").addEventListener("click", () => docMetaForm(d));
  $("#delDoc").addEventListener("click", async () => {
    if (!confirm(`Delete "${d.title}" including all ${d.versions.length} stored versions? This cannot be undone.`)) return;
    try {
      await api("/api/documents/" + d.id, { method: "DELETE" });
      toast("Document deleted");
      location.hash = "#/documents";
    } catch (e) { toast(e.message, "err"); }
  });
}

const INTEGRITY_TABS = [
  ["discover", "Discover"],
  ["library", "Library"],
  ["compare", "Compare"],
  ["originality", "Originality"],
  ["drafts", "Drafts"],
];

const INTEGRITY_COPY = {
  discover: {
    title: "Literature discovery",
    body: "Search Crossref, OpenAlex and DOAJ, save sources with their retrieval date, and keep every result traceable.",
    items: ["Source-linked search results", "Saved literature library", "Deduplication by DOI/title",
            "Local search cache to protect API budgets"],
  },
  library: {
    title: "Saved literature library",
    body: "Your collected sources, metadata and notes in one place — no fabricated papers or citations.",
    items: ["Source + retrieval date on every record", "Tags and folders", "Link sources to a paper",
            "Unavailable fields stay labelled unavailable"],
  },
  compare: {
    title: "Comparison matrix",
    body: "Compare authors, methods, datasets and findings side by side. Empty cells stay empty — never guessed.",
    items: ["Editable comparison columns", "Evidence links back to the saved source",
            "Export-ready view", "Gap notes authored by you, not invented"],
  },
  originality: {
    title: "Originality & authorship",
    body: "A local similarity estimate against documents you uploaded, plus a timestamped authorship/AI-use declaration.",
    items: ["Local-library similarity with matched passages", "Coverage limits stated on every result",
            "Authorship/AI-use declaration for the submission pack",
            "Writing-quality report: readability, sentence length, citation completeness"],
    policy: "No AI humanizer or detector evasion. Similarity is an estimate, not a plagiarism verdict, and compares only uploaded documents.",
  },
  drafts: {
    title: "Source-linked drafts",
    body: "Draft sections that can only cite sources from your saved library. Unresolved citations stay explicit placeholders.",
    items: ["Insert citations from saved sources", "Evidence panel beside the draft",
            "Unresolved citation markers", "No generated claims presented as fact"],
  },
};

async function renderIntegrity(arg) {
  const tab = INTEGRITY_TABS.some(([k]) => k === arg) ? arg : "discover";
  const c = INTEGRITY_COPY[tab];
  $("#view").innerHTML = `
    <div class="page-head">
      <div><h2>Literature &amp; Integrity</h2>
        <p class="muted">Discovery, comparison, local similarity and authorship
        declarations — one evidence-linked workspace.</p></div>
    </div>
    <div class="section-tabs">
      ${INTEGRITY_TABS.map(([key, label]) => `
        <a class="tab ${key === tab ? "active" : ""}" href="#/literature/${key}">${esc(label)}</a>`).join("")}
    </div>
    <div class="card empty-state">
      <span class="badge phase-badge2">Phase 4b — planned</span>
      <h3>${esc(c.title)}</h3>
      <p class="muted">${esc(c.body)}</p>
      <ul>${c.items.map(i => `<li>${esc(i)}</li>`).join("")}</ul>
      ${c.policy ? `<p class="muted small notes-doc"><b>Integrity rule:</b>
        ${esc(c.policy)}</p>` : ""}
      <p class="muted small notes-doc">Build order and current status:
      <b>PROJECT_STATUS.md</b> · source permissions: <b>DATA_SOURCES.md</b>.</p>
    </div>`;
}

async function renderSettings() {
  const [me, s] = await Promise.all([api("/api/auth/me"), api("/api/summary")]);
  $("#view").innerHTML = `
    <h2>Settings</h2>
    <div class="two-col">
      <div class="card"><h3>Researcher profile</h3>
        <p class="muted small">Signed in as <b>${esc(me.username)}</b>. Shown on your
        activity history. ORCID profile import arrives in Phase 5 — until then
        the value is stored exactly as entered.</p>
        <form id="profileForm" class="form">
          <label>Display name<input name="display_name" value="${esc(me.display_name || "")}"></label>
          <label>Email<input name="email" value="${esc(me.email || "")}"></label>
          <label>Affiliation<input name="affiliation" value="${esc(me.affiliation || "")}" placeholder="University / lab / company"></label>
          <label>ORCID iD<input name="orcid" value="${esc(me.orcid || "")}" placeholder="0000-0000-0000-0000"></label>
          <label>Bio<textarea name="bio" rows="2">${esc(me.bio || "")}</textarea></label>
          <div class="form-actions"><button class="btn btn-primary" type="submit">Save profile</button></div>
        </form>
      </div>
      <div class="card"><h3>Security</h3>
        <form id="passForm" class="form">
          <label>Current password<input name="current" type="password" required autocomplete="current-password"></label>
          <label>New password<input name="password" type="password" required minlength="8" autocomplete="new-password"></label>
          <label>Confirm new password<input name="confirm" type="password" required minlength="8" autocomplete="new-password"></label>
          <div class="form-actions"><button class="btn btn-primary" type="submit">Change password</button></div>
          <p class="muted small">Changing your password signs out your other sessions.
          Sessions expire automatically after 7 days.</p>
        </form>
        <div class="row-set"><button class="btn btn-danger" id="logoutHere">Log out</button></div>
      </div>
    </div>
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
      <p class="muted small">All research data is stored locally: papers and history
      in <b>data/research_hub.db</b>, uploaded files in <b>data/documents/</b>.
      Uploaded files are outside every web-served directory and reachable only
      through authenticated downloads. Nothing leaves this machine. When AI-assisted
      features arrive (Phase 3+), manuscripts will never be sent to an external
      provider without your explicit consent, and organisation-level AI restrictions
      are planned. See <b>SECURITY_AND_COMPLIANCE.md</b> for the full posture.</p>
    </div>`;
  $("#profileForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = new FormData(e.target);
    try {
      const updated = await api("/api/auth/me", { method: "PATCH", body: {
        display_name: (f.get("display_name") || "").toString().trim(),
        email: (f.get("email") || "").toString().trim(),
        affiliation: (f.get("affiliation") || "").toString().trim(),
        orcid: (f.get("orcid") || "").toString().trim(),
        bio: (f.get("bio") || "").toString().trim() } });
      AUTH.user = updated;
      $("#userChip").textContent = updated.display_name || updated.username;
      toast("Profile saved");
    } catch (err) { toast(err.message, "err"); }
  });
  $("#passForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = new FormData(e.target);
    const cur = (f.get("current") || "").toString();
    const pw = (f.get("password") || "").toString();
    const confirm = (f.get("confirm") || "").toString();
    if (pw !== confirm) { toast("New passwords do not match", "err"); return; }
    try {
      await api("/api/auth/change-password", { method: "POST",
        body: { current_password: cur, new_password: pw } });
      toast("Password changed — other sessions signed out");
      e.target.reset();
    } catch (err) { toast(err.message, "err"); }
  });
  $("#logoutHere").addEventListener("click", async () => {
    try { await api("/api/auth/logout", { method: "POST" }); } catch { /* already out */ }
    AUTH = { setup_required: false, authenticated: false, user: null };
    showAuth();
  });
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

/* ---------- journal finder (Phase 3 part 2) ---------- */

const journalState = { paperId: null, result: null,
                       filters: { license: "", apcFree: false, doajOnly: false } };

async function renderJournals() {
  const papers = await api("/api/papers");
  if (!journalState.paperId || !papers.some(p => p.id === journalState.paperId)) {
    journalState.paperId = papers.length ? papers[0].id : null;
    journalState.result = null;
  }
  const options = papers.map(p =>
    `<option value="${p.id}" ${p.id === journalState.paperId ? "selected" : ""}>` +
    `${esc(p.title)}${p.is_demo ? " (DEMO)" : ""}</option>`).join("");
  $("#view").innerHTML = `
    <div class="page-head">
      <div><h2>Journal Finder</h2>
        <p class="muted">Candidate journals searched in DOAJ and OpenAlex, scored by
        keyword overlap with your paper's text. These are match estimates —
        <b>not acceptance predictions</b>.</p></div>
    </div>
    <div class="card">
      <div class="form">
        <label>Paper<select id="jPaper">${options ||
          `<option value="">No papers yet — add one first</option>`}</select></label>
        <label>Extra text (optional)<textarea id="jExtra" rows="3"
          placeholder="Paste your abstract or a short scope description to sharpen the match"></textarea></label>
        <p class="muted small">Running a search sends only the top keyword terms
        derived from the paper's title, abstract and keywords to DOAJ and
        OpenAlex — never your manuscript or uploaded files. Results are stored
        with source + retrieval date; one run replaces the previous.</p>
        <div class="row-set">
          <button class="btn btn-primary" id="jRun" ${journalState.paperId ? "" : "disabled"}>
            Recommend journals</button>
          <span class="muted small" id="jRunNote"></span>
        </div>
      </div>
    </div>
    <div id="jResults"></div>`;
  $("#jPaper").addEventListener("change", async (e) => {
    journalState.paperId = e.target.value; journalState.result = null;
    $("#jResults").innerHTML = "";
    await loadStoredRecommendations();
  });
  $("#jRun").addEventListener("click", async () => {
    const btn = $("#jRun");
    btn.disabled = true; btn.textContent = "Searching DOAJ + OpenAlex…";
    $("#jRunNote").textContent = "";
    try {
      const r = await api(`/api/papers/${journalState.paperId}/recommend-journals`,
        { method: "POST", body: { extra_text: ($("#jExtra").value || "").trim() } });
      journalState.result = r;
      $("#jExtra").value = "";
      renderJResults();
    } catch (e) { toast(e.message, "err"); }
    btn.disabled = false; btn.textContent = "Recommend journals";
  });
  await loadStoredRecommendations();
}

async function loadStoredRecommendations() {
  if (!journalState.paperId) return;
  try {
    const r = await api(`/api/papers/${journalState.paperId}/recommendations`);
    if (r.recommendation) { journalState.result = r.recommendation; renderJResults(); }
  } catch (e) { /* stored state is optional */ }
}

function jFact(label, value) {
  return (value === null || value === undefined || value === "") ? "" :
    `<div><span>${esc(label)}</span><b>${esc(value)}</b></div>`;
}

function renderJResults() {
  const host = $("#jResults");
  const r = journalState.result;
  if (!r) { host.innerHTML = ""; return; }
  const errs = Object.entries(r.errors || {});
  const parts = [];

  parts.push(`<div class="card"><h3>Analysis</h3>
    <p class="muted small">Salient terms (local lexical analysis — no AI,
    deterministic term frequency):</p>
    <div class="meta-chips">${(r.terms || []).map(t =>
      `<span class="tag-chip">${esc(t)}</span>`).join("")}</div>
    <p class="muted small" style="margin-top:8px">Search queries sent to providers:
    ${esc((r.queries && r.queries.length ? r.queries
           : (r.query ? [r.query] : [])).map(q => `“${q}”`).join(" · "))}
    · run retrieved ${esc(fmtDate(r.retrieved_at))} · stored locally, one run per paper.</p>
    ${errs.length ? `<div class="error-box" style="padding:8px 12px;margin-top:8px">
      ${errs.map(([k, v]) => `<p class="small" style="margin:2px 0"><b>${esc(k)}</b>
      unavailable — ${esc(v)} (no invented results shown)</p>`).join("")}</div>` : ""}
  </div>`);

  const cands = (r.candidates || []).filter(c => {
    if (journalState.filters.doajOnly && !c.is_in_doaj) return false;
    if (journalState.filters.apcFree && c.apc !== false) return false;
    if (journalState.filters.license && c.license !== journalState.filters.license) return false;
    return true;
  });
  const licenses = [...new Set((r.candidates || [])
    .map(c => c.license).filter(Boolean))].sort();

  parts.push(`<div class="card no-print"><div class="toolbar" style="margin:0">
    <select id="jFilterLicense"><option value="">Any license</option>
      ${licenses.map(l => `<option ${l === journalState.filters.license ? "selected" : ""}>${esc(l)}</option>`).join("")}</select>
    <label class="small" style="display:flex;gap:6px;align-items:center">
      <input type="checkbox" id="jFilterAPC" ${journalState.filters.apcFree ? "checked" : ""}>
      No APC only</label>
    <label class="small" style="display:flex;gap:6px;align-items:center">
      <input type="checkbox" id="jFilterDOAJ" ${journalState.filters.doajOnly ? "checked" : ""}>
      DOAJ-listed (open access) only</label>
    <span class="muted small">Showing ${cands.length} of ${(r.candidates || []).length}</span>
  </div></div>`);

  if (!cands.length) {
    parts.push(`<div class="card"><p class="empty">${(r.candidates || []).length
      ? "No candidates match the current filters."
      : "No candidate journals were returned. Add an abstract or keywords and search again."}</p></div>`);
  }

  cands.forEach((c, i) => {
    const refLen = (r.reference_terms || []).length || 8;
    const srcBadges = c.source.split("+").map(s =>
      `<span class="badge ${s === "doaj" ? "s-ok" : "badge"}">${esc(s === "doaj" ? "DOAJ-listed" : "OpenAlex")}</span>`).join(" ");
    const score = c.matched_terms && c.matched_terms.length
      ? `<div class="score-bar"><span style="width:${Math.min(100, c.score_pct)}%"></span></div>
         <span class="muted small">${c.score_pct}% keyword overlap
         (${c.matched_terms.length}/${refLen} terms)</span>`
      : `<span class="muted small">Returned by search for
         “${esc(c.found_by || "")}” — no direct keyword overlap in indexed fields</span>`;
    const facts = [
      jFact("Publisher", c.publisher),
      jFact("License", c.license),
      c.apc === true ? jFact("APC", "Article processing charge applies") :
        (c.apc === false ? jFact("APC", "No APC listed (per DOAJ)") : ""),
      jFact("Peer review", c.review_process),
      jFact("Publication time", c.publication_time_weeks ? `${c.publication_time_weeks} weeks (DOAJ)` : ""),
      jFact("Works indexed (OpenAlex)", c.works_count),
      jFact("Citations received (OpenAlex)", c.cited_by_count),
      jFact("Journal h-index (OpenAlex)", c.h_index),
      jFact("2-yr mean citedness (OpenAlex)", c.mean_citedness_2yr),
      jFact("ISSN", [c.issn, c.eissn].filter(Boolean).join(" / ")),
    ].join("");
    const links = [
      c.source.includes("doaj") && c.url ? `<a href="${esc(c.url)}" target="_blank" rel="noopener">DOAJ page ↗</a>` : "",
      c.homepage ? `<a href="${esc(c.homepage)}" target="_blank" rel="noopener">Homepage ↗</a>` : "",
      c.aims_scope_url ? `<a href="${esc(c.aims_scope_url)}" target="_blank" rel="noopener">Aims &amp; scope ↗</a>` : "",
    ].filter(Boolean).join('<span class="muted"> · </span>');
    parts.push(`<div class="card j-card">
      <div class="j-head"><b>${i + 1}. ${esc(c.title || "Untitled source")}</b>
        ${c.is_in_doaj ? `<span class="badge s-ok">Open access</span>` : ""}${srcBadges}</div>
      <div class="j-score">${score}</div>
      ${(c.matched_terms || []).length ? `<div class="meta-chips">
        ${c.matched_terms.map(t => `<span class="tag-chip">${esc(t)}</span>`).join("")}</div>` : ""}
      <div class="meta-grid">${facts}</div>
      ${links ? `<p style="margin:8px 0 0" class="small">${links}</p>` : ""}
      <p class="muted small" style="margin:6px 0 0">Source: ${esc(c.source)} ·
      retrieved ${esc(fmtDate(c.retrieved_at))} · metrics are real indexed values,
      not acceptance rates or impact factors.</p>
    </div>`);
  });

  host.innerHTML = parts.join("");
  const fl = $("#jFilterLicense"), fa = $("#jFilterAPC"), fd = $("#jFilterDOAJ");
  if (fl) fl.addEventListener("change", e => {
    journalState.filters.license = e.target.value; renderJResults(); });
  if (fa) fa.addEventListener("change", e => {
    journalState.filters.apcFree = e.target.checked; renderJResults(); });
  if (fd) fd.addEventListener("change", e => {
    journalState.filters.doajOnly = e.target.checked; renderJResults(); });
}

/* ---------- router ---------- */

const titles = {
  dashboard: "Dashboard", portfolio: "Portfolio",
  papers: "Papers & Submissions", submissions: "Papers & Submissions",
  documents: "Documents", literature: "Literature & Integrity",
  journals: "Journal Finder", similarity: "Literature & Integrity",
  settings: "Settings",
};

const routes = {
  dashboard: renderDashboard,
  portfolio: renderPortfolio,
  papers: renderPapers,
  submissions: () => renderPapers("submissions"),
  documents: renderDocuments,
  journals: renderJournals,
  literature: renderIntegrity,
  similarity: () => renderIntegrity("compare"),
  settings: renderSettings,
};

function setActiveNav(page) {
  const key = page === "submissions" ? "papers"
    : page === "similarity" ? "literature" : page;
  $$("#sidebar nav a").forEach(a =>
    a.classList.toggle("active", a.dataset.nav === key));
}

async function render() {
  if (!AUTH.authenticated) return;   // hashchange while signed out: auth screen decides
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

window.addEventListener("hashchange", render);

(async function boot() {
  try {
    AUTH = await api("/api/auth/state");
  } catch {
    AUTH = { setup_required: true, authenticated: false, user: null };
  }
  if (!AUTH.authenticated) { showAuth(); return; }
  await enterApp();
})();
