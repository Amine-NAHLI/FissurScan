# `backend/extraction/`

Module **Extraction structurée** (F5, C5) : une note d'inspection devient le JSON
`{ouvrage, zone, largeur_declaree, evolution, missing}`.

- `schema.py` : parse, normalisation, champs inconnus → `missing` (F11)
- `extract.py` : `extract_note()` avec 1 retry.
- `lora_runtime.py` : charge l'adaptateur `models/extraction/` une seule fois si `transformers` et `peft` sont installés.
- Sinon, repli Ollama `qwen2.5:3b` (`ollama pull qwen2.5:3b`).
- Outil agent : `extraire_note`.

Routes déjà branchées : `POST /api/extract`, `GET /api/extract/status`.
