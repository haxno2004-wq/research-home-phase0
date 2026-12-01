# Competitive analysis — Google's 2026 research tools and HAXNO's position

**Status:** working document for the December 2026 invite-only beta  
**Research date:** 2026-11-28  
**Scope:** Google Deep Review, Google Research PaperOrchestra, and the HAXNO
Research Hub Atlas direction.

Primary sources:

- Google Research, *Analyzing technical documents with Deep Review*:
  <https://research.google/blog/analyzing-technical-documents-with-deep-review/>
- Deep Review product page: <https://research.google/deepreview/>
- Google Research publication page, *PaperOrchestra: A Multi-Agent Framework
  for Automated AI Research Paper Writing*:
  <https://research.google/pubs/paperorchestra-a-multi-agent-framework-for-automated-ai-research-paper-writing/>
- PaperOrchestra code: <https://github.com/google-research/paper-orchestra>
- PaperOrchestra paper: <https://arxiv.org/abs/2604.05018>

This document separates what Google has published from what HAXNO has actually
shipped. It does not treat a demo, a paper, or a roadmap item as a product.

---

## 1. Executive summary

Google shipped two different things in 2026, and they pull in opposite
directions:

1. **Deep Review** is a hosted, upload-based manuscript review service. It
   reads a PDF or plain-text document, runs an agentic review, and returns
   feedback. Google reports two free reviews per week, higher limits with a
   Gemini API key, uploads retained for one year, and no training on user
   documents. It is review-first and individual-first.
2. **PaperOrchestra** is an open-source research framework that turns
   pre-writing materials into a LaTeX manuscript, including literature
   synthesis and generated visuals, with citations grounded through APIs. It is
   generation-first and framework-first, not a hosted invite-only workspace.

Neither is a citation-network workspace. Neither is a journal-compliance
system. Neither is a lab collaboration product. Those are the gaps HAXNO can
own.

**HAXNO's thesis should not be "we generate better papers than Google."** It
should be:

> **Verified by construction.** Every citation resolves against open metadata,
> every record keeps its source and retrieval date, every graph edge is a
> reported relationship, and every generated figure is built only from the
> user's own data.

That thesis is defensible, testable, and compatible with a ₹0/month beta.

---

## 2. What Google actually shipped

### 2.1 Deep Review

| Question | What Google published | What it means for HAXNO |
|---|---|---|
| Launch | Public launch reported **2026-10-14** | The category is now mainstream; a plain "AI review" feature is not a differentiator. |
| Input | PDF or plain text | Upload-based. The manuscript leaves the researcher's machine. |
| Output | Agentic review feedback on a technical document | Feedback, not a submission workflow, journal checklist, or citation ledger. |
| Free tier | **Two document reviews per week** | Google is explicit about a limit. HAXNO must be equally explicit about free-tier limits. |
| Higher limits | Gemini API key | Not a ₹0 path for every user. HAXNO must not imply unlimited free AI. |
| Retention | Uploads stored for **one year**; not used for training | A clear policy, but still a hosted copy. HAXNO's local-only document stance is a real difference. |
| Evidence | Google reports **16,000+ manuscripts** across STOC, ICML, NeurIPS and ICLR | Strong validation for review assistance. It does not validate citation management or journal fit. |
| Pipeline | Four-stage agentic review | Review quality is the product. Provenance is not the centre of the workflow. |

**What Deep Review does not do:** it does not maintain a private literature
library, a comparison matrix, a journal-fit record, a submission checklist, a
citation network, or a team workspace. It reviews a document and returns
comments.

### 2.2 PaperOrchestra

| Question | What Google published | What it means for HAXNO |
|---|---|---|
| Venue | COLM 2026 | Research-grade framework, not a hosted consumer product. |
| Input | Pre-writing materials | The user still supplies the research substance. |
| Output | LaTeX manuscript with literature synthesis and generated visuals | Generation-first. The hard part is still verifying what the text asserts. |
| Citations | API-grounded citations | Closer to HAXNO's values than a pure language-model draft, but the output is a manuscript, not a provenance ledger. |
| Evaluation | PaperWriting-Eval200; **90–99% win rates** against autonomous baselines, human-level parity, **14–38% better overall quality** in human evaluation | Strong generation result. It is not a claim about journal acceptance or factual completeness. |
| Distribution | Open-source (`google-research/paper-orchestra`) | Researchers can run it, but model/API access and setup are not free by default. |
| Formatting | Conference-template focused | Not publisher-specific journal compliance. |
| Hosting | Not a hosted invite-only SaaS | No lab accounts, roles, invites, or shared workspace. |

**What PaperOrchestra does not do:** it does not give a lab a private,
invite-only workspace; it does not produce a journal-specific submission
checklist from stored facts; it does not maintain a citation map with typed,
provenance-stamped edges; and it does not guarantee that every generated visual
came from the user's own data.

---

## 3. The gap HAXNO can own

### 3.1 The missing workspace

Google's tools are strong at two moments:

- **before writing:** generate a manuscript (PaperOrchestra);
- **after drafting:** review a manuscript (Deep Review).

The research workflow between and around those moments is still fragmented:
finding literature, checking whether a citation is real, organising a reading
list, comparing methods, choosing a journal, formatting a submission, keeping a
lab's records consistent, and producing figures that can be reproduced.

HAXNO's opportunity is the **workspace**, not another model:

1. **Atlas citation map** — the citation graph is a first-class way to navigate
   a field, with a list equivalent and honest partial states.
2. **Journal-fit and format lab** — recommendation plus the Phase 6 submission
   checklist/export now; publisher-specific formatting guidance remains
   post-beta.
3. **Evidence-linked manuscript studio** — claims and references stay connected
   to stored metadata, not to a chat transcript.
4. **Reproducible figures** — charts generated from the user's data, with the
   data source and transformation recorded. Not decorative AI visuals.
5. **Invite-only lab collaboration** — private accounts, admin/researcher roles
   and per-user isolation shipped in Phase 7 (v0.9.6), with no public profiles,
   follower counts, likes or comments.
6. **Privacy and zero cost** — documents stay local; only a DOI, ISSN or search
   phrase leaves the machine; free tiers are labelled as free tiers.

### 3.2 What "better" means

HAXNO should not claim to beat Google on model quality. It should win on the
dimensions Google's products do not optimise for:

| Dimension | Google's centre of gravity | HAXNO's response |
|---|---|---|
| Verification | Review comments; API-grounded generation | DOI resolution, stored source + retrieval date, no fabricated fields |
| Organisation | One document or one generated manuscript | Library, comparison matrices, typed citation network, submission board |
| Journal fit | Conference templates (PaperOrchestra) | Journal recommendation plus per-journal checklist/export (Phase 6) |
| Discovery | Model-driven synthesis | OpenAlex + Crossref metadata only; no Scholar/ResearchGate scraping |
| Privacy | Hosted uploads (Deep Review) | Local documents; only identifiers or phrases transmitted |
| Cost | Free tier + API-key upsell | Free tiers only; no paid fallback; explicit limits |
| Collaboration | Individual use / open-source framework | Invite-only accounts, roles and isolation shipped (v0.9.6); no social layer |
| Figures | Generated visuals | Data-only, reproducible charts (planned, not shipped) |

---

## 4. Feature matrix

Legend: **Yes** = shipped and described in public material; **Partial** =
limited or adjacent capability; **No** = not the product's purpose; **Planned**
= HAXNO roadmap, not shipped.

| Capability | Google Deep Review | PaperOrchestra | HAXNO beta (2026-12) |
|---|---|---|---|
| Upload a manuscript for feedback | Yes | No (takes pre-writing materials) | Local extraction + writing report; not an AI peer review |
| Generate a full paper | No | Yes (LaTeX) | **No, deliberately** |
| Ground citations through an API | Not the product's focus | Yes | Yes, via OpenAlex/Crossref records stored locally |
| Keep source + retrieval date on every record | Not described | Not the output | **Yes** |
| Citation network with typed edges | No | No | **Yes, one-hop, OpenAlex-only** |
| Library, tags, notes, comparison matrix | No | No | **Yes** |
| Journal recommendation | No | No | **Yes** (keyword-overlap estimate, not acceptance prediction) |
| Per-journal submission checklist | No | No | **Yes** (Phase 6, stored facts + explicit tasks) |
| Publisher-specific formatting | No | Conference templates | **Partial** (checklist/export, not typesetting) |
| Data-only reproducible figures | No | Generated visuals | **Planned (post-beta)** |
| Invite-only lab workspace | No | No | **Yes** (Phase 7 accounts, roles and isolation; no social features) |
| Local-only manuscript storage | No (hosted uploads) | Depends on deployment | **Yes** |
| Zero-cost operating model | Free tier + API key | Open-source + model/API cost | **Yes, free tiers only** |
| Public profiles / followers / likes | No | No | **No, by policy** |

---

## 5. Beta scope

The December 2026 beta should be narrow enough to verify:

### Shipped in v0.9.4–v0.9.6

- **Evidence Desk visual system** (active since v0.9.6): mineral canvas, deep
  tide rail, teal + coral accents, system-UI controls and Cambria reading
  titles, light-first with a designed dark theme. The earlier Atlas structure,
  dark tokens and network styles remain in the stylesheet.
- **Citation Network tab** in Literature & Integrity:
  - seed paper selector;
  - stored OpenAlex references (up to 25) plus OpenAlex citing works (up to 25);
  - solid edge = the connected work cites the seed; dashed edge = the seed
    cites the connected work;
  - synchronized list, detail panel, focus/context dimming;
  - 24-hour local cache for citing works; the existing 30/provider/user/day
    OpenAlex budget is consumed only on a cache miss;
  - honest `ok` / `partial` / `empty` / `unavailable` states.

### Phase 6 — shipped (v0.9.5)

- Submission workspace inside Papers & Submissions.
- Per-journal checklist generated only from stored facts.
- Cover letter built only from stored metadata.
- Draft → approved → submitted workflow with actor and timestamp.
- Tests proving no fabricated fields.

### Phase 7 — shipped (v0.9.6)

- One-time invites, admin/researcher roles, per-user isolation, login and
  registration throttles, CSRF, security headers, audit log, export/delete.
- No public profiles, follower counts, likes, comments or posting.

### Phase 9a — next

- Deployment on the VPS once the host, domain and SSH key exist.
- TLS, backups, monitoring, and the Sentinel schedule.

### Explicit non-goals for the beta

- Full-paper generation.
- AI peer review or an AI-detection verdict.
- A plagiarism verdict; similarity remains a local estimate.
- Public social features.
- Publisher-perfect typesetting.
- Scraping Google Scholar or ResearchGate.
- Claiming unlimited free AI usage.

---

## 6. Honest limits

These limits belong in the product copy, not only in this document.

1. **The network is one hop, not the whole citation graph.** It shows stored
   references and the first 25 citing works returned by OpenAlex. It does not
   claim to be complete.
2. **OpenAlex coverage is uneven.** A work missing from OpenAlex is shown as
   "not indexed", not silently dropped or guessed. A reference without an
   OpenAlex ID stays in the list but has no graph edge.
3. **No shared-method edges yet.** A shared keyword is not a citation. If a
   method/topic relationship is added later, it must be labelled separately and
   must not use the citation edge style.
4. **Citing totals are provider totals.** OpenAlex's `cited_by_count` is not an
   independently verified citation count.
5. **Journal fit is an estimate.** The current score is lexical overlap, not an
   acceptance prediction. The Phase 6 checklist adds compliance checks, not a
   guarantee.
6. **Formatting is not typesetting.** A checklist and export can catch missing
   requirements; it cannot guarantee a publisher's production system will
   accept the file.
7. **AI is rate-limited.** Free tiers change. HAXNO must show the current limit
   and never promise unlimited use.
8. **ORCID is non-commercial.** The public API integration is beta-only until
   reviewed, licensed or removed.
9. **No hosted service yet.** The beta depends on the VPS, domain and SSH key
   that are still outstanding.

---

## 7. Positioning statement

> **Google helps you generate and review a manuscript. HAXNO helps you prove
> the record behind it.**
>
> HAXNO Research Hub is a private, invite-only scholarly workspace where every
> citation resolves against open metadata, every record keeps its source and
> retrieval date, and the citation network is a real workspace rather than a
> decorative widget. It does not write your paper for you. It makes the paper
> you write easier to verify, organise, format and defend.

---

## 8. Decision implications

1. **Do not add full-paper generation.** It is Google's strength, it invites
   fabrication, and it undermines the verification thesis.
2. **Ship the network before the figure lab.** The network is the clearest
   product difference and it uses data HAXNO already stores.
3. **Make Phase 6 journal compliance the next proof point.** Google's tools are
   conference-template oriented; publisher-specific requirements are still
   underserved.
4. **Keep every edge and metric provenance-stamped.** A beautiful graph with an
   invented edge is worse than no graph.
5. **Add figures only when they can be data-only and reproducible.** A generated
   chart that cannot be traced to a dataset is a liability in research.
6. **Keep the beta invite-only.** Collaboration is a Phase 7 feature, not a
   reason to add public social mechanics early.
