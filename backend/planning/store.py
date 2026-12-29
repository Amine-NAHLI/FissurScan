"""Planning store with local outbox for outage mode (F12, F14)."""

from __future__ import annotations

import json
import sqlite3
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from backend.config import DATA_DIR, PLANNING_DB_PATH, ROOT_DIR

OUTBOX_PATH = DATA_DIR / "planning" / "outbox_pending.jsonl"
REGISTRE_PATH = DATA_DIR / "fictif" / "registre_ouvrages.json"
INIT_SCRIPT = DATA_DIR / "planning" / "init_planning_db.py"
FICTIF_SCRIPT = DATA_DIR / "fictif" / "build_fictif_data.py"


class PlanningOutageError(RuntimeError):
    """Raised when the planning database cannot be reached."""


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def ensure_registre() -> list[dict[str, Any]]:
    if not REGISTRE_PATH.is_file():
        subprocess.check_call([sys.executable, str(FICTIF_SCRIPT)], cwd=str(ROOT_DIR))
    payload = json.loads(REGISTRE_PATH.read_text(encoding="utf-8"))
    ouvrages = payload.get("ouvrages", [])
    if len(ouvrages) != 30:
        raise RuntimeError(f"Attendu 30 ouvrages fictifs, trouve {len(ouvrages)}")
    return ouvrages


def ensure_db(db_path: Path | None = None) -> Path:
    path = db_path or PLANNING_DB_PATH
    if path.is_file():
        return path
    subprocess.check_call([sys.executable, str(INIT_SCRIPT)], cwd=str(ROOT_DIR))
    if not path.is_file():
        raise PlanningOutageError(f"Base planning absente : {path}")
    return path


def connect(db_path: Path | None = None) -> sqlite3.Connection:
    path = ensure_db(db_path)
    try:
        conn = sqlite3.connect(path)
    except sqlite3.Error as exc:
        raise PlanningOutageError(f"Planning injoignable : {exc}") from exc
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def list_ouvrages(
    priorite: str | None = None,
    date_visite: str | None = None,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Fictitious map/list of 30 ouvrages (C12). Coordinates are schematic only."""
    ouvrages = {str(item["id"]): dict(item) for item in ensure_registre()}
    latest: dict[str, dict[str, Any]] = {}
    try:
        with connect(db_path) as conn:
            rows = conn.execute(
                """
                SELECT p.ouvrage_id, p.date_proposee, p.statut, p.priorite_niveau, p.updated_at
                FROM planning p
                JOIN (
                    SELECT ouvrage_id, MAX(updated_at) AS max_updated
                    FROM planning
                    GROUP BY ouvrage_id
                ) last ON last.ouvrage_id = p.ouvrage_id AND last.max_updated = p.updated_at
                """
            ).fetchall()
            for row in rows:
                latest[str(row["ouvrage_id"])] = dict(row)
    except PlanningOutageError:
        latest = {}

    result: list[dict[str, Any]] = []
    for ouvrage_id, item in ouvrages.items():
        plan = latest.get(ouvrage_id, {})
        record = {
            "id": ouvrage_id,
            "type": item["type"],
            "label": item["label"],
            "x_fictif": item["x_fictif"],
            "y_fictif": item["y_fictif"],
            "statut_suivi": item["statut_suivi"],
            "derniere_inspection_date": item["derniere_inspection_date"],
            "priorite_niveau": plan.get("priorite_niveau"),
            "date_proposee": plan.get("date_proposee"),
            "planning_statut": plan.get("statut"),
        }
        if priorite and record["priorite_niveau"] != priorite:
            continue
        if date_visite and record["date_proposee"] != date_visite and record["derniere_inspection_date"] != date_visite:
            continue
        result.append(record)
    result.sort(key=lambda row: str(row["id"]))
    return result


def history_for(ouvrage_id: str, db_path: Path | None = None) -> list[dict[str, Any]]:
    with connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, ouvrage_id, inspection_id, resume, created_at
            FROM historique
            WHERE ouvrage_id = ?
            ORDER BY created_at DESC, id DESC
            """,
            (ouvrage_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def list_planning(
    db_path: Path | None = None,
    ouvrage_id: str | None = None,
) -> list[dict[str, Any]]:
    query = """
        SELECT id, ouvrage_id, date_proposee, statut, priorite_niveau, valide_par, inspection_id, commentaire, updated_at
        FROM planning
    """
    params: tuple[Any, ...] = ()
    if ouvrage_id:
        query += " WHERE ouvrage_id = ?"
        params = (ouvrage_id,)
    query += " ORDER BY date_proposee ASC, id ASC"
    with connect(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def planning_for(ouvrage_id: str, db_path: Path | None = None) -> list[dict[str, Any]]:
    return list_planning(db_path=db_path, ouvrage_id=ouvrage_id)


def propose_visit(
    ouvrage_id: str,
    priorite_niveau: str,
    delai_jours: int,
    inspection_id: int | None = None,
    commentaire: str = "Proposition automatique, validation ingenieur requise",
    db_path: Path | None = None,
) -> dict[str, Any]:
    proposed = (date.today() + timedelta(days=max(1, int(delai_jours)))).isoformat()
    now = _utc_now()
    with connect(db_path) as conn:
        exists = conn.execute("SELECT 1 FROM ouvrages WHERE id = ?", (ouvrage_id,)).fetchone()
        if exists is None:
            raise ValueError(f"Ouvrage inconnu : {ouvrage_id}")
        cur = conn.execute(
            """
            INSERT INTO planning
            (ouvrage_id, date_proposee, statut, priorite_niveau, valide_par, inspection_id, commentaire, updated_at)
            VALUES (?, ?, 'propose', ?, NULL, ?, ?, ?)
            """,
            (ouvrage_id, proposed, priorite_niveau, inspection_id, commentaire, now),
        )
        conn.commit()
        row_id = int(cur.lastrowid)
    return {
        "id": row_id,
        "ouvrage_id": ouvrage_id,
        "date_proposee": proposed,
        "statut": "propose",
        "priorite_niveau": priorite_niveau,
        "validation_ingenieur": True,
    }


def _append_outbox(event: dict[str, Any], outbox_path: Path) -> None:
    outbox_path.parent.mkdir(parents=True, exist_ok=True)
    with outbox_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(event, ensure_ascii=False) + "\n")


def record_observation(
    observation: dict[str, Any],
    db_path: Path | None = None,
    outbox_path: Path | None = None,
    simulate_outage: bool = False,
) -> dict[str, Any]:
    """Persist an inspection observation, or keep it in the local outbox on outage (F12)."""
    target_db = db_path or PLANNING_DB_PATH
    target_outbox = outbox_path or OUTBOX_PATH
    event = {
        "queued_at": _utc_now(),
        "observation": observation,
    }
    if simulate_outage:
        _append_outbox(event, target_outbox)
        return {
            "ok": False,
            "panne": True,
            "outbox": True,
            "message": "Planning injoignable : observation conservee dans l'outbox local.",
        }

    try:
        with connect(target_db) as conn:
            ouvrage_id = str(observation["ouvrage_id"])
            now = _utc_now()
            cur = conn.execute(
                """
                INSERT INTO inspections
                (ouvrage_id, inspecteur, photo_path, vision_json, note_brute, extraction_json,
                 priorite_niveau, priorite_score, statut_validation, valide_par, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'en_attente', NULL, ?)
                """,
                (
                    ouvrage_id,
                    observation.get("inspecteur", "inspecteur.demo"),
                    observation.get("photo_path"),
                    json.dumps(observation.get("vision_json"), ensure_ascii=False)
                    if observation.get("vision_json") is not None
                    else None,
                    observation.get("note_brute"),
                    json.dumps(observation.get("extraction_json"), ensure_ascii=False)
                    if observation.get("extraction_json") is not None
                    else None,
                    observation.get("priorite_niveau", "moderee"),
                    float(observation.get("priorite_score", 0.0)),
                    now,
                ),
            )
            inspection_id = int(cur.lastrowid)
            conn.execute(
                """
                INSERT INTO historique (ouvrage_id, inspection_id, resume, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (
                    ouvrage_id,
                    inspection_id,
                    observation.get("resume")
                    or f"Observation enregistree ({observation.get('priorite_niveau', 'moderee')})",
                    now,
                ),
            )
            conn.commit()
        planned = propose_visit(
            ouvrage_id=str(observation["ouvrage_id"]),
            priorite_niveau=str(observation.get("priorite_niveau", "moderee")),
            delai_jours=int(observation.get("delai_recommande_jours", 60)),
            inspection_id=inspection_id,
            db_path=target_db,
        )
        return {
            "ok": True,
            "panne": False,
            "inspection_id": inspection_id,
            "planning": planned,
        }
    except (PlanningOutageError, sqlite3.Error, KeyError, ValueError) as exc:
        _append_outbox(event, target_outbox)
        return {
            "ok": False,
            "panne": True,
            "outbox": True,
            "message": f"Planning injoignable : observation conservee. Detail: {exc}",
        }


def replay_outbox(
    db_path: Path | None = None,
    outbox_path: Path | None = None,
) -> dict[str, Any]:
    target_outbox = outbox_path or OUTBOX_PATH
    if not target_outbox.is_file():
        return {"replayed": 0, "remaining": 0}
    lines = [line for line in target_outbox.read_text(encoding="utf-8").splitlines() if line.strip()]
    remaining: list[str] = []
    replayed = 0
    for line in lines:
        event = json.loads(line)
        result = record_observation(event["observation"], db_path=db_path, outbox_path=target_outbox)
        if result.get("ok"):
            replayed += 1
        else:
            remaining.append(line)
    target_outbox.write_text(("\n".join(remaining) + ("\n" if remaining else "")), encoding="utf-8")
    return {"replayed": replayed, "remaining": len(remaining)}
