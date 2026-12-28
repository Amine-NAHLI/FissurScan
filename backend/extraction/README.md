# `backend/extraction/`

Module **Extraction structurée** (F5, C5) : une note d'inspection devient le JSON
`{ouvrage, zone, largeur_declaree, evolution, missing}`.

- `schema.py` : parse, normalisation, champs inconnus → `missing` (F11)
- `extract.py` : `extract_note()` avec 1 retry. Appelle Ollama `qwen2.5:3b` si disponible.
- L'adaptateur LoRA est dans `models/extraction/`. L'inférence produit doit tourner sans Colab.

E1 branchera `POST /api/extract` dans `backend/main.py`.
