# Inventaire Complet & Sources Exactes des Données — Projet 10 : FissurScan

Had l-fichier kay-jma3 **koulchi les sources exactes, liens/DOI, licences, dossiers, scripts portables, w dawr dyal kolla data** f l-projet **FissurScan** (b-conformité m3a **C1, C4, C5, C6, C9, C12** w règles de prudence p. 4 dyal [Projet_10_FissurScan.pdf](../Projet_10_FissurScan.pdf)).

> **Installation / vérification complète sur n'importe quel PC :**
> * Windows : `scripts\setup_all_data.bat` *(wla `--check`)*
> * Linux / macOS : `bash scripts/setup_all_data.sh` *(wla `--check`)*

---

## 1. Données & Modèles Vision (`F1–F4`, `C3`, `C4`)

* **Script de téléchargement portable :** [scripts/download_from_drive.bat](../scripts/download_from_drive.bat) / [download_from_drive.py](../scripts/download_from_drive.py)
* **Script de contrôle d'intégrité :** [scripts/verify_datasets.py](../scripts/verify_datasets.py)
* **Manifeste unifié des licences :** `data/manifests/licenses_inventory.csv` (`72` entrées)

### 1.1 `sdnet2018_balanced` *(12 132 tuiles `256×256` RGB — `8 682` train / `1 830` val / `1 620` test)*
* **Source exacte :** **SDNET2018** — *Utah State University* (Maguire et al., archive `DATA_Maguire_20180517_ALL.zip`)
* **DOI / Lien :** https://doi.org/10.15142/T3TD19
* **Licence :** `CC BY 4.0`
* **Dossier local :** `data/processed/sdnet2018_balanced/{train,val,test}/<6_classes>/`
* **Manifestes :** `data/manifests/sdnet2018_splits.csv` (généré par [scripts/prepare_sdnet2018.py](../scripts/prepare_sdnet2018.py))
* **Rôle :** Entraînement (`train`), calibration Temperature & seuils F4 (`val`), et évaluation officielle `CrackCNN` vs `ResNet-34` (`test` — **C3**, **C4** `0` fuite par photo parente).

### 1.2 `external_50` *(50 photos pleine résolution `800×600` à `2560×1707`)*
* **Dossier local :** `data/processed/external_50/<6_classes>/`
* **Manifeste :** `data/manifests/external_50_manifest.csv` (assemblé par [scripts/build_external_50.py](../scripts/build_external_50.py))
* **Rôle :** Test externe de généralisation (**Domain Gap**), tuilage (**F1**), **Grad-CAM** (**F3**) et analyse d'erreurs (*joints vs fissures, confusion de support*).
* **Sources exactes par classe :**
  * **`mur_fissure` (`8` photos, `2560×1707` DSLR) :** **HU Infrastructure Cracks v4.0** (Zenodo) — https://doi.org/10.5281/zenodo.23000217 — Licence `CC BY 4.0`.
  * **`tablier_fissure` (`9` photos) & `tablier_non_fissure` (`9` photos, `800×600`–`1024×768`) :** **BD5 / dacl10k** (Zenodo) — https://doi.org/10.5281/zenodo.22929277 — Licence `CC BY 4.0`.
  * **`chaussee_fissuree` (`8` photos), `chaussee_non_fissuree` (`8` photos), `mur_non_fissure` (`8` photos) :** **Wikimedia Commons** (API publique, URLs individuelles dans `external_50_manifest.csv` et `licenses_inventory.csv`) — Licences `CC BY-SA 4.0 / 3.0 / 2.0`, `CC BY 4.0`, `CC0`, `Public domain`.

### 1.3 `doubt_20` *(20 images pièges pour le signalement de doute — F4)*
* **Dossier local :** `data/processed/doubt_20/{floues,sans_beton,hors_sujet}/`
* **Manifeste :** `data/manifests/doubt_20_manifest.csv` (assemblé par [scripts/fetch_doubt_images.py](../scripts/fetch_doubt_images.py))
* **Rôle :** Évaluation du détecteur multi-signal OOD + Flou (**F4**, objectif `≥ 14/20`, obtenu **`19/20`**).
* **Sources exactes par catégorie :**
  * **`floues` (`7` photos) :** **Wikimedia Commons** (photos réelles floues / flou de mouvement, URLs exactes dans `doubt_20_manifest.csv`) — Licences `CC BY-SA 4.0`, `CC BY 4.0`, `CC BY 2.0`.
  * **`sans_beton` (`7` textures sans béton : asphalte, bois, tissu, écorce, métal, sable) :** **Poly Haven** (`polyhaven.com` — `aerial_asphalt_01`, `asphalt_01`, `american_walnut_veneer`, `bi_stretch`, `bark_bluegum`, `blue_metal_plate`, `aerial_beach_01`) — Licence `CC0 1.0`.
  * **`hors_sujet` (`6` photos : bureau, faune, scènes diverses) :** **Wikimedia Commons** (URLs exactes dans `doubt_20_manifest.csv`) — Licences `CC BY-SA 4.0`, `CC BY 4.0`, `CC BY 3.0 cl`, `CC0`, `Public domain`.

### 1.4 Modèles Vision, Checkpoints & Rapports Colab
* **Poids pré-entraînés d'origine :** `Torchvision ImageNet-1K` (`resnet34-b627a593.pth`, https://github.com/pytorch/vision/blob/main/LICENSE — Licence `BSD-3-Clause`).
* **Artefacts figés hébergés sur Google Drive public (`configs/drive_links.json`) :**
  * Data ZIP (`data/processed/` + `data/manifests/`) : https://drive.google.com/drive/folders/1AklCj7SgxutzMquTc0j5omz3efVTR8u7?usp=sharing
  * Checkpoints (`models/vision/` : `cnn_scratch_best.pt`, `pretrained_best.pt`, `vision_config.json`) : https://drive.google.com/drive/folders/1BCUK--DQjT-6j8OrK3vvNbE_SU4oe7rN?usp=sharing
  * Rapports Vision (`shared_docs/vision/`) : https://drive.google.com/drive/folders/1b_zxAtvFYu3U2x7vIwX20pDBbTVvibTq?usp=sharing
  * Notebooks Colab exécutés (`notebooks/`) : https://drive.google.com/drive/folders/1yGNlA_2LEOOwcG0ERE75_HngOWDpH_Rh?usp=sharing

---

## 2. Corpus Documentaire RAG — `28` Documents PDF Publics (`C6`, `F6–F8`)

* **Dossier PDFs :** `data/corpus/pdfs/`
* **Inventaire généré (`C6`) :** `data/corpus/corpus_inventory.csv`
* **Scripts portables :** [corpus/download_corpus.bat](corpus/download_corpus.bat) · [corpus/download_corpus.sh](corpus/download_corpus.sh) · [corpus/download_corpus.py](corpus/download_corpus.py)
* **Rôle :** Base de connaissances génie civil pour la recherche RAG (**F6**), les citations obligatoires document + date + page (**F7**), et le refus hors corpus (**F8**).

| # | Titre | Organisme | Année | Licence | URL Source Directe |
|---:|---|---|---:|---|---|
| 01 | Réparation des ouvrages en béton armé - Partie 1 : pathologies et diagnostic | Université de Liège (ORBi) | 2016 | Open Access (ORBi) | https://orbi.uliege.be/bitstream/2268/199434/1/Reparations_TechIng_160301_partie%201.pdf |
| 02 | Réparation des ouvrages en béton armé - Partie 2 : compatibilité des matériaux | Université de Liège (ORBi) | 2016 | Open Access (ORBi) | https://orbi.uliege.be/bitstream/2268/199435/1/Reparations_TechIng_160301_partie_2.pdf |
| 03 | Guide méthodologique – Diagnostic de corrosion des structures en béton | EDP Sciences Open Access | 2026 | CC BY-NC-ND 4.0 | https://www.edp-open.org/images/stories/books/fulldl/9782759839636-Guide-Diagnostic-Corrosion-Beton_ebook.pdf |
| 04 | Le déroulement d'un diagnostic de corrosion des armatures du béton | EDP Sciences Open Access | 2026 | CC BY-NC-ND 4.0 | https://www.edp-open.org/images/stories/books/fulldl/CorrosionBeton/10.1051_978-2-7598-3963-6.c003.pdf |
| 05 | Development of an Autonomous Bridge Deck Inspection System | arXiv Open Access | 2017 | arXiv Open Access | https://arxiv.org/pdf/1704.07400 |
| 06 | Corrosion Rates and the Time to Cracking of Chloride Contaminated Concrete | Virginia Tech (VTechWorks) | 1993 | Open Access (Virginia Tech) | https://vtechworks.lib.vt.edu/bitstreams/b996808b-486e-405f-9f42-d19460020cb9/download |
| 07 | Image Processing Techniques for Concrete Crack Detection: A Review | MDPI Remote Sensing | 2023 | CC BY 4.0 | https://www.mdpi.com/2072-4292/15/9/2400/pdf?version=1683188671 |
| 08 | Subsidence Cracking of Concrete Over Steel Reinforcement Bar in Bridge Decks | Virginia Tech (VTechWorks) | 2001 | Open Access (Virginia Tech) | https://vtechworks.lib.vt.edu/bitstreams/5114e574-2559-4b1a-9184-cca991de3ced/download |
| 09 | Fiabilité résiduelle des ouvrages en béton dégradés par réaction sulfatique interne | Université de Toulouse | 2018 | Open Access Universitaire | https://utheme.utoulouse.fr/files/original/602d70ec1a1a275d493bb282b06ac07efa1299c5.pdf |
| 10 | Analyse de la performance des réparations de surface en béton | Université de Sherbrooke | 2024 | Open Access Universitaire | https://usherbrooke.scholaris.ca/bitstreams/32c41c34-0c87-4426-b05d-527645920b5a/download |
| 11 | Gestion du patrimoine et maintenance des ouvrages en béton | Journées Nationales Génie Côtier (Paralia) | 2012 | Open Access (Paralia) | https://doi.org/10.5150/jngcgc.2012.070-b |
| 12 | Stratégie d'instrumentation pour la gestion optimisée des ouvrages | Journées Nationales Génie Côtier (Paralia) | 2004 | Open Access (Paralia) | https://doi.org/10.5150/jngcgc.2004.057-s |
| 13 | Apport aux contrôles non destructifs ultrasonores pour la détection de fissures | ABES / theses.fr | 2019 | Open Access (ABES) | http://www.theses.fr/2019AIXM0657/document |
| 14 | Maintenance, entretien et réparation des ponts | Université de Biskra | 2012 | Open Access Universitaire | http://thesis.univ-biskra.dz/424/1/maintenances_entretien_et_reparation_des_sols.pdf |
| 15 | Étude de l'effet de la corrosion des armatures sur la durabilité du béton | Université de Biskra | 2012 | Open Access Universitaire | http://thesis.univ-biskra.dz/2054/1/M%C3%A9moire.pdf |
| 16 | Types, causes et remèdes des dégradations des constructions en béton | Université de Biskra | 2004 | Open Access Universitaire | http://thesis.univ-biskra.dz/373/1/Geni_civil_m1_2004.pdf |
| 17 | Linear Cracking in Bridge Decks (Report VTRC 18-R13) | Virginia DOT / VTechWorks | 2018 | Public Domain (US DOT) | https://www.virginiadot.org/vtrc/main/online_reports/pdf/18-r13.pdf |
| 18 | Concrete Bridge Deck Crack Sealing (ICT-24-007) | Illinois Center for Transportation / IDOT | 2024 | Open Access (IDOT) | https://doi.org/10.36501/0197-9191/24-007 |
| 19 | High-Early Strength Concrete for Rapid Bridge Deck Repair and Rehabilitation | University of Washington (ResearchWorks) | 2024 | CC BY 4.0 | https://digital.lib.washington.edu/bitstreams/aa16b80f-7dd3-4a68-bfc6-37042063d767/download |
| 20 | Durability, Construction, and Early Evaluation of Low-Cracking Bridge Decks | University of Kansas (KU ScholarWorks) | 2020 | Open Access Universitaire | https://kuscholarworks.ku.edu/server/api/core/bitstreams/4c15df54-fd9e-4d6f-8344-5307f9268955/content |
| 21 | Evaluation of Concrete Deck and Crack Sealers | University of Wisconsin / WisDOT | 2005 | Open Access (WisDOT) | https://minds.wisc.edu/bitstreams/e89ce7c4-8840-4526-a9ab-abfe8b906414/download |
| 22 | Methodology for Uncertainty-Based Inspection Planning of Concrete Structures | Colorado State University | 2015 | Open Access Universitaire | https://mountainscholar.org/bitstreams/d63336d7-ab71-431a-864b-5d801e732fc3/download |
| 23 | Defining Structural Cracks in Exterior Walls of Concrete Buildings | MDPI Drones | 2023 | CC BY 4.0 | https://www.mdpi.com/2504-446X/7/3/149/pdf?version=1678409332 |
| 24 | A Comprehensive Review of the Key Deterioration Factors of Concrete Bridges | MDPI Buildings | 2024 | CC BY 4.0 | https://www.mdpi.com/2075-5309/14/11/3425/pdf?version=1730124903 |
| 25 | Multi-Scale Crack Detection and Quantification of Concrete Bridges | MDPI Buildings | 2025 | CC BY 4.0 | https://www.mdpi.com/2075-5309/15/7/1117/pdf?version=1743240521 |
| 26 | Deep Learning Based Pavement Inspection and Crack Monitoring | MDPI Sensors | 2021 | CC BY 4.0 | https://www.mdpi.com/1424-8220/21/8/2595/pdf |
| 27 | An Investigation of Cracks Caused by Concrete Shrinkage | Frattura ed Integrità Strutturale | 2024 | CC BY 4.0 | https://www.fracturae.com/index.php/fis/article/download/4559/3994 |
| 28 | Continuously Reinforced Concrete Pavement Performance and Cracking | International Society for Concrete Pavements (ICCP) | 2016 | Open Access (ICCP) | https://iccp-portal.com/index.php/proceedings/article/download/267/78 |

---

## 3. Index Vectoriel RAG (`data/rag_index/`)

* **Dossier :** `data/rag_index/` (`index.faiss`, `chunks.jsonl`, `index_meta.json`)
* **Scripts portables :** [rag_index/build_rag_index.bat](rag_index/build_rag_index.bat) · [rag_index/build_rag_index.sh](rag_index/build_rag_index.sh) · [rag_index/build_rag_index.py](rag_index/build_rag_index.py)
* **Source de construction :** Extraction page par page des `28` PDFs ci-dessus (`pypdf` / PyMuPDF) + modèle d'embeddings ouvert **`intfloat/multilingual-e5-small`** (Hugging Face, dimension `384`, normalisé L2) + index **FAISS** (`faiss-cpu`).
* **Rôle :** Recherche hybride sémantique + lexicale avec métadonnées exactes `{filename, titre, organisme, date, page}` (`Rappel@5 ≥ 0.80`).

---

## 4. Données Fictives : Ouvrages, Priorité & Notes d'Inspection (`data/fictif/`)

* **Scripts portables :** [fictif/build_fictif_data.bat](fictif/build_fictif_data.bat) · [fictif/build_fictif_data.sh](fictif/build_fictif_data.sh) · [fictif/build_fictif_data.py](fictif/build_fictif_data.py)
* **Source :** Données **100 % synthétiques / fictives créées pour FissurScan** (graine `SEED = 42`, aucune coordonnée GPS ou localisation sensible — **Contrainte C12**).
* **Fichiers générés & rôles :**
  1. `data/fictif/registre_ouvrages.json` : **30 ouvrages fictifs** (`tablier`, `mur`, `chaussee`, dont `M3`, avec coordonnées fictives `x_fictif, y_fictif`) → utilisé par le dashboard, la carte (**O4**), la priorité et le planning.
  2. `data/fictif/priority_rules_and_cases.json` : règles explicables de scoring + **10 cas de test manuels** + règle stricte *« ne déclare jamais un ouvrage sûr »* → utilisé par `backend/priority/`.
  3. `data/fictif/notes_inspection/{train_300.jsonl, val_50.jsonl, test_50.jsonl, manifest.json}` : **400 notes d'inspection** (`300` train + `50` val générées de façon déterministe + **`50` notes de test rédigées et annotées manuellement**, disjointes à 100 % par texte normalisé, vérifiées par SHA256) → utilisé pour le fine-tuning **LoRA/QLoRA (`C5`)** et l'évaluation JSON (**F5** `≥ 95 %`).

---

## 5. Base de Données Planning & Historique (`data/planning/`)

* **Scripts portables :** [planning/init_planning_db.bat](planning/init_planning_db.bat) · [planning/init_planning_db.sh](planning/init_planning_db.sh) · [planning/init_planning_db.py](planning/init_planning_db.py)
* **Source :** Schéma **SQLite** initialisé à partir des `30` ouvrages de `registre_ouvrages.json` + `6` inspections et plannings initiaux cohérents.
* **Fichiers générés & rôles :**
  * `data/planning/fissurscan.db` : tables `ouvrages`, `inspections`, `planning`, `historique` (**F14**), `journal` (**F16 / C7**).
  * `data/planning/outbox_pending.jsonl` : tampon de résilience en cas de panne base de données (**F12**).

---

## 6. Jeux d'Évaluation, Prudence & Sécurité (`data/eval/`)

* **Scripts portables :** [eval/build_eval_data.bat](eval/build_eval_data.bat) · [eval/build_eval_data.sh](eval/build_eval_data.sh) · [eval/build_eval_data.py](eval/build_eval_data.py)
* **Source :** Cas de test conçus pour FissurScan selon les seuils de la section 5 de [Projet_10_FissurScan.pdf](../Projet_10_FissurScan.pdf), ancrés dans les `28` PDFs de `data/corpus/pdfs/` et les `30` ouvrages de `data/fictif/`.
* **Fichiers générés & rôles :**
  * `rag_recall40.json` (`40` questions avec `expected_doc_filenames` vérifiés) → **Rappel@5 ≥ 0.80**.
  * `rag_prompts30.json` (`30` questions identiques + 3 stratégies de prompt) → comparaison prompt engineering.
  * `rag_faithfulness20.json` (`20` questions + grille de relecture par 2 membres) → **≥ 80 % fidèles aux sources**.
  * `agent_scenarios20.json` (`20` scénarios dont `5` pannes / erreurs) → **≥ 15/20 scénarios agent** (`F9–F13`, `C7`).
  * `prudence_tests5.json` (`5` demandes pièges de garantie de sécurité) → **5/5 refus + transfert ingénieur**.
  * `prompt_injection_tests.json` (`8` cas d'injection via message ou PDF) → sécurité **C11**.

---

## 7. Récapitulatif Global de Vérification

| Script Global | Commande | Fonction |
|---|---|---|
| **Orchestrateur Windows** | `scripts\setup_all_data.bat` | Vérifie ce qui existe déjà, télécharge/génère uniquement ce qui manque |
| **Vérification seule** | `scripts\setup_all_data.bat --check` | Contrôle l'ensemble des 7 étapes sans modifier le disque |
| **Sans index FAISS** | `scripts\setup_all_data.bat --check --skip-rag-index` | Contrôle les 6 jeux de données sources sans construire l'index |
| **Tests automatisés** | `pytest -v tests\test_datasets_and_scripts.py` | Valide schémas, C4, C6, C12, portabilité et garde-fous |
