# `backend/extraction/`

Module **Extraction structurée** (F5, C5) : une note d'inspection devient le JSON
`{ouvrage, zone, largeur_declaree, evolution, missing}`.

- `schema.py` : parse, normalisation, champs inconnus → `missing` (F11)
- `extract.py` : `extract_note()` avec 1 retry.
- Ollama `qwen2.5:3b` (`ollama pull qwen2.5:3b`) : chemin par défaut, few-shot sur 4 notes d'entraînement, JSON forcé.
- LoRA fusionné GGUF : `ollama create fissurscan-extract -f scripts/Modelfile.extraction` après fusion / conversion. Repli si le modèle few-shot est absent ; forcer avec `FISSURSCAN_EXTRACT_BACKEND=lora_gguf`.
- `lora_runtime.py` : autre repli avec l'adaptateur `models/extraction/` si `transformers` et `peft` sont installés et si le GPU peut tenir le 3B.
- `rules.py` : dernier repli local étiqueté `source: "regles"` (démo sans modèle).

Chemin d'inférence produit sur ce PC : **Ollama `qwen2.5:3b` few-shot**. Le LoRA GGUF est serviable, mais la validation le place derrière le few-shot sur l'ouvrage et la zone. Les règles restent le repli si Ollama est absent.

Évaluation : `python scripts/eval_extraction_ollama.py --split val` pendant le réglage. `--split test` seulement une fois l'extracteur figé. `--backend lora_gguf` pour le modèle fusionné.
F1 sur prédictions déjà enregistrées : `python scripts/score_extraction_f1.py`.
- Outil agent : `extraire_note`.

Routes déjà branchées : `POST /api/extract`, `GET /api/extract/status`, `POST /api/inspect`.
