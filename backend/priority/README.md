# `backend/priority/`

Module **Priorité** : score explicable à partir du type d'ouvrage, fissure vue,
largeur déclarée, évolution et doute Vision.

- `score.py` : `compute_priority()`
- 10 cas dans `data/fictif/priority_rules_and_cases.json`
- Sortie : score, niveau, délai, raisons lisibles, `validation_ingenieur=true`
- Jamais de déclaration « ouvrage sûr »
