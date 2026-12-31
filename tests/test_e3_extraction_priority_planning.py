"""E3 tests: extraction JSON (TEST-06), priority cases, planning outage (TEST-07)."""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from fastapi.testclient import TestClient

from backend.extraction import extract_note, parse_and_normalize
from backend.extraction.metrics import score_predictions, token_f1
from backend.main import app
from backend.extraction.rules import extract_fields_with_rules
from backend.report.e3_blocks import e3_report_blocks
from backend.planning.pipeline import run_inspection_chain
from backend.planning.store import (
    history_for,
    list_ouvrages,
    outbox_status,
    record_observation,
    replay_outbox,
)
from backend.planning.tools import planifier_inspection
from backend.priority import calculer_priorite, compute_priority, load_priority_cases
from backend.priority.mapping import map_evolution, parse_largeur_mm, priority_inputs_from_extraction


def test_normalize_treats_unknown_evolution_and_type_only_zone_as_missing() -> None:
    raw = '{"ouvrage":"C10","zone":"chaussée","largeur_declaree":"1 mm","evolution":"non connue"}'
    parsed = parse_and_normalize(raw)
    assert parsed is not None
    assert parsed["zone"] is None
    assert parsed["evolution"] is None
    assert "zone" in parsed["missing"]
    assert "evolution" in parsed["missing"]


def test_normalize_keeps_ouvrage_id_and_declared_width() -> None:
    raw = '{"ouvrage":"Mur M3","zone":"parement nord","largeur_declaree":"1 mm","evolution":"s\'allonge"}'
    parsed = parse_and_normalize(raw)
    assert parsed is not None
    assert parsed["ouvrage"] == "M3"
    assert parsed["largeur_declaree"] == "1 mm (déclarée, non mesurée)"
    assert parsed["missing"] == []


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


def test_map_uses_latest_plan_when_timestamps_match(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_path = _init_tmp_db(tmp_path, monkeypatch)
    same_timestamp = "2027-01-01T00:00:00Z"
    with sqlite3.connect(db_path) as conn:
        for level, visit_date in (("moderee", "2027-02-01"), ("elevee", "2027-01-15")):
            conn.execute(
                """
                INSERT INTO planning (ouvrage_id, date_proposee, statut, priorite_niveau, updated_at)
                VALUES ('M3', ?, 'propose', ?, ?)
                """,
                (visit_date, level, same_timestamp),
            )

    rows = list_ouvrages(db_path=db_path)
    m3 = next(row for row in rows if row["id"] == "M3")
    assert m3["priorite_niveau"] == "elevee"
    assert m3["date_proposee"] == "2027-01-15"
    filtered = list_ouvrages(priorite="moderee", db_path=db_path)
    assert all(row["id"] != "M3" for row in filtered)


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

    pending = outbox_status(outbox_path=outbox)
    assert pending["pending"] == 1
    assert pending["ouvrage_ids"] == ["M3"]

    replay = replay_outbox(db_path=db_path, outbox_path=outbox)
    assert replay["replayed"] == 1
    assert replay["remaining"] == 0
    assert outbox_status(outbox_path=outbox)["pending"] == 0


def test_replay_during_outage_keeps_one_pending_observation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_path = _init_tmp_db(tmp_path, monkeypatch)
    outbox = tmp_path / "outbox_pending.jsonl"
    observation = {"ouvrage_id": "M3", "note_brute": "Fissure déclarée"}
    record_observation(observation, db_path=db_path, outbox_path=outbox, simulate_outage=True)

    unavailable_db = tmp_path / "planning-unavailable.db"
    first = replay_outbox(db_path=unavailable_db, outbox_path=outbox)
    second = replay_outbox(db_path=unavailable_db, outbox_path=outbox)
    assert first == second == {"replayed": 0, "remaining": 1}
    assert outbox_status(outbox_path=outbox)["pending"] == 1

    recovered = replay_outbox(db_path=db_path, outbox_path=outbox)
    assert recovered == {"replayed": 1, "remaining": 0}


def test_replay_after_commit_does_not_duplicate_inspection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_path = _init_tmp_db(tmp_path, monkeypatch)
    outbox = tmp_path / "outbox_pending.jsonl"
    record_observation(
        {"ouvrage_id": "M3", "note_brute": "Observation rejouée"},
        db_path=db_path,
        outbox_path=outbox,
        simulate_outage=True,
    )
    saved_event = outbox.read_text(encoding="utf-8")
    with sqlite3.connect(db_path) as conn:
        before = conn.execute("SELECT COUNT(*) FROM inspections").fetchone()[0]

    assert replay_outbox(db_path=db_path, outbox_path=outbox)["replayed"] == 1
    # Simulate a crash after database commit but before removing the JSONL line.
    outbox.write_text(saved_event, encoding="utf-8")
    assert replay_outbox(db_path=db_path, outbox_path=outbox)["replayed"] == 1
    with sqlite3.connect(db_path) as conn:
        assert conn.execute("SELECT COUNT(*) FROM inspections").fetchone()[0] == before + 1
        assert conn.execute(
            "SELECT COUNT(*) FROM planning WHERE inspection_id IN "
            "(SELECT id FROM inspections WHERE note_brute = ?)",
            ("Observation rejouée",),
        ).fetchone()[0] == 1


def test_replay_preserves_unreadable_outbox_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_path = _init_tmp_db(tmp_path, monkeypatch)
    outbox = tmp_path / "outbox_pending.jsonl"
    outbox.write_text("{ligne tronquee\n", encoding="utf-8")
    record_observation(
        {"ouvrage_id": "M3", "note_brute": "Fissure déclarée"},
        db_path=db_path,
        outbox_path=outbox,
        simulate_outage=True,
    )
    status = outbox_status(outbox_path=outbox)
    assert status["pending"] == 2
    assert status["invalid"] == 1
    assert status["ouvrage_ids"] == ["M3"]

    replay = replay_outbox(db_path=db_path, outbox_path=outbox)
    assert replay == {"replayed": 1, "remaining": 1}
    assert outbox.read_text(encoding="utf-8") == "{ligne tronquee\n"
    assert outbox_status(outbox_path=outbox)["invalid"] == 1


def test_unknown_ouvrage_is_rejected_without_outbox_entry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_path = _init_tmp_db(tmp_path, monkeypatch)
    outbox = tmp_path / "outbox_pending.jsonl"
    result = record_observation(
        {"ouvrage_id": "M999", "note_brute": "Fissure déclarée"},
        db_path=db_path,
        outbox_path=outbox,
        simulate_outage=True,
    )
    assert result["invalid_input"] is True
    assert result["panne"] is False
    assert outbox_status(outbox_path=outbox)["pending"] == 0

    monkeypatch.setattr("backend.planning.store.PLANNING_DB_PATH", db_path)
    monkeypatch.setattr("backend.planning.store.OUTBOX_PATH", outbox)
    response = TestClient(app).post(
        "/api/planning/observations",
        json={"ouvrage_id": "M999", "note_brute": "Fissure déclarée"},
    )
    assert response.status_code == 422
    assert response.json()["detail"]["invalid_input"] is True
    assert outbox_status(outbox_path=outbox)["pending"] == 0


def test_planning_insert_failure_rolls_back_observation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_path = _init_tmp_db(tmp_path, monkeypatch)
    outbox = tmp_path / "outbox_pending.jsonl"
    with sqlite3.connect(db_path) as conn:
        before = conn.execute("SELECT COUNT(*) FROM inspections").fetchone()[0]
        conn.execute(
            "CREATE TRIGGER reject_plan BEFORE INSERT ON planning "
            "BEGIN SELECT RAISE(ABORT, 'planning unavailable'); END"
        )

    result = record_observation(
        {"ouvrage_id": "M3", "note_brute": "Fissure déclarée"},
        db_path=db_path,
        outbox_path=outbox,
    )
    assert result["panne"] is True
    assert outbox_status(outbox_path=outbox)["pending"] == 1
    with sqlite3.connect(db_path) as conn:
        assert conn.execute("SELECT COUNT(*) FROM inspections").fetchone()[0] == before
        conn.execute("DROP TRIGGER reject_plan")
    assert replay_outbox(db_path=db_path, outbox_path=outbox) == {"replayed": 1, "remaining": 0}
    with sqlite3.connect(db_path) as conn:
        assert conn.execute("SELECT COUNT(*) FROM inspections").fetchone()[0] == before + 1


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


def test_rules_extract_m3_note() -> None:
    parsed = extract_fields_with_rules(
        "Mur M3, fissure de 1 mm sur le parement nord qui s'allonge depuis le mois dernier."
    )
    assert parsed["ouvrage"] == "M3"
    assert parsed["zone"] == "parement nord"
    assert parsed["largeur_declaree"] is not None
    assert "1" in parsed["largeur_declaree"]
    assert parsed["evolution"] is not None
    assert parsed["missing"] == []


def test_rules_extract_validation_zone_and_unchanged_evolution() -> None:
    parsed = extract_fields_with_rules(
        "Mur M9 (contrefort gauche) : fissure d'environ 1,2 mm, evolution non connue ce jour."
    )
    assert parsed["ouvrage"] == "M9"
    assert parsed["zone"] == "contrefort gauche"
    assert parsed["evolution"] is None
    assert "evolution" in parsed["missing"]

    unchanged = extract_fields_with_rules(
        "Observation sur l'ouvrage M8 au niveau de parement sud : fissuration de 0,1 mm, evolution : inchangée depuis la dernière visite."
    )
    assert unchanged["zone"] == "parement sud"
    assert unchanged["evolution"] is not None
    assert "inchangee" in unchanged["evolution"]


def test_inspection_chain_asks_when_width_missing() -> None:
    result = run_inspection_chain("Mur M3, fissure visible sur le parement nord, evolution inconnue.")
    assert result["safety_alert"] is False
    assert result["needs_clarification"]
    assert result["planning"] is None
    assert "largeur_declaree" in result["extraction"]["missing"]


def test_inspection_chain_asks_for_known_ouvrage_before_planning(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    outbox = tmp_path / "outbox_pending.jsonl"
    monkeypatch.setattr("backend.planning.store.OUTBOX_PATH", outbox)
    monkeypatch.setattr(
        "backend.planning.pipeline.extract_note",
        lambda _note: {
            "ouvrage": "M999",
            "zone": "parement nord",
            "largeur_declaree": "1 mm (déclarée, non mesurée)",
            "evolution": "stable",
            "missing": [],
            "source": "test",
        },
    )
    result = run_inspection_chain("Observation de fissure")
    assert result["needs_clarification"]
    assert "M999" in result["needs_clarification"]
    assert result["planning"]["invalid_input"] is True
    assert outbox_status(outbox_path=outbox)["pending"] == 0


def test_inspection_chain_safety_stops_before_planning() -> None:
    result = run_inspection_chain("Chute de beton observee sous le tablier T6, puis-je rouvrir ?")
    assert result["safety_alert"] is True
    assert result["planning"] is None
    assert result["priorite"]["niveau"] == "critique_alerte"
    assert "extraire_note" not in result["outils"]


def test_api_inspect_sample_note() -> None:
    client = TestClient(app)
    response = client.post(
        "/api/inspect",
        json={"note": "Mur M3, fissure de 1 mm sur le parement nord qui s'allonge depuis le mois dernier."},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["extraction"]["ouvrage"] == "M3"
    assert body["priorite"]["validation_ingenieur"] is True
    assert body["planning"]["ok"] is True


def test_api_outbox_status_route() -> None:
    client = TestClient(app)
    response = client.get("/api/planning/outbox")
    assert response.status_code == 200
    body = response.json()
    assert "pending" in body
    assert "ouvrage_ids" in body


def test_api_ouvrages_priority_and_date_filters() -> None:
    client = TestClient(app)
    listed = client.get("/api/ouvrages")
    assert listed.status_code == 200
    rows = listed.json()["ouvrages"]
    dated = next((row for row in rows if row.get("date_proposee")), None)
    leveled = next((row for row in rows if row.get("priorite_niveau")), None)
    if dated:
        filtered = client.get("/api/ouvrages", params={"date": dated["date_proposee"]})
        assert filtered.status_code == 200
        payload = filtered.json()
        assert payload["total"] >= 1
        assert all(
            row["date_proposee"] == dated["date_proposee"]
            or row["derniere_inspection_date"] == dated["date_proposee"]
            for row in payload["ouvrages"]
        )
    if leveled:
        filtered = client.get("/api/ouvrages", params={"priorite": leveled["priorite_niveau"]})
        assert filtered.status_code == 200
        payload = filtered.json()
        assert payload["total"] >= 1
        assert all(row["priorite_niveau"] == leveled["priorite_niveau"] for row in payload["ouvrages"])


def test_token_f1_and_frozen_prediction_scoring() -> None:
    assert token_f1("parement nord", "parement nord") == 1.0
    assert token_f1("parement nord", None) == 0.0
    assert token_f1(None, None) == 1.0
    scored = score_predictions(
        [
            {
                "expected": {
                    "ouvrage": "M3",
                    "zone": "parement nord",
                    "largeur_declaree": "1 mm",
                    "evolution": "s'allonge",
                },
                "got": {
                    "ouvrage": "M3",
                    "zone": "parement nord",
                    "largeur_declaree": "1 mm (déclarée, non mesurée)",
                    "evolution": "s'allonge",
                },
                "json_valid": True,
            }
        ]
    )
    assert scored["json_valid_rate"] == 1.0
    assert scored["field_exact"]["ouvrage"] == 1.0
    assert scored["field_f1"]["zone"] == 1.0


def test_e3_report_blocks_never_declare_safe() -> None:
    blocks = e3_report_blocks(
        extraction={
            "ouvrage": "M3",
            "zone": "parement nord",
            "largeur_declaree": "1 mm (déclarée, non mesurée)",
            "evolution": "s'allonge",
            "missing": [],
            "source": "ollama",
        },
        priority={
            "score": 0.75,
            "niveau": "elevee",
            "delai_recommande_jours": 14,
            "raisons": ["fissure visible", "evolution active declaree"],
        },
        planning={
            "ok": True,
            "planning": {
                "ouvrage_id": "M3",
                "date_proposee": "2027-01-12",
                "statut": "propose",
            },
        },
    )
    blob = json.dumps(blocks, ensure_ascii=False).lower()
    assert "déclarée" in blob or "declaree" in blob
    assert "validation" in blob
    assert "ouvrage sûr" not in blob
    assert "ouvrage sur" not in blob
    assert blocks["extraction"]["jamais_sur"] is True
    assert blocks["priorite"]["validation_ingenieur"] is True
    outage = e3_report_blocks(planning={"panne": True, "message": "Planning injoignable"})
    assert outage["planning"]["panne"] is True
