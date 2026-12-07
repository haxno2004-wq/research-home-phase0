# Zero-spend finalization and revenue gate (2026-12-04)

Status: **operating plan**. The owner has decided to keep **Evidencefold** as the
working parent/studio name but **defer all name execution and branding spend**
until the Research Hub and the other in-hand projects are finalized and
generating revenue. Branding will be funded from project earnings, not upfront.

This document is the zero-spend path. It does not claim that any name, domain or
trademark is available, cleared or reserved.

## 1. What is frozen

- No professional trademark search and no quote requests sent.
- No domain purchase, registrar checkout, company registration or handle
  reservation.
- No logo/wordmark redesign, print work or public parent-brand announcement.
- **Evidencefold remains an internal working name only.** It is not cleared,
  purchased or reserved.
- The product stays **HAXNO Research Hub**; the app header/favicon stays on the
  in-app mark.

The prepared brief and quote pack stay on hold:

- `branding/TRADEMARK_SEARCH_BRIEF.md`
- `branding/SEARCH_QUOTE_REQUEST.md`
- `branding/SEARCH_SCOPE_EXTERNAL.md`

## 2. What is already done

- Phases 0–7, Ops Desk and Sentinel are complete; the last full suite was
  **220 passed, 1 skipped** (2026-12-04, one existing Starlette/httpx warning).
- Host-agnostic deployment templates and the runbook are ready in `deploy/`.
- **Local restore rehearsal completed 2026-12-04** using `deploy/backup.py`:
  - live-copy archive: 6 papers, 1 user, 0 uploaded documents; database
    `quick_check` `ok`; SHA-256 matched after restore;
  - synthetic-document archive: 1 test file, 66 bytes; file SHA-256 matched after
    restore; database counts matched.
  - This is a **local rehearsal**, not a production restore. No VPS, TLS
    certificate or production database exists yet.

## 3. Zero-spend beta path

The parent-brand domain is **not** needed for the invite-only product beta. Use
the existing product name and a free hostname for the 3–5 tester smoke phase:

1. **Free-tier Linux VPS** (for example Oracle Cloud Always Free; verify current
   terms, region capacity and ARM compatibility at signup), or a temporary
   **Cloudflare Tunnel** to the local PC for a short smoke phase. The tunnel
   requires the PC to stay on and is not public-grade.
2. **Free subdomain** for TLS and invite links during the smoke phase (for
   example a free dynamic-DNS name you control). Do not buy a domain yet.
3. SQLite + WAL + nightly backups on the single host; no paid database server.
4. Keep the app on `127.0.0.1:8001` behind Caddy; open only 22/80/443.
5. Create the first administrator through an SSH tunnel before exposure.

**Owner actions, all zero-cost:** create the free-tier VPS account, add the
deployment SSH public key, and create a free `OPENALEX_API_KEY` before more than
five active testers. No payment is required for these steps.

If the free tier does not hold, **do not buy a paid VPS** until project revenue
funds it. Use the tunnel or a local staging instance for validation instead.

## 4. Finalization checklist (zero-spend)

| Item | Owner | Status |
|---|---|---|
| Local backup/restore rehearsal | opencode | **Done 2026-12-04** |
| Free-tier host or tunnel smoke deployment | owner + opencode | Pending owner host/SSH key |
| Production-like restore drill on the host | opencode | Pending host |
| Security checklist pass (`deploy/README.md` §13) | opencode | Pending host; local items can be reviewed now |
| Privacy/ToS drafts for owner/legal review | opencode + owner | Drafts ready in `docs/pilot/`; review pending |
| Beta onboarding guide and feedback template | opencode | Drafted in `docs/beta/` and `docs/pilot/` |
| Launch checklist and rollback rehearsal | opencode | Checklist drafted; local rollback rehearsal passed 2026-12-07; production test pending |
| Final 360/768/1024/1440 accessibility and performance smoke | opencode | Pending staging host |
| ORCID non-commercial guard documented before revenue | opencode | `RH_PAID_MODE` guard implemented and tested; licence decision pending |
| Documentation and status sync | opencode | Ongoing |

## 5. Revenue gate

**Rule: no spend until the project earns.** Keep a simple income/expense ledger
and release branding spend only from earned funds, with the owner's approval.

**Chosen first revenue track (owner, 2026-12-04): Research Hub paid pilot /
onboarding service.** The free invite-only beta proves the workflow first; then
offer a fixed-scope paid pilot to 1–3 labs, invoiced manually, with no in-app
billing. See `docs/08_paid_pilot_readiness.md`. The ORCID non-commercial licence
is a hard gate before any paid launch.

Later options (not commitments):

1. **Digital Product Factory.** Low-cost templates, guides or checklists with
   near-zero marginal cost. Needs a real product and an audience; no fake
   reviews or income claims.
2. **Faceless Content Studio.** Content/affiliate route; slow, needs consistent
   publishing and clear disclosure. No AI-generated claims presented as fact.
3. **Income Workflows.** A way to organize the above; not a product by itself.
4. **Paper Trading Lab.** Educational paper-trading only; no live orders. Not a
   near-term revenue path.

The other modules are currently **stubs**, not finished products. They remain
later options after the Research Hub paid pilot.

## 6. Branding release gate

Only after the first revenue is received and the owner approves a budget:

1. Re-check `evidencefold.com` at a registrar (dated lead, not a reservation).
2. Commission the professional search using the prepared brief and quote pack.
3. Buy the domain only if the search returns a usable opinion, or if the owner
   explicitly approves a defensive purchase.
4. Redesign and license the wordmark; no Windows-only font in public/print use.
5. Register the company, handles and email only after the name clears.

Until then: no purchase, no filing, no announcement, no public use of
"Evidencefold" as a brand.

## 7. Honest limits

- No production deployment, TLS certificate or production restore drill exists.
- The free-tier path depends on provider terms and capacity; verify at signup.
- ORCID's Public API is non-commercial and must be reviewed, licensed or removed
  before any revenue-generating launch.
- No claim that Evidencefold is available, distinctive or registrable.
- No money has been spent, and none should be spent under this plan until the
  revenue gate is met.

Prepared by opencode on 2026-12-04. This is an operating plan, not legal or
financial advice.
