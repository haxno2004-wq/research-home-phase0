# Render deployment — Researca private demo

## The actual problem (already diagnosed)

The live service at `https://research-home-phase0.onrender.com` is running the
wrong application. Proof:

```text
GET /health  -> {"status":"ok","service":"haxno-command-center"}
GET /        -> {"detail":"Not Found"}
GET /signin  -> {"detail":"Not Found"}
```

`haxno-command-center` is `api/main.py`. Researca's health endpoint is
`/healthz` and its pages are `/`, `/signin` and `/admin`. The service's **Start
Command** points at the Command Center API, so no Researca route exists.

## Fix it in the Render dashboard (one field)

1. Open <https://dashboard.render.com> and select the `research-home-phase0`
   service → **Settings**.
2. Find **Start Command** and replace it with:

   ```text
   uvicorn research_hub.app:app --host 0.0.0.0 --port $PORT
   ```

3. While in **Settings**, check **Branch** is `research-home-phase0` — the
   repository has no `main` branch. Turn **Auto-Deploy** on.
4. Save, then **Manual Deploy → Deploy latest commit** (or wait for auto-deploy).
5. Wait for the deploy log to say `Application startup complete`, then verify:

   ```text
   GET /healthz  -> 200 {"service":"researca", ...}
   GET /            -> 200 (Research Hub)
   GET /signin      -> 200 (sign-in page)
   GET /admin       -> 401 until signed in (not 404)
   ```

If `/health` still returns `haxno-command-center`, the Start Command did not
change or the old deploy is still live.

## Environment variables

Set these on the Render service (**Environment → Add Environment Variable**):

| Key | Value | Why |
|---|---|---|
| `RH_TRUST_PROXY` | `1` | Render terminates TLS; trusts `X-Forwarded-Proto`/`X-Forwarded-For` so session cookies are `Secure` and rate limits see the visitor IP. |
| `RH_SECRET_KEY` | a random 64+ character value | Keeps the credential vault readable across redeploys. `render.yaml` can generate it for a new Blueprint service. |
| `RH_SETUP_TOKEN` | optional, a long random value (32+ characters) | When set, `/api/auth/setup` requires this token. Strongly recommended before the URL is shared: otherwise the first visitor can claim the owner account. |

`RH_SETUP_TOKEN` is read at request time; after the owner account exists,
`/api/auth/setup` returns `409` regardless of the token.

## First run

1. Open `https://<your-service>.onrender.com/signin`.
2. If `RH_SETUP_TOKEN` is set, enter the same value in the **Setup token** field.
3. Create the owner account. It becomes the administrator and is signed in.
4. The browser lands on `/admin` (Owner administration).
5. Sign out, then use `/signin` to verify the normal log-in form.

The owner can create one-time invitation codes in **Owner administration →
User management**. Researchers register from the **Create account** tab with
that code.

## Routes

| Route | What it is |
|---|---|
| `/` | Researcher Research Hub SPA |
| `/signin` | Standalone sign-in / first-run / invite registration page |
| `/admin` | Owner administration portal (admin only) |
| `/admin/command-center` | Internal operations dashboard (admin only) |
| `/healthz` | Unauthenticated health probe |
| `/api/...` | JSON API |

## Free-tier limits and data persistence

- Render's free web service sleeps after ~15 minutes of inactivity; the first
  request afterwards can take 30–60 seconds.
- The filesystem is **ephemeral**. SQLite (`data/research_hub.db`), uploaded
  documents, backups and the vault key file are lost on redeploy/restart unless
  `RH_SECRET_KEY` is set. This demo is for UI review, not durable storage.
- 750 instance hours per month; no paid add-ons are required.
- The service is public over HTTPS. Only use labelled demo content while it is
  public; do not upload unpublished manuscripts.

## Reproducible setup (optional)

`render.yaml` at the repo root contains the same start command, the health
check and the environment variables. A **New → Blueprint** service created
from the repository uses it automatically. Applying a Blueprint does not
retroactively change an existing manually-created service; edit that service's
Start Command as described above.

## Local verification

```powershell
python -m pytest tests/test_signin_page.py tests/test_owner_portal.py tests/test_research_hub.py -q
node --check research_hub/static/signin.js

python -m uvicorn research_hub.app:app --host 127.0.0.1 --port 8001
# then open http://127.0.0.1:8001/signin
```

Local development stays loopback-only. Binding `0.0.0.0` is only for the
Render start command.
