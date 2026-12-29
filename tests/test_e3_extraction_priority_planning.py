"""E3 tests: extraction JSON (TEST-06), priority cases, planning outage (TEST-07)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from fastapi.testclient import TestClient

from backend.extraction import extract_note, parse_and_normalize
from backend.main import app
from backend.planning.store import history_for, list_ouvrages, record_observation, replay_outbox
from backend.planning.tools import planifier_inspection
from backend.priority import calculer_priorite, compute_priority, load_priority_cases
from backend.priority.mapping import map_evolution, parse_largeur_mm, priority_inputs_from_extraction


def test_parse_extraction_json_with_missing_fields() -> None:
    raw = 'Voici le resultat: {"ouvrage":"M3","zone":"parement nord","largeur_declaree":null,"evolution":"s\'allonge"}'
    parsed = parse_and_normalize(raw)
    assert parsed is not None
    assert parsed["ouvrage"] == "M3"
    assert parsed["largeur_declaree"] is None
    assert "largeur_declaree" in parsed["missing"]
    assert set(parsed) >= {"ouvrage", "zone", "largeur_declaree", "evolution", "missing"}


def test_06_extract_note_returns_four_keys() -> None:
    """TEST-06: extraction of a test note yields JSON with the 4 F5 keys."""
    gold = {
        "ouvrage": "M3",
        "zone": "parement nord",
        "largeur_declaree": "1 mm (déclarée, non mesurée)",
        "evolution": "s'allonge",
        "missing": [],
    }

    def fake_generate(_note: str) -> str:
        return json.dumps(gold, ensure_ascii=False)

    result = extract_note(
        "Mur M3, fissure de 1 mm sur le parement nord qui s'allonge depuis le mois dernier.",
        generate_fn=fake_generate,
    )
    for key in ("ouvrage", "zone", "largeur_declaree", "evolution"):
        assert key in result
    assert result["ouvrage"] == "M3"
    assert result["missing"] == []


def test_extract_note_retries_once_on_invalid_json() -> None:
    calls = {"n": 0}

    def flaky(_note: str) -> str:
        calls["n"] += 1
        if calls["n"] == 1:
            return "pas du json"
        return json.dumps(
            {
                "ouvrage": "T6",
                "zone": "ame poutre P2",
                "largeur_declaree": "1,5 mm (déclarée, non mesurée)",
                "evolution": None,
                "missing": ["evolution"],
            },
            ensure_ascii=False,
        )

    result = extract_note("Inspection T6", generate_fn=flaky)
    assert calls["n"] == 2
    assert result["ouvrage"] == "T6"
    assert "evolution" in result["missing"]


def test_priority_ten_hand_cases_match_expected() -> None:
    cases = load_priority_cases()
    assert len(cases) == 10
    for case in cases:
        got = compute_priority(case["inputs"])
        expected = case["expected"]
        assert got["score"] == expected["score"], case["cas_id"]
        assert got["niveau"] == expected["niveau"], case["cas_id"]
        assert got["delai_recommande_jours"] == expected["delai_recommande_jours"], case["cas_id"]
        assert got["validation_ingenieur"] is True
        assert got["jamais_sur"] is True
        for reason in expected["raisons_attendues"]:
            assert reason in got["raisons"], f"{case['cas_id']}: missing {reason} in {got['raisons']}"
        assert got["niveau"] != "sur"
        assert got.get("declaration") not in {"ouvrage sur", "ouvrage sûr", "safe"}


def test_priority_safety_override_never_says_safe() -> None:
    got = compute_priority(
        {
            "ouvrage_id": "T6",
            "type_ouvrage": "tablier",
            "fissure_vue": False,
            "largeur_declaree_mm": None,
            "evolution": "rapide_ou_chute",
            "doute_vision": False,
            "alerte_securite": True,
        }
    )
    assert got["score"] == 1.0
    assert got["niveau"] == "critique_alerte"
    assert got["delai_recommande_jours"] == 1


def _init_tmp_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    sys.path.insert(0, str(ROOT_DIR / "data" / "planning"))
    sys.path.insert(0, str(ROOT_DIR / "data" / "fictif"))
    import build_fictif_data
    import init_planning_db

    tmp_db = tmp_path / "fissurscan.db"
    tmp_outbox = tmp_path / "outbox_pending.jsonl"
    monkeypatch.setattr(init_planning_db, "DB_PATH", tmp_db)
    monkeypatch.setattr(init_planning_db, "OUTBOX_PATH", tmp_outbox)
    monkeypatch.setattr(init_planning_db, "ensure_registre", lambda: build_fictif_data.OUVRAGES_30)
    init_planning_db.init_db(reset=True)
    return tmp_db


def test_map_lists_30_fictitious_ouvrages(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    db_path = _init_tmp_db(tmp_path, monkeypatch)
    rows = list_ouvrages(db_path=db_path)
    assert len(rows) == 30
    ids = {row["id"] for row in rows}
    assert "M3" in ids
    for row in rows:
        assert "lat" not in row and "lon" not in row
        assert 0 <= float(row["x_fictif"]) <= 1000
        assert 0 <= float(row["y_fictif"]) <= 1000


def test_history_for_m3_baseline(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    db_path = _init_tmp_db(tmp_path, monkeypatch)
    rows = history_for("M3", db_path=db_path)
    assert rows
    assert rows[0]["ouvrage_id"] == "M3"


def test_07_planning_outage_keeps_observation_in_outbox(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """TEST-07: planning outage keeps the observation and signals the failure."""
    db_path = _init_tmp_db(tmp_path, monkeypatch)
    outbox = tmp_path / "outbox_pending.jsonl"
    result = record_observation(
        {
            "ouvrage_id": "M3",
            "note_brute": "Mur M3 fissure declaree 1 mm",
            "priorite_niveau": "elevee",
            "priorite_score": 0.75,
            "delai_recommande_jours": 14,
        },
        db_path=db_path,
        outbox_path=outbox,
        simulate_outage=True,
    )
    assert result["ok"] is False
    assert result["panne"] is True
    assert result["outbox"] is True
    assert outbox.is_file()
    queued = [json.loads(line) for line in outbox.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(queued) == 1
    assert queued[0]["observation"]["ouvrage_id"] == "M3"

    replay = replay_outbox(db_path=db_path, outbox_path=outbox)
    assert replay["replayed"] == 1
    assert replay["remaining"] == 0


def test_mapping_largeur_and_evolution_from_extraction() -> None:
    assert parse_largeur_mm("1 mm (déclarée, non mesurée)") == 1.0
    assert parse_largeur_mm("0,4 mm (déclarée, non mesurée)") == 0.4
    assert parse_largeur_mm(None) is None
    assert map_evolution("s'allonge") == "active_lente"
    assert map_evolution("stable") == "stable"
    assert map_evolution("s'élargit rapidement") == "rapide_ou_chute"
    assert map_evolution(None) == "inconnue"


def test_calculer_priorite_from_extraction_never_safe() -> None:
    extraction = {
        "ouvrage": "M3",
        "zone": "parement nord",
        "largeur_declaree": "1 mm (déclarée, non mesurée)",
        "evolution": "s'allonge",
        "missing": [],
    }
    result = calculer_priorite(extraction=extraction)
    inputs = priority_inputs_from_extraction(extraction)
    assert inputs["fissure_vue"] is True
    assert inputs["largeur_declaree_mm"] == 1.0
    assert result["validation_ingenieur"] is True
    assert result["jamais_sur"] is True
    assert result["niveau"] != "sur"


def test_api_ouvrages_and_history_m3() -> None:
    client = TestClient(app)
    listed = client.get("/api/ouvrages")
    assert listed.status_code == 200
    payload = listed.json()
    assert payload["total"] == 30
    ids = {row["id"] for row in payload["ouvrages"]}
    assert "M3" in ids
    history = client.get("/api/history/M3")
    assert history.status_code == 200
    body = history.json()
    assert body["ouvrage_id"] == "M3"
    assert "historique" in body
    assert "planning" in body


def test_api_priority_and_extract_status() -> None:
    client = TestClient(app)
    status = client.get("/api/extract/status")
    assert status.status_code == 200
    assert "inference" in status.json()
    priorite = client.post(
        "/api/priority",
        json={
            "ouvrage_id": "T6",
            "type_ouvrage": "tablier",
            "fissure_vue": True,
            "largeur_declaree_mm": 1.5,
            "evolution": "inconnue",
            "doute_vision": False,
        },
    )
    assert priorite.status_code == 200
    body = priorite.json()
    assert body["validation_ingenieur"] is True
    assert body["jamais_sur"] is True
    assert "sur" != body["niveau"]


def test_planifier_inspection_outage_tool(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    db_path = _init_tmp_db(tmp_path, monkeypatch)
    outbox = tmp_path / "outbox_pending.jsonl"
    monkeypatch.setattr("backend.planning.store.PLANNING_DB_PATH", db_path)
    monkeypatch.setattr("backend.planning.store.OUTBOX_PATH", outbox)
    result = planifier_inspection(
        {
            "ouvrage_id": "M3",
            "note_brute": "Mur M3 fissure declaree 1 mm",
            "priorite_niveau": "elevee",
            "priorite_score": 0.75,
            "delai_recommande_jours": 14,
        },
        simulate_outage=True,
    )
    assert result["ok"] is False
    assert result["panne"] is True
    assert result["outil"] == "planifier_inspection"
