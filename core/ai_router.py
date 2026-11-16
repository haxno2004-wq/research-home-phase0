"""Optional AI gateway using only Python's standard library (urllib).

Provider order is fixed: Gemini -> Groq -> OpenRouter.
A local Ollama server can be tried first by setting ENABLE_LOCAL_LLM=true
and OLLAMA_MODEL (e.g. qwen3:4b) in .env — no API key needed.
No provider is contacted unless configured; no paid fallback exists.
"""
import json
import os
import urllib.request
import urllib.error
from dataclasses import dataclass

from core.config import load_env

load_env()


@dataclass(frozen=True)
class Provider:
    name: str
    key_env: str
    model_env: str
    url: str


PROVIDERS = [
    Provider("gemini", "GEMINI_API_KEY", "GEMINI_MODEL",
             "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"),
    Provider("groq", "GROQ_API_KEY", "GROQ_MODEL",
             "https://api.groq.com/openai/v1/chat/completions"),
    Provider("openrouter", "OPENROUTER_API_KEY", "OPENROUTER_MODEL",
             "https://openrouter.ai/api/v1/chat/completions"),
]

OLLAMA_URL = "http://127.0.0.1:11434/v1/chat/completions"


def _env(key: str) -> str:
    return os.getenv(key, "").strip()


def _provider_ready(provider: Provider) -> bool:
    return bool(_env(provider.key_env)) and bool(_env(provider.model_env))


def local_llm_enabled() -> bool:
    return _env("ENABLE_LOCAL_LLM").lower() == "true" and bool(_env("OLLAMA_MODEL"))


def configured_providers():
    """Names of cloud providers that have both a key and a model configured."""
    return [p.name for p in PROVIDERS if _provider_ready(p)]


def provider_status():
    """Diagnostics for the dashboard: which providers are configured."""
    status = []
    if local_llm_enabled():
        status.append({"name": "ollama", "configured": True, "kind": "local"})
    for p in PROVIDERS:
        status.append({"name": p.name, "configured": _provider_ready(p),
                       "kind": "cloud-free-tier"})
    return status


def _post_chat(url, body, api_key=None, timeout=45):
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = "Bearer " + api_key
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"),
                                 headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as response:
        data = json.loads(response.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"]


def _try_provider(name, url, model, api_key, prompt, system, timeout):
    text = _post_chat(url, {
        "model": model,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": prompt}],
        "temperature": 0.4,
    }, api_key=api_key, timeout=timeout)
    return {"provider": name, "text": text}


def generate(prompt, system="You are a helpful assistant.", timeout=45):
    """Try configured providers in order. Never raises; always returns:

    {"success": bool, "provider": str|None, "text": str|None,
     "error": str|None, "providers_tried": [names]}
    """
    errors, tried = [], []

    if local_llm_enabled():
        tried.append("ollama")
        try:
            result = _try_provider("ollama", OLLAMA_URL, _env("OLLAMA_MODEL"),
                                   None, prompt, system, timeout)
            result.update({"success": True, "error": None, "providers_tried": tried})
            return result
        except Exception as exc:  # noqa: BLE001 - one provider failing must not stop the chain
            errors.append("ollama: " + str(exc))

    for provider in PROVIDERS:
        if not _provider_ready(provider):
            continue
        tried.append(provider.name)
        try:
            result = _try_provider(provider.name, provider.url, _env(provider.model_env),
                                   _env(provider.key_env), prompt, system, timeout)
            result.update({"success": True, "error": None, "providers_tried": tried})
            return result
        except Exception as exc:  # noqa: BLE001
            errors.append(provider.name + ": " + str(exc))

    if not tried:
        error = ("No AI provider configured. Add a provider key and model to your "
                 "local .env file, or set ENABLE_LOCAL_LLM=true with OLLAMA_MODEL.")
    else:
        error = "All configured AI providers failed: " + " | ".join(errors)
    return {"success": False, "provider": None, "text": None,
            "error": error, "providers_tried": tried}
