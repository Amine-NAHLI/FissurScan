"""Neon planning persistence using the shared PostgreSQL schema.

The caller must supply a trusted ``user_id`` from authentication for writes.
Media files belong to Cloudinary and are not handled by this module.
"""

from __future__ import annotations

import os
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from backend.config import ROOT_DIR
from backend.planning import outbox as outbox_file
from backend.planning.store import (
    OUTBOX_PATH,
    PlanningOutageError,
    _append_outbox,
    _utc_now,
    ensure_registre,
)


def _connect() -> psycopg.Connection:
    load_dotenv(ROOT_DIR / ".env")
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise PlanningOutageError("DATABASE_URL absent : planning Neon indisponible.")
    try:
        return psycopg.connect(database_url, connect_timeout=5, row_factory=dict_row)
    except psycopg.OperationalError as exc:
        raise PlanningOutageError("Planning Neon injoignable.") from exc


def _serialize_dates(row: dict[str, Any]) -> dict[str, Any]:
    return {key: value.isoformat() if isinstance(value, date) else value for key, value in row.items()}


def list_ouvrages(
    priorite: str | None = None,
    date_visite: str | None = None,
) -> list[dict[str, Any]]:
    try:
        with _connect() as conn:
            rows = conn.execute(
                """
                SELECT o.id, o.type, o.label, o.x_fictif, o.y_fictif,
                       o.statut_suivi, o.derniere_inspection_date,
                       p.priorite_niveau, p.date_proposee, p.statut AS planning_statut
                FROM ouvrages o
                LEFT JOIN LATERAL (
                    SELECT priorite_niveau, date_proposee, statut
                    FROM planning
                    WHERE ouvrage_id = o.id
                    ORDER BY id DESC
                    LIMIT 1
                ) p ON TRUE
                ORDER BY o.id
                """
            ).fetchall()
    except psycopg.Error as exc:
        raise PlanningOutageError("Lecture du planning Neon impossible.") from exc
    result = []
    for raw in rows:
        row = _serialize_dates(raw)
        if priorite and row["priorite_niveau"] != priorite:
            continue
        if date_visite and row["date_proposee"] != date_visite and row["derniere_inspection_date"] != date_visite:
            continue
        result.append(row)
    return result


def history_for(ouvrage_id: str) -> list[dict[str, Any]]:
    try:
        with _connect() as conn:
            rows = conn.execute(
                """
                SELECT id, ouvrage_id, inspection_id, resume, created_at
                FROM historique WHERE ouvrage_id = %s
                ORDER BY created_at DESC, id DESC
                """,
                (ouvrage_id,),
            ).fetchall()
    except psycopg.Error as exc:
        raise PlanningOutageError("Lecture de l'historique Neon impossible.") from exc
    return [_serialize_dates(row) for row in rows]


def list_planning(ouvrage_id: str | None = None) -> list[dict[str, Any]]:
    try:
        with _connect() as conn:
            rows = conn.execute(
                """
                SELECT id, ouvrage_id, date_proposee, statut, priorite_niveau,
                       valide_par, inspection_id, commentaire, updated_at
                FROM planning
                WHERE (%s::text IS NULL OR ouvrage_id = %s)
                ORDER BY date_proposee ASC, id ASC
                """,
                (ouvrage_id, ouvrage_id),
            ).fetchall()
    except psycopg.Error as exc:
        raise PlanningOutageError("Lecture du planning Neon impossible.") from exc
    return [_serialize_dates(row) for row in rows]


def planning_for(ouvrage_id: str) -> list[dict[str, Any]]:
    return list_planning(ouvrage_id)


def record_observation(
    observation: dict[str, Any],
    *,
    outbox_path: Path | None = None,
    simulate_outage: bool = False,
    _queue_on_failure: bool = True,
) -> dict[str, Any]:
    target_outbox = outbox_path or OUTBOX_PATH
    ouvrage_id = str(observation.get("ouvrage_id") or "").strip().upper()
    if ouvrage_id not in {str(item["id"]) for item in ensure_registre()}:
        return {
            "ok": False,
            "panne": False,
            "outbox": False,
            "invalid_input": True,
            "message": f"Identifiant d'ouvrage inconnu : {ouvrage_id or '(vide)'}. Indiquez un des 30 ouvrages fictifs.",
        }
    user_id = observation.get("user_id")
    if not isinstance(user_id, int) or isinstance(user_id, bool) or user_id <= 0:
        return {
            "ok": False,
            "panne": False,
            "outbox": False,
            "auth_required": True,
            "message": "Connexion requise pour enregistrer une inspection dans Neon.",
        }
    observation = {
        **observation,
        "ouvrage_id": ouvrage_id,
        "outbox_event_id": outbox_file.event_id(observation.get("outbox_event_id")),
    }
    event = {"queued_at": _utc_now(), "observation": observation}
    if simulate_outage:
        if _queue_on_failure:
            _append_outbox(event, target_outbox)
        return {
            "ok": False,
            "panne": True,
            "outbox": _queue_on_failure,
            "message": "Planning injoignable : observation conservee dans l'outbox local.",
        }

    priority_level = str(observation.get("priorite_niveau") or "moderee")
    delay = max(1, int(observation.get("delai_recommande_jours", 60)))
    proposed = date.today() + timedelta(days=delay)
    priority_json = {
        "score": observation.get("priorite_score", 0.0),
        "niveau": priority_level,
        "raisons": observation.get("priorite_raisons") or [],
        "delai_recommande_jours": delay,
        "validation_ingenieur": True,
    }
    try:
        with _connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO inspections
                    (ouvrage_id, user_id, note_brute, vision_json, extraction_json,
                     priorite_json, outbox_event_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s::uuid)
                    ON CONFLICT (outbox_event_id) DO NOTHING
                    RETURNING id
                    """,
                    (
                        ouvrage_id,
                        user_id,
                        observation.get("note_brute"),
                        Jsonb(observation["vision_json"]) if observation.get("vision_json") is not None else None,
                        Jsonb(observation["extraction_json"]) if observation.get("extraction_json") is not None else None,
                        Jsonb(priority_json),
                        observation["outbox_event_id"],
                    ),
                )
                inserted = cur.fetchone()
                if inserted is None:
                    cur.execute(
                        """
                        SELECT i.id AS inspection_id, p.id AS planning_id,
                               p.date_proposee, p.statut, p.priorite_niveau
                        FROM inspections i
                        JOIN planning p ON p.inspection_id = i.id
                        WHERE i.outbox_event_id = %s::uuid
                        ORDER BY p.id DESC LIMIT 1
                        """,
                        (observation["outbox_event_id"],),
                    )
                    previous = cur.fetchone()
                    if previous is None:
                        raise RuntimeError("Inspection rejouée sans proposition de visite.")
                    return {
                        "ok": True,
                        "panne": False,
                        "inspection_id": int(previous["inspection_id"]),
                        "planning": {
                            "id": int(previous["planning_id"]),
                            "ouvrage_id": ouvrage_id,
                            "date_proposee": previous["date_proposee"].isoformat(),
                            "statut": previous["statut"],
                            "priorite_niveau": previous["priorite_niveau"],
                            "validation_ingenieur": True,
                        },
                    }
                inspection_id = int(inserted["id"])
                cur.execute(
                    """
                    INSERT INTO historique (ouvrage_id, inspection_id, resume)
                    VALUES (%s, %s, %s)
                    """,
                    (
                        ouvrage_id,
                        inspection_id,
                        observation.get("resume") or f"Observation enregistree ({priority_level})",
                    ),
                )
                cur.execute(
                    """
                    INSERT INTO planning
                    (ouvrage_id, inspection_id, date_proposee, statut, priorite_niveau, commentaire)
                    VALUES (%s, %s, %s, 'propose', %s, %s)
                    RETURNING id
                    """,
                    (
                        ouvrage_id,
                        inspection_id,
                        proposed,
                        priority_level,
                        "Proposition automatique, validation ingenieur requise",
                    ),
                )
                planning_id = int(cur.fetchone()["id"])
        return {
            "ok": True,
            "panne": False,
            "inspection_id": inspection_id,
            "planning": {
                "id": planning_id,
                "ouvrage_id": ouvrage_id,
                "date_proposee": proposed.isoformat(),
                "statut": "propose",
                "priorite_niveau": priority_level,
                "validation_ingenieur": True,
            },
        }
    except PlanningOutageError as exc:
        if _queue_on_failure:
            _append_outbox(event, target_outbox)
        return {
            "ok": False,
            "panne": True,
            "outbox": _queue_on_failure,
            "message": f"Planning Neon injoignable : observation conservee. Detail: {exc}",
        }
    except (psycopg.OperationalError, psycopg.InterfaceError) as exc:
        if _queue_on_failure:
            _append_outbox(event, target_outbox)
        return {
            "ok": False,
            "panne": True,
            "outbox": _queue_on_failure,
            "message": "Planning Neon injoignable : observation conservee dans l'outbox local.",
        }
    except psycopg.IntegrityError:
        return {
            "ok": False,
            "panne": False,
            "outbox": False,
            "invalid_input": True,
            "message": "Inspection refusée : utilisateur ou ouvrage absent de Neon.",
        }


def replay_outbox(outbox_path: Path | None = None) -> dict[str, int]:
    target_outbox = outbox_path or OUTBOX_PATH
    return outbox_file.replay(
        target_outbox,
        lambda observation: record_observation(
            observation,
            outbox_path=target_outbox,
            _queue_on_failure=False,
        ),
    )
