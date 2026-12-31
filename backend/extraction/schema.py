"""JSON schema helpers for inspection-note extraction (F5)."""

from __future__ import annotations

import json
import re
from typing import Any

from backend.priority.mapping import fold_text

FIELDS = ("ouvrage", "zone", "largeur_declaree", "evolution")
REQUIRED_KEYS = FIELDS + ("missing",)

SYSTEM_PROMPT = (
    "Tu extrais une note d inspection beton en JSON strict. "
    "Cles: ouvrage, zone, largeur_declaree, evolution, missing. "
    "largeur_declaree est une valeur declaree, jamais une mesure certifiee. "
    "Si un champ manque, mets null et ajoute son nom dans missing. "
    "Reponds uniquement avec le JSON."
)


def extract_json_object(text: str) -> dict[str, Any] | None:
    """Parse a JSON object from a model reply, including a surrounding prose wrapper."""
    raw = (text or "").strip()
    if not raw:
        return None
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        pass
    match = re.search(r"\{.*\}", raw, flags=re.S)
    if not match:
        return None
    try:
        parsed = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else None


OUVRAGE_ID_RE = re.compile(r"\b([MTC]\d{1,2})\b", re.IGNORECASE)
DECLARED_WIDTH_SUFFIX = " (déclarée, non mesurée)"
UNKNOWN_VALUES = {
    "null",
    "none",
    "n/a",
    "inconnu",
    "inconnue",
    "unknown",
    "non connue",
    "non connu",
    "non renseignee",
    "non renseigne",
    "non estimee",
    "evolution non connue",
    "evolution inconnue",
}
ZONE_TYPE_ONLY = {"mur", "tablier", "chaussee", "ouvrage"}


def _clean_value(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text or fold_text(text) in UNKNOWN_VALUES:
        return None
    return text


def _normalize_zone(value: str | None) -> str | None:
    if value is None:
        return None
    if fold_text(value) in ZONE_TYPE_ONLY:
        return None
    return value


def _normalize_ouvrage(value: str | None) -> str | None:
    if value is None:
        return None
    match = OUVRAGE_ID_RE.search(value)
    return match.group(1).upper() if match else value


def _normalize_largeur(value: str | None) -> str | None:
    if value is None:
        return None
    if "mm" in value.lower() and "déclarée" not in value and "declaree" not in value.lower():
        return f"{value}{DECLARED_WIDTH_SUFFIX}"
    return value


def normalize_extraction(payload: dict[str, Any] | None) -> dict[str, Any]:
    """Return a strict F5 object. Unknown fields become null and are listed in missing."""
    data = payload if isinstance(payload, dict) else {}
    result: dict[str, Any] = {}
    missing: list[str] = []
    for key in FIELDS:
        value = _clean_value(data.get(key))
        if key == "ouvrage":
            value = _normalize_ouvrage(value)
        elif key == "zone":
            value = _normalize_zone(value)
        elif key == "largeur_declaree":
            value = _normalize_largeur(value)
        result[key] = value
        if value is None:
            missing.append(key)
    result["missing"] = missing
    return result


def is_valid_extraction(payload: Any) -> bool:
    if not isinstance(payload, dict):
        return False
    if any(key not in payload for key in REQUIRED_KEYS):
        return False
    if not isinstance(payload.get("missing"), list):
        return False
    missing = [str(item) for item in payload["missing"]]
    for key in FIELDS:
        value = payload.get(key)
        if value is None and key not in missing:
            return False
        if value is not None and key in missing:
            return False
    return True


def parse_and_normalize(text: str) -> dict[str, Any] | None:
    parsed = extract_json_object(text)
    if parsed is None:
        return None
    normalized = normalize_extraction(parsed)
    return normalized if is_valid_extraction(normalized) else None
