# Deployment runbook — HAXNO Research Hub

Status: **templates only, not executed**. No host, domain, SSH key, TLS
certificate, offsite storage or OpenAlex key is assumed or claimed. Phase 9a
stays blocked until the owner supplies those inputs and the restore drill has
actually run.

These files are host-agnostic: they use a conventional `/opt` install path and
systemd, but they do not name a VPS provider, a domain or a storage vendor.
Replace `<your-domain>`, `<admin-email>`, `<host>` and the paths if your server
differs. Do not put real secrets in this directory.

## What is included

| File | Purpose |
|---|---|
| `Caddyfile` | Public HTTPS listener; reverse-proxies to `127.0.0.1:8001` |
| `caddy.env.example` | `RH_DOMAIN` + `RH_ACME_EMAIL` placeholders for Caddy |
| `haxno.env.example` | Server `.env` with only variables the code reads |
| `systemd/haxno-research-hub.service` | Unprivileged app service, loopback only |
| `systemd/haxno-sentinel.service` + `.timer` | Five-minute deterministic watchdog |
| `systemd/haxno-backup.service` + `.timer` | Nightly verified DB + document archive |
| `systemd/haxno-ops.service` | Optional Ops Desk scheduler |
| `systemd/caddy-haxno.conf` | Caddy systemd drop-in for the env file |
| `sudoers.haxno-sentinel.example` | Narrow optional restart permission |
| `backup.py` | Stdlib archive, verify and restore tool (tested) |

## Owner inputs still required

- A free-tier Linux VPS, reachable over SSH, with capacity confirmed.
- A domain whose DNS you control. No domain is chosen or claimed here.
- A deployment SSH **public** key added to the server. Never send a password.
- A free `OPENALEX_API_KEY` before more than a few active testers. Create it
  yourself; the app never registers one.
- A decision on offsite backup storage: a mounted directory on another machine
  or a provider you have verified. The template does not assume one.
- Legal review of the privacy/terms drafts before public signup. This runbook is
  not legal advice.

## Conventions

```bash
APP_DIR=/opt/haxno-research-hub
DOMAIN=<your-domain>
ACME_EMAIL=<admin-email>
```

The app listens on `127.0.0.1:8001`. Caddy is the only public listener on
`80/443`. Never change the app to `0.0.0.0` and never open port `8001` in the
firewall.

## 1. Preflight on the development machine

Run the full suite and syntax-check the static JavaScript before shipping:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
node --check research_hub\static\app.js
.\.venv\Scripts\python.exe deploy\backup.py --help
```

The last command must print the `backup`, `verify` and `restore` subcommands.
Do not deploy with a red suite or uncommitted changes.

## 2. Create the server account and firewall

Install Python 3.11+, `venv`, `git` and Caddy from your distro or the vendor's
official package repository. Follow the vendor's signature/verification
instructions. **Do not run `curl ... | sh` or any unverified remote installer.**

```bash
sudo adduser haxno
sudo mkdir -p "$APP_DIR"
sudo chown haxno:haxno "$APP_DIR"
```

Add your deployment **public** key to `/home/haxno/.ssh/authorized_keys`
(`700` on `.ssh`, `600` on the file), then verify key login in a second session
before changing SSH configuration. After that, set `PermitRootLogin no` and
`PasswordAuthentication no` in `/etc/ssh/sshd_config`, run `sudo sshd -t`, and
reload SSH.

Open only SSH, HTTP and HTTPS. The command below is for `ufw`; use the
equivalent for your distro if it is not installed:

```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
sudo ufw status verbose
```

Port `8001` must **not** appear in that list.

## 3. Put the code on the server

There is no Git remote in this project yet. Copy the checkout over SSH with
`rsync` (or clone from a private remote once you create one). Exclude local
state and secrets:

```bash
rsync -av \
  --exclude .git --exclude .venv --exclude data --exclude logs \
  --exclude outputs --exclude .env --exclude .handoff \
  ./ haxno@<host>:"$APP_DIR"/
```

Create the virtual environment and install the tiny dependency set:

```bash
sudo -u haxno python3 -m venv "$APP_DIR/.venv"
sudo -u haxno "$APP_DIR/.venv/bin/python" -m pip install --upgrade pip
sudo -u haxno "$APP_DIR/.venv/bin/python" -m pip install -r "$APP_DIR/requirements.txt"
```

No paid dependency or provider is used. If a package fails to install, stop and
report it; do not substitute a paid or native-DLL package.

## 4. Configure the app environment

```bash
cd "$APP_DIR"
sudo -u haxno cp deploy/haxno.env.example .env
sudo -u haxno chmod 600 .env
sudoedit .env
```

At minimum:

- keep `RH_TRUST_PROXY=1` because Caddy is the only listener;
- keep `RH_PAID_MODE=0` for the free beta; set it to `1` before a paid pilot so
  ORCID import is refused and the UI explains why;
- there is no paid-provider switch: the AI router has no paid fallback;
- leave `OPENALEX_API_KEY=` blank until you create the free key;
- leave `RH_RESTART_CMD` commented until the sudoers rule is installed;
- leave `RH_OPS_NOTIFY=log` until a free notification channel is tested.

Create the writable directories with restrictive permissions:

```bash
sudo -u haxno install -d -m 700 data data/documents data/backups logs outputs
```

The app itself creates these on import, but doing it now prevents permission
surprises under `ProtectSystem=strict`.

## 5. Install the systemd units

```bash
cd "$APP_DIR"
sudo install -m 644 deploy/systemd/haxno-research-hub.service /etc/systemd/system/
sudo install -m 644 deploy/systemd/haxno-sentinel.service /etc/systemd/system/
sudo install -m 644 deploy/systemd/haxno-sentinel.timer /etc/systemd/system/
sudo install -m 644 deploy/systemd/haxno-backup.service /etc/systemd/system/
sudo install -m 644 deploy/systemd/haxno-backup.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now haxno-research-hub.service
```

Check the app locally **before** exposing it:

```bash
systemctl status haxno-research-hub.service --no-pager
curl -fsS http://127.0.0.1:8001/healthz
ss -ltnp | grep -E ':(8001|8000|8501)\b'
```

The `ss` line must show `127.0.0.1:8001`, not `0.0.0.0:8001`.

Do **not** start the Sentinel timer yet if you plan to use the Ops Desk
scheduler. Choose one scheduler in section 9.

## 6. Create the first administrator before public exposure

The first-run `/api/auth/setup` endpoint is intentionally open until one
administrator exists. Do not leave it reachable on the public internet.

With Caddy still stopped (or port 443 still closed), open an SSH tunnel from your
machine:

```bash
ssh -N -L 18001:127.0.0.1:8001 haxno@<host>
```

Browse to `http://127.0.0.1:18001`, complete the administrator setup, and sign
in. Stop the tunnel. Then confirm the public listener is not up yet:

```bash
sudo systemctl status caddy --no-pager
```

If Caddy is already running, stop it before completing setup and start it again
afterwards.

## 7. Start Caddy and obtain TLS

Point the domain's A/AAAA records at the server first. Caddy obtains and renews
the certificate automatically once ports 80/443 are reachable.

```bash
cd "$APP_DIR"
sudo install -m 644 deploy/Caddyfile /etc/caddy/Caddyfile
sudo install -m 600 deploy/caddy.env.example /etc/caddy/haxno.env
sudoedit /etc/caddy/haxno.env          # set RH_DOMAIN and RH_ACME_EMAIL
sudo install -d -m 755 /etc/systemd/system/caddy.service.d
sudo install -m 644 deploy/systemd/caddy-haxno.conf \
  /etc/systemd/system/caddy.service.d/haxno.conf
sudo install -d -m 755 -o caddy -g caddy /var/log/caddy
sudo systemctl daemon-reload
```

Validate with the same two variables in the shell (replace the placeholders):

```bash
export RH_DOMAIN='<your-domain>'
export RH_ACME_EMAIL='<admin-email>'
sudo --preserve-env=RH_DOMAIN,RH_ACME_EMAIL \
  caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile
```

Then start Caddy:

```bash
sudo systemctl enable --now caddy
sudo systemctl status caddy --no-pager
sudo journalctl -u caddy -n 50 --no-pager
```

If certificate issuance fails, check DNS, ports 80/443 and the Caddy log. Do not
disable TLS or fall back to plain HTTP.

## 8. Smoke test

Use the real domain and a clean browser:

```bash
curl -fsS "https://$DOMAIN/healthz"
curl -sS -D - -o /dev/null "https://$DOMAIN/" \
  | grep -Ei 'strict-transport|content-security|x-frame|x-content-type|referrer'
```

Then, in the browser:

1. Sign in as the administrator.
2. Create one paper, upload one small non-sensitive test document, and confirm
   it downloads.
3. Check DevTools → Application → Cookies: `rh_session` must be `Secure`,
   `HttpOnly` and `SameSite=Lax`.
4. Check the browser console for errors.
5. Confirm `http://` redirects to `https://` and `/healthz` exposes no user data.

Record the actual results. Do not report a smoke test as passed unless it ran.

## 9. Monitoring: choose one scheduler

The default is the standalone Sentinel timer plus the nightly backup timer:

```bash
sudo systemctl enable --now haxno-sentinel.timer haxno-backup.timer
systemctl list-timers --all | grep -E 'haxno-(sentinel|backup)'
```

The Ops Desk is optional. **Do not run both the Sentinel timer and the Ops
Sentinel agent**, because two schedulers can produce duplicate restart attempts.
If you enable Ops:

```bash
sudo install -m 644 deploy/systemd/haxno-ops.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl disable --now haxno-sentinel.timer
sudo systemctl enable --now haxno-ops.service
```

Alternatively, keep the Sentinel timer and set
`"sentinel": {"enabled": false}` in `ops/config.json` before enabling Ops. The
backup timer is independent and should stay enabled.

Notifications default to `logs/ops_notifications.log` (local only). If you
choose ntfy, Telegram or a webhook, put the secret in `.env`, never in
`ops/config.json`, and run the dry test first:

```bash
sudo -u haxno .venv/bin/python -m ops notify-test
```

A free external uptime monitor is optional and not configured here. If you add
one, point it at `/healthz`; it exposes service status, version, database check,
disk free space and uptime only.

## 10. Backups and the restore drill

The nightly timer runs `deploy/backup.py`, which archives a consistent SQLite
snapshot **and** every uploaded document, with SHA-256 digests and a manifest.
It does not include `.env`, logs, caches, outputs, `ops.db` or `sentinel.db`.

Run one manually and verify it:

```bash
cd "$APP_DIR"
sudo -u haxno .venv/bin/python deploy/backup.py backup --keep 14
ARCHIVE=$(ls -1t data/backups/haxno-backup-*.tar.gz | head -1)
sudo -u haxno .venv/bin/python deploy/backup.py verify --archive "$ARCHIVE"
```

Restore into a throwaway directory and compare real counts:

```bash
cd "$APP_DIR"
DRILL=$(mktemp -d)
sudo chown haxno:haxno "$DRILL"
sudo chmod 700 "$DRILL"
sudo -u haxno .venv/bin/python deploy/backup.py restore \
  --archive "$ARCHIVE" --target "$DRILL"
sudo -u haxno .venv/bin/python -c \
  "import sqlite3; print(sqlite3.connect('$DRILL/research_hub.db').execute('select count(*) from papers').fetchone()[0])"
sudo find "$DRILL/documents" -type f | wc -l
```

Compare the database count and document count with the live app. A restore is
not verified until those numbers match and a test document opens.

For an offsite copy, mount the destination first, then add `--copy-to
<mounted-directory>` to the backup command (and to the service's `ExecStart`,
plus the mount to `ReadWritePaths`). Verify the copy with `verify` and restore
from it once. A copy that has never been restored is not a proven backup.

### Local rehearsal 2026-12-04 (not a production drill)

On Windows, against a copy of the live database:

- archive `haxno-backup-20261204T143137209275Z.tar.gz`: 6 papers, 1 user,
  0 uploaded documents; database SHA-256
  `4d2800c789f331b36e1401c3e93ce9d93adb14823e72dc7dec9aa56448542b86`;
  `quick_check` `ok`; restore counts matched.
- synthetic-document archive `haxno-backup-20261204T143203447732Z.tar.gz`:
  1 test file, 66 bytes; file SHA-256
  `f281c573d21c7d2e6186449b3f5936f9acd8906f2a525065091a7c5d66b3d203`;
  restore hash matched.

This proves the archive/verify/restore path locally, including a document. It
does **not** replace the production restore drill on the VPS, which still needs
the host and a real archive.

### Local rollback rehearsal 2026-12-07 (not a production drill)

On Windows, against a copy of the live database:

- archive A `haxno-backup-20261207T113357334789Z.tar.gz` was taken with 6
  papers and 1 user.
- one record was changed in the copy, then archive B
  `haxno-backup-20261207T113357548752Z.tar.gz` was taken.
- archive A was verified and restored into a throwaway directory: `quick_check`
  `ok`, the changed title reverted to its archive-A value, counts matched
  (6 papers / 1 user), database SHA-256
  `dec22423ec3fdb82baf22df9c6146d958a335522e72954d78a4c227c650b4958`.

This proves rollback to an earlier archive locally. It does not replace a
production rollback test on the VPS.

### Live restore

Take a pre-restore backup first, stop the service, and never restore over a
running database:

```bash
cd "$APP_DIR"
sudo systemctl stop haxno-research-hub.service
sudo -u haxno .venv/bin/python deploy/backup.py backup --keep 14
sudo -u haxno mv data/research_hub.db data/research_hub.db.pre-restore
sudo -u haxno mv data/documents data/documents.pre-restore
sudo -u haxno .venv/bin/python deploy/backup.py restore \
  --archive "$ARCHIVE" --target data --force
sudo systemctl start haxno-research-hub.service
curl -fsS http://127.0.0.1:8001/healthz
```

Keep the `.pre-restore` copies until a new backup and a smoke test pass. The
archive retains only the newest 14 by default; old archives are deleted only by
`prune_backups`, never by Sentinel.

## 11. Optional Sentinel restart

Leave this off until the service is stable and you have tested the command by
hand. The rule is deliberately narrow:

```bash
sudo visudo -cf deploy/sudoers.haxno-sentinel.example
sudo install -m 0440 -o root -g root deploy/sudoers.haxno-sentinel.example \
  /etc/sudoers.d/haxno-sentinel
```

Then uncomment `RH_RESTART_CMD` in `.env` with the exact service name and
restart the Sentinel timer. The command is a JSON array and is never run through
a shell. Never grant unrestricted sudo.

## 12. Rollback

Back up first. Then deploy the previous tag/commit, reinstall dependencies if
they changed, restart, and run the smoke test:

```bash
cd "$APP_DIR"
git status --short
git checkout <previous-tag-or-commit>
sudo -u haxno .venv/bin/python -m pip install -r requirements.txt
sudo systemctl restart haxno-research-hub.service
curl -fsS http://127.0.0.1:8001/healthz
```

If a schema change is involved, restore the pre-deploy backup using the live
restore procedure above. Rehearse this on staging before beta; do not assume it
works in production.

## 13. Security checklist

- [ ] SSH keys only; root login and password auth disabled after key login works.
- [ ] Firewall allows only 22/80/443; `8001`, `8000` and `8501` are not public.
- [ ] App binds `127.0.0.1:8001`; Caddy is the only public listener.
- [ ] `.env` is `600`, owned by `haxno`, and absent from git.
- [ ] `RH_TRUST_PROXY=1` only because Caddy is trusted and loopback-only.
- [ ] TLS certificate issued; HTTP redirects to HTTPS; HSTS present.
- [ ] `rh_session` is Secure, HttpOnly, SameSite=Lax.
- [ ] First administrator created before public exposure.
- [ ] Invite-only; no open signup, public profiles, follower counts, likes or comments.
- [ ] `RH_RESTART_CMD` only with the narrow sudoers rule and a tested command.
- [ ] Backups verified and one **production** restore drill completed from the
  same archive. Local restore and rollback rehearsals were completed on
  2026-12-04 and 2026-12-07; the VPS drill is still pending.
- [ ] Ops notifications tested; no secret in `ops/config.json`.
- [ ] `RH_PAID_MODE=0` for the free beta; set to `1` before any paid pilot, or
  attach a written ORCID licence/permission.
- [ ] Privacy/terms drafts reviewed by the owner/legal before public signup.

## 14. Honest exit gate for Phase 9a

Phase 9a is **not complete** until all of these are true:

- a real host, domain, SSH key and TLS certificate exist;
- the first administrator was created before exposure;
- the full suite is green on the deployed commit;
- a restore from a real backup was executed and matched the live counts;
- Sentinel ran healthily for three consecutive days;
- a clean-browser smoke test passed over HTTPS;
- privacy/terms drafts have owner/legal review;
- no critical/high security finding is open.

Until then, this directory is preparation, not a deployment. Do not announce a
public URL or claim beta availability.
