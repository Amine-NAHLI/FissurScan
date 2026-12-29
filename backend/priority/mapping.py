"""Map extraction JSON and ouvrage ids onto priority inputs."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

NO_CRACK_MARKERS = (
    "aucune fissure",
    "pas de fissure",
    "ras aucune",
    "sans fissure",
)
RAPID_MARKERS = (
    "rapide",
    "chute",
    "s'elargit rapidement",
    "elargit rapidement",
    "aggravation marquee",
    "urgence",
)
STABLE_MARKERS = (
    "stable",
    "figee",
    "n'a pas bouge",
    "n a pas bouge",
    "identique",
    "aucune variation",
    "ne s'est pas etendue",
    "n'a pas evolue",
    "n a pas evolue",
    "sans changement",
)
ACTIVE_MARKERS = (
    "allonge",
    "progression",
    "progresse",
    "s'ouvre",
    "s'etend",
    "active",
    "en extension",
    "apparition",
    "aggravation",
    "s'elargit",
)


def fold_text(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    stripped = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    return stripped.lower().replace("’", "'")


def ouvrage_type_from_id(ouvrage_id: str | None) -> str:
    token = (ouvrage_id or "").strip().upper()
    if token.startswith("T"):
        return "tablier"
    if token.startswith("C"):
        return "chaussee"
    return "mur"


def parse_largeur_mm(value: Any) -> float | None:
    if value is None:
        return None
    text = fold_text(str(value)).replace(",", ".")
    match = re.search(r"(\d+(?:\.\d+)?)", text)
    if not match:
        return None
    return float(match.group(1))


def map_evolution(value: Any) -> str:
    if value is None:
        return "inconnue"
    text = fold_text(str(value)).strip()
    if not text:
        return "inconnue"
    if any(marker in text for marker in RAPID_MARKERS):
        return "rapide_ou_chute"
    if any(marker in text for marker in STABLE_MARKERS):
        return "stable"
    if any(marker in text for marker in NO_CRACK_MARKERS):
        return "stable"
    if any(marker in text for marker in ACTIVE_MARKERS):
        return "active_lente"
    return "inconnue"


def fissure_vue_from_extraction(extraction: dict[str, Any] | None, fissure_vue: bool | None) -> bool:
    if fissure_vue is not None:
        return bool(fissure_vue)
    data = extraction if isinstance(extraction, dict) else {}
    evolution = data.get("evolution")
    if isinstance(evolution, str) and any(marker in fold_text(evolution) for marker in NO_CRACK_MARKERS):
        return False
    if data.get("largeur_declaree"):
        return True
    if data.get("zone") or data.get("ouvrage"):
        return True
    return False


def priority_inputs_from_extraction(
    extraction: dict[str, Any] | None,
    *,
    ouvrage_id: str | None = None,
    type_ouvrage: str | None = None,
    fissure_vue: bool | None = None,
    doute_vision: bool = False,
    alerte_securite: bool = False,
) -> dict[str, Any]:
    data = extraction if isinstance(extraction, dict) else {}
    resolved_id = ouvrage_id or data.get("ouvrage")
    resolved_type = type_ouvrage or ouvrage_type_from_id(str(resolved_id) if resolved_id else None)
    evolution_raw = data.get("evolution")
    mapped_evolution = (
        str(evolution_raw)
        if evolution_raw in {"stable", "inconnue", "active_lente", "rapide_ou_chute"}
        else map_evolution(evolution_raw)
    )
    crack = fissure_vue_from_extraction(data, fissure_vue)
    largeur_mm = parse_largeur_mm(data.get("largeur_declaree"))
    if not crack and largeur_mm is None:
        largeur_mm = 0.0
    return {
        "ouvrage_id": resolved_id,
        "type_ouvrage": resolved_type,
        "fissure_vue": crack,
        "largeur_declaree_mm": largeur_mm,
        "evolution": mapped_evolution,
        "doute_vision": bool(doute_vision),
        "alerte_securite": bool(alerte_securite),
    }
