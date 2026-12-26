# Dossier `shared_docs/`

Documents partagés de l'équipe : résultats bruts, figures d'évaluation, livrables de soutenance et rapport final.

## Structure séparée par domaine
* **`vision/`** *(téléchargé depuis Drive via `scripts\download_from_drive.bat`)* : `comparison_table.csv`, matrices de confusion, `doubt_20_results.csv`, `external_50_results.csv`, `gradcam_showcase.png`, `error_analysis_top15.csv` & `.png`.
* **`rag/`** : résultats d'évaluation du RAG (`Rappel@5 ≥ 0,80`), comparaison des 3 stratégies de prompt et grille de relecture fidélité (20 réponses).
* **`extraction/`** : résultats du fine-tuning LoRA/QLoRA sur 50 notes de test (`JSON valide ≥ 95 %`, tableau F1 avant/après).
* **`agent/`** : logs et scores des 20 scénarios agent (`≥ 15/20`), 5 tests de prudence (`5/5`) et tests d'injection (**C11**).
* **`rapport_final/`** : note de cadrage (Semaine 1), rapport final 15–20 pages (hors annexes) et contributions de chaque membre.
* **`demo_presentation/`** : vidéo de démonstration de secours (3 min), support de présentation (10 min) et fiches scénarios soutenance.
