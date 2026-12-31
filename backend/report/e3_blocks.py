"""PDF-ready blocks for extraction, priority and planning (F15). E4 assembles the PDF."""

from __future__ import annotations

from typing import Any

SAFE_MARKERS = ("ouvrage sur", "ouvrage sûr", "structure sure", "structure sûre", "safe")


def _assert_not_safe(payload: dict[str, Any]) -> None:
    blob = " ".join(str(value).lower() for value in payload.values())
    if any(marker in blob for marker in SAFE_MARKERS):
        raise RuntimeError("Un bloc rapport ne doit jamais déclarer un ouvrage sûr.")


def extraction_report_block(extraction: dict[str, Any] | None) -> dict[str, Any]:
    data = extraction or {}
    missing = data.get("missing") or []
    block = {
        "titre": "Note structurée",
        "ouvrage": data.get("ouvrage"),
        "zone": data.get("zone"),
        "largeur_declaree": data.get("largeur_declaree"),
        "evolution": data.get("evolution"),
        "missing": list(missing),
        "source": data.get("source"),
        "lignes": [
            f"Ouvrage : {data.get('ouvrage') or 'non renseigné'}",
            f"Zone : {data.get('zone') or 'non renseignée'}",
            f"Largeur déclarée : {data.get('largeur_declaree') or 'non renseignée'}",
            f"Évolution : {data.get('evolution') or 'non renseignée'}",
        ],
        "mention": "Largeur déclarée par l'inspecteur, jamais une mesure certifiée.",
        "validation_ingenieur": True,
        "jamais_sur": True,
    }
    if missing:
        block["lignes"].append("Champs manquants : " + ", ".join(str(item) for item in missing))
    _assert_not_safe(block)
    return block


def priority_report_block(priority: dict[str, Any] | None) -> dict[str, Any]:
    data = priority or {}
    raisons = [str(item) for item in (data.get("raisons") or [])]
    block = {
        "titre": "Priorité expliquée",
        "score": data.get("score"),
        "niveau": data.get("niveau"),
        "delai_recommande_jours": data.get("delai_recommande_jours"),
        "raisons": raisons,
        "lignes": [
            f"Score : {data.get('score')}",
            f"Niveau : {data.get('niveau')}",
            f"Délai recommandé : {data.get('delai_recommande_jours')} jour(s)",
            *raisons,
        ],
        "mention": "Validation ingénieur requise. L'ouvrage n'est jamais déclaré sûr.",
        "validation_ingenieur": True,
        "jamais_sur": True,
    }
    _assert_not_safe(block)
    return block


def planning_report_block(planning: dict[str, Any] | None) -> dict[str, Any]:
    data = planning or {}
    inner = data.get("planning") if isinstance(data.get("planning"), dict) else data
    if data.get("panne"):
        lignes = [
            "Planning injoignable.",
            str(data.get("message") or "Observation conservée dans l'outbox local."),
        ]
    elif inner:
        lignes = [
            f"Ouvrage : {inner.get('ouvrage_id') or data.get('ouvrage_id') or 'non renseigné'}",
            f"Date proposée : {inner.get('date_proposee') or 'aucune'}",
            f"Statut : {inner.get('statut') or 'propose'}",
        ]
    else:
        lignes = ["Aucune visite proposée."]
    block = {
        "titre": "Planning proposé",
        "panne": bool(data.get("panne")),
        "date_proposee": inner.get("date_proposee") if isinstance(inner, dict) else None,
        "statut": inner.get("statut") if isinstance(inner, dict) else None,
        "lignes": lignes,
        "mention": "Date proposée, validation ingénieur requise.",
        "validation_ingenieur": True,
        "jamais_sur": True,
    }
    _assert_not_safe(block)
    return block


def e3_report_blocks(
    extraction: dict[str, Any] | None = None,
    priority: dict[str, Any] | None = None,
    planning: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "extraction": extraction_report_block(extraction),
        "priorite": priority_report_block(priority),
        "planning": planning_report_block(planning),
    }
