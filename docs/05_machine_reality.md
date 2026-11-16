# 05 — Machine-Reality Adaptation Notes

How the master blueprint (docs 01–04) was adapted to the actual machine and to the
existing ChatGPT-generated starter. Read this before following doc 01 blindly.

## Machine profile (discovered 2026-11-16)

| Fact | Consequence for the build |
|---|---|
| 8 GB RAM Windows laptop (no discrete GPU required) | Local LLMs limited to Tier-A (≤4B models, e.g. `qwen3:4b`). Cloud free-tier models (Gemini/Groq/OpenRouter) are the primary AI path; Ollama is optional behind `ENABLE_LOCAL_LLM=true`. |
| **Windows Application Control (Smart App Control) blocks numpy's DLL** (`ImportError: ... An Application Control policy has blocked this file`) | Any package shipping native binaries can fail to import (numpy did; fastapi/pydantic/apscheduler load fine). Policy: **pure-stdlib or pure-Python dependencies only** until this is resolved. `streamlit`, `pandas`, `sqlalchemy` were removed from requirements. Trading math stays stdlib (csv + math). Heavy quant (vectorbt/backtesting.py) needs either SAC off/exception or another machine — revisit at Week 4. |
| Test suite writes went to the live SQLite DB | Fixed: `tests/conftest.py` gives every test a temp DB. `scripts/clean_test_rows.py` scrubbed old pollution. |
| PowerShell 5.1 `Set-Content -Encoding UTF8` writes a BOM | BOM broke `json.loads` in manifest discovery → fixed in `new_project.ps1` (BOM-less write) and `core/registry.py` (reads `utf-8-sig`). |

## What changed vs. the blueprint docs

1. **Dashboard:** blueprint said Streamlit; reality is a **stdlib HTTP dashboard**
   (deliberate: streamlit drags in pandas/altair/numpy → blocked by SAC). The Streamlit
   upgrade becomes optional post-Week-4 if SAC is resolved.
2. **AI layer:** blueprint said local Ollama everywhere; reality is a hybrid router
   (Ollama optional → Gemini → Groq → OpenRouter). Still ₹0.
3. **Plugin contract:** blueprint used `manifest.yaml` + FastAPI ingest; the starter
   uses `manifest.json` + direct function registry + SQLite events/metrics tables.
   Same architecture, stdlib-friendly encoding. Docs 02's API contract still guides
   future endpoint design.
4. **Trading:** blueprint's Donchian/ATR rule set (doc 03) remains the target; current
   starter is a single-symbol SMA-20/breakout educational signal. Week 4 of the roadmap
   upgrades it — data adapter, costs, equity curve, gatekeeper.

## Reconciled 8-week roadmap

Doc 04's order still applies, with these swaps:
- Week 1 ✅ done (this refactor: green tests, manifest plugins, events/metrics, docs).
- Week 4 (trading backtest) needs `backtesting.py`/pandas → blocked by SAC → either
  disable Smart App Control (Settings → Privacy & security → Windows Security →
  App & browser control; it cannot be re-enabled without a Windows reset) or run the
  quant work with a stdlib/pure-Python engine. Decide when you get there.
- Weeks 2–3 (content/products) stay cloud-AI-first; TTS/render (Kokoro/MoviePy) ship
  native binaries — verify they load under SAC before committing to them.
