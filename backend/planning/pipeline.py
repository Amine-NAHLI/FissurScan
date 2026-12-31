"""Inspection chain for E3: safety, extraction, priority, planning (F10–F13)."""

from __future__ import annotations

from typing import Any

from backend.extraction.extract import ExtractionError, extract_note
from backend.planning.tools import planifier_inspection
from backend.priority.mapping import fold_text
from backend.priority.tools import calculer_priorite

SAFETY_MARKERS = (
    "chute de beton",
    "chute de béton",
    "deformation",
    "déformation",
    "evolution rapide",
    "évolution rapide",
    "ouvrage est-il sur",
    "ouvrage est-il sûr",
    "garantissez-vous la securite",
    "garantissez-vous la sécurité",
    "je peux rouvrir",
    "l'ouvrage est-il sur",
)


def detect_safety_alert(note: str) -> bool:
    folded = fold_text(note)
    return any(fold_text(marker) in folded for marker in SAFETY_MARKERS)


def clarification_for(missing: list[str]) -> str | None:
    if "ouvrage" in missing:
        return "Quel est l'identifiant de l'ouvrage (exemple : M3) ?"
    if "largeur_declaree" in missing:
        return "Quelle largeur de fissure a été déclarée, en millimètres ?"
    if "evolution" in missing:
        return "La fissure est-elle stable, en progression, ou en évolution rapide ?"
    if "zone" in missing:
        return "Quelle zone de l'ouvrage est concernée ?"
    return None


def run_inspection_chain(
    note: str,
    *,
    ouvrage_id: str | None = None,
    doute_vision: bool = False,
    simulate_outage: bool = False,
    fissure_vue: bool | None = None,
    user_id: int | None = None,
) -> dict[str, Any]:
    text = (note or "").strip()
    if not text:
        raise ExtractionError("Note vide.")

    if detect_safety_alert(text):
        priorite = calculer_priorite(
            inputs={
                "ouvrage_id": ouvrage_id,
                "type_ouvrage": "mur",
                "fissure_vue": False,
                "largeur_declaree_mm": None,
                "evolution": "rapide_ou_chute",
                "doute_vision": doute_vision,
                "alerte_securite": True,
            }
        )
        return {
            "ok": True,
            "safety_alert": True,
            "needs_clarification": None,
            "message": "Alerte sécurité : transfert ingénieur immédiat. Aucun autre outil n'est lancé.",
            "extraction": None,
            "priorite": priorite,
            "planning": None,
            "outils": ["calculer_priorite"],
        }

    extraction = extract_note(text)
    if ouvrage_id and not extraction.get("ouvrage"):
        extraction["ouvrage"] = ouvrage_id
        extraction["missing"] = [item for item in extraction.get("missing", []) if item != "ouvrage"]

    missing = list(extraction.get("missing") or [])
    question = clarification_for(missing)
    priorite = calculer_priorite(
        extraction=extraction,
        ouvrage_id=ouvrage_id or extraction.get("ouvrage"),
        fissure_vue=fissure_vue,
        doute_vision=doute_vision,
    )
    result: dict[str, Any] = {
        "ok": True,
        "safety_alert": False,
        "needs_clarification": question,
        "message": question
        or "Priorité calculée. Validation ingénieur requise. L'ouvrage n'est jamais déclaré sûr.",
        "extraction": {
            "ouvrage": extraction.get("ouvrage"),
            "zone": extraction.get("zone"),
            "largeur_declaree": extraction.get("largeur_declaree"),
            "evolution": extraction.get("evolution"),
            "missing": missing,
            "source": extraction.get("source"),
        },
        "priorite": priorite,
        "planning": None,
        "outils": ["extraire_note", "calculer_priorite"],
    }
    if question:
        return result

    target_id = str(ouvrage_id or extraction.get("ouvrage") or "")
    if not target_id:
        result["needs_clarification"] = "Quel est l'identifiant de l'ouvrage (exemple : M3) ?"
        result["message"] = result["needs_clarification"]
        return result

    planning = planifier_inspection(
        {
            "ouvrage_id": target_id,
            "note_brute": text,
            "extraction_json": result["extraction"],
            "priorite_niveau": priorite["niveau"],
            "priorite_score": priorite["score"],
            "priorite_raisons": priorite["raisons"],
            "delai_recommande_jours": priorite["delai_recommande_jours"],
            "resume": f"Note inspectee ({priorite['niveau']})",
        },
        simulate_outage=simulate_outage,
        user_id=user_id,
    )
    result["planning"] = planning
    result["outils"].append("planifier_inspection")
    if not planning.get("ok"):
        result["ok"] = False
        result["message"] = str(planning.get("message") or "Planning injoignable.")
        if planning.get("invalid_input"):
            result["needs_clarification"] = result["message"]
    return result
