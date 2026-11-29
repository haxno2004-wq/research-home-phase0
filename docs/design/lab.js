/* HAXNO Research Hub — design lab interactions. */
(() => {
  "use strict";

  const DIRECTIONS = {
    reading: {
      name: "Reading Room",
      kicker: "Concept 01 · Reading Room",
      badge: "Editorial",
      thesis: "A quiet, paper-first workspace that makes long reading and careful citation feel natural.",
      tags: ["Parchment warmth", "Editorial type", "Trust-first"],
      why: "Warmth is not nostalgia here. The interface lowers visual noise around the paper record, then uses oxblood only for action and brass only for graph relationships. A long reading session stays calm while hierarchy remains obvious.",
      strengths: ["Best reading rhythm of the five", "Distinctive without being loud", "Easy to make credible for humanities users"],
      watch: ["Can read as legacy if spacing is loose", "Warm palettes need precise neutral steps"],
      signature: ["Serif paper titles", "Oxblood action colour", "Margin-style graph"],
      typeTitle: "Editorial display, quiet metadata",
      type: "Georgia / Iowan Old Style for titles and section heads; Segoe UI Variable for metadata, controls and body. Serif titles carry the scholarly voice; the sans keeps controls utilitarian.",
      motion: "160–240 ms · ease-out. Page and card fades, a short underline draw on active navigation, and no bouncing or parallax. Motion explains arrival, not personality.",
      networkTitle: "A map in the margin",
      network: "An ink-on-paper constellation: thin sepia edges, small circular nodes, and labels set in the display serif. The graph feels like a map drawn in the margin of a book, not a dashboard widget.",
      best: "Humanities, long-form reading, thesis and archive work.",
      paletteNote: "Warm parchment, deep teal-green, oxblood and brass. Deliberately low-glare for long sessions."
    },
    lumen: {
      name: "Lumen",
      kicker: "Concept 02 · Lumen",
      badge: "Mainstream",
      thesis: "A clear, fast, high-trust workspace with Apple-like restraint and a calm blue signal.",
      tags: ["Airy", "Crisp hierarchy", "Smooth transitions"],
      why: "Clarity is the product. Lumen gives every scholarly object room to breathe, then uses a single blue navigation signal and a teal source signal. The result feels modern without becoming decorative or generic.",
      strengths: ["Safest mainstream first impression", "Excellent at 360 px and at 1440 px", "Motion system is easy to explain and test"],
      watch: ["Blue can feel generic without editorial details", "Needs a distinctive graph treatment to avoid SaaS sameness"],
      signature: ["Frosted masthead", "Spring route transitions", "Blue navigation signal"],
      typeTitle: "System sans, precise rhythm",
      type: "Segoe UI Variable Display for headlines; Segoe UI Variable Text for body and metadata. Tight display tracking and tabular numerals keep dense scholarly data legible.",
      motion: "140–320 ms · spring-like ease-out. Route changes use the View Transitions API where supported; focus rings and card lifts are short and reversible.",
      networkTitle: "A clear window into the graph",
      network: "Bright nodes on a faint grid, soft halos and curved edges. The graph stays legible in both themes and always has a list equivalent.",
      best: "Broad researcher audience, demo-first launch, mainstream SaaS polish.",
      paletteNote: "Porcelain, cobalt, teal and graphite. Blue is the navigation signal; teal is reserved for source and graph relationships."
    },
    atlas: {
      name: "Atlas",
      kicker: "Concept 03 · Atlas",
      badge: "Recommended",
      thesis: "A map-first research environment where the citation graph is a primary way to navigate a field.",
      tags: ["Graph-first", "Scholarly", "Distinctive"],
      why: "Atlas makes the product’s unique value visible on the first screen. The graph is not a decorative widget; it is a workspace with typed edges, a readable list and source-linked detail. Navy, parchment and copper feel like a research atlas rather than a generic dashboard.",
      strengths: ["Strongest product differentiation", "Supports real literature-review work", "Scales from a home card to a full network workspace"],
      watch: ["Graph complexity needs onboarding", "Highest build effort of the five"],
      signature: ["Graph-first home", "Typed edges + list parity", "Copper action accent"],
      typeTitle: "Editorial titles, cartographic labels",
      type: "Georgia for paper titles and section heads; Segoe UI Variable for metadata, filters and controls. Serif titles signal scholarship; compact sans labels keep the graph readable.",
      motion: "160–320 ms · ease-out. The map settles into place after a query, then stays still. Focus-plus-context dims unrelated nodes instead of moving everything.",
      networkTitle: "The graph is the workspace",
      network: "The hero surface. Typed edges, cluster labels, a mini-map and a synchronized list. Node size encodes degree within the current view, never a fabricated citation count.",
      best: "Literature reviews, power users, a differentiated launch.",
      paletteNote: "Midnight navy, parchment, copper and sage. Copper is the action accent; sage and slate carry graph relationships."
    },
    swiss: {
      name: "Swiss Index",
      kicker: "Concept 04 · Swiss Index",
      badge: "High density",
      thesis: "A precise, high-density index for researchers who want signal, not decoration.",
      tags: ["Dense", "Fast", "Modernist"],
      why: "Swiss treats the interface like a scientific index: strong rules, oversized numerals, tight grids and almost no radius. It is the fastest direction to build and the easiest to scan for power users.",
      strengths: ["Excellent for tables and journal lists", "Lowest build effort", "Strong editorial confidence"],
      watch: ["Colder first impression", "Density must collapse carefully at 360 px"],
      signature: ["Oversized numerals", "Visible grid rules", "Zero-radius controls"],
      typeTitle: "Grotesque headlines, strict grid",
      type: "Arial/Helvetica-style grotesque for headlines, with Segoe UI Variable for body. Uppercase eyebrows and oversized numerals create hierarchy without decoration.",
      motion: "90–180 ms · near-linear. Snappy state changes, no bounce, no ambient motion. The interface should feel like a well-made tool.",
      networkTitle: "An index you can see",
      network: "Geometric nodes, straight edges, monochrome context and one signal colour. The graph is precise and analytical; the list is always visible.",
      best: "Power users, journal tables, maximum information density.",
      paletteNote: "Paper white, near-black, cobalt and vermilion. Colour is a signal, never a surface treatment."
    },
    aurora: {
      name: "Aurora",
      kicker: "Concept 05 · Aurora",
      badge: "Dark-first",
      thesis: "A dark-first, spatial workspace where the network glows and reading feels focused.",
      tags: ["Dark-first", "Luminous", "Spatial"],
      why: "Aurora gives the graph a night-mode home: deep indigo surfaces, restrained aurora gradients and luminous nodes. It feels premium without turning every panel into glass. The light theme is a designed “dawn” counterpart, not an inversion.",
      strengths: ["Strong dark demo", "Graph exploration feels alive", "Premium visual memory"],
      watch: ["Dark-first can reduce long-read comfort", "Gradients must stay subtle to avoid trend fatigue"],
      signature: ["Dark-first palette", "Luminous graph", "Designed dawn light theme"],
      typeTitle: "Light sans, generous air",
      type: "Segoe UI Variable Display with light weights for headlines; Segoe UI Variable Text for body. Generous line height and wide spacing keep the dark theme calm.",
      motion: "160–380 ms · soft ease-out. Depth transitions and node fades, but no parallax and no constant movement. Reduced motion removes the glow animation entirely.",
      networkTitle: "A constellation you can read",
      network: "Luminous nodes on a deep field, gradient edges and dimmed context. The graph is the hero, but the list stays equal and accessible.",
      best: "Graph exploration, evening work, a premium dark demo.",
      paletteNote: "Ink indigo, aurora teal, violet and moon white. Gradients are atmosphere, not data encoding."
    }
  };

  const PALETTE_ROLES = [
    ["bg", "Canvas"], ["surface", "Surface"], ["ink", "Ink"], ["muted", "Muted"],
    ["brand", "Brand"], ["accent", "Accent"], ["ok", "Success"], ["warn", "Warning"],
    ["bad", "Danger"], ["focus", "Focus"]
  ];

  const TOKEN_KEYS = [
    "bg", "surface", "surface2", "ink", "muted", "line", "lineStrong",
    "brand", "brandInk", "brandSoft", "brandText", "accent", "accentText",
    "ok", "okSoft", "warn", "warnSoft", "bad", "badSoft", "info", "infoSoft",
    "focus", "headerBg", "headerInk", "headerMuted", "headerLine",
    "graph1", "graph2", "graph3", "graph4", "graph5", "graph6"
  ];

  const root = document.documentElement;
  const previewStage = document.getElementById("previewStage");
  const appFrame = document.getElementById("labPreview");
  const viewHome = document.getElementById("viewHome");
  const viewNetwork = document.getElementById("viewNetwork");
  const tabHome = document.getElementById("tabHome");
  const tabNetwork = document.getElementById("tabNetwork");
  const toast = document.getElementById("toast");
  const labStatus = document.getElementById("labStatus");
  const paletteChips = document.getElementById("paletteChips");
  const graphChips = document.getElementById("graphChips");
  const tokenDialog = document.getElementById("tokenDialog");
  const tokenText = document.getElementById("tokenText");
  const tokenClose = document.getElementById("tokenClose");

  let toastTimer = 0;

  const reducedMotion = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function store(key, value) {
    try { localStorage.setItem(key, value); } catch (_) { /* local file or privacy mode */ }
  }

  function readStore(key) {
    try { return localStorage.getItem(key); } catch (_) { return null; }
  }

  function showToast(message) {
    if (!toast) return;
    window.clearTimeout(toastTimer);
    toast.textContent = message;
    toast.classList.add("show");
    toastTimer = window.setTimeout(() => toast.classList.remove("show"), 2800);
  }

  function showTokenFallback(text) {
    if (!tokenDialog || !tokenText || typeof tokenDialog.showModal !== "function") {
      showToast("Clipboard access is unavailable. Token values are listed in themes.css.");
      return false;
    }
    tokenText.value = text;
    if (!tokenDialog.open) tokenDialog.showModal();
    tokenText.focus();
    tokenText.select();
    return true;
  }

  function setPressed(selector, attr, value) {
    document.querySelectorAll(selector).forEach((button) => {
      const active = button.getAttribute(attr) === value;
      button.setAttribute("aria-pressed", String(active));
    });
  }

  function renderPalette() {
    const styles = getComputedStyle(root);
    const value = (key) => styles.getPropertyValue("--" + key).trim();

    if (paletteChips) {
      paletteChips.replaceChildren();
      PALETTE_ROLES.forEach(([key, label]) => {
        const hex = value(key);
        if (!hex) return;
        const item = document.createElement("div");
        item.className = "swatch";
        const chip = document.createElement("i");
        chip.style.background = hex;
        const name = document.createElement("b");
        name.textContent = label;
        const code = document.createElement("code");
        code.textContent = hex.toUpperCase();
        item.append(chip, name, code);
        paletteChips.append(item);
      });
    }

    if (graphChips) {
      graphChips.replaceChildren();
      for (let i = 1; i <= 6; i += 1) {
        const hex = value("graph" + i);
        if (!hex) continue;
        const item = document.createElement("div");
        item.className = "swatch";
        const chip = document.createElement("i");
        chip.style.background = hex;
        const name = document.createElement("b");
        name.textContent = "Graph " + i;
        const code = document.createElement("code");
        code.textContent = hex.toUpperCase();
        item.append(chip, name, code);
        graphChips.append(item);
      }
    }
  }

  function fillList(element, items) {
    if (!element) return;
    element.replaceChildren();
    items.forEach((text) => {
      const li = document.createElement("li");
      li.textContent = text;
      element.append(li);
    });
  }

  function centerDirectionCard(key, instant = false) {
    const rail = document.querySelector(".dir-rail");
    const card = rail?.querySelector('[data-dir-btn="' + key + '"]');
    if (!rail || !card || rail.scrollWidth <= rail.clientWidth + 1) return;
    const railRect = rail.getBoundingClientRect();
    const cardRect = card.getBoundingClientRect();
    // Leave a small inset for the edge mask. If the card is already fully in
    // the clear area, do not move the rail and hide its neighbours.
    const inset = 16;
    if (cardRect.left >= railRect.left + inset && cardRect.right <= railRect.right - inset) return;
    const target = rail.scrollLeft + (cardRect.left - railRect.left) - (railRect.width - cardRect.width) / 2;
    rail.scrollTo({
      left: Math.max(0, target),
      behavior: instant || reducedMotion() ? "auto" : "smooth"
    });
  }

  function setDirection(key, options = {}) {
    const data = DIRECTIONS[key];
    if (!data) return;
    root.dataset.dir = key;
    setPressed("[data-dir-btn]", "data-dir-btn", key);

    const byId = (id) => document.getElementById(id);
    const setText = (id, text) => {
      const element = byId(id);
      if (element) element.textContent = text;
    };

    setText("detailKicker", data.kicker);
    setText("detailName", data.name);
    setText("detailBadge", data.badge);
    setText("detailThesis", data.thesis);
    setText("detailWhy", data.why);
    setText("detailTypeTitle", data.typeTitle);
    setText("detailType", data.type);
    setText("detailMotion", data.motion);
    setText("detailNetworkTitle", data.networkTitle);
    setText("detailNetwork", data.network);
    setText("detailBest", data.best);
    setText("paletteNote", data.paletteNote);
    setText("detailSignature", data.signature.join(" · "));

    const tags = byId("detailTags");
    if (tags) {
      tags.replaceChildren();
      data.tags.forEach((tag) => {
        const span = document.createElement("span");
        span.className = "tag";
        span.textContent = tag;
        tags.append(span);
      });
    }

    fillList(byId("detailStrengths"), data.strengths);
    fillList(byId("detailWatch"), data.watch);

    renderPalette();
    centerDirectionCard(key, Boolean(options.silent));
    store("rh_lab_direction", key);
    if (!options.silent) {
      labStatus.textContent = "Previewing " + data.name + " in " + root.dataset.theme + " theme.";
    }
  }

  function setTheme(theme, options = {}) {
    if (theme !== "light" && theme !== "dark") return;
    root.dataset.theme = theme;
    setPressed("[data-theme-btn]", "data-theme-btn", theme);
    renderPalette();
    store("rh_lab_theme", theme);
    if (!options.silent) {
      const name = DIRECTIONS[root.dataset.dir]?.name || "direction";
      labStatus.textContent = "Previewing " + name + " in " + theme + " theme.";
    }
  }

  function setViewport(viewport) {
    if (!["desktop", "tablet", "phone"].includes(viewport)) return;
    previewStage.dataset.vp = viewport;
    setPressed("[data-vp-btn]", "data-vp-btn", viewport);
    labStatus.textContent = "Preview width set to " + viewport + ".";
  }

  function applyView(view) {
    const home = view !== "network";
    viewHome.classList.toggle("is-hidden", !home);
    viewNetwork.classList.toggle("is-hidden", home);
    tabHome.setAttribute("aria-selected", String(home));
    tabNetwork.setAttribute("aria-selected", String(!home));
    tabHome.tabIndex = home ? 0 : -1;
    tabNetwork.tabIndex = home ? -1 : 0;

    const navHome = document.getElementById("previewNavHome");
    const navLiterature = document.getElementById("previewNavLiterature");
    if (navHome && navLiterature) {
      navHome.classList.toggle("is-active", home);
      navLiterature.classList.toggle("is-active", !home);
      if (home) navHome.setAttribute("aria-current", "page"); else navHome.removeAttribute("aria-current");
      if (!home) navLiterature.setAttribute("aria-current", "page"); else navLiterature.removeAttribute("aria-current");
    }
  }

  function animateView(view, animate) {
    if (!animate || reducedMotion()) return;
    view.classList.remove("is-entering");
    void view.offsetWidth;
    view.classList.add("is-entering");
    window.setTimeout(() => view.classList.remove("is-entering"), 600);
  }

  function setView(view, options = {}) {
    const next = view === "network" ? "network" : "home";
    // Apply state synchronously. A deferred animation callback must never be
    // able to leave the tab and the visible panel out of sync.
    applyView(next);
    animateView(next === "network" ? viewNetwork : viewHome, options.animate !== false);
    labStatus.textContent = next === "network" ? "Showing the literature network concept." : "Showing the Research Home concept.";
  }

  function replayMotion() {
    if (!appFrame) return;
    appFrame.classList.remove("is-replaying");
    void appFrame.offsetWidth;
    appFrame.classList.add("is-replaying");
    window.setTimeout(() => appFrame.classList.remove("is-replaying"), 1150);
    showToast("Replaying the concept transition.");
  }

  async function copyTokens() {
    const styles = getComputedStyle(root);
    const lines = [":root[data-dir=\"" + root.dataset.dir + "\"][data-theme=\"" + root.dataset.theme + "\"]{"];
    TOKEN_KEYS.forEach((key) => {
      const value = styles.getPropertyValue("--" + key).trim();
      if (value) lines.push("  --" + key + ":" + value + ";");
    });
    lines.push("}");
    const text = lines.join("\n");
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(text);
      } else {
        const area = document.createElement("textarea");
        area.value = text;
        area.setAttribute("readonly", "");
        area.style.position = "fixed";
        area.style.left = "-9999px";
        document.body.append(area);
        area.select();
        const copied = document.execCommand("copy");
        area.remove();
        if (!copied) throw new Error("copy command was rejected");
      }
      showToast("Current colour tokens copied to the clipboard.");
    } catch (_) {
      if (showTokenFallback(text)) {
        showToast("Clipboard is blocked. Select and copy the tokens from the panel.");
      }
    }
  }

  function scrollToPreview() {
    previewStage.scrollIntoView({ behavior: reducedMotion() ? "auto" : "smooth", block: "start" });
  }

  function pickDirection(key) {
    setDirection(key);
    setView("home", { animate: false });
    scrollToPreview();
  }

  document.querySelectorAll("[data-dir-btn]").forEach((button) => {
    button.addEventListener("click", () => setDirection(button.dataset.dirBtn));
  });

  document.querySelectorAll("[data-theme-btn]").forEach((button) => {
    button.addEventListener("click", () => setTheme(button.dataset.themeBtn));
  });

  document.querySelectorAll("[data-vp-btn]").forEach((button) => {
    button.addEventListener("click", () => setViewport(button.dataset.vpBtn));
  });

  document.querySelectorAll("[data-view-btn]").forEach((button) => {
    button.addEventListener("click", () => setView(button.dataset.viewBtn));
  });

  document.querySelectorAll("[data-pick]").forEach((button) => {
    button.addEventListener("click", () => pickDirection(button.dataset.pick));
  });

  document.querySelectorAll("[data-view-link]").forEach((button) => {
    button.addEventListener("click", () => setView(button.dataset.viewLink));
  });

  document.querySelectorAll("[data-chip]").forEach((button) => {
    button.addEventListener("click", () => {
      const next = button.getAttribute("aria-pressed") !== "true";
      button.setAttribute("aria-pressed", String(next));
      button.classList.toggle("is-on", next);
    });
  });

  document.querySelectorAll("[data-demo-action]").forEach((element) => {
    element.addEventListener("click", (event) => {
      event.preventDefault();
      showToast(element.dataset.demoAction || "This action is not wired in the concept lab.");
    });
  });

  const motionBtn = document.getElementById("motionBtn");
  const motionBtn2 = document.getElementById("motionBtn2");
  if (motionBtn) motionBtn.addEventListener("click", replayMotion);
  if (motionBtn2) motionBtn2.addEventListener("click", replayMotion);

  const copyBtn = document.getElementById("copyBtn");
  if (copyBtn) copyBtn.addEventListener("click", copyTokens);
  if (tokenClose && tokenDialog) tokenClose.addEventListener("click", () => tokenDialog.close());
  if (tokenDialog) {
    tokenDialog.addEventListener("click", (event) => {
      if (event.target === tokenDialog) tokenDialog.close();
    });
  }

  [tabHome, tabNetwork].forEach((tab) => {
    tab.addEventListener("keydown", (event) => {
      if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
      event.preventDefault();
      const next = event.key === "ArrowRight" || event.key === "End" ? "network" : "home";
      setView(next);
      (next === "network" ? tabNetwork : tabHome).focus();
    });
  });

  window.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      toast?.classList.remove("show");
    }
  });

  const storedDirection = readStore("rh_lab_direction");
  const storedTheme = readStore("rh_lab_theme");
  const initialDirection = DIRECTIONS[storedDirection] ? storedDirection : "atlas";
  const initialTheme = storedTheme === "dark" || storedTheme === "light" ? storedTheme : "light";

  root.dataset.dir = initialDirection;
  root.dataset.theme = initialTheme;
  setPressed("[data-dir-btn]", "data-dir-btn", initialDirection);
  setPressed("[data-theme-btn]", "data-theme-btn", initialTheme);
  setPressed("[data-vp-btn]", "data-vp-btn", "desktop");
  setView("home", { animate: false });
  setDirection(initialDirection, { silent: true });
  setTheme(initialTheme, { silent: true });
  labStatus.textContent = "Design lab ready. Previewing " + DIRECTIONS[initialDirection].name + ".";
})();
