"""Deterministic note extraction used when LoRA and Ollama are unavailable.

This is a local fallback so the inspection chain can run before the model is
downloaded. Zone and evolution cues were checked on the validation split only.
The 50 handwritten test notes stay unused for tuning.
"""

from __future__ import annotations

import json
import re
from typing import Any

from backend.config import DATA_DIR
from backend.extraction.schema import normalize_extraction
from backend.priority.mapping import fold_text

REGISTRE_PATH = DATA_DIR / "fictif" / "registre_ouvrages.json"
OUVRAGE_RE = re.compile(r"\b([MTC]\d{1,2})\b", re.IGNORECASE)
WIDTH_RE = re.compile(
    r"(?:(?:environ|a peu pres|estimee? a|ouverture(?: declaree)? d[' ]environ)\s+)?"
    r"(?:<|>|moins de\s+)?(\d+(?:[.,]\d+)?)\s*mm",
    re.IGNORECASE,
)
PAREN_ZONE_RE = re.compile(r"\b[MTC]\d{1,2}\s*\(([^)]+)\)", re.IGNORECASE)
ZONE_CUE_RE = re.compile(
    r"(?:zone|secteur|sur|au niveau de|au niveau du|au droit de)\s+"
    r"([a-z0-9][a-z0-9' \-]{1,40}?)"
    r"(?=\s*[:.,;(]|$|\s+(?:fissure|ouverture|trace|defaut|parement propre))",
    re.IGNORECASE,
)
EXTRA_ZONES = (
    "partie haute",
    "partie mediane",
    "contrefort gauche",
    "reprise de betonnage",
    "mur en retour",
    "nervure centrale",
    "corniche nord",
    "zone d'ancrage",
    "travee 2",
    "about de tablier",
    "bord de dalle",
    "voie rapide",
    "caniveau lateral",
    "angle sud-ouest",
    "zone de freinage",
)
ZONE_STOPWORDS = {
    "fissure",
    "controle",
    "inspection",
    "ouvrage",
    "mur",
    "tablier",
    "chaussee",
    "releve",
    "visite",
}
EVOLUTION_PATTERNS = (
    r"s[' ]allonge(?: depuis [^.]+)?",
    r"s[' ]elargit rapidement",
    r"s[' ]elargit(?: depuis [^.]+)?",
    r"s[' ]ouvre(?: de plus en plus| legerement)?",
    r"s[' ]etend(?: [^.]+)?",
    r"en progression(?: lente)?",
    r"legere progression(?: [^.]+)?",
    r"aggravation marquee(?: [^.]+)?",
    r"apparition recente(?: [^.]+)?",
    r"en extension",
    r"progresse(?: [^.]+)?",
    r"aucune fissure",
    r"pas de fissure",
    r"n[' ]a pas bouge",
    r"n[' ]a pas evolue",
    r"ne s[' ]est pas etendue",
    r"identique au dernier passage",
    r"aucune variation(?: observee)?",
    r"sans changement(?: [^.]+)?",
    r"inchangee(?: depuis [^.]+)?",
    r"figee depuis [^.]+",
    r"reste stable",
    r"comportement stable",
    r"semble stable",
    r"tendance stable",
    r"\bstable\b",
)
EVOLUTION_UNKNOWN_MARKERS = (
    "evolution non connue",
    "evolution inconnue",
    "sans historique",
    "premier passage",
    "largeur et evolution a verifier",
    "sans detail chiffre",
)


def _load_ouvrages() -> list[dict[str, Any]]:
    if not REGISTRE_PATH.is_file():
        return []
    payload = json.loads(REGISTRE_PATH.read_text(encoding="utf-8"))
    rows = payload.get("ouvrages", [])
    return rows if isinstance(rows, list) else []


def _known_zones() -> list[str]:
    zones = {fold_text(zone): zone for zone in EXTRA_ZONES}
    for item in _load_ouvrages():
        zone = str(item.get("zone_principale") or "").strip()
        if zone:
            zones[fold_text(zone)] = zone
    return sorted(zones.values(), key=lambda value: len(fold_text(value)), reverse=True)


def _find_ouvrage(note: str) -> str | None:
    match = OUVRAGE_RE.search(note)
    if not match:
        return None
    return match.group(1).upper()


def _clean_zone_candidate(raw: str) -> str | None:
    text = re.sub(r"\s+", " ", (raw or "").strip(" .,:;"))
    if not text:
        return None
    folded = fold_text(text)
    if folded in ZONE_STOPWORDS or len(folded) < 3:
        return None
    if OUVRAGE_RE.search(text):
        return None
    if folded.split()[0] in {"mur", "tablier", "chaussee", "ouvrage"}:
        return None
    return text


def _find_zone(note: str, ouvrage_id: str | None) -> str | None:
    folded = fold_text(note)
    ouvrages = _load_ouvrages()
    if ouvrage_id:
        for item in ouvrages:
            if str(item.get("id")) != ouvrage_id:
                continue
            zone = str(item.get("zone_principale") or "").strip()
            if zone and fold_text(zone) in folded:
                return zone
    for zone in _known_zones():
        if fold_text(zone) in folded:
            return zone

    paren = PAREN_ZONE_RE.search(note)
    if paren:
        candidate = _clean_zone_candidate(paren.group(1))
        if candidate:
            return candidate

    cue = ZONE_CUE_RE.search(folded)
    if cue:
        return _clean_zone_candidate(cue.group(1))
    return None


def _find_largeur(note: str) -> str | None:
    match = WIDTH_RE.search(note)
    if not match:
        return None
    raw = match.group(1).replace(".", ",")
    prefix = ""
    window = fold_text(note[max(0, match.start() - 12) : match.end()])
    if "moins de" in window or "<" in note[max(0, match.start() - 2) : match.start() + 1]:
        prefix = "< "
    return f"{prefix}{raw} mm (déclarée, non mesurée)"


def _find_evolution(note: str) -> str | None:
    folded = fold_text(note)
    if any(marker in folded for marker in EVOLUTION_UNKNOWN_MARKERS):
        has_explicit = any(re.search(pattern, folded) for pattern in EVOLUTION_PATTERNS)
        if not has_explicit:
            return None
    for pattern in EVOLUTION_PATTERNS:
        match = re.search(pattern, folded)
        if match:
            return match.group(0)
    return None


def extract_fields_with_rules(note: str) -> dict[str, Any]:
    ouvrage = _find_ouvrage(note)
    payload = {
        "ouvrage": ouvrage,
        "zone": _find_zone(note, ouvrage),
        "largeur_declaree": _find_largeur(note),
        "evolution": _find_evolution(note),
    }
    return normalize_extraction(payload)


def generate_with_rules(note: str) -> str:
    return json.dumps(extract_fields_with_rules(note), ensure_ascii=False)
