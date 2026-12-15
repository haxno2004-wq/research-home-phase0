# Skills Audit — Research Home Phase 0

**Phase:** 0 (audit only)
**Worktrees:** `D:\OPEN\research-home-phase0`, `D:\OPEN\research-home-freebuff`
**Date:** 2026-12-09
**Status:** findings and proposals; **no skill has been installed or modified in the research worktrees**

---

## 1. Why this audit exists

The homepage work needs four capabilities beyond general coding:

1. a distinctive editorial visual direction that does not read as generated;
2. a rigorous UI/accessibility review against WCAG 2.2 AA;
3. a privacy and access-control review of the feed contract;
4. visual verification at 360, 768, 1024 and 1440 px.

This audit records which of those capabilities actually exist, where they live, whether this session can discover them, and what is missing. It distinguishes **installed**, **present but undiscoverable**, **available as a delegation channel**, and **proposed but not installed**.

---

## 2. What is available in this session

### 2.1 Global OpenCode skills

Verified in `C:\Users\HAXNO\.config\opencode\skills`:

`agents-sdk`, `cloudflare`, `cloudflare-email-service`, `cloudflare-one`, `cloudflare-one-migrations`, `durable-objects`, `sandbox-migrate-to-next`, `sandbox-next`, `sandbox-stable`, `turnstile-spin`, `web-perf`, `workers-best-practices`, `wrangler`.

Also verified in `C:\Users\HAXNO\.agents\skills`:

`developing-with-streamlit`, `find-skills`.

The session also exposes built-in/global skills including `browser`, `opencode`, `report` and the Cloudflare set. Their on-disk location was not separately verified for `browser`, `opencode` and `report`, so they are listed as session-visible, not as confirmed files.

**Relevance to this phase:**

| Skill | Relevance | Use now? |
|---|---|---|
| `web-perf` | Core Web Vitals, LCP/INP/CLS, render-blocking, caching | Not yet — requires a running app and browser session. Phase 3. |
| `browser` | Open pages, read DOM, screenshots, console/network logs | Required for any rendered audit. Blocked: no DB/`.venv` in the worktrees. |
| `find-skills` | Discover installable skills | Used conceptually; no suitable design/a11y skill surfaced. |
| Cloudflare / Streamlit / sandbox skills | Unrelated platform work | No. |

There is **no global skill for research-product UI, academic editorial design, accessibility auditing, or visual regression**.

### 2.2 Vetted project skills (Command Center)

Verified in `D:\OPEN\HAXNO_AI_Command_Center\.agents\skills` and pinned in `skills-lock.json`:

| Skill | Source | Pinned commit | Relevance here |
|---|---|---|---|
| `frontend-design` | `anthropics/skills` (Apache-2.0) | `e4bb5d9` | High — visual direction |
| `web-design-guidelines` | `vercel-labs/agent-skills` | `5a37a63` | High — UI/a11y review |
| `web-security-review` | `OWASP/secure-agent-playbook` (CC-BY-4.0) | `65d4efd` | High — feed privacy/authz review |
| `writing-plans`, `executing-plans`, `subagent-driven-development`, `dispatching-parallel-agents`, `verification-before-completion`, `requesting-code-review`, `systematic-debugging` | `obra/superpowers` | `22f0b46` | Medium — delivery discipline |

The design and security skills are text-only instructions. `frontend-design` is Apache-2.0. `web-security-review` declares CC-BY-4.0 and has two vendored OWASP references with recorded SHA-256 hashes in `VENDORED.md`. `web-design-guidelines` pins its bundled guideline snapshot to upstream commit `434b7f9` with a SHA-256 in `SKILL.md`.

### 2.3 The discovery-path problem

Neither research worktree contains a skill directory:

```
D:\OPEN\research-home-phase0\.agents          -> False
D:\OPEN\research-home-phase0\.opencode        -> False
D:\OPEN\research-home-freebuff\.agents        -> False
D:\OPEN\research-home-freebuff\.opencode      -> False
```

The Command Center skills are project-scoped to `D:\OPEN\HAXNO_AI_Command_Center`. OpenCode discovers project skills from the working directory’s `.opencode/skills` and `.agents/skills`, not from a sibling repository. This session’s working directory is `C:\Users\HAXNO\Documents\Default Project`, so the vetted skills are **not available to this session** even though they exist on disk.

**Consequence:** Phase 0 was produced without loading `frontend-design`, `web-design-guidelines` or `web-security-review` as skills. Their principles were applied by reading the repos and the published guidance directly, but that is not the same as invoking the skill. Phase 1 must fix discovery before claiming skill-assisted review.

**Recommendation:** install/copy the three vetted skills into the implementation worktree’s `.agents/skills/` (project-scoped) and record the same pinned commits/hashes. Do not copy them into the phase0 docs worktree unless the owner wants the docs reviewed with them too.

---

## 3. Freebuff as a delegation channel (not a skill)

Freebuff is an external interactive CLI agent, not an agent skill. It can read a repository and write files through its own tool calls. There is no direct MCP/API tool for it; the desktop orchestrator at `127.0.0.1:52533` returns `401` on `/api/health`, so it is not callable without its auth.

Delegation works through `D:\OPEN\HAXNO_AI_Command_Center\scripts\freebuff_driver.py`, which:

- launches the interactive CLI in a given `--cwd`;
- sends one prompt or prompt file;
- waits for Freebuff’s own completion signal;
- writes a raw terminal transcript;
- enforces a timeout (1800 s for the retry).

**Capabilities observed:** it opened the repo, read files, and produced terminal activity consistent with a code review. In an earlier v2 session it successfully wrote files through tool calls.

**Limits and risks:**

| Limit | Consequence |
|---|---|
| Provider connection failures | The first Phase 0 run failed after 6+ minutes with `A connection-level error occurred while requesting or reading the provider response`; it wrote no review file and left `git status` clean. |
| Long-context fragility | The failure occurred on the full brief; the retry reduces read ranges and caps the deliverable at 500 lines. |
| Write restriction is prompt-level only | “Write only `.handoff/FREEBUFF_REVIEW.md`” is not sandbox-enforced. Verify `git status` and the diff before accepting anything. |
| No guaranteed rendering | The worktrees have no database or `.venv`; Freebuff cannot be assumed to have run the app or taken screenshots. Any such claim must be checked. |
| No structured API | One prompt per run; no streaming result object; completion is inferred from its own logs. |

**Final status:** the reduced-scope retry wrote a complete review (414 lines) at `D:\OPEN\research-home-freebuff\.handoff\FREEBUFF_REVIEW.md`, then the CLI session ended. The review is preserved with a SHA-256 in `FREEBUFF_REVIEW.md` and `evidence/`, and its central finding was verified. It is an independent design cross-check, not a skill result; no skill claim depends on it.

---

## 4. Coverage matrix

| Capability needed | Available now | Discoverable in this workspace | Verdict |
|---|---|---|---|
| Distinctive visual direction | `frontend-design` (Command Center) | No | **Present, undiscoverable** |
| UI/interaction/accessibility review | `web-design-guidelines` (Command Center) | No | **Present, undiscoverable** |
| OWASP/privacy/authz review | `web-security-review` (Command Center) | No | **Present, undiscoverable** |
| Plan → execute → verify workflow | Superpowers set (Command Center) | No | **Present, undiscoverable** |
| Performance audit | `web-perf` (global) | Yes | **Available, needs running app** |
| Browser screenshots / DOM inspection | `browser` (session) | Yes | **Available, needs running app** |
| Research-domain editorial rules | None | — | **Missing** |
| Responsive accessibility checklist | None specific | — | **Missing as a repeatable procedure** |
| Visual regression baselines | None | — | **Missing** |
| Feed privacy contract review | Generic OWASP only | — | **Partially covered** |
| Independent design review | Freebuff CLI | Via driver only | **Unreliable; see §3** |

---

## 5. Proposed repo-specific skills

These are proposals. **None is installed.** Each should be text-only, read-only by default, with no network calls and no executable helper scripts in its first version.

### 5.1 `research-home-design`

**Purpose:** encode the domain rules that generic frontend skills do not know.

**Trigger:** “design/review the research home feed”, “publication row”, “feed metadata”, “research UI”, “academic editorial”.

**Contents:**

- Feed row anatomy: provenance kicker → title → authors → venue/date → abstract disclosure → actions → provenance line.
- Metadata honesty: no invented DOI, author, venue, date, citation count, ranking, impact factor, acceptance rate or “peer-reviewed” claim; label OpenAlex citation counts and retrieval dates; distinguish provider-empty from no-match.
- Privacy presentation: never render a private manuscript or restricted collaboration item unless the payload is membership-scoped; no client-side filtering of private data.
- Action rules: every visible action works or is marked unavailable with a reason; no dead primary buttons.
- Typography and colour roles from `DESIGN_SYSTEM.md`, including the copper-on-paper 4.35 exception (large text/rules only).
- Anti-pattern list: KPI strips on Home, stacked rounded cards, pill metadata, gradients, glass, neon, decorative AI motifs.
- Reference files: `UI_AUDIT.md`, `HOMEPAGE_DESIGN_BRIEF.md`, `DESIGN_SYSTEM.md`, `HOMEPAGE_WIREFRAME.md`.

**Output:** `file:line` findings plus a short “keep / change / remove” verdict.

**Security:** read-only; no manuscript text leaves the machine.

### 5.2 `responsive-accessibility-review`

**Purpose:** a repeatable WCAG 2.2 AA and responsive pass, not a taste review.

**Trigger:** “accessibility review”, “responsive check”, “keyboard check”, “contrast check”, before any UI merge.

**Procedure:**

1. Render at 360, 768, 1024 and 1440 px; capture full-page screenshots.
2. Keyboard-only pass: tab order, focus visibility, focus not obscured by the sticky header, drawer/modal focus trap and restore, `Esc` behaviour.
3. Contrast: text ≥4.5:1, large text ≥3:1, control boundaries and focus rings ≥3:1; record the exact hex pair and ratio.
4. Reflow at 320 px and 200%/400% zoom; no horizontal scroll, no clipped labels.
5. Target size: ≥24×24 CSS px; 44×44 for primary mobile actions.
6. Semantics: one `h1`, landmarks, `aria-current`, `aria-expanded`, `aria-busy`, `role="status"` for save/follow/refresh.
7. Reduced motion: no transitions/progress animation when requested.
8. States: loading, empty, error, stale, refreshing, disabled.

**Output:** severity-ranked findings with `file:line`, screenshot path, viewport and measured value. No “looks fine” verdicts.

**Dependency:** a running app with a seeded account. If unavailable, the skill must report “not rendered” rather than infer.

### 5.3 `visual-regression-review`

**Purpose:** prevent the homepage from drifting after approval.

**Procedure:**

- Capture baseline screenshots at the four viewports for: default feed, Following tab, loading, empty, error/stale, Cite modal, nav drawer, mobile context sheet.
- Store baselines under `.handoff/visual-baselines/` or a dedicated artifact directory, not in shipped assets.
- On change, recapture and compare; report changed regions and pixel/percentage deltas.
- Require an explicit approval note for intentional changes.
- Never commit screenshots containing private manuscripts, real account data or API keys.

**Limit:** no baseline exists yet. The first accepted Phase 2 build creates them.

### 5.4 Optional later: `feed-contract-guard`

Not proposed for immediate authoring. If feed personalisation or collaboration activity grows, a contract test skill should assert: membership scoping, field allow-lists, no private titles in public payloads, cache/cooldown semantics, and honest empty/error envelopes. Until then, `web-security-review` plus backend tests cover it.

---

## 6. Security and licensing assessment

| Item | Assessment |
|---|---|
| Skill execution model | Skills are instructions run with the agent’s permissions. Installing one is **not** a security boundary. |
| `frontend-design` | Apache-2.0; text-only; safe to vendor with `LICENSE.txt`. |
| `web-design-guidelines` | Text plus a bundled guideline snapshot pinned by SHA-256; its maintainer-only `curl` update command must not be run during reviews. |
| `web-security-review` | CC-BY-4.0; text-only; two vendored OWASP references with recorded hashes; reviews local code and must not upload manuscripts or credentials. |
| `systematic-debugging` | Audited as **MEDIUM** by Gen Agent Trust Hub because of a bash helper; do not run the helper in this Python repo. Methodology only. |
| Proposed skills | Author in-repo, text-only, no scripts, no network, read-only; review before first use. |
| Freebuff | External agent with write capability. Prompt-level scope is not enforcement. Verify `git status`, diff and file ownership after every run. |
| Supply chain | Keep `skills-lock.json` pins; never use `--bypass-audit`; re-audit on update. |

**Deliberately not installed:** broad autonomous-agent packs, unpinned skill bundles, and anything that edits global agent config or fetches remote instructions at runtime.

---

## 7. Conflict found: the chosen direction vs `frontend-design`

`frontend-design` explicitly names several traits as common generated-design tells:

- warm cream/parchment ground + high-contrast serif + terracotta/warm-clay accent;
- hairline rules, zero radius, dense newspaper columns;
- tracked-out all-caps eyebrows above headings;
- middle-dot metadata chains;
- monospace for small data labels;
- `→` appended to links.

The Reading Room brief uses a warm parchment ground, serif display, muted copper accent, hairline rules, small-caps kickers, middle-dot metadata and a mono DOI. That is close to the warned cluster.

The skill also says the client’s brief wins where it pins a direction. The owner explicitly asked for warm parchment, editorial serif, muted copper and restrained borders, so the direction stands. But Phase 1 should remove the **default** tells while keeping the brief:

1. **Keep** parchment, tide, teal and copper as roles; they are owner requirements, not defaults.
2. **Reduce all-caps eyebrows.** Use sentence-case section labels; reserve uppercase for true metadata/provenance where it aids scanning (for example `OPEN ACCESS`, `RETRACTED`), not above every heading.
3. **Remove decorative arrows** from rail links; use plain links or a chevron only where it signals navigation.
4. **Use middle dots sparingly.** Primary metadata gets a line or a typographic separator; provenance can stay compact.
5. **Reserve mono for identifiers** (DOI, ORCID, accession), never for ordinary labels.
6. **Differentiate through product-specific structure**, not pastiche: the tide contents spine, the “why this is in your feed” line tied to real personalisation, a genuine provenance line, and an unboxed ledger-like feed. A newspaper skin alone would be the cliché.

This becomes a Phase 1 design-review checkpoint. It is not a Phase 0 blocker.

---

## 8. Recommendations

1. **Install the three vetted skills project-scoped** in the implementation worktree before Phase 1: `frontend-design`, `web-design-guidelines`, `web-security-review`, with the pinned commits from `skills-lock.json`.
2. **Author the three repo-specific skills** (`research-home-design`, `responsive-accessibility-review`, `visual-regression-review`) after owner approval; keep them text-only and read-only.
3. **Do not claim skill-assisted review** until the skills are discoverable from the working directory and actually loaded.
4. **Use `web-perf` and `browser` only when the app can run** with a seeded database; otherwise report the limitation.
5. **Keep Freebuff as an independent second opinion**, not the authority; verify every artifact it writes.
6. **Resolve the frontend-design tension** in the Phase 1 high-fidelity pass using §7.

## 9. Owner decisions

1. Approve installing the three vetted skills in the research implementation worktree.
2. Approve authoring the three repo-specific skills, or defer them until Phase 2.
3. Confirm the proposed skills stay text-only/read-only (no helper scripts).
4. Accept §7 as the way to keep the owner’s parchment/serif/copper direction without shipping the generated-design cliché.

**Current status: nothing installed, nothing modified, no skill results claimed.**
