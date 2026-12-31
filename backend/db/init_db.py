"""Initialize the Neon schema and seed the 30 fictitious ouvrages.

Run with ``python -m backend.db.init_db`` after setting DATABASE_URL in .env.
Existing rows are preserved.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[2]
SCHEMA_PATH = Path(__file__).with_name("schema.sql")
REGISTRE_PATH = ROOT_DIR / "data" / "fictif" / "registre_ouvrages.json"


def init_db() -> int:
    load_dotenv(ROOT_DIR / ".env")
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL absent de .env")

    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    ouvrages = json.loads(REGISTRE_PATH.read_text(encoding="utf-8"))["ouvrages"]
    if len(ouvrages) != 30:
        raise RuntimeError("Le registre doit contenir exactement 30 ouvrages fictifs.")

    with psycopg.connect(database_url, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            for statement in schema.split(";"):
                if statement.strip():
                    cur.execute(statement)
            cur.executemany(
                """
                INSERT INTO ouvrages
                (id, type, label, zone_principale, materiau,
                 annee_construction_fictive, exposition, x_fictif, y_fictif,
                 statut_suivi, derniere_inspection_date, notes_contexte)
                VALUES (%(id)s, %(type)s, %(label)s, %(zone_principale)s, %(materiau)s,
                        %(annee_construction_fictive)s, %(exposition)s,
                        %(x_fictif)s, %(y_fictif)s, %(statut_suivi)s,
                        %(derniere_inspection_date)s, %(notes_contexte)s)
                ON CONFLICT (id) DO NOTHING
                """,
                ouvrages,
            )
            cur.execute("SELECT count(*) FROM ouvrages")
            total = int(cur.fetchone()[0])
    return total


if __name__ == "__main__":
    print(f"Neon prêt : {init_db()} ouvrages fictifs.")
