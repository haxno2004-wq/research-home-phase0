/* Researca — frontend (vanilla JS, no frameworks, no build step).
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
  init.headers = { ...init.headers };
  const method = (init.method || "GET").toUpperCase();
  if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
    const match = document.cookie.match(/(?:^|;\s*)rh_csrf=([^;]+)/);
    if (match) init.headers["X-CSRF-Token"] = decodeURIComponent(match[1]);
  }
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
  const icon = $("#themeIcon");
  if (icon) icon.textContent = t === "dark" ? "☀" : "☾";
  const b = $("#themeToggle");
  if (b) b.title = t === "dark" ? "Switch to light theme" : "Switch to dark theme";
}
$("#themeToggle").addEventListener("click", () =>
  applyTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark"));
applyTheme(localStorage.getItem("rh_theme") || "light");

/* ---------- masthead: profile, navigation, global search ---------- */

function profileInitials(name) {
  const parts = String(name || "").trim().split(/\s+/).filter(Boolean);
  if (!parts.length) return "R";
  return (parts.length === 1 ? parts[0].slice(0, 2)
    : parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
}

function updateProfileUI() {
  const u = AUTH.user || {};
  const name = u.display_name || u.username || "Signed in";
  const meta = u.username ? "@" + u.username : "Local account";
  ["#profileName", "#profileMenuName"].forEach(sel => {
    const el = $(sel); if (el) el.textContent = name;
  });
  ["#avatarInitials", "#profileAvatar"].forEach(sel => {
    const el = $(sel); if (el) el.textContent = profileInitials(u.display_name || u.username);
  });
  const metaEl = $("#profileMenuMeta");
  if (metaEl) metaEl.textContent = u.affiliation || meta;
  const subEl = $("#profileSub");
  if (subEl) subEl.textContent = u.affiliation || meta;
  const profileBtn = $("#profileBtn");
  if (profileBtn) profileBtn.setAttribute("aria-label", `Account menu for ${name}`);
  const adminLink = $("#adminMenuLink");
  if (adminLink) adminLink.classList.toggle("hidden", !u.is_admin);
  const commandCenterLink = $("#commandCenterLink");
  if (commandCenterLink) {
    commandCenterLink.classList.toggle("hidden", !u.is_admin);
  }
}

function closeProfileMenu() {
  const menu = $("#profileMenu");
  if (!menu) return;
  menu.classList.add("hidden");
  const btn = $("#profileBtn");
  if (btn) btn.setAttribute("aria-expanded", "false");
}

function closeMobileNav() {
  const nav = $("#topnav");
  if (!nav) return;
  nav.classList.remove("open");
  const btn = $("#navToggle");
  if (btn) {
    btn.setAttribute("aria-expanded", "false");
    btn.setAttribute("aria-label", "Open workspace navigation");
  }
}

function closeSearch() {
  const mast = $("#masthead");
  if (!mast) return;
  mast.classList.remove("search-open");
  const btn = $("#searchToggle");
  if (btn) btn.setAttribute("aria-expanded", "false");
}

$("#searchToggle").addEventListener("click", (e) => {
  e.stopPropagation();
  const open = $("#masthead").classList.toggle("search-open");
  $("#searchToggle").setAttribute("aria-expanded", open ? "true" : "false");
  if (open) $("#globalSearchInput").focus();
});

$("#profileBtn").addEventListener("click", (e) => {
  e.stopPropagation();
  const hidden = $("#profileMenu").classList.toggle("hidden");
  $("#profileBtn").setAttribute("aria-expanded", hidden ? "false" : "true");
});
$$("#profileMenu a").forEach(a => a.addEventListener("click", closeProfileMenu));

$("#logoutBtn").addEventListener("click", async () => {
  closeProfileMenu();
  try { await api("/api/auth/logout", { method: "POST" }); } catch { /* already out */ }
  AUTH = { setup_required: false, authenticated: false, user: null };
  showAuth();
});

$("#navToggle").addEventListener("click", (e) => {
  e.stopPropagation();
  const nav = $("#topnav");
  const rail = $(".side-rail");
  const open = nav.classList.toggle("open");
  const collapsed = rail.classList.toggle("collapsed");
  $("#navToggle").setAttribute("aria-expanded", open ? "true" : "false");
  $("#navToggle").setAttribute("aria-label",
    open ? "Close workspace navigation" : "Open workspace navigation");
  if (collapsed) {
    localStorage.setItem("rh_rail_collapsed", "1");
  } else {
    localStorage.removeItem("rh_rail_collapsed");
  }
  if (open && e.detail === 0) nav.querySelector("a")?.focus();
});
$$("#topnav a").forEach(a => a.addEventListener("click", closeMobileNav));

$("#addPaperBtn").addEventListener("click", () => paperForm());

document.addEventListener("click", (e) => {
  if (!e.target.closest(".profile-menu")) closeProfileMenu();
  if (!e.target.closest("#topnav") && !e.target.closest("#navToggle")) closeMobileNav();
  if (!e.target.closest("#globalSearchForm") && !e.target.closest("#searchToggle")) closeSearch();
});

/* Header search hands the phrase to Literature → Discover, which runs a real
   Crossref + OpenAlex query. Nothing else is transmitted. */
$("#globalSearchForm").addEventListener("submit", (e) => {
  e.preventDefault();
  const q = ($("#globalSearchInput").value || "").trim();
  if (q.length < 2) { toast("Enter at least two characters to search", "err"); return; }
  try { sessionStorage.setItem("rh_pending_search", q); }
  catch { litState.query = q; }
  closeSearch();
  const target = "#/literature/discover";
  if (location.hash === target) render();
  else location.hash = target;
});

$("#notifBtn").addEventListener("click", () => {
  closeProfileMenu();
  openModal(`
    <div class="modal-head"><h3>Notifications</h3>
      <span class="beta-pill">INVITE-ONLY BETA</span></div>
    <p class="muted">There are no notifications to show — and none are simulated.</p>
    <div class="placeholder-note">
      <p><b>Social notifications arrive in Phase 7.</b> Follows, likes, comments and
      mentions are not enabled during the invite-only beta, so this panel never shows
      an unread count or invented activity.</p>
      <p class="muted small">The only social feature right now is a private follow list,
      visible only to you, under Research Home → Following.</p>
    </div>
    <div class="row-set">
      <button class="btn btn-primary" type="button" id="notifFollowing">Open Following feed</button>
      <button class="btn" type="button" id="notifClose">Close</button>
    </div>`);
  $("#notifFollowing").addEventListener("click", () => {
    closeModal();
    homeState.pendingTab = "following";
    if (!location.hash || location.hash === "#/home") render();
    else location.hash = "#/home";
  });
  $("#notifClose").addEventListener("click", closeModal);
});

$("#mailBtn").addEventListener("click", () => {
  closeProfileMenu();
  openModal(`
    <div class="modal-head"><h3>Messages</h3>
      <span class="beta-pill">INVITE-ONLY BETA</span></div>
    <p class="muted">There is no inbox and no message count.</p>
    <div class="placeholder-note">
      <p><b>Direct messages are not enabled during the invite-only beta.</b> Researca
      Research Hub does not invent messages or unread badges. Messaging is planned
      for Phase 7 together with public researcher profiles.</p>
      <p class="muted small">To discuss a paper, use your own email or institutional
      channels. Research Hub never sends your files anywhere.</p>
    </div>
    <div class="row-set">
      <button class="btn" type="button" id="mailClose">Close</button>
    </div>`);
  $("#mailClose").addEventListener("click", closeModal);
});

/* ---------- toasts & modals ---------- */

function toast(msg, kind = "ok") {
  const el = document.createElement("div");
  el.className = "toast " + kind;
  el.textContent = msg;
  $("#toastHost").appendChild(el);
  setTimeout(() => { el.classList.add("gone"); setTimeout(() => el.remove(), 350); }, 3200);
}

let modalReturnFocus = null;

function openModal(html) {
  modalReturnFocus = document.activeElement;
  $("#modalHost").innerHTML =
    `<div class="modal" id="modalBack" role="dialog" aria-modal="true">
      <div class="panel" tabindex="-1">${html}</div></div>`;
  const back = $("#modalBack");
  const heading = back.querySelector(".modal-head h2, .modal-head h3, h2, h3");
  if (heading) {
    if (!heading.id) heading.id = "modalTitle";
    back.setAttribute("aria-labelledby", heading.id);
  }
  document.body.classList.add("modal-open");
  back.addEventListener("mousedown", (e) => {
    if (e.target.id === "modalBack") closeModal();
  });
  back.addEventListener("keydown", trapModalFocus);
  const panel = back.querySelector(".panel");
  const first = panel.querySelector(
    "input:not([disabled]),select:not([disabled]),textarea:not([disabled])," +
    "button:not([disabled]),a[href]");
  (first || panel).focus();
  return back;
}

function trapModalFocus(e) {
  if (e.key !== "Tab") return;
  const back = e.currentTarget;
  const nodes = [...back.querySelectorAll(
    "a[href],button:not([disabled]),input:not([disabled])," +
    "select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex='-1'])")]
    .filter(el => el.offsetParent !== null);
  if (!nodes.length) return;
  const first = nodes[0], last = nodes[nodes.length - 1];
  if (e.shiftKey && document.activeElement === first) {
    e.preventDefault(); last.focus();
  } else if (!e.shiftKey && document.activeElement === last) {
    e.preventDefault(); first.focus();
  }
}

function closeModal() {
  const host = $("#modalHost");
  if (!host || !host.firstChild) return;
  host.innerHTML = "";
  document.body.classList.remove("modal-open");
  if (modalReturnFocus && document.contains(modalReturnFocus)) {
    modalReturnFocus.focus();
  }
  modalReturnFocus = null;
}
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    const returnToNavToggle = !document.body.classList.contains("modal-open")
      && $("#topnav")?.classList.contains("open");
    closeModal(); closeProfileMenu(); closeMobileNav(); closeSearch();
    if (returnToNavToggle) $("#navToggle")?.focus();
  }
});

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
  if (mode === "register") return `
    <div class="auth-form-head">
      <p class="eyebrow">Invitation</p>
      <h2>Create your account</h2>
      <p class="muted small">Your administrator issued a one-time invite code.
      It expires and can be used only once.</p>
    </div>
    <form id="authForm" class="form">
      <label>Invite code *<input name="code" required autocomplete="off" spellcheck="false" placeholder="hx_…"></label>
      <label>Username *<input name="username" required autocomplete="username"></label>
      <label>Display name<input name="display_name" placeholder="Dr. Jane Doe"></label>
      <label>Email<input name="email" type="email" placeholder="you@university.edu"></label>
      <label>Password *<input name="password" type="password" required minlength="8" autocomplete="new-password"></label>
      <label>Confirm password *<input name="confirm" type="password" required autocomplete="new-password"></label>
      <div class="form-actions"><button class="btn btn-primary" type="submit">Create researcher account</button></div>
    </form>
    <p class="auth-switch">Already have an account?
      <button type="button" class="linklike" data-auth-mode="login">Sign in</button></p>`;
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
    </form>
    <p class="auth-switch">Have an invite code?
      <button type="button" class="linklike" data-auth-mode="register">Create your account</button></p>`;
}

function wireAuthForm() {
  const host = $("#authFormHost");
  const form = $("#authForm");
  if (!form) return;
  $$("[data-auth-mode]", host).forEach(btn => btn.addEventListener("click", () => {
    host.innerHTML = authFormHTML(btn.dataset.authMode);
    const err = $("#authErr");
    if (err) err.classList.add("hidden");
    wireAuthForm();
  }));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = new FormData(e.target);
    const val = (k) => (f.get(k) || "").toString();
    const mode = AUTH.setup_required ? "setup"
      : form.querySelector('[name="code"]') ? "register" : "login";
    const errEl = $("#authErr");
    errEl.classList.add("hidden");
    try {
      if (mode !== "login" && val("password") !== val("confirm")) {
        throw new Error("Passwords do not match");
      }
      const endpoint = mode === "setup" ? "/api/auth/setup"
        : mode === "register" ? "/api/auth/register" : "/api/auth/login";
      const body = mode === "setup"
        ? { username: val("username").trim(), password: val("password"),
            display_name: val("display_name").trim(), email: val("email").trim() }
        : mode === "register"
        ? { code: val("code").trim(), username: val("username").trim(),
            password: val("password"), display_name: val("display_name").trim(),
            email: val("email").trim() }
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

function showAuth() {
  $("#appShell").classList.add("hidden");
  const v = $("#authView");
  v.classList.remove("hidden");
  v.innerHTML = `
    <div class="auth-card">
      <aside class="auth-aside">
        <div class="auth-brand">
          <svg viewBox="0 0 32 32" class="brand-mark" aria-hidden="true">
            <rect x="4" y="4" width="24" height="24" rx="5" fill="none"
              stroke="currentColor" stroke-width="1.8"/>
            <path d="M8 8v16h8M8 16h8" stroke="currentColor"
              stroke-width="2" stroke-linecap="round"/>
          </svg>
          <div class="brand-text"><b>Researca</b><span>Research Hub</span></div>
        </div>
        <p class="eyebrow light">A private scholarly workspace</p>
        <h1>A workspace for research you can trace.</h1>
        <p class="auth-lead">Find literature, organize manuscripts, and prepare
        journal submissions with the source history kept in view.</p>
        <div class="auth-map" aria-hidden="true">
          <svg viewBox="0 0 520 142" role="presentation">
            <path class="map-link" d="M90 72h112m20 0h84m20 0h96M153 43l35 22m130-23-35 22M302 92l-20-16"/>
            <rect class="map-node map-node-source" x="22" y="49" width="68" height="46" rx="5"/>
            <rect class="map-node" x="202" y="36" width="104" height="72" rx="6"/>
            <rect class="map-node" x="422" y="49" width="76" height="46" rx="5"/>
            <circle class="map-point" cx="132" cy="43" r="5"/><circle class="map-point" cx="282" cy="41" r="5"/>
            <circle class="map-point" cx="282" cy="99" r="5"/><circle class="map-point" cx="352" cy="72" r="5"/>
            <path class="map-page" d="M230 55h48M230 67h48M230 79h34M230 91h42"/>
          </svg>
          <span>Source → record → decision</span>
        </div>
        <ul class="auth-points">
          <li><b>Discover</b> literature from Crossref and OpenAlex</li>
          <li><b>Explore</b> recorded citation links and journal facts</li>
          <li><b>Keep</b> manuscript files on this installation</li>
        </ul>
        <p class="auth-aside-foot">Private by design. Uploaded manuscripts are
        never sent to external providers.</p>
      </aside>
      <section class="auth-panel">
        <div id="authFormHost">${authFormHTML(AUTH.setup_required ? "setup" : "login")}</div>
        <p class="auth-err hidden" id="authErr"></p>
        <p class="auth-foot">Access is by invitation during the beta. ORCID
        profile import is available after sign-in; institutional SSO is not
        enabled yet.</p>
      </section>
    </div>`;
  wireAuthForm();
}

function renderAnnouncement() {
  const el = $("#announceBanner");
  if (!el) return;
  const message = typeof AUTH.announcement === "string" ? AUTH.announcement.trim() : "";
  const maintenance = Boolean(AUTH.maintenance);
  if (!message && !maintenance) {
    el.classList.add("hidden");
    el.innerHTML = "";
    return;
  }
  const parts = [];
  if (maintenance) parts.push("<b>Maintenance mode.</b> Some workspace actions are temporarily unavailable.");
  if (message) parts.push(`<b>Announcement:</b> ${esc(message)}`);
  el.innerHTML = parts.join(" ");
  el.classList.remove("hidden");
}

async function enterApp() {
  $("#authView").classList.add("hidden");
  $("#appShell").classList.remove("hidden");
  updateProfileUI();
  if (AUTH.announcement === undefined || AUTH.maintenance === undefined) {
    try {
      AUTH = { ...AUTH, ...(await api("/api/auth/state")) };
    } catch { /* the workspace still loads without the banner */ }
  }
  renderAnnouncement();
  await loadLifecycle();
  await render({ transition: false });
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

/* Rows that navigate on click must also work from the keyboard. */
function bindRowLinks(selector) {
  $$(selector).forEach(tr => {
    tr.tabIndex = 0;
    tr.setAttribute("role", "link");
    tr.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        tr.click();
      }
    });
  });
}

/* ---------- research home feed (Phase 4c) ---------- */

const homeState = {
  tab: "latest",
  pendingTab: "",
  latest: null,
  following: null,
  followingStale: false,
  summary: null,
};

function fmtDateTime(iso) {
  if (!iso) return "time unavailable";
  const d = new Date(iso);
  if (isNaN(d.getTime())) return String(iso).slice(0, 10);
  return d.toLocaleString(undefined, {
    day: "numeric", month: "short", year: "numeric",
    hour: "2-digit", minute: "2-digit",
  });
}

function homeFeed() {
  return homeState.tab === "following" ? homeState.following : homeState.latest;
}

function homeFollowSet() {
  const r = homeFeed();
  return new Set(((r && r.follows) || []).map(f => f.openalex_id));
}

function homeAuthorChip(author, feedKey, itemIndex, authorIndex) {
  const followed = homeFollowSet().has(author.openalex_id);
  return `<span class="author-chip">
    <span class="author-chip-name">${esc(author.name)}</span>
    ${author.institution ? `<span class="author-chip-inst">${esc(author.institution)}</span>` : ""}
    ${author.orcid ? `<a class="chip-orcid" href="https://orcid.org/${esc(author.orcid)}"
      target="_blank" rel="noopener" title="ORCID iD">iD</a>` : ""}
    ${followed
      ? `<span class="chip-following">Following</span>`
      : author.openalex_id
        ? `<button class="chip-follow" data-feed-follow="${feedKey}:${itemIndex}:${authorIndex}"
            title="Follow this researcher — private to this installation">+ Follow</button>`
        : `<span class="chip-noid" title="OpenAlex has no stable author ID for this authorship, so it cannot be followed">no author ID</span>`}
  </span>`;
}

function homeFeedCard(item, index, feedKey) {
  const details = item.author_details || [];
  const names = details.map(a => a.name).filter(Boolean);
  const authorLine = names.length
    ? names.slice(0, 10).join(", ") + (names.length > 10 ? " et al." : "")
    : (item.authors || "Authors unavailable");
  const doi = item.doi || "";
  const link = item.url || (doi ? "https://doi.org/" + encodeURIComponent(doi) : item.oa_id || "");
  const date = item.publication_date || item.year || "";
  const typeLabel = item.type === "review" ? "Review"
    : item.type === "article" ? "Article" : (item.type || "Work");
  return `<article class="feed-item">
    <div class="feed-item-top">
      <span class="feed-type">${esc(typeLabel)}</span>
      ${item.open_access ? `<span class="feed-oa">Open access</span>` : ""}
      <span class="muted small">${esc(item.venue || "Venue unavailable")}${date
        ? `, ${esc(fmtDate(date))}` : ""}${item.citations_openalex != null
        ? `; cited ${esc(item.citations_openalex)}× by OpenAlex` : ""}</span>
    </div>
    <h3 class="feed-title">${link
      ? `<a href="${esc(link)}" target="_blank" rel="noopener">${esc(item.title || "Title unavailable")}</a>`
      : esc(item.title || "Title unavailable")}</h3>
    <p class="feed-authors">${esc(authorLine)}</p>
    ${item.abstract ? `<details class="lit-abstract"><summary>Abstract (from OpenAlex, CC0)</summary>
      <p>${esc(item.abstract)}</p></details>` : ""}
    ${details.length ? `<div class="author-strip">
      ${details.slice(0, 4).map((a, ai) => homeAuthorChip(a, feedKey, index, ai)).join("")}
      ${details.length > 4 ? `<span class="muted small author-more">+${details.length - 4} more</span>` : ""}
    </div>` : ""}
    <div class="feed-foot">
      <span class="muted small">Source: OpenAlex. Retrieved ${esc(fmtDateTime(item.retrieved_at))}.</span>
      <span class="row-set">
        ${doi ? `<a class="btn btn-mini" href="https://doi.org/${esc(doi)}" target="_blank"
          rel="noopener">DOI</a>` : ""}
        <button class="btn btn-mini btn-primary" data-feed-save="${feedKey}:${index}">Save to library</button>
      </span>
    </div>
  </article>`;
}

function homeLatestMeta(r) {
  if (r.mode === "personalized") {
    const terms = (r.queries || []).map(q => `“${q}”`).join(", ");
    return `Matched to your research terms${terms ? ": " + terms : ""}. Works from
      the last ${r.window_days} days, ranked by OpenAlex relevance.`;
  }
  if (r.mode === "broad-fallback") {
    return `No recent works matched your saved research terms, so this is a broad
      recent-articles feed (last ${r.window_days} days). Nothing is hidden — use
      Literature Discover to search directly.`;
  }
  return `No research signal yet (no real papers or saved sources), so this is a
    broad feed of recent articles across all fields (last ${r.window_days} days).
    Add a paper or save a source to personalize it.`;
}

function homeFreshness(r) {
  if (!r || !r.retrieved_at) return "";
  const age = (Date.now() - new Date(r.retrieved_at).getTime()) / 60000;
  const cool = Math.max(0, Math.round((r.refresh_cooldown_minutes || 15) - age));
  return `Retrieved ${fmtDateTime(r.retrieved_at)}${r.cached ? " (cached)" : ""}. `
    + `${cool > 0 ? `Refresh available in ${cool} min` : "Refresh available now"}. `
    + `Results cached up to ${r.cache_hours || 6} h.`;
}

function homeErrorsHTML(r) {
  const errs = Object.entries((r && r.errors) || {});
  if (!errs.length) return "";
  return `<div class="notice bad">
    ${r.stale ? "Live data could not be loaded, so the last cached results are shown. "
              : "Live data could not be loaded — nothing is simulated. "}
    ${errs.map(([p, m]) => `<b>${esc(p === "openalex" ? "OpenAlex" : p)}:</b> ${esc(m)}`).join("<br>")}
  </div>`;
}

function homeLatestHTML() {
  const r = homeState.latest;
  if (!r) return `<div class="card"><div class="loading">Loading research feed…</div></div>`;
  const items = r.items || [];
  const empty = `<div class="card empty-state"><h3>No recent works to show</h3>
    <p class="muted">${Object.keys(r.errors || {}).length
      ? "The provider did not return data, so there is nothing to display — no placeholder papers are created."
      : "No recent articles or reviews matched in the current window."}</p>
    <p class="muted small">Try Literature Discover for a direct search, or add your
    own paper so the feed can follow your field.</p></div>`;
  return `<div class="feed-status">
      <p class="muted small">${esc(homeLatestMeta(r))}</p>
      <p class="muted small">${esc(homeFreshness(r))}</p>
    </div>
    ${homeErrorsHTML(r)}
    ${items.length
      ? `<div class="feed-list">${items.map((it, i) => homeFeedCard(it, i, "latest")).join("")}</div>`
      : empty}
    <p class="notice home-disclaimer">${esc(r.disclaimer || "")}</p>`;
}

function homeFollowingHTML() {
  const r = homeState.following;
  if (!r) return `<div class="card"><div class="loading">Loading followed researchers…</div></div>`;
  const follows = r.follows || [];
  if (!follows.length) {
    return `<div class="card empty-state"><h3>No researchers followed yet</h3>
      <p class="muted">Follow authors from the Latest tab or from the suggestions in
      the right rail. Follows are private and local to this installation — no public
      profile, follower count, likes or comments in the beta.</p>
      <div class="row-set"><a class="btn btn-primary" href="#/home"
        data-home-tab-link="latest">Browse latest works</a></div></div>`;
  }
  const followRows = follows.map(f => `<span class="follow-chip">
      <span><b>${esc(f.display_name)}</b>
        ${f.institution ? ` <span class="muted small">, ${esc(f.institution)}</span>` : ""}
        ${f.orcid ? ` <a class="small" href="https://orcid.org/${esc(f.orcid)}"
          target="_blank" rel="noopener">ORCID</a>` : ""}</span>
      <button class="btn btn-mini btn-danger" data-unfollow="${esc(f.id)}"
        title="Stop following — affects only your private local list">Unfollow</button>
    </span>`).join("");
  const items = r.items || [];
  const empty = `<div class="card empty-state"><h3>No recent works from your followed researchers</h3>
    <p class="muted">${Object.keys(r.errors || {}).length
      ? "The provider did not return data — nothing is simulated."
      : `No articles or reviews found in the last ${r.window_days || 180} days for the researchers you follow.`}</p></div>`;
  return `<div class="card follow-manage">
      <div class="rail-head"><h3>Researchers you follow</h3>
        <span class="muted small">${follows.length} of ${r.follow_limit || 20}</span></div>
      <div class="follow-chip-list">${followRows}</div>
    </div>
    ${homeState.followingStale ? `<div class="notice">
      Your follow list changed since these results were loaded.
      <button class="btn btn-mini" id="followStaleRefresh">Refresh following feed</button>
    </div>` : ""}
    <div class="feed-status">
      <p class="muted small">Recent works from the researchers you follow,
      newest first, across the last ${r.window_days || 180} days. ${esc(homeFreshness(r))}</p>
    </div>
    ${homeErrorsHTML(r)}
    ${items.length
      ? `<div class="feed-list">${items.map((it, i) => homeFeedCard(it, i, "following")).join("")}</div>`
      : empty}
    <p class="notice home-disclaimer">${esc(r.disclaimer || "")}</p>`;
}

function homeDeadlineInfo(iso) {
  const unknown = { month: "—", day: "—", days: null };
  const match = String(iso || "").match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (!match) return unknown;
  const [year, month, day] = [Number(match[1]), Number(match[2]), Number(match[3])];
  const d = new Date(Date.UTC(year, month - 1, day));
  // Reject rolled-over dates (2026-02-31 must stay unknown, not become Mar 3).
  if (isNaN(d.getTime())
      || d.getUTCFullYear() !== year
      || d.getUTCMonth() !== month - 1
      || d.getUTCDate() !== day) return unknown;
  const now = new Date();
  const today = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate());
  return {
    month: d.toLocaleString(undefined, { month: "short", timeZone: "UTC" }).toUpperCase(),
    day: String(d.getUTCDate()),
    days: Math.round((d.getTime() - today) / 86400000),
  };
}

function homeDeadlinePill(days) {
  if (days === null || days === undefined) return "";
  const label = days <= 0 ? "Due today" : days === 1 ? "In 1 day" : `In ${days} days`;
  const tone = days <= 7 ? "soon" : days <= 30 ? "near" : "later";
  return `<span class="deadline-pill ${tone}">${esc(label)}</span>`;
}

function homeRailHTML() {
  const s = homeState.summary;
  const r = homeState.latest;
  const suggestions = (r && r.suggested_authors) || [];
  const upcoming = (s && s.upcoming_deadlines) || [];
  const pipeline = s ? [
    ["Preparing", s.buckets.preparing],
    ["Submitted", s.buckets.submitted],
    ["In revision", s.buckets.revision],
    ["Decided", s.buckets.decided],
    ["Published", s.buckets.published],
  ] : [];
  return `
    <section class="card rail-card rail-projects">
      <div class="rail-head"><div><h3>Manuscript pipeline</h3>
        <p class="rail-sub muted small">Your manuscripts, by pipeline stage.</p></div>
        <a href="#/papers">Open papers</a></div>
      ${s && s.total_papers ? `<div class="rail-project-list">${pipeline.map(([name, count]) => `
        <a class="rail-project-row" href="#/papers">
          <span class="rail-folder" aria-hidden="true"><svg viewBox="0 0 24 24">
            <path d="M3.5 7.5a1 1 0 0 1 1-1h4l2 2h9a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1h-15a1 1 0 0 1-1-1z"/>
          </svg></span>
          <span class="rail-project-name"><b>${esc(name)}</b>
            <span>${esc(String(count))} manuscript${count === 1 ? "" : "s"}</span></span>
          <span class="rail-project-count">${count}</span>
        </a>`).join("")}</div>`
        : `<div class="rail-empty"><p class="muted small">No manuscripts recorded yet. A paper you
             add becomes a project record here — nothing is pre-filled.</p>
           <a class="btn btn-mini" href="#/papers">Add your first paper</a></div>`}
    </section>
    <section class="card rail-card rail-deadlines">
      <div class="rail-head"><h3>Upcoming deadlines</h3>
        <a href="#/portfolio">View all</a></div>
      ${upcoming.length ? `<div class="deadline-list">${upcoming.slice(0, 3).map(d => {
        const info = homeDeadlineInfo(d.revision_deadline);
        return `<a class="deadline-row" href="#/papers/${esc(d.id)}">
          <span class="deadline-date"><span>${esc(info.month)}</span><b>${esc(info.day)}</b></span>
          <span class="deadline-body"><b>${esc(d.title)}</b>
            <span>${esc(d.journal_name || "Journal not recorded")}</span></span>
          ${homeDeadlinePill(info.days)}
        </a>`;
      }).join("")}</div>`
        : `<p class="muted small rail-empty-text">No revision deadlines recorded. Add one to a
             submission and it appears here — no dates are invented.</p>`}
    </section>
    <section class="rail-card rail-integrity">
      <svg class="rail-integrity-mark" viewBox="0 0 24 24" aria-hidden="true">
        <path d="M12 3.2 5.2 6v5.1c0 4.4 2.9 7.4 6.8 8.8 3.9-1.4 6.8-4.4 6.8-8.8V6z"/>
        <path d="m9.2 11.8 2 2 3.7-3.9"/>
      </svg>
      <h3>Research with confidence</h3>
      <p>Originality scans and source checks run on this machine. Scores are review signals,
      never plagiarism verdicts.</p>
      <a href="#/literature/originality">Open integrity checks <span aria-hidden="true">→</span></a>
    </section>
    ${suggestions.length ? `<section class="card rail-card rail-follow">
      <div class="rail-head"><h3>Researchers to follow</h3></div>
      <p class="rail-sub muted small">Suggested from authors on this page. Follows stay private and local.</p>
      <div class="suggest-list">${suggestions.map((a, i) => `
        <div class="suggest-row">
          <span class="avatar avatar-sm" aria-hidden="true">${esc(initialsOf(a.display_name))}</span>
          <div class="suggest-name"><b>${esc(a.display_name)}</b>
            ${a.institution ? `<span class="muted small">${esc(a.institution)}</span>` : ""}</div>
          <button class="btn btn-mini" data-suggest-follow="${i}">Follow</button>
        </div>`).join("")}</div>
    </section>` : ""}
    ${r ? `<details class="rail-source">
      <summary>Feed source &amp; limits</summary>
      <p class="muted small">OpenAlex open metadata (CC0), cached ${r.cache_hours || 6} h;
      manual refresh every ${r.refresh_cooldown_minutes || 15} min. “Latest” means
      recently published or indexed by the provider — coverage varies by field and
      publisher. Google Scholar and ResearchGate are not scraped.</p>
      <p class="muted small">${r.usage
        ? `OpenAlex calls today: ${esc(r.usage.used)} / ${esc(r.usage.limit)}`
        : "OpenAlex quota usage is shown on the Recent works tab."}</p>
    </details>` : ""}`;
}

function homeRefreshToast(r) {
  if (r.errors && Object.keys(r.errors).length) {
    toast(r.stale ? "OpenAlex unavailable — showing cached results"
                  : "OpenAlex unavailable — nothing was simulated", "err");
  } else if (r.cooldown_seconds > 0) {
    toast(`Refresh limit: try again in ${Math.max(1, Math.ceil(r.cooldown_seconds / 60))} min`);
  } else {
    toast("Feed refreshed from OpenAlex");
  }
}

function paintHome() {
  const area = $("#homeFeedArea");
  if (!area) return;
  $$("#homeTabs [data-home-tab]").forEach(a => {
    const current = a.dataset.homeTab === homeState.tab;
    a.classList.toggle("active", current);
    if (current) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  const followCount = (homeState.following && (homeState.following.follows || []).length)
    || (homeState.latest && homeState.latest.followed_count) || 0;
  const countEl = $("#homeFollowCount");
  if (countEl) countEl.textContent = followCount ? ` (${followCount})` : "";
  const btn = $("#homeRefresh");
  if (btn) {
    btn.disabled = false;
    btn.textContent = homeState.tab === "following" ? "Refresh following" : "Refresh feed";
  }
  area.innerHTML = homeState.tab === "following" ? homeFollowingHTML() : homeLatestHTML();
  $("#homeRail").innerHTML = homeRailHTML();
  bindHomeDynamic();
}

async function homeSwitchTab(tab) {
  if (tab === homeState.tab) return;
  homeState.tab = tab;
  paintHome();
  if (tab === "following" && !homeState.following) {
    if (await ensureFollowingLoaded() && homeState.tab === "following") paintHome();
  }
}

async function ensureFollowingLoaded() {
  if (homeState.following) return true;
  try {
    homeState.following = await api("/api/feed/following");
    return true;
  } catch (e) {
    const area = $("#homeFeedArea");
    if (area && homeState.tab === "following") area.innerHTML = errBox(e.message);
    return false;
  }
}

async function homeRefresh() {
  const btn = $("#homeRefresh");
  if (btn && btn.disabled) return;
  if (btn) { btn.disabled = true; btn.textContent = "Refreshing…"; }
  const tab = homeState.tab;
  try {
    const r = await api(tab === "following" ? "/api/feed/following/refresh" : "/api/feed/refresh",
      { method: "POST" });
    homeState[tab] = r;
    if (tab === "following") homeState.followingStale = false;
    homeRefreshToast(r);
  } catch (e) {
    toast(e.message, "err");
  }
  paintHome();
}

async function homeSave(btn) {
  const [feedKey, idxRaw] = btn.dataset.feedSave.split(":");
  const r = feedKey === "following" ? homeState.following : homeState.latest;
  const item = r && (r.items || [])[Number(idxRaw)];
  if (!item) return;
  btn.disabled = true;
  try {
    const saved = await api("/api/lit/library", { method: "POST", body: {
      title: item.title, doi: item.doi, authors: item.authors, year: item.year,
      venue: item.venue, abstract: item.abstract, url: item.url,
      source: "openalex", external_id: item.external_id,
      retrieved_at: item.retrieved_at,
    }});
    if (saved.duplicate) { toast("Already in your library"); btn.textContent = "In library"; }
    else { toast("Saved to library"); btn.textContent = "Saved ✓"; }
  } catch (e) { toast(e.message, "err"); btn.disabled = false; }
}

function homeApplyFollow(f) {
  for (const key of ["latest", "following"]) {
    const r = homeState[key];
    if (!r) continue;
    if (!(r.follows || []).some(x => x.id === f.id)) {
      r.follows = [f, ...(r.follows || [])];
      r.followed_count = (r.followed_count || 0) + 1;
      if (key === "following") homeState.followingStale = true;
    }
  }
  if (homeState.latest) {
    homeState.latest.suggested_authors = (homeState.latest.suggested_authors || [])
      .filter(a => a.openalex_id !== f.openalex_id);
  }
}

async function homeFollow(author, btn) {
  if (!author || !author.openalex_id) { toast("This author has no stable OpenAlex ID", "err"); return; }
  // Suggested authors carry display_name; feed author details carry name.
  const displayName = (author.display_name || author.name || "").trim();
  if (!displayName) {
    toast("This author has no display name in the feed", "err");
    if (btn) btn.disabled = false;
    return;
  }
  if (btn) btn.disabled = true;
  try {
    const r = await api("/api/feed/follows", { method: "POST", body: {
      openalex_id: author.openalex_id, display_name: displayName,
      orcid: author.orcid || "", institution: author.institution || "",
    }});
    toast(r.duplicate ? "Already following this researcher"
                      : `Following ${displayName} — private to you`);
    homeApplyFollow(r);
    paintHome();
  } catch (e) {
    toast(e.message, "err");
    if (btn) btn.disabled = false;
  }
}

function homeFollowSuggestion(btn) {
  const r = homeState.latest;
  const author = r && (r.suggested_authors || [])[Number(btn.dataset.suggestFollow)];
  homeFollow(author, btn);
}

function homeFollowFeedAuthor(btn) {
  const [feedKey, itemIdx, authorIdx] = btn.dataset.feedFollow.split(":");
  const r = feedKey === "following" ? homeState.following : homeState.latest;
  const item = r && (r.items || [])[Number(itemIdx)];
  const author = item && (item.author_details || [])[Number(authorIdx)];
  homeFollow(author, btn);
}

async function homeUnfollow(btn) {
  const id = btn.dataset.unfollow;
  if (!confirm("Stop following this researcher? This affects only your private local list.")) return;
  btn.disabled = true;
  try {
    await api("/api/feed/follows/" + encodeURIComponent(id), { method: "DELETE" });
    for (const key of ["latest", "following"]) {
      const r = homeState[key];
      if (!r) continue;
      const hit = (r.follows || []).find(f => f.id === id);
      r.follows = (r.follows || []).filter(f => f.id !== id);
      if (hit) r.followed_count = Math.max(0, (r.followed_count || 1) - 1);
      if (key === "following") homeState.followingStale = true;
    }
    toast("Unfollowed — private list updated");
    paintHome();
  } catch (e) { toast(e.message, "err"); btn.disabled = false; }
}

function bindHomeDynamic() {
  $$("#homeFeedArea [data-feed-save]").forEach(btn =>
    btn.addEventListener("click", () => homeSave(btn)));
  $$("#homeFeedArea [data-feed-follow]").forEach(btn =>
    btn.addEventListener("click", () => homeFollowFeedAuthor(btn)));
  $$("#homeFeedArea [data-unfollow]").forEach(btn =>
    btn.addEventListener("click", () => homeUnfollow(btn)));
  $$("[data-suggest-follow]").forEach(btn =>
    btn.addEventListener("click", () => homeFollowSuggestion(btn)));
  $$("[data-home-tab-link]").forEach(a => a.addEventListener("click", (e) => {
    e.preventDefault();
    homeSwitchTab(a.dataset.homeTabLink);
  }));
  const stale = $("#followStaleRefresh");
  if (stale) stale.addEventListener("click", homeRefresh);
}

function homeHeroHTML() {
  return `<section class="home-hero" aria-labelledby="homeHeroTitle">
    <div class="home-hero-copy">
      <p class="home-hero-eyebrow">Your research journey, all in one place</p>
      <h2 id="homeHeroTitle">Discover. Organise. Create.</h2>
      <p class="home-hero-lead">From first search to final decision — trace every source,
      move manuscripts through their stages, and check integrity without sending your
      work off this machine.</p>
      <div class="home-hero-actions">
        <a class="home-hero-cta" href="#/literature/discover">Explore your research
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h13M13 6l6 6-6 6"/></svg></a>
        <a class="home-hero-link" href="#/papers">Open workspace</a>
      </div>
    </div>
    <div class="home-hero-art" aria-hidden="true">
      <svg viewBox="0 0 620 400" preserveAspectRatio="xMidYMax slice" focusable="false">
        <defs>
          <linearGradient id="homeHeroGlass" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stop-color="#4EA9B8" stop-opacity=".5"/>
            <stop offset="1" stop-color="#0B3D4A" stop-opacity=".08"/>
          </linearGradient>
          <linearGradient id="homeHeroDesk" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stop-color="#16525E"/><stop offset="1" stop-color="#082B38"/>
          </linearGradient>
          <radialGradient id="homeHeroGlow" cx=".58" cy=".3" r=".68">
            <stop offset="0" stop-color="#05BDAE" stop-opacity=".3"/>
            <stop offset="1" stop-color="#05BDAE" stop-opacity="0"/>
          </radialGradient>
        </defs>
        <rect width="620" height="400" fill="url(#homeHeroGlow)"/>
        <g opacity=".8">
          <rect x="348" y="26" width="238" height="208" rx="12" fill="url(#homeHeroGlass)"
            stroke="#65C9D2" stroke-opacity=".34"/>
          <path d="M467 26v208M348 130h238" stroke="#8ADEE2" stroke-opacity=".28"/>
          <path d="M372 212c20-44 38-48 60-12M474 96c16-27 32-30 47-8"
            fill="none" stroke="#5CC4BC" stroke-opacity=".38" stroke-width="2"/>
        </g>
        <g stroke="#32707C" stroke-opacity=".6">
          <path d="M28 108h268M28 180h268M28 252h268" stroke-width="2"/>
        </g>
        <g>
          <rect x="46" y="74" width="12" height="34" rx="2" fill="#2C7F8D"/>
          <rect x="62" y="66" width="10" height="42" rx="2" fill="#3F9AA4"/>
          <rect x="76" y="80" width="14" height="28" rx="2" fill="#1E6170"/>
          <rect x="96" y="70" width="9" height="38" rx="2" fill="#C9A24B"/>
          <rect x="112" y="78" width="12" height="30" rx="2" fill="#2B6E86"/>
          <rect x="132" y="72" width="10" height="36" rx="2" fill="#4E8D7C"/>
          <rect x="148" y="82" width="13" height="26" rx="2" fill="#B7D7D5"/>
          <rect x="46" y="146" width="11" height="34" rx="2" fill="#3F9AA4"/>
          <rect x="61" y="154" width="14" height="26" rx="2" fill="#1E6170"/>
          <rect x="79" y="142" width="9" height="38" rx="2" fill="#C9A24B"/>
          <rect x="94" y="150" width="12" height="30" rx="2" fill="#2B6E86"/>
          <rect x="110" y="146" width="10" height="34" rx="2" fill="#4E8D7C"/>
          <rect x="46" y="218" width="14" height="34" rx="2" fill="#2C7F8D"/>
          <rect x="64" y="226" width="9" height="26" rx="2" fill="#C9A24B"/>
          <rect x="79" y="212" width="12" height="40" rx="2" fill="#3F9AA4"/>
          <rect x="95" y="222" width="13" height="30" rx="2" fill="#1E6170"/>
          <rect x="112" y="216" width="10" height="36" rx="2" fill="#B7D7D5"/>
        </g>
        <path d="M0 305h620v95H0z" fill="url(#homeHeroDesk)"/>
        <path d="M0 305h620" stroke="#7AD3D8" stroke-opacity=".22"/>
        <g>
          <path d="M160 286c28-12 56-12 84 0v28c-28-12-56-12-84 0z" fill="#EAF7F4"/>
          <path d="M244 286c28-12 56-12 84 0v28c-28-12-56-12-84 0z" fill="#D6ECE9"/>
          <path d="M244 286v28" stroke="#95C9C4" stroke-width="1.5"/>
          <path d="M180 295h42M180 302h34M266 295h42M266 302h34"
            stroke="#9FC9C5" stroke-width="2" stroke-linecap="round" opacity=".7"/>
        </g>
        <g>
          <rect x="352" y="232" width="132" height="82" rx="7" fill="#0B3948"
            stroke="#3C7F8C"/>
          <rect x="360" y="240" width="116" height="66" rx="3" fill="#0E4B57"/>
          <path d="M372 282c12-18 20-6 30-18s17-2 26-14 16 2 24-8"
            fill="none" stroke="#4FD6C9" stroke-width="2" opacity=".75"/>
          <path d="M336 314h164l-14 10H350z" fill="#0B2F3C" stroke="#3C7F8C"
            stroke-opacity=".7"/>
        </g>
        <g stroke="#3C7F8C" fill="none">
          <path d="M520 305V232l-28-25" stroke-width="4"/>
          <path d="M480 202h24l8 18h-40z" fill="#C9A24B" fill-opacity=".85" stroke="none"/>
          <circle cx="492" cy="226" r="30" fill="#F2C96A" opacity=".07"/>
        </g>
        <g>
          <path d="M560 305v-26" stroke="#4E8D7C" stroke-width="3"/>
          <path d="M560 286c-16-10-22-24-16-36 14 4 22 18 16 36z" fill="#4E8D7C"
            opacity=".8"/>
          <path d="M560 292c16-12 21-26 14-38-14 5-21 20-14 38z" fill="#3F9AA4"
            opacity=".85"/>
          <path d="M546 304h28l-4-22h-20z" fill="#0E4B57" stroke="#3C7F8C"/>
        </g>
      </svg>
    </div>
  </section>`;
}

function homeQuickActionsHTML() {
  const tiles = [
    ["#/literature/discover", "Search papers", "qt-blue",
      `<circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/>`],
    ["#/literature/library", "Organise literature", "qt-teal",
      `<path d="M5 4.5h9l4 4V19a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V5.5a1 1 0 0 1 1-1z"/><path d="M14 4.5v4.5h4.5M7.5 12h7M7.5 15.5h5"/>`],
    ["#/documents", "Open documents", "qt-violet",
      `<path d="M4 20l3.8-1 10-10a2.1 2.1 0 0 0-3-3l-10 10z"/><path d="m13.5 7.5 3 3M4 20h16"/>`],
    ["#/literature/originality", "Check integrity", "qt-cyan",
      `<path d="M12 4.5v14M8 20h8M4.5 8h15"/><path d="M4.5 8 2.5 12.5a2.5 2.5 0 0 0 5 0zM19.5 8l-2 4.5a2.5 2.5 0 0 0 5 0z"/><circle cx="12" cy="4.5" r="1.4"/>`],
    ["#/journals", "Find journal", "qt-amber",
      `<path d="M4 20h16M5.5 20V9l6.5-4 6.5 4v11M9 20v-5h6v5M9 11h6"/>`],
    ["#/papers", "Track submissions", "qt-green",
      `<path d="M12 15V4M8 8l4-4 4 4"/><path d="M5 14v5h14v-5"/>`],
    ["#/portfolio", "Build portfolio", "qt-plum",
      `<circle cx="9" cy="8" r="3"/><path d="M3.5 19c.6-3.3 2.8-5 5.5-5s4.9 1.7 5.5 5"/><circle cx="17" cy="9" r="2.4"/><path d="M15.5 14.5c2.7-.4 4.6 1.1 5 4.5"/>`],
  ];
  return `<section class="home-quick" aria-labelledby="homeQuickTitle">
    <div class="home-quick-head"><h3 id="homeQuickTitle">Quick actions</h3></div>
    <div class="home-quick-grid">${tiles.map(([href, label, cls, icon]) => `
      <a class="quick-tile ${cls}" href="${href}">
        <span class="quick-ico" aria-hidden="true"><svg viewBox="0 0 24 24">${icon}</svg></span>
        <b>${label}</b>
      </a>`).join("")}</div>
  </section>`;
}

async function renderHome() {
  homeState.tab = homeState.pendingTab || "latest";
  homeState.pendingTab = "";
  homeState.following = null;
  homeState.followingStale = false;
  const [summary, feed] = await Promise.all([api("/api/summary"), api("/api/feed")]);
  homeState.summary = summary;
  homeState.latest = feed;
  $("#view").innerHTML = `
    <div class="home-dash">
      ${homeHeroHTML()}
      ${homeQuickActionsHTML()}
      <div class="home-grid home-dash-grid">
        <section class="home-feed-col" aria-labelledby="homeFeedTitle">
          <div class="home-feed-head">
            <div>
              <h3 id="homeFeedTitle"><svg class="home-feed-spark" viewBox="0 0 24 24"
                aria-hidden="true"><path d="M12 3.5 13.7 9l5.5 1.7-5.5 1.7L12 18l-1.7-5.6L4.8 10.7 10.3 9z"/></svg>For you</h3>
              <p class="muted small">Recent OpenAlex works, ranked by your saved research
              terms when available.</p>
            </div>
            <button class="btn btn-mini" id="homeRefresh" type="button">Refresh feed</button>
          </div>
          <div class="section-tabs home-tabs" id="homeTabs" aria-label="Home feed">
            <a href="#/home" data-home-tab="latest" aria-current="page">Recent works</a>
            <a href="#/home" data-home-tab="following">Following<span id="homeFollowCount"></span></a>
          </div>
          <div id="homeFeedArea"></div>
        </section>
        <aside class="home-rail" id="homeRail" aria-label="Workspace summary"></aside>
      </div>
    </div>`;
  $("#homeRefresh").addEventListener("click", homeRefresh);
  $$("#homeTabs [data-home-tab]").forEach(a => a.addEventListener("click", (e) => {
    e.preventDefault();
    homeSwitchTab(a.dataset.homeTab);
  }));
  paintHome();
  if (homeState.tab === "following" && !homeState.following) {
    if (await ensureFollowingLoaded()) paintHome();
  }
}

/* ---------- researcher portfolio (presentation view) ---------- */

function initialsOf(name) {
  return (name || "?").trim().split(/\s+/).map(w => w[0]).join("")
    .slice(0, 2).toUpperCase() || "?";
}

function orcidBadge(paper) {
  return (paper.source_names || []).includes("orcid")
    ? `<span class="badge s-orcid" title="Imported from the researcher's public ORCID record - not Crossref/OpenAlex verification">ORCID</span>`
    : "";
}

function orcidImportSummary(imp) {
  if (!imp) return "No ORCID import has been run on this installation yet.";
  const when = esc(fmtDateTime(imp.imported_at));
  if (imp.status !== "ok") {
    return `Last attempt ${when} failed: ${esc(imp.message || "provider unavailable")}. No publications were added.`;
  }
  const parts = [`${imp.created} new`, `${imp.linked} linked or refreshed`];
  if (imp.skipped) parts.push(`${imp.skipped} skipped`);
  return `Last import ${when} — ${parts.join(", ")}${imp.total
    ? `, ${imp.total} public work(s) in the response` : ""}.`;
}

function openOrcidImport(imp) {
  openModal(`
    <div class="modal-head"><h3>Import works from ORCID</h3>
      <span class="beta-pill">EXPLICIT CONSENT</span></div>
    <p class="muted">This asks the public ORCID API for the works listed on your
    ORCID record. Only the ORCID iD is sent; no password, OAuth token,
    manuscript, note or uploaded file is transmitted.</p>
    <div class="placeholder-note">
      <p><b>What will be stored</b></p>
      <p class="muted small">Title, year, venue, DOI and ORCID work type, with
      source “ORCID” and the retrieval time. New works are added as published
      papers. Existing non-demo papers are linked by the same ORCID work, DOI or
      exact title + year; demo records are never matched.</p>
      <p class="muted small">ORCID work summaries often omit author lists. The
      author field will stay blank rather than invent names — you can edit it
      later.</p>
      <p class="muted small">ORCID's public API terms cover non-commercial use.
      This invite-only beta is free; the integration will be re-reviewed before
      any paid plan.</p>
      <p class="muted small">${orcidImportSummary(imp)}</p>
    </div>
    <form id="orcidForm" class="form">
      <label class="check-line"><input type="checkbox" id="orcidConsent">
        I understand and want to import my public ORCID works</label>
      <div class="form-actions">
        <button class="btn" type="button" id="orcidCancel">Cancel</button>
        <button class="btn btn-primary" type="submit" id="orcidGo" disabled>Import works</button>
      </div>
    </form>`);
  $("#orcidCancel").addEventListener("click", closeModal);
  const box = $("#orcidConsent"), go = $("#orcidGo");
  box.addEventListener("change", () => { go.disabled = !box.checked; });
  $("#orcidForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!box.checked) return;
    go.disabled = true;
    go.textContent = "Fetching public ORCID works…";
    try {
      const r = await api("/api/orcid/import",
        { method: "POST", body: { consent: true } });
      closeModal();
      toast(r.message || "ORCID import complete");
      render();
    } catch (err) {
      toast(err.message, "err");
      go.disabled = false;
      go.textContent = "Import works";
    }
  });
}

async function renderPortfolio() {
  const p = await api("/api/portfolio");
  const u = p.user;
  const name = u.display_name || u.username;
  const orcid = (u.orcid || "").trim();
  const imp = p.orcid_import;
  const orcidEnabled = p.orcid_import_enabled !== false;
  const cites = p.verified.citations_total;
  const paperRows = p.papers.map(pp => `
    <tr class="row-link" data-id="${pp.id}">
      <td><b>${esc(pp.title)}</b>${demoBadge(pp)} ${orcidBadge(pp)}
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
            ${u.email ? `, ${esc(u.email)}` : ""}</p>
          ${orcid ? `<p class="muted small" style="margin:4px 0 0">ORCID:
            <a href="https://orcid.org/${esc(orcid)}" target="_blank"
              rel="noopener">${esc(orcid)}</a>, used only for the optional
            public-works import when that feature is enabled; no OAuth token is
            stored.
            ${p.orcid_valid ? "" : `<br><span class="badge s-demo">invalid format or checksum</span>
              Fix the iD in Settings before importing.`}</p>`
            : `<p class="muted small" style="margin:4px 0 0">No ORCID iD yet —
               add it in Settings, then import your public works here.</p>`}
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
        ${p.verified.papers_with_doi} paper(s), ${p.verified.papers_verified}
        verified against Crossref/OpenAlex, ${p.documents.count} document(s)
        (${fmtSize(p.documents.size_bytes)}) in your library</p>
      <div class="orcid-strip">
        <div>
          <b>Public ORCID works</b>
          <p class="muted small" style="margin:4px 0 0">${orcidImportSummary(imp)}</p>
          ${orcidEnabled
            ? `<p class="muted small">Importing fetches only your public ORCID works
          metadata. Author lists are often absent from ORCID summaries, so
          authors stay blank unless you add them. No OAuth token is stored.</p>`
            : `<p class="muted small">${esc(p.orcid_import_disabled_reason ||
              "ORCID import is disabled on this instance.")}</p>`}
        </div>
        <button class="btn no-print" id="orcidImportBtn"
          ${orcidEnabled && p.orcid_valid ? "" : "disabled"}
          title="${!orcidEnabled ? "ORCID import is disabled in paid mode"
            : p.orcid_valid ? "Fetch public works for this ORCID iD"
            : "Add a valid ORCID iD in Settings first"}">Import works from ORCID</button>
      </div>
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
  $("#orcidImportBtn")?.addEventListener("click", () => openOrcidImport(imp));
  $$("#view .row-link").forEach(tr => tr.addEventListener("click",
    () => { location.hash = "#/papers/" + tr.dataset.id; }));
  bindRowLinks("#view .row-link");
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
          <td class="muted col-date">${esc(fmtDate(p.updated_at))}</td>
        </tr>`).join("")}</tbody></table></div>`
    : `<div class="card empty-state"><h3>No papers found</h3>
       <p class="muted">Try clearing the search or add a new paper.</p></div>`;
  $$(".row-link").forEach(tr => tr.addEventListener("click",
    () => { location.hash = "#/papers/" + tr.dataset.id; }));
  bindRowLinks("#tableArea .row-link");
}

async function renderPapers(arg) {
  if (arg && arg !== "submissions") return renderPaperDetail(arg);
  const tab = arg === "submissions" ? "board" : "list";
  const options = [`<option value="">All statuses</option>`].concat(
    LIFECYCLE.map(s => `<option value="${s}" ${papersState.status === s ? "selected" : ""}>${esc(label(s))}</option>`)).join("");
  $("#view").innerHTML = `
    <div class="page-head">
      <div><h2>Papers &amp; submissions</h2>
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
      <input id="q" aria-label="Search papers" placeholder="Search title, authors, journal, DOI…" value="${esc(papersState.q)}">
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
          <div class="meta-chips">${badge(p.status)}
            ${(p.sources || []).some(x => x.source === "orcid")
              ? `<span class="badge s-orcid" title="Imported from a public ORCID record - not Crossref/OpenAlex verification">ORCID import</span>` : ""}</div></div>
        <div class="head-actions">
          <button class="btn" id="editBtn">Edit details</button>
          <button class="btn btn-primary" id="statusBtn">Update status</button>
          <button class="btn btn-danger" id="delBtn">Delete</button>
          <button class="btn" id="pdfExportBtn">Export PDF</button>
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
      ${p.abstract ? `<div class="notes"><span class="muted small">Abstract</span><p>${esc(p.abstract)}</p></div>` : ""}
      ${p.notes ? `<div class="notes"><span class="muted small">Notes</span><p>${esc(p.notes)}</p></div>` : ""}
    </div>
    <div class="card"><h3>Record sources &amp; references</h3>
      <p class="muted small">Verification sends only this paper's DOI to
      Crossref and OpenAlex and stores the official record with its retrieval
      date. An ORCID import stores public ORCID metadata with its retrieval
      date; ORCID summaries may omit authors, which stay blank. Your uploaded
      documents never leave this machine.</p>
      <div class="row-set">
        ${p.doi ? `<button class="btn btn-primary" id="verifyBtn">Verify via Crossref + OpenAlex</button>`
          : `<span class="muted small">Add a DOI (Edit details) to enable verification.</span>`}
      </div>
      ${(p.sources || []).length ? p.sources.map(s => sourceBlock(s)).join("")
        : `<p class="empty">No source record yet - verify a DOI or import your ORCID works from the Portfolio.</p>`}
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
    <div id="submissionPack"></div>
    <div class="card"><h3>Status history</h3>
      ${p.events.length ? `<div class="timeline">${p.events.map(e => `
        <div class="tl-item"><div class="tl-dot t-${esc(e.event_type)}"></div>
          <div><b>${esc({ created: "Created", status_change: "Status change", update: "Details updated", submission_approved: "Submission approved", submission_marked: "Submission recorded" }[e.event_type] || e.event_type)}</b>
            ${e.from_status ? ` — ${badge(e.from_status)} → ${badge(e.to_status)}`
              : (e.event_type === "created" ? ` — ${badge(e.to_status)}` : "")}
            ${e.note ? `<div class="muted small">${esc(e.note)}</div>` : ""}
            <div class="muted small">${esc(e.created_at)}, by ${esc(e.actor)}</div>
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
      toast("Verification: " + parts.join(", "));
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
  $("#pdfExportBtn").addEventListener("click", () => {
    const w = window.open(`/api/papers/${p.id}/export-pdf`, "_blank");
    if (!w) {
      toast("Popup blocked — use browser Print (Ctrl+P) instead.", "err");
      return;
    }
    w.onload = () => w.print();
  });
  renderSubmissionPack(p);
}

function sourceBlock(s) {
  const names = { crossref: "Crossref", openalex: "OpenAlex", doaj: "DOAJ",
    orcid: "ORCID" };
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
  } else if (s.source === "orcid") {
    push("Title", d.title); push("Year", d.year); push("Venue", d.venue);
    push("Work type", d.type); push("DOI", d.doi);
    if (d.orcid) {
      rows.push(`<div><span>ORCID record</span><b>
        <a href="https://orcid.org/${esc(d.orcid)}" target="_blank"
          rel="noopener">${esc(d.orcid)}</a></b></div>`);
    }
  }
  const isOrcid = s.source === "orcid";
  return `<div class="src-block${isOrcid ? " src-orcid" : ""}">
    <p class="src-label">${isOrcid
      ? `<span class="badge s-orcid" title="Public ORCID metadata - not Crossref/OpenAlex verification">ORCID import</span>`
      : `<span class="badge s-ok">✓ Verified</span>`}
      <b>${esc(names[s.source] || s.source)}</b>
      <span class="muted small">retrieved ${esc(fmtDate(s.retrieved_at))}</span></p>
    <div class="meta-grid">${rows.join("")}</div>
    ${isOrcid ? `<p class="muted small" style="margin:8px 0 0">ORCID work
      summaries often omit the author list. Blank authors mean “not provided”,
      never inferred.</p>` : ""}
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
      stage as the journal reports it. Open any paper to prepare a submission
      pack: checklist, stored-metadata cover letter, approval and a timestamped
      audit. <a href="#/papers">Manage manuscripts</a></p>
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

/* ---------- submission pack (Phase 6) ---------- */

const packState = {
  paperId: null, data: null, checklist: [], tasks: {}, journal: "",
  other: "", includeDecl: false, letterDirty: false, otherTimer: null,
};

function currentPackJournal() {
  const sel = $("#packJournal");
  if (!sel) return "";
  return sel.value === "__other"
    ? ($("#packOther").value || "").trim()
    : (sel.value || "").trim();
}

function packTaskList() {
  return Object.entries(packState.tasks).map(([key, status]) => ({ key, status }));
}

function packStatusPill(status) {
  const label = { done: "Done", todo: "To do", unknown: "Unknown" }[status] || "Unknown";
  return `<span class="check-status st-${esc(status)}">${label}</span>`;
}

function packStateLabel(state) {
  return { draft: "Draft", approved: "Approved", submitted: "Submitted" }[state]
    || state || "Draft";
}

function packFactsHTML(facts) {
  if (!facts || !facts.journal_name) {
    return `<p class="muted small">Choose a journal to see its stored facts.
      Unknown values stay unknown; nothing is guessed.</p>`;
  }
  const unknown = `<span class="muted">Unknown — not stored</span>`;
  const row = (label, value) =>
    `<div><span>${esc(label)}</span><b>${value ? esc(value) : unknown}</b></div>`;
  const doaj = facts.is_in_doaj === true ? "Listed"
    : facts.is_in_doaj === false ? "Not listed" : "";
  const apc = facts.apc === false ? "No APC reported"
    : facts.apc === true ? "APC applies" : "";
  const weeks = facts.publication_time_weeks != null
    ? `About ${facts.publication_time_weeks} weeks (provider estimate)` : "";
  const source = facts.source
    ? `${facts.source}, retrieved ${fmtDate(facts.retrieved_at)}` : "";
  return `<div class="meta-grid pack-facts">
    ${row("Publisher", facts.publisher)}
    ${row("ISSN", facts.issn)}
    ${row("DOAJ", doaj)}
    ${row("Licence", facts.license)}
    ${row("APC", apc)}
    ${row("Review process", facts.review_process)}
    ${row("Expected publication", weeks)}
    ${row("Source", source)}
  </div>`;
}

function packChecklistHTML(checklist) {
  if (!checklist || !checklist.length) {
    return `<p class="muted small">The checklist appears after you choose a
      journal and save a draft.</p>`;
  }
  const groups = [
    ["journal", "Journal facts (stored provider metadata)"],
    ["paper", "Manuscript facts (from this paper)"],
    ["user", "Your tasks (explicit, never inferred)"],
    ["declaration", "Declaration"],
  ];
  return groups.map(([source, title]) => {
    const items = checklist.filter(i => i.source === source);
    if (!items.length) return "";
    return `<div class="check-group"><h4>${esc(title)}</h4>
      ${items.map(i => {
        const tag = source === "user" ? "label" : "div";
        return `<${tag} class="check-item${i.required ? " required" : ""}">
          ${source === "user"
            ? `<input type="checkbox" class="pack-task" data-key="${esc(i.key)}"
                ${i.status === "done" ? "checked" : ""} aria-label="${esc(i.label)}">`
            : `<span class="check-mark st-${esc(i.status)}" aria-hidden="true">${i.status === "done" ? "✓" : i.status === "todo" ? "!" : "?"}</span>`}
          <div class="check-copy"><b>${esc(i.label)}</b>${i.required
            ? ` <span class="req-tag">Required</span>` : ""}
            <div class="muted small">${esc(i.detail)}</div></div>
          ${packStatusPill(i.status)}
        </${tag}>`;
      }).join("")}
    </div>`;
  }).join("");
}

function bindPackTasks() {
  $$(".pack-task").forEach(cb => cb.addEventListener("change", () => {
    const key = cb.dataset.key;
    packState.tasks[key] = cb.checked ? "done" : "todo";
    const item = cb.closest(".check-item");
    if (item) {
      const status = item.querySelector(".check-status");
      if (status) {
        status.textContent = cb.checked ? "Done" : "To do";
        status.className = "check-status st-" + (cb.checked ? "done" : "todo");
      }
    }
    const model = (packState.checklist || []).find(i => i.key === key);
    if (model) model.status = cb.checked ? "done" : "todo";
    updatePackButtons();
  }));
}

function updatePackButtons() {
  const data = packState.data;
  if (!data) return;
  const pack = data.pack;
  const journal = currentPackJournal();
  const save = $("#packSave"), approve = $("#packApprove");
  const submit = $("#packSubmit"), exportLink = $("#packExport");
  if (save) {
    save.disabled = !journal;
    save.textContent = pack && pack.state !== "draft" ? "Start new draft" : "Save draft";
  }
  if (approve) {
    const openRequired = (packState.checklist || []).some(
      i => i.required && i.status === "todo");
    approve.disabled = !pack || pack.state !== "draft" || openRequired;
    approve.title = openRequired
      ? "Complete the required checklist items first" : "";
  }
  if (submit) submit.disabled = !pack || pack.state !== "approved";
  if (exportLink) {
    if (pack) {
      exportLink.href = `/api/papers/${data.paper.id}/submission-pack/export`;
      exportLink.classList.remove("disabled");
      exportLink.removeAttribute("aria-disabled");
    } else {
      exportLink.removeAttribute("href");
      exportLink.classList.add("disabled");
      exportLink.setAttribute("aria-disabled", "true");
    }
  }
}

async function refreshPackPreview() {
  const journal = currentPackJournal();
  if (!packState.paperId || !journal) {
    if ($("#packFacts")) $("#packFacts").innerHTML = packFactsHTML(null);
    if ($("#packChecklist")) $("#packChecklist").innerHTML = packChecklistHTML([]);
    packState.checklist = [];
    updatePackButtons();
    return;
  }
  try {
    const r = await api(`/api/papers/${packState.paperId}/submission-pack/preview`, {
      method: "POST",
      body: { journal_name: journal, checklist: packTaskList(),
              include_declaration: packState.includeDecl },
    });
    $("#packFacts").innerHTML = packFactsHTML(r.facts);
    $("#packChecklist").innerHTML = packChecklistHTML(r.checklist);
    packState.checklist = r.checklist;
    bindPackTasks();
    if (!packState.letterDirty) {
      packState.letter = r.cover_letter || "";
      $("#packLetter").value = packState.letter;
    }
    updatePackButtons();
  } catch (e) { toast(e.message, "err"); }
}

async function savePackDraft() {
  const journal = currentPackJournal();
  if (!journal) { toast("Choose or enter a journal first", "err"); return; }
  const btn = $("#packSave");
  const old = btn.textContent;
  btn.disabled = true;
  btn.textContent = "Saving…";
  try {
    await api(`/api/papers/${packState.paperId}/submission-pack`, {
      method: "POST",
      body: { journal_name: journal, checklist: packTaskList(),
              include_declaration: packState.includeDecl,
              cover_letter: ($("#packLetter").value || "").trim() },
    });
    toast("Draft saved");
    await renderSubmissionPack({ id: packState.paperId });
  } catch (e) {
    toast(e.message, "err");
    btn.disabled = false;
    btn.textContent = old;
  }
}

async function approvePack() {
  if (!confirm("Approve this submission pack? Your username and the current time will be recorded.")) return;
  try {
    await api(`/api/papers/${packState.paperId}/submission-pack/approve`, { method: "POST" });
    toast("Submission pack approved");
    render();
  } catch (e) { toast(e.message, "err"); }
}

async function submitPack() {
  if (!confirm("Mark this pack as submitted? Do this only after the journal's system has accepted it. Researca does not submit for you.")) return;
  try {
    await api(`/api/papers/${packState.paperId}/submission-pack/submit`, { method: "POST" });
    toast("Submission recorded — paper moved to Submitted");
    render();
  } catch (e) { toast(e.message, "err"); }
}

function printPack() {
  const letter = $("#packLetter");
  let printLetter = null;
  if (letter) {
    printLetter = document.createElement("div");
    printLetter.className = "print-letter";
    printLetter.textContent = letter.value;
    letter.insertAdjacentElement("afterend", printLetter);
  }
  const details = $$(".pack-history");
  const wasOpen = details.map(d => d.open);
  details.forEach(d => { d.open = true; });
  document.body.classList.add("print-pack");
  const cleanup = () => {
    document.body.classList.remove("print-pack");
    details.forEach((d, i) => { d.open = wasOpen[i]; });
    if (printLetter) printLetter.remove();
    window.removeEventListener("afterprint", cleanup);
  };
  window.addEventListener("afterprint", cleanup);
  try {
    window.print();
  } finally {
    // Chrome and Firefox block until the print sheet closes; this also
    // covers browsers that only fire afterprint.
    setTimeout(cleanup, 0);
  }
}

function bindPackControls() {
  const sel = $("#packJournal");
  if (sel) sel.addEventListener("change", async (e) => {
    const other = e.target.value === "__other";
    $("#packOtherWrap").classList.toggle("hidden", !other);
    if (!other) packState.other = "";
    packState.journal = other ? ($("#packOther").value || "").trim() : e.target.value;
    await refreshPackPreview();
    updatePackButtons();
  });
  const other = $("#packOther");
  if (other) other.addEventListener("input", () => {
    packState.other = other.value;
    packState.journal = other.value.trim();
    clearTimeout(packState.otherTimer);
    packState.otherTimer = setTimeout(() => {
      refreshPackPreview();
      updatePackButtons();
    }, 400);
  });
  const letter = $("#packLetter");
  if (letter) letter.addEventListener("input", () => { packState.letterDirty = true; });
  const decl = $("#packDecl");
  if (decl) decl.addEventListener("change", async () => {
    packState.includeDecl = decl.checked;
    await refreshPackPreview();
  });
  const printBtn = $("#packPrint");
  if (printBtn) printBtn.addEventListener("click", printPack);
  const save = $("#packSave");
  if (save) save.addEventListener("click", savePackDraft);
  const approve = $("#packApprove");
  if (approve) approve.addEventListener("click", approvePack);
  const submit = $("#packSubmit");
  if (submit) submit.addEventListener("click", submitPack);
}

function renderSubmissionPackCard(data) {
  const host = $("#submissionPack");
  const pack = data.pack;
  const options = data.journal_options || [];
  const state = pack ? pack.state : "draft";
  const stateLabel = packStateLabel(state);
  const selected = options.some(o => o.title === packState.journal)
    ? packState.journal : "";
  const journalValue = selected ? selected
    : ((packState.other || packState.journal) ? "__other" : "");
  const declaration = data.declaration;
  const locked = state !== "draft";
  host.innerHTML = `
    <div class="card">
      <div class="detail-head">
        <div><h3>Submission pack <span class="pack-state st-${esc(state)}">${esc(stateLabel)}</span></h3>
          <p class="muted small">Checklist, cover letter and approval built only
          from stored metadata. You submit through the journal's own portal —
          Researca never submits for you.</p></div>
      </div>
      ${locked ? `<div class="notice"><b>This pack is ${esc(stateLabel.toLowerCase())}.</b>
        Saving changes starts a new draft attempt; this pack stays in history.</div>` : ""}
      <div class="form">
        <label>Journal
          <select id="packJournal">
            <option value="">Choose a stored journal…</option>
            ${options.map(o => `<option value="${esc(o.title)}"
              ${o.title === selected ? "selected" : ""}>${esc(o.title)}${o.is_in_doaj ? ", DOAJ" : ""}</option>`).join("")}
            <option value="__other" ${journalValue === "__other" ? "selected" : ""}>Other journal (enter the exact name)</option>
          </select>
        </label>
        <label id="packOtherWrap" class="${journalValue === "__other" ? "" : "hidden"}">Journal name
          <input id="packOther" value="${esc(packState.other)}" placeholder="Exact journal name">
        </label>
      </div>
      <div id="packFacts">${packFactsHTML(pack ? pack.facts : null)}</div>
      <div id="packChecklist">${packChecklistHTML(pack ? pack.checklist : [])}</div>
      <div class="form">
        <label>Cover letter
          <textarea id="packLetter" rows="12"
            placeholder="Choose a journal to generate the stored-metadata template.">${esc(packState.letter)}</textarea>
        </label>
        <p class="muted small">The template contains only stored metadata
        (title, authors, journal, profile). It makes no claims about novelty,
        fit or acceptance. Edit it if needed; the saved text is what gets
        approved.</p>
        <label class="check-row"><input type="checkbox" id="packDecl"
          ${packState.includeDecl ? "checked" : ""} ${declaration ? "" : "disabled"}>
          Include the latest authorship / AI-use declaration</label>
        <p class="muted small">${declaration
          ? `Latest declaration recorded ${esc(fmtDateTime(declaration.created_at))} by ${esc(declaration.created_by)}.`
          : "No declaration recorded yet. Add one from the Integrity tab if the journal requires it."}</p>
      </div>
      <div class="row-set">
        <button class="btn" id="packSave">Save draft</button>
        <button class="btn btn-primary" id="packApprove">Approve</button>
        <button class="btn" id="packSubmit">Mark submitted</button>
        <a class="btn disabled" id="packExport" aria-disabled="true">Download text</a>
        <button class="btn" id="packPrint">Print / PDF</button>
      </div>
      ${pack ? `<p class="muted small pack-audit">
        ${pack.created_at ? `Draft saved ${esc(fmtDateTime(pack.created_at))} by ${esc(pack.created_by || "—")}.` : ""}
        ${pack.approved_at ? ` Approved ${esc(fmtDateTime(pack.approved_at))} by ${esc(pack.approved_by)}.` : ""}
        ${pack.submitted_at ? ` Marked submitted ${esc(fmtDateTime(pack.submitted_at))}.` : ""}
      </p>` : ""}
      ${(data.history || []).length > 1 ? `<details class="pack-history">
        <summary>${data.history.length} submission attempts recorded</summary>
        <div class="table-wrap"><table class="data">
          <thead><tr><th>State</th><th>Journal</th><th>Created</th>
            <th>Approved</th><th>Submitted</th></tr></thead>
          <tbody>${data.history.map(h => `<tr>
            <td>${esc(packStateLabel(h.state))}</td><td>${esc(h.journal_name)}</td>
            <td class="muted small">${esc(fmtDateTime(h.created_at))}</td>
            <td class="muted small">${esc(h.approved_at ? `${fmtDateTime(h.approved_at)}, ${h.approved_by}` : "—")}</td>
            <td class="muted small">${esc(h.submitted_at ? fmtDateTime(h.submitted_at) : "—")}</td>
          </tr>`).join("")}</tbody>
        </table></div>
      </details>` : ""}
    </div>`;
  packState.checklist = pack ? pack.checklist : [];
  bindPackTasks();
  bindPackControls();
  updatePackButtons();
}

async function renderSubmissionPack(p) {
  const host = $("#submissionPack");
  if (!host) return;
  packState.paperId = p.id;
  host.innerHTML = `<div class="card"><p class="muted small">Loading submission pack…</p></div>`;
  let data;
  try {
    data = await api(`/api/papers/${p.id}/submission-pack`);
  } catch (e) {
    host.innerHTML = `<div class="card"><h3>Submission pack</h3>
      <p class="muted small">Could not load the submission pack: ${esc(e.message)}</p></div>`;
    return;
  }
  packState.data = data;
  const pack = data.pack;
  if (pack) {
    packState.journal = pack.journal_name || "";
    const match = (data.journal_options || []).some(o => o.title === pack.journal_name);
    packState.other = match ? "" : (pack.journal_name || "");
    packState.letter = pack.cover_letter || "";
    packState.includeDecl = !!pack.include_declaration;
    packState.tasks = {};
    for (const item of pack.checklist || []) {
      if (String(item.key || "").startsWith("task_")) {
        packState.tasks[item.key] = item.status;
      }
    }
    packState.letterDirty = false;
  } else {
    const journal = data.paper.journal_name || "";
    packState.journal = journal;
    const match = (data.journal_options || []).some(o => o.title === journal);
    packState.other = journal && !match ? journal : "";
    packState.letter = "";
    packState.includeDecl = false;
    packState.tasks = {};
    packState.letterDirty = false;
  }
  renderSubmissionPackCard(data);
  if (!pack && packState.journal) await refreshPackPreview();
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
          <td class="muted col-date">${esc(fmtDate(d.updated_at))}</td>
        </tr>`).join("")}</tbody></table></div>`
    : `<div class="card empty-state"><h3>No documents</h3>
       <p class="muted">Upload a manuscript, reference paper or note to get started.
       Files are validated, stored privately and version-tracked.</p></div>`;
  $$("#docTableArea .row-link").forEach(tr => tr.addEventListener("click",
    () => { location.hash = "#/documents/" + tr.dataset.id; }));
  bindRowLinks("#docTableArea .row-link");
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
        <input id="dq" aria-label="Search documents" placeholder="Search title, file, tags, notes…" value="${esc(docState.q)}">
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
      BIB, RTF, ZIP; up to 25 MB; renamed executables are rejected</p>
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
      $("#fileMeta").textContent = `${picked.name}, ${fmtSize(picked.size)}`;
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
          <div class="docfile">${esc(d.filename)}, ${fmtSize(d.size_bytes)};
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
      ${d.notes ? `<div class="notes"><span class="muted small">Notes</span><p>${esc(d.notes)}</p></div>` : ""}
    </div>
    <div class="card"><h3>Version history</h3>
      <div class="table-wrap"><table class="data">
        <thead><tr><th>Version</th><th>File</th><th>Size</th><th>Note</th><th>Recorded</th><th></th></tr></thead>
        <tbody>${d.versions.map(v => `
          <tr><td><b>v${v.version}</b>${v.version === d.version ? ` <span class="badge s-ok">current</span>` : ""}</td>
            <td>${esc(v.filename)}</td>
            <td class="muted">${fmtSize(v.size_bytes)}</td>
            <td>${esc(v.note || "—")}</td>
            <td class="muted">${esc(fmtDate(v.created_at))}, ${esc(v.created_by)}</td>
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
  ["network", "Network"],
  ["library", "Library"],
  ["compare", "Compare"],
  ["originality", "Originality"],
  ["drafts", "Drafts"],
];

const SOURCE_LABELS = { crossref: "Crossref", openalex: "OpenAlex",
  doaj: "DOAJ", manual: "User entry" };

const litState = {
  query: "", result: null,
  libraryQ: "", library: [], papers: [],
  matrixId: "", matrices: [], matrix: null,
  docs: [], simDoc: "", simTargets: [], simResult: null, simError: "",
  writing: null, paperId: "", declaration: null,
  networkPaperId: "", network: null, networkFocus: "",
};

function sourceBadges(src) {
  return String(src || "manual").split("+").filter(Boolean).map(s =>
    `<span class="source-badge src-${esc(s)}">${esc(SOURCE_LABELS[s] || s)}</span>`
  ).join(" ");
}

function integrityShell(tab, inner) {
  $("#view").innerHTML = `
    <div class="page-head">
      <div><h2>Literature &amp; integrity</h2>
        <p class="muted">Discovery, comparison, local similarity and authorship
        declarations — every record keeps its source and retrieval date.</p></div>
    </div>
    <div class="section-tabs">
      ${INTEGRITY_TABS.map(([key, name]) => `
        <a class="tab ${key === tab ? "active" : ""}" href="#/literature/${key}">${esc(name)}</a>`).join("")}
    </div>
    ${inner}`;
}

async function renderIntegrity(arg) {
  const tab = INTEGRITY_TABS.some(([k]) => k === arg) ? arg : "discover";
  if (tab === "network") return renderLitNetwork();
  if (tab === "library") return renderLitLibrary();
  if (tab === "compare") return renderLitCompare();
  if (tab === "originality") return renderLitOriginality();
  if (tab === "drafts") return renderLitDrafts();
  return renderLitDiscover();
}

/* ---------- Discover ---------- */

function litEmptyHTML() {
  return `
    <div class="card empty-state">
      <h3>Search open scholarly metadata</h3>
      <p class="muted">Results come from Crossref and OpenAlex and keep their
      source and retrieval date. Nothing is invented; missing fields stay blank.</p>
      <p class="muted small notes-doc">Your search phrase is the only thing sent to
      providers. Uploaded manuscripts and documents are never transmitted.</p>
    </div>`;
}

async function renderLitDiscover() {
  let pending = "";
  try { pending = sessionStorage.getItem("rh_pending_search") || ""; } catch { /* storage blocked */ }
  if (pending) {
    try { sessionStorage.removeItem("rh_pending_search"); } catch { /* ignore */ }
    litState.query = pending;
  }
  integrityShell("discover", `
    <form id="litSearchForm" class="toolbar">
      <input id="litQ" aria-label="Search scholarly literature" placeholder="Search titles, authors, topics — e.g. protein structure prediction"
        value="${esc(litState.query)}">
      <button class="btn btn-primary" type="submit">Search</button>
      <span class="muted small" id="litUsage">Checking usage…</span>
    </form>
    <p class="muted small">Results are cached locally for 24 hours. Limit: 30 live
    searches per provider per day; cached results stay available.</p>
    <div id="litResults">${litState.result ? litResultsHTML(litState.result) : litEmptyHTML()}</div>`);
  $("#litSearchForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    await runLitSearch();
  });
  bindLitResultActions();
  loadLitUsage();
  if (pending) await runLitSearch();
}

async function loadLitUsage() {
  try {
    const r = await api("/api/lit/usage");
    const u = r.usage || {};
    const txt = Object.entries(u).map(([p, v]) =>
      `${SOURCE_LABELS[p] || p} ${v.used}/${v.limit}`).join(", ");
    const el = $("#litUsage");
    if (el) el.textContent = txt + " searches today";
  } catch { /* usage is informational only */ }
}

async function runLitSearch() {
  const q = ($("#litQ").value || "").trim();
  if (q.length < 2) { toast("Enter at least two characters", "err"); return; }
  litState.query = q;
  $("#litResults").innerHTML = `<div class="loading">Searching Crossref and OpenAlex…</div>`;
  try {
    litState.result = await api("/api/lit/search",
      { method: "POST", body: { query: q, limit: 10 } });
    $("#litResults").innerHTML = litResultsHTML(litState.result);
    bindLitResultActions();
    loadLitUsage();
  } catch (e) {
    $("#litResults").innerHTML = errBox(e.message);
  }
}

function litResultsHTML(r) {
  const errs = Object.entries(r.errors || {});
  const errorsHTML = errs.length ? `<div class="notice bad">
    ${errs.map(([p, m]) => `<b>${esc(SOURCE_LABELS[p] || p)}:</b> ${esc(m)}`).join("<br>")}
  </div>` : "";
  if (!r.results.length) {
    return errorsHTML + `<div class="card empty-state">
      <h3>No results for “${esc(r.query)}”</h3>
      <p class="muted">${errs.length
        ? "The remaining sources returned nothing for this phrase."
        : "Try a shorter phrase, an author name or a known title."}</p></div>`;
  }
  return errorsHTML + `<div class="lit-list">
    ${r.results.map((x, i) => `
      <article class="lit-item">
        <div class="lit-item-head">
          <div>
            <h3>${esc(x.title || "Title unavailable in source")}</h3>
            <p class="muted small">${esc(x.authors || "Authors not available")}${x.year ? ", " + esc(x.year) : ""}${x.venue ? ", " + esc(x.venue) : ""}</p>
          </div>
          <div class="lit-item-side">${sourceBadges(x.source)}</div>
        </div>
        ${x.abstract ? `<details class="lit-abstract"><summary>Abstract (from OpenAlex, CC0)</summary><p>${esc(x.abstract)}</p></details>` : ""}
        <div class="lit-item-foot">
          <span class="muted small">Retrieved ${esc(fmtDate(x.retrieved_at))}
            ${x.cited_by_count != null ? `, cited ${esc(x.cited_by_count)}× (provider count)` : ""}
            ${x.open_access ? ", open access" : ""}</span>
          <span class="row-set">
            ${x.doi ? `<a class="btn btn-mini" href="https://doi.org/${esc(x.doi)}" target="_blank" rel="noopener">DOI</a>` : ""}
            <button class="btn btn-mini btn-primary" data-save="${i}">Save to library</button>
          </span>
        </div>
      </article>`).join("")}</div>
    <p class="muted small notes-doc">${r.cached && Object.values(r.cached).some(Boolean)
      ? "Some results came from the local 24-hour cache." : ""}
      Citation counts are provider counts, not independently verified totals.</p>`;
}

function bindLitResultActions() {
  const host = $("#litResults");
  if (!host || host.dataset.bound) return;
  host.dataset.bound = "1";
  host.addEventListener("click", async (e) => {
    const btn = e.target.closest("[data-save]");
    if (!btn) return;
    const item = litState.result.results[Number(btn.dataset.save)];
    btn.disabled = true;
    try {
      const saved = await api("/api/lit/library", { method: "POST", body: item });
      if (saved.duplicate) { toast("Already in your library"); btn.textContent = "In library"; }
      else { toast("Saved to library"); btn.textContent = "Saved ✓"; }
    } catch (err) { toast(err.message, "err"); btn.disabled = false; }
  });
}

/* ---------- Citation network (Atlas) ---------- */

function networkFact(label, value) {
  return `<div><span>${esc(label)}</span><b>${esc(value || "Not available")}</b></div>`;
}

function oaShort(id) {
  return String(id || "").replace(/^https?:\/\/openalex\.org\//i, "");
}

function shortTitle(value, max) {
  const text = String(value || "Untitled");
  return text.length > max ? text.slice(0, max - 1) + "…" : text;
}

function networkStatusHTML(r) {
  const c = r.counts || {};
  const sections = r.sections || {};
  const errors = Object.entries(r.errors || {});
  const cls = r.status === "ok" ? "ok"
    : r.status === "partial" ? ""
    : r.status === "empty" ? ""
    : "bad";
  const headline = r.status === "ok"
    ? "Network built from stored OpenAlex data."
    : r.status === "partial"
      ? "Partial network — some provider data is unavailable."
      : r.status === "empty"
        ? "No verified citation edges for this paper yet."
        : "Citation network unavailable.";
  const countText = `Showing ${c.references || 0} stored reference${c.references === 1 ? "" : "s"} `
    + `(${c.references_linked || 0} linked) and ${c.citing || 0} citing `
    + `work${c.citing === 1 ? "" : "s"}`
    + (c.citing_total != null ? ` of ${c.citing_total} reported by OpenAlex` : "")
    + ".";
  const dates = [];
  if (sections.references && sections.references.retrieved_at) {
    dates.push(`references retrieved ${fmtDate(sections.references.retrieved_at)}`);
  }
  if (sections.citing && sections.citing.retrieved_at) {
    dates.push(`citing works retrieved ${fmtDate(sections.citing.retrieved_at)}`
      + (sections.citing.cached ? " (24-hour cache)" : ""));
  }
  const errHTML = errors.length ? `<div class="network-errors">
    ${errors.map(([k, v]) => `<p class="small"><b>${esc(k === "citing" ? "Citing works" : "References")}:</b> ${esc(v)}</p>`).join("")}
  </div>` : "";
  return `<div class="notice ${cls}">
    <b>${esc(headline)}</b>
    <p class="small" style="margin:4px 0 0">${esc(countText)}</p>
    ${dates.length ? `<p class="small" style="margin:4px 0 0">${esc(dates.join(", "))}</p>` : ""}
    ${errHTML}
  </div>`;
}

function networkShellHTML(papers, selected) {
  return `
    <div class="card network-controls">
      <div class="network-control-main">
        <label class="field-label" for="netSeed">Seed paper</label>
        <select id="netSeed">${papers.map(p => `
          <option value="${p.id}" ${p.id === selected.id ? "selected" : ""}>${esc(p.title)}${p.is_demo ? " (demo)" : ""}</option>`).join("")}
        </select>
      </div>
      <div class="network-control-actions">
        <button class="btn btn-primary" id="netBuild" type="button">Build network</button>
        <button class="btn" id="netClear" type="button" disabled>Clear focus</button>
      </div>
    </div>
    <p class="muted small network-method">Edges come only from stored
    OpenAlex references and OpenAlex citing works. Shared keywords are never
    drawn as citations. Citing works are cached for 24 hours and count toward
    the 30/provider/day OpenAlex budget on a cache miss.</p>
    <div id="netStatus" class="network-status" role="status" aria-live="polite"></div>
    <div id="netResult"></div>`;
}

async function renderLitNetwork() {
  integrityShell("network", `<div class="loading">Loading papers…</div>`);
  try {
    const papers = await api("/api/papers");
    litState.papers = papers;
    if (!papers.length) {
      integrityShell("network", `<div class="card empty-state">
        <h3>No seed paper yet</h3>
        <p class="muted">Add a paper, attach its DOI and run verification. The
        network is built from stored OpenAlex references and citing works,
        never from shared keywords.</p>
        <a class="btn btn-primary" href="#/papers">Go to Papers</a>
      </div>`);
      return;
    }
    const selected = papers.find(p => p.id === litState.networkPaperId) || papers[0];
    litState.networkPaperId = selected.id;
    integrityShell("network", networkShellHTML(papers, selected));
    bindNetworkControls();
    await loadNetwork(selected.id);
  } catch (e) {
    integrityShell("network", errBox(e.message));
  }
}

function bindNetworkControls() {
  const sel = $("#netSeed");
  if (sel) {
    sel.addEventListener("change", async (e) => {
      litState.networkPaperId = e.target.value;
      litState.network = null;
      litState.networkFocus = "";
      await loadNetwork(e.target.value);
    });
  }
  const build = $("#netBuild");
  if (build) build.addEventListener("click", () => loadNetwork(litState.networkPaperId));
  const clear = $("#netClear");
  if (clear) {
    clear.addEventListener("click", () => {
      litState.networkFocus = "";
      renderNetwork();
    });
  }
}

async function loadNetwork(paperId) {
  if (!paperId) return;
  const status = $("#netStatus");
  const result = $("#netResult");
  const build = $("#netBuild");
  if (status) {
    status.innerHTML = `<div class="loading">Fetching stored references and
      OpenAlex citing works…</div>`;
  }
  if (result) result.innerHTML = "";
  if (build) {
    build.disabled = true;
    build.textContent = "Building…";
  }
  try {
    litState.network = await api(`/api/papers/${paperId}/network`);
    litState.networkFocus = "";
    renderNetwork();
  } catch (e) {
    if (status) status.innerHTML = errBox(e.message);
  } finally {
    if (build) {
      build.disabled = false;
      build.textContent = "Build network";
    }
  }
}

function renderNetwork() {
  const r = litState.network;
  const status = $("#netStatus");
  const host = $("#netResult");
  if (!r || !status || !host) return;
  status.innerHTML = networkStatusHTML(r);
  const clear = $("#netClear");
  if (clear) clear.disabled = !litState.networkFocus;
  if (!r.edges || !r.edges.length) {
    host.innerHTML = networkEmptyHTML(r);
    bindNetworkResult();
    return;
  }
  const prevList = $(".network-list");
  const keepScroll = prevList ? prevList.scrollTop : 0;
  host.innerHTML = `
    <div class="network-body">
      <div class="graph-wrap">
        ${networkGraphHTML(r)}
        ${networkLegendHTML(r)}
      </div>
      <aside class="network-list" tabindex="0"
        aria-label="Connected works, synchronized with the citation graph">${networkListHTML(r)}</aside>
      <div id="netDetail">${networkDetailHTML(r)}</div>
    </div>`;
  const list = $(".network-list");
  if (list) list.scrollTop = keepScroll;
  bindNetworkResult();
  if (litState.networkFocus && list) {
    const row = [...host.querySelectorAll(".network-item[data-node]")]
      .find(x => x.dataset.node === litState.networkFocus);
    if (row) {
      const lr = list.getBoundingClientRect();
      const rr = row.getBoundingClientRect();
      if (rr.top < lr.top || rr.bottom > lr.bottom) {
        list.scrollTop += rr.top - lr.top - 8;
      }
    }
  }
}

function bindNetworkResult() {
  const host = $("#netResult");
  if (!host || host.dataset.bound) return;
  host.dataset.bound = "1";
  const activate = (target) => {
    const el = target.closest("[data-node]");
    if (!el) return;
    const hadFocus = document.activeElement === el
      || el.contains(document.activeElement);
    const current = el.dataset.node;
    litState.networkFocus = litState.networkFocus === current ? "" : current;
    renderNetwork();
    if (!hadFocus) return;
    const again = [...host.querySelectorAll(".network-item[data-node]")]
      .find(x => x.dataset.node === current);
    if (again) again.focus();
  };
  host.addEventListener("click", (e) => activate(e.target));
  host.addEventListener("keydown", (e) => {
    if (e.key !== "Enter" && e.key !== " ") return;
    const el = e.target.closest("svg [data-node]");
    if (!el) return;
    e.preventDefault();
    activate(el);
  });
}

function networkPositions(nodes) {
  const width = 720, height = 420;
  const cx = width / 2, cy = height / 2;
  const pos = { seed: { x: cx, y: cy } };
  const refs = nodes.filter(n => n.id !== "seed"
    && (n.relations || []).includes("reference")
    && !(n.relations || []).includes("citing"));
  const citing = nodes.filter(n => n.id !== "seed"
    && (n.relations || []).includes("citing"));
  const place = (list, side) => {
    if (!list.length) return;
    const span = Math.PI * 0.86;
    const start = side === "left" ? Math.PI - span / 2 : -span / 2;
    list.forEach((node, i) => {
      const t = list.length === 1 ? 0.5 : i / (list.length - 1);
      const angle = start + span * t;
      pos[node.id] = {
        x: cx + Math.cos(angle) * 250,
        y: cy + Math.sin(angle) * 160,
      };
    });
  };
  place(refs, "left");
  place(citing, "right");
  return pos;
}

function networkGraphHTML(r) {
  const nodes = r.nodes || [];
  const edges = r.edges || [];
  if (!nodes.some(n => n.id === "seed")) return "";
  const focus = litState.networkFocus;
  const neighbors = new Set();
  if (focus) {
    neighbors.add(focus);
    edges.forEach(e => {
      if (e.from === focus) neighbors.add(e.to);
      if (e.to === focus) neighbors.add(e.from);
    });
  }
  const pos = networkPositions(nodes);
  const edgeHTML = edges.map(e => {
    const a = pos[e.from], b = pos[e.to];
    if (!a || !b) return "";
    const dx = b.x - a.x, dy = b.y - a.y;
    const len = Math.hypot(dx, dy) || 1;
    const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
    const off = (e.type === "cited" ? -1 : 1) * 18;
    const cx = mx + (-dy / len) * off;
    const cy = my + (dx / len) * off;
    const dim = focus && e.from !== focus && e.to !== focus;
    return `<path class="edge ${e.type}${dim ? " is-dim" : ""}"
      d="M${a.x.toFixed(1)} ${a.y.toFixed(1)} Q${cx.toFixed(1)} ${cy.toFixed(1)} ${b.x.toFixed(1)} ${b.y.toFixed(1)}">
      <title>${esc(e.label)}</title></path>`;
  }).join("");
  const nodeHTML = nodes.map(n => {
    const p = pos[n.id];
    if (!p) return "";
    const dim = focus && !neighbors.has(n.id);
    const isFocus = focus === n.id;
    const radius = n.id === "seed" ? 16
      : Math.min(11, 6 + (n.degree || 1) * 1.4);
    const rels = n.relations || [];
    const both = rels.includes("reference") && rels.includes("citing");
    const sub = n.id === "seed" ? "seed paper"
      : both ? "cites + cited by"
      : rels.includes("citing") ? "cites seed" : "cited by seed";
    const isSeed = n.id === "seed";
    const label = shortTitle(n.title, 22);
    return `<g class="node ${esc(n.kind)}${isFocus ? " is-focus" : ""}${dim ? " is-dim" : ""}"
      data-node="${esc(n.id)}">
      <title>${esc(n.title)}</title>
      <circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="${radius.toFixed(1)}"/>
      ${isSeed ? "" : `<text class="node-label" x="${p.x.toFixed(1)}" y="${(p.y + radius + 13).toFixed(1)}">${esc(label)}</text>
      <text class="node-sub" x="${p.x.toFixed(1)}" y="${(p.y + radius + 24).toFixed(1)}">${esc(sub)}</text>`}
    </g>`;
  }).join("");
  const dense = nodes.length > 16;
  return `<div class="graph-caption">
      <span>Seed</span><b>${esc(r.seed.title)}</b>
    </div>
  <svg class="network-graph${focus ? " has-focus" : ""}${dense ? " dense" : ""}" viewBox="0 0 720 420"
    role="img" aria-labelledby="netGraphTitle netGraphDesc">
    <title id="netGraphTitle">Citation network for ${esc(r.seed.title)}</title>
    <desc id="netGraphDesc">${esc(r.counts.edges)} verified OpenAlex citation
    edges. A synchronized list follows the graph.</desc>
    <g class="graph-edges">${edgeHTML}</g>
    <g class="graph-nodes">${nodeHTML}</g>
  </svg>`;
}

function networkLegendHTML(r) {
  const dense = ((r.nodes || []).length > 16);
  return `<div class="graph-legend">
    <span><i class="legend-line cites"></i> Connected work cites the seed</span>
    <span><i class="legend-line cited"></i> Seed cites the connected work</span>
  </div>
  <p class="graph-note">One hop only. Node size reflects degree in this view,
  not a citation count.${dense ? " Titles appear for the seed and the selected\n  node; the list carries every title." : ""} Partial data is labelled above.</p>`;
}

function networkListHTML(r) {
  const focus = litState.networkFocus;
  const citing = r.citing || [];
  const refs = r.references || [];
  const linkedRefs = refs.filter(x => x.linked);
  const unlinked = refs.filter(x => !x.linked);
  const item = (x, badge, nodeId) => {
    const isFocus = nodeId && focus === nodeId;
    const inner = `<b>${esc(x.title || "Title unavailable in source")}</b>
      <small>${esc(x.authors || "Authors not available")}${x.year ? ", " + esc(x.year) : ""}${x.venue ? ", " + esc(x.venue) : ""}</small>
      <span class="rel-badge ${badge.cls}">${esc(badge.label)}</span>`;
    if (!nodeId) {
      return `<div class="network-item unlinked">${inner}</div>`;
    }
    return `<button type="button"
      class="network-item${isFocus ? " is-focus" : ""}" data-node="${esc(nodeId)}">
      ${inner}
    </button>`;
  };
  return `<div class="network-list-head">
      <h3>Connected works</h3>
      <span class="muted small">${Math.max(0, (r.counts.nodes || 1) - 1)} nodes</span>
    </div>
    ${citing.length ? `<div class="network-section">
      <h4>Cites the seed (${citing.length})</h4>
      ${citing.map(x => item(x, { cls: "cites", label: "Cites seed" }, x.node_id)).join("")}
    </div>` : ""}
    ${linkedRefs.length ? `<div class="network-section">
      <h4>Cited by the seed (${linkedRefs.length})</h4>
      ${linkedRefs.map(x => item(x, { cls: "cited", label: "Cited by seed" }, x.node_id)).join("")}
    </div>` : ""}
    ${unlinked.length ? `<div class="network-section">
      <h4>Stored references without a graph edge (${unlinked.length})</h4>
      ${unlinked.map(x => item(x, { cls: "unlinked", label: "No graph edge" }, "")).join("")}
    </div>` : ""}
    ${!citing.length && !refs.length ? `<p class="muted small">No stored references or citing works.</p>` : ""}`;
}

function networkDetailHTML(r) {
  const focus = litState.networkFocus;
  const node = focus ? (r.nodes || []).find(n => n.id === focus) : null;
  if (!node) {
    return `<div class="card network-detail">
      <h3>${esc(r.seed.title)}</h3>
      <p class="muted small">${esc(r.seed.authors || "Authors not available")}${r.seed.year ? ", " + esc(r.seed.year) : ""}${r.seed.venue ? ", " + esc(r.seed.venue) : ""}</p>
      <div class="network-detail-grid">
        ${networkFact("Role", "Seed paper")}
        ${networkFact("OpenAlex ID", oaShort(r.seed.oa_id) || "Not stored")}
        ${networkFact("DOI", r.seed.doi || "Not available")}
        ${networkFact("Source", r.seed.source)}
        ${networkFact("Retrieved", r.seed.retrieved_at ? fmtDate(r.seed.retrieved_at) : "Not available")}
      </div>
      <p class="network-note">Select a node or a list row to inspect its
      metadata and the exact relationship. ${esc((r.notes || []).join(" "))}</p>
    </div>`;
  }
  const rels = node.relations || [];
  const both = rels.includes("reference") && rels.includes("citing");
  const relationship = both ? "Cites the seed and is cited by the seed"
    : rels.includes("citing") ? "Cites the seed" : "Cited by the seed";
  const why = both
    ? "OpenAlex reports both citation directions for this work."
    : rels.includes("citing")
      ? "OpenAlex reports this work in the seed's citing-works result."
      : "OpenAlex lists this work in the seed's referenced_works.";
  return `<div class="card network-detail">
    <h3>${esc(node.title)}</h3>
    <p class="muted small">${esc(node.authors || "Authors not available")}${node.year ? ", " + esc(node.year) : ""}${node.venue ? ", " + esc(node.venue) : ""}</p>
    <div class="network-detail-grid">
      ${networkFact("Relationship", relationship)}
      ${networkFact("DOI", node.doi || "Not available")}
      ${networkFact("OpenAlex ID", oaShort(node.oa_id) || "Not available")}
      ${networkFact("Source", "OpenAlex")}
      ${networkFact("Retrieved", node.retrieved_at ? fmtDate(node.retrieved_at) : "Not available")}
    </div>
    <p class="network-note">${esc(why)} Edges are never inferred from shared
    keywords.</p>
    ${node.doi ? `<p class="small" style="margin-top:8px"><a href="https://doi.org/${esc(node.doi)}" target="_blank" rel="noopener">Open DOI ↗</a></p>` : ""}
  </div>`;
}

function networkEmptyHTML(r) {
  const refs = r.references || [];
  const errors = Object.entries(r.errors || {});
  const hint = r.status === "unavailable"
    ? "Verify this paper with its DOI first. The network never invents an edge."
    : "OpenAlex returned no stored references or citing works for this paper. That is an honest empty result, not an error.";
  return `<div class="card network-empty">
    <h3>No verified citation edges yet</h3>
    <p class="muted">${esc(hint)}</p>
    ${errors.length ? `<div class="notice bad">${errors.map(([k, v]) => `<p class="small"><b>${esc(k === "citing" ? "Citing works" : "References")}:</b> ${esc(v)}</p>`).join("")}</div>` : ""}
    ${refs.length ? `<div class="network-section">
      <h4>Stored references (${refs.length})</h4>
      ${refs.map(x => `<div class="network-item unlinked">
        <b>${esc(x.title || "Title unavailable in source")}</b>
        <small>${esc(x.authors || "Authors not available")}${x.year ? ", " + esc(x.year) : ""}${x.venue ? ", " + esc(x.venue) : ""}</small>
        <span class="rel-badge unlinked">${x.linked ? "Linked" : "No graph edge"}</span>
      </div>`).join("")}
    </div>` : ""}
    <p class="network-note">${esc((r.notes || []).join(" "))}</p>
  </div>`;
}

/* ---------- Library ---------- */

async function renderLitLibrary() {
  integrityShell("library", `<div class="loading">Loading library…</div>`);
  try {
    const [lib, papers] = await Promise.all([api("/api/lit/library"), api("/api/papers")]);
    litState.library = lib.items;
    litState.papers = papers;
    integrityShell("library", libraryHTML());
    bindLibrary();
  } catch (e) {
    integrityShell("library", errBox(e.message));
  }
}

function libraryHTML() {
  return `
    <div class="toolbar">
      <input id="libQ" aria-label="Filter saved library" placeholder="Filter by title, author, venue, DOI, tag or note…"
        value="${esc(litState.libraryQ)}">
      <button class="btn" id="libAdd">+ Add manually</button>
      <button class="btn" id="libCsv">Export CSV</button>
    </div>
    <p class="muted small">Duplicates are blocked by DOI or title + year. Every
    record keeps its provider and retrieval date.</p>
    <div id="libList">${libItemsHTML()}</div>`;
}

function libItemsHTML() {
  const q = (litState.libraryQ || "").toLowerCase();
  const items = litState.library.filter(i => !q || [
    i.title, i.authors, i.venue, i.doi, i.tags, i.notes, i.paper_title
  ].some(v => String(v || "").toLowerCase().includes(q)));
  if (!items.length) {
    return `<div class="card empty-state">
      <h3>${litState.library.length ? "No match" : "No saved sources yet"}</h3>
      <p class="muted">${litState.library.length
        ? "No saved source matches this filter."
        : "Save results from Discover, or add a source you found elsewhere with its real metadata."}</p></div>`;
  }
  return `<div class="lit-list">${items.map(i => `
    <article class="lit-item">
      <div class="lit-item-head">
        <div>
          <h3>${esc(i.title)}</h3>
          <p class="muted small">${esc(i.authors || "Authors not available")}${i.year ? ", " + esc(i.year) : ""}${i.venue ? ", " + esc(i.venue) : ""}</p>
        </div>
        <div class="lit-item-side">${sourceBadges(i.source)}</div>
      </div>
      <div class="lit-item-foot">
        <span class="muted small">Retrieved ${esc(fmtDate(i.retrieved_at))}
          ${i.paper_title ? `, linked to ${esc(i.paper_title)}` : ""}
          ${i.tags ? `, ${esc(i.tags)}` : ""}</span>
        <span class="row-set">
          ${i.doi ? `<a class="btn btn-mini" href="https://doi.org/${esc(i.doi)}" target="_blank" rel="noopener">DOI</a>` : ""}
          <button class="btn btn-mini" data-edit="${i.id}">Notes &amp; link</button>
          <button class="btn btn-mini btn-danger" data-del="${i.id}">Delete</button>
        </span>
      </div>
      ${i.notes ? `<p class="small notes-doc">${esc(i.notes)}</p>` : ""}
    </article>`).join("")}</div>`;
}

function bindLibrary() {
  $("#libQ").addEventListener("input", (e) => {
    litState.libraryQ = e.target.value.trim();
    $("#libList").innerHTML = libItemsHTML();
    bindLibraryItemActions();
  });
  bindLibraryItemActions();
  $("#libAdd").addEventListener("click", litManualForm);
  $("#libCsv").addEventListener("click", exportLibraryCsv);
}

function bindLibraryItemActions() {
  const host = $("#libList");
  if (!host || host.dataset.bound) return;
  host.dataset.bound = "1";
  host.addEventListener("click", async (e) => {
    const edit = e.target.closest("[data-edit]");
    const del = e.target.closest("[data-del]");
    if (edit) {
      litItemForm(litState.library.find(i => i.id === edit.dataset.edit));
    } else if (del) {
      const item = litState.library.find(i => i.id === del.dataset.del);
      if (!confirm(`Remove "${item.title}" from your saved library?`)) return;
      try {
        await api("/api/lit/library/" + item.id, { method: "DELETE" });
        toast("Removed from library");
        await renderLitLibrary();
      } catch (err) { toast(err.message, "err"); }
    }
  });
}

function litManualForm() {
  openModal(`
    <h3>Add a source manually</h3>
    <p class="muted small">Only enter metadata you can verify. Empty fields stay
    empty — they are never guessed.</p>
    <form id="manualLitForm" class="form">
      <label>Title *<input name="title" required></label>
      <label>Authors<input name="authors" placeholder="A. Author, B. Author"></label>
      <div class="row">
        <label>Year<input name="year" type="number" min="1900" max="2100"></label>
        <label>Venue<input name="venue" placeholder="Journal or conference"></label>
      </div>
      <label>DOI<input name="doi" placeholder="10.xxxx/xxxxx"></label>
      <label>URL<input name="url" type="url" placeholder="https://…"></label>
      <label>Tags<input name="tags" placeholder="methods, review"></label>
      <label>Notes<textarea name="notes" rows="3"></textarea></label>
      <div class="form-actions">
        <button type="button" class="btn" id="manualCancel">Cancel</button>
        <button class="btn btn-primary" type="submit">Save source</button>
      </div>
    </form>`);
  $("#manualCancel").addEventListener("click", closeModal);
  $("#manualLitForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = new FormData(e.target);
    const val = (k) => (f.get(k) || "").toString().trim();
    const year = val("year") ? Number(val("year")) : null;
    try {
      const saved = await api("/api/lit/library", { method: "POST", body: {
        title: val("title"), authors: val("authors"), year, venue: val("venue"),
        doi: val("doi"), url: val("url"), tags: val("tags"), notes: val("notes"),
        source: "manual" } });
      closeModal();
      toast(saved.duplicate ? "That source is already saved" : "Source saved");
      await renderLitLibrary();
    } catch (err) { toast(err.message, "err"); }
  });
}

function litItemForm(item) {
  if (!item) return;
  openModal(`
    <h3>Notes &amp; link</h3>
    <p class="muted small">${esc(item.title)}</p>
    <form id="litItemForm" class="form">
      <label>Tags<input name="tags" value="${esc(item.tags || "")}"></label>
      <label>Notes<textarea name="notes" rows="4">${esc(item.notes || "")}</textarea></label>
      <label>Linked paper<select name="paper_id">
        <option value="">— not linked —</option>
        ${litState.papers.map(p => `<option value="${p.id}" ${p.id === item.paper_id ? "selected" : ""}>${esc(p.title)}</option>`).join("")}
      </select></label>
      <div class="form-actions">
        <button type="button" class="btn" id="litCancel">Cancel</button>
        <button class="btn btn-primary" type="submit">Save</button>
      </div>
    </form>`);
  $("#litCancel").addEventListener("click", closeModal);
  $("#litItemForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = new FormData(e.target);
    try {
      await api("/api/lit/library/" + item.id, { method: "PATCH", body: {
        tags: (f.get("tags") || "").toString(),
        notes: (f.get("notes") || "").toString(),
        paper_id: (f.get("paper_id") || "").toString() } });
      closeModal();
      toast("Saved");
      await renderLitLibrary();
    } catch (err) { toast(err.message, "err"); }
  });
}

function exportLibraryCsv() {
  if (!litState.library.length) { toast("Nothing to export yet", "err"); return; }
  const cols = ["title", "authors", "year", "venue", "doi", "url", "source",
    "retrieved_at", "tags", "notes"];
  const cell = (v) => '"' + String(v ?? "").replace(/"/g, '""') + '"';
  const csv = [cols.join(",")].concat(
    litState.library.map(i => cols.map(c => cell(i[c])).join(","))).join("\r\n");
  const blob = new Blob(["\ufeff" + csv], { type: "text/csv;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "researca-literature-library.csv";
  a.click();
  URL.revokeObjectURL(a.href);
}

/* ---------- Compare ---------- */

async function renderLitCompare() {
  integrityShell("compare", `<div class="loading">Loading matrices…</div>`);
  try {
    const [m, lib] = await Promise.all([api("/api/comparisons"), api("/api/lit/library")]);
    litState.matrices = m.matrices;
    litState.library = lib.items;
    if (litState.matrixId) {
      try { litState.matrix = await api("/api/comparisons/" + litState.matrixId); }
      catch { litState.matrixId = ""; litState.matrix = null; }
    }
    drawCompare();
  } catch (e) { integrityShell("compare", errBox(e.message)); }
}

function drawCompare() {
  integrityShell("compare", litState.matrixId ? matrixViewHTML() : compareListHTML());
  bindCompare();
}

function compareListHTML() {
  return `
    <div class="card">
      <h3>New comparison matrix</h3>
      <p class="muted small">Columns are yours to edit. Cells only contain text you
      enter or real stored metadata — nothing is auto-filled as a guess.</p>
      <form id="matrixForm" class="form">
        <label>Title *<input name="title" required placeholder="Methods comparison for the review"></label>
        <label>Columns (comma-separated, optional)
          <input name="columns" placeholder="Authors, Year, Venue, Method, Dataset, Key finding, Limitations, Relevance / gap"></label>
        <div class="form-actions"><button class="btn btn-primary" type="submit">Create matrix</button></div>
      </form>
    </div>
    ${litState.matrices.length ? `<div class="lit-list" id="matrixList">
      ${litState.matrices.map(m => `
        <article class="lit-item">
          <div class="lit-item-head">
            <div><h3>${esc(m.title)}</h3>
              <p class="muted small">${m.row_count} row(s), updated ${esc(fmtDate(m.updated_at))}</p></div>
            <div class="lit-item-side"><button class="btn btn-mini btn-primary" data-open="${m.id}">Open matrix</button></div>
          </div>
        </article>`).join("")}</div>`
      : `<div class="card empty-state" id="matrixList"><h3>No matrices yet</h3>
         <p class="muted">Create one above, then add rows from your saved library.</p></div>`}`;
}

function matrixViewHTML() {
  const m = litState.matrix;
  return `
    <div class="row-set page-actions">
      <button class="btn btn-mini" id="matrixBack">← All matrices</button>
      <button class="btn btn-mini" id="matrixCols">Edit columns</button>
      <button class="btn btn-mini btn-danger" id="matrixDelete">Delete matrix</button>
    </div>
    <h3 style="margin-top:12px">${esc(m.title)}</h3>
    <p class="muted small">Edited ${esc(fmtDate(m.updated_at))}. Empty cells render
    as “Not available”; they are never filled automatically.</p>
    <div class="toolbar">
      <select id="rowSource">
        <option value="">— manual row —</option>
        ${litState.library.map(i => `<option value="${i.id}">${esc(i.title)}</option>`).join("")}
      </select>
      <input id="rowLabel" aria-label="Comparison row label" placeholder="Row label (required for a manual row)">
      <button class="btn btn-primary" id="rowAdd">Add row</button>
    </div>
    <div class="table-wrap"><table class="data matrix-table">
      <thead><tr>
        <th>Source</th>
        ${m.columns.map(c => `<th>${esc(c)}</th>`).join("")}
        <th></th>
      </tr></thead>
      <tbody>
        ${m.rows.length ? m.rows.map(row => `
          <tr>
            <td><b>${esc(row.label)}</b>${row.source_id ? `<div class="muted small">from library</div>` : `<div class="muted small">manual row</div>`}</td>
            ${m.columns.map(c => `<td><textarea class="cell-input" rows="2"
              data-row="${row.id}" data-col="${esc(c)}"
              data-orig="${esc(row.values[c] || "")}"
              placeholder="Not available">${esc(row.values[c] || "")}</textarea></td>`).join("")}
            <td><button class="btn btn-mini btn-danger" data-delrow="${row.id}">✕</button></td>
          </tr>`).join("")
          : `<tr><td colspan="${m.columns.length + 2}" class="muted">No rows yet — add one from your library or create a manual row.</td></tr>`}
      </tbody>
    </table></div>`;
}

function bindCompare() {
  if (litState.matrixId) {
    $("#matrixBack").addEventListener("click", () => {
      litState.matrixId = ""; litState.matrix = null; renderLitCompare();
    });
    $("#matrixCols").addEventListener("click", matrixColumnsModal);
    $("#matrixDelete").addEventListener("click", async () => {
      if (!confirm("Delete this matrix and all its rows?")) return;
      try {
        await api("/api/comparisons/" + litState.matrixId, { method: "DELETE" });
        litState.matrixId = ""; litState.matrix = null;
        toast("Matrix deleted"); await renderLitCompare();
      } catch (e) { toast(e.message, "err"); }
    });
    $("#rowAdd").addEventListener("click", async () => {
      const sourceId = $("#rowSource").value;
      const label = $("#rowLabel").value.trim();
      if (!sourceId && !label) { toast("Choose a saved source or enter a row label", "err"); return; }
      try {
        litState.matrix = await api(`/api/comparisons/${litState.matrixId}/rows`,
          { method: "POST", body: { source_id: sourceId, label } });
        toast("Row added");
        drawCompare();
      } catch (e) { toast(e.message, "err"); }
    });
    const table = $(".matrix-table");
    table.addEventListener("change", async (e) => {
      const cell = e.target.closest(".cell-input");
      if (!cell || cell.value === cell.dataset.orig) return;
      try {
        litState.matrix = await api("/api/comparisons/rows/" + cell.dataset.row,
          { method: "PATCH", body: { values: { [cell.dataset.col]: cell.value } } });
        cell.dataset.orig = cell.value;
        toast("Cell saved");
      } catch (err) { toast(err.message, "err"); }
    });
    table.addEventListener("click", async (e) => {
      const btn = e.target.closest("[data-delrow]");
      if (!btn) return;
      if (!confirm("Delete this row?")) return;
      try {
        await api("/api/comparisons/rows/" + btn.dataset.delrow, { method: "DELETE" });
        litState.matrix = await api("/api/comparisons/" + litState.matrixId);
        drawCompare();
      } catch (err) { toast(err.message, "err"); }
    });
    return;
  }
  $("#matrixForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = new FormData(e.target);
    const cols = (f.get("columns") || "").toString().split(",").map(s => s.trim()).filter(Boolean);
    try {
      const m = await api("/api/comparisons", { method: "POST", body: {
        title: (f.get("title") || "").toString().trim(),
        columns: cols.length ? cols : null } });
      litState.matrixId = m.id;
      litState.matrix = m;
      toast("Matrix created");
      drawCompare();
    } catch (err) { toast(err.message, "err"); }
  });
  const list = $("#matrixList");
  list.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-open]");
    if (!btn) return;
    litState.matrixId = btn.dataset.open;
    renderLitCompare();
  });
}

function matrixColumnsModal() {
  const m = litState.matrix;
  openModal(`
    <h3>Comparison columns</h3>
    <p class="muted small">One label per line. Existing cell text is preserved
    but only visible for columns that still exist.</p>
    <form id="colsForm" class="form">
      <label>Columns<textarea name="columns" rows="8">${esc(m.columns.join("\n"))}</textarea></label>
      <div class="form-actions">
        <button type="button" class="btn" id="colsCancel">Cancel</button>
        <button class="btn btn-primary" type="submit">Save columns</button>
      </div>
    </form>`);
  $("#colsCancel").addEventListener("click", closeModal);
  $("#colsForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const raw = new FormData(e.target).get("columns").toString();
    const cols = raw.split("\n").map(s => s.trim()).filter(Boolean);
    try {
      litState.matrix = await api("/api/comparisons/" + litState.matrixId,
        { method: "PATCH", body: { columns: cols } });
      closeModal(); toast("Columns updated"); drawCompare();
    } catch (err) { toast(err.message, "err"); }
  });
}

/* ---------- Originality ---------- */

async function renderLitOriginality() {
  integrityShell("originality", `<div class="loading">Checking extracted text…</div>`);
  try {
    const [status, papers] = await Promise.all([
      api("/api/lit/extraction-status"), api("/api/papers")]);
    litState.docs = status.documents;
    litState.papers = papers;
    if (!litState.simDoc || !litState.docs.some(d => d.id === litState.simDoc)) {
      litState.simDoc = ((litState.docs.find(d => d.extracted) || litState.docs[0]) || {}).id || "";
    }
    litState.simTargets = litState.simTargets.filter(id =>
      id !== litState.simDoc && litState.docs.some(d => d.id === id && d.extracted));
    if (!litState.paperId && papers.length) litState.paperId = papers[0].id;
    drawOriginality();
  } catch (e) { integrityShell("originality", errBox(e.message)); }
}

function targetListHTML() {
  const candidates = litState.docs.filter(d => d.id !== litState.simDoc);
  if (!candidates.length) {
    return `<p class="muted small">Upload at least two documents in Documents to compare.</p>`;
  }
  return `<div class="check-list" id="simTargets">
    ${candidates.map(d => `
      <label class="${d.extracted ? "" : "muted"}">
        <input type="checkbox" value="${d.id}"
          ${litState.simTargets.includes(d.id) ? "checked" : ""}
          ${d.extracted ? "" : "disabled"}>
        <span>${esc(d.title)}
          <span class="muted small">${d.extracted
            ? `v${d.extracted_version}, ${d.char_count.toLocaleString()} chars`
            : "extract text first"}</span></span>
      </label>`).join("")}</div>`;
}

function simResultHTML() {
  if (litState.simError) {
    return `<div class="card error-box"><h3>Comparison not run</h3>
      <p>${esc(litState.simError)}</p></div>`;
  }
  if (!litState.simResult) return "";
  const r = litState.simResult;
  const tone = r.overall_pct >= 25 ? "s-bad" : r.overall_pct >= 10 ? "s-rev" : "s-ok";
  return `
    <div class="card">
      <div class="detail-head">
        <div><h3>Similarity estimate</h3>
          <p class="muted small">${esc(r.document.title)}. Compared
          ${r.compared.length} document(s) locally on ${esc(fmtDate(r.created_at))}.</p></div>
        <span class="badge ${tone}">${r.overall_pct}% highest</span>
      </div>
      <div class="stat-row">
        <div class="stat"><span>Highest combined</span><b>${r.overall_pct}%</b>
          <small>${esc(r.closest_document || "—")}</small></div>
        <div class="stat"><span>5-word shingle Jaccard</span><b>${r.jaccard_pct}%</b></div>
        <div class="stat"><span>Token cosine</span><b>${r.cosine_pct}%</b></div>
        <div class="stat"><span>Matched passages</span><b>${r.passage_total}</b></div>
      </div>
      <div class="table-wrap"><table class="data">
        <thead><tr><th>Compared document</th><th>Jaccard</th><th>Cosine</th>
          <th>Combined</th><th>Passages</th></tr></thead>
        <tbody>${r.compared.map(c => `
          <tr><td><b>${esc(c.title)}</b>${c.note ? `<div class="muted small">${esc(c.note)}</div>` : ""}</td>
            <td>${c.jaccard_pct}%</td><td>${c.cosine_pct}%</td>
            <td><b>${c.combined_pct}%</b></td><td>${c.matched_passages}</td></tr>`).join("")}
        </tbody></table></div>
      ${r.warnings.length ? `<div class="notice">${r.warnings.map(esc).join("<br>")}</div>` : ""}
      ${Object.keys(r.errors || {}).length ? `<div class="notice bad">
        ${Object.entries(r.errors).map(([id, msg]) => `<b>${esc(id)}:</b> ${esc(msg)}`).join("<br>")}
      </div>` : ""}
      <h4>Matched passages</h4>
      ${r.passages.length ? r.passages.map(p => `
        <div class="passage"><span class="pct">${p.score_pct}%</span>
          <p class="small"><b>Your text</b>, paragraph ${p.source_paragraph ?? "—"}
            ${p.source_start != null ? `, offset ${p.source_start}` : ""}</p>
          <p>${esc(p.source_text)}</p>
          <p class="small"><b>${esc(p.document_title)}</b>, paragraph ${p.target_paragraph ?? "—"}</p>
          <p class="muted">${esc(p.target_text)}</p>
        </div>`).join("")
        : `<p class="muted small">No paragraph-level matches above the reporting threshold.</p>`}
      <p class="muted small notes-doc"><b>Method:</b> ${esc(r.method)}<br>
        <b>Coverage limit:</b> ${esc(r.disclaimer)}</p>
    </div>`;
}

function writingHTML(w) {
  return `
    <div class="stat-row">
      <div class="stat"><span>Words</span><b>${w.words}</b></div>
      <div class="stat"><span>Sentences</span><b>${w.sentences}</b></div>
      <div class="stat"><span>Avg sentence</span><b>${w.avg_sentence_words}</b><small>words</small></div>
      <div class="stat"><span>Readability estimate</span><b>${w.flesch_reading_ease}</b>
        <small>${esc(w.readability_level)}</small></div>
      <div class="stat"><span>Passive indicators</span><b>${w.passive_pct}%</b>
        <small>of sentences</small></div>
      <div class="stat"><span>Citation markers</span><b>${w.citation_markers}</b></div>
    </div>
    <h4>Suggestions</h4>
    <ul>${w.suggestions.map(s => `<li>${esc(s)}</li>`).join("")}</ul>
    ${w.passive_examples.length ? `<details><summary>Passive-voice examples</summary>
      <ul>${w.passive_examples.map(s => `<li>${esc(s)}</li>`).join("")}</ul></details>` : ""}
    ${w.overused_words.length ? `<p class="muted small">Overused:
      ${w.overused_words.map(o => `${esc(o.word)} (${o.count})`).join(", ")}</p>` : ""}
    <p class="muted small notes-doc">${esc(w.readability_note)} ${esc(w.disclaimer)}</p>`;
}

function declarationStateHTML() {
  if (!litState.papers.length) {
    return `<p class="muted small">Create a paper first — declarations are attached
      to a specific manuscript.</p>`;
  }
  if (!litState.declaration) return `<p class="muted small">Loading declaration state…</p>`;
  const d = litState.declaration;
  if (!d.latest) return `<p class="muted small">No declaration signed for this paper
    yet.</p>`;
  return `
    <div class="disclosure">${esc(d.latest.disclosure)}</div>
    <p class="muted small">Signed by <b>${esc(d.latest.created_by)}</b> on
      ${esc(d.latest.created_at)}. ${esc(d.latest.attestation)}</p>
    ${d.history.length > 1 ? `<details><summary>Earlier declarations
      (${d.history.length - 1})</summary><ul>
      ${d.history.slice(1).map(h => `<li><span class="muted small">${esc(h.created_at)},
       by ${esc(h.created_by)}</span><br>${esc(h.disclosure)}</li>`).join("")}
      </ul></details>` : ""}`;
}

function drawOriginality() {
  const doc = litState.docs.find(d => d.id === litState.simDoc);
  const extracted = litState.docs.filter(d => d.extracted);
  integrityShell("originality", `
    <div class="two-col">
      <div class="card">
        <h3>1. Manuscript</h3>
        <p class="muted small">Choose the document to check. Text extraction runs
        locally — the file never leaves this machine.</p>
        <label class="field-label">Document
          <select id="simDoc">${litState.docs.length
            ? litState.docs.map(d => `<option value="${d.id}" ${d.id === litState.simDoc ? "selected" : ""}>${esc(d.title)}${d.extracted ? "" : " — no extracted text"}</option>`).join("")
            : `<option value="">No documents yet</option>`}</select>
        </label>
        ${doc && !doc.extracted ? `<div class="notice">No text extracted for the
          current version. <button class="btn btn-mini" id="extractSelected">Extract text now</button></div>` : ""}
        ${doc && doc.extracted ? `<p class="muted small">${esc(doc.method)};
          ${doc.char_count.toLocaleString()} characters, version ${doc.extracted_version},
          extracted ${esc(fmtDate(doc.extracted_at))}</p>` : ""}
        ${!litState.docs.length ? `<p class="muted small">Upload a DOCX, PDF, TXT or
          Markdown file in <a href="#/documents">Documents</a> first.</p>` : ""}
      </div>
      <div class="card">
        <h3>2. Compare against</h3>
        <p class="muted small">Only documents you uploaded and extracted can be
        compared. The check never searches the web.</p>
        ${targetListHTML()}
        <button class="btn btn-primary" id="simRun"
          ${!doc || !doc.extracted ? "disabled" : ""}>Run local comparison</button>
      </div>
    </div>
    ${simResultHTML()}
    <div class="card">
      <div class="detail-head">
        <div><h3>Writing-quality report</h3>
          <p class="muted small">Deterministic indicators from the extracted text.
          Not an AI detector; nothing is rewritten.</p></div>
        <button class="btn" id="writingRun"
          ${!doc || !doc.extracted ? "disabled" : ""}>Run report</button>
      </div>
      <div id="writingOut">${litState.writing ? writingHTML(litState.writing)
        : `<p class="muted small">Run the report to see sentence length, estimated
           readability, passive-voice indicators and citation markers.</p>`}</div>
    </div>
    <div class="card">
      <h3>Authorship &amp; AI-use declaration</h3>
      <p class="muted small">A timestamped author attestation for the submission
      pack. It is not automated detection, and this product contains no
      AI “humanizer”.</p>
      <label class="field-label">Paper
        <select id="declPaper">${litState.papers.length
          ? litState.papers.map(p => `<option value="${p.id}" ${p.id === litState.paperId ? "selected" : ""}>${esc(p.title)}</option>`).join("")
          : `<option value="">No papers yet</option>`}</select>
      </label>
      <form id="declForm" class="form">
        <label>Declaration statement *<textarea name="statement" rows="3"
          required minlength="20" placeholder="e.g. I used [tool] for language editing of Sections 2–3; I reviewed and verified all content."></textarea></label>
        <label class="check-line"><input type="checkbox" name="ai_used" id="declAi">
          Generative AI tools were used</label>
        <div id="declAiFields" class="hidden">
          <label>Tools (name and version) *<input name="tools"
            placeholder="e.g. Example LLM, version 2.1"></label>
          <label>What they were used for *<input name="scope"
            placeholder="e.g. grammar and clarity editing"></label>
        </div>
        <div class="form-actions"><button class="btn btn-primary" type="submit"
          ${!litState.papers.length ? "disabled" : ""}>Sign declaration</button></div>
      </form>
      <div id="declState">${declarationStateHTML()}</div>
    </div>`);
  bindOriginality();
  if (litState.paperId) refreshDeclaration();
}

function bindOriginality() {
  $("#simDoc")?.addEventListener("change", (e) => {
    litState.simDoc = e.target.value;
    litState.simTargets = [];
    litState.simResult = null;
    litState.simError = "";
    litState.writing = null;
    drawOriginality();
  });
  $("#extractSelected")?.addEventListener("click", async (e) => {
    e.target.disabled = true;
    try {
      const r = await api(`/api/documents/${litState.simDoc}/extract`, { method: "POST" });
      toast(`Extracted ${r.char_count.toLocaleString()} characters`);
      await renderLitOriginality();
    } catch (err) { toast(err.message, "err"); e.target.disabled = false; }
  });
  $("#simTargets")?.addEventListener("change", () => {
    litState.simTargets = $$("#simTargets input:checked").map(i => i.value);
  });
  $("#simRun")?.addEventListener("click", async (e) => {
    if (!litState.simTargets.length) {
      toast("Select at least one document to compare against", "err"); return;
    }
    e.target.disabled = true;
    e.target.textContent = "Comparing locally…";
    try {
      litState.simResult = await api("/api/similarity/run", { method: "POST",
        body: { document_id: litState.simDoc, target_ids: litState.simTargets } });
      litState.simError = "";
      toast("Comparison complete");
    } catch (err) {
      litState.simError = err.message;
    }
    drawOriginality();
  });
  $("#writingRun")?.addEventListener("click", async (e) => {
    e.target.disabled = true;
    try {
      litState.writing = await api("/api/writing/report", { method: "POST",
        body: { document_id: litState.simDoc } });
      $("#writingOut").innerHTML = writingHTML(litState.writing);
    } catch (err) {
      $("#writingOut").innerHTML = `<div class="notice bad">${esc(err.message)}</div>`;
    } finally {
      e.target.disabled = false;
    }
  });
  $("#declAi")?.addEventListener("change", (e) => {
    $("#declAiFields").classList.toggle("hidden", !e.target.checked);
  });
  $("#declPaper")?.addEventListener("change", async (e) => {
    litState.paperId = e.target.value;
    litState.declaration = null;
    $("#declState").innerHTML = `<p class="muted small">Loading…</p>`;
    await refreshDeclaration();
  });
  $("#declForm")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!litState.paperId) { toast("Select a paper first", "err"); return; }
    const f = new FormData(e.target);
    try {
      await api(`/api/papers/${litState.paperId}/declaration`, { method: "POST",
        body: {
          statement: (f.get("statement") || "").toString().trim(),
          ai_used: !!f.get("ai_used"),
          tools: (f.get("tools") || "").toString().trim(),
          scope: (f.get("scope") || "").toString().trim() } });
      toast("Declaration signed and timestamped");
      e.target.reset();
      $("#declAiFields").classList.add("hidden");
      await refreshDeclaration();
    } catch (err) { toast(err.message, "err"); }
  });
}

async function refreshDeclaration() {
  if (!litState.paperId) return;
  try {
    litState.declaration = await api(`/api/papers/${litState.paperId}/declaration`);
  } catch (e) {
    litState.declaration = { latest: null, history: [], error: e.message };
  }
  const el = $("#declState");
  if (el) el.innerHTML = declarationStateHTML();
}

/* ---------- Drafts ---------- */

async function renderLitDrafts() {
  integrityShell("drafts", `
    <div class="card empty-state">
      <span class="badge phase-badge2">Not in the beta</span>
      <h3>Source-linked drafts</h3>
      <p class="muted">The draft editor is postponed until after the beta. When it
      ships, citations can only come from your saved library and unresolved
      citations will stay explicit placeholders.</p>
      <p class="muted small notes-doc">Honest scope: no generated claims and no
      fabricated references. The Library and Compare tabs already provide the
      evidence base for writing.</p>
    </div>`);
}

/* ---------- Phase 7: administration ---------- */

function secretModal(title, secret, note) {
  openModal(`
    <div class="modal-head"><h3>${esc(title)}</h3></div>
    <p class="muted small">${esc(note)}</p>
    <div class="secret-code"><code id="secretCode">${esc(secret)}</code></div>
    <div class="row-set">
      <button class="btn btn-primary" id="copySecret" type="button">Copy</button>
      <button class="btn" id="closeSecret" type="button">Done</button>
    </div>`);
  $("#copySecret").addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(secret);
      toast("Copied to clipboard");
    } catch {
      const range = document.createRange();
      range.selectNodeContents($("#secretCode"));
      const sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
      toast("Code selected — press Ctrl+C to copy");
    }
  });
  $("#closeSecret").addEventListener("click", closeModal);
}

async function renderAdmin() {
  const [data, invites, audit] = await Promise.all([
    api("/api/admin/users"),
    api("/api/admin/invites"),
    api("/api/admin/audit?limit=100"),
  ]);
  const me = AUTH.user || {};
  const userRows = data.users.map(u => {
    const self = u.id === me.id;
    const role = u.is_admin
      ? '<span class="badge s-ok">Administrator</span>'
      : '<span class="badge">Researcher</span>';
    const roleBtn = self
      ? '<span class="muted small">Current account</span>'
      : `<button class="btn btn-mini" data-role="${u.is_admin ? "0" : "1"}"
           data-id="${esc(u.id)}" data-name="${esc(u.username)}">
           ${u.is_admin ? "Make researcher" : "Make administrator"}</button>`;
    return `<tr>
      <td><b>${esc(u.username)}</b>${self ? ' <span class="muted small">(you)</span>' : ""}
        <br><span class="muted small">${esc(u.display_name || "No display name")}
        ${u.email ? ", " + esc(u.email) : ""}</span></td>
      <td>${role}</td>
      <td class="col-date">${esc(fmtDate(u.created_at))}</td>
      <td class="admin-actions">${roleBtn}
        <button class="btn btn-mini" data-reset="${esc(u.id)}"
          data-name="${esc(u.username)}">Reset password</button></td>
    </tr>`;
  }).join("");
  const inviteRows = invites.invites.length ? invites.invites.map(i => `<tr>
      <td><span class="badge ${i.state === "active" ? "s-ok" : i.state === "revoked" ? "s-bad" : ""}">${esc(i.state)}</span></td>
      <td>${esc(i.note || "—")}<br><span class="muted small">by ${esc(i.created_by_username || "—")}</span></td>
      <td>${esc(fmtDate(i.created_at))}<br><span class="muted small">expires ${esc(fmtDate(i.expires_at))}</span></td>
      <td>${i.used_by_username ? esc(i.used_by_username) : "—"}</td>
      <td>${i.state === "active"
        ? `<button class="btn btn-mini btn-danger" data-revoke="${esc(i.id)}">Revoke</button>`
        : ""}</td>
    </tr>`).join("")
    : `<tr><td colspan="5" class="muted">No invites yet.</td></tr>`;
  const auditRows = audit.entries.length ? audit.entries.map(e => `<tr>
      <td class="muted small">${esc(String(e.created_at || "").replace("T", " ").slice(0, 19))}</td>
      <td>${esc(e.actor_username || "—")}</td>
      <td><b>${esc(e.action)}</b></td>
      <td>${esc(e.target || "—")}</td>
      <td class="muted small">${esc(e.detail || "")}</td>
      <td class="muted small">${esc(e.ip || "")}</td>
    </tr>`).join("")
    : `<tr><td colspan="6" class="muted">No audit entries yet.</td></tr>`;
  $("#view").innerHTML = `
    <h2>Administration</h2>
    <p class="muted">Invite-only accounts, roles and a security audit trail.
    No email is sent — share invite codes through your own channel.</p>
    <div class="card"><h3>Owner administration</h3>
      <p class="muted">The owner-only administration portal: accounts, subscriptions
      and payments, API credentials, research counts, analytics, storage, security
      and platform settings. Never contains manuscript text or credential values.</p>
      <a class="btn btn-primary" href="/admin">Open owner portal</a>
    </div>
    <div class="card"><h3>Operations Command Center</h3>
      <p class="muted">Live agent, task, workflow, QA and owner-approval telemetry
      for administrators. Operational metadata only — never manuscript content.</p>
      <a class="btn" href="/admin/command-center">Open Command Center</a>
    </div>
    <div class="card"><h3>Invite a researcher</h3>
      <form id="inviteForm" class="form">
        <div class="row">
          <label>Expires in (days)<input name="days" type="number" min="1" max="30" value="${invites.ttl_days}"></label>
          <label>Note (optional)<input name="note" maxlength="200" placeholder="e.g. Dr. Rao — materials group"></label>
        </div>
        <div class="form-actions"><button class="btn btn-primary" type="submit">Create one-time invite</button></div>
      </form>
      <p class="muted small">The code is shown once, stored only as a hash,
      expires automatically and stops working after one registration.</p>
    </div>
    <div class="card"><h3>Accounts <span class="muted small">(${data.total})</span></h3>
      <div class="table-wrap"><table class="data"><thead><tr>
        <th>Account</th><th>Role</th><th>Created</th><th>Actions</th>
      </tr></thead><tbody>${userRows}</tbody></table></div>
    </div>
    <div class="card"><h3>Invites</h3>
      <div class="table-wrap"><table class="data"><thead><tr>
        <th>State</th><th>Note</th><th>Created</th><th>Used by</th><th></th>
      </tr></thead><tbody>${inviteRows}</tbody></table></div>
    </div>
    <div class="card"><h3>Security audit</h3>
      <p class="muted small">Administrator actions are recorded with actor,
      time and IP. Audit entries contain no manuscript content.</p>
      <div class="table-wrap"><table class="data"><thead><tr>
        <th>When</th><th>Actor</th><th>Action</th><th>Target</th><th>Detail</th><th>IP</th>
      </tr></thead><tbody>${auditRows}</tbody></table></div>
    </div>`;

  $("#inviteForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = new FormData(e.target);
    try {
      const inv = await api("/api/admin/invites", { method: "POST", body: {
        days: Number(f.get("days") || 7),
        note: (f.get("note") || "").toString().trim() } });
      secretModal("Invite created", inv.code,
        `Share this code with the researcher. It expires ${fmtDate(inv.expires_at)} and works once.`);
      render();
    } catch (err) { toast(err.message, "err"); }
  });
  $$("[data-role]", $("#view")).forEach(btn => btn.addEventListener("click", async () => {
    const makeAdmin = btn.dataset.role === "1";
    if (!confirm(`${makeAdmin ? "Make" : "Make"} ${btn.dataset.name} ${makeAdmin ? "an administrator" : "a researcher"}?`)) return;
    try {
      await api(`/api/admin/users/${btn.dataset.id}/role`,
        { method: "PATCH", body: { is_admin: makeAdmin } });
      toast("Role updated");
      render();
    } catch (err) { toast(err.message, "err"); }
  }));
  $$("[data-reset]", $("#view")).forEach(btn => btn.addEventListener("click", () => {
    openModal(`
      <div class="modal-head"><h3>Reset password</h3></div>
      <p class="muted small">Set a password for <b>${esc(btn.dataset.name)}</b>, or
      leave the field blank to generate a one-time temporary password. All of
      their sessions are signed out.</p>
      <form id="resetForm" class="form">
        <label>New password (optional)<input name="password" type="password"
          minlength="8" autocomplete="new-password" placeholder="Leave blank to generate"></label>
        <div class="form-actions">
          <button type="button" class="btn" id="cancelReset">Cancel</button>
          <button type="submit" class="btn btn-primary">Reset password</button>
        </div>
      </form>`);
    $("#cancelReset").addEventListener("click", closeModal);
    $("#resetForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const pw = (new FormData(e.target).get("password") || "").toString();
      try {
        const r = await api(`/api/admin/users/${btn.dataset.reset}/reset-password`,
          { method: "POST", body: { new_password: pw } });
        closeModal();
        if (r.generated) {
          secretModal("Temporary password", r.temporary_password,
            "Give this to the researcher through a secure channel. It is shown once and cannot be retrieved.");
        } else {
          toast("Password set — their sessions were signed out");
        }
        render();
      } catch (err) { toast(err.message, "err"); }
    });
  }));
  $$("[data-revoke]", $("#view")).forEach(btn => btn.addEventListener("click", async () => {
    if (!confirm("Revoke this invite? It will stop working immediately.")) return;
    try {
      await api(`/api/admin/invites/${btn.dataset.revoke}/revoke`, { method: "POST" });
      toast("Invite revoked");
      render();
    } catch (err) { toast(err.message, "err"); }
  }));
}

async function renderSettings() {
  const [me, s] = await Promise.all([api("/api/auth/me"), api("/api/summary")]);
  $("#view").innerHTML = `
    <h2>Settings</h2>
    <div class="two-col">
      <div class="card"><h3>Researcher profile</h3>
        <p class="muted small">Signed in as <b>${esc(me.username)}</b>. Shown on your
        activity history. Your ORCID iD is stored exactly as entered and is used
        only for the optional public-works import when that feature is enabled
        on this instance. No ORCID password or OAuth token is stored.</p>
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
      <p class="muted small">This Research Hub address is detected from the current
      browser session. Command Center links are local development defaults and may
      not exist on a deployed server.</p>
      <div class="table-wrap"><table class="data"><tbody>
        <tr><td>Research Hub (this app)</td><td>${esc(location.origin)}</td></tr>
        <tr><td>Command Center dashboard</td><td>
          <a class="service-url" href="http://127.0.0.1:8501" target="_blank" rel="noopener">http://127.0.0.1:8501</a>
          <span class="muted small">(local default)</span></td></tr>
        <tr><td>Command Center API</td><td>
          <a class="service-url" href="http://127.0.0.1:8000/docs" target="_blank" rel="noopener">http://127.0.0.1:8000/docs</a>
          <span class="muted small">(local default)</span></td></tr>
      </tbody></table></div>
    </div>
    <div class="card"><h3>Data &amp; privacy</h3>
      <p class="muted small">Research data is stored on this installation: papers and
      history in <b>data/research_hub.db</b>, uploaded files in <b>data/documents/</b>.
      Uploaded files sit outside every web-served directory and are served only
      through authenticated downloads. Literature discovery sends <b>only your
      search phrase</b> to Crossref, OpenAlex or DOAJ and stores the returned
      metadata with its source and retrieval date; manuscripts, notes, profile
      details and uploaded files are never sent to those providers. No
      third-party analytics or advertising scripts are loaded. See
      <b>SECURITY_AND_COMPLIANCE.md</b> for the full posture.</p>
    </div>
    <div class="card"><h3>Your data</h3>
      <p class="muted small">Download a ZIP containing <b>data.json</b> (profile,
      papers, library, comparisons, declarations, submission packs, follows and
      import history) plus every stored document version. The archive is built
      locally and returned only to you.</p>
      <div class="row-set">
        <a class="btn" href="/api/account/export" download>Download my data (ZIP)</a>
        <button class="btn btn-danger" id="deleteAccount" type="button">Delete my account…</button>
      </div>
      <p class="muted small">Deleting removes your papers, documents, library,
      comparisons, declarations, submission packs, follows and account. Stored
      files are deleted from disk. Administrator audit entries are retained as
      security records and contain no manuscript content. This cannot be undone.</p>
    </div>
    <div class="card" id="sentinelCard">
      <h3>System health</h3>
      <p class="muted small">Loading local watchdog status…</p>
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
      updateProfileUI();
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
  $("#deleteAccount").addEventListener("click", () => {
    openModal(`
      <div class="modal-head"><h3>Delete your account</h3></div>
      <p class="muted small">This permanently removes your papers, uploaded
      files, library, comparisons, declarations, submission packs and profile.
      It cannot be undone. Your current password is required.</p>
      <form id="deleteAccountForm" class="form">
        <label>Current password<input name="password" type="password" required
          autocomplete="current-password"></label>
        <label>Type DELETE to confirm<input name="confirm" required
          autocomplete="off" spellcheck="false" placeholder="DELETE"></label>
        <div class="form-actions">
          <button type="button" class="btn" id="cancelDelete">Cancel</button>
          <button type="submit" class="btn btn-danger">Delete permanently</button>
        </div>
      </form>`);
    $("#cancelDelete").addEventListener("click", closeModal);
    $("#deleteAccountForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const f = new FormData(e.target);
      const typed = (f.get("confirm") || "").toString().trim();
      if (typed !== "DELETE") { toast('Type DELETE exactly to confirm', "err"); return; }
      try {
        await api("/api/account/delete", { method: "POST",
          body: { password: (f.get("password") || "").toString() } });
        closeModal();
        AUTH = { setup_required: false, authenticated: false, user: null };
        showAuth();
      } catch (err) { toast(err.message, "err"); }
    });
  });
  loadSentinelStatus();
}

async function loadSentinelStatus() {
  const host = $("#sentinelCard");
  if (!host) return;
  let s;
  try {
    s = await api("/api/sentinel/status");
  } catch (e) {
    host.innerHTML = `<h3>System health</h3>
      <p class="muted small">Watchdog status is unavailable: ${esc(e.message)}</p>`;
    return;
  }
  const run = s.last_run;
  const badgeCls = run ? (run.status === "ok" ? "s-ok"
    : run.status === "warn" ? "s-rev" : "s-bad") : "";
  const runBadge = run
    ? `<span class="badge ${badgeCls}">${esc(String(run.status).toUpperCase())}</span>`
    : `<span class="badge">NOT RUN YET</span>`;
  const incidents = (s.incidents || []).slice(0, 5);
  const diskText = s.disk && s.disk.free_mb != null
    ? `${s.disk.free_mb.toLocaleString()} MB` : "Unavailable";
  const backupText = s.backup && s.backup.exists
    ? `${esc(String(s.backup.age_hours))} h old` : "None found";
  host.innerHTML = `
    <h3>System health <span class="badge">SENTINEL LAYER 1</span></h3>
    <p class="muted small">A local deterministic watchdog checks the service,
    database, disk space, backups, expired cache/sessions and logs. It can restart
    the service only with an operator-supplied command. It never edits code or
    research data and never sends anything to an AI provider.</p>
    <div class="stat-row">
      <div class="stat"><span>Last run</span><b>${runBadge}</b>
        <small>${run ? esc(fmtDateTime(run.finished_at || run.started_at))
          : "Run the command below"}</small></div>
      <div class="stat"><span>Disk free</span><b>${esc(diskText)}</b>
        <small>${s.disk && s.disk.ok ? "Above threshold"
          : "Below threshold or unavailable"}</small></div>
      <div class="stat"><span>Latest backup</span><b>${backupText}</b>
        <small>${s.backup && s.backup.ok ? "Within freshness window"
          : "Stale or missing"}</small></div>
    </div>
    ${run && run.summary ? `<p class="muted small">${esc(run.summary)}</p>` : ""}
    ${incidents.length ? `<div class="table-wrap"><table class="data">
      <thead><tr><th>When</th><th>Level</th><th>Check</th><th>Message</th>
        <th>Action</th></tr></thead>
      <tbody>${incidents.map(i => `<tr>
        <td class="muted small">${esc(fmtDateTime(i.created_at))}</td>
        <td>${esc(i.level)}</td><td>${esc(i.check_name)}</td>
        <td>${esc(i.message)}</td>
        <td class="muted small">${esc(i.action || "—")}</td></tr>`).join("")}
      </tbody></table></div>`
      : `<p class="empty">No incidents logged.</p>`}
    <p class="muted small">Run <code>${esc(s.command)}</code> from the project
    directory, or schedule it every 5 minutes. This page is read-only and never
    triggers a restart.</p>`;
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
      <div><h2>Journal finder</h2>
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
           : (r.query ? [r.query] : [])).map(q => `“${q}”`).join(", "))}.
    Run retrieved ${esc(fmtDate(r.retrieved_at))}; stored locally, one run per paper.</p>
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
    ].filter(Boolean).join('<span class="muted">, </span>');
    parts.push(`<div class="card j-card">
      <div class="j-head"><b>${i + 1}. ${esc(c.title || "Untitled source")}</b>
        ${c.is_in_doaj ? `<span class="badge s-ok">Open access</span>` : ""}${srcBadges}</div>
      <div class="j-score">${score}</div>
      ${(c.matched_terms || []).length ? `<div class="meta-chips">
        ${c.matched_terms.map(t => `<span class="tag-chip">${esc(t)}</span>`).join("")}</div>` : ""}
      <div class="meta-grid">${facts}</div>
      ${links ? `<p style="margin:8px 0 0" class="small">${links}</p>` : ""}
      <p class="muted small" style="margin:6px 0 0">Source: ${esc(c.source)}.
      Retrieved ${esc(fmtDate(c.retrieved_at))}. Metrics are real indexed values,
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

/* Tables collapse into labelled rows on narrow screens. The label is copied
   from the table head once, so every table keeps its context without a
   second source of truth in the markup. */
function labelTables(root) {
  if (!root) return;
  root.querySelectorAll("table.data").forEach(table => {
    const heads = [...table.querySelectorAll("thead th")]
      .map(th => th.textContent.trim());
    if (!heads.length) return;
    table.dataset.labeled = "1";
    table.querySelectorAll("tbody tr").forEach(tr => {
      [...tr.children].forEach((cell, index) => {
        if (heads[index]) cell.dataset.label = heads[index];
      });
    });
  });
}

const viewObserver = new MutationObserver(() => labelTables($("#view")));
viewObserver.observe($("#view"), { childList: true, subtree: true });

const titles = {
  home: "Research home", dashboard: "Research home", portfolio: "Portfolio",
  papers: "Papers & submissions", submissions: "Papers & submissions",
  documents: "Documents", literature: "Literature & integrity",
  journals: "Journal finder", similarity: "Literature & integrity",
  settings: "Settings", admin: "Administration",
};

const routes = {
  home: renderHome,
  dashboard: renderHome,
  portfolio: renderPortfolio,
  papers: renderPapers,
  submissions: () => renderPapers("submissions"),
  documents: renderDocuments,
  journals: renderJournals,
  literature: renderIntegrity,
  similarity: () => renderIntegrity("compare"),
  settings: renderSettings,
  admin: renderAdmin,
};

function setActiveNav(page) {
  const key = page === "submissions" ? "papers"
    : page === "similarity" ? "literature"
    : page === "dashboard" ? "home" : page;
  $$("#topnav a").forEach(a => {
    const on = a.dataset.nav === key;
    a.classList.toggle("active", on);
    if (on) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  const settingsLink = $("#settingsBtn");
  if (settingsLink) {
    const on = key === "settings";
    settingsLink.classList.toggle("active", on);
    if (on) settingsLink.setAttribute("aria-current", "page");
    else settingsLink.removeAttribute("aria-current");
  }
  const menuSettings = $("#profileMenuSettings");
  if (menuSettings) {
    const on = key === "settings";
    menuSettings.classList.toggle("active", on);
    if (on) menuSettings.setAttribute("aria-current", "page");
    else menuSettings.removeAttribute("aria-current");
  }
}

async function render({ transition = true } = {}) {
  if (!AUTH.authenticated) return;   // hashchange while signed out: auth screen decides
  closeProfileMenu();
  closeMobileNav();
  closeSearch();
  const hash = location.hash.replace(/^#\/?/, "");
  const [page, arg] = hash.split("/");
  const current = routes[page] ? page : "home";
  setActiveNav(current);
  $("#pageTitle").textContent = titles[current] || "Researca";
  const view = $("#view");
  view.dataset.page = current;
  view.setAttribute("aria-busy", "true");
  const updatePage = async () => {
    const s = await api("/api/summary");
    $("#demoBanner").classList.toggle("hidden", !s.has_demo);
    await routes[current](arg);
  };
  try {
    if (transition && document.startViewTransition
        && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      const transition = document.startViewTransition(updatePage);
      await transition.updateCallbackDone;
      // A viewport resize aborts the animation, not the page update.
      await transition.finished.catch(() => {});
    } else {
      await updatePage();
    }
  } catch (e) {
    view.innerHTML = errBox(e.message);
  } finally {
    view.setAttribute("aria-busy", "false");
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

// Restore rail collapse preference
const rail = $(".side-rail");
if (rail && localStorage.getItem("rh_rail_collapsed") === "1") {
  rail.classList.add("collapsed");
}

(async function boot() {
  try {
    AUTH = await api("/api/auth/state");
  } catch {
    AUTH = { setup_required: true, authenticated: false, user: null };
  }
  if (!AUTH.authenticated) { showAuth(); return; }
  await enterApp();
})();
