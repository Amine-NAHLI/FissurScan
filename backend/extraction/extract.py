"""Note extraction runtime (F5, C5).

Local inference uses Ollama (`qwen2.5:3b`) when available. The LoRA adapter in
`models/extraction/` is loaded later; this module already validates JSON and
retries once. Tests inject `generate_fn` so they do not need Ollama.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Any

from backend.extraction.schema import (
    SYSTEM_PROMPT,
    is_valid_extraction,
    parse_and_normalize,
)

GenerateFn = Callable[[str], str]


class ExtractionError(RuntimeError):
    """Raised when extraction cannot produce a valid JSON object."""


def ollama_available(timeout_s: float = 1.5) -> bool:
    base = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    try:
        with urllib.request.urlopen(f"{base}/api/tags", timeout=timeout_s) as resp:
            return 200 <= int(resp.status) < 300
    except (urllib.error.URLError, TimeoutError, ValueError):
        return False


def generate_with_ollama(note: str, timeout_s: float = 60.0) -> str:
    base = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    model = os.environ.get("OLLAMA_MODEL", "qwen2.5:3b")
    payload = {
        "model": model,
        "stream": False,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": note},
        ],
        "options": {"temperature": 0},
    }
    request = urllib.request.Request(
        f"{base}/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout_s) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise ExtractionError(
            "Ollama injoignable. Installer Ollama puis `ollama pull qwen2.5:3b`."
        ) from exc
    message = body.get("message") if isinstance(body, dict) else None
    content = message.get("content") if isinstance(message, dict) else None
    if not isinstance(content, str) or not content.strip():
        raise ExtractionError("Reponse Ollama vide.")
    return content


def extract_note(
    note: str,
    generate_fn: GenerateFn | None = None,
    retry: bool = True,
) -> dict[str, Any]:
    """Extract F5 JSON from a free-text inspection note.

    Returns `{ouvrage, zone, largeur_declaree, evolution, missing}`.
    Unknown fields are null and listed in `missing` (F11).
    """
    text = (note or "").strip()
    if not text:
        raise ExtractionError("Note vide.")

    generator = generate_fn
    if generator is None:
        generator = generate_with_ollama

    raw = generator(text)
    parsed = parse_and_normalize(raw)
    if parsed is None and retry:
        raw = generator(text)
        parsed = parse_and_normalize(raw)
    if parsed is None or not is_valid_extraction(parsed):
        raise ExtractionError("JSON d extraction invalide apres validation.")
    parsed["raw"] = raw
    parsed["source"] = "injected" if generate_fn is not None else "ollama"
    return parsed
