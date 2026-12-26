# Dossier `data/processed/`

Ce dossier recevra les **données d'entraînement et d'évaluation du modèle de Vision** lorsque vous lancez `scripts\download_from_drive.bat` :
* `sdnet2018_balanced/` : 12 132 images `256×256` réparties sur les 6 classes (`train`, `val`, `test` sans fuite par photo d'origine — Contrainte **C4**).
* `external_50/` : 50 photos pleine résolution sur les 6 classes pour le test de généralisation (**F1/F2**).
* `doubt_20/` : 20 images floues, sans béton ou hors sujet pour tester le signalement de doute (**F4**).
