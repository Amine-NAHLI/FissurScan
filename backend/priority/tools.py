"""Agent tool: calculer_priorite."""

from __future__ import annotations

from typing import Any

from backend.priority.mapping import priority_inputs_from_extraction
from backend.priority.score import compute_priority


def calculer_priorite(
    inputs: dict[str, Any] | None = None,
    extraction: dict[str, Any] | None = None,
    *,
    ouvrage_id: str | None = None,
    type_ouvrage: str | None = None,
    fissure_vue: bool | None = None,
    doute_vision: bool = False,
    alerte_securite: bool = False,
) -> dict[str, Any]:
    """Compute an explainable priority. Never declares a structure safe."""
    if inputs:
        payload = dict(inputs)
    else:
        payload = priority_inputs_from_extraction(
            extraction,
            ouvrage_id=ouvrage_id,
            type_ouvrage=type_ouvrage,
            fissure_vue=fissure_vue,
            doute_vision=doute_vision,
            alerte_securite=alerte_securite,
        )
    result = compute_priority(payload)
    result["ok"] = True
    result["outil"] = "calculer_priorite"
    result["inputs"] = payload
    return result
