(function () {
  "use strict";

  var SCREENS = ["signin", "home", "papers", "paper-detail", "journals",
    "integrity", "submission", "portfolio", "settings"];

  var TITLES = {
    signin: "Access — HAXNO Research Hub",
    home: "Desk — HAXNO Research Hub",
    papers: "Papers — HAXNO Research Hub",
    "paper-detail": "Record — HAXNO Research Hub",
    journals: "Journals — HAXNO Research Hub",
    integrity: "Literature & integrity — HAXNO Research Hub",
    submission: "Submission pack — HAXNO Research Hub",
    portfolio: "Portfolio — HAXNO Research Hub",
    settings: "Settings — HAXNO Research Hub"
  };

  var CRUMBS = {
    home: "Desk",
    papers: "Papers",
    "paper-detail": "Record",
    journals: "Journals",
    integrity: "Literature & integrity",
    submission: "Submission pack",
    portfolio: "Portfolio",
    settings: "Settings"
  };

  var SHORT_CRUMBS = {
    integrity: "Integrity",
    submission: "Submission",
    "paper-detail": "Record"
  };

  function crumbLabel(name) {
    var full = CRUMBS[name] || "Desk";
    if (window.innerWidth > 599) return full;
    return SHORT_CRUMBS[name] || full;
  }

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
  function on(el, type, fn) { if (el) el.addEventListener(type, fn); }
  function csvCell(value) {
    return '"' + String(value == null ? "" : value).replace(/"/g, '""') + '"';
  }

  var signin = qs("#signin");
  var shell = qs(".shell");
  var view = qs("#view");
  var rail = qs("#rail");
  var menuBtn = qs(".menu-btn");
  var scrim = qs(".rail-scrim");
  var skip = qs("#skip-link");
  var crumb = qs(".crumb b");
  var announce = qs("#route-announce");
  var toastHost = qs("#toast-host");
  var authForm = qs(".auth-form");
  var signinPassword = qs("#signin-password");

  var signedIn = false;
  var firstRoute = true;
  var railOpen = false;
  var railReturnFocus = null;

  /* ------------------------------------------------------------- feedback */

  function toast(title, message, tone) {
    if (!toastHost) return;
    var el = document.createElement("div");
    el.className = "toast";
    if (tone) el.setAttribute("data-tone", tone);
    var b = document.createElement("b");
    b.textContent = title;
    var span = document.createElement("span");
    span.textContent = message || "";
    el.appendChild(b);
    el.appendChild(span);
    toastHost.appendChild(el);
    while (toastHost.children.length > 3) {
      toastHost.removeChild(toastHost.firstElementChild);
    }
    window.setTimeout(function () {
      if (el.parentNode) el.parentNode.removeChild(el);
    }, 5200);
  }

  function download(filename, text, type) {
    var blob = new Blob([text], { type: type || "text/plain;charset=utf-8" });
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.setTimeout(function () { URL.revokeObjectURL(url); }, 1200);
  }

  /* --------------------------------------------------------------- routing */

  function currentRoute() {
    var h = (location.hash || "").replace(/^#/, "");
    if (SCREENS.indexOf(h) >= 0) return h;
    return signedIn ? "home" : "signin";
  }

  function setRail(open, returnFocus) {
    railOpen = open;
    if (rail) rail.setAttribute("data-open", open ? "true" : "false");
    if (menuBtn) menuBtn.setAttribute("aria-expanded", open ? "true" : "false");
    if (scrim) scrim.hidden = !open;
    document.body.style.overflow = open ? "hidden" : "";
    if (open) {
      railReturnFocus = document.activeElement;
      var first = qs(".rail-link", rail);
      if (first) first.focus();
    } else if (returnFocus && railReturnFocus && railReturnFocus.focus) {
      railReturnFocus.focus();
      railReturnFocus = null;
    }
  }

  function route() {
    var name = currentRoute();
    if (!signedIn && name !== "signin") name = "signin";
    SCREENS.forEach(function (n) {
      var el = document.getElementById(n);
      if (el) el.hidden = n !== name;
    });

    var inShell = name !== "signin";
    if (shell) shell.hidden = !inShell;
    if (signin) signin.hidden = inShell;
    setRail(false, false);

    if (!inShell) {
      document.title = TITLES.signin;
      if (skip) skip.setAttribute("href", "#signin");
      if (!firstRoute) signin.focus({ preventScroll: true });
      firstRoute = false;
      return;
    }

    document.title = TITLES[name];
    if (skip) skip.setAttribute("href", "#view");
    if (crumb) crumb.textContent = crumbLabel(name);
    qsa(".rail-link", rail).forEach(function (a) {
      if (a.getAttribute("href") === "#" + name) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    });
    if (announce) announce.textContent = (CRUMBS[name] || "Desk") + " screen";
    if (name === "papers") applyPaperFilters();

    jumpTop();
    if (firstRoute) { firstRoute = false; return; }
    view.focus({ preventScroll: true });
  }

  function jumpTop() {
    var root = document.documentElement;
    var prior = root.style.scrollBehavior;
    root.style.scrollBehavior = "auto";
    window.scrollTo(0, 0);
    root.style.scrollBehavior = prior;
  }

  function navigate(hash, replace) {
    if (location.hash === hash) {
      route();
      return;
    }
    try {
      if (replace) history.replaceState(null, "", hash);
      else history.pushState(null, "", hash);
      route();
    } catch (err) {
      location.hash = hash;
    }
  }

  on(window, "hashchange", function () {
    route();
    window.setTimeout(jumpTop, 0);
  });
  on(window, "popstate", route);

  on(document, "click", function (e) {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    var a = e.target && e.target.closest ? e.target.closest("a[href^='#']") : null;
    if (!a) return;
    if (a.id === "skip-link") {
      e.preventDefault();
      if (view) {
        view.focus();
        view.scrollIntoView({ block: "start" });
      }
      return;
    }
    var href = a.getAttribute("href") || "";
    if (SCREENS.indexOf(href.slice(1)) < 0) return;
    e.preventDefault();
    navigate(href);
  });

  on(authForm, "submit", function (e) {
    e.preventDefault();
    signedIn = true;
    var wanted = currentRoute();
    var next = wanted === "signin" ? "#home" : "#" + wanted;
    navigate(next, true);
    toast("Demo workspace opened", "No credentials were checked. Every record is a sample.");
  });

  on(qs(".rail-lock"), "click", function (e) {
    e.preventDefault();
    signedIn = false;
    if (signinPassword) signinPassword.value = "";
    navigate("#signin", true);
  });

  /* ------------------------------------------------------------ rail drawer */

  on(menuBtn, "click", function () { setRail(!railOpen, true); });
  on(scrim, "click", function () { setRail(false, true); });

  on(document, "keydown", function (e) {
    if (!railOpen) return;
    if (e.key === "Escape") {
      e.preventDefault();
      setRail(false, true);
      return;
    }
    if (e.key !== "Tab") return;
    var focusables = qsa("a[href], button:not([disabled]), input:not([disabled]), " +
      "select:not([disabled]), [tabindex]:not([tabindex='-1'])", rail)
      .filter(function (el) { return el.offsetParent !== null; });
    if (!focusables.length) return;
    var first = focusables[0];
    var last = focusables[focusables.length - 1];
    if (e.shiftKey && document.activeElement === first) {
      e.preventDefault();
      last.focus();
    } else if (!e.shiftKey && document.activeElement === last) {
      e.preventDefault();
      first.focus();
    }
  });

  on(window, "resize", function () {
    if (railOpen && window.innerWidth > 899) setRail(false, false);
    if (signedIn && crumb) crumb.textContent = crumbLabel(currentRoute());
  });

  /* ----------------------------------------------------------- quick search */

  var quickSearch = qs("#quick-search");
  var papersSearch = qs("#papers-search");

  on(quickSearch, "keydown", function (e) {
    if (e.key !== "Enter") return;
    e.preventDefault();
    var q = quickSearch.value.trim();
    if (papersSearch) papersSearch.value = q;
    var runSearch = function () {
      applyPaperFilters();
      if (papersSearch) papersSearch.focus();
    };
    if (location.hash === "#papers") runSearch();
    else {
      navigate("#papers");
      runSearch();
    }
  });

  on(document, "keydown", function (e) {
    if (e.key !== "/" || e.ctrlKey || e.metaKey || e.altKey || e.defaultPrevented) return;
    var t = e.target;
    var tag = t && t.tagName ? t.tagName.toLowerCase() : "";
    if (tag === "input" || tag === "textarea" || tag === "select" ||
        (t && t.isContentEditable)) return;
    if (!shell || shell.hidden) return;
    e.preventDefault();
    if (quickSearch && quickSearch.offsetParent !== null) {
      quickSearch.focus();
      quickSearch.select();
    } else if (papersSearch) {
      if (location.hash === "#papers") papersSearch.focus();
      else {
        navigate("#papers");
        papersSearch.focus();
      }
    }
  });

  /* ---------------------------------------------------------- theme/density */

  var THEME_KEY = "haxno.theme";
  var DENSITY_KEY = "haxno.density";
  var mq = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;
  var themeChoice = "system";
  var densityChoice = "comfortable";

  function readPref(key, allowed, fallback) {
    try {
      var value = localStorage.getItem(key);
      return allowed.indexOf(value) >= 0 ? value : fallback;
    } catch (err) {
      return fallback;
    }
  }

  function writePref(key, value) {
    try { localStorage.setItem(key, value); } catch (err) { /* storage unavailable */ }
  }

  function removePref(key) {
    try { localStorage.removeItem(key); } catch (err) { /* storage unavailable */ }
  }

  function resolvedTheme(choice) {
    if (choice === "system") return mq && mq.matches ? "dark" : "light";
    return choice;
  }

  function applyTheme(choice, persist) {
    themeChoice = choice;
    var resolved = resolvedTheme(choice);
    document.documentElement.setAttribute("data-theme", resolved);
    qsa("[data-theme-choice]").forEach(function (btn) {
      btn.setAttribute("aria-pressed", btn.getAttribute("data-theme-choice") === choice ? "true" : "false");
    });
    var toggle = qs("#theme-toggle");
    if (toggle) {
      var label = resolved === "dark" ? "Switch to light theme" : "Switch to dark theme";
      toggle.setAttribute("aria-label", label);
      toggle.setAttribute("title", label);
    }
    if (persist) writePref(THEME_KEY, choice);
  }

  function applyDensity(choice, persist) {
    densityChoice = choice;
    document.documentElement.setAttribute("data-density", choice);
    qsa("[data-density-choice]").forEach(function (btn) {
      btn.setAttribute("aria-pressed", btn.getAttribute("data-density-choice") === choice ? "true" : "false");
    });
    if (persist) writePref(DENSITY_KEY, choice);
  }

  on(qs("#theme-toggle"), "click", function () {
    var next = resolvedTheme(themeChoice) === "dark" ? "light" : "dark";
    applyTheme(next, true);
    toast("Theme: " + next, "Saved in this browser. Choose System in Settings to follow the OS.");
  });

  qsa("[data-theme-choice]").forEach(function (btn) {
    on(btn, "click", function () {
      applyTheme(btn.getAttribute("data-theme-choice"), true);
      toast("Theme: " + themeChoice, "Saved in this browser.");
    });
  });

  qsa("[data-density-choice]").forEach(function (btn) {
    on(btn, "click", function () {
      applyDensity(btn.getAttribute("data-density-choice"), true);
      toast("Density: " + densityChoice, "Saved in this browser.");
    });
  });

  on(qs("#settings-reset"), "click", function () {
    removePref(THEME_KEY);
    removePref(DENSITY_KEY);
    applyTheme("system", false);
    applyDensity("comfortable", false);
    toast("Preferences reset", "System theme and comfortable density restored.");
  });

  if (mq) {
    var onScheme = function () {
      if (themeChoice === "system") applyTheme("system", false);
    };
    if (mq.addEventListener) mq.addEventListener("change", onScheme);
    else if (mq.addListener) mq.addListener(onScheme);
  }

  /* ---------------------------------------------------------------- papers */

  var paperRows = qsa("#papers-table tbody tr.ledger-row");
  var paperEmptyRow = qs("#papers-table tr.ledger-empty");
  var paperBody = qs("#papers-table tbody");
  var papersSource = qs("#papers-source");
  var papersStatus = qs("#papers-status");
  var papersYear = qs("#papers-year");
  var papersSort = qs("#papers-sort");
  var papersCount = qs("#papers-count");

  paperRows.forEach(function (row, index) {
    row.setAttribute("data-original-index", String(index));
  });

  function paperYearMatches(year, filter) {
    if (filter === "all") return true;
    if (filter === "2024-2026") return year >= 2024 && year <= 2026;
    return String(year) === filter;
  }

  function setSortHeaders(sort) {
    qsa("#papers-table thead th").forEach(function (th) {
      var btn = qs(".sort-btn", th);
      if (!btn) return;
      var key = btn.getAttribute("data-sort");
      var state = "none";
      if (sort.indexOf(key) === 0) {
        state = sort.indexOf("asc") >= 0 ? "ascending" : "descending";
      }
      th.setAttribute("aria-sort", state);
      var mark = qs(".sort-mark", btn);
      if (mark) mark.textContent = state === "ascending" ? "↑" :
        state === "descending" ? "↓" : "↕";
    });
  }

  function applyPaperFilters() {
    if (!paperBody || !papersSearch) return;
    var query = lower(papersSearch.value.trim());
    var source = papersSource.value;
    var status = papersStatus.value;
    var year = papersYear.value;
    var sort = papersSort.value;

    var rows = paperRows.slice();
    rows.sort(function (a, b) {
      var ai = parseInt(a.getAttribute("data-original-index"), 10);
      var bi = parseInt(b.getAttribute("data-original-index"), 10);
      if (sort === "title-asc" || sort === "title-desc") {
        var byTitle = a.getAttribute("data-title").localeCompare(b.getAttribute("data-title"));
        if (byTitle === 0) byTitle = ai - bi;
        return sort === "title-asc" ? byTitle : -byTitle;
      }
      if (sort === "year-desc" || sort === "year-asc") {
        var byYear = parseInt(a.getAttribute("data-year"), 10) - parseInt(b.getAttribute("data-year"), 10);
        if (byYear === 0) byYear = ai - bi;
        return sort === "year-asc" ? byYear : -byYear;
      }
      return ai - bi;
    });

    var visible = 0;
    rows.forEach(function (row) {
      var matches = (!query || lower(row.getAttribute("data-title")).indexOf(query) >= 0) &&
        (source === "all" || row.getAttribute("data-source") === source) &&
        (status === "all" || row.getAttribute("data-status") === status) &&
        paperYearMatches(parseInt(row.getAttribute("data-year"), 10), year);
      row.hidden = !matches;
      if (matches) visible += 1;
      paperBody.insertBefore(row, paperEmptyRow);
    });

    if (paperEmptyRow) paperEmptyRow.hidden = visible !== 0;
    if (papersCount) {
      papersCount.textContent = visible + " of " + paperRows.length + " sample records";
    }
    setSortHeaders(sort);
  }

  function clearPaperFilters(focusSearch) {
    papersSearch.value = "";
    papersSource.value = "all";
    papersStatus.value = "all";
    papersYear.value = "all";
    papersSort.value = "index";
    applyPaperFilters();
    if (focusSearch !== false) papersSearch.focus();
  }

  on(papersSearch, "input", applyPaperFilters);
  on(papersSource, "change", applyPaperFilters);
  on(papersStatus, "change", applyPaperFilters);
  on(papersYear, "change", applyPaperFilters);
  on(papersSort, "change", applyPaperFilters);
  on(qs("#papers-clear"), "click", function () { clearPaperFilters(true); });
  on(qs("#papers-empty-clear"), "click", function () { clearPaperFilters(true); });

  qsa("#papers-table .sort-btn").forEach(function (btn) {
    on(btn, "click", function () {
      var key = btn.getAttribute("data-sort");
      var current = papersSort.value;
      var next;
      if (key === "title") next = current === "title-asc" ? "title-desc" : "title-asc";
      else next = current === "year-desc" ? "year-asc" : "year-desc";
      papersSort.value = next;
      applyPaperFilters();
    });
  });

  on(qs("#papers-export"), "click", function () {
    var rows = paperRows.filter(function (row) { return !row.hidden; });
    if (!rows.length) {
      toast("Nothing to export", "No records match the current filters.", "warn");
      return;
    }
    var lines = [["#", "Title", "Byline", "Year", "Source", "State"].map(csvCell).join(",")];
    rows.forEach(function (row) {
      var title = qs(".cell-title b", row).textContent.trim();
      var byline = qs(".byline", row).textContent.trim();
      var source = qs(".source", row).textContent.trim();
      var state = qs(".state", row).textContent.trim();
      var index = qs(".num", row).textContent.trim();
      lines.push([index, title, byline, row.getAttribute("data-year"), source, state]
        .map(csvCell).join(","));
    });
    download("haxno-sample-papers.csv", "\uFEFF" + lines.join("\r\n"), "text/csv;charset=utf-8");
    toast("CSV downloaded", rows.length + " sample records written locally.");
  });

  /* -------------------------------------------------------------- journals */

  var journalRows = qsa(".journal-row");
  var journalPanes = qsa("[data-pane]");
  var journalsSearch = qs("#journals-search");
  var journalsEstimate = qs("#journals-estimate");
  var journalsCount = qs("#journals-count");
  var journalsEmpty = qs("#journals-empty");
  var journalDetail = qs("#journal-detail");
  var journalAnnounce = qs("#journal-announce");

  function journalHasEstimate(row) {
    var fit = qs(".journal-row-fit b", row);
    return !!fit && fit.textContent.trim() !== "—";
  }

  function selectCandidate(row) {
    if (!row) return;
    journalRows.forEach(function (r) {
      if (r === row) r.setAttribute("aria-current", "true");
      else r.removeAttribute("aria-current");
    });
    journalPanes.forEach(function (pane) {
      pane.hidden = pane.getAttribute("data-pane") !== row.getAttribute("data-candidate");
    });
    if (journalAnnounce) {
      journalAnnounce.textContent = qs(".journal-row-main b", row).textContent.trim() + " selected";
    }
  }

  function filterJournals() {
    if (!journalsSearch) return;
    var query = lower(journalsSearch.value.trim());
    var estimate = journalsEstimate.value;
    var visible = [];
    journalRows.forEach(function (row) {
      var wrapper = row.parentElement;
      var matches = (!query || lower(row.textContent).indexOf(query) >= 0) &&
        (estimate === "all" ||
          (estimate === "with" ? journalHasEstimate(row) : !journalHasEstimate(row)));
      if (wrapper) wrapper.hidden = !matches;
      if (matches) visible.push(row);
    });
    if (journalsCount) {
      journalsCount.textContent = visible.length + " of " + journalRows.length + " sample candidates";
    }
    if (journalsEmpty) journalsEmpty.hidden = visible.length !== 0;
    if (journalDetail) journalDetail.hidden = visible.length === 0;
    var selected = qs('.journal-row[aria-current="true"]');
    if (visible.length && (!selected ||
        (selected.parentElement && selected.parentElement.hidden))) {
      selectCandidate(visible[0]);
    }
  }

  journalRows.forEach(function (row) {
    on(row, "click", function () { selectCandidate(row); });
  });
  on(journalsSearch, "input", filterJournals);
  on(journalsEstimate, "change", filterJournals);
  on(qs("#journals-clear"), "click", function () {
    journalsSearch.value = "";
    journalsEstimate.value = "all";
    filterJournals();
    journalsSearch.focus();
  });
  on(qs("#journals-empty-clear"), "click", function () {
    journalsSearch.value = "";
    journalsEstimate.value = "all";
    filterJournals();
    journalsSearch.focus();
  });

  on(qs("#journals-export"), "click", function () {
    var rows = journalRows.filter(function (row) {
      return !row.parentElement.hidden;
    });
    if (!rows.length) {
      toast("Nothing to export", "No candidates match the current filters.", "warn");
      return;
    }
    var lines = [["Candidate", "Field", "Fit estimate", "Basis"].map(csvCell).join(",")];
    rows.forEach(function (row) {
      var name = qs(".journal-row-main b", row).textContent.trim();
      var field = qs(".journal-row-main span", row).textContent.trim();
      var fit = qs(".journal-row-fit b", row).textContent.trim();
      var has = fit !== "—";
      lines.push([name, field, has ? fit : "unavailable",
        has ? "heuristic estimate" : "no source data"].map(csvCell).join(","));
    });
    download("haxno-sample-shortlist.csv", "\uFEFF" + lines.join("\r\n"), "text/csv;charset=utf-8");
    toast("Shortlist downloaded", rows.length + " sample candidates written locally.");
  });

  /* -------------------------------------------------------------- integrity */

  var integrityButtons = qsa(".choice button[aria-controls]");
  var discoverQuery = qs("#discover-query");
  var discoverSource = qs("#discover-source");
  var discoverRows = qsa(".discover-row");
  var discoverCount = qs("#discover-count");
  var discoverEmpty = qs("#discover-empty");
  var discoverTable = qs("#discover-table");

  integrityButtons.forEach(function (btn) {
    on(btn, "click", function () {
      integrityButtons.forEach(function (other) {
        other.setAttribute("aria-pressed", other === btn ? "true" : "false");
      });
      var panel = btn.getAttribute("aria-controls");
      var discoverPanel = qs("#panel-discover");
      var overlapPanel = qs("#panel-overlap");
      if (discoverPanel) discoverPanel.hidden = panel !== "panel-discover";
      if (overlapPanel) overlapPanel.hidden = panel !== "panel-overlap";
      if (announce) announce.textContent = btn.textContent.trim() + " panel";
    });
  });

  function filterDiscover() {
    if (!discoverQuery) return;
    var query = lower(discoverQuery.value.trim());
    var source = discoverSource.value;
    var visible = 0;
    discoverRows.forEach(function (row) {
      var matches = (!query || lower(row.getAttribute("data-title")).indexOf(query) >= 0) &&
        (source === "all" || row.getAttribute("data-source") === source);
      row.hidden = !matches;
      if (matches) visible += 1;
    });
    if (discoverCount) {
      discoverCount.textContent = visible + " sample result" + (visible === 1 ? "" : "s");
    }
    if (discoverEmpty) discoverEmpty.hidden = visible !== 0;
    if (discoverTable) discoverTable.hidden = visible === 0;
  }

  on(qs("#discover-form"), "submit", function (e) {
    e.preventDefault();
    filterDiscover();
  });
  on(discoverSource, "change", filterDiscover);
  on(qs("#discover-clear"), "click", function () {
    discoverQuery.value = "";
    discoverSource.value = "all";
    filterDiscover();
    discoverQuery.focus();
  });

  /* ------------------------------------------------------------- submission */

  var checkInputs = qsa("#submission-checklist input[type='checkbox']");
  var availableChecks = checkInputs.filter(function (input) { return !input.disabled; });
  var submissionScore = qs("#submission-score");
  var submissionCaption = qs("#submission-caption");
  var submissionScale = qs("#submission-scale");
  var submissionBar = qs("#submission-bar");
  var checklistMeta = qs("#checklist-meta");

  function submissionState() {
    var done = availableChecks.filter(function (input) { return input.checked; }).length;
    return { done: done, total: availableChecks.length };
  }

  function updateSubmission() {
    var state = submissionState();
    var pct = state.total ? Math.round(state.done / state.total * 100) : 0;
    if (submissionScore) submissionScore.textContent = state.done + "/" + state.total;
    if (submissionBar) submissionBar.style.width = pct + "%";
    if (submissionScale) submissionScale.setAttribute("aria-valuenow", String(state.done));
    if (submissionCaption) {
      submissionCaption.textContent = state.done === state.total
        ? "available items checked — fee still unavailable"
        : "available items checked";
    }
    if (checklistMeta) {
      checklistMeta.textContent = state.done + " of " + state.total + " available items";
    }
  }

  checkInputs.forEach(function (input) {
    on(input, "change", updateSubmission);
  });

  function checklistExport() {
    return checkInputs.map(function (input) {
      var label = qs("label[for='" + input.id + "'] b");
      var name = label ? label.textContent.trim() : input.id;
      var state = input.disabled ? "unavailable" : (input.checked ? "done" : "open");
      return { item: name, state: state, checked: input.checked, unavailable: input.disabled };
    });
  }

  function packMarkdown() {
    var state = submissionState();
    var lines = [
      "# Submission pack — sample",
      "",
      "> Sample edition. Not a real manuscript. The hub never submits anything.",
      "",
      "Target: Sample Journal of Laboratory Methods",
      "Article type: Methods",
      "Readiness: " + state.done + " of " + state.total +
        " available items checked. Submission fee unavailable.",
      "",
      "## Checklist",
      ""
    ];
    checklistExport().forEach(function (item) {
      var mark = item.checked && !item.unavailable ? "x" : " ";
      lines.push("- [" + mark + "] " + item.item + " — " + item.state);
    });
    lines.push("", "## Cover letter draft", "");
    qsa(".letter p").forEach(function (p) {
      lines.push(p.textContent.trim(), "");
    });
    lines.push("---", "Mono placeholders are intentionally unfilled. No letter was sent.");
    return lines.join("\n");
  }

  on(qs("#submission-export-md"), "click", function () {
    download("haxno-submission-pack.md", packMarkdown(), "text/markdown;charset=utf-8");
    toast("Pack downloaded", "Markdown written locally. Nothing was submitted.");
  });

  on(qs("#submission-export-json"), "click", function () {
    var state = submissionState();
    var data = {
      edition: "sample",
      generated: new Date().toISOString(),
      target: "Sample Journal of Laboratory Methods",
      articleType: "Methods",
      readiness: { checked: state.done, available: state.total, fee: "unavailable" },
      checklist: checklistExport(),
      coverLetter: qsa(".letter p").map(function (p) { return p.textContent.trim(); }),
      note: "Sample data. No record was submitted. Checklist state is session-only."
    };
    download("haxno-submission-pack.json", JSON.stringify(data, null, 2), "application/json");
    toast("Pack downloaded", "JSON written locally. Nothing was submitted.");
  });

  /* --------------------------------------------------------------- portfolio */

  function sectionByHeading(id) {
    var heading = document.getElementById(id);
    return heading ? closest(heading, ".section") : null;
  }

  function portfolioMarkdown() {
    var name = qs("#dossier-name");
    var lines = [
      "# Portfolio — " + (name ? name.textContent.trim() : "Sample researcher"),
      "",
      "> Private dossier, sample edition. No public profile, follower count or sharing link exists.",
      "",
      "## Works",
      ""
    ];
    var works = sectionByHeading("works-title");
    if (works) {
      qsa(".rule-row", works).forEach(function (row) {
        var title = qs("b", row);
        var meta = qs("span", row);
        lines.push("- " + (title ? title.textContent.trim() : "Untitled") +
          (meta ? " — " + meta.textContent.trim() : ""));
      });
    }
    lines.push("", "## Research interests", "");
    var interests = sectionByHeading("interests-title");
    if (interests) {
      qsa(".tag", interests).forEach(function (tag) {
        lines.push("- " + tag.textContent.trim());
      });
    }
    lines.push("", "## Experience", "");
    var experience = sectionByHeading("experience-title");
    lines.push(experience ? qs(".empty p", experience).textContent.trim() : "No entries.");
    lines.push("", "## Collaborations", "");
    var collab = sectionByHeading("collab-title");
    lines.push(collab ? qs(".empty p", collab).textContent.trim() : "No entries.");
    lines.push("", "## Achievements", "");
    var awards = sectionByHeading("awards-title");
    lines.push(awards ? qs(".empty p", awards).textContent.trim() : "No entries.");
    lines.push("", "---", "Sample dossier. Exported locally; nothing was published.");
    return lines.join("\n");
  }

  function exportPortfolio() {
    download("haxno-sample-portfolio.md", portfolioMarkdown(), "text/markdown;charset=utf-8");
    toast("Dossier downloaded", "Markdown written locally. Nothing was published.");
  }

  on(qs("#portfolio-export"), "click", exportPortfolio);
  on(qs("#portfolio-export-2"), "click", exportPortfolio);
  on(qs("#portfolio-print"), "click", function () { window.print(); });
  on(qs("#portfolio-print-2"), "click", function () { window.print(); });

  /* ------------------------------------------------------------------ record */

  var citationText = qs("#citation-text");

  function fallbackCopy(text) {
    var area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.top = "-1000px";
    document.body.appendChild(area);
    area.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (err) { ok = false; }
    document.body.removeChild(area);
    return ok;
  }

  function copyCitation() {
    var text = citationText ? citationText.textContent.trim() : "";
    if (!text) return;
    var success = function () {
      toast("Citation copied", "A sample citation was copied locally. No DOI was invented.");
    };
    var failure = function () {
      toast("Copy unavailable", "Select the citation text and copy it manually.", "warn");
    };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(success, function () {
        if (fallbackCopy(text)) success(); else failure();
      });
    } else if (fallbackCopy(text)) {
      success();
    } else {
      failure();
    }
  }

  qsa("[data-copy-citation]").forEach(function (btn) {
    on(btn, "click", copyCitation);
  });

  on(qs("#download-record"), "click", function () {
    var record = {
      edition: "sample",
      title: "Screening routines in small labs",
      byline: "A. Sample, B. Example",
      year: 2025,
      source: "Crossref",
      state: "Extracted",
      doi: "unavailable",
      venue: "unavailable",
      citations: "unavailable",
      licence: "unavailable",
      note: "Sample record. No live lookup has run; no identifier was invented."
    };
    download("haxno-sample-record.json", JSON.stringify(record, null, 2), "application/json");
    toast("Record downloaded", "JSON written locally. DOI remains unavailable.");
  });

  on(qs("#print-record"), "click", function () { window.print(); });

  updateSubmission();
  filterJournals();
  filterDiscover();

  applyTheme(readPref(THEME_KEY, ["light", "dark", "system"], "system"), false);
  applyDensity(readPref(DENSITY_KEY, ["comfortable", "compact"], "comfortable"), false);
  applyPaperFilters();
  route();
})();
