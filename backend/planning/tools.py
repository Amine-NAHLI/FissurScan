"""Agent tool: planifier_inspection (F12, F14)."""

from __future__ import annotations

from typing import Any

from backend.planning.repository import record_observation


def planifier_inspection(
    observation: dict[str, Any],
    *,
    simulate_outage: bool = False,
    user_id: int | None = None,
) -> dict[str, Any]:
    """Propose a visit. ``user_id`` must come from the authenticated session."""
    trusted_observation = {key: value for key, value in observation.items() if key != "user_id"}
    if user_id is not None:
        trusted_observation["user_id"] = user_id
    result = record_observation(trusted_observation, simulate_outage=simulate_outage)
    result["outil"] = "planifier_inspection"
    result["validation_ingenieur"] = True
    return result
