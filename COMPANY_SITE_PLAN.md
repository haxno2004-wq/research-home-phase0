# COMPANY SITE PLAN — Evidencefold working name, execution deferred

> **Name selected 2026-12-04, not cleared; execution deferred.** The owner
> rejected Veriloquy and selected **Evidencefold** as the working parent/studio
> name, but all name execution and spend are deferred until project revenue
> funds them. Read "Veriloquy" below as a placeholder for Evidencefold. Do not
> scaffold, build, publish or print this site yet. See
> `branding/NAMING_DECISION_MEMO.md` and
> `docs/07_zero_spend_finalization.md`.

Status: **plan only, not built**. The owner confirmed parent/studio-only scope
and selected Evidencefold on 2026-12-04, but the name is not cleared, the domain
is not bought and public launch is blocked on the Phase 9a host. Nothing in this
plan claims that a site, domain, email address, company registration or
trademark already exists.

## Purpose

Build one small, fast, zero-cost showcase site for the studio that:

1. explains what the studio is and what it actually ships;
2. presents **HAXNO Research Hub** as the flagship product, honestly marked as
   an invite-only beta;
3. links to the real application only when it is deployed, without pretending
   the beta is open;
4. carries the legal pages the beta needs (privacy, terms, accessibility);
5. stays cheap and boring: static files, no database, no tracking by default.

The site is **not** a second app. Accounts, papers, uploads and monitoring stay
in the Research Hub on its own host. The showcase site is a separate static
deployment so a marketing change can never touch research data.

## Recommended architecture

```
veriloquy.<tld>            static showcase      Cloudflare Pages (free)
research.veriloquy.<tld>   Research Hub app     Phase 9a VPS + Caddy TLS
hello@veriloquy.<tld>      forwarding only     Cloudflare Email Routing (free)
```

The host names are placeholders: no domain has been bought, and the parent name
is pending.

- **Showcase:** plain HTML + CSS, maybe one small JS file only if needed.
  No React, no bundler, no database.
- **Hosting:** Cloudflare Pages free tier, deployed from a separate public
  repository or a `site/` folder via Git integration. GitHub Pages is the
  fallback. Both are free and give TLS.
- **App:** stays on the VPS decided in Phase 9a; the site links to it with a
  clear "invite-only beta" label.
- **Domain:** not chosen yet. On 2026-12-01, `veriloquy.com` was already
  registered (2025-10-31, Cloudflare privacy protection, no live DNS) and
  `veriloquy.io`, `.ai`, `.dev`, `.org` and `.in` returned RDAP 404 — which does
  **not** prove availability. Confirm at a registrar before writing a domain into
  any page, and prefer one the studio can defensibly own.
- **Email:** activate `hello@` only after the domain exists. Do not publish a
  fake address or a contact form that silently drops messages.

Do not deploy the site on the same VPS path as the app unless the static files
are served by a separate, read-only web root with its own security headers.

## Pages (minimum)

| Route | Purpose | Must not contain |
|---|---|---|
| `/` | One-sentence positioning, flagship card, principles, honest status, contact | Fake metrics, client logos, awards, testimonials |
| `/research-hub` | What the product does, real screenshots, beta invitation process, limitations | Claims of unlimited free AI, fake user counts, unbuilt features |
| `/about` | Who is behind the studio, why it exists, how it works | Invented team members, fake offices or funding |
| `/privacy` | What is stored, what leaves the machine, cookies, retention, contact | Contradictions with the real app (manuscripts are never sent externally) |
| `/terms` | Beta terms, acceptable use, no warranty, account deletion | Claims of legal review that has not happened |
| `/accessibility` | Conformance target, known gaps, contact route | A claim of full WCAG certification without an audit |
| `/contact` | Real email link once the domain exists; otherwise a short status note | A broken form, fake response-time promise |

Optional later: `/projects` with one card per **shipped** project. Do not add
placeholder projects just to fill the grid.

## Home page outline

1. **Hero:** parent-name lockup, "A Technology Lab", one sentence:
   "Independent tools for evidence-led research, built in the open where
   possible and private by default." Adjust only if true.
2. **Flagship:** HAXNO Research Hub — private scholarly workspace, source-linked
   literature, journal fit, submission checks. Status pill: "Invite-only beta".
   Button: "Read about the beta" (not "Sign up" until signup exists).
3. **Principles:** evidence over volume; local-first where possible; no
   fabricated data; free-tier honesty (free is not unlimited).
4. **Status:** a short, dated list: what works, what is planned, what is
   blocked. No roadmap dates unless the owner commits to them.
5. **Contact:** real email after the domain exists.
6. **Footer:** company name, product link, privacy, terms, accessibility,
   "not a registered trademark" while clearance is pending? Use a normal
   copyright line only; do not invent a registration.

## Visual system

- Use `branding/veriloquy-logo.svg` (and the compact lockup below 560 px) with
  the Evidence Desk palette: tide `#15313A`, teal `#0F626B`, coral `#C76B4D`,
  parchment `#F7F4EE`.
- System UI headings; Cambria/serif for editorial reading titles only.
- Sentence case, generous whitespace, one accent per screen.
- No stock photos of fake teams or offices. Use real product screenshots with
  demo data clearly labelled "DEMO DATA — NOT REAL", or abstract geometry from
  the brand.
- Motion: optional, small, respects `prefers-reduced-motion`; no autoplay video.
- Responsive targets: 360, 768, 1024, 1440 px; no horizontal overflow at 320 px.
- Accessibility: semantic landmarks, one `h1`, visible focus, 24 px targets,
  AA contrast, alt text, skip link, keyboard-tested menu, no colour-only meaning.

## Performance and privacy budget

- Target: < 100 KB transferred for the home page (HTML + CSS + SVG), no web
  fonts, no third-party scripts.
- No analytics at launch. If measurement is needed later, use a cookieless,
  free option such as Cloudflare Web Analytics and disclose it; never add
  Google Analytics or ad pixels by default.
- No cookies on the showcase site. The app's session/CSRF cookies are separate
  and explained in the app's privacy page.
- Security headers for the static host: CSP with `default-src 'self'`,
  `frame-ancestors 'none'`, `X-Content-Type-Options: nosniff`,
  `Referrer-Policy: no-referrer`, HSTS after TLS is confirmed.
- All external links use `rel="noopener"`; no embedded third-party frames.

## Deployment checklist (after name/domain approval)

1. Confirm the trade name, trademark search and domain purchase.
2. Create the static site in a separate folder/repository; keep secrets out.
3. Add the real privacy/terms/accessibility text, reviewed against the app.
4. Replace every placeholder with a real link or remove the section.
5. Deploy to Cloudflare Pages; attach the custom domain; verify TLS and
   `www` → apex redirect.
6. Set security headers and a 404 page.
7. Test at 360/768/1024/1440 px, keyboard-only, reduced motion, and with
   JavaScript disabled (the site should still work).
8. Run Lighthouse; target >= 95 accessibility, best practices and SEO.
9. Link to the Research Hub only after its staging smoke passes; label the beta.
10. Record the deploy date, domain, host and rollback commit in this file.

## Explicit non-goals

- No public user profiles, follower counts, likes, comments or posting.
- No scraping Google Scholar or ResearchGate; cite OpenAlex/Crossref only.
- No fake papers, DOIs, journal metrics, citations, testimonials, client logos,
  awards, funding or registration numbers.
- No paid AI fallback and no "unlimited free" claim.
- No manuscript upload or transmission through the showcase site.
- No payment processing in the first release; the beta is invite-only.

## Open owner inputs

- Legal form and jurisdiction (the parent name is not chosen; the entity is not registered).
- Domain choice and registrar account.
- Whether the owner's name/bio appears on `/about`.
- Real contact email and response expectation.
- Cloudflare/GitHub account for static hosting.
- Legal review of privacy/terms before the beta opens.
- Final choice of the parent name and logo, and whether the app header adopts it.

Prepared 2026-12-01; updated 2026-12-04 after the owner rejected Veriloquy. The
parent name and domain are pending, and this plan does not create or reserve any
domain, account, company or trademark.
