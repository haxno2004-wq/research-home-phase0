"""Data-source adapter framework (Phase 3).

Each provider gets an independent module implementing the same contract:
fetch → normalize → return plain dicts. Failures are surfaced as
sources.base.SourceError and rendered as "Data unavailable" — never as
invented data. See DATA_SOURCES.md for the verified terms per provider.
"""
