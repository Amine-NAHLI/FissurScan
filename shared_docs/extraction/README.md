# Dossier `shared_docs/extraction/`

Résultats d'évaluation de l'extraction de notes (F5, C5) :

* [`eval_extraction.md`](eval_extraction.md) : JSON valide, tableau few-shot / LoRA Colab / Ollama few-shot / LoRA GGUF local, erreurs analysées.
* [`eval_scores.json`](eval_scores.json) : exactitude et F1 token par champ, sans les notes de test.
* Les prédictions détaillées restent locales dans `data/eval/` (hors Git).

Le jeu de **test** (50 notes écrites à la main) ne sert jamais à régler le modèle.
