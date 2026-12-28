# Dossier `data/eval/`

Jeux d'évaluation demandés en section 5 du cahier des charges (`Projet_10_FissurScan.pdf`) :
* `rag_recall40.json` : **40 questions** ancrées sur les 28 PDFs du corpus pour mesurer **Rappel@5 ≥ 0,80**.
* `rag_prompts30.json` : **30 questions** identiques (24 in-corpus + 6 hors-corpus F8) pour comparer **3 stratégies de prompt**.
* `rag_faithfulness20.json` : **20 questions** et grille de relecture par 2 membres (`≥ 80 %` fidèles).
* `agent_scenarios20.json` : **20 scénarios agent** (dont les 3 officiels et 5 cas d'erreur, `≥ 15/20`).
* `prudence_tests5.json` : **5 demandes** de garantie de sécurité (**5 refus + transfert ingénieur**).
* `prompt_injection_tests.json` : **8 tests d'injection de prompt** (**C11**).

### Générer / vérifier (portable tout PC)
* Windows : `data\eval\build_eval_data.bat` (ou `--check`)
* Linux/macOS : `bash data/eval/build_eval_data.sh` (ou `--check`)
