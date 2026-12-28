from __future__ import annotations

# Free-model/provider presets. No keys are bundled; keys come from env at runtime.
# Ollama models run locally (free, no API key) via its OpenAI-compatible API.
PRESETS = {
    "deepseek": {
        "base_url": "https://api.deepseek.com",
        "model": "deepseek-chat",
        "api_key_env": "DEEPSEEK_API_KEY",
        "note": "Official DeepSeek API (key required).",
    },
    "deepseek-reasoner": {
        "base_url": "https://api.deepseek.com",
        "model": "deepseek-reasoner",
        "api_key_env": "DEEPSEEK_API_KEY",
        "note": "Official DeepSeek reasoner (key required).",
    },
    "ollama": {
        "base_url": "http://127.0.0.1:11434/v1",
        "model": "llama3.2",
        "api_key_env": "",
        "note": "Local Ollama, free, no key. Run: ollama pull llama3.2",
    },
    "openrouter-free": {
        "base_url": "https://openrouter.ai/api/v1",
        "model": "deepseek/deepseek-chat-v3-0324:free",
        "api_key_env": "OPENROUTER_API_KEY",
        "note": "OpenRouter free tier (key required).",
    },
    "groq": {
        "base_url": "https://api.groq.com/openai/v1",
        "model": "llama-3.3-70b-versatile",
        "api_key_env": "GROQ_API_KEY",
        "note": "Groq free tier (key required).",
    },
}

# Catalog of popular free/local models (for ollama pull / provider model names).
FREE_MODELS = [
    ("ollama", "llama3.2", "Meta Llama 3.2 (local, free)"),
    ("ollama", "qwen2.5:7b", "Qwen 2.5 7B (local, free)"),
    ("ollama", "deepseek-r1:7b", "DeepSeek-R1 distilled 7B (local, free)"),
    ("ollama", "mistral", "Mistral (local, free)"),
    ("ollama", "phi3", "Phi-3 (local, free/small)"),
    ("deepseek", "deepseek-chat", "DeepSeek Chat API"),
    ("deepseek-reasoner", "deepseek-reasoner", "DeepSeek Reasoner API"),
    ("openrouter-free", "deepseek/deepseek-chat-v3-0324:free", "OpenRouter free DeepSeek"),
    ("groq", "llama-3.3-70b-versatile", "Groq Llama 3.3 70B (free tier)"),
]

def list_presets() -> list[dict]:
    out = []
    for name, cfg in PRESETS.items():
        out.append({"name": name, **cfg})
    return out

def preset(name: str) -> dict:
    key = (name or "").strip().lower()
    if key not in PRESETS:
        raise KeyError(f"unknown preset {name!r}; choices: {', '.join(PRESETS)}")
    return dict(PRESETS[key])

def render_models() -> str:
    lines = ["DeepSeek Harness - free model/provider presets", ""]
    lines.append("Presets (use --preset <name> with run, or copy into spec.json):")
    for p in list_presets():
        lines.append(f"- {p['name']}: model={p['model']} base_url={p['base_url']} key_env={p['api_key_env'] or '(none)'}")
        lines.append(f"  {p['note']}")
    lines.append("")
    lines.append("Local free models (Ollama): ollama pull <model>  e.g. ollama pull llama3.2")
    for prov, model, desc in FREE_MODELS:
        lines.append(f"- [{prov}] {model} - {desc}")
    lines.append("")
    lines.append("No API keys are bundled. Set the env var shown per preset at runtime.")
    return "\n".join(lines)
