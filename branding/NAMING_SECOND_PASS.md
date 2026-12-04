# Parent brand — second-pass naming audit (2026-12-04)

Status: **research only**. No replacement name has been chosen, no domain has
been bought or reserved, and no trademark, company name, handle or email has been
cleared. **Veriloquy stays rejected** (owner, 2026-12-04); do not use it.

This pass runs the first audit's decision independently: it re-checks the four
shortlisted names, then tests ten new candidates. The conclusion is uncomfortable
but honest — **the second pass found nothing better than the first.**

## What this pass did

- **Re-checked the four shortlisted names** — Evidencefold, HAXNO Labs,
  Archivefold, Ecdotics — rather than trusting the first audit's table.
- **Generated ten new candidates** from the actual vocabulary of textual
  criticism and documentary scholarship (the discipline the Research Hub serves):
  *stemma*, *recensio*, *testimonia*, *scholia*, *notabilia*, *regesta*,
  *cartulary*, *vestigia*, *apograph*, plus one new fold compound.
- For every name: registry RDAP on `.com`, `.dev`, `.studio`, `.io`, `.org`;
  GitHub / npm / PyPI exact-name lookups; public web search for companies,
  products and projects; live HTTP probe where a site was claimed to exist.
- All checks were run on **2026-12-04**.

### Method and its limits

- Domains were checked through the `rdap.org` bootstrap (which redirects `.dev`
  to Google's registry RDAP). **HTTP 200 means a record exists. HTTP 404 means
  the registry had no record at that moment — it is not proof of availability.**
  Registrar pricing, premium status and renewal terms were not checked.
- GitHub 200 = the username exists; npm 200 = a package with that name exists;
  PyPI 200 = a project exists.
- **Not checked at all:** registrar availability or premium pricing, trademark
  databases (USPTO/EUIPO/UKIPO), company registries beyond what search surfaced,
  social handles, email deliverability, and legal advice.
- **A zero-result web search is weak evidence.** Search engines index
  incompletely; absence of a hit is not proof that a name is free.

## 1. Re-check of the four shortlisted names

| Name | Registry (5 TLDs) | GitHub/npm/PyPI | Company/product conflict | Re-check verdict |
|---|---|---|---|---|
| **Evidencefold** | all 404 (no record) | all 404 | No company found. Forensic **"Trace Evidence Folds"** product confirmed; "paper evidence fold" technique is real | **Confirmed cleanest on paper; descriptive risk confirmed** |
| **HAXNO Labs** | `haxnolabs.*` all 404 (`.dev` resolves to Google RDAP: 404) | all 404 | **HAXNO CRYPTO** (Binance Square, 36.6K followers, signals), **haxNode** warez/torrent site, "Haxno Bot" Telegram, `haxno.com` registered 2021-08-06 | **Brand-safety problem confirmed — worse than first recorded** |
| **Archivefold** | all 404 | all 404 | No company found | **Clean but narrow (archives, not verification)** |
| **Ecdotics** | all 404 | all 404 | No company found; academic term only | **Clean but obscure and descriptive** |

### Notes on the re-check

- **Evidencefold.** The 404s held on all five TLDs, and GitHub/npm/PyPI returned
  404 again. No company named Evidencefold appeared. The first audit's risk
  stands: the word collides with real forensic evidence packaging (a trace
  evidence fold is a physical product), and with the **EVIDENCE FOLDER** USPTO
  record — a professional search is still required. This pass adds nothing that
  improves the name; it only re-confirms it is the least-bad option on paper.
- **HAXNO Labs.** `haxnolabs.com/.dev/.studio/.io/.org` still return no record,
  and the three namespaces are empty. `haxno.com` is **registered** (2021-08-06)
  and serves no page. The first audit's brand-safety claim is **confirmed**:
  "HAXNO CRYPTO" is an active crypto-signals account on Binance Square with
  ~36.6K followers; `haxNode` is a software-piracy/torrent site (Adobe
  Photoshop "Pre-Activated" uploads, and `haxnode.net` appears in uBlock
  Origin's badware list); and a "Haxno Bot" offers paid courses for free via
  Telegram. **A research company cannot put that string on a header.**
  - **Data discrepancy, unresolved:** the first audit recorded `haxno.com` as
    "parked at NameBright"; the 2026-12-04 reputation page reports registration
    through **Dynadot Inc**, 2021-08-06, privacy-protected. Both dates agree;
    the registrar does not. Ownership was not established and must not be
    assumed.
- **Archivefold.** Unchanged: clear, but it describes storage rather than
  verification. It remains a studio name, not a parent brand.
- **Ecdotics.** Unchanged: clear, but the meaning is academic and the word is
  hard to spell and say. No company was found.

## 2. Second pass — ten new candidates

These were chosen for meaning, not novelty: each is a real term from textual
criticism or documentary scholarship, which is the closest existing vocabulary to
"source-linked evidence". One fold compound was included as a control.

| Candidate | Idea | Registry (5 TLDs) | Namespaces | Public conflict | Verdict |
|---|---|---|---|---|---|
| **Stemmark** | *stemma* + mark: the mark of a text's family tree | `.com`, `.org` **taken**; `.dev/.studio/.io` clear | GitHub taken; npm/PyPI clear | **STEM/MARK a.s.**, Czech market-research agency since 1994 (`stemmark.cz`, LinkedIn); **STEMARK d.o.o.**, Croatia; "Stemmable" is an AI software LLC | **Reject** — research-agency collision |
| **Stemmate** | from *stemma*, the witness genealogy | `.com` **taken** | GitHub taken; npm/PyPI clear | **"StemMate"** is a published AI/RAG architecture for STEM education (ETNCC 2026) | **Reject** — AI-research-name collision |
| **Testimonia** | Latin "testimonies": the passages that attest a claim | `.com`, `.dev`, `.org` **taken** | GitHub taken | No company; but a **Testimonia** Bible-prophecy catalogue site ("cited so you can verify") and a commercial **Testimonia** typeface | **Reject** — concept and font collisions, descriptive |
| **Scholia** | scholarly marginal commentary | `.com`, `.dev`, `.org` **taken** | **GitHub, npm and PyPI all taken** | **Wikimedia Scholia** scholarly-profiles app (since 2016, GPL, Toolforge) and **scholia.me** — a live AI research assistant for documents with citations and literature reviews | **Reject** — direct product-space collision |
| **Notabilia** | medieval "notable extracts" | `.com`, `.org` **taken** | GitHub taken | **notabilia.net** (live) — data visualisation of Wikipedia deletion discussions | **Reject** — research data-viz collision |
| **Regesta** | medieval registers of documents | `.com`, `.dev`, `.org` **taken** | GitHub, npm taken | **Regesta Group** (Italian IT consulting/SAP, 250+ staff) and **Regesta by Berth** (source-cited, version-controlled graph of EU legislation) | **Reject** — software and records collisions |
| **Cartulary** | a collection of charters/records | `.com`, `.dev`, `.org` **taken** | **GitHub, npm and PyPI all taken** | **Locus Consulting's Cartulary** — "document processing that proves its work" (direct conflict); `daveajones/cartulary` digital archiver; a worldbuilding app | **Reject** — direct product-space collision |
| **Vestigia** | Latin "traces" | **`.com`, `.dev`, `.studio`, `.org` taken** | **GitHub, npm and PyPI all taken** | **Vestigia Scriptorium** — an archival-research desktop app with HTR, source graphs and offline work (same space); **Vestigia** archaeology consultancy (NL, live); **Vestigia Labs** China-equities AI terminal; `vestigia.org` history games | **Reject** — strongest collision in the pass |
| **Apograph** | a copy of a manuscript (vs. autograph) | `.com`, `.dev`, `.org` **taken** | GitHub, **PyPI taken** (`apograph` 0.4.0, `apograph-templates`) | **Apograph Limited** (UK MSP, live at `apograph.com`), **Apograph GmbH** (surface finishing) | **Reject** — live company, package name |
| **Witnessfold** | witness + fold; keeps the Folded V | **all five 404** | **all 404** | No company, product or project found | **Only survivor — but it re-treads Evidencefold** |

### Why the failures matter more than the survivor

The ten candidates were not random: they are the *correct* vocabulary. **Nine of
ten are already taken by someone working in research software, law, records or
data**: a market-research agency, a Wikimedia scholarly-profile app, an AI
document assistant, a document-processing platform, an archival-research desktop
app, a legislative-records graph, a scholarly dataviz project and two IT
companies. That is the finding of this pass:

> **The classical-scholarship vocabulary is not an empty space. It is exactly
> where other research-software people have already named things.**

A name like *Scholia*, *Cartulary* or *Vestigia* is not distinctive in this
market — it is the obvious choice, which is why it is gone. The first audit's
conclusion ("the viable space is compounds and coined names") survives, but the
second pass shows the compound space is thin too.

### On Witnessfold, honestly

Witnessfold is the only candidate with no registry record on five TLDs, no
namespace collision and no search hit. It is still **not a recommendation for a
new direction**:

- it is the **same construction** as Evidencefold (evidence + fold), so it does
  not answer the owner's "does this fit the research website?" question any
  differently;
- "witness" reads as *testimony* (religious or legal) as easily as *manuscript
  witness*, which is a real ambiguity for a research brand;
- it sits next to physical "witness fold" evidence packaging, the same
  descriptive trap Evidencefold has;
- a zero-result search is weak evidence of distinctiveness, not proof.

It is the cleanest **fold-family alternative** if the owner wants a different
word in the same shape, and nothing more.

## 3. What changed since the first audit

1. **Evidencefold is unchanged and still first on paper.** The re-check found no
   new obstacle and no improvement. Its descriptive and trademark exposure is
   real and now independently corroborated (forensic evidence folds exist as a
   product).
2. **HAXNO Labs is confirmed as a brand-safety problem**, with concrete evidence
   (crypto-signals account, warez site, a badware-filter entry). It is still the
   cheapest switch, but the cost is now documented rather than asserted.
3. **The second pass produced no better alternative.** That is a negative
   result, and it should not be dressed up as a discovery.
4. **The "real word" route should be treated as closed** for practical purposes
   unless the owner accepts a name already used by another research project.
5. **The genuine remaining option is a coined name with no English word load**
   (not *veri-*, not *evid-*, not a classical term), which needs a third pass
   and a professional search before it can be recommended.

## 4. Recommendation

- **Primary: Evidencefold** — unchanged. Best fit with the research website,
  keeps the Folded V and the palette, `.com` shows no registry record. Treat the
  trademark position as unresolved: it is descriptive and close to
  "Evidence Folder", so a professional search in classes 9 and 42 is required
  before any public use.
- **Fallback: HAXNO Labs** — unchanged, but now with a documented brand-safety
  cost. Choose it only if speed and legal strength matter more than a clean
  search footprint.
- **Fold-family alternative: Witnessfold** — the only clean second-pass coinage.
  Not a new direction; test at a registrar only if the owner wants a different
  word in the same shape.
- **Do not choose** Stemmark, Stemmate, Testimonia, Scholia, Notabilia, Regesta,
  Cartulary, Vestigia or Apograph. Each is already used in, or immediately next
  to, this space.

## 5. What the next pass should test

If the owner rejects all three, the next pass should not search classical
vocabulary again — it is demonstrably occupied. It should test:

- **invented roots with no dictionary meaning** (two syllables, pronounceable,
  spellable over the phone), checked on the same five TLDs and three namespaces;
- **more fold compounds** only if the Folded V is a hard requirement;
- **one alternative TLD strategy** (`.dev` or `.studio` for a coined name) only
  if the owner explicitly accepts it.

## 6. Open questions for the owner

- Parent only, or product too?
- Is a `.com` required, or is a `.dev`/`.studio` acceptable?
- Is the Folded V a hard requirement (which keeps the fold-compound route) or
  can the mark be redrawn?
- Does the negative "HAXNO" search footprint matter more than switching cost?
- Budget for a domain and a professional trademark search?
- Which jurisdiction and legal form for the entity?

Prepared 2026-12-04. This audit is research, not legal advice. It does not
create, reserve or clear any name, domain, trademark, company or handle. Every
"no registry record" above is a dated observation, not an availability claim.
