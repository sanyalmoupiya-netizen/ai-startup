"""Minimal Ollama chat adapter with bounded generation for Colab."""
import os
import requests

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
MODEL = os.getenv("STARTUP_HQ_MODEL", "qwen2.5:3b")
MAX_TOKENS = int(os.getenv("STARTUP_HQ_MAX_TOKENS", "450"))


def chat(system: str, user: str, temperature: float = 0.4,
         max_tokens: int | None = None) -> str:
    """Call Ollama with the default token budget or a task-specific override."""
    response = requests.post(
        f"{OLLAMA_URL}/api/chat",
        json={
            "model": MODEL,
            "stream": False,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens if max_tokens is not None else MAX_TOKENS,
            },
        },
        timeout=600,
    )
    response.raise_for_status()
    return response.json()["message"]["content"]
