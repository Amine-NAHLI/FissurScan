# Chapitre 2 (Complément) : Char7 dyal Les Couches f `CrackCNN` w `ResNet-34`

Had l-fichier kay-chre7 **ghir had les blocs w les couches** li kaynin f schéma *« 3. Les Architectures en Détail »* b darija nichan, bach t-fhem kolla boita chnou kat-dir f [backend/vision/models.py](file:///D:/FissurScan/backend/vision/models.py).

---

## 1. Miftah l-Kalimat : Chnou kat-3ni kolla boita ?

Qbel ma n-dkhlo f kolla modèle bo7do, hadou homa l-moukowinat l-asasiyin li kay-t3awdo fihom b-jouj :

### 1) `Conv2d` *(Convolution 2D — Loupe kat-9elleb 3la achkal)*
* Hiya **« l-3eyn »** dyal l-modèle. Kat-douz b-loupe sghira `3×3` pixels foug tswira kamla (`padding=1` bach ma y-ḍi3ouch l-7wafi).
* Kolla filtre kay-t3ellem y-katchfi sifa we7da : khett k7el, 7affa, texture 7ercha, dhel...
* F `models.py`, kat-koun `(in_channels → out_channels)` : mital `(3 → 32)` ya3ni dkhel b **3 canaux** (RGB : Red, Green, Blue) w khrej b **32 cartes d l-khotot w l-achkal** mkhtalfin.

### 2) `BN` *(BatchNorm2d — Mizan dyal t-tawazon)*
* Kat-m-chi mura `Conv2d` bach **t-reguli l-ar9am** li khrjo (kat-3awd t-centrihom w t-normalizihom).
* **Fayda dyalha :** l-entraînement kay-weli **asra3 w m-staaqer**, w l-ar9am ma kay-tferg3ouch (ma kay-weliwch kbar bzaf wla sghar bzaf).
* *(Mola7aḍa : f `CrackCNN`, drna `bias=False` f `Conv2d` hit `BN` deja fiha l-décalage dyalha).*

### 3) `ReLU` *(Rectified Linear Unit — L-filtres dyal s-salib/l-moujab)*
* Qanoun basit bzaf : **ay ra9m salib (`< 0`) kay-weli `0`, w ay ra9m moujab (`> 0`) kay-bqa kima huwa.**
* **Fayda dyalha :** kat-khelli l-modèle y-rkez ghir 3la l-achkal li *tche3lo* (li l9aw chi 7aja mouhimma b7al fissure) w kat-zied non-linéarité bach y-fhem achkal mo3aqqada.
* F code dyalna, kolhom m-riglin 3la **`inplace=False`** bach **Grad-CAM** t-khdem bla erreur.

### 4) `MaxPool2d (2)` *(T-sghir tswira b-ness / Zoom arrière)*
* Kat-akhod kolla morabba3 `2×2` pixels w kat-hazz ghir **akbar ra9m** fih.
* **Natija :** Tswira kat-sghar f t-toul w l-3erḍ **b-ness (`÷ 2`)** : `256×256` → `128×128` → `64×64`...
* **Fayda dyalha :**
  1. Kat-naqqes l-7issab w kat-khaffef l-modèle.
  2. Kat-khelli l-modèle y-chouf **zone kber** f tswira w ma y-b9ach 7assi l-pixels sghar ila t-7errket l-fissure b 1 pixel.

### 5) `AdaptiveAvgPool2d (1)` *(Résume kolchi f raqm wahed l-kolla carte)*
* Kat-khod kolla carte (mital `16×16` pixels) w kat-7seb **l-moyenne** dyalha kamla f **raqm wahed (`1×1`)**.
* Ila kano 3endna `256` cartes f l-akher → kat-khrej **vecteur wahed dyal `256` ar9am** (f `CrackCNN`) wla **`512` ar9am** (f `ResNet-34`).
* Had l-vecteur huwa **« fiche d'identité »** (résumé) dyal tswira kamla !

### 6) `Dropout (0.3)` *(Mona3 l-7ifada — Anti-Overfitting)*
* Waqt **l-entraînement ghir**, kat-tfi (`0`) **30 %** mn l-neurones b-chkel 3achwa2i f kolla merra.
* **Fayda dyalha :** kat-mejber l-modèle ma y-t3elleqch b chi détail sghir w y-7fed tswira ; kay-t3ellem y-fhem b-sah. Waqt **test / app (`eval()`)**, `Dropout` kat-twaqqaf w kay-khdem 100 % dyal l-modèle.

### 7) `Linear (in → 6)` *(T-taqrir l-akher)*
* Kat-akhod dak l-résumé (`256` ar9am f `CrackCNN`, wla `512` f `ResNet-34`) w kat-7seb **6 scores (logits)** — score l-kolla classe mn les 6 classes dyal FissurScan.

---

## 2. Architecture 1 : `CrackCNN` (`390 438 paramètres`)

Modèle sghir b-ninah mn zéro f `backend/vision/models.py`, fih **4 Blocs (conv + pool)** + r-rass dyal t-tasnif.

Chouf tswira `256×256` RGB kifach kat-tbeddel mn l-foq l-te7t :

| Mar7ala f Schéma / Code | Chnou kay-tbeddel f taille (`Canaux × H × W`) | Chnou kay-t3ellem l-modèle hna ? |
| :--- | :--- | :--- |
| **Entrée (Tswira)** | `3 × 256 × 256` | 3 tableaux RGB dyal pixels. |
| **Bloc 1 :** `Conv2d (3 → 32) + BN + ReLU` + `MaxPool2d (2)` | `32 × 256 × 256` → **`32 × 128 × 128`** | 32 filtres b-satin : khotot r9a9, 7wafi, dhel, bdayat texture. |
| **Bloc 2 :** `Conv2d (32 → 64) + BN + ReLU` + `MaxPool2d (2)` | `64 × 128 × 128` → **`64 × 64 × 64`** | 64 filtres : kat-jma3 l-khotot bach t-frez achkal w textures dyal l-bton. |
| **Bloc 3 :** `Conv2d (64 → 128) + BN + ReLU` + `MaxPool2d (2)` | `128 × 64 × 64` → **`128 × 32 × 32`** | 128 filtres : morakkabat kber (ch9a9at m-3ewjin vs joints m-staqmin). |
| **Bloc 4 :** `Conv2d (128 → 256) + BN + ReLU` *(`cam_layer`)* + `pool4` *(`MaxPool2d(2)`)* | `256 × 32 × 32` *(Grad-CAM!)* → **`256 × 16 × 16`** | 256 sifāt 3alya : fissure vs béton s7i7 + support (chaussée/mur/tablier). |
| **`AdaptiveAvgPool2d (1)`** | `256 × 1 × 1` → **vecteur `256`** | Kay-jma3 koulchi f fiche d'identité dyal `256` ar9am. |
| **`Dropout (0.3)`** | **vecteur `256`** | Kay-7eyyed 30 % b l-3achwa2i f `train` bach ma y-7fedch. |
| **`Linear (256 → 6)`** | **vecteur `6`** | Kay-3ti les 6 scores dyal les 6 classes. |

> **Mola7aḍa mohimma 3la Bloc 4 (`models.py`) :**
> F schéma m-khtaser maktoba ghir `Conv2d (128 → 256) + BN + ReLU`, walakin f `CrackCNN` (`models.py`), kayn **`self.pool4 = MaxPool2d(2)`** mura `cam_layer` qbel `AdaptiveAvgPool2d(1)`.
> **3lach fassalna Bloc 4 haka ?** Bach **Grad-CAM** t-akhod l-carte *qbel* `pool4` (f taille **`32×32`**) f blasset `16×16`, w hakda t-werri l-fissures b diqqa 2× kber !

**Ch7al mn paramètre f `CrackCNN` ?** **`390 438` paramètres** (`1.50 MB` ghir!).

---

## 3. Architecture 2 : `ResNet-34` (`21 287 750 paramètres`)

Had l-modèle pré-entraîné 3la `ImageNet-1K`, **kber b ~54×** mn `CrackCNN` w m-bni b **couches résiduelles**.

Chouf koul box mn l-yemin dyal schéma :

| Mar7ala f Schéma / Code | Chnou kay-tbeddel / Chnou kat-dir | Char7 b-darija |
| :--- | :--- | :--- |
| **`Conv + BN + ReLU`** *(Stem)* | `conv1` (`3 → 64`, `7×7`) + `bn1` + `relu` + `maxpool` | L-bdaya dyal ResNet : kat-khod tswira RGB (`3` canaux) w kat-khrej `64` cartes awaliya. |
| **`Residual Block` / `34 couches (residual)`** | 4 étages (`layer1`, `layer2`, `layer3`, `layer4`) fihom **16 blocs résiduels** (`64 → 128 → 256 → 512` canaux) | **3lach smiyto `34` ?** Hit fih **34 couche b poids** (1 `conv1` f l-bdaya + 16 blocs × 2 convolutions = 32 + 1 `Linear` f l-akher = **34**). *(`layer4[-1]` hiya fin kan-rsem **Grad-CAM**).* |
| **`(Skip Connections)`** | `Sortie = F(x) + x` *(kat-zied l-entrée `x` nichan l-resultat)* | **Sirr dyal ResNet !** B-sabab 34 couche, les réseaux l-qdam kanet kat-ḍi3 lihom l-ma3louma f t-triq (*Vanishing Gradient*). **Skip Connection** b7al **autoroute** kat-naqqez men couche l-couche bach t-7afeḍ 3la t-tafaçil r-r9a9 dyal l-fissure w t-khelli l-entraînement y-douz b-sohoula. |
| **`AdaptiveAvgPool2d (1)`** | `512 × 8 × 8` → **vecteur `512`** | Kay-jma3 l-512 cartes dyal `layer4` f fiche d'identité **`512`-d** (hiya li kat-reje3 **`extract_features()`**). |
| **`Linear (512 → 6)`** *(+ `Dropout(0.3)` f code)* | **vecteur `512` → `6` scores** | F `models.py`, beddelna l-akher b `Dropout(0.3)` + `Linear(512 → 6)` bach y-jawb 3la 6 classes dyal FissurScan. |

**Ch7al mn paramètre f `ResNet-34` ?** **`21 287 750` paramètres** (`81.34 MB`).

---

## 4. Résumé sri3 (Chnou khassek t-3qel 3lih)

| Kifach n-lakhsohom ? | `CrackCNN` (Scratch) | `ResNet-34` (Pretrained) |
| :--- | :--- | :--- |
| **L-bnya** | 4 blocs `Conv + BN + ReLU + MaxPool` | `Stem` + 16 blocs résiduels (**34 couches**, **Skip Connections**) |
| **Taille dyal résumé** | `256` ar9am | `512` ar9am |
| **Tête finale** | `Dropout(0.3)` + `Linear(256 → 6)` | `Dropout(0.3)` + `Linear(512 → 6)` |
| **Paramètres** | **`390 438`** *(khfif)* | **`21 287 750`** *(m-jehhed)* |
| **Blassa dyal Grad-CAM** | `cam_layer` (`32×32×256`, qbel `pool4`) | `layer4[-1]` (`8×8×512`) |
