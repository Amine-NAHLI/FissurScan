"""Select the E3 planning store without changing the API response contract."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from backend.config import ROOT_DIR
from backend.planning import neon_store, store


def backend_name(db_path: Path | None = None) -> str:
    if db_path is not None:
        return "sqlite"
    load_dotenv(ROOT_DIR / ".env")
    name = os.environ.get("FISSURSCAN_PLANNING_BACKEND", "sqlite").strip().lower()
    if name not in {"sqlite", "neon"}:
        raise ValueError("FISSURSCAN_PLANNING_BACKEND doit valoir sqlite ou neon.")
    return name


def list_ouvrages(
    priorite: str | None = None,
    date_visite: str | None = None,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    if backend_name(db_path) == "neon":
        return neon_store.list_ouvrages(priorite, date_visite)
    return store.list_ouvrages(priorite, date_visite, db_path)


def history_for(ouvrage_id: str, db_path: Path | None = None) -> list[dict[str, Any]]:
    if backend_name(db_path) == "neon":
        return neon_store.history_for(ouvrage_id)
    return store.history_for(ouvrage_id, db_path)


def list_planning(
    db_path: Path | None = None,
    ouvrage_id: str | None = None,
) -> list[dict[str, Any]]:
    if backend_name(db_path) == "neon":
        return neon_store.list_planning(ouvrage_id)
    return store.list_planning(db_path, ouvrage_id)


def planning_for(ouvrage_id: str, db_path: Path | None = None) -> list[dict[str, Any]]:
    return list_planning(db_path, ouvrage_id)


def record_observation(
    observation: dict[str, Any],
    db_path: Path | None = None,
    outbox_path: Path | None = None,
    simulate_outage: bool = False,
    _queue_on_failure: bool = True,
) -> dict[str, Any]:
    if backend_name(db_path) == "neon":
        return neon_store.record_observation(
            observation,
            outbox_path=outbox_path,
            simulate_outage=simulate_outage,
            _queue_on_failure=_queue_on_failure,
        )
    return store.record_observation(
        observation,
        db_path=db_path,
        outbox_path=outbox_path,
        simulate_outage=simulate_outage,
        _queue_on_failure=_queue_on_failure,
    )


def replay_outbox(db_path: Path | None = None, outbox_path: Path | None = None) -> dict[str, int]:
    if backend_name(db_path) == "neon":
        return neon_store.replay_outbox(outbox_path)
    return store.replay_outbox(db_path, outbox_path)
