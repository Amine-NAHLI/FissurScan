# Chapitre 3 : L'Entraînement sur Colab (`01_train_vision_models.ipynb`)

Had l-fichier kay-jma3 koulchi li dwina 3lih f **Chapitre 3** b darija nichan — kifach t-entrainerw `CrackCNN` w `ResNet-34` 3la **Google Colab T4 GPU** f [01_train_vision_models.ipynb](file:///D:/FissurScan/notebooks/01_train_vision_models.ipynb), chnou houma les hyperparamètres, w 3lach khtarinahom.

---

## 1. L-Fikra l-3amma : Chnou l-hadaf dyal had Notebook ?

L-hadaf huwa n-khorjo **3 fichiers figés** (ma kay-tbeddlouch mn ba3d) mn Google Colab w n-sauvegardiwhom f Google Drive (`FissurScan/checkpoints/`) :
1. **`cnn_scratch_best.pt`** *(1.50 MB)* — A7sen checkpoint dyal **`CrackCNN`** (modèle mn zéro).
2. **`pretrained_best.pt`** *(81.34 MB)* — A7sen checkpoint dyal **`ResNet-34`** (modèle pré-entraîné).
3. **`vision_config.json`** *(0.09 MB)* — Fih configuration kamla + Temperature (`1.4108`) + seuils dyal Doute (**Chapitre 4**).

Koulchi m-rigli b **`SEED = 42`** w sauvegardé m3a **`env_versions.txt`** (versions d Python, PyTorch, CUDA, Pillow...) bach t-koun **reproductibilité kamla (`Contrainte C9`)**.

---

## 2. Mar7ala b Mar7ala (Les 10 Cellules dyal `01_train_vision_models.ipynb`)

### A. Préparation, SSD Rapide & Contrôle C4 (`Cells 1 – 4`)
1. **Cell 1 (Montage & Tests C9) :**
   * Kay-checki GPU (`!nvidia-smi` — Tesla T4 3la Colab Pro) w kay-monti Google Drive (`/content/drive`).
   * Kay-dezippi `fissurscan_code.zip` f `/content/FissurScan`, kay-installi `requirements-vision.txt`, kay-lanci `pytest -v tests/test_vision.py` bach y-te2ekked beli l-code s7i7 qbel ma y-bda, w kay-kteb `env_versions.txt`.
2. **Cell 2 (Data foug SSD sri3 & Contrôle C4) :**
   * Kay-dezippi `fissurscan_vision_data.zip` mn Drive l-`/content/fissurscan_data` (disque SSD dyal Colab sri3 bzaf 3la Drive bach l-GPU ma y-tsennach l-qraya).
   * Kay-lanci `verify_c4_split_disjointness` bach y-te2ekked beli **`train=8 682`**, **`val=1 830`**, **`test=1 620`** ma m-khelṭinch b 7ta photo parente (**C4**).
3. **Cell 3 (Les Réglages Centraux) :**
   * `SEED = 42` *(reproductibilité)*.
   * `IMG_SIZE = 256`, `BATCH_SIZE = 64` *(kay-t-entrainer b-groupes dyal 64 tswira f daqqa)*.
   * `LABEL_SMOOTHING = 0.0` *(khllinaha zéro bach l-logits y-bqaw waḍ7in qbel **Temperature Scaling** w **Energy/MSP** f Doute)*.
   * `USE_AMP = True` *(Automatic Mixed Precision 3la CUDA GPU)*.
4. **Cell 4 (`DataLoaders` & Visuel) :**
   * Kay-bni `dataloaders` w kay-rsem `sample_grid_6classes.png` (mitsal mn kolla classe).

---

### B. Test Poids des Classes (`Cell 5` — Ablation 4 epochs 3la `val`)
Qbel l-entraînement l-kbir, derna **test sri3 (4 epochs)** b `CrackCNN` 3la **`val` bo7dha** bach n-9arno :
* **Poids égaux :** `[1.0, 1.0, 1.0, 1.0, 1.0, 1.0]`
* **Priorité fissures :** `[1.5, 1.0, 1.5, 1.0, 1.5, 1.0]` *(1.5 l-classes fissurées `0, 2, 4`)*

**N-natija :** Hit dataset `sdnet2018_balanced` deja m-tawzen (`1:1:1:1:1:1`), khtariña **poids uniformes (`[1.0] * 6`)** bach ma n-dekhloch biais f les probabilités.

---

### C. L-Makina d l-Entraînement : Chnou kay-wqa3 f kolla Epoch ? (`Cells 6 – 7`)

F kolla **epoch** (dawra kamla 3la `8 682` tswira dyal `train`), 4 moukowinat houma li kay-khdmo :

| Moukowin | F code (`01_train_vision_models.ipynb`) | Chnou kay-dir b-darija ? |
| :--- | :--- | :--- |
| **1. Loss** | `nn.CrossEntropyLoss(label_smoothing=0.0)` | Kay-7seb ch7al b3id l-modèle 3la s-s7i7 f kolla batch. |
| **2. Optimizer** | `AdamW(..., weight_decay=1e-4)` | Kay-beddel ar9am l-filtres (`loss.backward()` → `step()`). `weight_decay` kay-3aqeb l-poids l-kbar bach ma y-7fedch (*Anti-Overfitting*). |
| **3. Scheduler** | `CosineAnnealingLR(optimizer, T_max=...)` | Kay-habbet vitesse d-ta3allum (`lr`) b-chwiya b chwiya b7al courbe `cos` 7ta t-qerreb l-0 f l-akher, bach y-stabilisi mzyan. |
| **4. AMP** | `torch.amp.autocast("cuda")` + `GradScaler` | Kay-sta3mel `float16` fin m-mkin 3la GPU T4 (asra3 b ~2× w VRAM sghar), w `GradScaler` kay-7mi l-gradients sghar ma y-ḍi3ouch. |

> **Qanoun d Sauvegarde (`Best Checkpoint`) :**
> F akher kolla epoch, l-modèle kay-t-testa 3la **`val`**. **GHIR** ila kan `val_macro_f1 > best_f1`, kay-sauvegardi l-poids f Drive. Hakda kan-b9aw dima 7afdin **a7sen** version dyal l-modèle, machi darouri l-epoch l-akhera!

---

### D. Différence bin Entraînement dyal `CrackCNN` (`Cell 6`) w `ResNet-34` (`Cell 7`)

| Paramètre | Model 1 : `CrackCNN` (`Cell 6`) | Model 2 : `ResNet-34` (`Cell 7`) |
| :--- | :--- | :--- |
| **Mar7alat** | **Phase 1 bo7dha** (koulchi mn zéro) | **2 Phases :** Warmup r-rass → Fine-Tuning kaml |
| **Epochs** | `SCRATCH_EPOCHS = 20` *(kamlin)* | **P1 :** `3 epochs` (backbone m-jemmed) + **P2 :** `15 epochs max` (koulchi m-7loul) |
| **Learning Rate (`lr`)** | `1e-3` *(AdamW)* | **P1 (`fc`):** `1e-3` \| **P2:** `backbone = 1e-4`, `fc = 5e-4` *(5× asra3)* |
| **Early Stopping** | Makaynch *(20 epochs sghar)* | **`PATIENCE = 5`** f Phase 2 (ila dazet 5 epochs bla ta7asson f `val_macro_f1`, kay-7bes automatiqument!) |
| **Objectif `C3`** | `best_val_macro_f1 >= 0.50` | `best_val_macro_f1 >= 0.70` |
| **Fichier khrej** | `cnn_scratch_best.pt` + `cnn_scratch_curves.png` | `pretrained_best.pt` + `pretrained_curves.png` |

---

### E. L-Khrej & Sécurité (`Cells 8 – 10`)
* **`Cells 8 – 9` :** Kay-calibriw **`Temperature` (`T = 1.4108`)** w seuils dyal **Doute (`F4`)** ghir 3la `train + val` *(hadi hiya **Chapitre 4**)*.
* **`Cell 10` :** Kat-exporti **`vision_config.json`** w kat-tba3 **`SHA256`** dyal les 3 artefacts (`cnn_scratch_best.pt`, `pretrained_best.pt`, `vision_config.json`) bach `scripts/download_from_drive.bat` f PC dyalk y-te2ekked beli telechargement 100 % s7i7.

---

## 3. As'ila dyal l-Jury (Soutenance) 3la Chapitre 3

1. **Q : 3lach khllitou `LABEL_SMOOTHING = 0.0` f blasset `0.1` ?**
   * **R :** Hit `LABEL_SMOOTHING > 0` kay-hbet l-logits b-zaaf w kay-khser l-calibration b **Temperature Scaling** w l-calcul dyal **Energy / MSP** li kan-sta3mlohom f **Doute (`F4`)**.
2. **Q : 3lach dertou `Early Stopping (PATIENCE = 5)` f `ResNet-34` w kayn `Best Checkpoint` ?**
   * **R :** `ResNet-34` fih 21.3M paramètres w `8 682` tsawer ghir; ila bqa kay-treena b-zaaf mor ma y-ousel l-max dyalo 3la `val`, kay-bda **Overfitting** (kay-7fed `train` w kay-khsser 3la `val`). `Early Stopping` kay-waqqef melli kat-douz 5 epochs bla ta7asson, w `Best Checkpoint` kay-rje3 l-a7sen epoch qbel l-overfitting.
3. **Q : 3lach `AdamW` + `CosineAnnealingLR` + `AMP` ?**
   * **R :** `AdamW` kay-dir `weight_decay` s7i7 (régularisation), `CosineAnnealingLR` kay-naqqes `lr` f l-akher bach y-t-stabilisa l-modèle, w `AMP` kay-sta3mel `float16` 3la GPU T4 bach y-serre3 l-entraînement bla ma y-naqqes l-diqqa.
4. **Q : Wach `test` wla `doubt_20` dkhlou chi merra f had l-notebook ?**
   * **R :** **La abadan (`0 %` fuite)!** F `01_train_vision_models.ipynb`, koulchi (entraînement, ablation class weights, checkpoint selection, Temperature, seuils F4) t-dar **ghir 3la `train` w `val`**. `test` bqa me7foud 7tal notebook 2 (`02_eval_tiling_gradcam_errors.ipynb`).
