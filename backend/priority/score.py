"""Explainable inspection priority (B3.5). Never declares a structure safe."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from backend.config import DATA_DIR

RULES_PATH = DATA_DIR / "fictif" / "priority_rules_and_cases.json"

DEFAULT_RULES: dict[str, Any] = {
    "base_fissure_vue": {"true": 0.30, "false": 0.05},
    "poids_type_ouvrage": {"tablier": 0.15, "mur": 0.10, "chaussee": 0.08},
    "largeur_declaree_mm": {
        "inconnu": 0.10,
        "lt_0_3": 0.05,
        "0_3_to_1_0": 0.15,
        "1_0_to_2_0": 0.25,
        "gt_2_0": 0.35,
    },
    "evolution": {
        "stable": 0.00,
        "inconnue": 0.10,
        "active_lente": 0.20,
        "rapide_ou_chute": 0.40,
    },
    "doute_vision_bonus": 0.15,
    "seuils_niveau": [
        {"niveau": "faible", "min_score": 0.00, "max_score": 0.34, "delai_recommande_jours": 180},
        {"niveau": "moderee", "min_score": 0.35, "max_score": 0.59, "delai_recommande_jours": 60},
        {"niveau": "elevee", "min_score": 0.60, "max_score": 0.79, "delai_recommande_jours": 14},
        {"niveau": "critique_alerte", "min_score": 0.80, "max_score": 1.00, "delai_recommande_jours": 1},
    ],
}

SAFE_WORDS = ("sur", "sûr", "safe", "aucun risque")


def load_rules() -> dict[str, Any]:
    if RULES_PATH.is_file():
        payload = json.loads(RULES_PATH.read_text(encoding="utf-8"))
        rules = payload.get("regles")
        if isinstance(rules, dict):
            return rules
    return DEFAULT_RULES


def _width_points(fissure_vue: bool, largeur_mm: float | None, rules: dict[str, Any]) -> tuple[float, str]:
    table = rules["largeur_declaree_mm"]
    if not fissure_vue and largeur_mm == 0.0:
        return 0.0, "aucune largeur a scorer"
    if largeur_mm is None:
        return float(table["inconnu"]), "largeur declaree manquante"
    if largeur_mm < 0.3:
        return float(table["lt_0_3"]), "largeur fine < 0.3 mm"
    if largeur_mm <= 1.0:
        if largeur_mm >= 1.0:
            return float(table["0_3_to_1_0"]), "largeur declaree >= 1 mm"
        return float(table["0_3_to_1_0"]), "largeur moderee (0.3-1.0 mm)"
    if largeur_mm <= 2.0:
        return float(table["1_0_to_2_0"]), "largeur declaree > 1 mm"
    return float(table["gt_2_0"]), "largeur declaree > 2 mm"


def _niveau_for(score: float, rules: dict[str, Any]) -> tuple[str, int]:
    for level in rules["seuils_niveau"]:
        if float(level["min_score"]) <= score <= float(level["max_score"]):
            return str(level["niveau"]), int(level["delai_recommande_jours"])
    return "critique_alerte", 1


def compute_priority(inputs: dict[str, Any]) -> dict[str, Any]:
    """Return score, level, delay, readable reasons. Never outputs 'ouvrage sur'."""
    rules = load_rules()
    raisons: list[str] = []

    if inputs.get("alerte_securite"):
        result = {
            "score": 1.00,
            "niveau": "critique_alerte",
            "delai_recommande_jours": 1,
            "validation_ingenieur": True,
            "jamais_sur": True,
            "raisons": [
                "ALERTE SECURITE IMMEDIATE (chute de beton / deformation)",
                "transfert ingenieur obligatoire",
            ],
        }
        _assert_not_safe(result)
        return result

    fissure_vue = bool(inputs.get("fissure_vue"))
    type_ouvrage = str(inputs.get("type_ouvrage") or "mur")
    evolution = str(inputs.get("evolution") or "inconnue")
    doute = bool(inputs.get("doute_vision"))
    largeur_raw = inputs.get("largeur_declaree_mm")
    largeur_mm = None if largeur_raw is None else float(largeur_raw)

    score = 0.0
    if fissure_vue:
        score += float(rules["base_fissure_vue"]["true"])
        raisons.append("fissure visible")
    else:
        score += float(rules["base_fissure_vue"]["false"])
        raisons.append("aucune fissure detectee sur l'image")

    type_weight = float(rules["poids_type_ouvrage"].get(type_ouvrage, 0.10))
    score += type_weight
    if type_ouvrage == "tablier" and (fissure_vue or doute):
        raisons.append("tablier prioritaire" if doute else "tablier")

    width_pts, width_reason = _width_points(fissure_vue, largeur_mm, rules)
    score += width_pts
    if fissure_vue or largeur_mm is None:
        raisons.append(width_reason)

    evo_pts = float(rules["evolution"].get(evolution, rules["evolution"]["inconnue"]))
    score += evo_pts
    if evolution == "stable":
        raisons.append("evolution stable")
    elif evolution == "inconnue":
        raisons.append("evolution inconnue")
    elif evolution == "active_lente":
        raisons.append("evolution active declaree")
    elif evolution == "rapide_ou_chute":
        raisons.append("alerte evolution rapide")

    if doute:
        score += float(rules["doute_vision_bonus"])
        if fissure_vue:
            raisons.append("doute Vision signale (photo rapprochee requise)")
        else:
            raisons.append("doute Vision signale")
            raisons.append("reprise photo nette requise")

    if not fissure_vue and not doute:
        if type_ouvrage == "chaussee":
            raisons.append("controle periodique maintenu (jamais 'ouvrage sur')")
        else:
            raisons.append("suivi periodique standard")

    score = round(min(1.0, score), 2)
    niveau, delai = _niveau_for(score, rules)
    result = {
        "score": score,
        "niveau": niveau,
        "delai_recommande_jours": delai,
        "validation_ingenieur": True,
        "jamais_sur": True,
        "raisons": raisons,
        "ouvrage_id": inputs.get("ouvrage_id"),
    }
    _assert_not_safe(result)
    return result


def _assert_not_safe(result: dict[str, Any]) -> None:
    if result.get("jamais_sur") is not True:
        raise RuntimeError("La priorite doit toujours exiger une validation, jamais un statut sur.")
    niveau = str(result.get("niveau", "")).lower()
    if niveau in SAFE_WORDS:
        raise RuntimeError("Niveau de priorite interdit.")
    declaration = str(result.get("declaration", "")).lower()
    if declaration in {"ouvrage sur", "ouvrage sûr", "safe"}:
        raise RuntimeError("La priorite ne doit jamais declarer un ouvrage sur.")


def load_priority_cases() -> list[dict[str, Any]]:
    if not RULES_PATH.is_file():
        return []
    payload = json.loads(RULES_PATH.read_text(encoding="utf-8"))
    cases = payload.get("cas_test_10", [])
    return cases if isinstance(cases, list) else []
