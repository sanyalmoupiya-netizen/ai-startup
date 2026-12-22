"""Minimal Ollama chat adapter."""
import os
import requests

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
MODEL = os.getenv("STARTUP_HQ_MODEL", "qwen2.5:3b")

def chat(system: str, user: str, temperature: float = 0.4) -> str:
    response = requests.post(
        f"{OLLAMA_URL}/api/chat",
        json={
            "model": MODEL,
            "stream": False,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "options": {"temperature": temperature},
        },
        timeout=600,
    )
    response.raise_for_status()
    return response.json()["message"]["content"]
