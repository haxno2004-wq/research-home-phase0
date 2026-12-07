(function () {
  "use strict";

  var SCREENS = ["signin", "home", "papers", "paper-detail", "journals", "integrity", "submission", "portfolio", "settings"];
  var CRUMBS = {
    home: "Home",
    papers: "Papers",
    "paper-detail": "Paper record",
    journals: "Journals",
    integrity: "Literature & integrity",
    submission: "Submission pack",
    portfolio: "Portfolio",
    settings: "Settings"
  };

  function qs(sel, root) { return (root || document).querySelector(sel); }
  function qsa(sel, root) {
    return Array.prototype.slice.call((root || document).querySelectorAll(sel));
  }
  function closest(el, sel) {
    while (el && el.nodeType === 1) {
      if (el.matches(sel)) return el;
      el = el.parentElement;
    }
    return null;
  }
  function lower(s) { return (s || "").toLowerCase(); }
  function setPressed(btn, on) { btn.setAttribute("aria-pressed", on ? "true" : "false"); }

  var signin = qs("#signin");
  var shell = qs(".shell");
  var view = qs("#view");
  var rail = qs("#rail");
  var menuBtn = qs(".menu-btn");
  var scrim = qs(".rail-scrim");
  var crumb = qs(".topbar .crumb b");
  var skipLink = qs("#skip-link");
  var focusAfter = null;

  /* ------------------------------------------------------------- toasts */
  var host = document.createElement("div");
  host.className = "toast-host";
  host.setAttribute("role", "status");
  host.setAttribute("aria-live", "polite");
  document.body.appendChild(host);

  function toast(title, message) {
    var el = document.createElement("div");
    el.className = "toast";
    var b = document.createElement("b");
    b.textContent = title;
    var s = document.createElement("span");
    s.textContent = message;
    el.appendChild(b);
    el.appendChild(s);
    host.appendChild(el);
    window.setTimeout(function () {
      if (el.parentNode) el.parentNode.removeChild(el);
    }, 5000);
  }

  /* --------------------------------------------------------------- rail */
  function railOpen() { return rail.getAttribute("data-open") === "true"; }

  function openRail() {
    rail.setAttribute("data-open", "true");
    scrim.hidden = false;
    menuBtn.setAttribute("aria-expanded", "true");
    document.body.style.overflow = "hidden";
    var first = qs(".rail-link", rail);
    if (first) first.focus();
  }

  function closeRail(restoreFocus) {
    var was = railOpen();
    rail.removeAttribute("data-open");
    scrim.hidden = true;
    menuBtn.setAttribute("aria-expanded", "false");
    document.body.style.overflow = "";
    if (restoreFocus && was) menuBtn.focus();
  }

  menuBtn.addEventListener("click", function () {
    if (railOpen()) closeRail(true);
    else openRail();
  });
  scrim.addEventListener("click", function () { closeRail(true); });

  /* clicking the current screen's own link fires no hashchange, so close here */
  rail.addEventListener("click", function (e) {
    if (closest(e.target, ".rail-link")) closeRail(false);
  });

  /* keep Tab inside the open drawer: cycle between its first and last control */
  rail.addEventListener("keydown", function (e) {
    if (e.key !== "Tab" || !railOpen()) return;
    var items = qsa("a[href], button, input, select, textarea, [tabindex]", rail).filter(function (el) {
      return el.getAttribute("tabindex") !== "-1" && el.offsetParent !== null;
    });
    if (!items.length) return;
    var first = items[0];
    var last = items[items.length - 1];
    if (e.shiftKey && document.activeElement === first) {
      e.preventDefault();
      last.focus();
    } else if (!e.shiftKey && document.activeElement === last) {
      e.preventDefault();
      first.focus();
    }
  });

  /* ------------------------------------------------------------- router */
  function routeName() {
    var name = (location.hash || "").replace(/^#/, "").replace(/^\//, "");
    return SCREENS.indexOf(name) !== -1 ? name : "signin";
  }

  function render() {
    var name = routeName();
    var isSignin = name === "signin";

    signin.hidden = !isSignin;
    shell.hidden = isSignin;

    qsa(".screen[data-screen]").forEach(function (screen) {
      if (!isSignin) screen.hidden = screen.getAttribute("data-screen") !== name;
    });

    var currentHref = name === "paper-detail" ? "#papers" : "#" + name;
    qsa(".rail-link", rail).forEach(function (link) {
      if (!isSignin && link.getAttribute("href") === currentHref) {
        link.setAttribute("aria-current", "page");
      } else {
        link.removeAttribute("aria-current");
      }
    });

    var label = isSignin ? "Sign in" : CRUMBS[name];
    if (crumb) crumb.textContent = label;
    document.title = label + " - HAXNO Research Hub prototype";
    if (skipLink) skipLink.setAttribute("href", isSignin ? "#signin" : "#view");

    closeRail(false);

    window.scrollTo(0, 0);
    if (window.requestAnimationFrame) {
      window.requestAnimationFrame(function () { window.scrollTo(0, 0); });
    }
  }

  window.addEventListener("hashchange", function () {
    render();
    var target = focusAfter ? qs(focusAfter) : view;
    focusAfter = null;
    if (target) target.focus({ preventScroll: true });
  });

  /* ------------------------------------------------------ theme/density */
  var themeGroup = qs('.segmented[aria-label="Theme"]');
  var themeBtns = themeGroup ? qsa("button", themeGroup) : [];
  var densityGroup = qs('.segmented[aria-label="Density"]');
  var densityBtns = densityGroup ? qsa("button", densityGroup) : [];
  var mq = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;
  var themeMode = "light";

  function resolvedTheme() {
    if (themeMode === "dark") return "dark";
    if (themeMode === "light") return "light";
    return mq && mq.matches ? "dark" : "light";
  }

  function applyTheme() {
    document.documentElement.dataset.theme = resolvedTheme();
  }

  themeBtns.forEach(function (btn) {
    btn.addEventListener("click", function () {
      themeMode = btn.textContent.trim().toLowerCase();
      themeBtns.forEach(function (b) { setPressed(b, b === btn); });
      applyTheme();
    });
  });

  if (mq) {
    var onScheme = function () {
      if (themeMode === "system") applyTheme();
    };
    if (mq.addEventListener) mq.addEventListener("change", onScheme);
    else if (mq.addListener) mq.addListener(onScheme);
  }

  densityBtns.forEach(function (btn) {
    btn.addEventListener("click", function () {
      document.documentElement.dataset.density = btn.textContent.trim().toLowerCase();
      densityBtns.forEach(function (b) { setPressed(b, b === btn); });
    });
  });

  /* -------------------------------------------------- segmented groups */
  function showIntegrityPanel(btn) {
    var id = btn.getAttribute("aria-controls");
    qsa("#integrity .segmented button").forEach(function (b) {
      setPressed(b, b === btn);
    });
    ["panel-discover", "panel-overlap"].forEach(function (panelId) {
      var panel = document.getElementById(panelId);
      if (panel) panel.hidden = panelId !== id;
    });
  }

  qsa(".segmented").forEach(function (group) {
    var label = group.getAttribute("aria-label");
    if (label === "Theme" || label === "Density") return;
    var btns = qsa("button", group);
    btns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        if (btn.hasAttribute("aria-controls")) {
          showIntegrityPanel(btn);
          return;
        }
        btns.forEach(function (b) { setPressed(b, b === btn); });
      });
    });
  });

  var integrityBtns = qsa('#integrity .segmented button[aria-controls]');
  if (integrityBtns.length) showIntegrityPanel(integrityBtns[0]);

  /* ------------------------------------------------------------ filters */
  function applyPapers() {
    var query = lower(qs("#papers-search").value).trim();
    var source = lower(qs("#papers-source").value);
    var status = lower(qs("#papers-status").value);
    var rows = qsa("#papers tbody tr.ledger-row");
    var shown = 0;

    rows.forEach(function (row) {
      var text = lower(row.textContent);
      var sourceCell = row.querySelector('[data-label="Source"]');
      var statusCell = row.querySelector('[data-label="Status"]');
      var sourceText = lower(sourceCell ? sourceCell.textContent : "");
      var statusText = lower(statusCell ? statusCell.textContent : "");
      var match = (!query || text.indexOf(query) !== -1) &&
        (source === "all sources" || sourceText.indexOf(source) !== -1) &&
        (status === "all statuses" || statusText.indexOf(status) !== -1);
      row.hidden = !match;
      if (match) shown++;
    });

    var count = qs("#papers .result-count");
    if (count) count.textContent = shown + " of 5 sample records";
  }

  function applyJournals() {
    var query = lower(qs("#journals-search").value).trim();
    var cards = qsa("#journals .stack > article.panel");
    var shown = 0;

    cards.forEach(function (card) {
      var match = !query || lower(card.textContent).indexOf(query) !== -1;
      card.hidden = !match;
      if (match) shown++;
    });

    var count = qs("#journals .result-count");
    if (count) count.textContent = shown + " of 4 sample candidates";
  }

  qs("#papers-search").addEventListener("input", applyPapers);
  qs("#papers-source").addEventListener("change", applyPapers);
  qs("#papers-status").addEventListener("change", applyPapers);
  qs("#journals-search").addEventListener("input", applyJournals);

  /* ------------------------------------------------------------- forms */
  var signinForm = qs(".auth-form");
  if (signinForm) {
    signinForm.addEventListener("submit", function (e) {
      e.preventDefault();
      toast("Demo sign-in", "No credentials were checked or stored. Opening the sample workspace.");
      location.hash = "#home";
    });
  }

  var discoverForm = qs("#panel-discover form");
  if (discoverForm) {
    discoverForm.addEventListener("submit", function (e) {
      e.preventDefault();
      toast("No request made", "The prototype does not call Crossref or OpenAlex.");
    });
  }

  /* ------------------------------------------------------- topbar search */
  var quick = qs("#quick-search");
  var papersSearch = qs("#papers-search");

  if (quick && papersSearch) {
    quick.addEventListener("keydown", function (e) {
      if (e.key !== "Enter") return;
      e.preventDefault();
      papersSearch.value = quick.value;
      papersSearch.dispatchEvent(new Event("input", { bubbles: true }));
      if (routeName() === "papers") {
        papersSearch.focus();
      } else {
        focusAfter = "#papers-search";
        location.hash = "#papers";
      }
    });
  }

  /* ------------------------------------------------------- inert controls */
  document.addEventListener("click", function (e) {
    var btn = closest(e.target, "button");
    if (!btn) return;
    if (btn.disabled) return;
    if (btn === menuBtn || btn === scrim) return;
    if (btn.closest(".segmented")) return;
    if (btn.type === "submit") return;

    var goto = btn.getAttribute("data-goto");
    if (goto) {
      e.preventDefault();
      location.hash = "#" + goto;
      return;
    }

    e.preventDefault();
    toast("Prototype only", "This control is not connected to a backend in the prototype.");
  });

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && railOpen()) closeRail(true);
  });

  window.addEventListener("resize", function () {
    if (window.innerWidth > 899 && railOpen()) closeRail(false);
  });

  /* --------------------------------------------------------------- init */
  if ("scrollRestoration" in history) history.scrollRestoration = "manual";
  window.addEventListener("load", function () { window.scrollTo(0, 0); });
  render();
})();
