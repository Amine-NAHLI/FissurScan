"""Agent tool: extraire_note (F5, F11)."""

from __future__ import annotations

from typing import Any

from backend.extraction.extract import ExtractionError, extract_note


def extraire_note(note: str) -> dict[str, Any]:
    """Return F5 JSON for a free-text inspection note."""
    try:
        payload = extract_note(note)
    except ExtractionError as exc:
        return {
            "ok": False,
            "outil": "extraire_note",
            "erreur": str(exc),
            "missing": ["ouvrage", "zone", "largeur_declaree", "evolution"],
        }
    payload["ok"] = True
    payload["outil"] = "extraire_note"
    return payload
