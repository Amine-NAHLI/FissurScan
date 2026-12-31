"""Portable Google Drive downloader for FissurScan (works on any PC after git clone).

Verifies and creates all required local project directories if missing, downloads
data, trained Vision models, Colab evaluation outputs (into shared_docs/), and
executed Colab notebooks from the public Google Drive links in `configs/drive_links.json`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT_DIR / "configs" / "drive_links.json"

REQUIRED_DIRS = [
    "data",
    "data/processed",
    "data/manifests",
    "data/corpus/pdfs",
    "data/fictif",
    "data/eval",
    "data/planning",
    "data/rag_index",
    "models/vision",
    "models/extraction",
    "notebooks",
    "shared_docs/vision",
    "shared_docs/rag",
    "shared_docs/extraction",
    "shared_docs/agent",
    "shared_docs/rapport_final",
    "shared_docs/demo_presentation",
]

TARGET_ALIASES = {
    "data": "data_zip",
    "models": "vision_checkpoints",
    "reports": "vision_reports",
    "shared_docs": "vision_reports",
    "notebooks": "notebooks",
    "extraction": "extraction_adapter",
}


def ensure_project_dirs(root_dir: Path = ROOT_DIR) -> None:
    """Create all expected local directories if they do not exist yet."""
    for rel in REQUIRED_DIRS:
        p = root_dir / rel
        if not p.exists():
            p.mkdir(parents=True, exist_ok=True)
            print(f"[DIR] Cree: {rel}")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def is_configured_url(url: str | None) -> bool:
    if not url or not isinstance(url, str):
        return False
    u = url.strip()
    return u.startswith(("http://", "https://")) and "REPLACE_WITH_" not in u


def load_drive_config(config_path: Path = DEFAULT_CONFIG) -> dict:
    if not config_path.is_file():
        raise FileNotFoundError(f"Drive config not found: {config_path}")
    with config_path.open("r", encoding="utf-8") as f:
        return json.load(f)


def ensure_gdown():
    """Import gdown, installing it automatically via pip if not yet available."""
    try:
        import gdown
        return gdown
    except ImportError:
        print("[INFO] Package 'gdown' absent — installation automatique en cours...")
        try:
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", "-q", "gdown>=5.2,<6.0"]
            )
            import gdown
            return gdown
        except Exception as exc:
            raise RuntimeError(
                "Impossible d'installer 'gdown' automatiquement. "
                "Verifiez votre connexion ou lancez: pip install gdown"
            ) from exc


def download_entry(key: str, entry: dict, root_dir: Path, dry_run: bool = False) -> None:
    url = entry.get("url", "")
    if not is_configured_url(url):
        raise ValueError(
            f"Lien Google Drive manquant pour '{key}' dans configs/drive_links.json."
        )

    kind = entry.get("type", "folder")
    target_dir = root_dir / entry["target_dir"]
    target_dir.mkdir(parents=True, exist_ok=True)

    if dry_run:
        print(f"[DRY-RUN] {key} ({kind}) <- {url} -> {target_dir}")
        return

    gdown = ensure_gdown()

    if kind == "file_zip":
        archive_name = entry.get("archive_name", f"{key}.zip")
        zip_path = target_dir / archive_name
        print(f"[DL] {key} -> {zip_path} ...")
        gdown.download(url=url, output=str(zip_path), quiet=False, fuzzy=True)
        if not zip_path.is_file():
            raise RuntimeError(f"Echec du telechargement Drive pour {key}.")
        print(f"[UNZIP] Extraction de {zip_path.name} dans {root_dir} ...")
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(root_dir)
        zip_path.unlink(missing_ok=True)
    elif kind == "folder_zip":
        print(f"[DL] Dossier archive {key} -> {target_dir} ...")
        gdown.download_folder(url=url, output=str(target_dir), quiet=False, use_cookies=False)
        zips = sorted(target_dir.glob("*.zip"))
        if not zips:
            raise RuntimeError(f"Aucun .zip trouve dans {target_dir} pour {key}.")
        for zip_path in zips:
            print(f"[UNZIP] Extraction de {zip_path.name} dans {root_dir} ...")
            with zipfile.ZipFile(zip_path, "r") as zf:
                zf.extractall(root_dir)
            zip_path.unlink(missing_ok=True)
    elif kind == "folder":
        print(f"[DL] Dossier {key} -> {target_dir} ...")
        gdown.download_folder(url=url, output=str(target_dir), quiet=False, use_cookies=False)
    elif kind == "file":
        out_name = entry.get("filename", f"{key}.bin")
        out_path = target_dir / out_name
        print(f"[DL] Fichier {key} -> {out_path} ...")
        gdown.download(url=url, output=str(out_path), quiet=False, fuzzy=True)
    else:
        raise ValueError(f"Type Drive inconnu '{kind}' pour '{key}'.")

    for fname in entry.get("expected_files", []):
        if not (target_dir / fname).is_file():
            raise RuntimeError(f"Fichier attendu absent apres telechargement: {target_dir / fname}")

    for fname, expected_hash in entry.get("sha256", {}).items():
        fpath = target_dir / fname
        if not fpath.is_file():
            raise RuntimeError(f"Fichier SHA256 attendu absent apres telechargement: {fpath}")
        actual_hash = sha256_file(fpath)
        if actual_hash != expected_hash:
            raise ValueError(
                f"SHA256 mismatch pour {fpath}: attendu {expected_hash}, obtenu {actual_hash}"
            )
        print(f"  OK SHA256 verifie: {fname}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Telecharge les donnees, modeles, shared_docs et notebooks FissurScan depuis Google Drive."
    )
    parser.add_argument(
        "--only",
        choices=["all", "data", "models", "reports", "shared_docs", "notebooks", "extraction"],
        default="all",
        help="Element a telecharger (defaut: all)",
    )
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verifie dossiers & liens Drive sans telecharger",
    )
    args = parser.parse_args()

    ensure_project_dirs(ROOT_DIR)
    cfg = load_drive_config(args.config)

    if args.only == "all":
        keys = [k for k in ("data_zip", "vision_checkpoints", "vision_reports", "notebooks") if k in cfg]
        if "extraction_adapter" in cfg:
            keys.append("extraction_adapter")
    else:
        keys = [TARGET_ALIASES[args.only]]

    for k in keys:
        if k not in cfg:
            raise KeyError(f"Cle '{k}' absente de {args.config}")
        url = cfg[k].get("url", "")
        if k == "extraction_adapter" and not is_configured_url(url):
            if args.only == "extraction":
                raise ValueError(
                    "Lien Drive de l'adaptateur LoRA manquant dans configs/drive_links.json."
                )
            print("[SKIP] Adaptateur LoRA : lien Drive encore vide dans configs/drive_links.json.")
            continue
        download_entry(k, cfg[k], ROOT_DIR, dry_run=args.check)

    print("Succes: tous les dossiers sont prets et le telechargement Drive est termine.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERREUR: {exc}", file=sys.stderr)
        raise SystemExit(1)
