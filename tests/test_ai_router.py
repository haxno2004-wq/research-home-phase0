from core.ai_router import configured_providers, PROVIDERS

def test_provider_order_and_no_paid_fallback():
    assert [p.name for p in PROVIDERS] == ["gemini", "groq", "openrouter"]
    assert all("paid" not in p.name for p in PROVIDERS)

def test_no_provider_when_env_empty(monkeypatch):
    for p in PROVIDERS:
        monkeypatch.delenv(p.key_env, raising=False)
        monkeypatch.delenv(p.model_env, raising=False)
    assert configured_providers() == []
