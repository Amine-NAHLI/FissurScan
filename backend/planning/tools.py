"""Agent tool: planifier_inspection (F12, F14)."""

from __future__ import annotations

from typing import Any

from backend.planning.store import record_observation


def planifier_inspection(
    observation: dict[str, Any],
    *,
    simulate_outage: bool = False,
) -> dict[str, Any]:
    """Propose a visit, or keep the observation in the local outbox on outage."""
    result = record_observation(observation, simulate_outage=simulate_outage)
    result["outil"] = "planifier_inspection"
    result["validation_ingenieur"] = True
    return result
