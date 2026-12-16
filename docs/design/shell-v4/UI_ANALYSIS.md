# Researca UI Deep Research — New Interface Patterns (2026)

**Status:** research complete  
**Purpose:** Evidence base for the shell v4 design concept  
**Method:** Web research into live research-platform UIs and 2026 dashboard patterns; no screenshots claimed unless inspected via OpenCode preview  

---

## 1. Reference products studied

| Product | Core job | UI patterns relevant to Researca | Source |
|---|---|---|---|
| **Elicit** | Systematic review, screening, data extraction | Protocol page with all steps configured before anything runs; research-question-driven search; screening table with per-criterion scores and exclusion reasons; data extraction table backed by quotes/figures; sentence-level citations on every claim; PRISMA-auditable decisions | elicit.com (fetched), support.elicit.com |
| **SciSpace** | Literature review, chat-with-PDF, AI Writer | Search + read + extract + write in one workspace; side-by-side PDF reader + explanation panel; citation generator; library folders; Deep Review draft | scispace.com/help |
| **Connected Papers** | Visual literature discovery | Force-directed similarity graph (not citation tree); node size = citations, node colour = publication year, edge strength = similarity; Prior works / Derivative works side panels; List view as alternative to graph; "my graphs" library | connectedpapers.com, ETH/HKUST library guides |
| **Semantic Scholar** | Semantic paper search | 138M+ paper corpus; semantic + keyword search; relevance + citation sorting; paper detail with TL;DR and citations | elicit.com sources page |
| **Are.na** (reference) | Visual research / channel-based | Channel-based organization, visual bookmarking, collaborative research, minimal chrome | design knowledge |
| **Linear** | Issue/project tracking | Collapsible sidebar (k shortcut), Cmd+K command palette, dense but hierarchical, quiet chrome, one accent, keyboard-first | thekitbase.app/dashboard-trends-2026 |
| **Vercel / Stripe dashboard** | SaaS control panel | Hideable/resizable sidebar, floating bottom bar on mobile, stratified layout (status → trends → actions), one accent colour | thekitbase.app/dashboard-trends-2026 |
| **Are.na / Notion** (reference) | Workspace / knowledge | Workspace switcher at rail top, collapsible groups, bottom-pinned utility | saglitz.com/web-dashboards |

---

## 2. Research-platform UI patterns (borrow vs. reject)

### Borrow

| Pattern | Why it fits Researca | Where it applies |
|---|---|---|
| **Protocol-first setup** (Elicit) | Configure the review/search before anything runs; honest about scope | Literature & intelligence, Systematic Review (future) |
| **Screening table with per-criterion scores** (Elicit) | Researchers need to compare many papers on the same fields, not one card at a time | Feed / portfolio list views |
| **Quote/figure-backed extraction** (Elicit, SciSpace) | Every AI-assisted claim must be traceable to source; no invented citations | Read & extract split canvas |
| **Similarity graph, not citation tree** (Connected Papers) | Related papers that never cite each other still cluster; surface area for discovery | Literature & intelligence (future graph tab) |
| **List view as graph alternative** (Connected Papers) | Not every researcher wants a graph; list is the accessible default | Feed toggle between list / spatial |
| **Collapsible sidebar + Cmd+K** (Linear, Vercel) | Navigation always one action away but doesn't own the screen; power users navigate by keyboard | Shell rail + command palette (Phase 2) |
| **Stratified layout** (dashboard patterns) | Status at top, explanation in middle, actions at bottom — respects F-shaped reading | Page header → feed → right rail |
| **Progressive disclosure over bento grids** (uxmagic 2026) | Equal-weight cards destroy hierarchy; show overview first, evidence on demand | Feed rows with abstract disclosure, not card grid |
| **High-density expert interface** (uxmagic 2026) | Researchers need compact tables, side-by-side comparison, persistent filters, keyboard access | Portfolio and papers tables |

### Reject

| Pattern | Why reject |
|---|---|
| KPI tiles / metric strips above feed | Violates "feed is the page"; creates dashboard feel, not research environment |
| Rounded shadowed cards as default row | Current `style.css:1548–1554` defect; hides hierarchy, wastes space |
| Bento grids of equal modules | Destroys information hierarchy; users scan everything |
| Forced dark mode / half-theme | Dark theme must be complete or absent (reading lamp, not pure black) |
| Developer links in shipped menu (`127.0.0.1:8501`) | Leaks local infrastructure; dead on deployed hosts |
| Fake users / revenue / analytics / papers | Violates AGENTS.md honesty rule |
| Web fonts / external requests / build steps | Violates zero-cost, stdlib-first, privacy rules |

---

## 3. Design research evidence — exploratory search

**Design Principles for Exploratory Search Interfaces** (SIGIR 2025, Hoeber) — five principles:

1. Lightweight additions to default search (don't replace the search box)
2. Visual features that are scrutable (user can see why a result ranks)
3. Make additions interactive
4. Persist interactive selections beyond the current session
5. Support query re-formulation and result examination

**Application to Researca:**
- Keep the global search box prominent in the masthead (lightweight addition)
- Show provenance per paper (source, retrieval time, relevance signal) — scrutable visual features
- Filters and saved terms persist in `localStorage`/server per user
- Filters reshape results immediately (interactive)

**Garden of Papers** (UIST 2025) — sketch-based node-link canvas for literature review; users accumulate thoughts on paper nodes and restructure diagrams progressively. Application: future "spatial" tab for Literature & intelligence, but only as an optional view behind the list default.

---

## 4. Shell design constraints from AGENTS.md

| Constraint | Design consequence |
|---|---|
| Zero cost, free tiers only | No paid design tools, no external font services, no native dependencies |
| Stdlib-first Python; no numpy/pandas | UI rendered by vanilla JS + CSS; no build step |
| 8 GB RAM, one job at a time | No heavy design toolchain; edit `style.css`/`index.html`/`app.js` directly |
| Honesty over completeness | Empty states show "unknown"/"unavailable", never invented data |
| Privacy | Documents/manuscripts never leave machine; only DOIs/ISSNs/public identifiers to Crossref/OpenAlex/DOAJ/ORCID |
| Loopback only until deployment | `127.0.0.1` links removed from shipped shell |
| Codex excluded | All code written/reviewed by OpenCode agents only |
| Per-user scoping via `user_id` | Rail groups and feed are per-authenticated-user |
| CSRF double-submit on state-changing calls | Command palette actions and rail transitions respect CSRF |

---

## 5. Recommended visual direction — "Quiet ink"

A single warm editorial palette (paper `#F7F3EC`, tide `#0E2A38`, teal `#0E6B64`, copper `#A65C3B`), serif display for editorial roles, sans UI for controls, no cards/shadows on page content, collapsible tide rail, stratified page layout, keyboard-first (`/` search, `Cmd+K` Phase 2).

Full token system, component grammar, state table, responsive matrix, and phased plan are in `docs/design/shell-v4/DESIGN_CONCEPT.md`.

---

## 6. Limitations

- No live site screenshots were inspected via OpenCode browser (the design subagent hit its provider usage limit before completing research). Reference patterns are cited from public documentation and help centers, not from browse evidence.
- If you want visual evidence (screenshots of Elicit, Connected Papers, Linear dashboards), this research needs re-running in an environment with provider access.
- No application code was changed; this is research + design concept only.
