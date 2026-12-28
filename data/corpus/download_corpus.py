"""Download and verify >= 20 public civil-engineering PDFs for FissurScan RAG (C6, F6-F8).

All sources are public / open-access guides, technical reports, or academic works on
concrete crack inspection, bridge decks, walls, pavements, corrosion, and repair.
Populates:
  - data/corpus/pdfs/<doc_id>.pdf
  - data/corpus/corpus_inventory.csv
"""

from __future__ import annotations

import argparse
import csv
import shutil
import ssl
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

CORPUS_DIR = Path(__file__).resolve().parent
PDFS_DIR = CORPUS_DIR / "pdfs"
INVENTORY_CSV = CORPUS_DIR / "corpus_inventory.csv"
USER_AGENT = "FissurScanCorpusDownloader/1.0 (Academic Civil Engineering RAG Project)"
MIN_PDF_BYTES = 10_000


def _build_ssl_context() -> ssl.SSLContext:
    """Use system CAs, or certifi bundle when installed on restricted/older systems."""
    try:
        import certifi  # type: ignore

        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


SSL_CONTEXT = _build_ssl_context()

CORPUS_SOURCES: list[dict[str, str]] = [
    # --- Documents en français : Pathologies, Réparation, Auscultation, Ponts & Chaussées ---
    {
        "filename": "01_orbi_reparation_beton_arme_pathologies_2016.pdf",
        "titre": "Réparation des ouvrages en béton armé - Partie 1 : pathologies et diagnostic",
        "organisme": "Université de Liège (ORBi)",
        "date": "2016",
        "url": "https://orbi.uliege.be/bitstream/2268/199434/1/Reparations_TechIng_160301_partie%201.pdf",
        "licence": "Open Access (ORBi)",
        "usage": "RAG F6-F7 : typologie des pathologies, fissuration et diagnostic béton armé",
    },
    {
        "filename": "02_orbi_reparation_beton_arme_compatibilite_2016.pdf",
        "titre": "Réparation des ouvrages en béton armé - Partie 2 : compatibilité des matériaux",
        "organisme": "Université de Liège (ORBi)",
        "date": "2016",
        "url": "https://orbi.uliege.be/bitstream/2268/199435/1/Reparations_TechIng_160301_partie_2.pdf",
        "licence": "Open Access (ORBi)",
        "usage": "RAG F6-F7 : méthodes de réparation et produits de traitement des fissures",
    },
    {
        "filename": "03_edp_guide_diagnostic_corrosion_beton_2026.pdf",
        "titre": "Guide méthodologique – Diagnostic de corrosion des structures en béton",
        "organisme": "EDP Sciences Open Access",
        "date": "2026",
        "url": "https://www.edp-open.org/images/stories/books/fulldl/9782759839636-Guide-Diagnostic-Corrosion-Beton_ebook.pdf",
        "licence": "CC BY-NC-ND 4.0",
        "usage": "RAG F6-F7 : guide complet du diagnostic de corrosion et fissures associées",
    },
    {
        "filename": "04_edp_deroulement_diagnostic_corrosion_2026.pdf",
        "titre": "Le déroulement d'un diagnostic de corrosion des armatures du béton",
        "organisme": "EDP Sciences Open Access",
        "date": "2026",
        "url": "https://www.edp-open.org/images/stories/books/fulldl/CorrosionBeton/10.1051_978-2-7598-3963-6.c003.pdf",
        "licence": "CC BY-NC-ND 4.0",
        "usage": "RAG F6-F7 : procédure terrain d'auscultation et relevé de fissuration",
    },
    {
        "filename": "05_arxiv_bridge_deck_inspection_robotics_2017.pdf",
        "titre": "Development of an Autonomous Bridge Deck Inspection System",
        "organisme": "arXiv Open Access",
        "date": "2017",
        "url": "https://arxiv.org/pdf/1704.07400",
        "licence": "arXiv Open Access",
        "usage": "RAG F6-F7 : inspection automatisée de tabliers de ponts et détection fissures",
    },
    {
        "filename": "06_vtech_corrosion_time_to_cracking_1993.pdf",
        "titre": "Corrosion Rates and the Time to Cracking of Chloride Contaminated Concrete",
        "organisme": "Virginia Tech (VTechWorks)",
        "date": "1993",
        "url": "https://vtechworks.lib.vt.edu/bitstreams/b996808b-486e-405f-9f42-d19460020cb9/download",
        "licence": "Open Access (Virginia Tech)",
        "usage": "RAG F6-F7 : corrosion des armatures par chlorures et délai de fissuration",
    },
    {
        "filename": "07_mdpi_concrete_crack_detection_review_2023.pdf",
        "titre": "Image Processing Techniques for Concrete Crack Detection: A Review",
        "organisme": "MDPI Remote Sensing",
        "date": "2023",
        "url": "https://www.mdpi.com/2072-4292/15/9/2400/pdf?version=1683188671",
        "licence": "CC BY 4.0",
        "usage": "RAG F6-F7 : méthodes d'inspection visuelle et mesure des fissures béton",
    },
    {
        "filename": "08_vtech_subsidence_cracking_bridge_decks_2001.pdf",
        "titre": "Subsidence Cracking of Concrete Over Steel Reinforcement Bar in Bridge Decks",
        "organisme": "Virginia Tech (VTechWorks)",
        "date": "2001",
        "url": "https://vtechworks.lib.vt.edu/bitstreams/5114e574-2559-4b1a-9184-cca991de3ced/download",
        "licence": "Open Access (Virginia Tech)",
        "usage": "RAG F6-F7 : fissuration par tassement plastique au droit des armatures",
    },
    {
        "filename": "09_utoulouse_fiabilite_ouvrages_beton_rsi_2018.pdf",
        "titre": "Fiabilité résiduelle des ouvrages en béton dégradés par réaction sulfatique interne",
        "organisme": "Université de Toulouse",
        "date": "2018",
        "url": "https://utheme.utoulouse.fr/files/original/602d70ec1a1a275d493bb282b06ac07efa1299c5.pdf",
        "licence": "Open Access Universitaire",
        "usage": "RAG F6-F7 : pathologies internes (RSI / AAR) et réseaux de fissures",
    },
    {
        "filename": "10_udes_performance_reparations_surface_beton.pdf",
        "titre": "Analyse de la performance des réparations de surface en béton",
        "organisme": "Université de Sherbrooke",
        "date": "2024",
        "url": "https://usherbrooke.scholaris.ca/bitstreams/32c41c34-0c87-4426-b05d-527645920b5a/download",
        "licence": "Open Access Universitaire",
        "usage": "RAG F6-F7 : évaluation et tenue des réparations de parements et tabliers",
    },
    {
        "filename": "11_jngcgc_gestion_patrimoine_maintenance_2012.pdf",
        "titre": "Gestion du patrimoine et maintenance des ouvrages en béton",
        "organisme": "Journées Nationales Génie Côtier (Paralia)",
        "date": "2012",
        "url": "https://doi.org/10.5150/jngcgc.2012.070-b",
        "licence": "Open Access (Paralia)",
        "usage": "RAG F6-F7 : stratégie de maintenance préventive des ouvrages exposés",
    },
    {
        "filename": "12_jngcgc_strategie_instrumentation_ouvrages_2004.pdf",
        "titre": "Stratégie d'instrumentation pour la gestion optimisée des ouvrages",
        "organisme": "Journées Nationales Génie Côtier (Paralia)",
        "date": "2004",
        "url": "https://doi.org/10.5150/jngcgc.2004.057-s",
        "licence": "Open Access (Paralia)",
        "usage": "RAG F6-F7 : suivi instrumenté et planification des inspections",
    },
    {
        "filename": "13_abes_cnd_ultrasons_fissures_beton_2019.pdf",
        "titre": "Apport aux contrôles non destructifs ultrasonores pour la détection de fissures",
        "organisme": "ABES / theses.fr",
        "date": "2019",
        "url": "http://www.theses.fr/2019AIXM0657/document",
        "licence": "Open Access (ABES)",
        "usage": "RAG F6-F7 : auscultation non destructive par ultrasons de fissures béton",
    },
    {
        "filename": "14_biskra_maintenance_reparation_ponts_2012.pdf",
        "titre": "Maintenance, entretien et réparation des ponts",
        "organisme": "Université de Biskra",
        "date": "2012",
        "url": "http://thesis.univ-biskra.dz/424/1/maintenances_entretien_et_reparation_des_sols.pdf",
        "licence": "Open Access Universitaire",
        "usage": "RAG F6-F7 : pathologies des ponts en béton, inspection et réparation",
    },
    {
        "filename": "15_biskra_corrosion_armatures_durabilite_2012.pdf",
        "titre": "Étude de l'effet de la corrosion des armatures sur la durabilité du béton",
        "organisme": "Université de Biskra",
        "date": "2012",
        "url": "http://thesis.univ-biskra.dz/2054/1/M%C3%A9moire.pdf",
        "licence": "Open Access Universitaire",
        "usage": "RAG F6-F7 : éclatement du béton d'enrobage et fissures longitudinales",
    },
    {
        "filename": "16_biskra_degradations_constructions_beton_2004.pdf",
        "titre": "Types, causes et remèdes des dégradations des constructions en béton",
        "organisme": "Université de Biskra",
        "date": "2004",
        "url": "http://thesis.univ-biskra.dz/373/1/Geni_civil_m1_2004.pdf",
        "licence": "Open Access Universitaire",
        "usage": "RAG F6-F7 : classification des causes de fissures (retrait, surcharge, gel)",
    },
    # --- Guides & rapports techniques anglais : Ponts (tabliers), Murs & Chaussées ---
    {
        "filename": "17_vdot_linear_cracking_bridge_decks_2018.pdf",
        "titre": "Linear Cracking in Bridge Decks (Report VTRC 18-R13)",
        "organisme": "Virginia DOT / VTechWorks",
        "date": "2018",
        "url": "https://www.virginiadot.org/vtrc/main/online_reports/pdf/18-r13.pdf",
        "licence": "Public Domain (US DOT)",
        "usage": "RAG F6-F7 : fissuration linéaire des tabliers de ponts et seuils d'inspection",
    },
    {
        "filename": "18_idot_concrete_bridge_deck_crack_sealing_2024.pdf",
        "titre": "Concrete Bridge Deck Crack Sealing (ICT-24-007)",
        "organisme": "Illinois Center for Transportation / IDOT",
        "date": "2024",
        "url": "https://doi.org/10.36501/0197-9191/24-007",
        "licence": "Open Access (IDOT)",
        "usage": "RAG F6-F7 : classification des largeurs de fissures et colmatage de tabliers",
    },
    {
        "filename": "19_uw_rapid_bridge_deck_repair_2024.pdf",
        "titre": "High-Early Strength Concrete for Rapid Bridge Deck Repair and Rehabilitation",
        "organisme": "University of Washington (ResearchWorks)",
        "date": "2024",
        "url": "https://digital.lib.washington.edu/bitstreams/aa16b80f-7dd3-4a68-bfc6-37042063d767/download",
        "licence": "CC BY 4.0",
        "usage": "RAG F6-F7 : réparation rapide des tabliers de ponts et réhabilitation",
    },
    {
        "filename": "20_ku_low_cracking_bridge_decks_evaluation_2020.pdf",
        "titre": "Durability, Construction, and Early Evaluation of Low-Cracking Bridge Decks",
        "organisme": "University of Kansas (KU ScholarWorks)",
        "date": "2020",
        "url": "https://kuscholarworks.ku.edu/server/api/core/bitstreams/4c15df54-fd9e-4d6f-8344-5307f9268955/content",
        "licence": "Open Access Universitaire",
        "usage": "RAG F6-F7 : suivi de densités et ouvertures de fissures sur tabliers",
    },
    {
        "filename": "21_uwisc_evaluation_concrete_deck_crack_sealers_2005.pdf",
        "titre": "Evaluation of Concrete Deck and Crack Sealers",
        "organisme": "University of Wisconsin / WisDOT",
        "date": "2005",
        "url": "https://minds.wisc.edu/bitstreams/e89ce7c4-8840-4526-a9ab-abfe8b906414/download",
        "licence": "Open Access (WisDOT)",
        "usage": "RAG F6-F7 : produits d'étanchéité et traitement préventif des fissures",
    },
    {
        "filename": "22_csu_uncertainty_inspection_planning_concrete_2015.pdf",
        "titre": "Methodology for Uncertainty-Based Inspection Planning of Concrete Structures",
        "organisme": "Colorado State University",
        "date": "2015",
        "url": "https://mountainscholar.org/bitstreams/d63336d7-ab71-431a-864b-5d801e732fc3/download",
        "licence": "Open Access Universitaire",
        "usage": "RAG F6-F7 : méthodologie de planification et fréquence d'inspection béton",
    },
    {
        "filename": "23_mdpi_structural_cracks_exterior_concrete_walls_2023.pdf",
        "titre": "Defining Structural Cracks in Exterior Walls of Concrete Buildings",
        "organisme": "MDPI Drones",
        "date": "2023",
        "url": "https://www.mdpi.com/2504-446X/7/3/149/pdf?version=1678409332",
        "licence": "CC BY 4.0",
        "usage": "RAG F6-F7 : distinction fissures structurales vs retrait sur murs en béton",
    },
    {
        "filename": "24_mdpi_deterioration_factors_concrete_bridges_2024.pdf",
        "titre": "A Comprehensive Review of the Key Deterioration Factors of Concrete Bridges",
        "organisme": "MDPI Buildings",
        "date": "2024",
        "url": "https://www.mdpi.com/2075-5309/14/11/3425/pdf?version=1730124903",
        "licence": "CC BY 4.0",
        "usage": "RAG F6-F7 : facteurs de dégradation des ponts en béton et inspection",
    },
    {
        "filename": "25_mdpi_multiscale_crack_detection_bridges_2025.pdf",
        "titre": "Multi-Scale Crack Detection and Quantification of Concrete Bridges",
        "organisme": "MDPI Buildings",
        "date": "2025",
        "url": "https://www.mdpi.com/2075-5309/15/7/1117/pdf?version=1743240521",
        "licence": "CC BY 4.0",
        "usage": "RAG F6-F7 : quantification multi-échelle des fissures sur ponts",
    },
    {
        "filename": "26_mdpi_pavement_inspection_deep_learning_2021.pdf",
        "titre": "Deep Learning Based Pavement Inspection and Crack Monitoring",
        "organisme": "MDPI Sensors",
        "date": "2021",
        "url": "https://www.mdpi.com/1424-8220/21/8/2595/pdf",
        "licence": "CC BY 4.0",
        "usage": "RAG F6-F7 : inspection visuelle des chaussées et typologie des dégradations",
    },
    {
        "filename": "27_fracturae_cracks_concrete_shrinkage_2024.pdf",
        "titre": "An Investigation of Cracks Caused by Concrete Shrinkage",
        "organisme": "Frattura ed Integrità Strutturale",
        "date": "2024",
        "url": "https://www.fracturae.com/index.php/fis/article/download/4559/3994",
        "licence": "CC BY 4.0",
        "usage": "RAG F6-F7 : fissuration de retrait plastique/endogène et maîtrise d'ouverture",
    },
    {
        "filename": "28_iccp_continuously_reinforced_concrete_pavement_2016.pdf",
        "titre": "Continuously Reinforced Concrete Pavement Performance and Cracking",
        "organisme": "International Society for Concrete Pavements (ICCP)",
        "date": "2016",
        "url": "https://iccp-portal.com/index.php/proceedings/article/download/267/78",
        "licence": "Open Access (ICCP)",
        "usage": "RAG F6-F7 : fissuration transversale et joints sur chaussées en béton",
    },
]


def _is_valid_pdf(path: Path) -> bool:
    """Return True if path exists, meets minimum size, and begins with PDF magic bytes."""
    if not path.is_file() or path.stat().st_size < MIN_PDF_BYTES:
        return False
    try:
        with path.open("rb") as f:
            return f.read(5) == b"%PDF-"
    except OSError:
        return False


def _check_remote_pdf(entry: dict[str, str], timeout: int = 15) -> tuple[str, dict[str, str], str]:
    """Verify remote URL responds with a valid %PDF- header without saving to disk."""
    req = urllib.request.Request(entry["url"], headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=SSL_CONTEXT) as resp:
            head = resp.read(16)
            if head.startswith(b"%PDF-"):
                return ("OK", entry, f"HTTP {resp.status}")
            return ("BAD", entry, f"non-PDF header {head!r}")
    except Exception as exc:
        return ("ERR", entry, str(exc))


def _download_one(
    entry: dict[str, str],
    pdfs_dir: Path,
    timeout: int = 45,
    force: bool = False,
) -> tuple[str, dict[str, str], str]:
    """Download one PDF atomically and validate its PDF header."""
    dest = pdfs_dir / entry["filename"]
    if not force and _is_valid_pdf(dest):
        size_kb = dest.stat().st_size / 1024
        return ("SKIP", entry, f"{size_kb:.0f} KB (deja present)")

    tmp_path = dest.with_suffix(".pdf.tmp")
    last_err = ""
    for attempt in range(1, 3):
        try:
            req = urllib.request.Request(entry["url"], headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout, context=SSL_CONTEXT) as resp:
                with tmp_path.open("wb") as out:
                    shutil.copyfileobj(resp, out, length=65536)
            if not _is_valid_pdf(tmp_path):
                tmp_path.unlink(missing_ok=True)
                last_err = "Fichier recu invalide (pas un PDF >= 10 Ko)"
                continue
            tmp_path.replace(dest)
            size_kb = dest.stat().st_size / 1024
            return ("OK", entry, f"{size_kb:.0f} KB")
        except Exception as exc:
            tmp_path.unlink(missing_ok=True)
            last_err = str(exc)
            if attempt == 1:
                time.sleep(1.0)
    return ("ERR", entry, last_err)


def write_inventory(entries: list[dict[str, str]], pdfs_dir: Path, csv_path: Path) -> int:
    """Write corpus_inventory.csv (C6) for all valid PDFs present on disk."""
    rows = [e for e in entries if _is_valid_pdf(pdfs_dir / e["filename"])]
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["titre", "organisme", "date", "url", "licence", "usage"],
            extrasaction="ignore",
        )
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description="Telecharge le corpus PDF du RAG FissurScan (>= 20 docs C6).")
    parser.add_argument("--force", action="store_true", help="Re-telecharge meme si les PDFs existent deja.")
    parser.add_argument("--check", action="store_true", help="Verifie les URLs sans enregistrer les PDFs.")
    parser.add_argument("--workers", type=int, default=4, help="Nombre de telechargements simultanes.")
    args = parser.parse_args()

    PDFS_DIR.mkdir(parents=True, exist_ok=True)
    print(f"=== FissurScan Corpus RAG ({len(CORPUS_SOURCES)} sources publiques) ===")
    print(f"Dossier cible : {PDFS_DIR}")

    worker_fn = _check_remote_pdf if args.check else (lambda e: _download_one(e, PDFS_DIR, force=args.force))
    counts = {"OK": 0, "SKIP": 0, "ERR": 0, "BAD": 0}

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futures = {pool.submit(worker_fn, entry): entry for entry in CORPUS_SOURCES}
        for i, fut in enumerate(as_completed(futures), 1):
            status, entry, info = fut.result()
            counts[status] = counts.get(status, 0) + 1
            print(f"[{i:02d}/{len(CORPUS_SOURCES)}] {status:4s} | {entry['filename']} -> {info}")

    if args.check:
        ready = counts["OK"]
        print(f"\nVerification URLs terminee : {ready}/{len(CORPUS_SOURCES)} PDFs accessibles.")
        return 0 if ready >= 20 else 1

    written = write_inventory(CORPUS_SOURCES, PDFS_DIR, INVENTORY_CSV)
    print(f"\nInventaire C6 mis a jour : {written} documents -> {INVENTORY_CSV}")
    print(f"Resume : {counts['OK']} telecharges | {counts['SKIP']} deja presents | {counts['ERR']} erreurs")
    if written < 20:
        print(f"ATTENTION : seulement {written} PDFs valides (C6 exige >= 20).")
        return 1
    print("[OK] Corpus RAG pret (>= 20 documents C6 valides).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
