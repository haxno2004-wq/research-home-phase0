/* Researca — owner administration portal.
   Vanilla JS, no build step. Every value rendered here comes from a real
   owner API response; missing data is shown as unavailable, never invented. */
"use strict";

const OWNER_BASE = "/api/admin/owner";
const SECTIONS = ["overview", "users", "payments", "credentials", "platform",
  "analytics", "storage", "security", "notifications", "settings"];
const SECTION_TITLES = {
  overview: "Admin overview",
  users: "User management",
  payments: "Subscriptions & payments",
  credentials: "API & credentials",
  platform: "Research platform",
  analytics: "Analytics",
  storage: "Database & storage",
  security: "Security & audit",
  notifications: "Notifications",
  settings: "General settings",
};
const HOST_IDS = {
  overview: "oaOverview", users: "oaUsers", payments: "oaPayments",
  credentials: "oaCredentials", platform: "oaPlatform",
  analytics: "oaAnalytics", storage: "oaStorage", security: "oaSecurity",
  notifications: "oaNotifications", settings: "oaSettings",
};

const S = {
  section: "overview",
  me: null,
  data: {},
  filters: { users: "", userRole: "all", orders: "", orderStatus: "all", audit: "" },
  analyticsDays: 30,
  loadToken: 0,
};

const $ = (id) => document.getElementById(id);
const ESCAPES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };

function esc(value) {
  return String(value === null || value === undefined ? "" : value)
    .replace(/[&<>"']/g, (ch) => ESCAPES[ch]);
}

function num(value) {
  const n = Number(value);
  if (!Number.isFinite(n)) return "Unavailable";
  return new Intl.NumberFormat().format(n);
}

function bytes(value) {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) return "Unavailable";
  let n = Number(value);
  const units = ["B", "KB", "MB", "GB", "TB"];
  let i = 0;
  while (n >= 1024 && i < units.length - 1) { n /= 1024; i += 1; }
  const digits = i === 0 ? 0 : (n >= 10 ? 0 : 1);
  return `${n.toFixed(digits)} ${units[i]}`;
}

function money(amount, currency) {
  const minor = Number(amount) || 0;
  const code = String(currency || "INR").toUpperCase();
  try {
    return new Intl.NumberFormat(undefined, {
      style: "currency", currency: code, maximumFractionDigits: 2,
    }).format(minor / 100);
  } catch (err) {
    return `${(minor / 100).toFixed(2)} ${code}`;
  }
}

function moneyShort(amount) {
  const value = (Number(amount) || 0) / 100;
  if (value >= 100000) return `${(value / 100000).toFixed(1)}L`;
  if (value >= 1000) return `${(value / 1000).toFixed(1)}k`;
  return String(Math.round(value));
}

function dateTime(value) {
  if (!value) return "—";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return String(value);
  return d.toLocaleString(undefined, {
    year: "numeric", month: "short", day: "2-digit",
    hour: "2-digit", minute: "2-digit",
  });
}

function shortDate(value) {
  if (!value) return "—";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return String(value);
  return d.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "2-digit" });
}

function titleCase(value) {
  return String(value || "").replace(/[._-]+/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

function toneFor(status) {
  const s = String(status || "").toLowerCase();
  if (["active", "paid", "captured", "succeeded", "pass", "ok", "enabled",
    "healthy", "processed", "granted", "vault"].includes(s)) return "ok";
  if (["failed", "fail", "error", "disabled", "rejected", "cancelled", "canceled",
    "revoked", "expired", "blocked", "unavailable"].includes(s)) return "bad";
  if (["created", "pending", "sandbox", "warn", "stale", "waiting",
    "environment", "partial"].includes(s)) return "warn";
  if (["admin", "info", "open"].includes(s)) return "info";
  return "plain";
}

function badge(text, tone) {
  return `<span class="oa-badge ${tone || toneFor(text)}">${esc(text)}</span>`;
}

function statusBadge(status) {
  const label = status === null || status === undefined || status === "" ? "unknown" : status;
  return badge(titleCase(label), toneFor(label));
}

function kpi(label, value, meta) {
  return `<div class="oa-card oa-kpi">
    <span class="oa-kpi-label">${esc(label)}</span>
    <span class="oa-kpi-value">${value}</span>
    ${meta ? `<span class="oa-kpi-meta">${meta}</span>` : ""}
  </div>`;
}

function emptyState(title, detail) {
  return `<div class="oa-empty"><div><b>${esc(title)}</b>${esc(detail || "")}</div></div>`;
}

function note(text, warning) {
  return `<p class="oa-note${warning ? " oa-warning" : ""}">${text}</p>`;
}

function unavailableNote(items) {
  if (!items || !items.length) return "";
  return note(`<b>Some sources were unavailable:</b> ${esc(items.join(", "))}. Those values are not estimated.`, true);
}

function errorState(err) {
  const detail = err && err.message ? err.message : "The section could not be loaded.";
  return `<div class="oa-empty"><div><b>Section unavailable</b>${esc(detail)}
    <div class="oa-form-actions" style="justify-content:center">
      <button class="btn btn-mini" data-action="retry" data-section="${esc(S.section)}">Try again</button>
    </div></div></div>`;
}

/* --------------------------------------------------------------- transport */

function csrfToken() {
  const match = document.cookie.match(/(?:^|;\s*)rh_csrf=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : "";
}

async function request(path, opts = {}) {
  const method = (opts.method || "GET").toUpperCase();
  const headers = { Accept: "application/json" };
  if (opts.body !== undefined && opts.body !== null) headers["Content-Type"] = "application/json";
  if (method !== "GET") headers["X-CSRF-Token"] = csrfToken();
  const response = await fetch((opts.base || OWNER_BASE) + path, {
    method,
    headers,
    credentials: "same-origin",
    body: opts.body !== undefined && opts.body !== null ? JSON.stringify(opts.body) : undefined,
  });
  let payload = null;
  try { payload = await response.json(); } catch (err) { payload = null; }
  if (!response.ok) {
    let detail = payload && payload.detail ? payload.detail : `Request failed (HTTP ${response.status})`;
    if (Array.isArray(detail)) detail = detail.map((item) => item.msg || String(item)).join("; ");
    if (typeof detail !== "string") detail = "Request failed";
    const error = new Error(detail);
    error.status = response.status;
    throw error;
  }
  return payload;
}

const api = (path, opts = {}) => request(path, opts);
const apiRoot = (path, opts = {}) => request(path, { ...opts, base: "/api" });

/* ------------------------------------------------------------------ toast */

let toastTimer = null;
function toast(message, kind) {
  const el = $("oaToast");
  el.textContent = message;
  el.dataset.kind = kind || "";
  el.hidden = false;
  if (toastTimer) clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.hidden = true; }, 4600);
}

/* ----------------------------------------------------------------- dialogs */

let confirmPending = null;
let confirmReturnFocus = null;
let detailsReturnFocus = null;

function askConfirm(opts) {
  return new Promise((resolve) => {
    if (confirmPending) { resolve({ ok: false, reason: "" }); return; }
    const details = $("oaDialog");
    if (details.open) details.close();
    const dialog = $("oaConfirm");
    confirmReturnFocus = document.activeElement;
    $("oaConfirmTitle").textContent = opts.title || "Confirm action";
    $("oaConfirmBody").innerHTML = opts.body || "";
    const inputWrap = $("oaConfirmInputWrap");
    const input = $("oaConfirmInput");
    if (opts.input) {
      inputWrap.classList.remove("oa-hidden");
      $("oaConfirmInputLabel").textContent = opts.input.label || "Reason";
      input.value = "";
      input.placeholder = opts.input.placeholder || "";
    } else {
      inputWrap.classList.add("oa-hidden");
      input.value = "";
    }
    const ok = $("oaConfirmOk");
    ok.textContent = opts.confirmLabel || "Confirm";
    ok.className = `btn ${opts.danger ? "btn-danger" : "btn-primary"}`;
    confirmPending = { resolve };
    dialog.showModal();
    (opts.input ? input : ok).focus();
  });
}

function finishConfirm(ok) {
  const pending = confirmPending;
  if (!pending) return;
  confirmPending = null;
  const hidden = $("oaConfirmInputWrap").classList.contains("oa-hidden");
  pending.resolve({ ok, reason: hidden ? "" : $("oaConfirmInput").value.trim() });
}

function openDetails(opts) {
  const dialog = $("oaDialog");
  if (!dialog.open) detailsReturnFocus = document.activeElement;
  else dialog.close();
  $("oaDialogKicker").textContent = opts.kicker || "Details";
  $("oaDialogTitle").textContent = opts.title || "Details";
  $("oaDialogBody").innerHTML = opts.body || "";
  dialog.showModal();
  $("oaDialogCancel").focus();
}

/* ------------------------------------------------------------------- theme */

function applyTheme(theme, persist) {
  const next = theme === "dark" ? "dark" : "light";
  document.documentElement.dataset.theme = next;
  const dark = next === "dark";
  $("oaThemeIcon").textContent = dark ? "☀" : "☾";
  const label = dark ? "Switch to light theme" : "Switch to dark theme";
  $("oaTheme").setAttribute("aria-label", label);
  $("oaTheme").title = label;
  if (persist) {
    try { localStorage.setItem("rh_owner_theme", next); } catch (err) { /* private mode */ }
  }
}

function initialTheme() {
  let saved = null;
  try { saved = localStorage.getItem("rh_owner_theme"); } catch (err) { saved = null; }
  if (saved === "light" || saved === "dark") return saved;
  return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

/* --------------------------------------------------------------------- nav */

function setSync(kind, at) {
  const el = $("oaSync");
  const text = $("oaSyncText");
  el.dataset.state = kind;
  if (kind === "live") {
    const stamp = at || new Date();
    text.textContent = `Live · ${stamp.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}`;
  } else if (kind === "error") {
    text.textContent = "Offline";
  } else {
    text.textContent = "Syncing";
  }
}

function closeNav() {
  const nav = $("oaNav");
  const toggle = $("oaNavToggle");
  nav.classList.remove("open");
  toggle.setAttribute("aria-expanded", "false");
}

function showSection(name, opts = {}) {
  if (!SECTIONS.includes(name)) name = "overview";
  S.section = name;
  document.querySelectorAll(".oa-section").forEach((section) => {
    section.hidden = section.dataset.section !== name;
  });
  document.querySelectorAll('.oa-nav a[data-section]').forEach((link) => {
    const active = link.dataset.section === name;
    link.classList.toggle("active", active);
    if (active) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });
  document.title = `${SECTION_TITLES[name]} · Owner Administration · Researca`;
  closeNav();
  if (opts.focus) {
    const heading = document.querySelector(`#section-${name} h1`);
    if (heading) heading.focus({ preventScroll: true });
  }
  loadSection(name);
}

async function loadSection(name) {
  const token = ++S.loadToken;
  const loader = LOADERS[name];
  if (!loader) return;
  setSync("syncing");
  try {
    await loader();
    if (token === S.loadToken) setSync("live", new Date());
  } catch (err) {
    if (token !== S.loadToken) return;
    setSync("error");
    const host = $(HOST_IDS[name]);
    if (host) host.innerHTML = errorState(err);
    if (err.status === 401) {
      toast("Your session expired. Sign in again.", "err");
      setTimeout(() => window.location.assign("/"), 1400);
    } else {
      toast(err.message || "Could not load this section", "err");
    }
  }
}

/* --------------------------------------------------------------- utilities */

function statRows(rows) {
  return `<div class="oa-table-wrap"><table class="oa-table"><tbody>${rows.map(
    ([label, value]) => `<tr><td class="strong">${esc(label)}</td><td>${value}</td></tr>`).join("")}</tbody></table></div>`;
}

function barChart(rows, key, opts = {}) {
  const values = (rows || []).map((row) => Number(row[key]) || 0);
  const max = Math.max(...values, 0);
  if (!rows || !rows.length || max <= 0) {
    return emptyState(opts.emptyTitle || "No recorded data", opts.empty || "Nothing was recorded in this period.");
  }
  const W = 720, H = 196, L = 54, R = 16, T = 14, B = 30;
  const innerW = W - L - R, innerH = H - T - B;
  const step = innerW / rows.length;
  const gap = Math.min(6, Math.max(0.7, step * 0.16));
  const fmt = opts.fmt || ((v) => num(v));
  const bars = rows.map((row, index) => {
    const value = Number(row[key]) || 0;
    const height = value > 0 ? Math.max(2, (value / max) * innerH) : 0;
    const x = L + index * step + gap / 2;
    const y = T + innerH - height;
    const width = Math.max(0.8, step - gap);
    const label = opts.label ? opts.label(row) : row.date;
    return `<rect class="${opts.cls || "bar"}" x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${width.toFixed(1)}" height="${height.toFixed(1)}"><title>${esc(label)}: ${esc(fmt(value))}</title></rect>`;
  }).join("");
  const grid = [0, 0.5, 1].map((fraction) => {
    const y = T + innerH - innerH * fraction;
    const value = max * fraction;
    return `<line class="grid" x1="${L}" y1="${y.toFixed(1)}" x2="${W - R}" y2="${y.toFixed(1)}"></line>
      <text class="axis" x="${L - 8}" y="${(y + 3).toFixed(1)}" text-anchor="end">${esc(fmt(value))}</text>`;
  }).join("");
  const markers = rows.length === 1 ? [0] : rows.length === 2 ? [0, 1] : [0, Math.floor((rows.length - 1) / 2), rows.length - 1];
  const labels = markers.map((index) => {
    const x = L + index * step + step / 2;
    const anchor = index === 0 ? "start" : index === rows.length - 1 ? "end" : "middle";
    return `<text class="axis" x="${x.toFixed(1)}" y="${H - 8}" text-anchor="${anchor}">${esc(String(rows[index].date || "").slice(5))}</text>`;
  }).join("");
  const aria = opts.aria || "Daily bar chart";
  return `<figure class="oa-chart" role="img" aria-label="${esc(aria)}">
    <svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" aria-hidden="true">${grid}${bars}${labels}</svg>
  </figure>`;
}

function chartCard(title, subtitle, rows, key, opts = {}) {
  return `<div class="oa-card">
    <h2>${esc(title)}</h2>
    <p class="oa-card-sub">${esc(subtitle)}</p>
    ${barChart(rows, key, opts)}
  </div>`;
}

function alertList(alerts, options = {}) {
  if (!alerts || !alerts.length) {
    return emptyState("No active alerts", "Nothing derived from the recorded health, security or payment data needs attention.");
  }
  return `<div class="oa-alert-list">${alerts.map((alert) => `
    <div class="oa-alert ${esc(alert.severity || "info")}">
      <div class="oa-alert-body">
        <b>${esc(alert.title)}</b>
        <span>${esc(alert.detail)}</span>
      </div>
      <div class="oa-actions">
        ${options.showRead && alert.read ? badge("Read", "plain") : ""}
        <button class="btn btn-mini" type="button" data-action="goto" data-section="${esc(alert.section || "overview")}">Open</button>
        ${options.showRead && !alert.read ? `<button class="btn btn-mini" type="button" data-action="alert-read" data-alert="${esc(alert.id)}">Mark read</button>` : ""}
      </div>
    </div>`).join("")}</div>`;
}

/* ----------------------------------------------------------------- loaders */

const LOADERS = {
  overview: async () => {
    S.data.overview = await api("/overview");
    renderOverview(S.data.overview);
  },
  users: async () => {
    const [users, invites] = await Promise.all([api("/users"), api("/invites")]);
    S.data.users = { users: users.users || [], invites: invites.invites || [], ttl_days: invites.ttl_days || 7 };
    renderUsers();
  },
  payments: async () => {
    S.data.payments = await api("/payments");
    renderPayments();
  },
  credentials: async () => {
    S.data.credentials = await api("/credentials");
    renderCredentials();
  },
  platform: async () => {
    S.data.platform = await api("/platform");
    renderPlatform();
  },
  analytics: async () => {
    S.data.analytics = await api(`/analytics?days=${encodeURIComponent(S.analyticsDays)}`);
    renderAnalytics();
  },
  storage: async () => {
    S.data.storage = await api("/storage");
    renderStorage();
  },
  security: async () => {
    S.data.security = await api("/security");
    renderSecurity();
  },
  notifications: async () => {
    S.data.notifications = await api("/notifications");
    renderNotifications();
  },
  settings: async () => {
    S.data.settings = await api("/settings");
    renderSettings();
  },
};

/* ---------------------------------------------------------------- overview */

function renderOverview(o) {
  const users = o.users || {};
  const research = o.research || {};
  const billing = o.billing || {};
  const storage = o.storage || {};
  const health = o.health || {};
  const audit = o.audit || {};
  const invites = o.invites || {};
  const dbCheck = health.database || {};
  const backup = storage.backup || health.backup || {};
  const disk = storage.disk || {};
  const revenue = billing.revenue || [];
  $("oaUpdated").textContent = `Updated ${dateTime(o.generated_at)}`;
  $("oaNavUsers").textContent = users.total ? num(users.total) : "";

  const kpis = `<div class="oa-grid">
    ${kpi("Accounts", num(users.total), `${num(users.admins)} administrator(s) · ${num(users.disabled)} disabled`)}
    ${kpi("Active sessions", num(users.active_sessions), `${num(users.new_7d)} new account(s) in 7 days`)}
    ${kpi("Research records", num(research.papers), `${num(research.documents)} document(s) · ${bytes(research.document_bytes)}`)}
    ${kpi("Captured orders", num(billing.captured_orders), `${esc(billing.mode || "unknown")} · ${esc(billing.provider || "provider unknown")}`)}
    ${kpi("Database", bytes(storage.db_bytes), `<span class="${dbCheck.ok ? "" : "oa-muted"}">quick check: ${esc(dbCheck.ok ? "ok" : (dbCheck.detail || "unknown"))}</span>`)}
    ${kpi("Alerts", num(o.alert_count), `${num(invites.pending)} pending invite(s)`)}
  </div>`;

  const revenueBody = revenue.length
    ? revenue.map((item) => `<div class="oa-kpi" style="margin-bottom:8px"><span class="oa-kpi-value">${esc(money(item.amount, item.currency))}</span><span class="oa-kpi-meta">${num(item.orders)} captured order(s) · ${esc(item.currency)}</span></div>`).join("")
    : emptyState("No captured payments", "No order has a captured or paid status in the local ledger.");

  $("oaOverview").innerHTML = `
    ${unavailableNote(o.unavailable)}
    ${kpis}
    <div class="oa-two">
      <div class="oa-card">
        <h2>Attention</h2>
        <p class="oa-card-sub">Derived from recorded conditions. Nothing here is generated for display.</p>
        ${alertList((o.alerts || []).slice(0, 5))}
      </div>
      <div class="oa-card">
        <h2>System health</h2>
        <p class="oa-card-sub">Live checks against SQLite, the filesystem and the backup directory.</p>
        ${statRows([
          ["Database quick check", `${badge(dbCheck.ok ? "pass" : "check", dbCheck.ok ? "ok" : "warn")} <span class="oa-small oa-muted">${esc(dbCheck.detail || "unavailable")}</span>`],
          ["Latest backup", backup.exists ? `${badge(backup.ok ? "current" : "stale", backup.ok ? "ok" : "warn")} <span class="oa-small oa-muted">${esc(backup.latest_name || "")} · ${esc(String(backup.age_hours))} h old</span>` : badge("none", "warn")],
          ["Disk", disk.free_mb === null || disk.free_mb === undefined ? badge("unavailable", "bad") : `${badge(disk.ok ? "ok" : "low", disk.ok ? "ok" : "bad")} <span class="oa-small oa-muted">${num(disk.free_mb)} MB free of ${num(disk.total_mb)} MB</span>`],
          ["Research storage", `<span class="oa-small">${num(research.documents)} document(s), ${bytes(research.document_bytes)} recorded</span>`],
          ["Audit events (24 h)", `<span class="oa-small">${num(audit.last_24h)} recorded</span>`],
        ])}
      </div>
    </div>
    <div class="oa-two">
      <div class="oa-card">
        <h2>Payments</h2>
        <p class="oa-card-sub">Read from the local ledger only. Amounts are provider minor units.</p>
        ${billing.sandbox ? note("<b>Sandbox mode.</b> Orders are provider simulations, not money received.", true) : ""}
        ${revenueBody}
        <div class="oa-actions" style="margin-top:10px">
          <button class="btn btn-mini" type="button" data-action="goto" data-section="payments">Open payments</button>
        </div>
      </div>
      <div class="oa-card">
        <h2>Research records by status</h2>
        <p class="oa-card-sub">Counts only. Titles, abstracts and file contents are not read by this portal.</p>
        ${(research.papers_by_status && Object.keys(research.papers_by_status).length)
          ? statRows(Object.entries(research.papers_by_status).map(([status, count]) => [titleCase(status), `<span class="oa-strong">${num(count)}</span>`]))
          : emptyState("No records", "No manuscript rows are recorded yet.")}
      </div>
    </div>
    <div class="oa-card">
      <h2>Recent administrator activity</h2>
      <p class="oa-card-sub">Latest entries from the local audit trail.</p>
      ${(audit.recent && audit.recent.length)
        ? `<div class="oa-table-wrap"><table class="oa-table">
            <thead><tr><th>When</th><th>Actor</th><th>Action</th><th>Target</th><th>Detail</th></tr></thead>
            <tbody>${audit.recent.map((row) => `<tr>
              <td class="nowrap">${esc(dateTime(row.created_at))}</td>
              <td>${esc(row.actor_username || "—")}</td>
              <td class="oa-mono">${esc(row.action)}</td>
              <td>${esc(row.target || "—")}</td>
              <td class="oa-break">${esc(row.detail || "—")}</td>
            </tr>`).join("")}</tbody></table></div>`
        : emptyState("No audit entries", "Administrator actions will appear here.")}
    </div>`;
}

/* ------------------------------------------------------------------- users */

function userFiltered() {
  const data = S.data.users || { users: [] };
  const query = S.filters.users.trim().toLowerCase();
  const role = S.filters.userRole;
  return (data.users || []).filter((user) => {
    if (role === "admins" && !user.is_admin) return false;
    if (role === "researchers" && user.is_admin) return false;
    if (role === "disabled" && !user.disabled) return false;
    if (!query) return true;
    return [user.username, user.display_name, user.email, user.affiliation]
      .some((value) => String(value || "").toLowerCase().includes(query));
  });
}

function userRow(user) {
  const isSelf = S.me && S.me.id === user.id;
  return `<tr>
    <td><span class="strong">${esc(user.username)}</span>${isSelf ? ' <span class="oa-badge info plain">you</span>' : ""}
      <span class="sub">${esc(user.display_name || user.email || "—")}</span></td>
    <td>${user.is_admin ? badge("Administrator", "info") : badge("Researcher", "plain")}</td>
    <td>${user.disabled ? badge("disabled", "bad") : badge("active", "ok")}</td>
    <td class="num">${num(user.active_sessions)}</td>
    <td class="nowrap">${esc(shortDate(user.created_at))}</td>
    <td class="nowrap">${esc(user.last_session_at ? dateTime(user.last_session_at) : "—")}</td>
    <td><div class="oa-actions">
      <button class="btn btn-mini" type="button" data-action="user-view" data-user="${esc(user.id)}">Manage</button>
      ${user.disabled
        ? `<button class="btn btn-mini" type="button" data-action="user-enable" data-user="${esc(user.id)}" data-name="${esc(user.username)}">Enable</button>`
        : `<button class="btn btn-danger btn-mini" type="button" data-action="user-disable" data-user="${esc(user.id)}" data-name="${esc(user.username)}" ${isSelf ? "disabled" : ""}>Disable</button>`}
    </div></td>
  </tr>`;
}

function renderUserTable() {
  const host = $("oaUserTable");
  if (!host) return;
  const rows = userFiltered();
  const count = $("oaUserCount");
  if (count) count.textContent = `${num(rows.length)} account(s) shown`;
  host.innerHTML = rows.length
    ? `<div class="oa-table-wrap"><table class="oa-table">
        <thead><tr><th>Account</th><th>Role</th><th>Status</th><th class="num">Sessions</th><th>Created</th><th>Last session</th><th>Actions</th></tr></thead>
        <tbody>${rows.map(userRow).join("")}</tbody></table></div>`
    : emptyState("No matching accounts", "Adjust the search or role filter.");
}

function renderUsers() {
  const data = S.data.users || { users: [], invites: [], ttl_days: 7 };
  const users = data.users || [];
  const invites = data.invites || [];
  const admins = users.filter((user) => user.is_admin).length;
  const disabled = users.filter((user) => user.disabled).length;
  const pending = invites.filter((invite) => invite.state === "active").length;
  $("oaNavUsers").textContent = users.length ? num(users.length) : "";

  const inviteRows = invites.length
    ? `<div class="oa-table-wrap"><table class="oa-table">
        <thead><tr><th>Created</th><th>By</th><th>Note</th><th>State</th><th>Expires</th><th>Used by</th><th>Actions</th></tr></thead>
        <tbody>${invites.map((invite) => `<tr>
          <td class="nowrap">${esc(dateTime(invite.created_at))}</td>
          <td>${esc(invite.created_by_username || "—")}</td>
          <td class="oa-break">${esc(invite.note || "—")}</td>
          <td>${statusBadge(invite.state)}</td>
          <td class="nowrap">${esc(dateTime(invite.expires_at))}</td>
          <td>${esc(invite.used_by_username || "—")}</td>
          <td>${invite.state === "active"
            ? `<button class="btn btn-danger btn-mini" type="button" data-action="invite-revoke" data-invite="${esc(invite.id)}">Revoke</button>`
            : '<span class="oa-muted">—</span>'}</td>
        </tr>`).join("")}</tbody></table></div>`
    : emptyState("No invitations", "Create invite-only accounts for researchers.");

  $("oaUsers").innerHTML = `
    <div class="oa-grid">
      ${kpi("Accounts", num(users.length), `${num(admins)} administrator(s)`)}
      ${kpi("Disabled", num(disabled), "Sessions revoked on disable")}
      ${kpi("Pending invites", num(pending), `${num(invites.length)} invite(s) recorded`)}
      ${kpi("Active sessions", num((S.data.overview && S.data.overview.users && S.data.overview.users.active_sessions) || 0), "Across all accounts")}
    </div>
    <div class="oa-card">
      <h2>Find an account</h2>
      <p class="oa-card-sub">Search by username, display name, email or affiliation.</p>
      <div class="oa-form-row">
        <label class="oa-field" style="flex:2 1 280px"><span>Search</span>
          <input type="search" data-filter="users" value="${esc(S.filters.users)}" placeholder="username, name, email" autocomplete="off">
        </label>
        <label class="oa-field"><span>Show</span>
          <select data-filter-select="user-role">
            <option value="all"${S.filters.userRole === "all" ? " selected" : ""}>All accounts</option>
            <option value="admins"${S.filters.userRole === "admins" ? " selected" : ""}>Administrators</option>
            <option value="researchers"${S.filters.userRole === "researchers" ? " selected" : ""}>Researchers</option>
            <option value="disabled"${S.filters.userRole === "disabled" ? " selected" : ""}>Disabled</option>
          </select>
        </label>
        <span class="oa-small oa-muted" id="oaUserCount"></span>
      </div>
    </div>
    <div id="oaUserTable"></div>
    <div class="oa-card">
      <h2>Invite a researcher</h2>
      <p class="oa-card-sub">Registration is invite-only. The code is displayed once and stored only as a hash.</p>
      <form data-form="invite-create" class="oa-form-row">
        <label class="oa-field" style="flex:0 1 130px"><span>Expires in (days)</span>
          <input type="number" name="days" min="1" max="30" value="${esc(data.ttl_days || 7)}" required>
        </label>
        <label class="oa-field" style="flex:2 1 280px"><span>Note (optional)</span>
          <input type="text" name="note" maxlength="200" autocomplete="off" placeholder="e.g. collaborator from IIT Delhi">
        </label>
        <button class="btn btn-primary" type="submit">Create invite</button>
      </form>
    </div>
    <div class="oa-card">
      <h2>Invitations</h2>
      <p class="oa-card-sub">One-time registration codes. Revoking prevents further use.</p>
      ${inviteRows}
    </div>`;
  renderUserTable();
}

async function openUser(userId) {
  try {
    const data = await api(`/users/${encodeURIComponent(userId)}`);
    const user = data.user;
    const counts = user.counts || {};
    const isSelf = S.me && S.me.id === user.id;
    const subscription = user.subscription
      ? `${esc(titleCase(user.subscription.status))} · ${esc(user.subscription.plan_name || user.subscription.plan_id || "plan")}`
      : "None recorded";
    const body = `
      ${statRows([
        ["Role", user.is_admin ? badge("Administrator", "info") : badge("Researcher", "plain")],
        ["Status", user.disabled ? badge("Disabled", "bad") : badge("Active", "ok")],
        ["Display name", esc(user.display_name || "—")],
        ["Email", esc(user.email || "—")],
        ["Affiliation", esc(user.affiliation || "—")],
        ["ORCID", esc(user.orcid || "—")],
        ["Created", esc(dateTime(user.created_at))],
        ["Last session", esc(user.last_session_at ? dateTime(user.last_session_at) : "—")],
        ["Disabled reason", esc(user.disabled_reason || "—")],
        ["Subscription", subscription],
      ])}
      <div class="oa-grid" style="margin-top:12px">
        ${kpi("Papers", num(counts.papers), "Owned records")}
        ${kpi("Documents", num(counts.documents), "Files and versions")}
        ${kpi("Literature", num(counts.literature_items), "Saved items")}
        ${kpi("Orders", num(counts.orders), `${num(user.sessions)} active session(s)`)}
      </div>
      <div class="oa-form-actions">
        <button class="btn btn-mini" type="button" data-action="user-role" data-user="${esc(user.id)}" data-name="${esc(user.username)}" data-admin="${user.is_admin ? "0" : "1"}" ${isSelf ? "disabled" : ""}>${user.is_admin ? "Remove administrator" : "Make administrator"}</button>
        <button class="btn btn-mini" type="button" data-action="user-reset" data-user="${esc(user.id)}" data-name="${esc(user.username)}">Reset password</button>
        <button class="btn btn-mini" type="button" data-action="user-revoke" data-user="${esc(user.id)}" data-name="${esc(user.username)}">Revoke sessions</button>
        ${user.disabled
          ? `<button class="btn btn-mini" type="button" data-action="user-enable" data-user="${esc(user.id)}" data-name="${esc(user.username)}">Enable account</button>`
          : `<button class="btn btn-danger btn-mini" type="button" data-action="user-disable" data-user="${esc(user.id)}" data-name="${esc(user.username)}" ${isSelf ? "disabled" : ""}>Disable account</button>`}
      </div>
      <p class="oa-small oa-muted" style="margin:12px 0 0">Manuscript titles and document contents are never included in this view.</p>`;
    openDetails({ kicker: "Account management", title: user.username, body });
  } catch (err) {
    toast(err.message || "Could not load the account", "err");
  }
}

/* ---------------------------------------------------------------- payments */

function orderRow(order) {
  return `<tr>
    <td class="nowrap">${esc(dateTime(order.created_at))}</td>
    <td>${esc(order.username || "—")}<span class="sub">${esc(order.plan_id || "—")}</span></td>
    <td>${esc(order.provider || "—")}</td>
    <td class="oa-mono oa-break">${esc(order.provider_order_id || order.id)}</td>
    <td class="num">${esc(money(order.amount, order.currency))}</td>
    <td>${statusBadge(order.status)}</td>
    <td class="oa-break">${esc(order.receipt || "—")}</td>
  </tr>`;
}

function renderOrderTable() {
  const host = $("oaOrderTable");
  if (!host) return;
  const data = S.data.payments || { orders: [] };
  const query = S.filters.orders.trim().toLowerCase();
  const status = S.filters.orderStatus;
  const rows = (data.orders || []).filter((order) => {
    if (status !== "all" && String(order.status) !== status) return false;
    if (!query) return true;
    return [order.username, order.id, order.provider_order_id, order.receipt, order.plan_id]
      .some((value) => String(value || "").toLowerCase().includes(query));
  });
  const count = $("oaOrderCount");
  if (count) count.textContent = `${num(rows.length)} order(s) shown (latest 100 loaded)`;
  host.innerHTML = rows.length
    ? `<div class="oa-table-wrap"><table class="oa-table">
        <thead><tr><th>Created</th><th>Account</th><th>Provider</th><th>Order</th><th class="num">Amount</th><th>Status</th><th>Receipt</th></tr></thead>
        <tbody>${rows.map(orderRow).join("")}</tbody></table></div>`
    : emptyState("No matching orders", "Adjust the search or status filter.");
}

function renderPayments() {
  const p = S.data.payments || {};
  const mode = p.mode || {};
  const plans = p.plans || [];
  const statuses = p.status_counts || {};
  const subscriptions = p.subscriptions || [];
  const refunds = p.refunds || [];
  const events = p.events || [];
  const revenue = p.revenue || [];
  const activePlans = plans.filter((plan) => plan.active).length;

  const statusOptions = ["all", ...Object.keys(statuses)].map((status) =>
    `<option value="${esc(status)}"${S.filters.orderStatus === status ? " selected" : ""}>${esc(status === "all" ? "All statuses" : titleCase(status))}</option>`).join("");
  if (S.filters.orderStatus !== "all" && !Object.prototype.hasOwnProperty.call(statuses, S.filters.orderStatus)) {
    S.filters.orderStatus = "all";
  }

  const revenueBody = revenue.length
    ? revenue.map((item) => `<div class="oa-kpi" style="margin-bottom:8px"><span class="oa-kpi-value">${esc(money(item.amount, item.currency))}</span><span class="oa-kpi-meta">${num(item.orders)} captured order(s) · ${esc(item.currency || "INR")}</span></div>`).join("")
    : emptyState("No captured payments", "No order has a captured or paid status in the local ledger.");

  $("oaPayments").innerHTML = `
    <div class="oa-card">
      <div class="oa-cred-head">
        <div>
          <h2>Payment mode: ${esc(mode.mode || "unknown")}</h2>
          <p class="oa-card-sub">Provider: ${esc(mode.provider || "—")} · read from RH_PAYMENT_MODE / RH_PAYMENT_PROVIDER.</p>
        </div>
        ${mode.sandbox ? badge("sandbox", "warn") : badge("live", "ok")}
      </div>
      ${mode.sandbox
        ? note("<b>Sandbox.</b> Orders are provider simulations. Amounts below are not money received and must never be presented as revenue.", true)
        : note("Live mode. Amounts are read from the local ledger; reconcile with the provider dashboard before relying on them.")}
    </div>
    <div class="oa-grid">
      ${kpi("Plans", num(plans.length), `${num(activePlans)} active`)}
      ${kpi("Orders", num((p.orders || []).length), "Latest 100 loaded")}
      ${kpi("Active subscriptions", num(subscriptions.filter((item) => item.status === "active").length), `${num(subscriptions.length)} total recorded`)}
      ${kpi("Refund records", num(refunds.length), "Local records only")}
    </div>
    <div class="oa-card">
      <h2>Captured amounts</h2>
      <p class="oa-card-sub">Only statuses captured/paid count. Minor units converted for display.</p>
      ${revenueBody}
    </div>
    <div class="oa-card">
      <h2>Billing plans</h2>
      <p class="oa-card-sub">Deactivating a plan stops it being offered; existing orders are unchanged.</p>
      ${plans.length ? `<div class="oa-table-wrap"><table class="oa-table">
        <thead><tr><th>Plan</th><th class="num">Amount</th><th>Interval</th><th>Features</th><th>Status</th><th>Actions</th></tr></thead>
        <tbody>${plans.map((plan) => `<tr>
          <td><span class="strong">${esc(plan.name)}</span><span class="sub">${esc(plan.id)}</span></td>
          <td class="num">${esc(money(plan.amount, plan.currency))}</td>
          <td>${esc(plan.interval)} × ${num(plan.interval_count)}</td>
          <td>${num((plan.features || []).length)} listed</td>
          <td>${plan.active ? badge("active", "ok") : badge("inactive", "plain")}</td>
          <td><button class="btn btn-mini" type="button" data-action="plan-toggle" data-plan="${esc(plan.id)}" data-active="${plan.active ? "1" : "0"}">${plan.active ? "Deactivate" : "Activate"}</button></td>
        </tr>`).join("")}</tbody></table></div>`
        : emptyState("No plans", "No billing plan has been created.")}
    </div>
    <div class="oa-card">
      <h2>Orders</h2>
      <p class="oa-card-sub">Provider order identifiers and local status. Status chips: ${Object.entries(statuses).map(([status, count]) => `${badge(status, toneFor(status))} ${num(count)}`).join(" ") || "none"}.</p>
      <div class="oa-form-row" style="margin-bottom:12px">
        <label class="oa-field" style="flex:2 1 260px"><span>Search orders</span>
          <input type="search" data-filter="orders" value="${esc(S.filters.orders)}" placeholder="username, order id, receipt" autocomplete="off">
        </label>
        <label class="oa-field"><span>Status</span><select data-filter-select="order-status">${statusOptions}</select></label>
        <span class="oa-small oa-muted" id="oaOrderCount"></span>
      </div>
      <div id="oaOrderTable"></div>
    </div>
    <div class="oa-two">
      <div class="oa-card">
        <h2>Subscriptions</h2>
        <p class="oa-card-sub">Local subscription records and period ends.</p>
        ${subscriptions.length ? `<div class="oa-table-wrap"><table class="oa-table">
          <thead><tr><th>Account</th><th>Plan</th><th>Status</th><th>Period end</th></tr></thead>
          <tbody>${subscriptions.map((item) => `<tr>
            <td>${esc(item.username || "—")}</td><td>${esc(item.plan_name || item.plan_id || "—")}</td>
            <td>${statusBadge(item.status)}</td><td class="nowrap">${esc(item.current_period_end ? dateTime(item.current_period_end) : "—")}</td>
          </tr>`).join("")}</tbody></table></div>`
          : emptyState("No subscriptions", "No subscription has been recorded.")}
      </div>
      <div class="oa-card">
        <h2>Refunds</h2>
        <p class="oa-card-sub">Refund records kept locally; status is the recorded local status.</p>
        ${refunds.length ? `<div class="oa-table-wrap"><table class="oa-table">
          <thead><tr><th>Account</th><th class="num">Amount</th><th>Status</th><th>Created</th></tr></thead>
          <tbody>${refunds.map((item) => `<tr>
            <td>${esc(item.username || "—")}<span class="sub">${esc(item.reason || "")}</span></td>
            <td class="num">${esc(money(item.amount, item.currency))}</td>
            <td>${statusBadge(item.status)}</td><td class="nowrap">${esc(dateTime(item.created_at))}</td>
          </tr>`).join("")}</tbody></table></div>`
          : emptyState("No refunds", "No refund record exists.")}
      </div>
    </div>
    <div class="oa-card">
      <h2>Webhook events</h2>
      <p class="oa-card-sub">Recorded provider events, most recent first. Processed means the ledger update completed.</p>
      ${events.length ? `<div class="oa-table-wrap"><table class="oa-table">
        <thead><tr><th>Received</th><th>Provider</th><th>Event</th><th>Processed</th></tr></thead>
        <tbody>${events.map((event) => `<tr>
          <td class="nowrap">${esc(dateTime(event.created_at))}</td>
          <td>${esc(event.provider)}</td><td class="oa-mono">${esc(event.event_type)}</td>
          <td>${event.processed ? badge("processed", "ok") : badge("pending", "warn")}</td>
        </tr>`).join("")}</tbody></table></div>`
        : emptyState("No webhook events", "No provider event has been received.")}
    </div>`;
  renderOrderTable();
}

/* ------------------------------------------------------------- credentials */

function credentialCard(item) {
  const configured = item.configured;
  const source = item.source || "missing";
  return `<div class="oa-cred" data-cred="${esc(item.name)}">
    <div class="oa-cred-head">
      <div><h3>${esc(item.label)}</h3><p>${esc(item.name)}</p></div>
      ${configured ? badge(source, source === "vault" ? "ok" : "warn") : badge("not configured", "plain")}
    </div>
    <div class="oa-mask"><span>${configured ? "••••••••••••" : "no value stored"}</span><span>${configured ? "masked" : ""}</span></div>
    <div class="oa-cred-meta">
      ${item.updated_at ? `Updated <b>${esc(dateTime(item.updated_at))}</b>${item.updated_by ? ` by ${esc(item.updated_by)}` : ""}.<br>` : ""}
      ${item.env_fallback && source === "environment" ? "Environment fallback is active. Saving a value here overrides it." : ""}
      ${item.env_fallback && source === "vault" ? "An environment value also exists; the encrypted value takes precedence." : ""}
      ${item.last_tested_at ? `<br>Last test <b>${esc(titleCase(item.last_test_status))}</b> at ${esc(dateTime(item.last_tested_at))} — ${esc(item.last_test_detail || "")}` : ""}
    </div>
    <div class="oa-cred-actions">
      <button class="btn btn-mini" type="button" data-action="cred-toggle" data-name="${esc(item.name)}">${configured ? "Replace" : "Add value"}</button>
      ${source === "vault" ? `<button class="btn btn-danger btn-mini" type="button" data-action="cred-clear" data-name="${esc(item.name)}" data-label="${esc(item.label)}">Clear</button>` : ""}
    </div>
    <form class="oa-secret-input oa-hidden" data-form="credential-save" data-name="${esc(item.name)}">
      <label class="oa-field" style="flex:1"><span>New value for ${esc(item.label)}</span>
        <input type="password" name="value" autocomplete="new-password" maxlength="512" required>
      </label>
      <div class="oa-form-actions" style="margin-top:0">
        <button class="btn btn-primary btn-mini" type="submit">Save</button>
        <button class="btn btn-mini" type="button" data-action="cred-cancel">Cancel</button>
      </div>
    </form>
  </div>`;
}

function renderCredentials() {
  const data = S.data.credentials || { credentials: [], key: {} };
  const credentials = data.credentials || [];
  const key = data.key || {};
  const groups = [];
  credentials.forEach((item) => {
    let group = groups.find((entry) => entry.name === item.group);
    if (!group) { group = { name: item.group, items: [], provider: item.provider }; groups.push(group); }
    group.items.push(item);
  });
  const configured = credentials.filter((item) => item.configured).length;

  $("oaCredentials").innerHTML = `
    <div class="oa-card">
      <div class="oa-cred-head">
        <div>
          <h2>Encryption key</h2>
          <p class="oa-card-sub">Keys encrypt stored provider values; they are never part of an API response.</p>
        </div>
        ${key.ready ? badge(key.source, key.source === "environment" ? "ok" : "warn") : badge("locked", "bad")}
      </div>
      ${key.ready
        ? note(esc(key.detail || "Vault ready.") + (key.source === "key-file"
          ? " Back up this key file separately: if it is lost, stored credentials cannot be decrypted."
          : ""), key.source === "key-file")
        : note(`<b>Vault locked.</b> ${esc(key.detail || "No usable key is configured.")} Set RH_SECRET_KEY or restore the local key file.`, true)}
    </div>
    <div class="oa-grid">
      ${kpi("Stored values", num(configured), `${num(credentials.length)} allowlisted credentials`)}
      ${kpi("Key source", esc(key.source || "unavailable"), "Environment or local key file")}
      ${kpi("Storage", "encrypted", "scrypt-derived key · encrypt-then-MAC")}
    </div>
    ${groups.map((group) => `<div class="oa-card">
      <div class="oa-cred-head">
        <div><h2>${esc(group.name)}</h2><p class="oa-card-sub">Server-side connection test. Values are never returned to this page.</p></div>
        <button class="btn btn-mini" type="button" data-action="cred-test" data-provider="${esc(group.provider)}">Test connection</button>
      </div>
      <div class="oa-cred-grid">${group.items.map(credentialCard).join("")}</div>
    </div>`).join("")}
    <div class="oa-card">
      <h2>How credential updates work</h2>
      <div class="oa-cred-meta">
        Values are submitted once over the local connection, encrypted with a scrypt-derived key, and stored as ciphertext, nonce and tag only.
        The vault value takes precedence over the matching environment variable. Every update, clear and test is written to the administrator audit trail.
        There is no endpoint that returns a stored value.
      </div>
    </div>`;
}

/* ---------------------------------------------------------------- platform */

function renderPlatform() {
  const data = S.data.platform || {};
  const modules = data.modules || [];
  const integrations = data.integrations || [];
  const statuses = data.papers_by_status || [];
  const totalPapers = statuses.reduce((sum, item) => sum + Number(item.count || 0), 0);
  $("oaPlatform").innerHTML = `
    <div class="oa-grid">
      ${kpi("Modules tracked", num(modules.length), `${num(modules.filter((item) => item.available).length)} tables available`)}
      ${kpi("Manuscripts", num(totalPapers), "Status counts only")}
      ${kpi("Documents", num((data.modules || []).find((item) => item.table === "documents")?.rows), bytes(data.documents_bytes))}
      ${kpi("New accounts (7 d)", num(data.users_7d), "Recorded sign-ups")}
    </div>
    <div class="oa-two">
      <div class="oa-card">
        <h2>Module inventory</h2>
        <p class="oa-card-sub">Row counts, not contents. A missing table is shown as unavailable.</p>
        <div class="oa-table-wrap"><table class="oa-table">
          <thead><tr><th>Module</th><th>Description</th><th class="num">Rows</th><th>State</th></tr></thead>
          <tbody>${modules.map((item) => `<tr>
            <td class="strong">${esc(item.label)}</td><td>${esc(item.description)}</td>
            <td class="num">${item.available ? num(item.rows) : "—"}</td>
            <td>${item.available ? badge("available", "ok") : badge("unavailable", "bad")}</td>
          </tr>`).join("")}</tbody></table></div>
      </div>
      <div class="oa-card">
        <h2>Integrations</h2>
        <p class="oa-card-sub">Configuration state only; no credential value is exposed.</p>
        ${integrations.length ? `<div class="oa-table-wrap"><table class="oa-table">
          <thead><tr><th>Integration</th><th>State</th><th>Source</th></tr></thead>
          <tbody>${integrations.map((item) => `<tr>
            <td class="strong">${esc(item.label)}<span class="sub">${esc(item.name)}</span></td>
            <td>${item.configured ? badge("configured", "ok") : badge("missing", "warn")}</td>
            <td>${esc(item.source || "—")}</td>
          </tr>`).join("")}</tbody></table></div>`
          : emptyState("No integrations", "No allowlisted integration is configured.")}
      </div>
    </div>
    <div class="oa-card">
      <h2>Manuscripts by status</h2>
      <p class="oa-card-sub">Aggregate lifecycle status only.</p>
      ${statuses.length ? `<div class="oa-table-wrap"><table class="oa-table">
        <thead><tr><th>Status</th><th class="num">Records</th></tr></thead>
        <tbody>${statuses.map((item) => `<tr><td>${esc(titleCase(item.status))}</td><td class="num">${num(item.count)}</td></tr>`).join("")}</tbody></table></div>`
        : emptyState("No manuscripts", "No manuscript row is recorded.")}
    </div>
    ${note(esc(data.privacy_note || "Counts and status metadata only."))}`;
}

/* --------------------------------------------------------------- analytics */

function renderAnalytics() {
  const data = S.data.analytics || {};
  const series = data.series || [];
  const totals = data.totals || {};
  const ranges = [7, 30, 90].map((days) => `<button class="btn btn-mini${S.analyticsDays === days ? " btn-primary" : ""}" type="button" data-action="analytics-range" data-days="${days}" aria-pressed="${S.analyticsDays === days}">${days} days</button>`).join("");
  const revenueFmt = (value) => moneyShort(value);
  $("oaAnalytics").innerHTML = `
    ${unavailableNote(data.unavailable)}
    <div class="oa-card">
      <div class="oa-cred-head">
        <div><h2>Period</h2><p class="oa-card-sub">${esc(data.start || "")} to ${esc(data.end || "")} · local calendar dates</p></div>
        <div class="oa-actions">${ranges}</div>
      </div>
      ${note(esc(data.note || "Each bar counts rows recorded on that date."))}
    </div>
    <div class="oa-grid">
      ${kpi("Sign-ups", num(totals.signups), "Accounts created")}
      ${kpi("Manuscripts", num(totals.papers), "Records created")}
      ${kpi("Documents", num(totals.documents), "Files recorded")}
      ${kpi("Orders", num(totals.orders), "Provider orders created")}
      ${kpi("Captured amount", esc(money(totals.revenue, data.revenue_currency || "INR")), `Captured ${esc(data.revenue_currency || "INR")} only`)}
      ${kpi("Audit events", num(totals.audit), "Administrator actions")}
    </div>
    <div class="oa-two">
      ${chartCard("Sign-ups per day", "Accounts created, from users.created_at.", series, "signups")}
      ${chartCard("Manuscripts per day", "Rows created, from papers.created_at.", series, "papers")}
      ${chartCard("Documents per day", "Rows created, from documents.created_at.", series, "documents")}
      ${chartCard("Orders per day", "Provider orders created, from payment_orders.created_at.", series, "orders")}
      ${chartCard("Captured amount per day", "Only captured/paid orders. Amounts are provider minor units converted for display.", series, "revenue", { cls: "bar-money", fmt: revenueFmt })}
      ${chartCard("Audit events per day", "Administrator actions from admin_audit.created_at.", series, "audit")}
    </div>
    ${note(esc(data.revenue_note || "Revenue counts only orders whose recorded status is captured/paid."))}`;
}

/* ----------------------------------------------------------------- storage */

function renderStorage() {
  const data = S.data.storage || {};
  const db = data.database || {};
  const docs = data.documents || {};
  const quick = data.quick_check || {};
  const backups = data.backups || { items: [] };
  const disk = data.disk || {};
  const tables = data.tables || [];
  const backupItems = backups.items || [];
  const usedBytes = (Number(db.page_count) || 0) * (Number(db.page_size) || 0);
  $("oaStorage").innerHTML = `
    <div class="oa-grid">
      ${kpi("Database file", bytes(db.bytes), esc(db.name || "unavailable"))}
      ${kpi("Documents", bytes(docs.disk_bytes), `${num(docs.files_on_disk)} file(s) on disk`)}
      ${kpi("Free disk", disk.free_mb === null || disk.free_mb === undefined ? "Unavailable" : `${num(disk.free_mb)} MB`, `${num(disk.total_mb)} MB total`)}
      ${kpi("Backups", num(backupItems.length), backups.exists ? `${esc(String(backups.age_hours))} h since latest` : "none recorded")}
    </div>
    <div class="oa-card">
      <div class="oa-cred-head">
        <div><h2>Database</h2><p class="oa-card-sub">${esc(db.name || "database")} · ${esc(db.journal_mode || "journal mode unknown")}</p></div>
        ${quick.ok ? badge("quick check pass", "ok") : badge("check needed", "warn")}
      </div>
      ${statRows([
        ["File size", esc(bytes(db.bytes))],
        ["Pages × page size", `${num(db.page_count)} × ${num(db.page_size)} = ${esc(bytes(usedBytes))}`],
        ["Freelist pages", num(db.freelist_count)],
        ["Quick check", esc(quick.detail || "unavailable")],
        ["Latest backup", backups.exists ? `${esc(backups.latest_name || "")} · ${esc(String(backups.age_hours))} h old` : "none"],
        ["Backup status", backups.ok ? badge("current", "ok") : badge("stale or missing", "warn")],
        ["Disk", esc(disk.detail || "unavailable")],
      ])}
      <div class="oa-form-actions">
        <button class="btn btn-primary btn-mini" type="button" data-action="backup-create">Create verified backup</button>
        <button class="btn btn-mini" type="button" data-action="integrity-run">Run integrity check</button>
      </div>
    </div>
    <div class="oa-two">
      <div class="oa-card">
        <h2>Document storage</h2>
        <p class="oa-card-sub">Only counts and byte sizes. File names are never exposed.</p>
        ${statRows([
          ["Document records", num(docs.records)],
          ["Recorded bytes", esc(bytes(docs.record_bytes))],
          ["Files on disk", num(docs.files_on_disk)],
          ["Disk bytes", esc(bytes(docs.disk_bytes))],
        ])}
        ${note(esc(data.note || "File names inside data/documents are never exposed."))}
      </div>
      <div class="oa-card">
        <h2>Backups</h2>
        <p class="oa-card-sub">Verified copies created by the local sentinel.</p>
        ${backupItems.length ? `<div class="oa-table-wrap"><table class="oa-table">
          <thead><tr><th>File</th><th class="num">Size</th><th class="num">Age</th><th>Modified</th></tr></thead>
          <tbody>${backupItems.map((item) => `<tr>
            <td class="oa-mono oa-break">${esc(item.name)}</td>
            <td class="num">${esc(bytes(item.bytes))}</td>
            <td class="num">${esc(String(item.age_hours))} h</td>
            <td class="nowrap">${esc(dateTime(item.modified_at))}</td>
          </tr>`).join("")}</tbody></table></div>`
          : emptyState("No backups", "Create a backup to establish a restore point.")}
      </div>
    </div>
    <div class="oa-card">
      <h2>Table row counts</h2>
      <p class="oa-card-sub">Counts from SQLite. A missing table is shown as unavailable, not zero.</p>
      <div class="oa-table-wrap"><table class="oa-table">
        <thead><tr><th>Table</th><th>Label</th><th class="num">Rows</th></tr></thead>
        <tbody>${tables.map((item) => `<tr><td class="oa-mono">${esc(item.table)}</td><td>${esc(item.label)}</td><td class="num">${item.rows === null ? "Unavailable" : num(item.rows)}</td></tr>`).join("")}</tbody></table></div>
    </div>`;
}

/* ---------------------------------------------------------------- security */

function renderAuditTable() {
  const host = $("oaAuditTable");
  if (!host) return;
  const data = S.data.security || {};
  const query = S.filters.audit.trim().toLowerCase();
  const rows = (data.audit || []).filter((row) => {
    if (!query) return true;
    return [row.actor_username, row.action, row.target, row.detail, row.ip]
      .some((value) => String(value || "").toLowerCase().includes(query));
  });
  const count = $("oaAuditCount");
  if (count) count.textContent = `${num(rows.length)} entr${rows.length === 1 ? "y" : "ies"} shown`;
  host.innerHTML = rows.length ? `<div class="oa-table-wrap"><table class="oa-table">
    <thead><tr><th>When</th><th>Actor</th><th>Action</th><th>Target</th><th>Detail</th><th>IP</th></tr></thead>
    <tbody>${rows.map((row) => `<tr>
      <td class="nowrap">${esc(dateTime(row.created_at))}</td>
      <td>${esc(row.actor_username || "—")}</td>
      <td class="oa-mono">${esc(row.action)}</td>
      <td class="oa-break">${esc(row.target || "—")}</td>
      <td class="oa-break">${esc(row.detail || "—")}</td>
      <td class="oa-mono">${esc(row.ip || "—")}</td>
    </tr>`).join("")}</tbody></table></div>`
    : emptyState("No matching audit entries", "Adjust the search.");
}

function renderSecurity() {
  const data = S.data.security || {};
  const posture = data.posture || {};
  const sessions = data.sessions || [];
  const failed = data.failed_logins || {};
  const byDay = failed.by_day || [];
  const recent = failed.recent || [];
  $("oaSecurity").innerHTML = `
    <div class="oa-grid">
      ${kpi("Active sessions", num(posture.active_sessions), `${num(posture.admin_accounts)} administrator account(s)`)}
      ${kpi("Failed sign-ins (24 h)", num(posture.failed_logins_24h), "Throttle: " + esc(posture.login_throttle || "—"))}
      ${kpi("Audit events (24 h)", num(posture.audit_events_24h), "Recorded administrator actions")}
      ${kpi("Stored credentials", num(posture.stored_credentials), `Vault: ${esc(posture.vault_key_source || "unknown")}`)}
    </div>
    <div class="oa-two">
      <div class="oa-card">
        <h2>Security posture</h2>
        <p class="oa-card-sub">Effective configuration, read from the running application.</p>
        ${statRows([
          ["CSRF protection", posture.csrf_protected ? badge("enabled", "ok") : badge("disabled", "bad")],
          ["Session cookie", `${posture.session_cookie_httponly ? "HttpOnly" : "not HttpOnly"} · SameSite=${esc(posture.session_cookie_samesite || "—")}`],
          ["Secure cookie over HTTPS", posture.secure_cookie_when_https ? badge("yes", "ok") : badge("no", "bad")],
          ["Password hashing", esc(posture.password_hashing || "—")],
          ["Session lifetime", `${num(posture.session_ttl_days)} day(s)`],
          ["Enabled administrators", num(posture.enabled_admins)],
          ["Disabled accounts", num(posture.disabled_accounts)],
          ["Vault ready", posture.vault_ready ? badge("ready", "ok") : badge("locked", "bad")],
          ["Maintenance mode", posture.maintenance_mode ? badge("on", "warn") : badge("off", "ok")],
        ])}
      </div>
      <div class="oa-card">
        <h2>Failed sign-ins</h2>
        <p class="oa-card-sub">Aggregated attempts. Identifiers are masked.</p>
        <div class="oa-grid" style="grid-template-columns:repeat(2,minmax(0,1fr))">
          ${kpi("Last 24 h", num(failed.last_24h), "Failed attempts")}
          ${kpi("Last 7 days", num(failed.last_7d), "Failed attempts")}
        </div>
        <div style="margin-top:12px">${barChart(byDay, "count", { fmt: (value) => num(value), cls: "bar-alt", emptyTitle: "No failed attempts", empty: "No failed sign-in was recorded in the last seven days.", aria: "Failed sign-ins per day" })}</div>
        <div class="oa-form-actions"><button class="btn btn-mini" type="button" data-action="attempts-purge">Purge attempts older than 7 days</button></div>
      </div>
    </div>
    <div class="oa-card">
      <h2>Active sessions</h2>
      <p class="oa-card-sub">Only token digests are stored. Revoking a session takes effect immediately.</p>
      ${sessions.length ? `<div class="oa-table-wrap"><table class="oa-table">
        <thead><tr><th>Account</th><th>Role</th><th>Created</th><th>Expires</th><th>State</th><th>Actions</th></tr></thead>
        <tbody>${sessions.map((session) => `<tr>
          <td class="strong">${esc(session.username || "—")}</td>
          <td>${session.is_admin ? badge("administrator", "info") : badge("researcher", "plain")}</td>
          <td class="nowrap">${esc(dateTime(session.created_at))}</td>
          <td class="nowrap">${esc(dateTime(session.expires_at))}</td>
          <td>${session.current ? badge("this session", "ok") : badge("active", "plain")}</td>
          <td><button class="btn btn-mini" type="button" data-action="session-revoke" data-user="${esc(session.user_id)}" data-name="${esc(session.username || "")}" data-current="${session.current ? "1" : "0"}">${session.current ? "Revoke others" : "Revoke sessions"}</button></td>
        </tr>`).join("")}</tbody></table></div>`
        : emptyState("No active sessions", "No unexpired session is recorded.")}
    </div>
    <div class="oa-card">
      <h2>Recent failed attempts</h2>
      <p class="oa-card-sub">Masked identifiers and client addresses.</p>
      ${recent.length ? `<div class="oa-table-wrap"><table class="oa-table">
        <thead><tr><th>When</th><th>Kind</th><th>Identifier</th></tr></thead>
        <tbody>${recent.map((row) => `<tr><td class="nowrap">${esc(dateTime(row.at))}</td><td>${esc(row.kind)}</td><td class="oa-mono">${esc(row.masked)}</td></tr>`).join("")}</tbody></table></div>`
        : emptyState("No failed attempts", "No failed sign-in is recorded.")}
    </div>
    <div class="oa-card">
      <h2>Audit trail</h2>
      <p class="oa-card-sub">Latest 100 administrator actions. Entries are append-only from this interface.</p>
      <div class="oa-form-row" style="margin-bottom:12px">
        <label class="oa-field" style="flex:2 1 280px"><span>Search audit entries</span>
          <input type="search" data-filter="audit" value="${esc(S.filters.audit)}" placeholder="actor, action, target, detail" autocomplete="off">
        </label>
        <span class="oa-small oa-muted" id="oaAuditCount"></span>
      </div>
      <div id="oaAuditTable"></div>
    </div>`;
  renderAuditTable();
}

/* ----------------------------------------------------------- notifications */

function renderNotifications() {
  const data = S.data.notifications || {};
  const alerts = data.alerts || [];
  $("oaNavAlerts").textContent = data.unread ? num(data.unread) : "";
  $("oaNotifications").innerHTML = `
    <div class="oa-card">
      <div class="oa-cred-head">
        <div>
          <h2>${data.unread ? `${num(data.unread)} unread alert(s)` : "No unread alerts"}</h2>
          <p class="oa-card-sub">Derived from recorded backup, disk, sign-in and webhook conditions.</p>
        </div>
        <button class="btn btn-mini" type="button" data-action="alerts-read-all" ${alerts.some((alert) => !alert.read) ? "" : "disabled"}>Mark all read</button>
      </div>
      ${note(esc(data.note || "No synthetic notifications are created."))}
    </div>
    ${alertList(alerts, { showRead: true })}
    <div class="oa-card">
      <h2>What triggers an alert</h2>
      <div class="oa-cred-meta">
        Missing or stale database backup · low disk space · five or more failed sign-ins in an hour ·
        payment events unprocessed for more than an hour · expired unused invitations · maintenance mode enabled.
        Alerts disappear when the underlying condition clears; read state is stored per owner account.
      </div>
    </div>`;
}

/* ---------------------------------------------------------------- settings */

function renderSettings() {
  const data = S.data.settings || { settings: {}, user: S.me || {} };
  const settings = data.settings || {};
  const values = settings.values || {};
  const definitions = settings.definitions || {};
  const updated = settings.updated || {};
  const user = data.user || S.me || {};
  const ttl = definitions.session_ttl_days || {};
  const announcement = definitions.announcement || {};
  const maintenance = values.maintenance_mode === "1";

  $("oaSettings").innerHTML = `
    <div class="oa-two">
      <div class="oa-card">
        <h2>Owner profile</h2>
        <p class="oa-card-sub">Shown on the researcher interface and audit entries.</p>
        <form data-form="profile-save" class="oa-form-grid">
          <label class="oa-field"><span>Username</span><input type="text" value="${esc(user.username || "")}" disabled></label>
          <label class="oa-field"><span>Email</span><input type="email" name="email" value="${esc(user.email || "")}" autocomplete="email"></label>
          <label class="oa-field"><span>Display name</span><input type="text" name="display_name" value="${esc(user.display_name || "")}" maxlength="120"></label>
          <label class="oa-field"><span>Affiliation</span><input type="text" name="affiliation" value="${esc(user.affiliation || "")}" maxlength="200"></label>
          <div class="oa-form-actions oa-field full"><button class="btn btn-primary" type="submit">Save profile</button></div>
        </form>
      </div>
      <div class="oa-card">
        <h2>Change password</h2>
        <p class="oa-card-sub">Other sessions for your account are signed out after a change.</p>
        <form data-form="password-change" class="oa-form-grid">
          <label class="oa-field full"><span>Current password</span><input type="password" name="current_password" autocomplete="current-password" required></label>
          <label class="oa-field full"><span>New password</span><input type="password" name="new_password" autocomplete="new-password" minlength="8" required></label>
          <div class="oa-form-actions oa-field full"><button class="btn btn-primary" type="submit">Change password</button></div>
        </form>
      </div>
    </div>
    <div class="oa-card">
      <div class="oa-cred-head">
        <div><h2>Platform settings</h2><p class="oa-card-sub">Each setting has a real effect on the running platform.</p></div>
        ${maintenance ? badge("maintenance on", "warn") : badge("live", "ok")}
      </div>
      <form data-form="settings-save" class="oa-form-grid">
        <label class="oa-field">
          <span>${esc(ttl.label || "Session lifetime")} (${esc(ttl.unit || "days")})</span>
          <input type="number" name="session_ttl_days" min="${num(ttl.min || 1)}" max="${num(ttl.max || 30)}" value="${esc(values.session_ttl_days || "7")}" required>
          <small>${esc(ttl.effect || "")}</small>
        </label>
        <label class="oa-field">
          <span>${esc(announcement.label || "Researcher announcement")}</span>
          <textarea name="announcement" maxlength="${num(announcement.max || 280)}" placeholder="Optional message shown to researchers">${esc(values.announcement || "")}</textarea>
          <small>${esc(announcement.effect || "")}</small>
        </label>
        <label class="oa-check full">
          <input type="checkbox" name="maintenance_mode" ${maintenance ? "checked" : ""}>
          <span><b>Maintenance mode</b><small>${esc(definitions.maintenance_mode?.effect || "Non-admin API calls return 503 while the owner portal and sign-in stay available.")}</small></span>
        </label>
        <div class="oa-form-actions oa-field full">
          <button class="btn btn-primary" type="submit">Save settings</button>
        </div>
      </form>
      ${maintenance ? note("<b>Maintenance mode is active.</b> Researcher API calls return 503 until it is turned off.", true) : ""}
      ${Object.keys(updated).length ? `<p class="oa-small oa-muted" style="margin-bottom:0">Last updated: ${Object.entries(updated).map(([key, meta]) => `${esc(key)} at ${esc(dateTime(meta.updated_at))}${meta.updated_by ? ` by ${esc(meta.updated_by)}` : ""}`).join(" · ")}</p>` : ""}
    </div>
    <div class="oa-card">
      <h2>Environment boundary</h2>
      <div class="oa-cred-meta">
        The owner portal is loopback-only until deployment. Payment provider values saved here override matching environment variables;
        session lifetime applies to new sign-ins; the announcement is published through <span class="oa-mono">/api/auth/state</span>.
        Production deployment, live payments, a domain and TLS stay owner decisions.
      </div>
    </div>`;
}

/* --------------------------------------------------------------- behaviour */

async function act(button, action) {
  if (button) {
    if (button.disabled) return;
    button.disabled = true;
    button.setAttribute("aria-busy", "true");
  }
  try {
    await action();
  } catch (err) {
    if (err && err.status === 401) {
      toast("Your session expired. Sign in again.", "err");
      setTimeout(() => window.location.assign("/"), 1400);
    } else {
      toast((err && err.message) || "The action failed", "err");
    }
  } finally {
    if (button) {
      button.disabled = false;
      button.removeAttribute("aria-busy");
    }
  }
}

async function onAction(button) {
  const action = button.dataset.action;
  const userId = button.dataset.user || "";
  const userName = button.dataset.name || "this account";
  switch (action) {
    case "retry": {
      const section = button.dataset.section || S.section;
      await loadSection(section);
      return;
    }
    case "goto": {
      const target = button.dataset.section;
      if (SECTIONS.includes(target)) {
        if (window.location.hash === `#${target}`) showSection(target, { focus: true });
        else window.location.hash = target;
      }
      return;
    }
    case "copy": {
      try {
        await navigator.clipboard.writeText(button.dataset.copy || "");
        toast("Copied to the clipboard", "ok");
      } catch (err) {
        toast("Copy failed — select the value manually", "err");
      }
      return;
    }
    case "user-view": {
      await act(button, () => openUser(userId));
      return;
    }
    case "user-disable": {
      const result = await askConfirm({
        title: `Disable ${userName}?`,
        body: `<p>This immediately revokes every active session for <b>${esc(userName)}</b> and blocks sign-in until re-enabled.</p>`,
        confirmLabel: "Disable account",
        danger: true,
        input: { label: "Reason (optional)", placeholder: "e.g. duplicate account" },
      });
      if (!result.ok) return;
      await act(button, async () => {
        await api(`/users/${encodeURIComponent(userId)}/status`, { method: "PATCH", body: { disabled: true, reason: result.reason } });
        toast(`${userName} disabled`, "ok");
        await loadSection("users");
      });
      return;
    }
    case "user-enable": {
      const result = await askConfirm({
        title: `Enable ${userName}?`,
        body: `<p>The account will be able to sign in again. No password is changed.</p>`,
        confirmLabel: "Enable account",
      });
      if (!result.ok) return;
      await act(button, async () => {
        await api(`/users/${encodeURIComponent(userId)}/status`, { method: "PATCH", body: { disabled: false, reason: "" } });
        toast(`${userName} enabled`, "ok");
        await loadSection("users");
      });
      return;
    }
    case "user-role": {
      const makeAdmin = button.dataset.admin === "1";
      const result = await askConfirm({
        title: makeAdmin ? `Grant administrator access to ${userName}?` : `Remove administrator access from ${userName}?`,
        body: makeAdmin
          ? "<p>Administrators can open the owner portal and the Command Center. Grant this only to a trusted owner.</p>"
          : "<p>The account keeps its research data but loses access to administration. The final enabled administrator cannot be demoted.</p>",
        confirmLabel: makeAdmin ? "Grant access" : "Remove access",
        danger: !makeAdmin,
      });
      if (!result.ok) return;
      await act(button, async () => {
        $("oaDialog").close();
        await api(`/users/${encodeURIComponent(userId)}/role`, { method: "PATCH", body: { is_admin: makeAdmin } });
        toast(makeAdmin ? `${userName} is now an administrator` : `${userName} is now a researcher`, "ok");
        await loadSection("users");
      });
      return;
    }
    case "user-reset": {
      const result = await askConfirm({
        title: `Reset the password for ${userName}?`,
        body: "<p>A new one-time temporary password is generated, shown once, and every existing session is revoked.</p>",
        confirmLabel: "Reset password",
        danger: true,
      });
      if (!result.ok) return;
      await act(button, async () => {
        $("oaDialog").close();
        const payload = await api(`/users/${encodeURIComponent(userId)}/reset-password`, { method: "POST" });
        const password = payload.temporary_password || "";
        openDetails({
          kicker: "One-time credential",
          title: "Temporary password",
          body: `<p>Give this to <b>${esc(userName)}</b> through a secure channel. It is shown once and cannot be retrieved again.</p>
            <div class="oa-mask" style="letter-spacing:0"><code>${esc(password)}</code>
              <button class="btn btn-mini" type="button" data-action="copy" data-copy="${esc(password)}">Copy</button>
            </div>
            <p class="oa-small oa-muted">All existing sessions for this account were revoked. The account is not emailed anything.</p>`,
        });
        await loadSection("users");
      });
      return;
    }
    case "user-revoke": {
      const result = await askConfirm({
        title: `Revoke sessions for ${userName}?`,
        body: "<p>Every active session for this account is invalidated immediately. A current owner session is preserved.</p>",
        confirmLabel: "Revoke sessions",
        danger: true,
      });
      if (!result.ok) return;
      await act(button, async () => {
        $("oaDialog").close();
        const payload = await api(`/users/${encodeURIComponent(userId)}/revoke-sessions`, { method: "POST" });
        toast(`${num(payload.revoked)} session(s) revoked`, "ok");
        await loadSection("users");
      });
      return;
    }
    case "invite-revoke": {
      const result = await askConfirm({
        title: "Revoke this invitation?",
        body: "<p>The registration code immediately stops working. This cannot be undone.</p>",
        confirmLabel: "Revoke invite",
        danger: true,
      });
      if (!result.ok) return;
      await act(button, async () => {
        await api(`/invites/${encodeURIComponent(button.dataset.invite || "")}`, { method: "DELETE" });
        toast("Invitation revoked", "ok");
        await loadSection("users");
      });
      return;
    }
    case "plan-toggle": {
      const active = button.dataset.active === "1";
      const result = await askConfirm({
        title: active ? "Deactivate this plan?" : "Activate this plan?",
        body: active
          ? "<p>The plan stops being offered. Existing orders and subscriptions are unchanged.</p>"
          : "<p>The plan becomes available to researchers again.</p>",
        confirmLabel: active ? "Deactivate" : "Activate",
        danger: active,
      });
      if (!result.ok) return;
      await act(button, async () => {
        await api(`/plans/${encodeURIComponent(button.dataset.plan || "")}`, { method: "PATCH", body: { active: !active } });
        toast(active ? "Plan deactivated" : "Plan activated", "ok");
        await loadSection("payments");
      });
      return;
    }
    case "cred-toggle": {
      const card = button.closest("[data-cred]");
      if (!card) return;
      const form = card.querySelector('form[data-form="credential-save"]');
      if (!form) return;
      form.classList.remove("oa-hidden");
      const input = form.querySelector('input[name="value"]');
      if (input) input.focus();
      button.disabled = true;
      return;
    }
    case "cred-cancel": {
      const form = button.closest('form[data-form="credential-save"]');
      if (!form) return;
      form.reset();
      form.classList.add("oa-hidden");
      const card = form.closest("[data-cred]");
      const toggle = card ? card.querySelector('[data-action="cred-toggle"]') : null;
      if (toggle) toggle.disabled = false;
      return;
    }
    case "cred-clear": {
      const label = button.dataset.label || "this credential";
      const result = await askConfirm({
        title: `Clear ${label}?`,
        body: "<p>The encrypted vault entry is deleted. If the matching environment variable is set, that fallback becomes effective.</p>",
        confirmLabel: "Clear credential",
        danger: true,
      });
      if (!result.ok) return;
      await act(button, async () => {
        await api(`/credentials/${encodeURIComponent(button.dataset.name || "")}`, { method: "DELETE" });
        toast("Credential cleared", "ok");
        await loadSection("credentials");
      });
      return;
    }
    case "cred-test": {
      await act(button, async () => {
        const provider = button.dataset.provider || "";
        const result = await api(`/credentials/${encodeURIComponent(provider)}/test`, { method: "POST" });
        toast(`${titleCase(provider)}: ${result.status} — ${result.detail}`, result.status === "pass" ? "ok" : "err");
        await loadSection("credentials");
      });
      return;
    }
    case "backup-create": {
      const result = await askConfirm({
        title: "Create a verified backup?",
        body: "<p>The database is copied to the local backup directory and verified before it is kept.</p>",
        confirmLabel: "Create backup",
      });
      if (!result.ok) return;
      await act(button, async () => {
        const payload = await api("/storage/backup", { method: "POST" });
        toast(`Backup created: ${payload.name} (${bytes(payload.bytes)})`, "ok");
        await loadSection("storage");
      });
      return;
    }
    case "integrity-run": {
      await act(button, async () => {
        const payload = await api("/storage/integrity", { method: "POST" });
        openDetails({
          kicker: "Database integrity",
          title: payload.quick_check && payload.quick_check.ok ? "Integrity check passed" : "Integrity check needs attention",
          body: statRows([
            ["Quick check", `${badge(payload.quick_check?.ok ? "pass" : "fail", payload.quick_check?.ok ? "ok" : "bad")} <span class="oa-small">${esc(payload.quick_check?.detail || "")}</span>`],
            ["Foreign keys", `${badge(payload.foreign_keys?.ok ? "pass" : "fail", payload.foreign_keys?.ok ? "ok" : "bad")} <span class="oa-small">${esc(payload.foreign_keys?.detail || "")}</span>`],
            ["Run at", esc(dateTime(payload.at))],
          ]),
        });
        await loadSection("storage");
      });
      return;
    }
    case "attempts-purge": {
      const result = await askConfirm({
        title: "Purge old login attempts?",
        body: "<p>Records older than seven days are deleted. Recent failed attempts and audit entries are kept.</p>",
        confirmLabel: "Purge records",
        danger: true,
      });
      if (!result.ok) return;
      await act(button, async () => {
        const payload = await api("/security/login-attempts/purge", { method: "POST" });
        toast(`${num(payload.removed)} old attempt(s) removed`, "ok");
        await loadSection("security");
      });
      return;
    }
    case "session-revoke": {
      const current = button.dataset.current === "1";
      const result = await askConfirm({
        title: current ? "Revoke your other sessions?" : `Revoke sessions for ${userName || "this account"}?`,
        body: "<p>Invalidated sessions must sign in again. This session is preserved if it belongs to you.</p>",
        confirmLabel: "Revoke sessions",
        danger: true,
      });
      if (!result.ok) return;
      await act(button, async () => {
        const payload = await api(`/security/sessions/${encodeURIComponent(userId)}/revoke`, { method: "POST" });
        toast(`${num(payload.revoked)} session(s) revoked`, "ok");
        await loadSection("security");
      });
      return;
    }
    case "alert-read": {
      await act(button, async () => {
        await api("/notifications/read", { method: "POST", body: { ids: [button.dataset.alert || ""] } });
        await loadSection("notifications");
      });
      return;
    }
    case "alerts-read-all": {
      await act(button, async () => {
        await api("/notifications/read", { method: "POST", body: {} });
        toast("All alerts marked read", "ok");
        await loadSection("notifications");
      });
      return;
    }
    case "analytics-range": {
      const days = Number(button.dataset.days) || 30;
      if (days === S.analyticsDays) return;
      S.analyticsDays = days;
      await loadSection("analytics");
      return;
    }
    default:
      return;
  }
}

async function onFormSubmit(form) {
  const kind = form.dataset.form;
  const submit = form.querySelector('button[type="submit"]');
  if (submit) { submit.disabled = true; submit.setAttribute("aria-busy", "true"); }
  try {
    if (kind === "invite-create") {
      const days = Number(form.elements.days.value);
      const note = (form.elements.note.value || "").trim();
      const payload = await api("/invites", { method: "POST", body: { days, note } });
      const invite = payload.invite || {};
      form.reset();
      openDetails({
        kicker: "One-time invitation",
        title: "Invitation code",
        body: `<p>Give this code to the researcher. It is stored only as a hash and is shown once.</p>
          <div class="oa-mask" style="letter-spacing:0"><code>${esc(invite.code || "")}</code>
            <button class="btn btn-mini" type="button" data-action="copy" data-copy="${esc(invite.code || "")}">Copy</button>
          </div>
          <p class="oa-small oa-muted">Expires ${esc(dateTime(invite.expires_at))}.</p>`,
      });
      toast("Invitation created", "ok");
      await loadSection("users");
      return;
    }
    if (kind === "credential-save") {
      const name = form.dataset.name || "";
      const value = form.elements.value.value;
      await api(`/credentials/${encodeURIComponent(name)}`, { method: "PUT", body: { value } });
      form.reset();
      toast("Credential stored encrypted", "ok");
      await loadSection("credentials");
      return;
    }
    if (kind === "profile-save") {
      const body = {
        display_name: form.elements.display_name.value.trim(),
        email: form.elements.email.value.trim(),
        affiliation: form.elements.affiliation.value.trim(),
      };
      S.me = await apiRoot("/auth/me", { method: "PATCH", body });
      $("oaUser").innerHTML = `<b>${esc(S.me.username)}</b> · owner`;
      toast("Profile updated", "ok");
      await loadSection("settings");
      return;
    }
    if (kind === "password-change") {
      const current = form.elements.current_password.value;
      const next = form.elements.new_password.value;
      try {
        await apiRoot("/auth/change-password", {
          method: "POST", body: { current_password: current, new_password: next },
        });
      } catch (err) {
        if (err.status === 401) {
          toast("Current password is incorrect", "err");
          return;
        }
        throw err;
      }
      form.reset();
      toast("Password changed. Other sessions were signed out.", "ok");
      return;
    }
    if (kind === "settings-save") {
      const settings = S.data.settings || {};
      const currentMaintenance = (settings.settings?.values?.maintenance_mode === "1");
      const enabled = form.elements.maintenance_mode.checked;
      if (enabled && !currentMaintenance) {
        const result = await askConfirm({
          title: "Enable maintenance mode?",
          body: "<p>Researcher API calls return 503 immediately. The owner portal and sign-in stay available so this can be turned off.</p>",
          confirmLabel: "Enable maintenance",
          danger: true,
        });
        if (!result.ok) return;
      }
      const body = {
        session_ttl_days: Number(form.elements.session_ttl_days.value),
        announcement: form.elements.announcement.value.trim(),
        maintenance_mode: enabled,
      };
      await api("/settings", { method: "PATCH", body });
      toast("Settings saved", "ok");
      await loadSection("settings");
      return;
    }
  } catch (err) {
    if (err && err.status === 401) {
      toast("Your session expired. Sign in again.", "err");
      setTimeout(() => window.location.assign("/"), 1400);
    } else {
      toast((err && err.message) || "The action failed", "err");
    }
  } finally {
    if (submit) { submit.disabled = false; submit.removeAttribute("aria-busy"); }
  }
}

function bindEvents() {
  $("oaTheme").addEventListener("click", () => {
    applyTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark", true);
  });
  $("oaRefresh").addEventListener("click", () => loadSection(S.section));
  $("oaNavToggle").addEventListener("click", () => {
    const nav = $("oaNav");
    const open = !nav.classList.contains("open");
    nav.classList.toggle("open", open);
    $("oaNavToggle").setAttribute("aria-expanded", String(open));
    if (open) {
      const first = nav.querySelector("a[data-section]");
      if (first) first.focus();
    }
  });
  $("oaNav").addEventListener("click", (event) => {
    const link = event.target.closest("a[data-section]");
    if (!link) return;
    event.preventDefault();
    const target = link.dataset.section;
    if (!SECTIONS.includes(target)) return;
    if (window.location.hash === `#${target}`) showSection(target, { focus: true });
    else window.location.hash = target;
  });
  document.addEventListener("click", (event) => {
    const button = event.target.closest("[data-action]");
    if (!button) return;
    if (button.tagName === "BUTTON" && button.type === "submit") return;
    onAction(button);
  });
  document.addEventListener("submit", (event) => {
    const form = event.target.closest("form[data-form]");
    if (!form) return;
    event.preventDefault();
    onFormSubmit(form);
  });
  document.addEventListener("input", (event) => {
    const input = event.target.closest("[data-filter]");
    if (!input) return;
    const filter = input.dataset.filter;
    S.filters[filter] = input.value;
    if (filter === "users") renderUserTable();
    else if (filter === "orders") renderOrderTable();
    else if (filter === "audit") renderAuditTable();
  });
  document.addEventListener("change", (event) => {
    const select = event.target.closest("[data-filter-select]");
    if (!select) return;
    const filter = select.dataset.filterSelect;
    if (filter === "user-role") { S.filters.userRole = select.value; renderUserTable(); }
    else if (filter === "order-status") { S.filters.orderStatus = select.value; renderOrderTable(); }
  });
  $("oaConfirmOk").addEventListener("click", (event) => {
    event.preventDefault();
    finishConfirm(true);
    $("oaConfirm").close();
  });
  $("oaConfirmCancel").addEventListener("click", (event) => {
    event.preventDefault();
    finishConfirm(false);
    $("oaConfirm").close();
  });
  $("oaConfirmForm").addEventListener("submit", (event) => {
    event.preventDefault();
    const action = event.submitter ? event.submitter.value : "confirm";
    finishConfirm(action === "confirm");
    $("oaConfirm").close();
  });
  $("oaConfirm").addEventListener("close", () => {
    finishConfirm(false);
    if (confirmReturnFocus && confirmReturnFocus.isConnected) confirmReturnFocus.focus();
  });
  $("oaDialog").addEventListener("close", () => {
    if (detailsReturnFocus && detailsReturnFocus.isConnected) detailsReturnFocus.focus();
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && $("oaNav").classList.contains("open")) closeNav();
  });
  window.addEventListener("hashchange", () => {
    const target = window.location.hash.replace(/^#/, "") || "overview";
    if (target !== S.section) showSection(target, { focus: true });
  });
  window.addEventListener("resize", () => {
    if (window.innerWidth > 920) closeNav();
  });
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible" && S.section === "overview") loadSection("overview");
  });
}

async function loadMe() {
  try {
    const me = await apiRoot("/auth/me");
    S.me = me;
    $("oaUser").innerHTML = `<b>${esc(me.username)}</b> · owner`;
  } catch (err) {
    if (err.status === 401) {
      window.location.assign("/");
      return;
    }
    $("oaUser").textContent = "owner";
  }
}

async function init() {
  applyTheme(initialTheme(), false);
  bindEvents();
  setSync("syncing");
  await loadMe();
  const initial = window.location.hash.replace(/^#/, "");
  showSection(SECTIONS.includes(initial) ? initial : "overview", { focus: false });
  window.setInterval(() => {
    if (S.section === "overview" && document.visibilityState === "visible") loadSection("overview");
  }, 60000);
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", init);
} else {
  init();
}
