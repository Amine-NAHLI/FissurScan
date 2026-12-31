"""Note extraction runtime (F5, C5).

Inference order when `generate_fn` is omitted:
1. Ollama `qwen2.5:3b` few-shot if the model is pulled (selected on validation).
2. Merged LoRA GGUF in Ollama (`fissurscan-extract`) if imported.
3. LoRA/PEFT if a GPU can hold the 3B base and the adapter is present.
4. Deterministic rules fallback, labeled `source: "regles"`.

Tests inject `generate_fn` so they do not need a local model.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Any

from dotenv import load_dotenv

from backend.config import DATA_DIR, ROOT_DIR
from backend.extraction.lora_runtime import generate_with_lora, peft_available
from backend.extraction.rules import generate_with_rules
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


def ollama_model_ready(timeout_s: float = 1.5, model: str | None = None) -> bool:
    base = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    expected = model or os.environ.get("OLLAMA_MODEL", "qwen2.5:3b")
    try:
        with urllib.request.urlopen(f"{base}/api/tags", timeout=timeout_s) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError):
        return False
    models = body.get("models") if isinstance(body, dict) else None
    if not isinstance(models, list):
        return False
    names = []
    for item in models:
        if isinstance(item, dict):
            names.append(str(item.get("name") or item.get("model") or ""))
    return any(name == expected or name.startswith(f"{expected}:") or expected in name for name in names)


def ollama_lora_model() -> str:
    return os.environ.get("OLLAMA_LORA_MODEL", "fissurscan-extract")


def ollama_lora_ready(timeout_s: float = 1.5) -> bool:
    return ollama_model_ready(timeout_s=timeout_s, model=ollama_lora_model())


TRAIN_NOTES_PATH = DATA_DIR / "fictif" / "notes_inspection" / "train_300.jsonl"
_FEWSHOT_MESSAGES: list[dict[str, str]] | None = None


def fewshot_messages(limit: int = 4) -> list[dict[str, str]]:
    """First train notes only. The handwritten test split is never included."""
    global _FEWSHOT_MESSAGES
    if _FEWSHOT_MESSAGES is not None:
        return _FEWSHOT_MESSAGES
    messages: list[dict[str, str]] = []
    if TRAIN_NOTES_PATH.is_file():
        for line in TRAIN_NOTES_PATH.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            expected = row.get("expected_json")
            if not isinstance(expected, dict):
                continue
            messages.append({"role": "user", "content": str(row.get("note") or "")})
            messages.append(
                {"role": "assistant", "content": json.dumps(expected, ensure_ascii=False)}
            )
            if len(messages) >= limit * 2:
                break
    _FEWSHOT_MESSAGES = messages
    return messages


def _ollama_chat(note: str, model: str, fewshot: bool, timeout_s: float) -> str:
    base = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    if fewshot:
        messages.extend(fewshot_messages())
    messages.append({"role": "user", "content": note})
    payload = {
        "model": model,
        "stream": False,
        "format": "json",
        "messages": messages,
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
    except (urllib.error.URLError, TimeoutError) as exc:
        raise ExtractionError(
            "Ollama injoignable ou trop lent. Vérifier `ollama pull qwen2.5:3b`."
        ) from exc
    message = body.get("message") if isinstance(body, dict) else None
    content = message.get("content") if isinstance(message, dict) else None
    if not isinstance(content, str) or not content.strip():
        raise ExtractionError("Reponse Ollama vide.")
    return content


def generate_with_ollama(note: str, timeout_s: float = 120.0) -> str:
    model = os.environ.get("OLLAMA_MODEL", "qwen2.5:3b")
    return _ollama_chat(note, model=model, fewshot=True, timeout_s=timeout_s)


def generate_with_ollama_lora(note: str, timeout_s: float = 120.0) -> str:
    """Merged LoRA GGUF, no few-shot: same protocol as the Colab LoRA eval."""
    return _ollama_chat(note, model=ollama_lora_model(), fewshot=False, timeout_s=timeout_s)


def resolve_generator() -> tuple[GenerateFn, str]:
    """Pick the validated few-shot path, then other available local backends."""
    load_dotenv(ROOT_DIR / ".env")
    forced = os.environ.get("FISSURSCAN_EXTRACT_BACKEND", "auto").strip().lower()
    if forced == "lora":
        if not peft_available():
            raise ExtractionError(
                "Backend LoRA demande, mais l'adaptateur, le GPU ou transformers/peft est absent."
            )
        return generate_with_lora, "lora"
    if forced == "lora_gguf":
        if not ollama_lora_ready():
            raise ExtractionError(
                "Backend LoRA GGUF demande, mais `fissurscan-extract` n'est pas importe dans Ollama."
            )
        return generate_with_ollama_lora, "lora_gguf"
    if forced == "ollama":
        if not ollama_model_ready():
            raise ExtractionError("Backend Ollama demandé, mais `qwen2.5:3b` est indisponible.")
        return generate_with_ollama, "ollama"
    if forced == "rules":
        return generate_with_rules, "regles"
    if forced != "auto":
        raise ExtractionError(f"Backend d'extraction inconnu : {forced}.")
    # Validation: le few-shot local reste devant le LoRA GGUF (ouvrage/zone).
    if ollama_model_ready():
        return generate_with_ollama, "ollama"
    if ollama_lora_ready():
        return generate_with_ollama_lora, "lora_gguf"
    if peft_available():
        return generate_with_lora, "lora"
    return generate_with_rules, "regles"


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

    source = "injected"
    generator = generate_fn
    if generator is None:
        generator, source = resolve_generator()

    raw = generator(text)
    parsed = parse_and_normalize(raw)
    if parsed is None and retry:
        raw = generator(text)
        parsed = parse_and_normalize(raw)
    if parsed is None or not is_valid_extraction(parsed):
        raise ExtractionError("JSON d extraction invalide apres validation.")
    parsed["raw"] = raw
    parsed["source"] = source
    return parsed
