from core.registry import get_plugins, get_plugin

def test_five_projects_registered():
    assert {p.id for p in get_plugins()} == {"income", "trading", "content", "digital_products", "research_saas"}

def test_unknown_plugin():
    assert get_plugin("not-a-plugin") is None
