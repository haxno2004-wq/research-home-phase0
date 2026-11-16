"""Module registry.

Built-in modules are imported directly (fast, type-checked). Any additional
folder in modules/ that contains a valid manifest.json is discovered
automatically — that is the plugin system for future projects:

    modules/<new_project>/manifest.json  ->  {"id", "name", "description",
                                              "entrypoint": "modules.<id>.agent:run",
                                              "schedule": [{"name", "cron"}]}

Folders starting with "_" (like _template) are ignored.
"""
import json
from dataclasses import dataclass, field
from importlib import import_module
from pathlib import Path

from modules.income.agent import run as income_run
from modules.trading.agent import run as trading_run
from modules.content.agent import run as content_run
from modules.digital_products.agent import run as digital_products_run
from modules.research_saas.agent import run as research_saas_run

ROOT = Path(__file__).resolve().parent.parent
MODULES_DIR = ROOT / "modules"


@dataclass
class Plugin:
    id: str
    name: str
    description: str
    run: object                    # callable(payload) -> dict
    source: str = "builtin"        # builtin | manifest
    schedule: list = field(default_factory=list)
    link: str | None = None        # optional external UI (e.g. Research Hub)

    def to_dict(self):
        return {"id": self.id, "name": self.name, "description": self.description,
                "source": self.source, "schedule": self.schedule, "link": self.link}


def _manifest_by_id():
    """Parse every modules/*/manifest.json into {id: manifest} (invalid ones skipped)."""
    manifests = {}
    if not MODULES_DIR.is_dir():
        return manifests
    for folder in sorted(MODULES_DIR.iterdir()):
        if folder.name.startswith("_") or not folder.is_dir():
            continue
        manifest_path = folder / "manifest.json"
        if not manifest_path.is_file():
            continue
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
        except (json.JSONDecodeError, OSError, UnicodeDecodeError):
            continue
        if isinstance(manifest, dict) and manifest.get("id"):
            manifests[manifest["id"]] = manifest
    return manifests


def _placeholder_run(payload):
    return {"message": "Module registered from its manifest but has no working "
                       "entrypoint yet. Implement modules/<id>/agent.py."}


def _resolve_entrypoint(entrypoint):
    """Import 'modules.some.agent:run' -> the run function, or None if broken."""
    if not entrypoint or ":" not in entrypoint:
        return None
    module_name, _, func_name = entrypoint.partition(":")
    try:
        return getattr(import_module(module_name), func_name)
    except Exception:  # noqa: BLE001 - a broken future module must not kill the hub
        return None


def get_plugins():
    manifests = _manifest_by_id()

    def meta(module_id, default_name, default_description):
        m = manifests.get(module_id, {})
        return (m.get("name", default_name),
                m.get("description", default_description),
                m.get("schedule", []))

    name, description, schedule = meta(
        "income", "Income Workflows",
        "Organise and validate income ideas and repeatable workflows.")
    builtin = [
        Plugin("income", name, description, income_run, schedule=schedule),
    ]
    name, description, schedule = meta(
        "trading", "Paper Trading Lab",
        "Analyse an OHLCV CSV and produce educational paper-trading signals. No live orders.")
    builtin.append(Plugin("trading", name, description, trading_run, schedule=schedule))
    name, description, schedule = meta(
        "content", "Faceless Content Studio",
        "Create a structured brief for a faceless content workflow.")
    builtin.append(Plugin("content", name, description, content_run, schedule=schedule))
    name, description, schedule = meta(
        "digital_products", "Digital Product Factory",
        "Turn a topic into a product validation and production checklist.")
    builtin.append(Plugin("digital_products", name, description,
                          digital_products_run, schedule=schedule))
    name, description, schedule = meta(
        "research_saas", "Academic Research SaaS",
        "Plan research workflows, literature review and computational experiments.")
    builtin.append(Plugin("research_saas", name, description,
                          research_saas_run, schedule=schedule))

    known = {p.id for p in builtin}
    for p in builtin:
        p.link = manifests.get(p.id, {}).get("link")
    extra = []
    for module_id, manifest in manifests.items():
        if module_id in known:
            continue
        extra.append(Plugin(
            id=module_id,
            name=manifest.get("name", module_id),
            description=manifest.get("description", ""),
            run=_resolve_entrypoint(manifest.get("entrypoint")) or _placeholder_run,
            source="manifest",
            schedule=manifest.get("schedule", []),
            link=manifest.get("link"),
        ))
    return builtin + extra


def get_plugin(module_id):
    return next((p for p in get_plugins() if p.id == module_id), None)
