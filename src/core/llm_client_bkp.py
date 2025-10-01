from __future__ import annotations
import os
from typing import List, Dict
import httpx
from dotenv import load_dotenv

load_dotenv(override=True)

PROVIDER = (os.getenv("PROVIDER") or "ollama").strip().lower()
MODEL = (os.getenv("MODEL") or "mistral:latest").strip()
OLLAMA_HOST = (os.getenv("OLLAMA_HOST") or "http://localhost:11434").strip()
OPENAI_API_KEY = (os.getenv("OPENAI_API_KEY") or "").strip()
TIMEOUT_S = int(os.getenv("TIMEOUT_S") or "60")
LOG_LEVEL = (os.getenv("LOG_LEVEL") or "INFO").strip()
OUTPUT_DIR = os.getenv("OUTPUT_DIR")

Message = Dict[str, str]

def chat(messages: List[Message], timeout: int = TIMEOUT_S) -> str:
    if not isinstance(messages, list) or not messages:
        raise ValueError (
            "message must be a non-empty list of {'role', 'content'} dicts"
        )
    if PROVIDER == "ollama":
        url = f"{OLLAMA_HOST.rstrip('/')}/api/chat"
        payload = {"model": MODEL, "messages": messages, "stream": False}
        with httpx.Client(timeout=timeout) as client:
            r = client.post(url, json=payload)
            r.raise_for_status()
            data = r.json()
            msg = (data.get("message") or {}).get("content")
            if not msg:
                raise RuntimeError(
                    "Ollama returned empty content. Check the Model and Host"
                )
            return msg
    elif PROVIDER == "openai":
        if not OPENAI_API_KEY:
            raise RuntimeError("OPENAI_API_KEY is not set")
        url = "https://api.openai.com/v1/chat/completions"
        headers = {"Authorization": f"Bearer {OPENAI_API_KEY}", "Content-Type": "application/json"}
        payload = {"model": MODEL, "messages": messages, "temperature": 0}
        with httpx.Client(timeout=timeout) as client:
            r = client.post(url, headers=headers, json=payload)
            r.raise_for_status()
            data = r.json()
            choices = (data.get("choices") or [{}])[0].get("message", {}).get("content")
            if not choices:
                raise RuntimeError(
                    "OpenAI returned empty content. Check the Model and API Key"
                )
            return choices
    else:
        raise NotImplementedError("Unsupported PROVIDER. Use 'ollama' or 'openai'.")