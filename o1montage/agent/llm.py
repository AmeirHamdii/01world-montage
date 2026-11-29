"""Tiny OpenAI-compatible chat client. Env: O1M_LLM_URL (base url, e.g. https://api.openai.com/v1), O1M_LLM_KEY, O1M_LLM_MODEL.
Also reads OPENAI_BASE_URL / OPENAI_API_KEY / OPENAI_MODEL. Works with OpenAI, OpenRouter, Groq, Ollama, LM Studio, vLLM, Gemini's OpenAI endpoint.
Local servers (Ollama, LM Studio) need no key: set O1M_LLM_URL only."""
from __future__ import annotations
import json, os, urllib.request


def config():
    url = os.environ.get("O1M_LLM_URL") or os.environ.get("OPENAI_BASE_URL")
    key = os.environ.get("O1M_LLM_KEY") or os.environ.get("OPENAI_API_KEY") or ""
    model = os.environ.get("O1M_LLM_MODEL") or os.environ.get("OPENAI_MODEL") or "gpt-4o-mini"
    if not url and key:
        url = "https://api.openai.com/v1"
    return (url.rstrip("/"), key, model) if url else None


def available():
    return config() is not None


def chat_json(system, user, timeout=90):
    """Return a parsed JSON object from the model, or raise."""
    cfg = config()
    if not cfg:
        raise RuntimeError("no LLM configured")
    url, key, model = cfg
    body = {"model": model, "temperature": 0.7, "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    req = urllib.request.Request(url + "/chat/completions", data=json.dumps(body).encode(), headers=headers)
    data = json.loads(urllib.request.urlopen(req, timeout=timeout).read())
    txt = data["choices"][0]["message"]["content"].strip()
    if txt.startswith("```"):
        txt = txt.strip("`").split("\n", 1)[-1].rsplit("```", 1)[0]
    return json.loads(txt)
