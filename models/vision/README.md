# Dossier `models/vision/`

Ce dossier recevra les **modèles PyTorch entraînés sur Google Colab** lorsque vous lancez `scripts\download_from_drive.bat` :
* `pretrained_best.pt` (`ResNet-34`, `81.34 MB`, utilisé en production dans `backend/vision/`)
* `cnn_scratch_best.pt` (`CrackCNN`, `1.50 MB`, modèle from scratch pour le comparatif C3)
* `vision_config.json` (classes, température `T`, seuils OOD/flou calibrés sur `val`)
* `env_versions.txt` (traçabilité de l'environnement Colab)
