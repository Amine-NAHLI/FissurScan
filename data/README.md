# Dossier `data/`

Contient toutes les données du projet **FissurScan** (données Vision téléchargées depuis Google Drive + futures données RAG, NLP, évaluation et SQLite).

## Sous-dossiers
* **`processed/`** *(téléchargé depuis Drive via `scripts\download_from_drive.bat`)* : contient `sdnet2018_balanced/` (train/val/test pour la Vision), `external_50/` (50 images full-res) et `doubt_20/` (20 images floues/sans béton/hors sujet).
* **`manifests/`** *(restauré avec `data` depuis Drive)* : fichiers CSV de splits C4 (`sdnet2018_splits.csv`), manifestes et `licenses_inventory.csv`.
* **`corpus/`** : documents PDF du corpus RAG (≥ 20 documents publics) et `corpus_inventory.csv`.
* **`fictif/`** : futur registre des 30 ouvrages fictifs (**C12**) et 400 notes d'inspection fictives (300 train / 50 val / 50 test annotées à la main).
* **`eval/`** : futurs jeux de test (40 questions RAG, 30 questions prompts, 20 scénarios agent, 5 tests prudence, tests d'injection).
* **`planning/`** : future base **SQLite** (`fissurscan.db`) du calendrier des inspections.
* **`rag_index/`** : futur index vectoriel **FAISS** ou **Chroma** généré à partir de `data/corpus/pdfs/`.
