# Phase 4 — 8-Week Roadmap (validation-first, ~90–120 min/day)

**Ordering logic:** fastest-visible outputs first (M3/M4 keep you motivated in week 1–3), the quant work (M2) lands where your aero background gives you an edge, SEO seeds (M1) start early *because they need months to compound*, and M5 (biggest build) gets weeks 6–8 with everything already debugged.

| Week | Focus | Build | Definition of Done (DoD) |
|---|---|---|---|
| **1** | Foundation | Install stack (01_tech_stack) → build hub skeleton: db, server, sdk, scheduler, template module → Streamlit Overview page | Test module appears on dashboard with run status + metrics; Ollama responds to `hub` LLM helper; `new_project.ps1` scaffolds a fake module in <10 s |
| **2** | **M3 Content v1** | Pipeline stages 1–6 for ONE series (script→Kokoro voice→Pexels/Pillow visuals→whisper subs→MoviePy render) | First 9:16 video rendered end-to-end by an agent; 3 videos in approve queue; dashboard shows `renders_done` |
| **3** | **M3 publish + M4 collector** | YouTube API upload behind approve gate; build M4 daily collector + scorer + idea queue | 3 videos live on a real channel; M4 dashboard shows top-10 scored ideas/day with evidence links |
| **4** | **M2 backtest** (quant week — your home turf) | Data fetcher (Dhan/SmartAPI/yfinance) → cost model → Donchian system in `backtesting.py` → 2×2 param grid on 10 yr NIFTY-100 | Backtest report on dashboard: PF, expectancy, maxDD, Sharpe, equity curve; **kill check:** if PF < 1.1 after costs across grid → tune filters or extend universe, don't force it |
| **5** | **M2 paper + M1 seed** | Live-signal paper engine (EOD 15:40 job) → `trades`/`equity_curve` → gatekeeper v1; spin up 1A site (Astro + Cloudflare Pages), seed 10 pages; M3/M4 run unattended | Paper engine logs daily signals; Trading page shows live gate banner; site indexed (site:yourdomain in Google); M3 has 10+ published videos |
| **6** | **M5 part 1 — Survey Engine** | OpenAlex/S2/arXiv fetch → dedupe/rank → structured result cards → cluster synthesis → Streamlit research page | A real topic query returns 30+ ranked papers with takeaways in <20 s, cached |
| **7** | **M5 part 2 — Matcher + Originality** | SCImago/DOAJ ingestion → journal matcher table; shingling + embedding checker + Crossref citation validator | Paste abstract → top-10 journals with SJR/APC/time; paste 1,500-word sample → similarity % + matched blocks + citation flags |
| **8** | **M5 part 3 — Tracker + hardening** | Kanban tracker + IMAP status-email parser + nudge engine; cross-project Analytics page; backup job; polish | Full loop: parse a real journal status email → board updates; every module green on Overview; nightly backup verified |

**Weeks 9+ (no deadline):** M2 counts toward its 90-day/30-trade gate (patience IS the strategy) · M1/M3/M4 accumulate data → double down on whichever module's metrics actually move · M5 demo → first 10 external users (friends/labs) → only then hosting + Razorpay.

## Daily operating rhythm (after week 5)
- 07:00 — M4 collector (auto) · 09:30 — M1 site update (auto) · 10:00 — M3 render (auto)
- Your 20–30 min: approve content queue, approve design queue, scan dashboard
- 15:40 — M2 signals (auto) · Sun 18:00 — gatekeeper report (auto) · Nightly — backup (auto)

## Global kill / pivot criteria (protects you from zombie projects)
| Module | Kill/pivot trigger |
|---|---|
| M1 | < 300 organic clicks/mo after 90 days → new niche, same engine |
| M2 | PF < 1.1 post-cost across param grid → fix filters, else park module (paper only) |
| M3 | 45+ videos, < 100 subs → change format/niche (e.g., carousels for Pinterest) |
| M4 | 30 days, 0 briefs you'd actually build → scoring weights wrong → recalibrate |
| M5 | 20 demos, 0 paid interest at ₹499 → reposition (sell originality checker alone first) |

## Risk register
| Risk | Mitigation |
|---|---|
| Free API rate limits / breakage (pytrends etc.) | Every collector has 2 sources + CSV/manual fallback; failures are WARN, not crash |
| Overtrading / curve-fitting temptation | Gatekeeper thresholds are code, not mood; param grid capped at 2×2 |
| SEBI algo compliance | Paper until gates pass; re-verify broker algo policy before live (⚠️) |
| Platform AI-content policy changes | Human review + disclosure on everything published |
| Motivation decay | Dashboard makes progress visible; M3/M4 give daily wins while M1/M2 compound |
