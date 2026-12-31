# `backend/planning/`

Module **Planning** (F12, F14) :

- `store.py` : liste des 30 ouvrages fictifs (carte, coordonnées `x_fictif`/`y_fictif`),
  historique par ouvrage, proposition de date, outbox local si la base est injoignable.
- `repository.py` sélectionne SQLite (par défaut) ou Neon via
  `FISSURSCAN_PLANNING_BACKEND=neon` dans `.env`.
- `neon_store.py` lit les 30 ouvrages et le planning commun ; une écriture exige
  `user_id` provenant de la session E1. Sans session, elle renvoie 401 et n'ajoute
  rien à l'outbox. Ne pas envoyer `user_id` depuis le JSON client.
- SQLite reste actif pour la démo tant que l'authentification E1 n'est pas branchée.
- TEST-07 : panne simulée → observation conservée + erreur signalée.
- Panne réseau réelle vérifiée sur Neon : outbox conservée, rejeu après reconnexion,
  second rejeu sans doublon ; utilisateur et données de vérification supprimés.
- Une ligne d'outbox illisible reste comptée comme en attente, n'est pas supprimée au rejeu et est signalée dans l'interface pour vérification manuelle.
- `outbox.py` verrouille le JSONL entre processus pendant l'ajout et le rejeu ;
  le fichier est remplacé atomiquement après le rejeu pour préserver les nouvelles
  observations arrivant en parallèle.
- Chaque observation reçoit `outbox_event_id`. L'ID est enregistré dans la base
  avec une contrainte d'unicité ; un rejeu après un arrêt du processus retrouve
  l'inspection existante et ne crée pas une seconde visite.

Outil agent : `planifier_inspection`.

Après le branchement de l'authentification, E1 transmet l'ID de session à
`planifier_inspection(..., user_id=current_user.id)` ou à
`run_inspection_chain(..., user_id=current_user.id)`, puis active Neon dans `.env`.
L'outbox local conserve cet ID pour permettre le rejeu après une panne.
La route `POST /api/planning/replay` refuse actuellement les appels en mode Neon
avec 401 : E1 doit la protéger par session avant d'y autoriser le rejeu. Les
routes d'écriture `/api/inspect` et `/api/planning/observations` doivent aussi
recevoir l'ID de la session côté serveur, jamais depuis le JSON client.

Routes branchées : `GET /api/ouvrages`, `GET /api/planning`, `GET /api/history/{ouvrage_id}`, `POST /api/planning/observations`, `GET /api/planning/outbox`, `POST /api/planning/replay`, `POST /api/inspect`. L'écran carte est `frontend/src/components/PlanningBoard.jsx`. La chaîne note → JSON → priorité → planning est `frontend/src/components/NoteChain.jsx`.
