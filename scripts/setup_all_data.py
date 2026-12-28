"""Smart portable data setup & verification orchestrator for FissurScan (any PC, C9).

Default behavior (no flags required):
  Checks every required dataset/artifact in order; skips anything already
  present and valid on disk, and downloads/generates ONLY what is missing:
    1. Vision datasets (data/processed/ + data/manifests/ C4 disjointness)
    2. Vision checkpoints, notebooks & shared reports (models/vision/, notebooks/, shared_docs/vision/)
    3. RAG Corpus PDFs (data/corpus/pdfs/, >= 20 docs C6 + corpus_inventory.csv)
    4. Fictitious Data (data/fictif/: 30 ouvrages C12, 10 priority cases, 400 notes F5)
    5. Evaluation Datasets (data/eval/: 40/30/20/20/5/8)
    6. Planning SQLite DB (data/planning/fissurscan.db)
    7. RAG Vector Index (data/rag_index/: FAISS + multilingual-e5-small)

Optional flags:
  --check   : Verify only without downloading or generating anything.
  --force   : Force rebuild/re-download of non-Drive local datasets (or all with --include-drive).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Callable

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT_DIR = Path(__file__).resolve().parent.parent


def _run_py(script_rel: str, args: list[str] | None = None, quiet: bool = False) -> None:
    cmd = [sys.executable, str(ROOT_DIR / script_rel), *(args or [])]
    if quiet:
        proc = subprocess.run(cmd, cwd=str(ROOT_DIR), capture_output=True, text=True, encoding="utf-8", errors="replace")
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout or "").strip().splitlines()[-1:] or ["echec"]
            raise RuntimeError(detail[0])
        return
    print(f"      >>> {' '.join(cmd)}")
    subprocess.check_call(cmd, cwd=str(ROOT_DIR))


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def check_vision_data() -> str:
    splits_csv = ROOT_DIR / "data" / "manifests" / "sdnet2018_splits.csv"
    sdnet_dir = ROOT_DIR / "data" / "processed" / "sdnet2018_balanced"
    ext_dir = ROOT_DIR / "data" / "processed" / "external_50"
    dbt_dir = ROOT_DIR / "data" / "processed" / "doubt_20"
    for p in (splits_csv, sdnet_dir, ext_dir, dbt_dir):
        if not p.exists():
            raise FileNotFoundError(f"Element Vision manquant : {p.relative_to(ROOT_DIR)}")

    sys.path.insert(0, str(ROOT_DIR))
    from backend.vision.data import verify_c4_split_disjointness

    res = verify_c4_split_disjointness(splits_csv)
    _run_py("scripts/verify_datasets.py", quiet=True)
    total = sum(res["counts"].values())
    return f"{total} tuiles SDNET C4 disjoint=True + external_50 + doubt_20"


def check_vision_artifacts() -> str:
    cfg_path = ROOT_DIR / "configs" / "drive_links.json"
    if cfg_path.is_file():
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        ck_entry = cfg.get("vision_checkpoints", {})
        for fname, expected_hash in ck_entry.get("sha256", {}).items():
            fpath = ROOT_DIR / "models" / "vision" / fname
            if not fpath.is_file():
                raise FileNotFoundError(f"Checkpoint Vision manquant : models/vision/{fname}")
            if _sha256_file(fpath) != expected_hash:
                raise AssertionError(f"SHA256 invalide pour models/vision/{fname}")
    else:
        for fname in ("cnn_scratch_best.pt", "pretrained_best.pt", "vision_config.json"):
            if not (ROOT_DIR / "models" / "vision" / fname).is_file():
                raise FileNotFoundError(f"Checkpoint Vision manquant : models/vision/{fname}")

    for nb in ("01_train_vision_models.ipynb", "02_eval_tiling_gradcam_errors.ipynb"):
        if not (ROOT_DIR / "notebooks" / nb).is_file():
            raise FileNotFoundError(f"Notebook manquant : notebooks/{nb}")
    if not (ROOT_DIR / "shared_docs" / "vision" / "comparison_table.csv").is_file():
        raise FileNotFoundError("Rapports Vision manquants : shared_docs/vision/comparison_table.csv")
    return "Checkpoints SHA256 + 2 notebooks + rapports shared_docs/vision/"


def _models_valid() -> bool:
    cfg_path = ROOT_DIR / "configs" / "drive_links.json"
    if cfg_path.is_file():
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        hashes = cfg.get("vision_checkpoints", {}).get("sha256", {})
        if hashes:
            return all(
                (ROOT_DIR / "models" / "vision" / fn).is_file()
                and _sha256_file(ROOT_DIR / "models" / "vision" / fn) == expected
                for fn, expected in hashes.items()
            )
    return all(
        (ROOT_DIR / "models" / "vision" / fn).is_file()
        for fn in ("cnn_scratch_best.pt", "pretrained_best.pt", "vision_config.json")
    )


def fetch_vision_artifacts(force: bool = False) -> None:
    targets: list[tuple[str, Callable[[], bool]]] = [
        ("models", _models_valid),
        (
            "notebooks",
            lambda: (ROOT_DIR / "notebooks" / "01_train_vision_models.ipynb").is_file()
            and (ROOT_DIR / "notebooks" / "02_eval_tiling_gradcam_errors.ipynb").is_file(),
        ),
        (
            "shared_docs",
            lambda: (ROOT_DIR / "shared_docs" / "vision" / "comparison_table.csv").is_file(),
        ),
    ]
    for only_name, ok_fn in targets:
        if force or not ok_fn():
            _run_py("scripts/download_from_drive.py", ["--only", only_name])


def check_corpus_local() -> str:
    pdfs_dir = ROOT_DIR / "data" / "corpus" / "pdfs"
    inv_csv = ROOT_DIR / "data" / "corpus" / "corpus_inventory.csv"
    pdfs = []
    if pdfs_dir.is_dir():
        for p in pdfs_dir.glob("*.pdf"):
            if p.stat().st_size >= 10_000:
                with p.open("rb") as f:
                    if f.read(5) == b"%PDF-":
                        pdfs.append(p)
    if len(pdfs) < 20:
        raise AssertionError(f"Corpus local insuffisant: {len(pdfs)} PDFs valides (< 20 C6).")
    if not inv_csv.is_file():
        raise FileNotFoundError(f"Inventaire absent: {inv_csv}")
    with inv_csv.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if len(rows) < 20:
        raise AssertionError(f"corpus_inventory.csv contient {len(rows)} lignes (< 20 C6).")
    return f"{len(pdfs)} PDFs valides + {len(rows)} entrees C6"


def build_pipeline_steps(args: argparse.Namespace) -> list[tuple[str, Callable[[], str], Callable[[], None]]]:
    steps: list[tuple[str, Callable[[], str], Callable[[], None]]] = []

    if not args.skip_drive:
        steps.append(
            (
                "Donnees Vision (SDNET2018 C4 + external_50 + doubt_20)",
                check_vision_data,
                lambda: _run_py("scripts/download_from_drive.py", ["--only", "data"]),
            )
        )
        steps.append(
            (
                "Modeles Vision, Notebooks & Shared Docs (Drive)",
                check_vision_artifacts,
                lambda: fetch_vision_artifacts(force=args.force),
            )
        )

    steps.extend(
        [
            (
                "Corpus PDF RAG (>= 20 docs C6)",
                check_corpus_local,
                lambda: _run_py("data/corpus/download_corpus.py", ["--force"] if args.force else []),
            ),
            (
                "Donnees fictives (30 ouvrages C12, 10 cas priorite, 400 notes F5)",
                lambda: (_run_py("data/fictif/build_fictif_data.py", ["--check"], quiet=True), "30 ouvrages + 10 cas + 400 notes")[1],
                lambda: _run_py("data/fictif/build_fictif_data.py"),
            ),
            (
                "Jeux d'evaluation (40/30/20/20/5/8)",
                lambda: (_run_py("data/eval/build_eval_data.py", ["--check"], quiet=True), "6 jeux d'eval verifies")[1],
                lambda: _run_py("data/eval/build_eval_data.py"),
            ),
            (
                "Base SQLite planning (fissurscan.db)",
                lambda: (_run_py("data/planning/init_planning_db.py", ["--check"], quiet=True), "SQLite pret (30 ouvrages + historique)")[1],
                lambda: _run_py("data/planning/init_planning_db.py", ["--reset"] if args.force else []),
            ),
        ]
    )

    if not args.skip_rag_index:
        steps.append(
            (
                "Index vectoriel FAISS RAG (data/rag_index/)",
                lambda: (_run_py("data/rag_index/build_rag_index.py", ["--check"], quiet=True), "Index FAISS pret")[1],
                lambda: _run_py("data/rag_index/build_rag_index.py", ["--skip-download"]),
            )
        )
    return steps


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verifie ce qui existe deja et telecharge/genere uniquement ce qui manque (tout PC)."
    )
    parser.add_argument("--check", action="store_true", help="Verifie uniquement sans telecharger ni generer.")
    parser.add_argument("--force", action="store_true", help="Force le re-telechargement / regeneration meme si deja present.")
    parser.add_argument("--skip-drive", action="store_true", help="Optionnel : ignore les verifications/telechargements Drive.")
    parser.add_argument("--skip-rag-index", action="store_true", help="Optionnel : ignore l'index FAISS.")
    args = parser.parse_args()

    steps = build_pipeline_steps(args)
    n_steps = len(steps)
    mode_label = "Verification seule" if args.check else ("Reinstallation forcee" if args.force else "Verification + installation du manquant")
    print(f"=== FissurScan : Orchestrateur portable ({mode_label}) ===")

    missing_or_failed: list[str] = []
    skipped_count = 0
    built_count = 0

    for idx, (label, check_fn, fetch_fn) in enumerate(steps, 1):
        print(f"[{idx}/{n_steps}] {label} ...")
        already_ok = False
        if not args.force or args.check:
            try:
                detail = check_fn()
                print(f"      [OK / DEJA PRESENT] {detail}")
                already_ok = True
                skipped_count += 1
            except Exception as exc:
                if args.check:
                    print(f"      [MANQUANT] {exc}")
                    missing_or_failed.append(f"{label}: {exc}")
                    continue
                print(f"      [MANQUANT] {exc} -> Telechargement / generation...")
        else:
            print("      [FORCE] Regeneration / re-telechargement...")

        if not already_ok and not args.check:
            try:
                fetch_fn()
                detail = check_fn()
                print(f"      [OK / INSTALLE] {detail}")
                built_count += 1
            except Exception as exc:
                print(f"      [ERREUR] {exc}", file=sys.stderr)
                missing_or_failed.append(f"{label}: {exc}")

    if missing_or_failed:
        print(f"\n[ECHEC] {len(missing_or_failed)} etape(s) manquante(s)/en erreur sur {n_steps}.", file=sys.stderr)
        return 1

    if args.check:
        print(f"\n=== [SUCCES] Toutes les {n_steps} etapes sont presentes et verifiees ! ===")
    else:
        print(f"\n=== [SUCCES] Termine : {skipped_count} deja presentes (ignorees), {built_count} installees/generees ! ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
