# Chapitre 2 : L-Architecture dyal les 2 Modèles (`CrackCNN` vs `ResNet-34`) & Kifach Kay-chouf l-Modèle

Had l-fichier kay-jma3 koulchi li dwina 3lih f **Chapitre 2** b darija nichan ([backend/vision/models.py](file:///D:/FissurScan/backend/vision/models.py)) :
1. 3lach b-nina **2 modèles** (`CrackCNN` vs `ResNet-34`).
2. **Kifach l-modèle kay-chouf tswira, kay-9errer, w kay-jawb** (mn pixels 7tal pourcentages).
3. Chnou huwa **Transfer Learning + Fine-Tuning f 2 Phases**.
4. T-tafaçil dyal l-couches dakhil `CrackCNN` w `ResNet-34` + As'ila dyal soutenance.

---

## 1. L-Fikra l-3amma : 3lach 3endna JOUJ modèles ? (`Contrainte C3`)

L-cahier des charges (**C3**) kay-tleb t-bni w t-9aren **jouj modèles PyTorch**:

1. **`CrackCNN` *(From Scratch — B7al tilmid bda mn zéro)* :**
   * Modèle sghir w khfif (**390 438 paramètres**, `1.50 MB`) b-ninah **100 % mn zéro** b-yedina.
   * Ma kay-3ref walo qbel — t3ellem ghir mn `8 682` tsawer dyal `sdnet2018_balanced/train`.
   * **Natija 3la `test` :** **`0.7195` Macro-F1** *(objectif `≥ 0.50` ✅)*.

2. **`ResNet-34` *(Pré-entraîné — B7al khabir deja chafe 1.2 million tswira)* :**
   * Modèle kbir w m-jehhed (**21.3M paramètres**, `81.34 MB`) deja m-t3ellem 3la `ImageNet-1K` (kifach y-frez khotot, textures, dhel, 7wafi...).
   * 7na derna lih **Fine-Tuning** w beddelna lih ghir r-rass l-akher bach y-frez **6 classes dyal l-bton dyalna**.
   * **Natija 3la `test` :** **`0.8636` Macro-F1** *(objectif `≥ 0.70` ✅)* — w huwa li kay-khdem f l'app finale (**F1–F4**)!

---

## 2. Kifach l-Modèle Kay-chouf, Kay-9errer, w Kay-jawb ?

Tbe3 m3aya **4 khotwat** mn l-la7da li kat-3tih tswira 7ta kay-khrej lik l-jawab :

### Khotwa 1 : Tswira kat-weli « Tableau d l-Ar9am » (Pixels)
L-modèle ma kay-choufch « tswira » b l-3eyn. Tswira `256×256` RGB hiya **3 tableaux d l-ar9am** (Red, Green, Blue) — kolla pixel fih ra9m bin `0` (k7el) w `255` (byed) :
* Blassa dyal bton s7i7 fiha ar9am b7al `[145, 145, 140]` (rmadi).
* Blassa dyal **cha9 (fissure)** dakhila dlam, fiha ar9am sghar b7al `[28, 25, 25]` (k7el).
* Kan-normaliziw had l-ar9am (`ToTensor` + `Normalize`) bach y-weliw 9rab l-`0` (ex: `-1.5` 7tal `+1.5`), bach l-7issab y-koun sahl w m-staaqer.

### Khotwa 2 : Kifach « kay-chouf » ? (`Conv2d` = Loupe kat-9elleb 3la achkal)
F dakhil l-modèle kaynin **filtres (`Conv2d`)** — kolla filtre b7al **loupe sghira `3×3` pixels** kat-tmecha pixel b pixel foug tswira kamla :
* **Filtre A** kay-dir 7issab (multiplication + somme) w kay-tche3el **GHIR** ila l9a khett k7el 3amoudi (`|`).
* **Filtre B** kay-tche3el **GHIR** ila l9a khett ofoqi (`—`).
* **Filtre C** kay-tche3el ila l9a surface 7ercha (chaussée) vs surface lisse (mur).

**W koul ma kan-zido l-dakhil f les couches, r-ro2ya kat-kber :**
* **Couches lewlin (Bloc 1):** Kay-choufo ghir khotot r9a9 w 7wafi.
* **Couches l-wostaniyin (Bloc 2–3):** Kay-jm3o hadok l-khotot bach y-choufo **« khett m-3ewej = fissure »** wla **« khett m-staqem = joint »**.
* **Akhir couche (`layer4` f ResNet-34):** Kat-khrej **512 cartes** — kolla carte kat-werri *fin w ch7al banet kolla sifa f tswira* (w hadou houma li kay-rsem 3lihom **Grad-CAM**!).

### Khotwa 3 : Kifach kay-jma3 kolchi f « Fiche d'identité » ? (`AdaptiveAvgPool2d`)
Hadak `512` cartes, kan-jma3o kolla we7da fihom b l-moyenne (`AdaptiveAvgPool2d(1)`) bach y-khrej **vecteur wahed dyal `512` ar9am** (wla `256` f `CrackCNN`).

Had l-vecteur b7al **fiche d'identité** dyal tswira :
> `[fissure_r9i9a=0.92, khett_mstaqem=0.05, beton_lisse=0.81, coffrage=0.10, ...]`

*(Had l-vecteur huwa li kan-jebdoh b **`extract_features()`** bach n-qarnouh m3a tsawer okhrin w n-katchfiw **Doute**!)*

### Khotwa 4 : Kifach « kay-9errer w kay-jawb » ? (`Linear` + `Temperature` + `Softmax`)
1. Akhir couche (`Linear(512 → 6)`) kat-akhod dak `512` ar9am w kat-7seb **6 scores (logits)** — wahed l-kolla classe (ex: `mur_fissure = +4.5`, `mur_non_fissure = +0.4`, `tablier_fissure = -2.0`...).
2. Kan-9essmo 3la **`Temperature` (`1.4108`)** bach n-7eydo l-confiance l-mubalagh fiha, w kan-douzohom f **`Softmax`** bach y-weliw **pourcentages (majmou3 = 100 %)** :
   * **`mur_fissure`: `89.2 %`** ← *(akbar score = l-jawab!)*
   * `mur_non_fissure`: `4.8 %`
   * `chaussee_non_fissuree`: `2.1 %` ...
3. Kay-3tik **Top-3 classes** (**F2**), w kay-checki seuils dyal **Doute** (**F4**).

### W kifach t-3ellem y-dir hadchi ? *(L-entraînement)*
F kolla batch dyal `train` :
1. L-modèle kay-jawb → kan-7esbo **l-khassara (`Loss`)** (ch7al b3id 3la s-s7i7).
2. **`loss.backward()`** kay-rje3 mn l-akher l-awel w kay-beddel ar9am l-filtres chwiya b chwiya (`optimizer.step()`) bach l-marra jaya y-tche3lo b-ddabt foug l-fissures.

---

## 3. Fine-Tuning dyal `ResNet-34` f 2 Phases

F `ResNet-34`, derna **Transfer Learning + Fine-Tuning** b 2 mar7alat bach ma n-khesroch l-ma3rifa dyal ImageNet :

1. **Phase 1 *(3 epochs — "Tsakhin r-rass")* :**
   * **Jemmedna (`freeze` / `set_backbone_trainable(..., False)`)** l-poids dyal l-backbone kaml.
   * Khellina ghir r-rass jdid (`fc: 512 → 6`) kay-t3ellem b `lr = 1e-3`.
   * *3lach ?* Hit `fc` bada b ar9am 3achwa2iya ; ila khllina l-backbone me7loul f l-awel, l-gradients dyal `fc` kay-hredo l-filtres mzyanin dyal ImageNet.
2. **Phase 2 *(15 epochs max — "Fine-Tuning kaml")* :**
   * **7ellina (`unfreeze`)** l-modèle kaml, walakin b **vitesses mkhtalfin** (*Differential LR*) :
     * `backbone` kat-tbeddel **b-chwiya** (`lr = 1e-4`) bach t-adapti rasha l-bton.
     * `fc` kay-t3ellem **5× asra3** (`lr = 5e-4`).

*(Far9 mohim: f Vision `21.3M` params kan-fine-tuniw l-modèle kaml ; ama f Semaine 6 m3a l-LLM `1B–3B` params, kbir bzaf donc kan-diro **LoRA / QLoRA**.)*

---

## 4. Détails teqniyin f `backend/vision/models.py`

### A. Architecture dyal `CrackCNN` (`390 438` paramètres)
4 blocs (`3 → 32 → 64 → 128 → 256`) : `Conv2d(3×3, bias=False)` → `BatchNorm2d` → `ReLU(inplace=False)` → `MaxPool2d(2)` → `AdaptiveAvgPool2d(1)` → `Dropout(0.3)` → `Linear(256, 6)`.
* **3lach `bias=False` f `Conv2d` ?** Hit `BatchNorm2d` moraha deja fiha décalage (`beta`).
* **3lach `cam_layer` qbel `pool4` ?** Bach Grad-CAM t-akhod carte **`32×32`** f blasset `16×16` (double résolution foug ch9a9at r9a9).

### B. T-ta3dilat 3la `ResNet-34` (`21 287 750` paramètres)
* **Skip connections (`x + F(x)`):** kat-khelli l-gradient y-douz b-sohoula w kat-7afeḍ 3la t-tafaçil r9a9 m3a l-contexte.
* **`_disable_inplace_activations(model)`:** kat-9leb ga3 `ReLU(inplace=True)` l-`inplace=False` hit PyTorch Grad-CAM (`register_full_backward_hook`) kay-crasher ila kanet chi couche `inplace=True`.
* **Cible Grad-CAM (`get_gradcam_target_layer`) :** `model.layer4[-1]`.

---

## 5. As'ila dyal l-Jury (Soutenance) 3la Chapitre 2

1. **Q : Kifach l-CNN kay-fhem chnou kayn f tswira ?**
   * **R :** Tswira kat-dkhol b-chkel matrice RGB, les filtres `Conv2d` (`3×3`) kay-jbedo khotot w textures b-chkel hiérarchique 7tal `512` cartes, `AdaptiveAvgPool2d` kay-jma3hom f vecteur `512`-d (résumé), w `Linear(512 → 6)` + `Temperature` + `Softmax` kay-3tiw les probabilités dyal les 6 classes.
2. **Q : 3lach dertou Fine-Tuning f 2 phases f `ResNet-34` ?**
   * **R :** Phase 1 kat-jemmed l-backbone w kat-3ellem ghir l-couche `fc` jdida bach ma t-khesserch poids ImageNet b gradients 3achwa2iyin ; Phase 2 kat-7ell koulchi b LR sghir (`1e-4`) 3la l-backbone bach y-t-adappa l-bton.
3. **Q : 3lach qelbtou `ReLU` l-`inplace=False` ?**
   * **R :** Hit hooks dyal **Grad-CAM** (`register_full_backward_hook`) f PyTorch kay-reje3 erreur ila chi couche modifiāt l-tenseur f blassto (`inplace=True`).
4. **Q : L-ach kat-sle7 `extract_features()` ?**
   * **R :** Kat-3tina l-vecteur normalisé L2 (`512`-d) qbel `Linear`, li kan-st3mloh f Distance Cosinus bach n-choufo wach tswira bsa7 béton wla hors sujet (`doubt_20`).
