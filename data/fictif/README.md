# Dossier `data/fictif/`

Données **100 % fictives** utilisées par les modules **Extraction (F5, C5)**, **Priorité** et **Planning (C12)** :
* `registre_ouvrages.json` : registre de **30 ouvrages fictifs** (`M1–M10`, `T1–T10`, `C1–C10`, coordonnées schématiques `x_fictif`/`y_fictif`, aucune localisation réelle sensible — **C12**).
* `priority_rules_and_cases.json` : règles de priorité pédagogiques + **10 cas de test** (attendu vs obtenu).
* `notes_inspection/` : **400 notes d'inspection fictives** (`train_300.jsonl`, `val_50.jsonl`, `test_50.jsonl` écrites et annotées à la main, `manifest.json`).

### Générer / vérifier (portable tout PC)
* Windows : `data\fictif\build_fictif_data.bat` (ou `--check`)
* Linux/macOS : `bash data/fictif/build_fictif_data.sh` (ou `--check`)
