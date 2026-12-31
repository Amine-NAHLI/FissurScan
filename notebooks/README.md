# Dossier `notebooks/`

Ce dossier recevra les **notebooks Colab exécutés** lorsque vous lancez `scripts\download_from_drive.bat` (**Livrable #2**) :
* `01_train_vision_models.ipynb` (entraînement `CrackCNN` + `ResNet-34` + calibration `val`)
* `02_eval_tiling_gradcam_errors.ipynb` (benchmark `test`, `doubt_20`, `external_50`, Grad-CAM, analyse d'erreurs)

Le notebook E3 `04_finetune_lora_extraction.ipynb` et son script
`train_lora_colab.py` sont versionnés comme recette reproductible (300 train,
50 validation, 50 test, seed 42, QLoRA rang 8). **La copie locale du notebook
n'a aucune sortie d'exécution** ; elle ne constitue pas une preuve d'exécution.
Les résultats du run conservés sont `models/extraction/eval_summary.json`
(publié sur Drive avec l'adaptateur) et `shared_docs/extraction/eval_extraction.md`.
Le dossier Drive `notebooks` ci-dessus ne contient actuellement que les deux
notebooks Vision. Si la copie Colab exécutée est retrouvée, l'archiver séparément.

`03_rag_prompt_eval.ipynb` reste à fournir par E2.
