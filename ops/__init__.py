"""HAXNO Ops Desk  -  multi-agent, read-only operations monitoring.

The desk is deliberately split into narrow agents:

- ``sentinel``   -  wraps the existing deterministic watchdog (safe self-heal);
- ``security``   -  defensive, non-destructive configuration checks;
- ``flow``       -  synthetic authenticated journey and latency checks;
- ``data_guard`` -  read-only database, backup and log integrity checks;
- ``master``     -  deduplicates findings, opens/resolves incidents, decides what
                  to notify, and never edits code or research data.

Only :mod:`research_hub.sentinel` may perform allow-listed self-heal actions
(verified backup, expired-session/cache purge, log rotation, bounded restart).
Everything here is standard library only and zero cost.
"""
__version__ = "0.1.0"
