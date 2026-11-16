# HAXNO AI Command Center

A lightweight Windows 11 command centre for five independent project modules:
1. Income workflows
2. Quantitative paper trading (CSV-driven; no broker orders)
3. Faceless content production
4. Digital product production
5. Academic research SaaS

The laptop runs Python, SQLite, the dashboard and orchestration. Cloud model APIs are optional and configurable. No local LLM is required. No paid provider is configured as an automatic fallback.

## Hardware profile

Designed for an 8 GB RAM Windows laptop. Run one job at a time. Do not install large local models. The RTX 1080 is not required.

## 1. Install prerequisites

Install:
- Python 3.11 or 3.12 (64-bit) from https://www.python.org/downloads/windows/
  - During installation, tick **Add Python to PATH**.
- Git for Windows (optional): https://git-scm.com/download/win

Restart PowerShell after installing Python. Verify:

```powershell
py --version
```

## 2. Extract and set up

Extract the ZIP to a writable folder, for example `C:\HAXNO_AI_Command_Center`.
Open PowerShell in that folder and run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\scripts\install.ps1
```

The installer creates `.venv`, installs the small dependency set, creates the SQLite database and copies `.env.example` to `.env` if needed.

If PowerShell blocks scripts, use:
```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m core.init_db
```

## 3. Configure free cloud AI (optional)

Open `.env` in Notepad. Add keys from provider dashboards only if you want AI-generated text:
- Gemini API: https://aistudio.google.com/app/apikey
- Groq: https://console.groq.com/keys
- OpenRouter: https://openrouter.ai/settings/keys

Set a valid model ID currently offered by each provider. Model catalogues and free-tier quotas change; check the provider's own console/docs before entering model names. Example structure:

```dotenv
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=your_current_gemini_flash_model
GROQ_API_KEY=your_key_here
GROQ_MODEL=your_current_groq_model
OPENROUTER_API_KEY=your_key_here
OPENROUTER_MODEL=your_current_free_model_id
```

Leave unused keys and model names blank. The router tries configured providers in order:
**Gemini → Groq → OpenRouter**. It handles provider errors and continues to the next configured provider. If all are unavailable, the task returns a clear error; it does not silently use a paid model. The router does not guarantee quota or uptime.

Security:
- Never paste API keys into chat, source files or screenshots.
- `.env` is excluded by `.gitignore`.
- Free API tiers may have data-use terms that differ from paid tiers. Do not send confidential, unpublished, personally identifying, or client data unless you have checked the provider's current terms and have permission.

## 4. Launch

Run:
```powershell
.\scripts\start_dashboard.ps1
```
Then open `http://localhost:8501` if it does not open automatically.

Optional API:
```powershell
.\scripts\start_api.ps1
```
API docs: `http://127.0.0.1:8000/docs`

## 5. Run checks

```powershell
.\scripts\run_tests.ps1
```

Or:
```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

## 6. What works in this starter build

- Dashboard with system resource status, project status and AI connectivity test.
- SQLite persistence for projects and task runs.
- Plugin/module registry with five built-in projects.
- AI gateway with provider fallback and no paid fallback.
- Task-run recording and basic scheduler entry point.
- Paper-trading signal calculation from a local CSV (SMA + breakout example).
- Each other project has a working scaffold agent that creates a structured task brief and can optionally ask the AI gateway to draft content.
- Tests for database, registry, trading calculations and provider selection.

## 7. What is intentionally not automated yet

This is a runnable foundation, not a magic money-making machine or a finished production SaaS. You must still connect lawful data sources, review outputs, and build/test each business workflow. No automatic publishing, payments, live trades, financial advice, journal submission, or web scraping is enabled.

### Paper trading CSV

Use columns:
`date,open,high,low,close,volume`

Example:
```csv
date,open,high,low,close,volume
2026-01-01,100,102,99,101,10000
2026-01-02,101,104,100,103,12000
```

In the dashboard, upload your CSV in the Paper Trading section. Signals are illustrative strategy research only. They do not include fees, slippage, corporate actions, survivorship bias, or broker execution and must not be used as a live-trading instruction.

## 8. Resource guidance for 8 GB RAM

- Keep only one dashboard and one API process open.
- Schedule one job at a time.
- Avoid local LLMs, local image-generation models and large video models.
- Close browser tabs and heavy applications during batch jobs.
- Keep at least 15 GB free disk space.
- Back up `data/` and `outputs/` regularly. Stop the app before manually copying the SQLite database.

## 9. Folder map

```text
HAXNO_AI_Command_Center/
  core/                 database, AI router, registry, task runner
  modules/              five project plugins
  dashboard/            Streamlit UI
  api/                  optional FastAPI service
  tests/                automated tests
  scripts/              Windows setup and launch scripts
  data/                 SQLite database and sample CSV
  outputs/              generated drafts and reports
  logs/                 application logs
  .env.example          provider configuration template
```

## 10. Next development milestones

1. Verify this base build and AI keys.
2. Build the income workflow around one specific product/service and validate demand.
3. Add trusted market-data adapters and robust backtesting before expanding paper trading.
4. Add content templates and a manual approval queue.
5. Add digital-product export templates.
6. Build the research SaaS around one narrow user problem, then add authentication and hosted deployment only after local validation.

Do not add paid hosting or paid APIs unless you explicitly decide to change the zero-cost constraint.
