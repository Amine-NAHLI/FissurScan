"""Initialize and verify the FissurScan local SQLite planning database (F12, F14).

Populates data/planning/fissurscan.db with:
  - 30 fictitious structures from data/fictif/registre_ouvrages.json (C12)
  - Baseline fictitious inspections & history entries (F14)
  - Initial inspection schedule (planning) & tool execution log (journal)
  - Empty outbox_pending.jsonl for F12 outage mode resilience
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

PLANNING_DIR = Path(__file__).resolve().parent
DATA_DIR = PLANNING_DIR.parent
DB_PATH = PLANNING_DIR / "fissurscan.db"
OUTBOX_PATH = PLANNING_DIR / "outbox_pending.jsonl"
REGISTRE_PATH = DATA_DIR / "fictif" / "registre_ouvrages.json"
FICTIF_BUILDER = DATA_DIR / "fictif" / "build_fictif_data.py"

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS ouvrages (
    id TEXT PRIMARY KEY,
    type TEXT NOT NULL CHECK(type IN ('mur', 'tablier', 'chaussee')),
    label TEXT NOT NULL,
    zone_principale TEXT NOT NULL,
    materiau TEXT NOT NULL,
    annee_construction_fictive INTEGER NOT NULL,
    exposition TEXT NOT NULL,
    x_fictif REAL NOT NULL,
    y_fictif REAL NOT NULL,
    statut_suivi TEXT NOT NULL,
    derniere_inspection_date TEXT NOT NULL,
    notes_contexte TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS inspections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ouvrage_id TEXT NOT NULL REFERENCES ouvrages(id) ON DELETE CASCADE,
    inspecteur TEXT NOT NULL,
    photo_path TEXT,
    vision_json TEXT,
    note_brute TEXT,
    extraction_json TEXT,
    priorite_niveau TEXT NOT NULL,
    priorite_score REAL NOT NULL,
    outbox_event_id TEXT,
    statut_validation TEXT NOT NULL DEFAULT 'en_attente',
    valide_par TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS planning (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ouvrage_id TEXT NOT NULL REFERENCES ouvrages(id) ON DELETE CASCADE,
    date_proposee TEXT NOT NULL,
    statut TEXT NOT NULL CHECK(statut IN ('propose', 'valide', 'realise', 'annule')),
    priorite_niveau TEXT NOT NULL,
    valide_par TEXT,
    inspection_id INTEGER REFERENCES inspections(id) ON DELETE SET NULL,
    commentaire TEXT,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS historique (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ouvrage_id TEXT NOT NULL REFERENCES ouvrages(id) ON DELETE CASCADE,
    inspection_id INTEGER REFERENCES inspections(id) ON DELETE SET NULL,
    resume TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS journal (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    utilisateur TEXT NOT NULL,
    outil TEXT NOT NULL,
    args_json TEXT NOT NULL,
    ok INTEGER NOT NULL CHECK(ok IN (0, 1)),
    duree_ms INTEGER NOT NULL,
    created_at TEXT NOT NULL
);

"""

BASELINE_INSPECTIONS = [
    {
        "ouvrage_id": "M3",
        "inspecteur": "inspecteur.demo",
        "note_brute": "Mur M3 parement nord : fissure longitudinale de 0,8 mm relevee lors de la visite precedente.",
        "extraction_json": {"ouvrage": "M3", "zone": "parement nord", "largeur_declaree": "0,8 mm (déclarée, non mesurée)", "evolution": "active", "missing": []},
        "priorite_niveau": "elevee",
        "priorite_score": 0.75,
        "statut_validation": "valide",
        "valide_par": "ingenieur.demo",
        "created_at": "2025-12-01T09:30:00Z",
        "date_proposee": "2026-01-15",
        "planning_statut": "propose",
    },
    {
        "ouvrage_id": "T2",
        "inspecteur": "inspecteur.demo",
        "note_brute": "Tablier T2 hourdis superieur : maillage de fissures fines de 0,4 mm en progression lente.",
        "extraction_json": {"ouvrage": "T2", "zone": "hourdis superieur", "largeur_declaree": "0,4 mm (déclarée, non mesurée)", "evolution": "en progression lente", "missing": []},
        "priorite_niveau": "elevee",
        "priorite_score": 0.70,
        "statut_validation": "en_attente",
        "valide_par": None,
        "created_at": "2025-10-11T14:15:00Z",
        "date_proposee": "2026-01-10",
        "planning_statut": "propose",
    },
    {
        "ouvrage_id": "T6",
        "inspecteur": "inspecteur.demo",
        "note_brute": "Tablier T6 ame poutre P2 : fissure oblique estimee a 1,5 mm a surveiller.",
        "extraction_json": {"ouvrage": "T6", "zone": "ame poutre P2", "largeur_declaree": "1,5 mm (déclarée, non mesurée)", "evolution": None, "missing": ["evolution"]},
        "priorite_niveau": "elevee",
        "priorite_score": 0.75,
        "statut_validation": "valide",
        "valide_par": "ingenieur.demo",
        "created_at": "2025-12-03T11:00:00Z",
        "date_proposee": "2026-01-08",
        "planning_statut": "valide",
    },
    {
        "ouvrage_id": "C3",
        "inspecteur": "inspecteur.demo",
        "note_brute": "Chaussee C3 anneau exterieur : fissure d'angle de dalle estimee a 2 mm.",
        "extraction_json": {"ouvrage": "C3", "zone": "anneau exterieur", "largeur_declaree": "2 mm (déclarée, non mesurée)", "evolution": "en progression", "missing": []},
        "priorite_niveau": "elevee",
        "priorite_score": 0.73,
        "statut_validation": "valide",
        "valide_par": "ingenieur.demo",
        "created_at": "2025-10-14T16:00:00Z",
        "date_proposee": "2026-01-20",
        "planning_statut": "propose",
    },
    {
        "ouvrage_id": "M9",
        "inspecteur": "inspecteur.demo",
        "note_brute": "Mur M9 angle rentrant : eclats superficiels et fissure 1,9 mm en aggravation.",
        "extraction_json": {"ouvrage": "M9", "zone": "angle rentrant", "largeur_declaree": "1,9 mm (déclarée, non mesurée)", "evolution": "aggravation marquée", "missing": []},
        "priorite_niveau": "critique_alerte",
        "priorite_score": 0.85,
        "statut_validation": "en_attente",
        "valide_par": None,
        "created_at": "2025-06-30T10:20:00Z",
        "date_proposee": "2026-01-05",
        "planning_statut": "propose",
    },
    {
        "ouvrage_id": "C10",
        "inspecteur": "inspecteur.demo",
        "note_brute": "Chaussee C10 rampe acces bas : fissuration ramifiee de 2,5 mm.",
        "extraction_json": {"ouvrage": "C10", "zone": "rampe acces bas", "largeur_declaree": "2,5 mm (déclarée, non mesurée)", "evolution": "s'étend", "missing": []},
        "priorite_niveau": "critique_alerte",
        "priorite_score": 0.88,
        "statut_validation": "valide",
        "valide_par": "ingenieur.demo",
        "created_at": "2025-11-22T08:45:00Z",
        "date_proposee": "2026-01-07",
        "planning_statut": "valide",
    },
]


def ensure_registre() -> list[dict[str, object]]:
    if not REGISTRE_PATH.is_file():
        print("[INFO] data/fictif/registre_ouvrages.json absent — lancement de build_fictif_data.py...")
        subprocess.check_call([sys.executable, str(FICTIF_BUILDER)])
    payload = json.loads(REGISTRE_PATH.read_text(encoding="utf-8"))
    ouvrages = payload.get("ouvrages", [])
    if len(ouvrages) != 30:
        raise RuntimeError(f"Attendu 30 ouvrages dans {REGISTRE_PATH}, trouve {len(ouvrages)}")
    return ouvrages


def ensure_outbox_event_id(conn: sqlite3.Connection) -> None:
    columns = {row[1] for row in conn.execute("PRAGMA table_info(inspections)")}
    if "outbox_event_id" not in columns:
        conn.execute("ALTER TABLE inspections ADD COLUMN outbox_event_id TEXT")
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS ux_inspections_outbox_event_id "
        "ON inspections(outbox_event_id)"
    )


def init_db(reset: bool = False) -> None:
    PLANNING_DIR.mkdir(parents=True, exist_ok=True)
    if reset and DB_PATH.exists():
        DB_PATH.unlink()

    ouvrages = ensure_registre()
    already_seeded = False
    if DB_PATH.exists() and not reset:
        with sqlite3.connect(DB_PATH) as conn:
            cur = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='ouvrages'"
            )
            if cur.fetchone() is not None:
                count = conn.execute("SELECT COUNT(*) FROM ouvrages").fetchone()[0]
                already_seeded = count == 30

    if already_seeded:
        with sqlite3.connect(DB_PATH) as conn:
            ensure_outbox_event_id(conn)
        print(f"[SKIP] Base deja initialisee avec 30 ouvrages : {DB_PATH}")
    else:
        with sqlite3.connect(DB_PATH) as conn:
            conn.executescript(SCHEMA_SQL)
            ensure_outbox_event_id(conn)
            for o in ouvrages:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO ouvrages
                    (id, type, label, zone_principale, materiau, annee_construction_fictive,
                     exposition, x_fictif, y_fictif, statut_suivi, derniere_inspection_date, notes_contexte)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        o["id"],
                        o["type"],
                        o["label"],
                        o["zone_principale"],
                        o["materiau"],
                        int(o["annee_construction_fictive"]),
                        o["exposition"],
                        float(o["x_fictif"]),
                        float(o["y_fictif"]),
                        o["statut_suivi"],
                        o["derniere_inspection_date"],
                        o["notes_contexte"],
                    ),
                )

            existing_insp = conn.execute("SELECT COUNT(*) FROM inspections").fetchone()[0]
            if existing_insp == 0:
                for item in BASELINE_INSPECTIONS:
                    cur = conn.execute(
                        """
                        INSERT INTO inspections
                        (ouvrage_id, inspecteur, photo_path, vision_json, note_brute, extraction_json,
                         priorite_niveau, priorite_score, statut_validation, valide_par, created_at)
                        VALUES (?, ?, NULL, NULL, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            item["ouvrage_id"],
                            item["inspecteur"],
                            item["note_brute"],
                            json.dumps(item["extraction_json"], ensure_ascii=False),
                            item["priorite_niveau"],
                            float(item["priorite_score"]),
                            item["statut_validation"],
                            item["valide_par"],
                            item["created_at"],
                        ),
                    )
                    insp_id = cur.lastrowid
                    conn.execute(
                        """
                        INSERT INTO planning
                        (ouvrage_id, date_proposee, statut, priorite_niveau, valide_par, inspection_id, commentaire, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            item["ouvrage_id"],
                            item["date_proposee"],
                            item["planning_statut"],
                            item["priorite_niveau"],
                            item["valide_par"],
                            insp_id,
                            "Visite initiale fictive (validation ingenieur requise)",
                            item["created_at"],
                        ),
                    )
                    conn.execute(
                        """
                        INSERT INTO historique (ouvrage_id, inspection_id, resume, created_at)
                        VALUES (?, ?, ?, ?)
                        """,
                        (
                            item["ouvrage_id"],
                            insp_id,
                            f"Inspection baseline ({item['priorite_niveau']}) : {item['note_brute']}",
                            item["created_at"],
                        ),
                    )
            conn.commit()
        print(f"[OK] Base SQLite initialisee : {DB_PATH}")

    if not OUTBOX_PATH.exists():
        OUTBOX_PATH.write_text("", encoding="utf-8")


def verify_db() -> dict[str, int]:
    if not DB_PATH.is_file():
        raise FileNotFoundError(f"Base absente : {DB_PATH}")
    expected_tables = {"ouvrages", "inspections", "planning", "historique", "journal"}
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("PRAGMA foreign_key_check")
        tables = {
            row[0]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        missing = expected_tables - tables
        if missing:
            raise AssertionError(f"Tables SQLite manquantes : {sorted(missing)}")
        counts = {t: int(conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]) for t in sorted(expected_tables)}
        if counts["ouvrages"] != 30:
            raise AssertionError(f"Attendu 30 ouvrages en DB, trouve {counts['ouvrages']}")
        if counts["inspections"] < 1 or counts["planning"] < 1:
            raise AssertionError("Inspections/planning baseline vides")
    return counts


def main() -> int:
    parser = argparse.ArgumentParser(description="Initialise et verifie data/planning/fissurscan.db (SQLite).")
    parser.add_argument("--check", action="store_true", help="Verifie la base existante sans la modifier.")
    parser.add_argument("--reset", action="store_true", help="Recree la base depuis zero.")
    args = parser.parse_args()

    try:
        if not args.check:
            init_db(reset=args.reset)
        counts = verify_db()
        print(f"[OK] Verification data/planning/fissurscan.db reussie : {counts}")
        return 0
    except (FileNotFoundError, AssertionError, RuntimeError) as exc:
        print(f"[ERREUR] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
