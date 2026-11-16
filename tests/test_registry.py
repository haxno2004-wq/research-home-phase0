import json
from pathlib import Path

from core.registry import get_plugins, get_plugin, MODULES_DIR


def test_five_builtin_plugins_registered():
    ids = {p.id for p in get_plugins() if p.source == "builtin"}
    assert ids == {"income", "trading", "content", "digital_products", "research_saas"}


def test_unknown_plugin():
    assert get_plugin("not-a-plugin") is None


def test_builtin_manifests_are_valid_and_aligned():
    for plugin in get_plugins():
        if plugin.source != "builtin":
            continue
        manifest_path = MODULES_DIR / plugin.id / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        assert manifest["id"] == plugin.id
        assert manifest["entrypoint"] == f"modules.{plugin.id}.agent:run"
        for job in manifest.get("schedule", []):
            assert len(job["cron"].split()) == 5


def test_template_folder_is_ignored_by_discovery():
    template = MODULES_DIR / "_template"
    assert (template / "manifest.json").exists()
    assert all(not p.id.startswith("_") for p in get_plugins())


def test_manifest_only_module_is_discovered(tmp_path, monkeypatch):
    """A future project needs only a manifest folder to appear in the registry."""
    fake_modules = tmp_path / "modules"
    folder = fake_modules / "m6_future"
    folder.mkdir(parents=True)
    (folder / "manifest.json").write_text(json.dumps({
        "id": "m6_future", "name": "Future Project",
        "description": "discovered from manifest",
        "entrypoint": "modules.m6_future.agent:run", "schedule": [],
    }), encoding="utf-8")
    monkeypatch.setattr("core.registry.MODULES_DIR", fake_modules)
    plugins = get_plugins()
    future = [p for p in plugins if p.id == "m6_future"]
    assert future and future[0].source == "manifest"
    assert future[0].run({})["message"]  # placeholder run works even without agent.py


def test_plugin_to_dict_is_json_safe():
    for plugin in get_plugins():
        data = plugin.to_dict()
        json.dumps(data)  # must not raise (no callables inside)
