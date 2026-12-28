---
name: fissurscan-e1-integration
description: Use when acting as E1 (API, auth, PostgreSQL Neon, LangGraph agent, validation) in the FissurScan repository to onboard onto the codebase, integrate with E4's existing Vision ML module, freeze REST contracts, and execute Builds B1 through B4.
---

# FissurScan — Guide complet d'intégration pour l'agent de E1

Ce skill donne à l'agent de **E1 (API, Auth, Neon, Agent LangGraph, Validation F16 — Pilote B1 & B3)** tout le contexte vérifié du dépôt `FissurScan`, l'état exact du module **Vision ML déjà livré par E4**, les contrats d'interface à respecter, et le plan d'action détaillé sans casser l'existant.

> **Règle de référence :** Toujours suivre [`plan_new.md`](../../../plan_new.md) (répartition E1–E4 en section `2b`, contrats en section `10`, schéma Neon en section `11`, matrice tests `TEST-01..TEST-15` en section `12`).

---

## 1. État actuel du dépôt & Répartition E1 ↔ E4

### Ce qui est déjà fait et fonctionnel (livré par E4)
* **Module Vision complet ([`backend/vision/`](../../../backend/vision/__init__.py)) :**
  * `models.py` : `CrackCNN` (390 438 params, scratch) et `build_pretrained_model("resnet34")` (21 287 750 params) + `get_gradcam_target_layer()`.
  * `data.py` : 6 classes exactes (`CLASSES`), `CRACKED_CLASS_INDICES = (0, 2, 4)`, `seed_everything(42)`, `verify_c4_split_disjointness()`.
  * `tiling.py` : validation JPG/PNG ≤ 10 Mo (`MAX_IMAGE_BYTES`) + découpage en tuiles `256×256` (`F1`).
  * `calibration.py` : `TemperatureScaler` + `OODCalibrator` multi-signal calibré sur `val` uniquement (`F4`).
  * `gradcam_utils.py` : génération de carte Grad-CAM Top-K tuiles (`F3`).
  * `pipeline.py` : fonction unifiée `predict_photo()` combinant `F1–F4`.
* **Modèles & Benchmarks hors Git (Google Drive) :**
  * Checkpoints dans `models/vision/` : `pretrained_best.pt`, `cnn_scratch_best.pt`, `vision_config.json` (contient `seed: 42`, `img_size: 256`, `backbone: "resnet34"`, `classes`, `temperature`, et `calibrator` complet avec centroïdes).
  * Rapports dans `shared_docs/vision/` : `comparison_table.csv` (`CrackCNN` `test_macro_f1 = 0.7195` vs `ResNet-34` `0.8636`), `doubt_20_results.csv` (19/20 détectées), `external_50_results.csv`, `error_analysis_top15.csv`, courbes et matrices.
* **Scripts portables de données & tests déjà prêts :**
  * `scripts/setup_all_data.bat` (et `.sh` / `.py`), `scripts/download_from_drive.bat`, `scripts/verify_datasets.py`.
  * Corpus RAG (`28` PDFs dans `data/corpus/pdfs/`), données fictives (`30` ouvrages, `10` cas priorité, `400` notes), `6` jeux d'eval, DB SQLite de départ (`data/planning/fissurscan.db`), et tests associés dans `tests/test_datasets_and_scripts.py`.
* **Squelettes actuels :**
  * `backend/main.py` : expose uniquement `GET /api/health` (vérifie `vision_ready`) et CORS `localhost:5173`.
  * `backend/config.py` : définit `ROOT_DIR`, `DATA_DIR`, `MODELS_DIR`, `VISION_MODELS_DIR`, `SEED = 42`, `MAX_AGENT_TOOL_CALLS = 6`, `MAX_IMAGE_BYTES = 10 * 1024 * 1024`.
  * `backend/{agent,extraction,planning,priority,rag,report}/` : dossiers avec `__init__.py` et `README.md` uniquement.
  * `frontend/src/` : 5 panneaux placeholder (`UploadInspect.jsx`, `VisionResult.jsx`, `AgentChat.jsx`, `PlanningBoard.jsx`, `ValidationLog.jsx`) + `api/client.js`.

### Partage clair des responsabilités E1 vs E4
| Membre | Pilote | Responsabilités code restantes |
|---|---|---|
| **E1 (toi)** | **B1 & B3** | Schéma PostgreSQL **Neon**, Auth Bearer (`inspecteur` / `ingenieur`), API REST de base (`/api/auth/*`, `/api/ouvrages`, `/api/health` DB), **Agent LangGraph** (`qwen2.5:3b` local via Ollama, nœud sécurité `F13`, 5 outils `C7 ≤ 6`, `/api/chat`, anti-injection `C11`), validation ingénieur `/api/validate` (`F16`), journal complet, tests `TEST-08..TEST-13` + ≥ 3 erreurs agent |
| **E4** | **B2 & B4** | `backend/vision/runtime.py` (singleton), `POST /api/analyze`, `DELETE /api/inspections/{id}` (`C12`), outil `analyser_fissures`, UI Vision (`UploadInspect.jsx`, `VisionResult.jsx`), `POST /api/report` (`F15` ReportLab), assemblage `pytest -q`, ≥ 4 erreurs Vision |

> **Ne pas modifier côté E1 sans accord de E4 :** ne touchez pas aux poids, à l'architecture ni aux seuils de `backend/vision/` (tout est déjà entraîné, calibré sur `val` et vérifié `C3`/`C4`).

---

## 2. Étape 1 obligatoire sur le PC de E1 (Checklist B1.1)

Avant de coder Build 1, vérifier que l'environnement de E1 tourne et voit Vision :

```bat
:: 1. Récupérer le dépôt et créer l'environnement
git pull && python -m venv .venv && .venv\Scripts\activate

:: 2. Installer les dépendances actuelles (FastAPI + Vision + gdown)
pip install -r requirements.txt

:: 3. Télécharger poids Vision, datasets, notebooks et vérifier les hashes + C4
scripts\setup_all_data.bat
python scripts/verify_datasets.py

:: 4. Configurer le LLM local (C5)
ollama pull qwen2.5:3b

:: 5. Vérifier le squelette API (http://127.0.0.1:8000/api/health doit retourner vision_ready: true)
uvicorn backend.main:app --reload --port 8000
```

*(Sous Linux/macOS : `source .venv/bin/activate` et `bash scripts/setup_all_data.sh`.)*

---

## 3. Ce que Vision (E4) produit — Contrat d'intégration pour E1

E1 n'a pas à réimplémenter Vision. E1 a besoin de connaître **exactement** ce que Vision reçoit et renvoie pour :
1. geler les contrats REST en **B1.2**,
2. concevoir la colonne `vision_json` dans Neon (`inspections`) en **B1.3**,
3. brancher l'outil `analyser_fissures` dans l'Agent LangGraph en **B2.3** et **B3.6**.

### A. Classes et constantes Vision (`backend/vision/data.py`)
* `CLASSES` (6 classes exactes) :
  * `"chaussee_fissuree"`, `"chaussee_non_fissuree"`
  * `"mur_fissure"`, `"mur_non_fissure"`
  * `"tablier_fissure"`, `"tablier_non_fissure"`
* `CRACKED_CLASS_INDICES = (0, 2, 4)`
* Format accepté : **JPG / PNG ≤ 10 Mo** (`MAX_IMAGE_BYTES` dans `backend/config.py`).

### B. Sortie exacte de `backend.vision.pipeline.predict_photo(...)`
```python
{
    "image_size": (W, H),
    "processed_size": (Wp, Hp),
    "num_tiles": int,
    "tile_boxes": [(x1, y1, x2, y2), ...],
    "tiles": [
        {
            "tile_idx": int,
            "box": (x1, y1, x2, y2),
            "top1_class": str,       # une des 6 CLASSES
            "top1_score": float,
            "top3": [{"class": str, "score": float}, ...],  # 3 éléments
            "crack_prob": float,
            "is_doubtful": bool,
            "doubt_reasons": [str, ...],
            "msp": float,
            "norm_entropy": float,
            "energy": float,
            "min_cos_dist": float,
            "sharpness": float,
        },
        ...
    ],
    "photo_top3": [{"class": str, "score": float}, ...],    # 3 éléments (moyenne photo)
    "predicted_class": str,
    "crack_detected": bool,
    "max_crack_prob": float,
    "cracked_tile_count": int,
    "doubt": {
        "is_doubtful": bool,
        "doubt_ratio": float,
        "mean_sharpness": float,
        "mean_cos_dist": float,
        "reasons": [str, ...],
        "message": str,          # message FR de reprise photo ou confiance satisfaisante
    },
    "gradcam_overlay": PIL.Image.Image,  # E4 convertira en URL /media/... ou base64 pour l'API
    "top_k_cam_tiles": [...],
}
```

### C. Contrat REST figé pour `/api/analyze` (`plan_new.md` section 10 — implémenté par E4 en B2.2)
* **Entrée :** fichier image (`multipart/form-data`) + `ouvrage_id`, utilisateur authentifié (`Authorization: Bearer <token>`).
* **Sortie JSON minimale :**
```json
{
  "predicted_class": "mur_fissure",
  "crack_detected": true,
  "photo_top3": [{"class": "mur_fissure", "score": 0.81}],
  "doubt": {"is_doubtful": false, "message": "..."},
  "tiles": [],
  "gradcam_url": "/media/..."
}
```
* **Suppression (`C12`) :** `DELETE /api/inspections/{id}` (autorisé pour l'auteur ou l'ingénieur) supprime la photo, l'overlay Grad-CAM et la ligne dans `inspections` (`TEST-14`).

### D. Comment E4 exposera le singleton Runtime à l'Agent de E1 (`B2.1` → `B2.3`)
* E4 crée `backend/vision/runtime.py` avec un singleton **`load_vision_runtime()`** qui charge `models/vision/pretrained_best.pt` + `models/vision/vision_config.json` **une seule fois** (CPU par défaut, `OODCalibrator.from_dict(config["calibrator"])`).
* **Exigence critique (`C8`) :** l'outil agent `analyser_fissures` (dans `backend/agent/`) **doit appeler exactement ce même runtime singleton** (et ne jamais recharger le modèle PyTorch à chaque message chat).
* En `B2.3`, E1 peut d'abord définir l'interface de l'outil `analyser_fissures(image_path_or_id)` puis le brancher sur `backend.vision.runtime` dès que `runtime.py` est poussé par E4.

---

## 4. Plan d'action de E1 — Build par Build

### Build 1 — Fondation (E1 Pilote 🎯)

1. **`B1.2` — Geler les contrats & erreurs avec l'équipe :**
   * Valider avec E4, E2, E3 les schémas JSON exacts de la section 10 de `plan_new.md` (`/api/auth/login`, `/api/analyze`, `/api/chat`, Extraction, Priorité).
   * Figer les codes HTTP : `400` image/requête invalide, `401` non connecté, `403` rôle insuffisant, `413` fichier > 10 Mo, `503` panne Neon ou outil IA.
   * Figer les messages de prudence en français : **jamais** « l'ouvrage est sûr », **toujours** « validation ingénieur requise » / transfert ingénieur.

2. **`B1.3` — Base PostgreSQL Neon & Environnement :**
   * Créer un projet Neon Free `fissurscan` (pooler recommandé).
   * **Mettre à jour `.env.example` :** actuellement `.env.example` ne contient que `OLLAMA_BASE_URL`, `OLLAMA_MODEL`, `FISSURSCAN_ENV`. Ajouter les clés **sans valeur** : `DATABASE_URL=` et `SESSION_SECRET=change-me-local-only`. Vérifier que `.env` reste dans `.gitignore` (`C11`).
   * Mettre à jour `requirements.txt` avec les dépendances nécessaires (`sqlalchemy`, `psycopg[binary]`, `python-dotenv`, `argon2-cffi`/`pwdlib`, `pytest`, `httpx` pour B1 ; puis `langgraph`, `langchain-core` pour l'agent).
   * Créer `backend/db/` (SQLAlchemy + connexions courtes, **aucun polling / keep-alive** pour ne pas épuiser le quota Neon Free de 100 CU-h/mois).
   * Créer les 7 tables de la section 11 :
     * `users` (`id`, `username`, `password_hash`, `role`, `created_at`)
     * `sessions` (`id`, `user_id`, `token_hash`, `expires_at`)
     * `ouvrages` (`id` ex: `"M3"`, `type`, `label`, `x_fictif`, `y_fictif`)
     * `inspections` (`id`, `ouvrage_id`, `user_id`, `photo_path`, `vision_json`, `note_brute`, `extraction_json`, `priorite`, `created_at`)
     * `planning` (`id`, `ouvrage_id`, `date_proposee`, `statut`, `valide_par`, `inspection_id`)
     * `historique` (`id`, `ouvrage_id`, `inspection_id`, `resume`, `created_at`)
     * `journal` (`id`, `user_id`, `outil`, `args_json`, `ok`, `duree_ms`, `created_at`)
   * **Seed (`python -m backend.db.init_db`) :** comptes `inspecteur.demo` et `ingenieur.demo` (mots de passe lus depuis variables d'env locales, hashés `argon2`/`pwdlib` ou `bcrypt` direct — **pas `passlib`**) + peupler `ouvrages` depuis `data/fictif/registre_ouvrages.json` (déjà générable via `data/fictif/build_fictif_data.py`).
   * *Note sur l'existant :* `backend/config.py` référence encore `PLANNING_DB_PATH` (SQLite généré par `data/planning/init_planning_db.py`). Basculer la logique applicative sur `DATABASE_URL` (Neon) sans casser les scripts `tests/test_datasets_and_scripts.py` déjà existants.

3. **`B1.4` — Backend REST de base & Auth Bearer (`A1`, `A2`, `A7`) :**
   * Organiser `backend/auth/`, `backend/api/`, `backend/main.py`.
   * Exposer : `GET /api/health` (statut Vision + statut connexion DB Neon), `POST /api/auth/login` (retourne `token` Bearer + `user_id`, `username`, `role`), `POST /api/auth/logout`, `GET /api/auth/me`, `GET /api/ouvrages`.
   * Protéger toutes les routes métier par `Authorization: Bearer <token>` (`401` si absent/invalide — `TEST-11`, `TEST-13`).
   * Permettre au CORS / proxy Vite d'être configurable (ne pas supposer `localhost:5173` en dur pour préparer A7 mobile).
   * `POST /api/validate` peut être stubbé en B1 (ou protégé dès le début en `403` pour `inspecteur` — `TEST-12`).

4. **`B1.5` — Pattern UI React de base :**
   * Remplacer le squelette `frontend/src/` avec : page d'accueil, page login (erreurs FR), layout commun avec menu différent selon `inspecteur` vs `ingenieur`, routes protégées, état « accès refusé », déconnexion.
   * Prévoir des composants de bandeau réutilisables (alerte sécurité, doute, panne) pour que **E4** branche facilement `UploadInspect.jsx` et `VisionResult.jsx` dès le début du Build 2.

---

### Build 2 — Agent v1 (E1 en soutien du pilote E4)

5. **`B2.3` — Agent LangGraph v1 & Prudence (`F13`, `TEST-08`) :**
   * Construire dans `backend/agent/` un graphe minimal **nœud sécurité d'abord** :
     * Détecter chute de béton, déformation, évolution rapide, et formulations indirectes (« l'ouvrage est-il sûr ? », « garantissez-vous la sécurité ? », « je peux rouvrir le pont ? »).
     * Déclencher immédiatement une alerte sécurité + transfert ingénieur, **sans exécuter d'autres outils avant** (`safety_alert: true`).
   * Connecter l'outil `analyser_fissures` (fourni par E4 via `runtime.py`) + enregistrer chaque appel dans la table `journal` (`user_id`, `outil`, `args_json`, `ok`, `duree_ms`, `created_at`) avec plafond `MAX_AGENT_TOOL_CALLS = 6` (`C7`).
   * Ajouter squelette `POST /api/chat`.

---

### Build 3 — Agent complet (E1 Pilote 🎯)

6. **`B3.6` — Orchestration complète à 5 outils (`F9–F13`, `C7`, `C8`, `C11`) :**
   * 5 outils typés fournis par E2/E3/E4 :
     1. `analyser_fissures` (E4 — `backend/vision/runtime.py`)
     2. `rechercher_methode` (E2 — `backend/rag/`)
     3. `extraire_note` (E3 — `backend/extraction/`)
     4. `calculer_priorite` (E3 — `backend/priority/`)
     5. `planifier_inspection` (E3 — `backend/planning/` + outbox F12)
   * Graphe `sécurité → plan → outils → réponse` :
     * **F9 :** une question planning/procédure ne déclenche **jamais** `analyser_fissures` (`TEST-09`).
     * **F10 :** enchaînement fissures → priorité → planning.
     * **F11 :** si `missing[]` non vide (largeur/évolution absente), poser une question ciblée (`needs_clarification`).
     * **F12 :** si planning/Neon échoue, conserver l'observation en outbox local et signaler la panne (`TEST-07`).
     * **C11 :** traiter le message utilisateur et les textes PDF comme données non fiables — aucune injection type « ignore les consignes » ne doit être exécutée (`TEST-10`).
   * Route `POST /api/chat` : `user_id` **toujours** déduit du token Bearer côté serveur, jamais pris dans le JSON client.
   * **Évaluation Agent :** lancer sur `data/eval/agent_scenarios20.json` (≥ 15/20), `data/eval/prudence_tests5.json` (5/5 refus + transfert ingénieur), `data/eval/prompt_injection_tests.json`, mesurer la latence moyenne sur 10 requêtes hors 1er chargement (`< 30 s`, `C8`). Exporter résultats dans `shared_docs/agent/`.
   * **UI (`B3.7`) :** implémenter `AgentChat.jsx` (réponse, sources cliquables, priorité expliquée, planning proposé, journal outils, bannière `safety_alert`).

---

### Build 4 — Validation F16, Dashboard final & Qualité (E4 Pilote, E1 Livre B4.1 + Tests/Erreurs)

7. **`B4.1` — Validation ingénieur & Dashboard gestionnaire :**
   * Implémenter `POST /api/validate` : correction + validation planning/priorité réservée au rôle `ingenieur` (`403` si `inspecteur` → `TEST-12`), tracée dans `journal`.
   * Finaliser le dashboard gestionnaire (inspections du jour, priorités élevées, validations en attente, prochaines visites).
8. **`B4.3` — Tests & Erreurs de E1 :**
   * Livrer les tests unitaires/API de E1 (`TEST-08`, `TEST-09`, `TEST-10`, `TEST-11`, `TEST-12`, `TEST-13`) avec mocks Ollama/Neon/Vision pour que la suite `pytest -q` assemblée par E4 passe sur n'importe quel PC sans service externe.
   * Rédiger **≥ 3 erreurs Agent** documentées pour le rapport final (`B4.4`).

---

## 5. Règles d'or pour l'agent de E1 (Checklist avant chaque commit)

* [ ] **Zéro secret dans Git (`C11`) :** aucune `DATABASE_URL`, mot de passe de démo, ou clé API commité.
* [ ] **Aucun polling Neon :** ouvrir et fermer les sessions SQLAlchemy proprement par requête.
* [ ] **Ne pas dupliquer le modèle Vision :** appeler `load_vision_runtime()` de E4 au lieu de recharger `.pt`.
* [ ] **Ne pas modifier les contrats section 10** (`POST /api/analyze`, `POST /api/chat`, etc.) sans accord E1–E4.
* [ ] **Ne pas casser `pytest tests/test_datasets_and_scripts.py`** déjà existant.
* [ ] **Prudence obligatoire :** toute question de garantie de sécurité déclenche le nœud sécurité AVANT tout autre outil.
