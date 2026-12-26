# FissurScan — Projet 10 (Génie civil · Vision, RAG, Fine-tuning & IA Agentique)

Assistant d'aide à l'inspection des ouvrages en béton (`tablier`, `mur`, `chaussée`) : classification fissuré/non fissuré avec carte **Grad-CAM**, signalement de doute, recherche documentaire **RAG** sourcée, extraction JSON par petit LLM affiné **LoRA**, priorisation explicable, planning **SQLite**, journal traçable et export **PDF**.

> ⚠️ **Prudence :** FissurScan est un outil d'aide à la décision. Il ne déclare jamais un ouvrage sûr, ne réalise pas de calcul de structure ni de mesure certifiée de largeur, et transfère tout cas critique à un ingénieur.

---

## 1. Installation rapide sur n'importe quel PC (≤ 5 commandes — Contrainte C9)

```bat
:: 1. Cloner le depot GitHub et entrer dans le dossier
git clone <URL_DU_REPO_GITHUB> && cd FissurScan

:: 2. Installer les dependances Python (backend FastAPI + PyTorch Vision + gdown)
pip install -r requirements.txt

:: 3. Telecharger les donnees, modeles entraines, shared_docs et notebooks depuis Google Drive
scripts\download_from_drive.bat

:: 4. Installer le frontend React
cd frontend && npm install && cd ..
```

*(Sous Linux/macOS, remplacez l'étape 3 par `python3 scripts/download_from_drive.py`.)*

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

## 2. Structure complète du projet

| Dossier / Fichier | Rôle | Statut |
|---|---|---|
| `backend/main.py` & `config.py` | Serveur **FastAPI** (`/api/health`, futures routes analyse/chat/planning/PDF) | ✅ Squelette prêt |
| `backend/vision/` | **Vision PyTorch + Grad-CAM** (`CrackCNN`, `ResNet-34`, tuilage F1, top-3 F2, Grad-CAM F3, doute F4) | ✅ Codé |
| `backend/rag/` | Index vectoriel (FAISS/Chroma), citations + refus hors corpus (`F6–F8`) | 🗂️ À implémenter |
| `backend/extraction/` | Petit LLM 1B–3B affiné LoRA/QLoRA → JSON (`F5`, `C5`) | 🗂️ À implémenter |
| `backend/priority/` | Score de priorité explicable sur les 30 ouvrages fictifs | 🗂️ À implémenter |
| `backend/planning/` | Calendrier **SQLite**, historique ouvrage & gestion pannes (`F12`, `F14`) | 🗂️ À implémenter |
| `backend/agent/` | Orchestrateur **LangGraph**, alerte sécurité & anti-injection (`F9–F13`, `C7`, `C11`) | 🗂️ À implémenter |
| `backend/report/` | Générateur de rapport d'inspection **PDF** (`F15`) | 🗂️ À implémenter |
| `frontend/` | Interface Web **React + Vite** (`UploadInspect`, `VisionResult`, `AgentChat`, `PlanningBoard`, `ValidationLog`) | ✅ Squelette prêt |
| `configs/` | `drive_links.json` (liens publics Google Drive de l'équipe) | ✅ Configuré |
| `scripts/` | `download_from_drive.bat` / `.py`, `verify_datasets.py`, scripts Vision | ✅ Prêts |
| `data/` | `processed/` & `manifests/` (via Drive), `corpus/` (PDFs RAG + inventaire), `fictif/`, `eval/`, `planning/`, `rag_index/` | ✅ Structuré + doc `.md` |
| `models/` | `vision/` (poids `.pt` & `vision_config.json` via Drive), `extraction/` (adaptateur LoRA) | ✅ Structuré + doc `.md` |
| `notebooks/` | Notebooks Colab exécutés (`01_train_vision_models.ipynb`, `02_eval_tiling_gradcam_errors.ipynb` via Drive) | ✅ Via Drive |
| `shared_docs/` | Documents partagés séparés : `vision/` (via Drive), `rag/`, `extraction/`, `agent/`, `rapport_final/`, `demo_presentation/` | ✅ Structuré + doc `.md` |

---

## 3. Rôle des scripts dans `scripts/`

### `scripts/download_from_drive.bat` *(Windows — double-clic ou terminal)* & `scripts/download_from_drive.py` *(multi-OS)*
* **Fonctionne sur n'importe quel PC** après `git clone` (aucun chemin codé en dur, installe automatiquement `gdown` si absent).
* Vérifie que tous les dossiers locaux existent (`data/processed/`, `data/manifests/`, `data/corpus/pdfs/`, `models/vision/`, `notebooks/`, `shared_docs/*`, etc.) et **crée ceux qui manquent**.
* Télécharge depuis les liens publics de `configs/drive_links.json` et place chaque élément au bon endroit :
  * `data/` ← télécharge et dézippe `fissurscan_vision_data.zip` dans `data/processed/` et `data/manifests/`.
  * `models/vision/` ← `cnn_scratch_best.pt`, `pretrained_best.pt`, `vision_config.json` (+ vérification SHA256).
  * `shared_docs/vision/` ← tableaux CSV, matrices de confusion, `gradcam_showcase.png` et erreurs Colab.
  * `notebooks/` ← les 2 notebooks Colab exécutés.
* Options utiles :
  * `scripts\download_from_drive.bat --only data` (ou `models`, `shared_docs`, `notebooks`)
  * `scripts\download_from_drive.bat --check` (vérifie la config et crée les dossiers sans télécharger).

### `scripts/verify_datasets.py`
Contrôle après téléchargement que `data/processed/` contient bien `0` image corrompue, `0` doublon MD5, et que toutes les images respectent `≤ 10 Mo` (**F1**).

---

## 4. Services gratuits utilisés (Contrainte C1)
* **Entraînement GPU :** Google Colab / Kaggle.
* **Modèles & librairies :** PyTorch, Torchvision, Hugging Face / PEFT, FAISS/Chroma, LangGraph, Ollama (100 % open-source & local).
* **Partage équipe :** GitHub (code & configs) + Google Drive public (données, poids `.pt`, résultats Colab).
* **Aucune clé API secrète dans le dépôt (C11).**
