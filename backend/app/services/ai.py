"""AI service abstraction for code summarization.

The provider is selected at runtime. If an OpenAI-compatible API key is
configured (AI_API_KEY), the OpenAI provider is used; otherwise a local
deterministic heuristic provider generates useful summaries so the feature
works out-of-the-box without any secret. No secrets are hardcoded.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

from app.core.config import get_settings


@dataclass
class SummaryResult:
    text: str
    provider: str


class HeuristicProvider:
    """Deterministic, dependency-free summaries derived from parsed metadata."""

    name = "heuristic"

    def summarize_file(self, meta: dict) -> str:
        parts = []
        lang = meta.get("language") or "Unknown"
        parts.append(f"{lang} file `{meta.get('path')}`.")
        funcs = meta.get("functions") or []
        classes = meta.get("classes") or []
        if classes:
            parts.append(f"Defines {len(classes)} class(es): {', '.join(classes[:6])}.")
        if funcs:
            parts.append(f"Defines {len(funcs)} function(s): {', '.join(funcs[:6])}.")
        imports = meta.get("imports") or []
        if imports:
            parts.append(f"Depends on: {', '.join(imports[:6])}.")
        if not funcs and not classes:
            parts.append("Contains no top-level Python definitions.")
        return " ".join(parts)

    def summarize_repository(self, meta: dict) -> str:
        return (
            f"Repository with {meta.get('file_count', 0)} indexed files across "
            f"{meta.get('module_count', 0)} modules, containing "
            f"{meta.get('function_count', 0)} functions and "
            f"{meta.get('class_count', 0)} classes. "
            f"Primary language: {meta.get('primary_language', 'mixed')}. "
            f"Detected {meta.get('relationship_count', 0)} code relationships."
        )

    def summarize_module(self, meta: dict) -> str:
        return (
            f"Module `{meta.get('module')}` groups {meta.get('file_count', 0)} file(s) "
            f"with {meta.get('function_count', 0)} functions and "
            f"{meta.get('class_count', 0)} classes."
        )


class OpenAIProvider:
    """Thin wrapper over an OpenAI-compatible chat completions API."""

    name = "openai"

    def __init__(self, api_key: str, model: str, base_url: str | None):
        self.api_key = api_key
        self.model = model
        self.base_url = (base_url or "https://api.openai.com/v1").rstrip("/")

    def _chat(self, prompt: str) -> str:
        import httpx  # local import so it's optional at import time

        resp = httpx.post(
            f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={
                "model": self.model,
                "messages": [
                    {"role": "system", "content": "You summarize source code concisely."},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.2,
                "max_tokens": 180,
            },
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()

    def summarize_file(self, meta: dict) -> str:
        return self._chat(
            "Summarize this source file in 1-2 sentences.\n"
            f"Path: {meta.get('path')}\nLanguage: {meta.get('language')}\n"
            f"Classes: {meta.get('classes')}\nFunctions: {meta.get('functions')}\n"
            f"Imports: {meta.get('imports')}\n\nCode:\n{(meta.get('source') or '')[:4000]}"
        )

    def summarize_repository(self, meta: dict) -> str:
        return self._chat(f"Summarize this repository in 2-3 sentences:\n{meta}")

    def summarize_module(self, meta: dict) -> str:
        return self._chat(f"Summarize this module in 1 sentence:\n{meta}")


def get_ai_provider():
    settings = get_settings()
    api_key = settings.ai_api_key or os.getenv("AI_API_KEY", "")
    if api_key:
        return OpenAIProvider(api_key, settings.ai_model, settings.ai_base_url)
    return HeuristicProvider()
