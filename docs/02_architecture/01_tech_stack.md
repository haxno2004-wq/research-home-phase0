# Phase 1 — Recommended Free Local Tech Stack (Windows)

Everything below is open-source or a permanent free tier. Total cost: ₹0/month, forever.
Install order matters: Python → uv → FFmpeg → Ollama → Python packages.

## 1.1 Core runtime (install these first)

| Tool | Purpose | Install command (PowerShell) |
|---|---|---|
| Python 3.12 | All agent code | `winget install Python.Python.3.12` |
| uv | Fast dependency manager + venvs (one binary, no PATH pain) | `winget install astral-sh.uv` |
| FFmpeg | Video/audio encoding for Module 3 | `winget install Gyan.FFmpeg` |
| Git | Version control | `winget install Git.Git` |
| Ollama | Local LLM server (OpenAI-compatible API on `localhost:11434`) | `winget install Ollama.Ollama` |
| VS Code | Editor | `winget install Microsoft.VisualStudioCode` |

Python packages (single `pyproject.toml`, installed once with `uv sync`):

```
streamlit, plotly, fastapi, uvicorn, sqlmodel, apscheduler, psutil, httpx,
requests, beautifulsoup4, selectolax, feedparser, playwright, pandas, numpy,
pandas-ta, backtesting, matplotlib, sentence-transformers, scikit-learn,
faster-whisper, kokoro (TTS), soundfile, moviepy, pillow, reportlab, pypdf,
python-dotenv, pytest, ruff
```

## 1.2 Local LLM ladder (pick by your hardware)

Check your specs first: **Task Manager → Performance** (RAM, GPU VRAM).

| Tier | Hardware | General/reasoning | Coding | Embeddings | Image gen | Whisper |
|---|---|---|---|---|---|---|
| **A** | ≤8 GB RAM, CPU only | `qwen3:4b` / `gemma3:4b` | `qwen2.5-coder:3b` | `nomic-embed-text` (274 MB, CPU-fine) | ❌ Use Pillow + Pexels API instead | `small.en` (faster-whisper int8) |
| **B** | 16 GB RAM or 8 GB VRAM GPU | `qwen3:8b` | `qwen2.5-coder:7b` | `nomic-embed-text` | ComfyUI + SD 1.5 | `base`/`small` |
| **C** | 32 GB RAM or 12 GB+ VRAM | `qwen3:14b` or `gpt-oss:20b` (strong reasoning) | `qwen2.5-coder:14b` | `bge-m3` | ComfyUI + SDXL | `medium` |

Rules of thumb: keep model size ≤ 60% of available RAM/VRAM; quantized (Q4) models are the default in Ollama and fine for agent tasks; embeddings always run fast even on CPU — never skip them.

Pull commands (Tier B example):
```powershell
ollama pull qwen3:8b
ollama pull qwen2.5-coder:7b
ollama pull nomic-embed-text
```

## 1.3 Specialized free components

| Component | Module | Notes |
|---|---|---|
| **Kokoro-82M** (TTS) | M3 | Near-human voiceovers, runs real-time on CPU. Fallback: Piper (ultra-light). |
| **faster-whisper** | M3 | Local speech-to-text for auto-subtitles. |
| **ComfyUI** | M3/M4 | Local Stable Diffusion UI. Only if you have a GPU; otherwise skip. |
| **SearXNG** | all | Self-hosted meta-search engine → gives every agent a free "Google" API with no keys. Run via `pip install searxng` + config, or Docker Desktop (WSL2). |
| **Playwright** | M4 | Headless browser for marketplace monitoring (respect robots.txt + ToS). |
| **backtesting.py + pandas-ta** | M2 | Vectorized strategy backtesting, pure Python. |
| **MetaTrader5 (pip pkg)** | M2 | Free forex demo-account automation in Python. |
| **Alpaca SDK** | M2 | Free US-stock paper-trading API. |
| **psutil** | M0 | Dashboard reads CPU/RAM of every agent process. |

## 1.4 Free APIs (key-only, ₹0)

| API | Module | Free limits |
|---|---|---|
| OpenAlex, Semantic Scholar, arXiv, Crossref, DOAJ, Unpaywall | M5 | Generous/no key or free key. Core research data. |
| SCImago journal rank CSV | M5 | Free bulk download of SJR, h-index, quartiles for ~34k journals. |
| Alpaca paper keys | M2 | Unlimited paper trading. |
| Dhan v2 / Angel One SmartAPI | M2 | Free NSE market data + order APIs (rate-limited). |
| Pexels / Pixabay | M3/M4 | Free stock images/video, generous quota. |
| YouTube Data API v3 | M3 | 10,000 units/day ≈ ~6 uploads/day. |
| Telegram Bot API | all | Free alerts channel to your phone. |
| MailerLite / Brevo free tier | M1 | Email funnel (~1,000 subscribers / 300–1,000 sends per day). |
| Razorpay (later, when SaaS earns) | M5 | No monthly fee, per-transaction % only. |

## 1.5 What we deliberately do NOT use

- **Paid LLM APIs (OpenAI/Claude credits)** — the whole point is escaping credits/paywalls. Everything routes through Ollama.
- **PostgreSQL server** — SQLite (single file, zero config) is enough for years of this workload. Swap later only if M5 goes multi-user hosted.
- **Docker (optional only)** — SearXNG can run without it; don't add WSL2 complexity until needed.
- **Cloud services with expiring free tiers** — we use only permanent free tiers or local-first design.
