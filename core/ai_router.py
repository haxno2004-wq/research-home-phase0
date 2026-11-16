"""Optional AI gateway using only Python's standard library (urllib).
No provider is contacted unless a key is configured and a user runs an AI action.
"""
import json
import os
import urllib.request
import urllib.error
from core.config import load_env
load_env()

PROVIDERS = [
    ("gemini", "GEMINI_API_KEY", "GEMINI_MODEL", "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"),
    ("groq", "GROQ_API_KEY", "GROQ_MODEL", "https://api.groq.com/openai/v1/chat/completions"),
    ("openrouter", "OPENROUTER_API_KEY", "OPENROUTER_MODEL", "https://openrouter.ai/api/v1/chat/completions"),
]

def configured_providers():
    return [name for name, key, model, url in PROVIDERS if os.getenv(key) and os.getenv(model)]

def generate(prompt, system="You are a helpful assistant.", timeout=45):
    errors = []
    for name, key_name, model_name, url in PROVIDERS:
        api_key, model = os.getenv(key_name), os.getenv(model_name)
        if not api_key or not model:
            continue
        body = json.dumps({
            "model": model,
            "messages": [{"role":"system","content":system},{"role":"user","content":prompt}],
            "temperature": 0.4
        }).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers={
            "Authorization": "Bearer " + api_key,
            "Content-Type": "application/json"
        }, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
            return {"provider": name, "text": data["choices"][0]["message"]["content"]}
        except Exception as exc:
            errors.append(name + ": " + str(exc))
    if not configured_providers():
        raise RuntimeError("No AI provider configured. Add a provider key and model to your local .env file.")
    raise RuntimeError("All configured AI providers failed: " + " | ".join(errors))
