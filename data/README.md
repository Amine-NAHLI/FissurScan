# Dossier `data/`

Contient toutes les données du projet **FissurScan** avec des scripts **100 % portables** (Windows `.bat`, Linux/macOS `.sh`, Python `.py`, sans chemin codé en dur) utilisables sur n'importe quel PC.

## Installation / vérification globale en 1 commande
* **Windows :** `scripts\setup_all_data.bat` (ou `--check` pour tout vérifier)
* **Linux / macOS :** `bash scripts/setup_all_data.sh` (ou `--check`)

## Sous-dossiers
* **`processed/` & `manifests/`** *(téléchargés depuis Drive via `scripts\download_from_drive.bat`)* : `sdnet2018_balanced/` (12 132 images), `external_50/`, `doubt_20/`, splits C4 (`sdnet2018_splits.csv`), manifestes et `licenses_inventory.csv`.
* **`corpus/`** *(téléchargé via `data\corpus\download_corpus.bat` / `.sh`)* : 28 documents PDF publics d'inspection béton/ponts/murs/chaussées dans `pdfs/` et inventaire C6 `corpus_inventory.csv`.
* **`rag_index/`** *(construit via `data\rag_index\build_rag_index.bat` / `.sh`)* : index vectoriel **FAISS** (`index.faiss`, `chunks.jsonl`, `index_meta.json`) basé sur `intfloat/multilingual-e5-small`.
* **`fictif/`** *(généré/vérifié via `data\fictif\build_fictif_data.bat` / `.sh`)* : registre des **30 ouvrages fictifs** (`registre_ouvrages.json`, C12), règles de priorité + 10 cas (`priority_rules_and_cases.json`), et **400 notes d'inspection** (`notes_inspection/train_300.jsonl`, `val_50.jsonl`, `test_50.jsonl` annotées à la main).
* **`eval/`** *(généré/vérifié via `data\eval\build_eval_data.bat` / `.sh`)* : `rag_recall40.json`, `rag_prompts30.json`, `rag_faithfulness20.json`, `agent_scenarios20.json`, `prudence_tests5.json`, `prompt_injection_tests.json`.
* **`planning/`** *(initialisé via `data\planning\init_planning_db.bat` / `.sh`)* : base locale **SQLite** (`fissurscan.db`) + `outbox_pending.jsonl` (résilience panne F12).
