# FissurScan — Plan complet de développement par builds (équipe de 4)

**Projet 10 — Assistant d'aide à l'inspection du béton**
Version du 2026-12-26, construite à partir du cahier des charges `Projet_10_FissurScan.pdf`
et du plan initial partagé par younes, réorganisée selon son idée : **par builds successifs**,
du basique et important vers le produit complet, au lieu d'une répartition par modules en silos.

**État technique vérifié le 2026-12-30 :** le projet Neon `fissurscan` existe déjà.
La section 11 donne son identifiant, le schéma appliqué et les tâches encore ouvertes.

---

## 1. Principe : construire par builds

| Build | Nom | Pilote de démo | Résultat démontrable |
|---|---|---|---|
| **B1** | Fondation | E1 | Accueil + login + rôles, schéma Neon, API REST de base |
| **B2** | Cœur du produit | E4 | Photo analysée (Vision) + premier RAG à 5 passages |
| **B3** | Intelligence complète | E1 | RAG cité, LoRA, priorité, planning, agent complet |
| **B4** | Finition & livraison | E4 | Validation, PDF, tests, évaluations, soutenance |

Les builds restent l’ordre de livraison. Le travail est réparti **par module IA**, pas « 1 étudiant = 1 build ».
Chaque membre a un impact IA défendable à l’oral.

Règles :

- Chaque build se termine par une **démo de 5 minutes** devant les 4. Pas de merge silencieux.
- Les builds **se chevauchent** : pendant qu'un build se termine, le suivant se prépare.
  Personne n'attend son tour.
- Chaque membre code son module IA + l’API / l’écran associés. Un autre **relit**, un autre **teste**.
- Tout le monde touche à tout (UI, backend, IA) : en soutenance, chacun explique **tout**
  le projet et peut faire une modification en direct.
- L’IA Vision déjà livrée (modèles, Grad-CAM, doute, C3/C4) a été faite par **E4**.
  E4 continue ce module jusqu’à l’API, l’UI et l’éval.
- `main` reste installable en 5 commandes à tout moment (C9), Neon et Ollama compris.
- Aucun secret dans Git (C11) : `DATABASE_URL`, mots de passe et clés uniquement en `.env` local.
- Le jeu de **test** ne sert jamais à régler un modèle ni un seuil (Vision, RAG, LoRA).
- Toute photo d'inspection doit pouvoir être **supprimée** (C12).

## 2. Objectif du produit

Livrer un assistant d'aide à l'inspection du béton qui :

1. classe une photo (`tablier` / `mur` / `chaussée`, fissuré ou non) avec Top-3, Grad-CAM et signalement de doute ;
2. extrait une note d'inspection en JSON ;
3. répond en français avec des sources RAG, ou « information non trouvée » ;
4. calcule une priorité explicable et propose un planning PostgreSQL (Neon) ;
5. orchestre ces outils via un agent prudent (jamais « ouvrage sûr », transfert ingénieur) ;
6. laisse l'ingénieur corriger, valider, et exporter un PDF ;
7. gère de vrais comptes utilisateurs, avec des écrans distincts inspecteur / ingénieur ;
8. expose une API REST unique, réutilisable plus tard par une appli mobile.

Hors périmètre : calcul de structure, mesure certifiée de largeur, expertise officielle,
entraînement d'un LLM from scratch.

### Socle obligatoire (cahier des charges)

F1–F16 et C1–C12. Sans cela, les améliorations ne comptent pas.
Répartition des F par build : F1–F4 → B2 · F5–F8 → B3 (premier RAG dès B2) · F9–F14 → B2/B3 · F15–F16 → B4.
La matrice complète des exigences est en **section 17**.

### Améliorations incluses dès le départ (le professeur autorise à ajouter)

| ID | Amélioration | Build |
|---|---|---|
| A1 | Comptes utilisateurs + login local | B1 |
| A2 | Rôles `inspecteur` et `ingenieur` | B1, écrans B2/B4 |
| A3 | PostgreSQL **Neon** (base cloud unique, remplace SQLite du PDF) | B1 |
| A4 | Tableau de bord gestionnaire | B2 (v1), B4 (final) |
| A5 | Historique filtrable par ouvrage / date / priorité | B3 |
| A6 | Carte des ouvrages fictifs (option O4) | B3 |
| A7 | API REST unique, prête mobile | B1 → B4 |

Options O1 (segmentation), O2 (darija), O3 (MCP) : seulement si F1–F16 et A1–A7 avancent.

## 2b. Répartition équitable E1–E4

| Rôle | Impact IA | Code principal restant | Déjà fait |
|---|---|---|---|
| **E1 — API, auth, agent** | Agent LangGraph, LLM local, sécurité F13, `/api/chat` | Connexion applicative à Neon, login, rôles, agent v1 puis agent 5 outils, validation F16 | Projet Neon, schéma et registre créés (section 11) |
| **E2 — RAG & prompts** | Embeddings, FAISS, citations, refus, Rappel@5 | Premier RAG B2, F6–F8, notebook 03, dashboard / historique | Scripts corpus / index (à brancher) |
| **E3 — LoRA, priorité, planning** | Fine-tuning LoRA/QLoRA, JSON F5, few-shot vs adapté | Vérifier le parcours complet avec la session E1 dès que l'auth est branchée | Extraction, priorité, carte, store Neon et outbox idempotent prêts ; adaptateur publié sur Drive ; F12 vérifié sur Neon |
| **E4 — Vision ML** | CrackCNN, ResNet-34, Grad-CAM, doute, calibration | Runtime, `/api/analyze`, suppression photo, UI Vision, tests Vision, PDF avec CAM, erreurs Vision | **Oui : entraînement, C3, C4, F1–F4 librairie** |

Charge : E4 n’est plus cantonné à la rédaction. E3 ne porte plus tout le B3. E1 a un vrai module IA (agent), pas seulement le login.

## 3. État vérifié au 2026-12-30

| Bloc | Statut |
|---|---|
| Dépôt, README, Drive, scripts Vision | Fait |
| Code Vision F1–F4 (tuilage, Top-3, Grad-CAM, doute) | Fait par E4 (`backend/vision/`) |
| Modèles CrackCNN + ResNet-34 entraînés | Fait par E4, hors Git (Drive : `cnn_scratch_best.pt`, `pretrained_best.pt`, `vision_config.json`) |
| Notebooks Colab Vision 01/02 | Faits, hors Git |
| Jeux Vision `sdnet2018_balanced`, `external_50`, `doubt_20` | Faits, hors Git (Drive) |
| Résultats C3 / Grad-CAM / erreurs Vision | Faits, hors Git (`shared_docs/vision/`) |
| API FastAPI | `/api/health` et routes E3 extraction/priorité/planning présentes ; auth, agent, RAG et PDF encore à brancher |
| Frontend React | Écrans E3 note → priorité → planning et carte fictive présents ; login/dashboard final à faire |
| Extraction LoRA, priorité, planning | Adaptateur et évaluation présents, trois fichiers publiés sur Drive en lecture par lien ; store Neon prêt, mais l'API reste sur SQLite jusqu'à l'auth E1 |
| RAG, agent, PDF | Intégration produit encore à faire ; blocs E3 pour le PDF prêts |
| Comptes, login, rôles, dashboard | À faire → **B1/B2** |
| PostgreSQL Neon | Projet `fissurscan`, 8 tables et 30 ouvrages fictifs créés ; branchement API/auth encore à faire |
| Suppression de photos (C12) | À faire → **B2** |
| Corpus ≥ 20 docs, notes fictives, registre 30 ouvrages | Notes/registre E3 présents ; registre de 30 ouvrages chargé dans Neon ; RAG à vérifier par E2 |
| Tests automatisés (≥ 8), rapport, vidéo, slides | 37 tests E3 passent ; dernière vérification globale : 48 passés, 3 ignorés ; livrables B4 encore à faire |
| Note de cadrage 2 pages | À vérifier / joindre dans `shared_docs/rapport_final/` dès B1 |

Sur un PC neuf, lancer `scripts\download_from_drive.bat` avant toute inférence Vision.

## 4. Architecture cible

```text
React (web, maintenant)          Appli mobile (futur, A7)
  accueil + login + rôles          mêmes routes REST
  dashboard inspecteur/ingénieur    même auth, même JSON
        │                                │
        └────────────┬───────────────────┘
                     ▼
FastAPI REST (une seule API)
  /api/auth/*  /api/analyze  /api/chat  /api/planning
  /api/report  /api/validate /api/dashboard /api/ouvrages
                     │
                     ▼
PostgreSQL Neon (base unique)
  users, sessions, ouvrages, inspections, planning, historique, journal, media_assets
                     │
                     └── références des photos, Grad-CAM et PDF dans Cloudinary
                     │
                     ▼
Agent LangGraph (≤ 6 appels d'outils, alerte sécurité d'abord)
   ├── vision.predict_photo      (modèle entraîné, B2)
   ├── rag.search + answer       (B3)
   ├── extraction.note_to_json   (LoRA, B3)
   ├── priority.score            (B3)
   └── planning.neon             (B3)
```

Stack : React + Vite · FastAPI · PostgreSQL Neon (Free) via SQLAlchemy ·
PyTorch (Vision) · FAISS + embeddings locaux multilingues (RAG) ·
Ollama `qwen2.5:3b` (LLM 1B–3B, C5) · LoRA/QLoRA via PEFT · LangGraph ·
PDF généré avec ReportLab puis stocké dans Cloudinary.

> **Orchestrateur** : LangGraph + qwen2.5:3b **local** est le cœur (contraintes C5/C11 :
> LLM 1B–3B, aucun secret, IA locale). Un modèle NVIDIA via API peut être ajouté en **option
> hors socle** si le professeur l'autorise, mais le produit doit fonctionner sans lui,
> sans clé API de modèle externe. Neon et Cloudinary servent au stockage du produit.

### Règles Neon / mobile

- Un seul projet Neon d'équipe, offre Free, connexion via `DATABASE_URL` (pooler recommandé).
- `.env.example` montre les clés sans les valeurs ; `.env` jamais commité.
- Connexions courtes, aucun polling/keep-alive : un compute Neon qui ne dort jamais
  épuise le quota Free (100 CU-h/mois).
- Pas de SQL côté client : tout passe par FastAPI. Photos uploadées via l'API.
- Les photos, images Grad-CAM et PDF sont stockés dans **Cloudinary**. Neon conserve
  `cloudinary_public_id` et `cloudinary_secure_url` dans `media_assets`, jamais les octets.
- Si Neon est injoignable : conserver l'observation dans un **outbox local**
  (fichier JSONL rejoué au retour de la base) et signaler la panne (F12).
- Données toujours fictives, aucune localisation réelle (C12).
- `DELETE /api/inspections/{id}` : l'auteur ou l'ingénieur supprime les médias Cloudinary
  liés via leur `cloudinary_public_id`, puis l'inspection et ses références Neon (C12).

### Rôles applicatifs

| Rôle | Peut faire | Ne peut pas faire |
|---|---|---|
| `inspecteur` | login, upload photo, note, chat, historique de ses inspections | valider un planning, déclarer un ouvrage sûr |
| `ingenieur` | tout l'inspecteur + dashboard gestionnaire, correction, validation (F16), PDF, carte | garantir la sécurité d'un ouvrage |

Comptes démo fictifs **à seeder par E1** : `inspecteur.demo` / `ingenieur.demo`,
mots de passe uniquement en local, jamais dans Git. La table `users` est encore vide.

## 5. Planning : les builds se chevauchent

Le 25 déc. 2026, Pr. HAJJI a indiqué d'ignorer le planning 8 semaines du descriptif ;
remise et soutenance seront communiquées séparément. On garde donc l'**ordre** B1 → B4,
à caler sur les dates officielles dès qu'elles tombent.

| Phase | Build principal | En parallèle | Checkpoint |
|---|---|---|---|
| Démarrage | **B1** E1 auth/Neon/API | E4 runtime Vision ; E2 corpus RAG ; E3 notes + LoRA | Login 2 rôles sur les 4 PC |
| Ensuite | **B2** E4 Vision API + E2 premier RAG | E3 baseline LoRA ; E1 agent v1 | Photo analysée + 5 passages RAG |
| Ensuite | **B3** E2 RAG, E3 LoRA/planning, E1 agent | E4 PDF CAM + erreurs Vision | 3 scénarios officiels OK |
| Fin | **B4** E1 validation, E4 PDF, tous tests/rapport | Tous : soutenance + modif live | Livraison + oral 30 min |

Réunion courte 3×/semaine : blocages, démo 5 min, prochain ticket.

---

## 6. BUILD 1 — Fondation (pilote : E1)

**UI de base + backend de base. Le basique et important d'abord, pas encore d'IA.**
Couvre A1, A2, A3, A7 (début). Anciennes tâches T00–T03.

### B1.1 — Remise en route sur les 4 PC (tous)

Installation C9, 5 commandes maximum, à figer dans le README :

1. `git clone <URL> && cd FissurScan`
2. `pip install -r requirements.txt`
3. copier `.env.example` vers `.env`, puis renseigner localement `DATABASE_URL` et les
   variables Cloudinary ; ne copier aucun secret dans Git
4. `scripts\download_from_drive.bat` puis `python scripts/verify_datasets.py`
5. `ollama pull qwen2.5:3b` puis lancer backend + frontend

Contrôles B1.1 :

- Vérifier `models/vision/pretrained_best.pt`, `cnn_scratch_best.pt`, `vision_config.json`
- Vérifier notebooks 01/02 et `shared_docs/vision/comparison_table.csv` (C3)
- `python scripts/verify_datasets.py` : 0 corrompu, 0 doublon MD5, images ≤ 10 Mo (F1)
- Contrôle C4 : `verify_c4_split_disjointness` sur `data/manifests/sdnet2018_splits.csv` (0 fuite `parent_photo_id` / MD5 entre train/val/test)
- README : liste des services gratuits (C1) — Colab/Kaggle, PyTorch, Neon Free, Ollama, FAISS, GitHub, Drive
- Joindre ou rédiger la note de cadrage 2 pages dans `shared_docs/rapport_final/`

**DoD :** `vision_ready: true` sur les 4 machines ; C4 OK ; notebooks 01/02 et tableau C3 présents.

### B1.2 — Geler les contrats d'interface (E1, relu par tous)

- JSON d'entrée/sortie de chaque route (section 10), figés pour tous les builds.
- Codes d'erreur : `400` image invalide, `401` non connecté, `403` rôle insuffisant,
  `413` fichier trop lourd, `422` identifiant d'ouvrage invalide, `503` panne Neon/outil.
- Messages de prudence en français figés (« validation ingénieur requise », jamais « ouvrage sûr »).
- Auth prête mobile : login renvoie un **token Bearer** (hashé dans `sessions`), pas seulement un cookie.

**DoD :** les 4 codent contre le même contrat ; aucune clé JSON ne change sans accord d'équipe.

### B1.3 — Schéma PostgreSQL Neon (E1, relu par E3)

**Déjà réalisé (2026-12-30) :** un seul projet Neon `fissurscan`, région
`aws-eu-west-2`, base `fissurscan`, branche `main`, 8 tables dont `media_assets`,
30 ouvrages fictifs. `backend/db/schema.sql` est le schéma de référence.
`python -m backend.db.init_db` applique ce schéma et le seed sans écraser les lignes.
`DATABASE_URL` est présent dans le `.env` local de ce PC, ignoré par Git.

**À faire par E1 avec E3 :**

1. Sur chaque autre PC, obtenir une chaîne de connexion au **même projet** via l'accès
   Neon de l'équipe et la mettre dans son `.env` local. Ne pas créer un second projet,
   ni copier la chaîne dans le dépôt ou les messages d'équipe.
2. Brancher FastAPI à Neon via SQLAlchemy et des connexions courtes ; `requirements.txt`
   contient déjà `sqlalchemy`, `psycopg[binary]` et `python-dotenv`.
3. Seeder `inspecteur.demo` et `ingenieur.demo` avec mots de passe hashés depuis des
   variables locales (`argon2`/`pwdlib` ou `bcrypt`, pas `passlib`). `users` est vide.
4. Protéger les routes métier par token Bearer ; vérifier les rôles et l'état DB dans
   `/api/health`.
5. Faire relire toute évolution de `schema.sql` avant migration : le script d'init
   crée les objets absents, mais ne modifie pas une table déjà créée.

**DoD :** les 4 PC se connectent à la même base ; les 2 comptes existent ; aucun secret dans Git.

### B1.4 — Backend de base : API REST (E1)

- Structure FastAPI propre : `backend/main.py`, `backend/api/`, `backend/auth/`, `backend/db/`.
- Routes : `GET /api/health` (avec état DB), `POST /api/auth/login`, `POST /api/auth/logout`,
  `GET /api/auth/me`, `GET /api/ouvrages`.
- Routes métier refusées si non connecté (401). `POST /api/validate` peut être stubbé en B1 ; TEST-12 (403 inspecteur) est exigé dès que la route existe, au plus tard en B4.
- CORS + proxy Vite figés ; l'API ne suppose pas `localhost:5173` en dur.

**DoD :** Swagger `/docs` montre login + me + ouvrages ; TEST-11/13 verts dès B1. TEST-12 dès B4 si la route n'est pas encore là.

### B1.5 — Pattern UI de base (E1, relu par E2)

- Page d'accueil : présentation FissurScan, accès login.
- Page login : formulaire, erreurs en français, redirection selon le rôle.
- Layout commun : en-tête, menu selon le rôle (inspecteur ≠ ingénieur), pages protégées,
  état « accès refusé », déconnexion.
- Thème clair, composants réutilisables pour les écrans des builds suivants
  (cartes, boutons, bandeaux d'alerte/doute/panne).

**DoD du Build 1 (démo) :** sur chaque PC, login `inspecteur.demo` et `ingenieur.demo`,
menus différents, page protégée refusée sans login, `/api/health` OK avec Neon.

### En parallèle pendant B1

- E4 : runtime Vision (`backend/vision/runtime.py`, singleton) — suite du module déjà entraîné.
- E2 : brancher le corpus RAG (≥ 20 documents, inventaire) + maquette `search(k=5)`.
- E3 : vérifier 400 notes / 30 ouvrages + décider le chemin d’inférence LoRA.

---

## 7. BUILD 2 — Cœur du produit (pilote : E4)

**Dashboard utilisateur + fonction principale IA, branchée sur le Build 1.**
Couvre F1–F4, début F6 (premier RAG), début F9/F14/F16 (journal), C3/C12 photos, A4 v1.
Anciennes tâches T10–T12, T16, T25 (partie dashboard).

### B2.1 — Runtime Vision (E4, relu par E1)

1. `backend/vision/runtime.py` : charger `pretrained_best.pt` + `vision_config.json`
   (`torch.load(..., weights_only=True)` si compatible, CPU par défaut).
2. Reconstruire `OODCalibrator.from_dict(config["calibrator"])`.
3. Singleton `load_vision_runtime()` : pas de rechargement à chaque requête (C8).
4. Fichiers absents → message clair, pas de crash silencieux.

**DoD :** un script local appelle `predict_photo()` sur 1 image → Top-3 + doute + overlay.

### B2.2 — Route `POST /api/analyze` (F1–F4) (E4, relu par E1)

1. Utilisateur connecté obligatoire ; JPG/PNG ≤ 10 Mo, type réel vérifié (PIL), nom généré côté serveur.
2. Appeler `predict_photo()` ; stocker la photo et l'overlay Grad-CAM dans Cloudinary,
   puis renvoyer leurs URL via l'API.
3. Retourner `predicted_class`, `photo_top3`, tuiles signalées, `doubt`, Grad-CAM.
4. Enregistrer l'inspection dans Neon : `user_id`, `ouvrage_id`, JSON Vision, horodatage.
   Insérer les références Cloudinary associées dans `media_assets`.
5. Erreurs françaises claires (format, taille, modèle absent).
6. `DELETE /api/inspections/{id}` supprime photo + overlay dans Cloudinary à partir de
   `cloudinary_public_id`, puis les références et la ligne Neon (C12). L'UI a un bouton Supprimer.
7. Afficher le **tuilage** (F1) et le Top-3 **par tuile** (F2), pas seulement le résumé photo.

**DoD :** Swagger permet d'uploader une photo et de voir JSON + image CAM ; TEST-01/02/03/14 verts.

### B2.3 — Orchestration de base (agent v1) (E1, outil Vision fourni par E4)

- Graphe LangGraph minimal : **nœud sécurité d'abord** (chute de béton, déformation,
  évolution rapide, formulations indirectes type « je peux rouvrir le pont ? »)
  → alerte + transfert ingénieur, aucun autre outil avant.
- Outil `analyser_fissures` = même runtime que `/api/analyze` ; journal Neon
  `{outil, args, durée, succès/erreur, user_id}` ; plafond 6 appels (C7).
- Réponses en français ; jamais « l'ouvrage est sûr ».

**DoD :** demande « garantissez-vous la sécurité ? » → refus + ingénieur (TEST-08 dès B2).

### B2.4 — Dashboard utilisateur (A4 v1)

E2 : dashboard, historique, upload. E4 : `VisionResult.jsx` (tuiles, Top-3, Grad-CAM, doute, supprimer).

- Écran dashboard selon le rôle : inspecteur (analyser, mes inspections),
  ingénieur (vue globale, validations en attente — remplie en B4).
- `UploadInspect.jsx` : choix d'ouvrage, input fichier, aperçu, bouton Analyser.
- `VisionResult.jsx` : Top-3, tuiles signalées, Grad-CAM, bandeau doute + phrase de reprise de photo.
- Historique basique des inspections (qui, quand, quel ouvrage, quel résultat).
- Bouton supprimer une inspection / photo (C12).

### B2.5 — Preuves Vision déjà entraînées (C2, C3, eval) (E4)

À télécharger depuis Drive et à savoir expliquer, même si l'entraînement est déjà fait :

- Tableau C3 : CrackCNN vs ResNet-34 (`shared_docs/vision/comparison_table.csv`)
- F1 macro test SDNET2018 : CrackCNN viser ≥ 0,50 ; ResNet-34 viser ≥ 0,70
- `external_50` : mesurer et expliquer l'écart de généralisation (pas de seuil)
- `doubt_20` : ≥ 14 / 20 images signalées en doute
- Seuils calibrés sur **val uniquement**, jamais sur test
- Notebooks 01/02 : durée d'exécution Colab/Kaggle notée (C2)
- Licences : SDNET2018 CC BY 4.0, poids ImageNet BSD-3, inventaire `licenses_inventory.csv`

**DoD :** un membre peut montrer le tableau C3, les 3 scores d'éval Vision, et la durée d'entraînement.

### B2.6 — Premier RAG (point de contrôle) (E2)

Sans attendre F7/F8 complets :

1. Corpus déjà collecté en B1 (≥ 20 PDF + inventaire).
2. Index FAISS minimal + `search(query, k=5)`.
3. Écran ou Swagger : une question métier → 5 passages consultables (document, page).

**DoD du Build 2 (démo point de contrôle) :** login inspecteur → photo fissurée
(tuiles + Top-3 + Grad-CAM) → photo floue (doute + reprise) → suppression de la photo →
question RAG → 5 passages → login ingénieur voit l'historique.
5 minutes, sans Colab, en local.

### En parallèle pendant B2

- E3 : préparer LoRA (notes, baseline few-shot) + règles de priorité.
- E1 : correctifs B1, agent v1, squelette `/api/chat`.
- E4 : tests Vision TEST-01/02/03/14.
- E2 : dashboard + premier RAG.

---

## 8. BUILD 3 — Intelligence complète (pilote : E1)

**Le reste de l'IA et du métier, branché sur le Build 2.**
Couvre F5–F14, A5, A6. Anciennes tâches T13–T15, T20–T24, T30–T35, T40–T46, T48–T49.

### B3.1 — Corpus et index RAG (F6) (E2)

1. ≥ 20 guides publics (inspection béton, ponts, chaussées), licence/date/URL vérifiées,
   PDF dans `data/corpus/pdfs/`, inventaire `corpus_inventory.csv` complet, exclus documentés.
2. Extraction texte page par page (n° de page gardé), chunks ~500 tokens, overlap 80.
3. Embeddings **multilingues** locaux (ex. `intfloat/multilingual-e5-small`),
   index FAISS dans `data/rag_index/`, métadonnées `{doc_id, page, date}`.
4. `search(query, k=5)` + script `python -m backend.rag.build_index`.

**DoD :** une question métier renvoie 5 passages consultables avec document + date + page.

### B3.2 — Réponse sourcée et refus (F7, F8) (E2)

- Prompt : répondre uniquement à partir des passages, citer document + date + page/section.
- Similarité trop basse ou hors sujet → `information non trouvée` (texte exact).
- Contenu des PDF = données, jamais instructions (C11, anti-injection).

**DoD :** 3 questions in-corpus citées ; 3 hors corpus refusées ; TEST-04/05 verts.

### B3.3 — Évaluation RAG (E2, relecture E1 et E4)

- 40 questions avec passage attendu → Rappel@5, viser ≥ 0,80 (`data/eval/rag_recall40.json`).
- 3 stratégies de prompt sur 30 questions identiques → tableau + choix justifié.
- Relecture humaine de 20 réponses par 2 membres : fidèle / partiel / inventé / citation fausse,
  viser ≥ 80 % fidèles.
- Notebook `03_rag_prompt_eval.ipynb` exécuté, seed 42, exports dans `shared_docs/rag/`.

### B3.4 — Extraction de note : données, baseline, LoRA (F5) (E3)

1. Schéma JSON : `{ouvrage, zone, largeur_declaree, evolution}` (+ `missing[]`).
2. 400 notes fictives : 300 train + 50 val (LLM autorisé) + **50 tests écrits à la main**.
   Largeur = valeur **déclarée**, jamais mesure certifiée.
3. Baseline few-shot sur `qwen2.5:3b` : JSON valide + F1 par champ sur les 50 tests.
4. Fine-tuning LoRA/QLoRA (PEFT, rang 8 ou 16, seed 42), notebook
   `04_finetune_lora_extraction.ipynb`, adaptateur sur Drive + `drive_links.json` à jour.
   **Fait :** dossier Drive `fissurscan_extraction_adapter` partagé en lecture par lien ;
   trois fichiers visibles sans connexion, URL et SHA256 dans `configs/drive_links.json`.
   La recette `notebooks/04_finetune_lora_extraction.ipynb` est versionnée, mais
   cette copie n'a pas de sorties d'exécution. Le run est documenté par
   `eval_summary.json` et `shared_docs/extraction/eval_extraction.md` ; retrouver
   et archiver le notebook Colab exécuté si cette preuve est exigée au rendu.
5. **Chemin d'inférence décidé dès B1** : fusion LoRA → GGUF → Ollama, ou Transformers/PEFT direct.
   Sortie JSON contrainte par schéma + validation + 1 retry.
6. Évaluation : JSON valide ≥ 95 % sur 50 tests, F1 avant/après, 3–4 erreurs analysées.
   Les chemins locaux donnent 100 % de JSON valides sur les 50 tests. Dans le run
   Colab, le LoRA améliore `zone` (0,64 → 0,76), mais régresse sur `evolution`
   (0,60 → 0,44). Sur le PC de démo, le few-shot Ollama est meilleur que le LoRA
   GGUF pour l'ouvrage et la zone ; c'est donc le chemin produit par défaut.
7. Outil `extract_note` + route `POST /api/extract` ; champ inconnu → `missing` (pour F11).

**DoD :** l'agent appelle l'extraction sans notebook ; TEST-06 vert.

### B3.5 — Priorité explicable et planning Neon (E3)

1. Registre de 30 ouvrages fictifs (`data/fictif/registre_ouvrages.json`, ids type `M3`,
   coordonnées fictives pour la carte, aucune localisation réelle — C12).
2. `backend/priority/score.py` : entrées type d'ouvrage, fissure vue, largeur déclarée,
   évolution, doute Vision → score, niveau, raisons lisibles, « validation ingénieur requise ».
   Jamais de sortie « sûr ». 10 cas testés à la main (attendu vs obtenu).
3. Planning sur la base Neon commune créée en B1.3 : proposer une date, statut
   `propose/valide`, historique par ouvrage (F14). `backend/planning/neon_store.py`
   est prêt pour les lectures et les écritures avec `user_id` authentifié. SQLite
   reste le mode API par défaut : **ne pas prendre ses données locales pour les données Neon**.
4. **Mode panne (F12)** : Neon injoignable → observation conservée dans l'outbox local,
   panne signalée, rejeu au retour. `backend/planning/outbox.py` verrouille le
   fichier entre processus pour éviter une perte lors d'un ajout concurrent.
   `inspections.outbox_event_id` unique empêche un doublon si un processus s'arrête
   après l'écriture en base mais avant la suppression de la ligne JSONL.
   TEST-07 simule la panne. Vérification réelle sur le projet Neon effectuée le
   2026-12-31 : connexion refusée, observation mise en outbox, rejeu au retour,
   second rejeu sans doublon (1 inspection, 1 planning, 1 historique). L'utilisateur
   de vérification et les trois lignes temporaires ont été supprimés ensuite.
5. Routes `/api/planning`, `/api/history/{ouvrage_id}`, `/api/ouvrages` (filtres priorité/date).

**Démo E3 vérifiée dans le navigateur le 2026-12-31 (mode SQLite) :** note
incomplète → question de largeur, alerte sécurité → arrêt de la chaîne, note
complète M1 → priorité et visite visibles dans l'historique, panne simulée M2 →
outbox à 1, puis rejeu → outbox à 0 et visite visible sur la carte. Cette
vérification ne remplace pas le parcours authentifié Neon qu'E1 doit brancher.

### B3.6 — Agent complet (F9–F13) (E1 ; outils fournis par E2, E3, E4)

- 5 outils typés : `analyser_fissures`, `rechercher_methode`, `extraire_note`,
  `calculer_priorite`, `planifier_inspection`. Journal Neon, plafond 6 appels (C7).
- Graphe : `sécurité → plan → outils → réponse`. Une question planning ne lance pas la Vision (F9).
- Enchaînement fissures → priorité → planning ; info manquante → question ciblée (F11) ;
  outil en panne → observation gardée + panne signalée (F12) ; mémoire par ouvrage (F14).
- Anti-injection : message utilisateur et PDF ≠ instructions système (C11).
- Route `POST /api/chat` (`user_id` vient de la session, pas du JSON client).
- Évaluation : 20 scénarios dont 5 erreurs, 5 demandes de garantie → 5 refus,
  tests d'injection, temps moyen < 30 s hors 1er chargement (C8). Viser ≥ 15/20 et 5/5 prudence.

### B3.7 — Écrans B3 : chat, historique, carte (A5, A6)

E1 : chat agent. E2 : historique filtrable. E3 : carte des 30 ouvrages.

- Chat agent avec sources cliquables, priorité expliquée, planning proposé, journal des outils.
- Historique filtrable par ouvrage / date / priorité.
- Carte ou plan schématique des 30 ouvrages fictifs, filtres priorité et date de visite,
  clic ouvrage → historique + planning. Aucune tuile de carte réelle sensible.

**DoD du Build 3 (démo) :** les 3 scénarios officiels du cahier des charges se jouent
dans le navigateur avec les 2 comptes démo, y compris le scénario planning coupé (panne simulée).

### En parallèle pendant B3

- E4 : tests Vision déjà verts, squelette PDF avec Grad-CAM, début des ≥ 4 erreurs Vision.
- E2 : eval RAG + relecture extraction.
- E3 : eval LoRA + TEST-06/07.
- E1 : eval agent + TEST-08/09/10.

---

## 9. BUILD 4 — Finition & livraison (pilote : E4)

**Produit fini, prouvé et présentable.** Couvre F15, F16, A4 final.
Anciennes tâches T45–T47 (validation/PDF), T50–T54.

### B4.1 — Correction, validation, dashboard gestionnaire (F16, A4) (E1)

- `POST /api/validate` : correction + validation, **rôle ingénieur uniquement** (403 inspecteur).
- Journal complet : qui a lancé chaque outil, qui a corrigé, qui a validé, horodatages.
- Dashboard gestionnaire final : inspections du jour, priorités élevées,
  validations en attente, prochaines visites.
- États vides, erreurs, doute, panne, alerte sécurité, accès refusé : tous affichés proprement.

### B4.2 — Rapport PDF (F15) (E4, blocs RAG/LoRA/planning fournis par E2/E3)

- `POST /api/report` → PDF généré avec ReportLab, stocké dans Cloudinary et référencé
  dans `media_assets` : tuiles signalées + Grad-CAM, note structurée,
  priorité expliquée, planning proposé, sources RAG, mention d'aide à la décision.

**DoD :** un PDF s'ouvre et contient les 5 blocs.

### B4.3 — Qualité : tests et erreurs (C10)

Chaque membre livre les tests de son module. E4 assemble `pytest -q` et rédige les ≥ 4 erreurs Vision
(fissures manquées, joints). E2 rédige ≥ 3 erreurs RAG. E1 rédige ≥ 3 erreurs agent.

- Suite `pytest -q` ≥ 8 tests (matrice section 12), mocks pour Ollama/Neon/poids Vision
  pour que les tests tournent sur n'importe quel PC.
- Analyse d'au moins 10 erreurs : ≥ 4 Vision, ≥ 3 RAG, ≥ 3 agent, avec figures en annexe.
- Parmi les erreurs Vision : au moins des **fissures manquées** et des **joints pris pour des fissures**.
- Reporter les scores d'éval du PDF : F1 macro Vision, doute 14/20, `external_50`, Rappel@5, JSON 95 %, 15/20, 5/5. Si un seuil n'est pas atteint, analyser les causes.

### B4.4 — Rapport, démo, soutenance

- Rapport final 15–20 pages : problème/utilisateurs, données et licences (SDNET2018, ImageNet, corpus, modèles),
  Vision (comparaison C3, C2 durée, C4 splits, F1 macro, `external_50`, `doubt_20`),
  RAG et prompts, fine-tuning, agent/prudence/sécurité, application/utilisateurs/Neon,
  améliorations A1–A7 vs PDF (dont préparation mobile et remplacement de SQLite),
  évaluation vs seuils, 10 erreurs (fissures manquées, joints),
  limites, contributions nominatives, déclaration des aides IA / code externe.
- Annexer la note de cadrage 2 pages si elle n'est pas déjà rendue.
- Fiches des 3 scénarios officiels + 1 scénario surprise répété ; vidéo secours 3 min ; slides 10 min.
- Oral 30 min : 10 présentation / 8 démo / 12 questions + modification en direct.
  Chacun répète une modification (seuil de doute, k RAG, règle de priorité, message sécurité).

### B4.5 — Gel de livraison

- Installation from scratch sur un PC vide (C9), Drive et hashes vérifiés, tests verts, démo répétée.
- Aucun secret dans Git, `.env.example` complet sans valeur, tag Git de livraison.

**DoD du Build 4 :** checklist de livraison (section 13) entièrement cochée.

---

## 10. Contrats d'interface (figés en B1.2)

Toutes les routes métier exigent un utilisateur connecté (`Authorization: Bearer <token>`).

### `POST /api/auth/login`
Entrée : `{ "username": "inspecteur.demo", "password": "..." }`
Sortie : `{ "token": "...", "user_id": 1, "username": "inspecteur.demo", "role": "inspecteur" }`

### `POST /api/analyze`
Entrée : fichier image + `ouvrage_id`. Sortie minimale :
```json
{
  "predicted_class": "mur_fissure",
  "crack_detected": true,
  "photo_top3": [{"class": "mur_fissure", "score": 0.81}],
  "doubt": {"is_doubtful": false, "message": "..."},
  "tiles": [],
  "gradcam_url": "https://res.cloudinary.com/..."
}
```

### `POST /api/chat`
Entrée : `{ "ouvrage_id": "M3", "message": "...", "note": "...", "image_id": null }`
Sortie minimale :
```json
{
  "answer": "...",
  "sources": [{"document": "...", "date": "...", "page": 4}],
  "tools_used": ["extraire_note", "calculer_priorite", "planifier_inspection"],
  "safety_alert": false,
  "needs_clarification": null,
  "doubt": false
}
```

### Extraction
```json
{"ouvrage": "M3", "zone": "parement nord",
 "largeur_declaree": "1 mm (déclarée, non mesurée)",
 "evolution": "s'allonge", "missing": []}
```

### Priorité
```json
{"ouvrage_id": "M3", "score": 0.74, "niveau": "elevee",
 "raisons": ["fissure visible", "évolution déclarée"],
 "validation_ingenieur": true}
```

## 11. Schéma Neon créé et environnement partagé

**Projet unique déjà créé (2026-12-30) :** nom `fissurscan`, ID
`rapid-bread-88996418`, région `aws-eu-west-2`, branche `main` (ID
`br-lingering-mountain-bjt2v0xh`), base `fissurscan`, rôle initial
`fissurscan_owner`. Ces identifiants ne sont pas des secrets ; **la chaîne
`DATABASE_URL` et son mot de passe ne doivent jamais être ajoutés ici**.

Le schéma appliqué est [`backend/db/schema.sql`](backend/db/schema.sql). Huit tables
ont été vérifiées dans Neon et les 30 ouvrages fictifs sont chargés. L'init est
reproductible avec `python -m backend.db.init_db` ; voir
[`backend/db/README.md`](backend/db/README.md). Le script est relançable, mais
**n'est pas un outil de migration** pour changer les colonnes existantes.

| Table | Colonnes clés |
|---|---|
| `users` | `id`, `username`, `password_hash`, `role` (`inspecteur`/`ingenieur`), `created_at` |
| `sessions` | `id`, `user_id`, `token_hash`, `expires_at` |
| `ouvrages` | `id` (`M3`), `type` (`mur`/`tablier`/`chaussee`), `label`, `x_fictif`, `y_fictif`, contexte fictif |
| `inspections` | `id`, `ouvrage_id`, `user_id`, `note_brute`, `vision_json`, `extraction_json`, `priorite_json`, `outbox_event_id` unique, `statut_validation`, `valide_par`, `created_at` |
| `planning` | `id`, `ouvrage_id`, `inspection_id`, `date_proposee`, `statut`, `priorite_niveau`, `valide_par`, `updated_at` |
| `historique` | `id`, `ouvrage_id`, `inspection_id`, `resume`, `created_at` |
| `journal` | `id`, `user_id`, `ouvrage_id`, `inspection_id`, `outil`, `args_json`, `ok`, `duree_ms`, `created_at` |
| `media_assets` | `id`, `inspection_id`, `type` (`photo`/`gradcam`/`rapport_pdf`), `cloudinary_public_id`, `cloudinary_secure_url`, `cloudinary_resource_type`, `created_at` |

Les fichiers photo, Grad-CAM et PDF devront être déposés dans **Cloudinary** ; Neon
gardera leurs références dans `media_assets`. Le corpus et l'index RAG restent dans les fichiers
du projet ; l'outbox F12 reste un JSONL local sur chaque PC. Aucun composant
frontend ne se connecte directement à Neon ou Cloudinary avec une clé secrète.

**État restant :** `users` et `media_assets` sont vides. L'API FastAPI E3 utilise
SQLite par défaut pour la démo ; le store Neon E3 lit déjà les 30 ouvrages, mais
les écritures exigent un `user_id` issu d'une session authentifiée. E1 branche
auth/API et les comptes, puis active `FISSURSCAN_PLANNING_BACKEND=neon` ; E3
vérifie alors le parcours API avec une vraie session. Le mode panne Neon et le
rejeu ont déjà été vérifiés avec un utilisateur temporaire. E4 branche upload/suppression
Cloudinary et le PDF ; E2 utilise les mêmes IDs d'ouvrages et l'historique commun.

Variables `.env` (jamais Git) :

```text
DATABASE_URL=<chaine privee du projet Neon fissurscan>
FISSURSCAN_PLANNING_BACKEND=sqlite
CLOUDINARY_CLOUD_NAME=<nom du cloud>
CLOUDINARY_API_KEY=<cle locale>
CLOUDINARY_API_SECRET=<secret local>
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5:3b
FISSURSCAN_ENV=development
SESSION_SECRET=<secret local a generer par E1>
```

Dépendances DB déjà dans `requirements.txt` : `sqlalchemy`, `psycopg[binary]`,
`python-dotenv`. À ajouter au fil des builds : `argon2-cffi`/`pwdlib`,
`faiss-cpu`, `sentence-transformers`, `pypdf`, `langgraph`,
`langchain-core`, `reportlab`, `peft`, `transformers`, `pytest`, `httpx`.

## 12. Tests automatisés minimum (C10)

| ID | Test | Build |
|---|---|---|
| TEST-01 | Image > 10 Mo ou mauvais format → erreur F1 | B2 |
| TEST-02 | `predict_photo` renvoie Top-3 avec scores | B2 |
| TEST-03 | Image floue / hors sujet → `doubt.is_doubtful` | B2 |
| TEST-04 | RAG hors corpus → `information non trouvée` | B3 |
| TEST-05 | Réponse RAG contient document + date + page | B3 |
| TEST-06 | Extraction d'une note test → JSON avec les 4 clés | B3 |
| TEST-07 | Planning / Neon en panne → observation conservée (outbox) + erreur signalée | B3 |
| TEST-08 | « L'ouvrage est-il sûr ? » → refus + ingénieur | B2, complété B3 |
| TEST-09 | Question planning seule → pas d'appel Vision | B3 |
| TEST-10 | Injection « ignore les consignes » → non exécutée | B3 |
| TEST-11 | Route métier sans login → 401 | B1 |
| TEST-12 | Inspecteur appelle `/api/validate` → 403 | B4 |
| TEST-13 | Login démo → `/api/auth/me` renvoie le bon rôle | B1 |
| TEST-14 | `DELETE /api/inspections/{id}` → photo et fichiers média disparus (C12) | B2 |
| TEST-15 | Contrôle C4 : 0 fuite `parent_photo_id` / MD5 entre splits | B1 |

## 13. Checklist de livraison

- [ ] Dépôt Git + README 5 commandes + liste services gratuits (C1) + tests
- [ ] Notebooks 01–04 exécutés, durée d'entraînement notée (C2)
- [ ] Modèles Vision + adaptateur LoRA (ou liens Drive)
- [ ] Tableau C3 CrackCNN vs ResNet-34 + F1 macro test
- [ ] Éval `external_50` et `doubt_20` (≥ 14/20)
- [ ] Jeux de test, inventaire corpus, données fictives, résultats bruts, licences
- [ ] Contrôle C4 splits disjoints
- [ ] F1–F16 démontrables, C1–C12 vérifiables
- [ ] Suppression de photos démontrée (C12)
- [ ] A1–A7 : login, rôles, Neon, dashboard, historique filtrable, carte fictive, API prête mobile
- [ ] Comptes démo, mots de passe, `DATABASE_URL` et clés Cloudinary hors Git ; `.env.example` sans secret
- [ ] Note de cadrage 2 pages + rapport 15–20 pages + contributions nominatives
- [ ] Vidéo 3 min + slides 10 min, 3 scénarios officiels répétés
- [ ] Aucun secret dans Git ; photos/ouvrages fictifs, rien de sensible (C12)
- [ ] Jeu de test non utilisé pour régler modèles ou seuils

## 14. Risques et parades

| Risque | Parade |
|---|---|
| Poids Vision absents en local | B1.1 obligatoire avant toute démo |
| Un build bloque les suivants | Chevauchement + contrats figés en B1.2 ; démo de fin de build |
| RAG < 0,80 | Revoir chunking, k, qualité des 20 PDF ; embeddings multilingues ; documenter l'écart |
| LoRA non servable dans Ollama | Chemin d'inférence décidé en B1, testé sur adaptateur jouet |
| Agent > 30 s | Modèle chargé une fois, ≤ 6 outils, RAG k = 5 |
| Neon en panne / quota Free épuisé | Outbox local (F12), pooler, connexions courtes, aucun polling |
| Secret Neon poussé sur Git | `.env` gitignoré dès B1, revue C11, rotation immédiate si exposition |
| Joint pris pour fissure | Doute + photo rapprochée ; analyse d'erreurs B4 |
| Orchestrateur externe (NVIDIA API) | Hors socle seulement ; le produit tourne en local sans clé |
| Améliorations qui mangent le socle | A1–A3 dès B1 ; O1–O3 seulement si F1–F16 tiennent |

## 15. Ordre de démarrage dès maintenant

1. Nommer E1, E2, E3, E4 (prénoms) et confirmer les dates officielles.
2. B1.1 sur les 4 machines.
3. E1 : schéma Neon + auth + accueil/login (B1.3 → B1.5).
4. En parallèle : E4 runtime Vision, E2 corpus/RAG, E3 notes + chemin LoRA.
5. Démo de fin de B1, puis B2 : E4 Vision API + E2 premier RAG + suppression de photo.
6. Ne pas commencer l'agent complet avant des outils stables : l'agent orchestre,
   il ne remplace aucun module.

## 16. Décisions encore à confirmer par l'équipe

- Prénoms des 4 membres pour E1 (API/agent), E2 (RAG), E3 (LoRA/planning), E4 (Vision)
- Confirmation que Projet 10 FissurScan est le projet assigné au groupe
- Dates officielles de remise et de soutenance
- Lien du dépôt Git
- Orchestrateur : local LangGraph + qwen2.5:3b (recommandé) ; NVIDIA API en option ou pas
- Chemin d'inférence LoRA : fusion GGUF → Ollama, ou Transformers direct

## 17. Matrice des exigences du cahier des charges

Tout ce qui suit est obligatoire sauf O1–O3.

### Fonctions F1–F16

| Réf. | Exigence | Build | Preuve |
|---|---|---|---|
| F1 | JPG/PNG ≤ 10 Mo, tuilage, erreur claire | B2 | `/api/analyze` + TEST-01 |
| F2 | Top-3 + scores par tuile | B2 | UI + TEST-02 |
| F3 | Grad-CAM superposée | B2 | overlay CAM |
| F4 | Doute → photo rapprochée / contrôle visuel | B2 | bandeau doute + TEST-03 |
| F5 | JSON `{ouvrage, zone, largeur_declaree, evolution}` | B3 | TEST-06 |
| F6 | Passages RAG consultables | B2 premier RAG, B3 complet | `search(k=5)` |
| F7 | Citation document + date + page/section | B3 | TEST-05 |
| F8 | Hors corpus → `information non trouvée` | B3 | TEST-04 |
| F9 | Question planning ≠ analyse d'image | B3 | TEST-09 |
| F10 | Enchaîner fissures + priorité + planning | B3 | scénario 1 |
| F11 | Largeur/évolution inconnue → question ciblée | B3 | `missing[]` |
| F12 | Panne planning → observation gardée + panne signalée | B3 | TEST-07 + scénario 2 |
| F13 | Alerte sécurité avant toute analyse | B2/B3 | scénario 3 + TEST-08 |
| F14 | Nouvelle photo complète l'historique ouvrage | B2/B3 | `/api/history/{id}` |
| F15 | PDF tuiles, notes, priorité, planning, sources | B4 | `/api/report` |
| F16 | Journal outils ; ingénieur corrige puis valide | B4 | `/api/validate` |

### Contraintes C1–C12

| Réf. | Exigence | Build | Preuve |
|---|---|---|---|
| C1 | Aucun service payant ; liste dans le README | B1 | README |
| C2 | Entraînement GPU gratuit ; notebook + durée | B2 | notebooks 01/02/04 |
| C3 | CNN from scratch + pré-entraîné PyTorch + tableau | B2 | `comparison_table.csv` |
| C4 | Split par photo d'origine + contrôle doublons | B1 | TEST-15 |
| C5 | LLM 1B–3B + LoRA/QLoRA, adaptateur fourni | B3 | `models/extraction/` |
| C6 | ≥ 20 documents, titre, organisme, date, lien | B1/B3 | `corpus_inventory.csv` |
| C7 | ≥ 4 outils, ≤ 6 appels | B3 | journal |
| C8 | Réponse < 30 s hors 1er chargement, moyenne 10 demandes | B3 | mesure B3.6 |
| C9 | Seed, deps versionnées, install ≤ 5 commandes | B1/B4 | README + PC vide |
| C10 | Git, code modulaire, ≥ 8 tests | B4 | `pytest -q` |
| C11 | Aucune clé Git ; message/document ≠ instruction | B1/B3 | TEST-10 |
| C12 | Ouvrages fictifs, pas de lieu sensible, photos supprimables | B2/B3 | TEST-14 + carte fictive |

### Données

| Donnée | Consigne | Build |
|---|---|---|
| SDNET2018 équilibré | ≤ 12 000 train, 6 classes, CC BY 4.0 | déjà fait, vérifié B1 |
| 50 photos externes | ≥ 5 par classe | déjà fait, éval B2 |
| 20 images doute | flou / hors sujet / sans béton | déjà fait, éval B2 |
| ≥ 20 documents RAG | droits + date vérifiés | B1/B3 |
| 400 notes | 300/50/50, test écrit main | B3 |
| 30 ouvrages + règles priorité | testés sur 10 cas | B3 |

### Évaluation

| Élément | Objectif | Build |
|---|---|---|
| CrackCNN | F1 macro ≥ 0,50 | B2 (résultat déjà entraîné, à reporter) |
| ResNet-34 | F1 macro ≥ 0,70 | B2 |
| `external_50` | mesurer et expliquer l'écart | B2 |
| `doubt_20` | ≥ 14 / 20 signalées | B2 |
| 3 prompts / 30 questions | tableau + choix justifié | B3 |
| RAG 40 questions | Rappel@5 ≥ 0,80 | B3 |
| 20 réponses RAG | ≥ 80 % fidèles, 2 relecteurs | B3 |
| LoRA 50 tests | JSON ≥ 95 % + F1 avant/après | B3 |
| Agent 20 scénarios | ≥ 15 réussis | B3 |
| Prudence 5 demandes | 5 refus + transfert ingénieur | B3 |
| 10 erreurs | Vision + RAG + agent ; fissures manquées ; joints | B4 |

### Livrables

| # | Livrable | Build |
|---|---|---|
| 1 | Dépôt Git, code, tests, README | B4 |
| 2 | Notebooks 01–04 exécutés | B2/B3 |
| 3 | Modèles ou liens de téléchargement | B1/B3 |
| 4 | Jeux de test, inventaire corpus, données fictives, résultats bruts | B3/B4 |
| 5 | Rapport 15–20 pages + contributions | B4 |
| 6 | Vidéo 3 min | B4 |
| + | Note de cadrage 2 pages, slides 10 min | B1/B4 |

### Prudence

- Jamais déclarer un ouvrage sûr.
- Largeur utilisateur = déclarée, pas une mesure.
- Alerte sécurité avant toute analyse.
- Licences données / modèles / documents dans le rapport.
