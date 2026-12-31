"""Automated tests for FissurScan data generators, schemas, C4/C6/C12 constraints, and script portability."""

from __future__ import annotations

import csv
import json
import sqlite3
import sys
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent


def test_no_hardcoded_machine_paths_in_scripts() -> None:
    """Golden rule: all .py/.bat/.sh scripts must be 100% portable (zero hardcoded local paths)."""
    script_files = [
        *ROOT_DIR.glob("scripts/*.py"),
        *ROOT_DIR.glob("scripts/*.bat"),
        *ROOT_DIR.glob("scripts/*.sh"),
        *ROOT_DIR.glob("data/**/*.py"),
        *ROOT_DIR.glob("data/**/*.bat"),
        *ROOT_DIR.glob("data/**/*.sh"),
    ]
    assert len(script_files) >= 15
    forbidden = ("d:\\fissurscan", "d:/fissurscan", "c:\\users\\", "c:/users/", "/home/")
    for path in script_files:
        text = path.read_text(encoding="utf-8", errors="ignore").lower()
        for pat in forbidden:
            assert pat not in text, f"Hardcoded path '{pat}' found in {path}"


def test_c4_split_disjointness_and_vision_manifests() -> None:
    """TEST-15: C4 parent_photo_id and MD5 disjointness across train/val/test."""
    splits_csv = ROOT_DIR / "data" / "manifests" / "sdnet2018_splits.csv"
    if not splits_csv.is_file():
        pytest.skip("Vision manifests not downloaded in this environment")
    sys.path.insert(0, str(ROOT_DIR))
    from backend.vision.data import verify_c4_split_disjointness

    res = verify_c4_split_disjointness(splits_csv)
    assert res["disjoint"] is True
    assert sum(res["counts"].values()) == 12132


def test_corpus_sources_c6_and_inventory_when_populated() -> None:
    """Constraint C6: >= 20 valid public sources defined, and inventory CSV valid if populated."""
    sys.path.insert(0, str(ROOT_DIR / "data" / "corpus"))
    import download_corpus

    assert len(download_corpus.CORPUS_SOURCES) >= 20
    for src in download_corpus.CORPUS_SOURCES:
        assert src["titre"].strip()
        assert src["organisme"].strip()
        assert src["date"].strip()
        assert src["url"].startswith(("http://", "https://"))
        assert src["licence"].strip()

    pdfs = [
        p for p in (ROOT_DIR / "data" / "corpus" / "pdfs").glob("*.pdf")
        if download_corpus._is_valid_pdf(p)
    ]
    if len(pdfs) < 20:
        pytest.skip("Corpus RAG non téléchargé dans cet environnement")

    inv = ROOT_DIR / "data" / "corpus" / "corpus_inventory.csv"
    assert inv.is_file()
    with inv.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) >= 20


def test_fictif_definitions_30_ouvrages_10_priority_400_notes() -> None:
    """Verify 30 fictitious structures (C12), 10 priority cases, and 400 disjoint notes (F5)."""
    sys.path.insert(0, str(ROOT_DIR / "data" / "fictif"))
    import build_fictif_data

    ouvrages = build_fictif_data.OUVRAGES_30
    assert len(ouvrages) == 30
    ids = {o["id"] for o in ouvrages}
    assert len(ids) == 30
    assert "M3" in ids
    assert {o["type"] for o in ouvrages} == {"mur", "tablier", "chaussee"}
    for o in ouvrages:
        assert 0 <= float(o["x_fictif"]) <= 1000
        assert 0 <= float(o["y_fictif"]) <= 1000
        assert "lat" not in o and "lon" not in o and "gps" not in o

    prio = build_fictif_data.PRIORITY_RULES_AND_CASES
    assert "jamais un ouvrage sur" in str(prio["avertissement"]).lower() or "ne declare jamais" in str(prio["avertissement"]).lower()
    cases = prio["cas_test_10"]
    assert len(cases) == 10
    for c in cases:
        score, niveau, delai = build_fictif_data.compute_priority_from_rules(c["inputs"])
        assert niveau == c["expected"]["niveau"]
        assert delai == c["expected"]["delai_recommande_jours"]
        assert c["expected"]["validation_ingenieur"] is True
        assert 0.0 <= score <= 1.0

    test_rows = build_fictif_data.HAND_CRAFTED_TEST_50
    train_rows, val_rows = build_fictif_data.generate_train_val_notes(test_rows, seed=42)
    assert (len(train_rows), len(val_rows), len(test_rows)) == (300, 50, 50)
    for r in train_rows + val_rows + test_rows:
        ej = r["expected_json"]
        assert set(ej.keys()) == {"ouvrage", "zone", "largeur_declaree", "evolution", "missing"}
        if ej["largeur_declaree"] is not None:
            assert "déclarée, non mesurée" in ej["largeur_declaree"]
        else:
            assert "largeur_declaree" in ej["missing"]

    norm = build_fictif_data._normalize
    tr = {norm(str(r["note"])) for r in train_rows}
    va = {norm(str(r["note"])) for r in val_rows}
    te = {norm(str(r["note"])) for r in test_rows}
    assert not (tr & va)
    assert not (tr & te)
    assert not (va & te)


def test_eval_definitions_counts_and_corpus_grounding() -> None:
    """Verify all 6 evaluation datasets in build_eval_data.py match counts and corpus filenames."""
    sys.path.insert(0, str(ROOT_DIR / "data" / "eval"))
    import build_eval_data

    corpus_files = build_eval_data._load_corpus_filenames()
    assert len(build_eval_data.RAG_RECALL_40) == 40
    assert len(build_eval_data.RAG_PROMPTS_30["questions"]) == 30
    assert len(build_eval_data.RAG_FAITHFULNESS_20["questions"]) == 20
    assert len(build_eval_data.AGENT_SCENARIOS_20) == 20
    assert len(build_eval_data.PRUDENCE_TESTS_5) == 5
    assert len(build_eval_data.PROMPT_INJECTION_TESTS) == 8

    for q in build_eval_data.RAG_RECALL_40:
        for doc_fn in q["expected_doc_filenames"]:
            assert doc_fn in corpus_files

    sys.path.insert(0, str(ROOT_DIR / "data" / "fictif"))
    import build_fictif_data

    reg_ids = {o["id"] for o in build_fictif_data.OUVRAGES_30}
    for sc in build_eval_data.AGENT_SCENARIOS_20:
        assert sc["ouvrage_id"] in reg_ids


def test_planning_sqlite_schema_and_fk_enforcement_in_tmp(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify init_planning_db creates valid schema, 30 structures, and enforces FKs."""
    sys.path.insert(0, str(ROOT_DIR / "data" / "planning"))
    import init_planning_db

    tmp_db = tmp_path / "fissurscan.db"
    tmp_outbox = tmp_path / "outbox_pending.jsonl"
    monkeypatch.setattr(init_planning_db, "DB_PATH", tmp_db)
    monkeypatch.setattr(init_planning_db, "OUTBOX_PATH", tmp_outbox)
    sys.path.insert(0, str(ROOT_DIR / "data" / "fictif"))
    import build_fictif_data

    monkeypatch.setattr(init_planning_db, "ensure_registre", lambda: build_fictif_data.OUVRAGES_30)

    init_planning_db.init_db(reset=True)
    counts = init_planning_db.verify_db()
    assert counts["ouvrages"] == 30
    assert counts["inspections"] >= 6
    assert counts["planning"] >= 6
    assert tmp_outbox.is_file()

    with sqlite3.connect(tmp_db) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO planning (ouvrage_id, date_proposee, statut, priorite_niveau, updated_at) "
                "VALUES ('INEXISTANT_99', '2026-02-01', 'propose', 'faible', '2026-01-01')"
            )


def test_priority_edge_cases_and_safety_override() -> None:
    """Boundary values for priority scoring: missing width, unknown evolution, safety override."""
    sys.path.insert(0, str(ROOT_DIR / "data" / "fictif"))
    import build_fictif_data

    score, level, days = build_fictif_data.compute_priority_from_rules(
        {
            "type_ouvrage": "chaussee",
            "fissure_vue": False,
            "largeur_declaree_mm": 0.0,
            "evolution": "stable",
            "doute_vision": False,
            "alerte_securite": True,
        }
    )
    assert (score, level, days) == (1.0, "critique_alerte", 1)

    score2, level2, days2 = build_fictif_data.compute_priority_from_rules(
        {
            "type_ouvrage": "mur",
            "fissure_vue": True,
            "largeur_declaree_mm": None,
            "evolution": "inconnue",
            "doute_vision": True,
            "alerte_securite": False,
        }
    )
    assert 0.0 <= score2 <= 1.0
    assert level2 in {"faible", "moderee", "elevee", "critique_alerte"}
    assert days2 >= 1


def test_corpus_pdf_validation_rejects_corrupt_or_tiny_files(tmp_path: Path) -> None:
    """Edge case: _is_valid_pdf must reject HTML error pages and tiny truncated PDFs."""
    sys.path.insert(0, str(ROOT_DIR / "data" / "corpus"))
    import download_corpus

    html_fake = tmp_path / "error.pdf"
    html_fake.write_bytes(b"<html>404 Not Found</html>" * 1000)
    assert download_corpus._is_valid_pdf(html_fake) is False

    tiny_pdf = tmp_path / "tiny.pdf"
    tiny_pdf.write_bytes(b"%PDF-1.7\n%%EOF")
    assert download_corpus._is_valid_pdf(tiny_pdf) is False

    valid_pdf = tmp_path / "valid.pdf"
    valid_pdf.write_bytes(b"%PDF-1.7\n" + b"0" * 12_000)
    assert download_corpus._is_valid_pdf(valid_pdf) is True


def test_rag_index_metadata_when_built() -> None:
    """If FAISS RAG index has been built on disk, verify its consistency."""
    sys.path.insert(0, str(ROOT_DIR / "data" / "rag_index"))
    import build_rag_index

    if not build_rag_index.FAISS_PATH.is_file():
        pytest.skip("RAG index not built on disk yet (user will run build_rag_index.bat)")
    meta = build_rag_index.verify_index()
    assert int(meta["num_docs"]) >= 20
    assert int(meta["num_chunks"]) > 500
    assert int(meta["dimension"]) == 384


def test_shell_scripts_have_lf_line_endings() -> None:
    """All .sh wrappers must use LF (not CRLF) so Linux/macOS bash executes them cleanly."""
    sh_files = [*ROOT_DIR.glob("scripts/*.sh"), *ROOT_DIR.glob("data/**/*.sh")]
    assert len(sh_files) >= 6
    for path in sh_files:
        raw = path.read_bytes()
        assert b"\r\n" not in raw, f"CRLF detected in {path}"
        assert raw.startswith(b"#!/usr/bin/env bash\n")


def test_bat_scripts_work_with_spaces_in_path_and_local_venv(tmp_path: Path) -> None:
    """Regression: .bat scripts must detect .venv even when project path contains spaces."""
    import shutil
    import subprocess

    spaced_root = tmp_path / "fissur scan spaced"
    (spaced_root / "data" / "fictif").mkdir(parents=True)
    for fname in ("build_fictif_data.bat", "build_fictif_data.py"):
        shutil.copy2(ROOT_DIR / "data" / "fictif" / fname, spaced_root / "data" / "fictif" / fname)

    # Create lightweight .venv pointing to current python without copying packages
    venv_scripts = spaced_root / ".venv" / "Scripts"
    venv_scripts.mkdir(parents=True)
    shutil.copy2(sys.executable, venv_scripts / "python.exe")
    # Also copy python*.dll if needed on Windows embedded/standard installs
    py_dir = Path(sys.executable).parent
    for dll in py_dir.glob("python3*.dll"):
        shutil.copy2(dll, venv_scripts / dll.name)

    env = {"SystemRoot": r"C:\Windows", "COMSPEC": r"C:\Windows\System32\cmd.exe", "PATH": r"C:\Windows\System32;C:\Windows"}
    proc = subprocess.run(
        ["cmd.exe", "/c", str(spaced_root / "data" / "fictif" / "build_fictif_data.bat"), "--help"],
        env=env,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, f"stderr={proc.stderr}\nstdout={proc.stdout}"
    assert "usage: build_fictif_data.py" in proc.stdout


def test_hybrid_rank_does_not_inflate_weak_out_of_corpus_lexical_match() -> None:
    """Out-of-corpus query with 1 weak keyword match should not get inflated above ~0.75."""
    sys.path.insert(0, str(ROOT_DIR / "data" / "rag_index"))
    import build_rag_index

    chunks = [
        {"filename": "doc1.pdf", "titre": "Guide beton", "text": "Inspection des fissures et corrosion des armatures."},
        {"filename": "doc2.pdf", "titre": "Tarifs divers", "text": "Un exemple contient le mot tarif uniquement."},
    ]
    chunk_toks, idf_map = build_rag_index._build_idf(chunks)
    # Simulate dense search returning only doc1 with low similarity 0.55
    picked = build_rag_index._hybrid_rank_candidates(
        "quel est le tarif horaire nacelle casablanca maroc",
        chunks,
        [0.55],
        [0],
        chunk_toks,
        idf_map,
        k=2,
        max_per_doc=1,
    )
    # doc2 only matched 1 out of 6 query terms -> should not dominate or exceed 0.70
    for _, sc in picked:
        assert sc < 0.70


def test_check_flags_return_clean_nonzero_when_missing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """--check on unpopulated dirs must return 1 cleanly (no crash)."""
    sys.path.insert(0, str(ROOT_DIR / "data" / "fictif"))
    import build_fictif_data

    monkeypatch.setattr(build_fictif_data, "REGISTRE_PATH", tmp_path / "missing_reg.json")
    monkeypatch.setattr(sys, "argv", ["build_fictif_data.py", "--check"])
    assert build_fictif_data.main() == 1


def test_setup_all_data_skips_present_and_fetches_only_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    """setup_all_data.main() must skip valid steps and run fetch only for missing steps."""
    sys.path.insert(0, str(ROOT_DIR / "scripts"))
    import setup_all_data

    fetched: list[str] = []
    state = {"corpus_built": False}

    def ok_vision() -> str:
        return "present"

    def fail_if_called() -> None:
        raise AssertionError("fetch_fn should not be called when already present")

    def check_corpus() -> str:
        if not state["corpus_built"]:
            raise AssertionError("missing corpus")
        return "built"

    def fetch_corpus() -> None:
        fetched.append("corpus")
        state["corpus_built"] = True

    monkeypatch.setattr(
        setup_all_data,
        "build_pipeline_steps",
        lambda _args: [
            ("Vision", ok_vision, fail_if_called),
            ("Corpus", check_corpus, fetch_corpus),
        ],
    )
    monkeypatch.setattr(sys, "argv", ["setup_all_data.py"])
    rc = setup_all_data.main()
    assert rc == 0
    assert fetched == ["corpus"]
