# Évaluation extraction de notes (F5, C5)

Seed 42. Jeu de test : 50 notes écrites à la main, jamais utilisées pour régler le prompt, les exemples few-shot ni le schéma.

## Chemin d'inférence retenu

Sur le PC de démo, l'extraction produit passe par **Ollama `qwen2.5:3b`**, few-shot sur 4 notes d'entraînement, JSON forcé, validation de schéma et 1 retry.

L'adaptateur LoRA (`models/extraction/`, rang 8, QLoRA, Tesla T4, 16,54 min) est fusionné dans `Qwen2.5-3B-Instruct`, converti en GGUF Q4_K_M, puis importé dans Ollama sous le nom `fissurscan-extract`. Transformers/PEFT n'est pas servi ici : le GPU local a 2 Go. Le LoRA GGUF se force avec `FISSURSCAN_EXTRACT_BACKEND=lora_gguf`. Sur la validation, le few-shot reste meilleur sur l'ouvrage et la zone, donc le produit garde le few-shot. Si Ollama est absent, le repli `regles` reste étiqueté.

## Scores sur les 50 notes de test

JSON valide : objectif ≥ 95 %. Tous les runs locaux sont à 100 %.

Exactitude stricte (`field_exact`) :

| Champ | Few-shot Colab | LoRA Colab | Ollama local few-shot | LoRA GGUF local |
|---|---|---|---|---|
| ouvrage | 0,98 | 1,00 | 1,00 | 0,98 |
| zone | 0,64 | 0,76 | 0,94 | 0,92 |
| largeur_declaree | 0,98 | 0,98 | 0,96 | 0,98 |
| evolution | 0,60 | 0,44 | 0,76 | 0,74 |

F1 token par champ :

| Champ | Few-shot test | LoRA GGUF val | LoRA GGUF test |
|---|---|---|---|
| ouvrage | 1,00 | 0,96 | 0,98 |
| zone | 0,89 | 0,92 | 0,85 |
| largeur_declaree | 0,98 | 0,96 | 0,99 |
| evolution | 0,71 | 0,98 | 0,70 |

Le LoRA GGUF local retrouve une évolution bien meilleure que le run Colab (0,74 contre 0,44). Il reste légèrement derrière le few-shot local sur l'ouvrage, la zone et l'évolution. Temps moyen LoRA GGUF : 9,6 s par note, sous la contrainte C8 de 30 s hors premier chargement.

Le score `field_exact` est strict : une paraphrase utile peut compter comme écart. Exemple : `legere progression` au lieu de `en progression`.

Validation LoRA GGUF, avant le test figé : ouvrage 0,96, zone 0,92, largeur 1,00, évolution 0,98. Ce split a servi au choix du chemin produit ; il ne remplace pas le test.

## Quatre erreurs analysées — few-shot local

1. **`note_test_006`** — « RAS aucune fissure repérée ». Attendu `evolution = aucune fissure`. Obtenu `null`. Le modèle traite l'absence de fissure comme un champ vide. La chaîne peut alors poser une question d'évolution au lieu de lire un contrôle sain. Même schéma sur `note_test_024`, `028` et `031`.

2. **`note_test_005`** — « sur l'âme poutre P2 ». Attendu `zone = ame poutre P2`. Obtenu `null`. La zone est dans la phrase, mais le modèle ne la reprend pas. F11 demandera la zone alors que la note la contient.

3. **`note_test_016`** — « moins de 0,2 mm ». Attendu `< 0,2 mm`. Obtenu `0,2 mm`. La borne haute disparaît. La largeur reste une valeur déclarée, jamais une mesure certifiée, mais le seuil de priorité peut changer.

4. **`note_test_040`** — « fissure longitudinale de 1 mm pas encore mesurée au fissuromètre ». Attendu largeur `1 mm`. Obtenu `null`. Le modèle confond « pas encore mesurée » avec une largeur absente. La note donne pourtant une valeur déclarée.

## Quatre erreurs analysées — LoRA GGUF local

1. **`note_test_002`** — « Tablier T1 … sans changement par rapport à 2024 ». Attendu ouvrage `T1`, zone `intrados travee 1`, évolution `stable`. Obtenu ouvrage `null`, zone `T1`, évolution `null`. L'identifiant d'ouvrage est recopié dans la zone.

2. **`note_test_045`** — « qui ne s'est pas étendue ». Attendu une évolution stable. Obtenu `s'est étendue`. La négation disparaît. La priorité peut alors monter à tort.

3. **`note_test_016`** — « moins de 0,2 mm ». Même écart que le few-shot : la borne `<` disparaît.

4. **`note_test_038`** — « écaillage léger et fissure verticale ». Attendu `evolution = null`. Obtenu `ecaillage`. Un défaut de surface est pris pour une évolution de fissure.

Ces cas restent ouverts. Ils n'ont pas servi à modifier l'extracteur après le test.
