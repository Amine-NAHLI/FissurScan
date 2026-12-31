"""Neon planning boundary: authenticated writes and local outage recovery."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from backend.main import app
from backend.planning import neon_store
from backend.planning.repository import backend_name
from backend.planning.store import PlanningOutageError, outbox_status
from backend.planning.tools import planifier_inspection


def test_neon_rejects_unauthenticated_write_without_queue(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FISSURSCAN_PLANNING_BACKEND", "neon")
    outbox = tmp_path / "outbox.jsonl"
    monkeypatch.setattr("backend.planning.neon_store.OUTBOX_PATH", outbox)
    assert backend_name() == "neon"
    response = TestClient(app).post(
        "/api/planning/observations",
        json={"ouvrage_id": "M3", "note_brute": "Fissure déclarée"},
    )
    assert response.status_code == 401
    assert response.json()["detail"]["auth_required"] is True
    assert outbox_status(outbox_path=outbox)["pending"] == 0
    replay = TestClient(app).post("/api/planning/replay")
    assert replay.status_code == 401


def test_neon_outage_queues_once_then_preserves_pending_event(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    outbox = tmp_path / "outbox.jsonl"
    observation = {"ouvrage_id": "M3", "user_id": 12, "note_brute": "Fissure déclarée"}
    first = neon_store.record_observation(
        observation, outbox_path=outbox, simulate_outage=True
    )
    assert first["panne"] is True
    assert outbox_status(outbox_path=outbox)["pending"] == 1
    event = json.loads(outbox.read_text(encoding="utf-8"))
    assert event["observation"]["user_id"] == 12

    monkeypatch.setattr(
        neon_store,
        "_connect",
        lambda: (_ for _ in ()).throw(PlanningOutageError("test outage")),
    )
    replay = neon_store.replay_outbox(outbox_path=outbox)
    assert replay == {"replayed": 0, "remaining": 1}
    assert outbox_status(outbox_path=outbox)["pending"] == 1


def test_neon_map_route_signals_database_outage(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FISSURSCAN_PLANNING_BACKEND", "neon")
    monkeypatch.setattr(
        neon_store,
        "_connect",
        lambda: (_ for _ in ()).throw(PlanningOutageError("test outage")),
    )
    response = TestClient(app).get("/api/ouvrages")
    assert response.status_code == 503


def test_planning_tool_uses_only_trusted_session_user_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen = []
    monkeypatch.setattr(
        "backend.planning.tools.record_observation",
        lambda observation, **_kwargs: seen.append(observation) or {"ok": True},
    )
    planifier_inspection({"ouvrage_id": "M3", "user_id": 99}, user_id=12)
    planifier_inspection({"ouvrage_id": "M3", "user_id": 99})
    assert seen[0]["user_id"] == 12
    assert "user_id" not in seen[1]
