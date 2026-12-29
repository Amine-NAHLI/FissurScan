# `backend/planning/`

Module **Planning** (F12, F14) :

- `store.py` : liste des 30 ouvrages fictifs (carte, coordonnées `x_fictif`/`y_fictif`),
  historique par ouvrage, proposition de date, outbox local si la base est injoignable.
- SQLite actuel : `data/planning/fissurscan.db` (Neon sera branché avec E1 / B1).
- TEST-07 : panne simulée → observation conservée + erreur signalée.

Outil agent : `planifier_inspection`.

Routes branchées : `GET /api/ouvrages`, `GET /api/planning`, `GET /api/history/{ouvrage_id}`, `POST /api/planning/observations`. L'écran carte est `frontend/src/components/PlanningBoard.jsx`.
