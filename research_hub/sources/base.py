"""Shared plumbing for academic data-source adapters.

Rules enforced here (DATA_SOURCES.md, terms verified 2026-11-16):
- Every request identifies HAXNO honestly (User-Agent + contact address).
- Only bibliographic metadata is fetched — never paywalled full text.
- Short timeout; every failure becomes SourceError ("Data unavailable"),
  never a fabricated value.
- Callers must record the source name and retrieval date when storing.
"""
import json
import urllib.error
import urllib.parse
import urllib.request

# TODO(commercial): before any scaled/commercial use, set a monitored real
# contact address and register for free provider API keys where offered.
CONTACT_EMAIL = "haxno@local"
USER_AGENT = (f"HAXNO-ResearchHub/0.5 (local research management tool; "
              f"mailto:{CONTACT_EMAIL})")
TIMEOUT = 20


class SourceError(RuntimeError):
    """The source could not be reached or returned an unexpected response."""


def get_json(url, params=None, not_found_ok=False):
    """GET a JSON document. Returns None on HTTP 404 when not_found_ok."""
    if params:
        url = url + ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    })
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 404 and not_found_ok:
            return None
        if exc.code == 429:
            raise SourceError("rate limited by the provider (HTTP 429) — "
                              "try again in a moment") from exc
        raise SourceError(f"provider returned HTTP {exc.code}") from exc
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError,
            ConnectionError, OSError) as exc:
        raise SourceError(f"could not reach the provider ({exc})") from exc


def clean_doi(doi: str) -> str:
    doi = (doi or "").strip()
    for prefix in ("https://doi.org/", "http://doi.org/", "doi:", "DOI:"):
        if doi.lower().startswith(prefix.lower()):
            doi = doi[len(prefix):]
    return doi.strip()
