# Dossier `data/planning/`

Base de données locale **SQLite** (`fissurscan.db`) utilisée par le module `backend/planning/` pour enregistrer les 30 ouvrages fictifs, l'historique des inspections (**F14**), le planning des visites et la gestion des pannes via `outbox_pending.jsonl` (**F12**).

### Initialiser / vérifier (portable tout PC)
* Windows : `data\planning\init_planning_db.bat` (ou `--check` / `--reset`)
* Linux/macOS : `bash data/planning/init_planning_db.sh` (ou `--check` / `--reset`)
