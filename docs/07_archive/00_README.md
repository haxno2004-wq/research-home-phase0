# Unified Local AI Command Center — Master Blueprint

**Owner:** You (Aeronautical Eng. graduate, basic coding) · **Budget:** ₹0/month · **Runs 100% locally (Windows)**

This folder is the design phase of the system. Each doc maps to one phase of the build:

| Doc | Phase | What's inside |
|---|---|---|
| `01_tech_stack.md` | Phase 1 | Exact free tools to install, model ladder by RAM/VRAM, install commands |
| `02_architecture.md` | Phase 2 | System diagram, folder structure, plugin manifest spec, hub API contract, DB schema |
| `03_module_blueprints.md` | Phase 3 | Modules 0–5 in detail: trading rules + gatekeeper thresholds, content pipeline, product factory, SaaS features + 4-tier pricing |
| `04_roadmap_8weeks.md` | Phase 4 | Week-by-week build plan with Definition of Done, validation-first ordering, kill criteria |

## Ground rules (read once)

1. **₹0/month** = every tool is open-source or a permanent free tier. No trials that expire into paywalls.
2. **Human-in-the-loop gates.** Agents produce; you approve publishing/trading/anything that touches the outside world. This keeps you platform-compliant and protects your accounts.
3. **Everything logs to the hub.** An agent that doesn't call `hub.log()` / `hub.metric()` is considered broken. The dashboard is the single source of truth.
4. **Honest expectations.** Trading is risky (no strategy is guaranteed — we optimize expectancy, not win rate). SEO/income projects take 6–12 months. The SaaS is a 3–6 month build. The plan front-loads the *fastest-visible* wins so you stay motivated.
5. **Compliance flags are marked ⚠️** wherever platform ToS or regulations (SEBI algo rules, FTC/ASCI disclosure, marketplace scraping limits) apply. Read every ⚠️ before going live with anything.

## Quickstart (Day 1 checklist)

```powershell
# 1. Install base tools (Windows)
winget install Python.Python.3.12
winget install astral-sh.uv
winget install Gyan.FFmpeg
winget install Ollama.Ollama

# 2. Pull models (sizes adapt to your RAM/VRAM — see 01_tech_stack.md)
ollama pull qwen3:8b
ollama pull nomic-embed-text

# 3. Create the workspace
cd "C:\Users\HAXNO\Documents\Default Project\ai-command-center"
uv sync                              # creates .venv from pyproject.toml
uv run streamlit run hub\ui\app.py   # dashboard at http://localhost:8501
```
