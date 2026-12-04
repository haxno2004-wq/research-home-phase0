# Research Hub paid-pilot readiness pack

Status: **drafts for owner/legal review — not legal, tax or financial advice.**
No price is set, no customer or contract exists and no money has been spent.

This folder holds the paperwork that must exist before a paid pilot can be
offered. Every file is a draft with bracketed placeholders; none is an executed
term, an offer or a promise.

| File | Purpose |
|---|---|
| [`AGREEMENT_OUTLINE.md`](AGREEMENT_OUTLINE.md) | Deal terms to hand to a qualified lawyer |
| [`PRIVACY_NOTICE_OUTLINE.md`](PRIVACY_NOTICE_OUTLINE.md) | Data handling to hand to a qualified lawyer |
| [`ONBOARDING_GUIDE.md`](ONBOARDING_GUIDE.md) | Runbook for the first pilot |
| [`FEEDBACK_FORM.md`](FEEDBACK_FORM.md) | Honest close-out questions |
| [`INVOICE_TEMPLATE.md`](INVOICE_TEMPLATE.md) | Manual invoice skeleton for the owner/CA |

**Do not send these drafts to a customer or present them as executed terms.**

Before any of this is used, the gates in
[`../08_paid_pilot_readiness.md`](../08_paid_pilot_readiness.md) must be met:
free-beta evidence, a production restore drill, a reviewed privacy notice and
agreement, the ORCID paid-mode decision, confirmed support capacity, an
invoice/tax review and an owner-set price.

The ORCID guard is implemented: set `RH_PAID_MODE=1` and the import endpoint
returns an honest 403, the portfolio reports the reason, and no ORCID request is
made. The free beta keeps `RH_PAID_MODE=0`.
