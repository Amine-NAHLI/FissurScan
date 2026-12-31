# FissurScan — Projet 10 (Génie civil · Vision, RAG, Fine-tuning & IA Agentique)

Assistant d'aide à l'inspection des ouvrages en béton (`tablier`, `mur`, `chaussée`) : classification fissuré/non fissuré avec carte **Grad-CAM**, signalement de doute, recherche documentaire **RAG** sourcée, extraction JSON par petit LLM avec adaptateur **LoRA** évalué, priorisation explicable, planning **Neon** (SQLite pour la démo locale), journal traçable et export **PDF**.

> ⚠️ **Prudence :** FissurScan est un outil d'aide à la décision. Il ne déclare jamais un ouvrage sûr, ne réalise pas de calcul de structure ni de mesure certifiée de largeur, et transfère tout cas critique à un ingénieur.

---

## 1. Comment récupérer toutes les données et installer le projet (tout PC — Contrainte C9)

> **Prérequis :** **Python 3.10+** · **Git** · **Node.js 18+** (pour l'interface React).
> Tous les scripts sont **100 % portables** (Windows `.bat`, Linux/macOS `.sh`, Python `.py`) : aucun chemin codé en dur, compatibles avec `.venv`/`venv`/`py -3` et les chemins contenant des espaces.

### Méthode A — Récupération automatique complète en 1 commande *(Recommandé)*

```bat
:: 1. Cloner le depot GitHub et entrer dans le dossier
git clone <URL_DU_REPO_GITHUB> && cd FissurScan

:: 2. (Optionnel recommande) Creer et activer un environnement virtuel
python -m venv .venv && .venv\Scripts\activate

:: 3. Installer les dependances Python (FastAPI, PyTorch Vision, gdown, tests)
pip install -r requirements.txt

:: 4. Verifier ce qui existe deja et telecharger/generer TOUT ce qui manque
scripts\setup_all_data.bat

:: 5. Installer le frontend React
cd frontend && npm install && cd ..
```

*(Sous Linux / macOS, remplacez les étapes 2 et 4 par `source .venv/bin/activate` et `bash scripts/setup_all_data.sh`.)*

#### Que fait exactement `scripts\setup_all_data.bat` ?
À chaque exécution, l'orchestrateur contrôle les **7 étapes** ci-dessous. Tout ce qui est déjà présent et valide (contrôle **SHA256**, **C4**, **C6**, schémas) affiche **`[OK / DEJA PRESENT]`** et est ignoré ; seul ce qui manque est téléchargé ou généré :

1. **`[1/7]` Données Vision (Google Drive public)** → télécharge et extrait `fissurscan_vision_data.zip` dans [`data/processed/`](data/processed/README.md) (`12 132` tuiles `sdnet2018_balanced`, `50` images `external_50`, `20` images `doubt_20`) et [`data/manifests/`](data/manifests/README.md), puis vérifie **C4** (`0` fuite par photo parente) et **0** fichier corrompu/doublon.
2. **`[2/7]` Poids Vision, Notebooks & Rapports (Google Drive)** → télécharge `cnn_scratch_best.pt`, `pretrained_best.pt`, `vision_config.json` (vérifiés par **SHA256**) dans [`models/vision/`](models/vision/README.md), les `2` notebooks Colab dans [`notebooks/`](notebooks/README.md) et les métriques/matrices/Grad-CAM dans [`shared_docs/vision/`](shared_docs/vision/README.md).
3. **`[3/7]` Corpus PDF RAG (`28` documents publics)** → télécharge les `28` PDFs dans [`data/corpus/pdfs/`](data/corpus/pdfs/README.md) et génère `corpus_inventory.csv` (**C6**).
4. **`[4/7]` Données fictives** → génère `registre_ouvrages.json` (`30` ouvrages **C12**), `priority_rules_and_cases.json` (`10` cas) et `notes_inspection/` (`300` train / `50` val / `50` test **F5**) dans [`data/fictif/`](data/fictif/README.md).
5. **`[5/7]` Jeux d'évaluation** → génère les `6` fichiers JSON de test (`40/30/20/20/5/8`) dans [`data/eval/`](data/eval/README.md).
6. **`[6/7]` Base SQLite Planning** → crée `fissurscan.db` (`30` ouvrages + historique initial) et `outbox_pending.jsonl` dans [`data/planning/`](data/planning/README.md).
7. **`[7/7]` Index vectoriel FAISS RAG** → installe automatiquement `pypdf`, `faiss-cpu` et `sentence-transformers` si absents, découpe les `28` PDFs par page et construit `index.faiss` + `chunks.jsonl` dans [`data/rag_index/`](data/rag_index/README.md).

---

### Méthode B — Télécharger / générer chaque jeu de données séparément

| Besoin | Commande Windows | Commande Linux / macOS | Options utiles |
|---|---|---|---|
| **Vision et adaptateur LoRA (Drive)** | `scripts\download_from_drive.bat` | `python3 scripts/download_from_drive.py` | `--only data` \| `models` \| `shared_docs` \| `notebooks` \| `extraction`, `--check` |
| **Corpus PDF RAG (`28` docs)** | `data\corpus\download_corpus.bat` | `bash data/corpus/download_corpus.sh` | `--check` (teste les URLs), `--force`, `--workers 6` |
| **Données fictives (`30` ouvrages, `400` notes)** | `data\fictif\build_fictif_data.bat` | `bash data/fictif/build_fictif_data.sh` | `--check` |
| **Jeux d'évaluation (`40/30/20/20/5/8`)** | `data\eval\build_eval_data.bat` | `bash data/eval/build_eval_data.sh` | `--check` |
| **Base SQLite Planning (`fissurscan.db`)** | `data\planning\init_planning_db.bat` | `bash data/planning/init_planning_db.sh` | `--check`, `--reset` |
| **Index vectoriel FAISS RAG** | `data\rag_index\build_rag_index.bat` | `bash data/rag_index/build_rag_index.sh` | `--check`, `--eval-recall`, `--query "fissure tablier"`, `--max-pages 0` |

> **En cas de coupure réseau ou de téléchargement interrompu :** relancez simplement la même commande (`scripts\setup_all_data.bat` ou `download_corpus.bat`). Les fichiers déjà valides sont ignorés (`[SKIP]`) et seuls les fichiers manquants sont repris.

---

### Vérification finale & tests

* **Vérifier toutes les données sans rien modifier :**
  ```powershell
  scripts\setup_all_data.bat --check
  ```
* **Vérifier uniquement les 6 sources de données (sans l'index FAISS) :**
  ```powershell
  scripts\setup_all_data.bat --check --skip-rag-index
  ```
* **Tout régénérer de zéro :** `scripts\setup_all_data.bat --force`
* **Lancer les tests automatisés :**
  ```powershell
  pytest -v tests\test_datasets_and_scripts.py
  ```

### Lancer l'application en développement
* **Backend FastAPI (`http://127.0.0.1:8000/docs`) :**
  ```bash
  uvicorn backend.main:app --reload --port 8000
  ```
* **Frontend React (`http://127.0.0.1:5173`) :**
  ```bash
  cd frontend && npm run dev
  ```

---

## 2. Sources exactes des données & modèles (tous liens cliquables)

Inventaire complet détaillé : 📄 **[`data/SOURCES_DATA.md`](data/SOURCES_DATA.md)** · Inventaire licences Vision : [`data/manifests/licenses_inventory.csv`](data/manifests/licenses_inventory.csv) · Architecture IA globale : [`shared_docs/Architecture IA de FissurScan v1.0.png`](shared_docs/Architecture%20IA%20de%20FissurScan%20v1.0.png)

### 2.1 Vue d'ensemble des données, modèles & scripts

| Donnée / Artefact | Dossier local | Source officielle & Lien | Licence | Script portable | Rôle dans le projet |
|---|---|---|---|---|---|
| **`sdnet2018_balanced`** *(12 132 tuiles `256×256`)* | [`data/processed/`](data/processed/README.md) | **SDNET2018** — Utah State Univ. ([DOI 10.15142/T3TD19](https://doi.org/10.15142/T3TD19)) · [Drive ZIP](https://drive.google.com/drive/folders/1AklCj7SgxutzMquTc0j5omz3efVTR8u7?usp=sharing) | `CC BY 4.0` | [`scripts/download_from_drive.bat`](scripts/download_from_drive.bat) | Entraînement (`8 682`), calibration `val` (`1 830`), test **C3/C4** (`1 620`) |
| **`external_50`** *(50 photos pleine résolution)* | [`data/processed/`](data/processed/README.md) | **HU Cracks v4.0** ([DOI 10.5281/zenodo.23000217](https://doi.org/10.5281/zenodo.23000217)), **BD5/dacl10k** ([DOI 10.5281/zenodo.22929277](https://doi.org/10.5281/zenodo.22929277)), [Wikimedia Commons](https://commons.wikimedia.org/) | `CC BY 4.0`, `CC BY-SA`, `CC0` | [`scripts/build_external_50.py`](scripts/build_external_50.py) / [Drive](https://drive.google.com/drive/folders/1AklCj7SgxutzMquTc0j5omz3efVTR8u7?usp=sharing) | Test externe : tuilage **F1**, **Grad-CAM F3**, Domain Gap, erreurs |
| **`doubt_20`** *(20 images floues / sans béton / HS)* | [`data/processed/`](data/processed/README.md) | [Wikimedia Commons](https://commons.wikimedia.org/) (`floues`, `hors_sujet`) & [Poly Haven](https://polyhaven.com/) (`sans_beton`) | `CC0 1.0`, `CC BY`, `CC BY-SA` | [`scripts/fetch_doubt_images.py`](scripts/fetch_doubt_images.py) / [Drive](https://drive.google.com/drive/folders/1AklCj7SgxutzMquTc0j5omz3efVTR8u7?usp=sharing) | Test détection de doute multi-signal **F4** (`19/20`) |
| **Modèles Vision & Config** | [`models/vision/`](models/vision/README.md) | Backbone [Torchvision ResNet-34](https://github.com/pytorch/vision/blob/main/LICENSE) + poids entraînés ([Drive Checkpoints](https://drive.google.com/drive/folders/1BCUK--DQjT-6j8OrK3vvNbE_SU4oe7rN?usp=sharing)) | `BSD-3-Clause` | [`scripts/download_from_drive.bat`](scripts/download_from_drive.bat) | Inférence production (`pretrained_best.pt`, `cnn_scratch_best.pt`, `vision_config.json`) |
| **Notebooks Colab & Rapports** | [`notebooks/`](notebooks/README.md) · [`shared_docs/vision/`](shared_docs/vision/README.md) | [Drive Notebooks](https://drive.google.com/drive/folders/1yGNlA_2LEOOwcG0ERE75_HngOWDpH_Rh?usp=sharing) · [Drive Rapports](https://drive.google.com/drive/folders/1b_zxAtvFYu3U2x7vIwX20pDBbTVvibTq?usp=sharing) | Projet académique | [`scripts/download_from_drive.bat`](scripts/download_from_drive.bat) | Preuves Colab exécutées, matrices, courbes et analyses |
| **Corpus PDF RAG (`28` docs)** | [`data/corpus/pdfs/`](data/corpus/pdfs/README.md) | Guides & articles publics FR/EN (ORBi, EDP Open, HAL/ABES, VDOT, IDOT, MDPI, arXiv — liste § 2.2) | Open Access / `CC BY` / `Public Domain` | [`data/corpus/download_corpus.bat`](data/corpus/download_corpus.bat) / [`.sh`](data/corpus/download_corpus.sh) | Base documentaire RAG (**C6**, **F6–F8**) + `corpus_inventory.csv` |
| **Index vectoriel FAISS** | [`data/rag_index/`](data/rag_index/README.md) | Modèle [`intfloat/multilingual-e5-small`](https://huggingface.co/intfloat/multilingual-e5-small) + [FAISS](https://github.com/facebookresearch/faiss) | Open-source | [`data/rag_index/build_rag_index.bat`](data/rag_index/build_rag_index.bat) / [`.sh`](data/rag_index/build_rag_index.sh) | Index sémantique + chunks paginés (`Rappel@5 ≥ 0.80`) |
| **Données fictives (`30` ouvrages, `400` notes)** | [`data/fictif/`](data/fictif/README.md) | Synthétiques & annotées pour FissurScan (`SEED=42`, sans GPS — **C12**) | Interne projet | [`data/fictif/build_fictif_data.bat`](data/fictif/build_fictif_data.bat) / [`.sh`](data/fictif/build_fictif_data.sh) | Fine-tuning LoRA **F5/C5**, registre **C12**, règles priorité (`10` cas) |
| **Adaptateur LoRA extraction** | [`models/extraction/`](models/extraction/README.md) | [Drive adaptateur](https://drive.google.com/drive/folders/1LfwJmeBhmN0jweg_OQ3HclF5GtUEo4_W?usp=sharing) | Interne projet | `python scripts/download_from_drive.py --only extraction` | Trois fichiers vérifiés par SHA256, JSON **F5** |
| **Base Neon commune** | [`backend/db/`](backend/db/README.md) | Projet `fissurscan`, 8 tables, 30 ouvrages fictifs ; chaîne privée dans `.env` local | Interne projet | `FISSURSCAN_PLANNING_BACKEND=neon` après branchement de l'auth E1 | Calendrier et historique partagés ; Cloudinary conserve les fichiers, Neon leurs références |
| **Base SQLite de démo** | [`data/planning/`](data/planning/README.md) | Base locale initialisée depuis `registre_ouvrages.json` | Interne projet | [`data/planning/init_planning_db.bat`](data/planning/init_planning_db.bat) / [`.sh`](data/planning/init_planning_db.sh) | Démo sans compte ; ses inspections ne sont pas celles de Neon |
| **Jeux d'évaluation (`40/30/20/20/5/8`)** | [`data/eval/`](data/eval/README.md) | Jeux de test structurés selon la section 5 du cahier des charges | Interne projet | [`data/eval/build_eval_data.bat`](data/eval/build_eval_data.bat) / [`.sh`](data/eval/build_eval_data.sh) | Tests RAG, prompts, Agent (**F9–F13**), Prudence (`5/5`), Sécurité (**C11**) |

### 2.2 Les `28` documents publics du Corpus RAG (`data/corpus/pdfs/`)

<details>
<summary>Afficher la liste complète des 28 sources PDF avec liens directs (C6 ≥ 20 documents)</summary>

| # | Titre | Organisme | Année | Licence | Lien direct |
|---:|---|---|---:|---|---|
| 01 | Réparation des ouvrages en béton armé - Partie 1 : pathologies et diagnostic | Université de Liège (ORBi) | 2016 | Open Access | [PDF](https://orbi.uliege.be/bitstream/2268/199434/1/Reparations_TechIng_160301_partie%201.pdf) |
| 02 | Réparation des ouvrages en béton armé - Partie 2 : compatibilité des matériaux | Université de Liège (ORBi) | 2016 | Open Access | [PDF](https://orbi.uliege.be/bitstream/2268/199435/1/Reparations_TechIng_160301_partie_2.pdf) |
| 03 | Guide méthodologique – Diagnostic de corrosion des structures en béton | EDP Sciences Open Access | 2026 | CC BY-NC-ND 4.0 | [PDF](https://www.edp-open.org/images/stories/books/fulldl/9782759839636-Guide-Diagnostic-Corrosion-Beton_ebook.pdf) |
| 04 | Le déroulement d'un diagnostic de corrosion des armatures du béton | EDP Sciences Open Access | 2026 | CC BY-NC-ND 4.0 | [PDF](https://www.edp-open.org/images/stories/books/fulldl/CorrosionBeton/10.1051_978-2-7598-3963-6.c003.pdf) |
| 05 | Development of an Autonomous Bridge Deck Inspection System | arXiv Open Access | 2017 | arXiv Open Access | [PDF](https://arxiv.org/pdf/1704.07400) |
| 06 | Corrosion Rates and the Time to Cracking of Chloride Contaminated Concrete | Virginia Tech (VTechWorks) | 1993 | Open Access | [PDF](https://vtechworks.lib.vt.edu/bitstreams/b996808b-486e-405f-9f42-d19460020cb9/download) |
| 07 | Image Processing Techniques for Concrete Crack Detection: A Review | MDPI Remote Sensing | 2023 | CC BY 4.0 | [PDF](https://www.mdpi.com/2072-4292/15/9/2400/pdf?version=1683188671) |
| 08 | Subsidence Cracking of Concrete Over Steel Reinforcement Bar in Bridge Decks | Virginia Tech (VTechWorks) | 2001 | Open Access | [PDF](https://vtechworks.lib.vt.edu/bitstreams/5114e574-2559-4b1a-9184-cca991de3ced/download) |
| 09 | Fiabilité résiduelle des ouvrages en béton dégradés par réaction sulfatique interne | Université de Toulouse | 2018 | Open Access | [PDF](https://utheme.utoulouse.fr/files/original/602d70ec1a1a275d493bb282b06ac07efa1299c5.pdf) |
| 10 | Analyse de la performance des réparations de surface en béton | Université de Sherbrooke | 2024 | Open Access | [PDF](https://usherbrooke.scholaris.ca/bitstreams/32c41c34-0c87-4426-b05d-527645920b5a/download) |
| 11 | Gestion du patrimoine et maintenance des ouvrages en béton | JN Génie Côtier (Paralia) | 2012 | Open Access | [PDF](https://doi.org/10.5150/jngcgc.2012.070-b) |
| 12 | Stratégie d'instrumentation pour la gestion optimisée des ouvrages | JN Génie Côtier (Paralia) | 2004 | Open Access | [PDF](https://doi.org/10.5150/jngcgc.2004.057-s) |
| 13 | Apport aux contrôles non destructifs ultrasonores pour la détection de fissures | ABES / theses.fr | 2019 | Open Access | [PDF](http://www.theses.fr/2019AIXM0657/document) |
| 14 | Maintenance, entretien et réparation des ponts | Université de Biskra | 2012 | Open Access | [PDF](http://thesis.univ-biskra.dz/424/1/maintenances_entretien_et_reparation_des_sols.pdf) |
| 15 | Étude de l'effet de la corrosion des armatures sur la durabilité du béton | Université de Biskra | 2012 | Open Access | [PDF](http://thesis.univ-biskra.dz/2054/1/M%C3%A9moire.pdf) |
| 16 | Types, causes et remèdes des dégradations des constructions en béton | Université de Biskra | 2004 | Open Access | [PDF](http://thesis.univ-biskra.dz/373/1/Geni_civil_m1_2004.pdf) |
| 17 | Linear Cracking in Bridge Decks (Report VTRC 18-R13) | Virginia DOT | 2018 | Public Domain | [PDF](https://www.virginiadot.org/vtrc/main/online_reports/pdf/18-r13.pdf) |
| 18 | Concrete Bridge Deck Crack Sealing (ICT-24-007) | Illinois DOT | 2024 | Open Access | [PDF](https://doi.org/10.36501/0197-9191/24-007) |
| 19 | High-Early Strength Concrete for Rapid Bridge Deck Repair | University of Washington | 2024 | CC BY 4.0 | [PDF](https://digital.lib.washington.edu/bitstreams/aa16b80f-7dd3-4a68-bfc6-37042063d767/download) |
| 20 | Durability, Construction, and Early Evaluation of Low-Cracking Bridge Decks | University of Kansas | 2020 | Open Access | [PDF](https://kuscholarworks.ku.edu/server/api/core/bitstreams/4c15df54-fd9e-4d6f-8344-5307f9268955/content) |
| 21 | Evaluation of Concrete Deck and Crack Sealers | WisDOT / Univ. Wisconsin | 2005 | Open Access | [PDF](https://minds.wisc.edu/bitstreams/e89ce7c4-8840-4526-a9ab-abfe8b906414/download) |
| 22 | Methodology for Uncertainty-Based Inspection Planning of Concrete Structures | Colorado State University | 2015 | Open Access | [PDF](https://mountainscholar.org/bitstreams/d63336d7-ab71-431a-864b-5d801e732fc3/download) |
| 23 | Defining Structural Cracks in Exterior Walls of Concrete Buildings | MDPI Drones | 2023 | CC BY 4.0 | [PDF](https://www.mdpi.com/2504-446X/7/3/149/pdf?version=1678409332) |
| 24 | A Comprehensive Review of the Key Deterioration Factors of Concrete Bridges | MDPI Buildings | 2024 | CC BY 4.0 | [PDF](https://www.mdpi.com/2075-5309/14/11/3425/pdf?version=1730124903) |
| 25 | Multi-Scale Crack Detection and Quantification of Concrete Bridges | MDPI Buildings | 2025 | CC BY 4.0 | [PDF](https://www.mdpi.com/2075-5309/15/7/1117/pdf?version=1743240521) |
| 26 | Deep Learning Based Pavement Inspection and Crack Monitoring | MDPI Sensors | 2021 | CC BY 4.0 | [PDF](https://www.mdpi.com/1424-8220/21/8/2595/pdf) |
| 27 | An Investigation of Cracks Caused by Concrete Shrinkage | Frattura ed Integrità Strutturale | 2024 | CC BY 4.0 | [PDF](https://www.fracturae.com/index.php/fis/article/download/4559/3994) |
| 28 | Continuously Reinforced Concrete Pavement Performance and Cracking | ICCP | 2016 | Open Access | [PDF](https://iccp-portal.com/index.php/proceedings/article/download/267/78) |

</details>

---

## 3. Structure complète du projet

| Dossier / Fichier | Rôle | Statut |
|---|---|---|
| [`backend/main.py`](backend/main.py) & [`config.py`](backend/config.py) | Serveur **FastAPI** (`/api/health`, futures routes analyse/chat/planning/PDF) | ✅ Squelette prêt |
| [`backend/vision/`](backend/vision/__init__.py) | **Vision PyTorch + Grad-CAM** (`CrackCNN`, `ResNet-34`, tuilage F1, top-3 F2, Grad-CAM F3, doute F4) | ✅ Codé |
| [`backend/rag/`](backend/rag/README.md) | Index vectoriel (FAISS/Chroma), citations + refus hors corpus (`F6–F8`) | 🗂️ À implémenter |
| [`backend/extraction/`](backend/extraction/README.md) | Extraction JSON (`F5`, `C5`) : few-shot Ollama par défaut, adaptateur LoRA disponible | ✅ E3 prêt |
| [`backend/priority/`](backend/priority/README.md) | Score de priorité explicable sur les 30 ouvrages fictifs | ✅ E3 prêt |
| [`backend/planning/`](backend/planning/README.md) | Calendrier SQLite ou Neon, historique ouvrage et outbox (`F12`, `F14`) | ✅ E3 prêt ; auth E1 à brancher |
| [`backend/agent/`](backend/agent/README.md) | Orchestrateur **LangGraph**, alerte sécurité & anti-injection (`F9–F13`, `C7`, `C11`) | 🗂️ À implémenter |
| [`backend/report/`](backend/report/README.md) | Générateur de rapport d'inspection **PDF** (`F15`) | 🗂️ À implémenter |
| [`frontend/`](frontend/package.json) | Interface Web **React + Vite** (`UploadInspect`, `VisionResult`, `AgentChat`, `PlanningBoard`, `ValidationLog`) | ✅ Squelette prêt |
| [`configs/drive_links.json`](configs/drive_links.json) | Liens publics Google Drive de l'équipe + empreintes SHA256 | ✅ Configuré |
| [`scripts/`](scripts/setup_all_data.py) | Orchestrateur global (`setup_all_data.*`), `download_from_drive.*`, `verify_datasets.py` | ✅ Prêts |
| [`data/`](data/README.md) | Toutes les données + scripts portables par module + [`SOURCES_DATA.md`](data/SOURCES_DATA.md) | ✅ Prêt |
| [`models/`](models/vision/README.md) | `vision/` (poids `.pt` & `vision_config.json` via Drive), `extraction/` (adaptateur LoRA) | ✅ Structuré + doc |
| [`notebooks/`](notebooks/README.md) | Notebooks Colab exécutés (`01_train_vision_models.ipynb`, `02_eval_tiling_gradcam_errors.ipynb`) | ✅ Via Drive |
| [`shared_docs/`](shared_docs/README.md) | Rapports par module (`vision/`, `rag/`, `extraction/`, `agent/`, `rapport_final/`) + [`Architecture IA`](shared_docs/Architecture%20IA%20de%20FissurScan%20v1.0.png) | ✅ Structuré + doc |
| [`tests/`](tests/test_datasets_and_scripts.py) | Suite de tests automatisés (`pytest`) : schémas, C4/C6/C12, portabilité | ✅ Prêts |

---

## 4. Rôle des scripts portables (fonctionnent sur n'importe quel PC)

* **[`scripts/setup_all_data.bat`](scripts/setup_all_data.bat) / [`.sh`](scripts/setup_all_data.sh) / [`.py`](scripts/setup_all_data.py) :** Orchestrateur intelligent — vérifie étape par étape ce qui existe déjà (SHA256, C4, C6, schémas) et télécharge/génère **uniquement ce qui manque** (`--check` pour vérifier sans modifier, `--force` pour régénérer).
* **[`scripts/download_from_drive.bat`](scripts/download_from_drive.bat) / [`.py`](scripts/download_from_drive.py) :** Télécharge les données Vision, checkpoints `.pt`, rapports et notebooks depuis [`configs/drive_links.json`](configs/drive_links.json) (avec installation automatique de `gdown` et vérification SHA256).
* **[`scripts/verify_datasets.py`](scripts/verify_datasets.py) :** Contrôle après téléchargement que `data/processed/` contient `0` image corrompue, `0` doublon MD5, et toutes les images `≤ 10 Mo` (**F1**).
* **Scripts dédiés par dossier data :**
  * [`data/corpus/download_corpus.bat`](data/corpus/download_corpus.bat) (`.sh` / `.py`) — télécharge les `28` PDFs et génère `corpus_inventory.csv`.
  * [`data/fictif/build_fictif_data.bat`](data/fictif/build_fictif_data.bat) (`.sh` / `.py`) — génère `registre_ouvrages.json`, `priority_rules_and_cases.json` et `notes_inspection/` (`300/50/50`).
  * [`data/eval/build_eval_data.bat`](data/eval/build_eval_data.bat) (`.sh` / `.py`) — génère les `6` jeux de test dans `data/eval/`.
  * [`data/planning/init_planning_db.bat`](data/planning/init_planning_db.bat) (`.sh` / `.py`) — initialise `fissurscan.db` et `outbox_pending.jsonl`.
  * [`data/rag_index/build_rag_index.bat`](data/rag_index/build_rag_index.bat) (`.sh` / `.py`) — construit l'index FAISS et évalue `Rappel@5`.

---

## 5. Services gratuits utilisés (Contrainte C1)
* **Entraînement GPU :** Google Colab / Kaggle.
* **Modèles & librairies :** PyTorch, Torchvision, Hugging Face / PEFT, FAISS/Chroma, LangGraph, Ollama (100 % open-source & local).
* **Partage équipe :** GitHub (code, scripts & inventaires) + Google Drive public (archives Vision, poids `.pt`, résultats Colab).
* **Aucune clé API secrète dans le dépôt (C11).**
