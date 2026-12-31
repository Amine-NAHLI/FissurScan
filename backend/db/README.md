# Base PostgreSQL Neon

`schema.sql` définit les huit tables de FissurScan : `users`, `sessions`,
`ouvrages`, `inspections`, `planning`, `historique`, `journal` et `media_assets`.
Les fichiers photo, Grad-CAM et PDF seront stockés dans Cloudinary ; `media_assets`
conserve leurs identifiants et URL pour permettre leur suivi et leur suppression.
L'outbox de panne reste un fichier JSONL local.
`inspections.outbox_event_id` est unique pour rendre le rejeu F12 idempotent.

Copier `.env.example` vers `.env`, renseigner `DATABASE_URL` avec une chaîne Neon
privée, puis exécuter :

```powershell
python -m backend.db.init_db
```

La commande est relançable : elle crée les tables et index manquants et ajoute
les 30 ouvrages fictifs absents sans modifier les lignes existantes. Elle ne crée
pas les deux comptes de démonstration : leurs mots de passe doivent venir de
variables locales lors du branchement de l'authentification E1.

Le planning API utilise SQLite par défaut. `backend/planning/neon_store.py` fournit
la lecture Neon et l'écriture avec `user_id` authentifié. E1 doit brancher le token
Bearer sur les routes et transmettre cet ID avant d'activer
`FISSURSCAN_PLANNING_BACKEND=neon` dans `.env`.
