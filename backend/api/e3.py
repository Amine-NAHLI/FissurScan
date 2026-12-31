"""E3 REST routes: extraction, priority, planning, fictitious map.

Auth Bearer will be added by E1. These routes stay usable for the B3 demo
until login is wired.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from backend.extraction.extract import (
    ExtractionError,
    extract_note,
    ollama_lora_ready,
    ollama_model_ready,
    resolve_generator,
)
from backend.extraction.lora_runtime import adapter_ready, peft_available
from backend.extraction.tools import extraire_note
from backend.planning.pipeline import run_inspection_chain
from backend.planning.store import PlanningOutageError, outbox_status
from backend.planning.repository import (
    backend_name,
    history_for,
    list_ouvrages,
    list_planning,
    planning_for,
    replay_outbox,
)
from backend.planning.tools import planifier_inspection
from backend.priority.tools import calculer_priorite

router = APIRouter(tags=["e3"])


class ExtractRequest(BaseModel):
    note: str = Field(..., min_length=1)


class PriorityRequest(BaseModel):
    ouvrage_id: str | None = None
    type_ouvrage: str | None = None
    fissure_vue: bool | None = None
    largeur_declaree_mm: float | None = None
    evolution: str | None = None
    doute_vision: bool = False
    alerte_securite: bool = False
    extraction: dict[str, Any] | None = None


class InspectRequest(BaseModel):
    note: str = Field(..., min_length=1)
    ouvrage_id: str | None = None
    doute_vision: bool = False
    simulate_outage: bool = False
    fissure_vue: bool | None = None


class ObservationRequest(BaseModel):
    ouvrage_id: str
    note_brute: str | None = None
    inspecteur: str = "inspecteur.demo"
    photo_path: str | None = None
    vision_json: dict[str, Any] | None = None
    extraction_json: dict[str, Any] | None = None
    priorite_niveau: str = "moderee"
    priorite_score: float = 0.0
    priorite_raisons: list[str] = Field(default_factory=list)
    delai_recommande_jours: int = 60
    resume: str | None = None
    simulate_outage: bool = False


@router.get("/api/extract/status")
def extract_status() -> dict[str, Any]:
    try:
        _, inference = resolve_generator()
    except ExtractionError:
        inference = "indisponible"
    return {
        "adapter_ready": adapter_ready(),
        "peft_available": peft_available(),
        "ollama_model_ready": ollama_model_ready(),
        "ollama_lora_ready": ollama_lora_ready(),
        "inference": inference,
    }


@router.post("/api/extract")
def api_extract(payload: ExtractRequest) -> dict[str, Any]:
    try:
        result = extract_note(payload.note)
    except ExtractionError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {
        "ouvrage": result["ouvrage"],
        "zone": result["zone"],
        "largeur_declaree": result["largeur_declaree"],
        "evolution": result["evolution"],
        "missing": result["missing"],
        "source": result.get("source"),
    }


@router.post("/api/priority")
def api_priority(payload: PriorityRequest) -> dict[str, Any]:
    use_direct_inputs = (
        payload.extraction is None
        and payload.largeur_declaree_mm is not None
        and payload.evolution is not None
        and payload.fissure_vue is not None
    )
    if use_direct_inputs:
        result = calculer_priorite(
            inputs={
                "ouvrage_id": payload.ouvrage_id,
                "type_ouvrage": payload.type_ouvrage or "mur",
                "fissure_vue": bool(payload.fissure_vue),
                "largeur_declaree_mm": payload.largeur_declaree_mm,
                "evolution": payload.evolution or "inconnue",
                "doute_vision": payload.doute_vision,
                "alerte_securite": payload.alerte_securite,
            }
        )
    else:
        result = calculer_priorite(
            extraction=payload.extraction,
            ouvrage_id=payload.ouvrage_id,
            type_ouvrage=payload.type_ouvrage,
            fissure_vue=payload.fissure_vue,
            doute_vision=payload.doute_vision,
            alerte_securite=payload.alerte_securite,
        )
    return {
        "ouvrage_id": result.get("ouvrage_id"),
        "score": result["score"],
        "niveau": result["niveau"],
        "delai_recommande_jours": result["delai_recommande_jours"],
        "raisons": result["raisons"],
        "validation_ingenieur": True,
        "jamais_sur": True,
    }


@router.get("/api/ouvrages")
def api_ouvrages(
    priorite: str | None = Query(default=None),
    date: str | None = Query(default=None),
) -> dict[str, Any]:
    try:
        rows = list_ouvrages(priorite=priorite, date_visite=date)
    except PlanningOutageError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {
        "total": len(rows),
        "c12": "Coordonnees fictives x_fictif/y_fictif, aucune localisation reelle.",
        "ouvrages": rows,
    }


@router.get("/api/planning")
def api_planning(ouvrage_id: str | None = Query(default=None)) -> dict[str, Any]:
    try:
        rows = planning_for(ouvrage_id) if ouvrage_id else list_planning()
    except PlanningOutageError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"total": len(rows), "planning": rows}


@router.get("/api/history/{ouvrage_id}")
def api_history(ouvrage_id: str) -> dict[str, Any]:
    try:
        rows = history_for(ouvrage_id)
        planning = planning_for(ouvrage_id)
    except PlanningOutageError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {
        "ouvrage_id": ouvrage_id,
        "historique": rows,
        "planning": planning,
    }


@router.post("/api/planning/observations")
def api_record_observation(payload: ObservationRequest) -> dict[str, Any]:
    result = planifier_inspection(payload.model_dump(), simulate_outage=payload.simulate_outage)
    if not result.get("ok"):
        status = 401 if result.get("auth_required") else (422 if result.get("invalid_input") else 503)
        raise HTTPException(status_code=status, detail=result)
    return result


@router.get("/api/planning/outbox")
def api_outbox_status() -> dict[str, Any]:
    return outbox_status()


@router.post("/api/planning/replay")
def api_replay_outbox() -> dict[str, Any]:
    if backend_name() == "neon":
        raise HTTPException(
            status_code=401,
            detail="Connexion requise pour rejouer l'outbox Neon. E1 doit protéger cette route avec la session authentifiée.",
        )
    result = replay_outbox()
    result.update(outbox_status())
    return result


@router.post("/api/inspect")
def api_inspect(payload: InspectRequest) -> dict[str, Any]:
    try:
        result = run_inspection_chain(
            payload.note,
            ouvrage_id=payload.ouvrage_id,
            doute_vision=payload.doute_vision,
            simulate_outage=payload.simulate_outage,
            fissure_vue=payload.fissure_vue,
        )
    except ExtractionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if result.get("planning") and result["planning"].get("auth_required"):
        raise HTTPException(status_code=401, detail=result)
    if result.get("planning") and result["planning"].get("panne"):
        raise HTTPException(status_code=503, detail=result)
    return result


@router.post("/api/tools/extraire_note")
def api_tool_extract(payload: ExtractRequest) -> dict[str, Any]:
    return extraire_note(payload.note)
