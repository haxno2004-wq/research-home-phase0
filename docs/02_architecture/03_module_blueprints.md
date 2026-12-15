# Phase 3 — Execution Blueprint: Modules 0–5

---

## MODULE 0 — Master Workspace Dashboard & Plugin System

**Goal:** one screen that answers "what ran today, what failed, what's improving, what needs my approval."

**Build order (it's Phase-2 architecture, realized):**
1. `hub/db.py` + `hub/server.py` — FastAPI + SQLite tables (§2.5), ingest endpoints, token auth, WAL mode.
2. `hub/sdk.py` — the 4-call SDK. Every module uses it; nothing logs to console-only.
3. `hub/scheduler.py` — scan `modules/*/manifest.yaml` → APScheduler jobs → run `entrypoint` as `subprocess` child (so a crash can't take down the hub; timeout + retry enforced; psutil tracks the child PID).
4. `hub/ui/app.py` — the 7 Streamlit pages (§2.6). Overview page is ~150 lines: `runs` joined with `agents`, status dot via `st.metric` + plotly timeline.
5. `scripts/new_project.ps1` — the plugin scaffolder.

**Definition of done:** a test module (copy of `_template` that sleeps 5s and logs a fake metric) shows up on the dashboard with correct run status, without touching any hub code.

**Failure philosophy:** agents are separate processes; hub never dies because an agent did. Missed heartbeats → agent shown as `STALLED` after 2× its longest interval.

---

## MODULE 1 — Automated Passive Income Generator (₹0 capital)

**Reality check first:** "passive" income from SEO/affiliate compounds over **6–12 months**. The agent's job is to remove your per-day labor, not to print money in week one. All three workflows below are legally compliant and strictly zero-capital.

### Workflow 1A — Aviation & Engineering Programmatic Data Site (your unfair advantage)
- **Niche:** use your degree. Aviation data people actually search: baggage-fee comparison across airlines, DGCA pilot/drone rule trackers, launch schedule aggregator (ISRO/SpaceX), airport transit guides, RC/building aircraft parts price index.
- **Agent daily job (60 min, 09:30):** SearXNG + RSS + Playwright → update 1–3 data tables → auto-generate/update static pages → `hub.metric("pages_updated", n)`.
- **Publishing:** Astro static site, deployed free on **Cloudflare Pages** / GitHub Pages. Data pipeline local; site is static (no hosting cost, fast SEO).
- **Monetization (layered, all free to join):** AdSense/Ezoic once traffic qualifies (Ezoic has no minimum sessions; AdSense needs approval) → affiliate (Amazon Associates ⚠️ requires 3 sales in 180 days to stay in — link aviation gear, books, drone accessories) → later: your own Gumroad PDFs.
- ⚠️ Compliance: AI content must be reviewed + disclosed; affiliate links need clear disclosure (ASCI India / FTC). No fake "reviews" of products you can't verify.

### Workflow 1B — Affiliate Comparison Engine (content-for-search)
- **Agent daily job:** pick 1 keyword cluster from Google auto-suggest/People-Also-Ask scraping → draft 1 long-form comparison post via Ollama (structured: spec tables, pros/cons, who-it's-for) → queue for your 15-minute review → publish to the same 1A site (shared domain = faster domain authority).
- **Hub tracking:** `posts_published`, `clicks`, `conversions` (from Associates dashboard, entered weekly).

### Workflow 1C — POD + Digital Freebie Funnel (trend-reactive)
- Free-to-list platforms only: **Redbubble, TeePublic, Merch by Amazon** (application-based), Ko-fi. Etsy excluded (₹17/listing = not ₹0; add later if 1C validates).
- **Agent:** M4's trend feed (shared source — see Module 4) → generates 3 design concepts/day (SD if GPU, else typography-style designs via Pillow — safer and often better sellers anyway) → design queue → **you upload** (10 min).
- **Funnel:** free digital freebie (PDF guide) on Gumroad/Ko-fi → MailerLite free email list → weekly AI-drafted newsletter you approve → sells your ₹0-cost products and later M5's affiliate offer.

**Module metrics:** `pages_updated`, `posts_published`, `designs_queued`, `clicks`, `conversions`, `email_subscribers`.
**Kill criterion:** if after 90 days of consistent publishing organic clicks < 300/mo total → change niche, not the system.

---

## MODULE 2 — Algorithmic Paper-to-Live Trading Engine

### 2A. The ONE strategy: "Regime-Filtered Donchian Trend System"

A daily-bar, long-only trend system. Chosen because: (a) 40+ years of evidence that trend-following has positive expectancy across markets, (b) it's fully rule-based (zero discretion, backtestable), (c) low trade frequency = cheap to run on free data, (d) it survives high costs (unlike intraday scalping, which free data + latency will eat alive).

**Universe:** NIFTY 100 constituents (NSE/BSE) → later S&P 500 liquid names via Alpaca → later FX majors via MT5 demo.

| Rule | Value |
|---|---|
| **Data** | Daily OHLCV. NSE: Dhan v2 or Angel One SmartAPI (free). US: Alpaca. FX: MetaTrader5 demo. |
| **Regime filter (both must pass)** | ① Symbol close > SMA(200) ② NIFTY 50 index close > SMA(200) — "only swim with the tide" |
| **Entry trigger** | At close: symbol makes a new **55-day high** (Donchian upper). Enter next open. Skip if ATR(14)/close > 6% (blow-off filter). |
| **Position sizing** | Risk per trade = **1% of equity**: `shares = (0.01 × equity) / (2 × ATR14)` |
| **Initial stop** | Entry − 2 × ATR(14). **Hard stop, never widened.** |
| **Exit (trailing)** | **Chandelier exit:** highest close since entry − 3 × ATR(14), recomputed daily. Exit on close below trail. |
| **Portfolio limits** | Max 5 open positions · max 2 per sector · total open risk ("heat") ≤ 4% equity · if month-to-date DD > 10% → halt new entries 5 sessions |
| **Costs modeled in backtest** | Brokerage ₹20/order, STT 0.1% (delivery), slippage 0.15% per side. If a backtest only works without costs, it doesn't work. |
| **Expected profile (honest)** | Win rate **35–45%** (this is NORMAL for trend systems), avg win ≈ 2–3R, avg loss = 1R. |

**Expectancy math (why this beats "high win rate" systems):**
`E = P(win)×avgWin − P(loss)×avgLoss`. Example: `0.40 × 2.2R − 0.60 × 1.0R = +0.28R/trade`. At 1% risk → ~+0.28% per trade, ~+25–35%/yr pre-drag when trends exist; flat/bleeding in chop (the regime filter's job is to reduce that). We optimize **positive expectancy + controlled drawdown**, not win rate.

### 2B. Backtesting & paper pipeline
1. **Backtest** (weeks of history, `backtesting.py`): parameter sweep only on 20/55-day breakout + 2/3×ATR multipliers — 2×2 grid, **no curve-fitting**; require robustness across both settings.
2. **Paper execution:** engine runs daily at 15:40 IST → computes signals on fresh data → **simulated fills** with the same cost model → writes to `trades` + `equity_curve`. (No broker sandbox needed for paper — simulating fills from real EOD data is more conservative and fully under your control.)
3. **US paper:** identical code, Alpaca paper API (real paper-broker fills).
4. **FX paper:** MetaTrader5 demo account via the `MetaTrader5` Python package.

### 2C. The Gatekeeper (automated paper→live promotion)

`hub/gatekeeper.py` runs weekly (Sun 18:00), computes stats from `trades`, writes `gate_status.json`, and the dashboard shows a banner. **Promotion is automatic in evaluation, manual in capital** — you get the alert, you pull the trigger.

| Metric | Threshold to PASS |
|---|---|
| Paper period | ≥ 90 calendar days |
| Closed trades | ≥ 30 (statistical meaningfulness floor) |
| Profit factor | ≥ 1.30 |
| Expectancy | ≥ +0.15R per trade |
| Max drawdown | ≤ 15% |
| Sharpe (daily, annualized) | ≥ 0.8 |
| Both wins AND losses present | yes (guards against luck on 3 trades) |

- **WATCH** = within 10% of each threshold. **FAIL** = below. FAIL resets nothing — the system keeps paper-trading; you diagnose rules or market regime.
- **Live ramp (after first PASS):** capital ≤ ₹25,000 to start, risk 0.25%/trade → 0.5% → 1.0% only after each 20-live-trade block still meets gates. Loss of discipline = instant drop back to paper.
- ⚠️ **SEBI/regulatory:** live algo orders via broker APIs in India must go through the broker's algo/order-tagging framework (algo ID registration, exchange reporting, often static IP; rules tightened in 2025). Paper trading needs none of this, but **before flipping to live, re-verify current SEBI + your broker's API-algo policy** and use the broker's approved execution path. Nothing here is investment advice; this is a statistically-gated experiment engine.

**Module metrics:** `open_positions`, `equity`, `mtd_dd`, `gate_status`, `signals_today`.

---

## MODULE 3 — Faceless AI Content Engine (introvert-optimized)

**Design principle:** you never appear, never record your voice, never edit manually. Human role = 10 min/day approving the queue.

**Daily pipeline (runs 10:00, ~35 min compute):**

| Stage | Tool | Output |
|---|---|---|
| 1. Trend research | SearXNG + Reddit JSON + YouTube RSS + pytrends (⚠️ flaky — have CSV fallback) | 10 candidate topics scored (search volume proxy × freshness × niche fit) |
| 2. Script | Ollama `qwen3:8b` — hook → 3 beats → payoff → CTA, ~140 words (≈45s Shorts) | `script.md` |
| 3. Voiceover | **Kokoro-82M** (local, near-human) | `voice.wav` |
| 4. Visuals | GPU: ComfyUI/SD shots. CPU: Pexels/Pixabay free API clips + Pillow title cards with motion | `shots/*.png|mp4` |
| 5. Subtitles | faster-whisper on voice.wav → word-level SRT | `subs.srt` |
| 6. Assembly | MoviePy/FFmpeg: 9:16 render, captions burned in, subtle zooms | `short_final.mp4` |
| 7. **APPROVE GATE** (you) | Dashboard Content page: play, ✅/❌ | approved → publish folder |
| 8. Distribution | YouTube Data API (free, ~6 uploads/day quota); Pinterest API (free, native fit); X/IG/LinkedIn: export bundle + one-tap manual (APIs are restricted/paid — don't burn time) | `hub.metric("videos_published", n)` |

**Series strategy (consistency > virality):** pick ONE evergreen educational niche where your degree helps — "how planes work," "aviation myths," "engineering explained." 1/day for 90 days beats 10 in one burst.

**Module metrics:** `topics_scored`, `renders_done`, `approved_pct`, `videos_published`, `views`, `subs_gained`.

---

## MODULE 4 — Daily Trend-Driven Digital Product Factory

**Goal:** every day, know what's selling across marketplaces, and have 2–3 validated product briefs waiting for you.

**Daily collector job (07:00):**

| Source | Access | What it gives |
|---|---|---|
| Pinterest Trends | Free API/site | Rising decoration/DIY/design trends (wall art, planners) |
| Google Trends | CSV export + SearXNG validation | Demand spikes |
| Amazon Movers & Shakers + Best Sellers pages | Playwright, ⚠️ polite rate-limit, no login, respect ToS | Category-level demand shifts |
| Gumroad Discover | Public pages | Digital-native product gaps |
| Etsy public search | ⚠️ Low-volume observation only (no account circumvention); prefer official channels when available | Saturation check |
| Reddit niche subs (JSON) | Free | "I wish someone made…" signals |

**Scoring (transparency over magic):** `idea_score = demand_momentum × 0.4 + competition_gap × 0.3 + production_fit × 0.3`, where each factor is a 0–1 sub-score computed from rank deltas, count of top listings matching the keyword, and your declared skill fit.

**Daily factory output (dashboard queue):**
1. **Idea brief** — product, audience, angle, keyword targets, price band, why-now (the trend evidence).
2. **Asset drafts** — KDP interiors (ReportLab PDF: planners/journals/logbooks), wall art (SD or Pillow typography, 300 DPI), template packs. 
3. **Listing drafts** — title/description/tags pre-written by Ollama, saved per platform.
4. **You:** approve → upload to KDP/Redbubble/Gumroad (all free to list). ✅ Amazon KDP & Gumroad: ₹0 listing. 

**Module metrics:** `trends_collected`, `ideas_scored`, `assets_generated`, `products_published`, `sales`.

---

## MODULE 5 — Flagship SaaS: All-in-One Academic Research & Publishing Platform

**Strategic note:** M5 is the only module with a real product market. It gets built LAST but thought about from Day 1, because M0's plugin architecture means it ships as a module first, and gets its own React front-end later when real users arrive.

### Feature 1 — Literature Survey Engine
- **Input:** topic/idea or abstract. **Free data layer:** OpenAlex (primary — 250M+ works, free, no key) + Semantic Scholar + arXiv + Crossref.
- **Pipeline:** query expansion (Ollama) → parallel API fetch → dedupe by DOI/title-embedding → score by relevance×(citations/year)×recency → **per-paper structured card:** title, authors, year, journal name + SJR quartile, direct link, OA status (Unpaywall), 3-bullet AI takeaway from abstract (+ full text if OA).
- **Synthesis:** embed all abstracts (`nomic-embed-text`) → cluster (k-means/HDBSCAN) → one-line theme per cluster = "the field is split into 4 camps: …". Streamlit page first; React later.

### Feature 2 — AI Journal Matcher & Impact Analyzer
- **Data:** SCImago CSV (SJR, h-index, quartile, subject areas — free download) + DOAJ (APC info: flag "no-APC" journals — a killer feature for Indian researchers) + acceptance/review-time estimates from community-maintained datasets + user reports (crowdsource, editable, show confidence).
- **Flow:** paste abstract → embed → match against journal scope descriptors → top-10 table: match score, SJR + quartile, indexing (Scopus/WoS flags), typical first-decision time, APC (₹0 highlighted), acceptance difficulty estimate. Ollama writes a per-journal "why this fits" paragraph.

### Feature 3 — Local Originality & Citation Checker
- **Similarity engine (100% local):** ① char n-gram shingling (k=9, winnowing-style) → Jaccard/containment vs your local corpus (field-relevant OA papers auto-downloaded via OpenAlex+Unpaywall into `data/m5_research/corpus/`) ② sentence-embedding semantic containment to catch paraphrase ③ self-overlap between manuscript sections.
- **Citation verification:** every reference → Crossref DOI resolution → flag: dead DOI, year/venue mismatch, uncited entries, missing fields.
- ⚠️ **Honest positioning:** cannot replicate Turnitin's paywalled corpus. Market it as "pre-submission self-check + citation integrity" — that's a real, underserved niche and an honest one.

### Feature 4 — Unified Submission & Status Tracker
- Reality: journals don't offer submission APIs. So the wedge is **tracking, not submitting**: 
 - Kanban board (Idea → Drafted → Submitted → Under Review → Revision → Accepted/Rejected) with per-manuscript timeline.
 - **Email-parsing agent:** IMAP via `imaplib` (free, Gmail app-password) → Editorial Manager/ScholarOne status emails → LLM extracts `{journal, status, date}` → auto-updates board. This is the "aha" feature nobody offers.
 - Nudges: status unchanged > 30 days → dashboard alert + draft follow-up email for your review.
 - Cover-letter + formatted-manuscript generator per journal template.

### 4-Tier SaaS Pricing (₹ = India-first, $ international)

| | **Free / Student** ₹0 | **Researcher Pro** ₹499/mo (~$6) | **Lab / Team** ₹2,499/mo (~$30) | **Institutional** custom (₹2–8 L/yr) |
|---|---|---|---|---|
| Literature surveys | 5/mo | Unlimited | Unlimited + shared library | Unlimited, on-prem index |
| Journal matcher | 3/mo | Unlimited | Unlimited | Unlimited + custom journal whitelist |
| Originality checks | 1/mo (2,000 words) | 30/mo | 500/mo pooled | Unlimited |
| Submission tracker | 1 manuscript | 10 manuscripts | Unlimited + team dashboard + roles | Unlimited + SSO + admin panel |
| Extras | — | PDF exports, API 100 calls/day | Shared corpus, priority queue, 5 seats | LMS/LDAP integration, support SLA, training |
| **Monetization logic** | Land (free forever = word-of-mouth in colleges) | Individual researchers, self-serve Razorpay | Labs splitting one subscription (better than per-seat pricing) | Annual contract, on-prem install — your local-first architecture is a genuine differentiator here |

**Cost path when you outgrow local:** Oracle Cloud Always Free (ARM, 24GB RAM — permanent free tier) or Hugging Face Spaces for the hosted demo; payments via Razorpay (no monthly fee) + Lemon Squeezy for international. Until revenue exists, the SaaS runs as a local module — ₹0 burn.

**Module metrics:** `surveys_run`, `papers_indexed`, `checks_run`, `manuscripts_tracked`, `signups`, `mrr` (from day 1 on the dashboard — the flagship's KPI is MRR, not views).
