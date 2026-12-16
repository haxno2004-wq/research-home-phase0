/* Researca — sign-in page behaviour.
   Talks to the real auth endpoints; no simulated results. */
(function () {
  "use strict";

  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  var $$ = function (sel, root) {
    return Array.prototype.slice.call((root || document).querySelectorAll(sel));
  };

  /* ---------- theme (same storage key as the main app) ---------- */

  var THEME_KEY = "rh_theme";
  var root = document.documentElement;

  function storedTheme() {
    try { return localStorage.getItem(THEME_KEY) || "light"; }
    catch (err) { return "light"; }
  }

  function applyTheme(theme) {
    root.dataset.theme = theme;
    try { localStorage.setItem(THEME_KEY, theme); } catch (err) { /* storage disabled */ }
    var icon = $("#themeIcon");
    var button = $("#themeToggle");
    var dark = theme === "dark";
    if (icon) icon.textContent = dark ? "\u2600" : "\u263E";
    if (button) {
      var label = dark ? "Switch to light theme" : "Switch to dark theme";
      button.title = label;
      button.setAttribute("aria-label", label);
    }
  }

  applyTheme(storedTheme());
  var themeButton = $("#themeToggle");
  if (themeButton) {
    themeButton.addEventListener("click", function () {
      applyTheme(root.dataset.theme === "dark" ? "light" : "dark");
    });
  }

  /* ---------- modes ---------- */

  var forms = {
    login: $("#loginForm"),
    register: $("#registerForm"),
    setup: $("#setupForm")
  };
  var tabs = $("#authTabs");
  var COPY = {
    login: {
      eyebrow: "Private workspace",
      title: "Welcome back",
      sub: "Sign in to continue your research."
    },
    register: {
      eyebrow: "Invitation only",
      title: "Create your account",
      sub: "Use the one-time code from your workspace owner."
    },
    setup: {
      eyebrow: "First run",
      title: "Set up this workspace",
      sub: "Create the owner account. It controls users, settings and the audit trail."
    }
  };

  function showMode(mode, focus) {
    var copy = COPY[mode] || COPY.login;
    Object.keys(forms).forEach(function (name) {
      if (forms[name]) forms[name].hidden = name !== mode;
    });
    if (tabs) tabs.hidden = mode === "setup";
    $$("#authTabs [data-mode]").forEach(function (tab) {
      tab.setAttribute("aria-selected", tab.dataset.mode === mode ? "true" : "false");
      tab.tabIndex = tab.dataset.mode === mode ? 0 : -1;
    });
    var eyebrow = $("#modeEyebrow");
    var title = $("#modeTitle");
    var sub = $("#modeSub");
    if (eyebrow) eyebrow.textContent = copy.eyebrow;
    if (title) title.textContent = copy.title;
    if (sub) sub.textContent = copy.sub;
    if (focus) {
      var first = forms[mode] && forms[mode].querySelector("input");
      if (first) first.focus();
    }
  }

  document.addEventListener("click", function (event) {
    var trigger = event.target.closest("[data-mode]");
    if (!trigger) return;
    event.preventDefault();
    showMode(trigger.dataset.mode, true);
  });

  if (tabs) {
    tabs.addEventListener("keydown", function (event) {
      if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
      var enabled = $$("#authTabs [data-mode]").filter(function (tab) {
        return tab.getAttribute("aria-selected") !== "true";
      });
      if (enabled.length) {
        event.preventDefault();
        showMode(enabled[0].dataset.mode, true);
      }
    });
  }

  /* ---------- password visibility ---------- */

  $$("[data-toggle]").forEach(function (button) {
    button.addEventListener("click", function () {
      var input = document.getElementById(button.dataset.toggle);
      if (!input) return;
      var reveal = input.type === "password";
      input.type = reveal ? "text" : "password";
      button.textContent = reveal ? "Hide" : "Show";
      button.setAttribute("aria-pressed", reveal ? "true" : "false");
      button.setAttribute("aria-label", reveal ? "Hide password" : "Show password");
    });
  });

  /* ---------- helpers ---------- */

  function setError(id, message) {
    var box = document.getElementById(id);
    if (!box) return;
    box.textContent = message || "";
    box.hidden = !message;
  }

  function setNotice(message) {
    var box = $("#pageNotice");
    if (!box) return;
    box.textContent = message || "";
    box.hidden = !message;
  }

  function busy(button, active, label) {
    if (!button) return;
    if (active) {
      button.dataset.label = button.textContent;
      button.textContent = label;
      button.disabled = true;
    } else {
      button.textContent = button.dataset.label || label;
      button.disabled = false;
    }
  }

  function post(path, payload, headers) {
    var merged = {
      "Content-Type": "application/json",
      "Accept": "application/json"
    };
    Object.keys(headers || {}).forEach(function (key) { merged[key] = headers[key]; });
    return fetch(path, {
      method: "POST",
      credentials: "same-origin",
      headers: merged,
      body: JSON.stringify(payload)
    }).then(function (response) {
      return response.json().catch(function () { return {}; }).then(function (data) {
        return { response: response, data: data };
      });
    });
  }

  function detail(data, fallback) {
    if (data && typeof data.detail === "string" && data.detail) return data.detail;
    return fallback;
  }

  function nextPath() {
    try {
      var raw = new URLSearchParams(window.location.search).get("next") || "";
      if (!raw) return "";
      var target = new URL(raw, window.location.origin);
      if (target.origin !== window.location.origin) return "";
      if (target.pathname.charAt(0) !== "/") return "";
      return target.pathname + target.search + target.hash;
    } catch (err) { /* malformed query string */ }
    return "";
  }

  function destination(user) {
    var next = nextPath();
    if (next) return next;
    return user && user.is_admin ? "/admin" : "/";
  }

  /* ---------- first-run state ---------- */

  fetch("/api/auth/state", {
    credentials: "same-origin",
    headers: { "Accept": "application/json" }
  }).then(function (response) {
    if (!response.ok) throw new Error("state unavailable");
    return response.json();
  }).then(function (state) {
    if (state.authenticated && state.user) {
      window.location.replace(destination(state.user));
      return;
    }
    if (state.setup_required) {
      showMode("setup", false);
      var tokenField = $("#setupTokenField");
      if (tokenField) tokenField.hidden = !state.setup_token_required;
      setNotice(state.setup_token_required
        ? "This deployment is protected by a setup token set by its owner."
        : "No accounts exist yet. The first account becomes the workspace owner.");
      return;
    }
    showMode("login", false);
  }).catch(function () {
    showMode("login", false);
    setNotice("Could not reach the server. Check your connection and try again.");
  });

  /* ---------- log in ---------- */

  var loginForm = $("#loginForm");
  if (loginForm) {
    loginForm.addEventListener("submit", function (event) {
      event.preventDefault();
      setError("loginError", "");
      var username = ($("#loginUser").value || "").trim();
      var password = $("#loginPass").value || "";
      if (!username || !password) {
        setError("loginError", "Enter your username and password.");
        return;
      }
      var button = $("#loginBtn");
      busy(button, true, "Signing in\u2026");
      post("/api/auth/login", { username: username, password: password })
        .then(function (result) {
          if (!result.response.ok) {
            setError("loginError", detail(result.data, "Sign in failed. Try again."));
            return;
          }
          window.location.assign(destination(result.data.user));
        })
        .catch(function () {
          setError("loginError", "Could not reach the server. Try again.");
        })
        .then(function () { busy(button, false, "Log in"); });
    });
  }

  var forgot = $("#forgotBtn");
  if (forgot) {
    forgot.addEventListener("click", function () {
      setError("loginError",
        "Password resets are handled by the workspace owner from the owner portal.");
      var input = $("#loginUser");
      if (input && !input.value) input.focus();
    });
  }

  /* ---------- create account (invite only) ---------- */

  var registerForm = $("#registerForm");
  if (registerForm) {
    registerForm.addEventListener("submit", function (event) {
      event.preventDefault();
      setError("registerError", "");
      var payload = {
        code: ($("#regCode").value || "").trim(),
        username: ($("#regUser").value || "").trim(),
        password: $("#regPass").value || "",
        display_name: ($("#regName").value || "").trim(),
        email: ($("#regEmail").value || "").trim()
      };
      if (!payload.code || !payload.username || !payload.password) {
        setError("registerError", "Invitation code, username and password are required.");
        return;
      }
      if (payload.password.length < 8) {
        setError("registerError", "Password must be at least 8 characters.");
        return;
      }
      var button = $("#registerBtn");
      busy(button, true, "Creating account\u2026");
      post("/api/auth/register", payload)
        .then(function (result) {
          if (!result.response.ok) {
            setError("registerError", detail(result.data, "Could not create the account."));
            return;
          }
          window.location.assign("/");
        })
        .catch(function () {
          setError("registerError", "Could not reach the server. Try again.");
        })
        .then(function () { busy(button, false, "Create account"); });
    });
  }

  /* ---------- first-run owner setup ---------- */

  var setupForm = $("#setupForm");
  if (setupForm) {
    setupForm.addEventListener("submit", function (event) {
      event.preventDefault();
      setError("setupError", "");
      var payload = {
        username: ($("#setupUser").value || "").trim(),
        password: $("#setupPass").value || "",
        display_name: ($("#setupName").value || "").trim(),
        email: ($("#setupEmail").value || "").trim()
      };
      var tokenField = $("#setupTokenField");
      var token = tokenField && !tokenField.hidden ? ($("#setupToken").value || "").trim() : "";
      if (!payload.username || !payload.password) {
        setError("setupError", "Username and password are required.");
        return;
      }
      if (payload.password.length < 8) {
        setError("setupError", "Password must be at least 8 characters.");
        return;
      }
      if (tokenField && !tokenField.hidden && !token) {
        setError("setupError", "Enter the setup token configured for this deployment.");
        return;
      }
      var button = $("#setupBtn");
      busy(button, true, "Creating owner\u2026");
      post("/api/auth/setup", payload, token ? { "X-Setup-Token": token } : {})
        .then(function (result) {
          if (!result.response.ok) {
            setError("setupError", detail(result.data, "Could not create the owner account."));
            return;
          }
          window.location.assign("/admin");
        })
        .catch(function () {
          setError("setupError", "Could not reach the server. Try again.");
        })
        .then(function () { busy(button, false, "Create owner account"); });
    });
  }
})();
