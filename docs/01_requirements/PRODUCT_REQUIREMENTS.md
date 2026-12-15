# Product Requirements

**Product:** Research Platform (Research Hub)  
**Version:** 0.10.0 (existing) → next phase  
**Status:** Draft  
**Date:** 2026-12-10

## 1. Product Vision

A professional, integrated research lifecycle platform that helps students and
researchers manage their research journey from initial idea to publication.

Research idea → Literature discovery → Literature understanding → Manuscript
writing → Research integrity → Journal selection → Journal formatting →
Submission → Publication tracking.

The platform must feel like a serious academic research platform, not a generic
AI chatbot or generic SaaS dashboard.

## 2. Guiding Principles

- **No fabricated research information.** No papers, authors, DOIs, citations,
  journal metrics, rankings, acceptance rates, or research findings may be
  invented.
- **Source attribution and provenance.** All external metadata must carry its
  source (Crossref, OpenAlex, DOAJ) and retrieval date. Unavailable information
  must be labelled "unavailable".
- **Private by default.** Unpublished manuscripts and research notes are private.
  Per-user `user_id` scoping is enforced server-side. Authorship and editing
  permissions are separate. First author/admin controls project access.
- **Similarity is not plagiarism.** Similarity scores are labelled as estimates,
  never verdicts.
- **No journal acceptance guarantees.** No acceptance probabilities or rankings
  may be presented as predictions.
- **Stdlib-first Python.** No numpy/pandas or native-binary packages.
- **Zero cost.** Free tiers only. No paid hosting, paid API, or paid dependency.

## 3. Core Product Modules

### A. Discovery Engine

| Requirement | Priority |
|---|---|
| Search research papers by title, author, DOI and keywords | P0 |
| Filter and sort results | P1 |
| Display publication metadata with source attribution | P0 |
| Save papers to a personal library | P0 |
| Organise research collections | P1 |
| Track relevant research topics | P2 |
| Link to available original sources | P0 |

### B. Literature Intelligence

| Requirement | Priority |
|---|---|
| Organise collected papers | P0 |
| Extract and structure metadata (local, no AI) | P0 |
| Build literature comparison tables | P1 |
| Organise themes and research gaps | P2 |
| Support evidence-based literature synthesis | P1 |
| Track sources for every generated claim | P0 |
| Never fabricate findings or citations | P0 |

### C. Manuscript Studio

| Requirement | Priority |
|---|---|
| Manuscript editor | P0 |
| Structured academic sections | P1 |
| Save drafts | P0 |
| Version history | P1 |
| Autosave | P2 |
| Reference management | P1 |
| Citation assistance | P2 |
| Export options | P1 |
| Collaborative editing (beta) | P3 |

### D. Journal Intelligence

| Requirement | Priority |
|---|---|
| Search journals | P0 |
| Journal scope information | P0 |
| Publisher information | P1 |
| Indexing information where verifiable | P1 |
| Submission requirements | P1 |
| Publication information | P1 |
| Source links | P0 |
| Distinguish unavailable metrics from verified metrics | P0 |
| Never invent impact factors, rankings or acceptance rates | P0 |

### E. JournalSwitch

| Requirement | Priority |
|---|---|
| Compare journal requirements | P1 |
| Compare manuscript formatting requirements | P1 |
| Prepare journal-specific formatting | P2 |
| Show formatting differences | P1 |
| Export manuscripts in supported formats | P2 |
| Never guarantee journal acceptance | P0 |

### F. Research Integrity

| Requirement | Priority |
|---|---|
| Similarity analysis architecture (local only) | P1 |
| Citation validation | P1 |
| Reference consistency | P1 |
| Research transparency | P1 |
| Source attribution | P0 |
| Duplicate content checks | P2 |
| Never claim similarity score proves plagiarism | P0 |

### G. Submission Manager

| Requirement | Priority |
|---|---|
| Submission checklist | P1 |
| Journal-specific requirements | P1 |
| Submission status tracking | P0 |
| Revision tracking | P1 |
| Important dates | P1 |
| Document organisation | P1 |

### H. Publication Tracker

| Requirement | Priority |
|---|---|
| Track submitted manuscripts | P0 |
| Track revisions | P0 |
| Track accepted manuscripts | P0 |
| Track published papers | P0 |
| Record publication details | P0 |

### I. Research Collaboration Studio

| Requirement | Priority |
|---|---|
| Private research workspaces | P1 |
| Project members | P1 |
| Roles and permissions (owner, administrator, editor, commenter, viewer) | P1 |
| Comments | P2 |
| Document versions | P2 |
| Review and approval workflow | P2 |
| Collaborative editing | P3 |
| Backend-enforced permissions | P0 |
| First author/admin controls project access | P0 |
| Authorship and editing permissions separate | P0 |

## 4. Homepage & User Experience

### For You Feed

| Requirement | Priority |
|---|---|
| Personalised research feed on homepage | P0 |
| Relevant research publications | P0 |
| Followed research topics | P1 |
| Followed researchers | P1 |
| Authorised project updates | P1 |
| Platform announcements | P2 |
| Feed items labelled by source and type | P0 |
| Not a public social network | P0 |

### Prohibited Features (beta)

- No public member directories
- No public social profiles
- No followers / follower counts
- No likes
- No public comments
- No public posting
- No public activity feeds
- No public community highlights

### Design Direction

| Element | Requirement |
|---|---|
| Typography | Sans-serif only; Manrope or equivalent for headings; Inter or equivalent for body |
| Colour | Restrained academic blue and teal |
| Hierarchy | Clear visual hierarchy |
| Responsiveness | Desktop, tablet, mobile |
| Accessibility | Accessible contrast |
| Components | Consistent components |
| Animation | Minimal unnecessary animation |
| Prohibited | Excessive gradients, neon effects, glassmorphism, oversized cards, generic AI-generated dashboard aesthetics |

## 5. Non-Functional Requirements

| Area | Requirement |
|---|---|
| Authentication | Session-based, scrypt password hashing, double-submit CSRF, invite-only registration |
| Authorization | Role-based access control, per-user `user_id` scoping server-side |
| Database | SQLite (local), PostgreSQL (production evaluation), additive migrations, foreign keys |
| Data integrity | No fabricated data, source provenance, demo data flagged |
| External sources | Crossref, OpenAlex, DOAJ; only public identifiers transmitted |
| File storage | Private storage outside web root, authenticated downloads only, 25 MB cap |
| Privacy | Documents never leave machine; only DOIs/ISSNs/public identifiers to external APIs |
| Deployment | Loopback-only in development; 127.0.0.1 behind Caddy in production |
| Testing | Unit, integration, API, database, auth, security, accessibility, regression |

## 6. Out of Scope (for now)

- Public registration (invite-only in beta)
- Journal submission automation (no live trades)
- Payments
- Google Scholar / ResearchGate scraping
- Native-binary Python packages (numpy, pandas)
- Kubernetes, Redis, unnecessary microservices
