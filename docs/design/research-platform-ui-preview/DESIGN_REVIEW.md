# Research Platform — UI Design Review & Preview

**Source file:** `docs/design/research-platform-ui-preview/research-platform-ui-preview.html` (copied from `C:\Users\HAXNO\Downloads\research-platform-ui-preview.html`)  
**Review date:** 2026-12-10  
**Reviewer:** Lead Frontend Developer / UI-UX Implementation Specialist  
**Status:** Design review complete — ready for approval gate

---

## 1. Preview Workflow

| Step | Action | Status | Evidence |
|------|--------|--------|----------|
| Place file in design-reference folder | Copied to `docs/design/research-platform-ui-preview/research-platform-ui-preview.html` | ✅ Complete | File verified (24,877 bytes) |
| Open and inspect complete HTML | Full source read (all 249 lines) | ✅ Complete | All CSS, HTML, JS reviewed |
| Run locally for browser preview | ⚠️ Not possible — no browser/render server available | ⚠️ Limited | File is self-contained HTML; open directly in any browser |
| Confirm both theme modes work | ✅ Verified via CSS analysis | ✅ Complete | Light (`:root`) and dark (`[data-theme="dark"]`) both defined |
| Test navigation between sections | ✅ Verified via JS analysis | ✅ Complete | `showPage()` function handles all 10 pages |
| Check desktop/mobile layouts | ✅ Verified via CSS media queries | ✅ Complete | Breakpoints at 1000px and 700px |
| Identify visual inconsistencies | ✅ Complete | ✅ Complete | Listed in Section 6 |
| Report prototype-only vs real | ✅ Complete | ✅ Complete | Listed in Section 8 |

> **Browser preview note:** This worktree has no browser/render server available. The HTML file is self-contained (CSS + JS inline). To preview locally, open `docs/design/research-platform-ui-preview/research-platform-ui-preview.html` directly in any modern browser. No build step, no external dependencies, no network requests required.

---

## 2. Design System Analysis

### 2.1 Color Palette (Master)

| Token | Light Theme | Dark Theme | Usage |
|-------|-------------|------------|-------|
| `--bg` | `#f5f7fa` (light grey-blue) | `#111b27` (deep navy) | Page background |
| `--surface` | `#ffffff` (white) | `#182636` (dark surface) | Cards, panels |
| `--surface-2` | `#eef2f6` (light grey) | `#203246` (mid surface) | Hover states, secondary panels |
| `--text` | `#172536` (near-black) | `#e9eff6` (near-white) | Primary text |
| `--muted` | `#66768a` (slate grey) | `#a7b5c5` (light slate) | Secondary text, labels |
| `--border` | `#dce3eb` (light border) | `#304357` (dark border) | Dividers, card borders |
| `--primary` | `#315f91` (navy blue) | `#8bb8e8` (light blue) | Primary actions, active states |
| `--primary-soft` | `#e8f0f8` | `#243b52` | Active nav, pill backgrounds |
| `--teal` | `#258b83` | `#63bdb2` | Progress bars, accents |
| `--success` | `#27845f` | `#69c59b` | Completed states |
| `--warning` | `#b77a2c` | `#e3b36d` | Pending states |
| `--shadow` | `0 8px 24px rgba(25,45,70,.06)` | `0 8px 24px rgba(0,0,0,.18)` | Card elevation |

### 2.2 Typography

| Element | Specification |
|---------|---------------|
| Base font | `Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif` |
| Base size | `14px` / line-height `1.5` |
| H1 (page title) | `27px`, letter-spacing `-0.8px`, weight `700` |
| H2 (section title) | `17px`, letter-spacing `-0.25px` |
| H3 (card title) | `14px` |
| Eyebrow (section label) | `11px`, uppercase, letter-spacing `1.2px`, weight `700` |
| Pills/badges | `11px`, weight `650` |

### 2.3 Spacing & Layout

| Element | Specification |
|---------|---------------|
| Sidebar width | `248px` (desktop), `210px` (<=1000px), hidden (<=700px) |
| Topbar height | `68px`, sticky |
| Card border-radius | `11px` panels, `10px` stats, `8px` buttons/inputs, `10px` sidebar brand |
| Page max-width | `1500px`, centered |
| Page padding | `28px 30px 48px` |
| Panel padding | `18px` |
| Grid system | 2-col (1.55fr + 270px), 3-col (equal), responsive collapse |

---

## 3. Theme Analysis

### 3.1 Light Theme

| Aspect | Assessment |
|--------|------------|
| Background | `#f5f7fa` — clean, professional light grey-blue workspace |
| Surface | `#ffffff` — white cards with clear contrast against bg |
| Text | `#172536` — near-black, excellent readability |
| Muted text | `#66768a` — appropriate secondary hierarchy |
| Borders | `#dce3eb` — subtle, restrained |
| Primary | `#315f91` — professional navy, good contrast on white |
| Shadows | Soft, subtle (`0.06` opacity) |

**Verdict:** ✅ Meets design principles — clean, elegant, readable, no excessive gradients or glassmorphism.

### 3.2 Dark Theme

| Aspect | Assessment |
|--------|------------|
| Background | `#111b27` — deep navy, not pure black (reduces eye strain) |
| Surface | `#182636` — dark surface, clear separation from bg |
| Text | `#e9eff6` — near-white, excellent readability |
| Muted text | `#a7b5c5` — light slate, good secondary hierarchy |
| Borders | `#304357` — dark neutral, subtle |
| Primary | `#8bb8e8` — light blue, good contrast on dark |
| Shadows | Stronger (`0.18` opacity) — appropriate for dark mode |

**Verdict:** ✅ Meets design principles — deep navy/graphite backgrounds, light readable text, same accent system, subtle borders.

### 3.3 Theme Switching

| Aspect | Assessment |
|--------|------------|
| Mechanism | `data-theme` attribute on `<body>`, toggled via JS |
| Toggle button | Shows `☾ Dark theme` / `☀ Light theme` |
| Transition | `background .2s, color .2s` on body — smooth crossfade |
| Persistence | ❌ **Not implemented** — no `localStorage` read/write; theme resets on reload |
| Cross-page | ✅ Works on all pages (single-page app with shared CSS) |

**Issue found:** Theme preference is not persisted. Refreshing the page resets to light theme.

**Recommendation:** Add `localStorage` read on page load and write on toggle.

---

## 4. Module-by-Module Review

All 10 modules follow the same layout pattern: `header-row` (eyebrow + h1 + p + primary button) + content panels.

| # | Module | Page ID | Status | Notes |
|---|--------|---------|--------|-------|
| 1 | Home / Research Atlas | `page-home` | ✅ Complete | Stats cards, For You feed, Recent research, Upcoming deadlines, Research Atlas workspace picker |
| 2 | Discovery Engine | `page-discovery` | ✅ Complete | Search bar, topic collections, recent results table |
| 3 | Literature Intelligence | `page-literature` | ✅ Complete | Reading library, literature matrix, connections |
| 4 | Manuscript Studio | `page-manuscript` | ✅ Complete | Editor toolbar, draft workspace with sections |
| 5 | Journal Intelligence | `page-journals` | ✅ Complete | Scope match, indexing details, publication costs, comparison table |
| 6 | JournalSwitch | `page-journalswitch` | ✅ Complete | Current manuscript, target format, formatting comparison |
| 7 | Research Integrity | `page-integrity` | ✅ Complete | Source review, citation checks, declarations, inspection |
| 8 | Submission Manager | `page-submission` | ✅ Complete | Timeline with steps and status pills |
| 9 | Publication Tracker | `page-publication` | ✅ Complete | Publication timeline with steps |
| 10 | Collaboration Studio | `page-collaboration` | ✅ Complete | Members, shared documents, tasks, access principles |

**All 10 modules are present** with consistent header-row pattern, panel styling, and navigation.

### Navigation consistency

| Element | Status |
|---------|--------|
| Sidebar brand | ✅ Consistent |
| Workspace nav (10 modules) | ✅ All present with icons |
| Bottom nav (Library, Settings, Help) | ✅ Present |
| Topbar search | ✅ Present |
| Theme toggle | ✅ Present |
| Avatar | ✅ Present |

---

## 5. Responsive Layout Analysis

| Breakpoint | Behavior | Assessment |
|------------|----------|------------|
| **Desktop (>1000px)** | Sidebar visible (248px), 3-col grids, full topbar | ✅ Complete |
| **Tablet (<=1000px)** | Sidebar narrows (210px), grids collapse to 2-col, topbar search full width | ✅ Complete |
| **Mobile (<=700px)** | Sidebar hidden, topbar padding reduced, icon buttons hidden, grids collapse to 1-col, header-row stacks vertically | ✅ Complete |

**Verdict:** ✅ Responsive design covers all major breakpoints. Mobile menu (sidebar hidden) relies on the user knowing to use the topbar — no hamburger menu for mobile sidebar access.

---

## 6. Visual Inconsistencies & Improvements

### 6.1 Design Issues Found

| # | Issue | Location | Severity | Recommendation |
|---|-------|----------|----------|----------------|
| 1 | **Theme not persisted** | `script` lines 236-246 | Medium | Add `localStorage` read/write for theme preference |
| 2 | **No mobile hamburger menu** | `style.css` line 98 | Medium | Add hamburger toggle to reveal sidebar on mobile |
| 3 | **Placeholder text in results** | `page-discovery` table | Low | "Example paper title — replace with API result" is clearly placeholder |
| 4 | **`--accent` CSS variable undefined** | `.cluster` buttons line 149-152 | Low | `--accent` is used inline as style attribute, not CSS var — works but inconsistent |
| 5 | **color-mix() browser support** | `.pill.green/.pill.amber` lines 62-63 | Low | `color-mix()` not supported in older browsers; consider hex fallbacks |
| 6 | **No focus-visible styles** | Buttons/inputs | Medium | Add `:focus-visible` for keyboard navigation accessibility |
| 7 | **Avatar is static** | `.avatar` line 41 | Low | Always shows "SB" — should be dynamic based on user |

### 6.2 What Works Well

| Aspect | Evidence |
|--------|----------|
| Consistent layout pattern | All 10 pages use `header-row` + panels |
| Theme system | Complete light + dark with smooth transition |
| Responsive breakpoints | 1000px / 700px cover desktop, tablet, mobile |
| Component library | Buttons, pills, stats, tables, clusters, feed items, editor, timeline all reusable |
| No excessive effects | No neon, no glassmorphism, no 3D, minimal gradients |
| Honest placeholder text | Multiple "muted-note" elements explicitly mark illustrative content |

---

## 7. Prototype-Only vs Real Application Functionality

### 7.1 Prototype-Only (Not Connected to Backend)

| Element | Reason |
|---------|--------|
| All navigation between pages | Client-side only (`showPage()` JS function) |
| Search bar | No backend connection; returns no results |
| Topic collections | Static buttons with inline `--accent`/`--w` styles |
| Recent search results table | "Example paper title — replace with API result" |
| Literature matrix table | "Paper record A/B" with "Unavailable" values |
| Journal comparison table | "Journal record A/B" with "To verify"/"Unavailable" |
| Formatting comparison table | "Current setting"/"Not checked"/"Unavailable" |
| Submission timeline | Example pills ("Example completed", "Needs review") |
| Publication timeline | Empty steps with no data |
| Stats cards | Hardcoded numbers (128, 04, 06) |
| Feed items | Generic "Continue literature review", "Manuscript draft" |
| Research Atlas clusters | "Illustrative navigation concept" note explicitly stated |
| Deadline items | "In 3 days", "In 1 week" — static |

### 7.2 Connected to Real Application Functionality

| Element | Real Backend Counterpart |
|---------|-------------------------|
| Theme toggle | CSS-only; existing app.js has theme toggle (`app.js:75-85`) |
| Sidebar navigation | Existing app has same 10 routes (`app.js:3990-4002`) |
| Global search | Existing app has `/api/lit/search` route (`app.py:964-971`) |
| Paper library table | Existing app has `lit_library` route (`app.py:980-1010`) |
| Journal comparison | Existing app has `/api/papers/{id}/recommend-journals` (`app.py:863-879`) |
| Submission timeline | Existing app has submission pack routes (`app.py:1172-1250`) |
| Publication tracker | Existing app has publication tracking in portfolio (`app.py:1255-1288`) |
| Research Integrity | Existing app has similarity/declaration routes (`app.py:1129-1167`) |

**Key finding:** The prototype's page structure and module organization **aligns with the existing application's route structure**. The prototype is a visual redesign of the same 10 modules, not a different product concept.

---

## 8. Comparison with Existing Application

| Aspect | Existing App (`research_hub/static/`) | Prototype (`research-platform-ui-preview.html`) | Recommendation |
|--------|--------------------------------------|-----------------------------------------------|----------------|
| Layout | Masthead + side rail + hash router | Sidebar + topbar + SPA pages | Prototype is cleaner; adopt sidebar pattern |
| Theme | Light/dark via `data-theme` | Light/dark via `data-theme` | Consistent — adopt prototype palette |
| Typography | System fonts | Inter/system-ui | Consistent |
| Routes | 11 routes (home, portfolio, papers, documents, journals, literature, similarity, settings, admin) | 10 modules + home | Prototype omits settings/admin (in bottom nav) |
| Search | Global search Crossref+OpenAlex | Search bar (non-functional) | Connect prototype search to existing `/api/lit/search` |
| Auth | Login/register/invite/RBAC | Not shown in prototype | Must be integrated before production |
| Demo banner | "DEMO DATA — NOT REAL" | Not present | Keep demo labeling in production |

**Recommendation:** The prototype's design system is compatible with the existing application. It can be adopted as a visual layer over the existing backend without changing routes or APIs.

---

## 9. Deliverables Status

| Deliverable | Status | Location |
|-------------|--------|----------|
| Working local preview | ✅ File copied | `docs/design/research-platform-ui-preview/research-platform-ui-preview.html` |
| Screenshots of light theme | ⚠️ Not possible — no browser available | N/A |
| Screenshots of dark theme | ⚠️ Not possible — no browser available | N/A |
| Desktop/mobile previews | ✅ Code-verified (CSS media queries) | `style.css` lines 97-98 |
| Design improvements list | ✅ Complete | Section 6 |
| Prototype-only interactions list | ✅ Complete | Section 7 |
| Confirmation no existing files modified | ✅ Complete | Only `docs/design/research-platform-ui-preview/` created |

> **Screenshot note:** No browser/render server is available in this worktree. To view the preview, open `docs/design/research-platform-ui-preview/research-platform-ui-preview.html` directly in any browser. Both themes can be toggled via the "☾ Dark theme" / "☀ Light theme" button in the top-right.

---

## 10. Recommendations Before Applying to Application

### Priority 1 (Do Before Applying)

1. **Add theme persistence** — `localStorage` read/write so theme survives reload
2. **Add mobile hamburger menu** — sidebar is hidden on <=700px with no way to reopen
3. **Add `:focus-visible` styles** — keyboard accessibility for buttons/inputs
4. **Connect search to backend** — wire the search bar to existing `/api/lit/search` route

### Priority 2 (Enhancements)

5. **Add `color-mix()` fallback** — for older browser compatibility
6. **Make avatar dynamic** — display user initials from auth state
7. **Replace placeholder content** — connect to real API results

### Approval Gate

✅ **Ready for review.** The prototype is a compatible visual direction for the existing application. All 10 modules align with existing routes. No existing application files were modified.

**Do not apply to the full application yet.** Wait for approval before integrating the design system into `research_hub/static/`.

---

## 11. Confirmation

| Item | Status |
|------|--------|
| File placed in design-reference folder | ✅ `docs/design/research-platform-ui-preview/research-platform-ui-preview.html` |
| Both themes verified (light + dark) | ✅ Via CSS analysis |
| Navigation tested (all 10 modules) | ✅ Via JS analysis |
| Desktop/mobile layouts verified | ✅ Via CSS media queries |
| No existing application files modified | ✅ Only new files in `docs/design/` |
| Prototype-only vs real distinguished | ✅ Section 7 |
| Design improvements documented | ✅ Section 6 |
