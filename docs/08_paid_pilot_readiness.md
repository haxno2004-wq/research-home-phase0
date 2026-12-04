# Research Hub paid pilot — readiness plan (2026-12-04)

Status: **planning only**. No price is set, no customer or contract exists, no
billing is built and no money has been spent. This is not legal, tax or financial
advice.

## 1. Decision

The owner chose the **Research Hub paid pilot / onboarding service** as the first
revenue track after the free invite-only beta. It is a fixed-scope service around
the product — onboarding, training and support — not a promise of research
outcomes and not a software licence.

The free beta must prove the workflow first. Only then should the owner offer a
paid pilot.

## 2. What is sold

- Onboarding and setup for **1–3 research groups/labs** (about 5–20 users total).
- Training on the real workflow: papers, DOI verification, journal
  recommendations, Literature & Integrity, comparison/originality, submission
  packs and data export.
- A fixed support window (for example 4–8 weeks; the owner decides).
- Admin setup: invites, roles, first administrator, backup/restore orientation.
- A short feedback/close-out session. No invented usage analytics.

No in-app billing is needed for the first pilot. Invoice manually.

## 3. What is not sold

- No guarantee of journal acceptance, citation counts, plagiarism verdicts,
  AI-detection results or publication outcomes.
- No fabricated metrics, ghostwriting, AI humanizer or automatic journal
  submission.
- No sale or external transmission of user manuscripts; documents stay on the
  hosted instance and remain exportable/deletable.
- No ORCID import in paid mode unless the licence question is resolved.
- No institutional SSO, email infrastructure, team workspaces or custom
  development in the first pilot.

## 4. Preconditions before accepting money

1. **Free beta evidence:** at least 3 researchers complete the core workflow; no
   P1 incident in the final 72 hours; backups verified.
2. **Production restore drill:** one real restore from a real archive on the
   host, matching live counts. The local rehearsal is not enough.
3. **Privacy notice and pilot terms:** drafted, owner/legal reviewed, with
   consent, data processing, retention, export and deletion clear.
4. **ORCID gate:** disable ORCID import in paid mode, or obtain written
   permission/licence. A paid pilot is commercial use; the public API terms are
   non-commercial. This is a hard gate.
5. **Support capacity:** the owner can cover the response window and escalation
   path. Do not sell support that cannot be delivered.
6. **Invoice and tax:** a simple invoice template and the tax treatment reviewed
   by the owner/CA. No tax advice is given here.
7. **Price:** set by the owner from real costs and value. Do not copy an invented
   market rate.
8. **Refund/cancellation and data deletion:** stated in the pilot terms.
9. **Monitoring and contact:** `/healthz` monitored; a support contact is
   visible; an incident procedure exists.

## 5. Pilot shape (proposal — owner decides)

| Item | Proposal |
|---|---|
| Cohort | 1–3 labs, 5–20 users |
| Duration | 4–8 weeks |
| Included | Admin setup, invite management, two training sessions, weekly check-in, business-hours support, close-out feedback |
| Success measures | Users complete sign-in → paper → DOI verify → journal recommendation → literature/integrity → submission pack → export; no P1; honest feedback |
| Excluded | Custom development, SSO, email infrastructure, manuscript writing/editing, journal submission, guaranteed outcomes |

## 6. Pricing and invoicing (zero-spend until first payment)

- Use one fixed pilot fee, or a fixed setup fee plus a fixed support fee. The
  **owner sets the amount** after the free beta and before any quote is sent.
- Do not publish a price or promise a discount until the terms are ready.
- Invoice manually; use a payment method the owner controls. Do not add a
  payment processor or billing code for the first pilot.
- Track received income and expenses in a simple ledger. Branding spend is
  released only from received funds, with owner approval.
- No paid tools are required to prepare or run the first pilot.

## 7. ORCID gate (hard)

ORCID's Public API licence is **non-commercial** and prohibits continuous
polling. The free invite-only beta keeps the integration user-triggered and
non-commercial. A paid pilot is commercial.

Before accepting payment, choose one:

1. **Disable ORCID import in paid mode** (recommended for the first pilot) and
   show an honest "not available in the paid pilot" message; or
2. obtain written permission/licence from ORCID and record it.

Do not run a paid pilot with ORCID import enabled on the current terms.

**Implemented guard (2026-12-04):** `RH_PAID_MODE=1` refuses the import endpoint
before consent or any network call (HTTP 403), reports the reason in the
portfolio payload and disables the Portfolio button. It is covered by tests. The
flag enforces the safe default; it does not resolve the licence question, which
the owner still decides before the first paid pilot.

## 8. Readiness checklist

| Item | Owner | Status |
|---|---|---|
| Free beta evidence (3+ users, no P1) | owner + opencode | Pending beta |
| Production restore drill | opencode | Pending host |
| Privacy notice + pilot terms | opencode draft + owner/legal review | Drafts ready in `docs/pilot/`; review pending |
| ORCID paid-mode decision/flag | opencode + owner | Flag done and tested; licence decision pending |
| Support window and capacity | owner | Not decided |
| Invoice template and tax review | owner/CA | Template drafted; review pending |
| Pilot price | owner | Not set |
| Refund/cancellation + deletion terms | owner/legal | Outlined; review pending |
| Monitoring and support contact | opencode | Pending host |
| Pilot agreement outline | opencode | Drafted in `docs/pilot/`; legal review pending |
| Onboarding guide + feedback form | opencode | Drafted in `docs/pilot/` |

## 9. Next zero-spend actions

1. Owner/legal review of the drafts in `docs/pilot/` and the ORCID position.
2. Owner sets the pilot price, support window, refund/cancellation policy and
   tax treatment after the free-beta evidence exists.
3. Complete the beta evidence and the production restore drill (gates 1–2).
4. Only then offer the pilot, using the signed agreement and privacy notice.

Do **not** build billing, SSO, team workspaces or a payment processor for the
first pilot.

## 10. Limits

- No customer, contract, price or revenue exists.
- The free beta is not deployed; the production restore drill has not run.
- The ORCID paid-mode guard is implemented and tested, but the commercial
  licence decision and legal review remain open.
- The drafts in `docs/pilot/` are not legal, tax or financial advice.
- This plan does not create legal, tax or financial obligations.
- No money has been spent, and none should be spent before the revenue gate.

Prepared by opencode on 2026-12-04.
