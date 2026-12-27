# Chapitre 5 : Le Pipeline d'Inférence (`F1`, `F2`, `F4`, `C8`) & `Grad-CAM` (`F3`)

Had l-fichier kay-jma3 koulchi li dwina 3lih f **Partie 5** b darija nichan — kifach l'app kat-ta3amel m3a tswira kbira mn téléphone mn la7dat l-upload 7tal Top-3 prédictions w khoritat **Grad-CAM** :
* [tiling.py](file:///D:/FissurScan/backend/vision/tiling.py) — Validation **F1** + Tuilage sans bordures noires.
* [gradcam_utils.py](file:///D:/FissurScan/backend/vision/gradcam_utils.py) — Native PyTorch **Grad-CAM F3** + Top-K overlay.
* [pipeline.py](file:///D:/FissurScan/backend/vision/pipeline.py) — `predict_photo()` li kay-jma3 **F1 → F2 → F3 → F4**.

---

## 1. Khotwa 1 : Chargement & Validation (`F1` — `load_and_validate_image`)

Qbel ma t-dkhol tswira l-modèle, [tiling.py](file:///D:/FissurScan/backend/vision/tiling.py) kat-t-checki **3 chouroṭ** :
1. **Format :** Ghir **`.jpg`, `.jpeg`, `.png`** (`JPEG` / `PNG`). Ay format akhor (PDF, WEBP, fichier corrompu) kay-reje3 `ValueError` b message waḍe7.
2. **Taille :** **`≤ 10 Mo`** (`MAX_IMAGE_BYTES = 10 * 1024 * 1024`). Ila fatet `10 Mo` → erreur waḍ7a (*« Image trop volumineuse »*).
3. **Orientation & RGB :** Kat-dir `ImageOps.exif_transpose()` *(kat-qadd tswira ila kanet m-sewwra b téléphone m-qloub)* w `.convert("RGB")` *(kat-7ewel 7ta tsawer Noir & Blanc `L` b7al `mur_non_fissure_08.jpg` l 3 canaux RGB)*.

---

## 2. Khotwa 2 : Tuilage Sans Bordures Noires (`Edge-Clamped Tiling` — `tile_image`)

### 3lach kan-qett3o tswira kbira f blasset `Resize(256, 256)` ?
`ResNet-34` t-3ellem 3la morceaux `256×256`. Ila jebna tswira DSLR `2560×1707` w ḍghetnaha l-`256×256`, **ch9a9at r-r9a9 kay-tmeḥaw!**
Alors `tile_image(tile_size=256, stride=256)` kat-qette3ha l-**tuiles `256×256`** bla t-sghir.

### S-sirr dyal `_axis_starts` (Zéro Padding K7el!) :
* Ila l-3erḍ `1920` ma kay-t-qsemch 3la `256` (`7 × 256 = 1792`, baqi `128` px f l-jnab) :
  * Ila zedna bordure k7la (`zero padding`), l-modèle kay-7sab dak l-khett l-k7el **cha9**!
  * F code dyalna, l-tuile l-akhera **kat-kheyyef l-dakhel** (`1920 - 256 = 1664 → 1920`) bach t-ghatti l-jnab **100 % b pixels 7a9i9iyin**.
* Ila tswira sghira bzaf (`min(W, H) < 256`), kat-t-kebber b `BICUBIC` 7ta t-weli l-jiha sghira `256 px`.

---

## 3. Khotwa 3 : Inférence, Top-3 (`F2`) & Agrégation Photo (`predict_photo`)

F [pipeline.py](file:///D:/FissurScan/backend/vision/pipeline.py), `predict_photo()` kat-douz 3la had l-mar7alat :

1. **Forward par batch (`batch_size = 32`, `torch.no_grad()`) :**
   Kay-7seb l-kolla tuile: `logits`, embedding L2 **`extract_features()`** (`512`-d), w **`compute_sharpness_score()`** (Laplacien).
2. **Scoring (`OODCalibrator.score_tiles`) :**
   Kay-tbaq **`Temperature = 1.4108`** + `Softmax` + les **5 Gardiens dyal Doute (`F4`)**.
3. **Top-3 par Tuile (`F2`) :**
   L-kolla tuile `256×256`, kay-rje3 **Top-3 classes** m3a scores dyalhom + `crack_prob = sum(P(0, 2, 4))`.
4. **Agrégation Photo (Astuce dyal l-Cha9 l-wa7id!) :**
   * *Mochkil :* Ila 7it fih `20` tuiles (`19` s7a7 + **`1` tuile fiha cha9 95 %**), l-moyenne `mean_probs` kat-ghatṭi dak l-cha9 w kat-goul *« s7i7 »*!
   * *L-7el f `pipeline.py` :* Ila kanet **7ta chi tuile wa7da** (`cracked_tiles`) l-classe lewla dyalha fissurée (`0, 2, 4`), l-photo kat-khoroj **`crack_detected = True`** (w kat-khtar l-classe fissurée li 3endha akbar `crack_prob`). Sinon, kat-akhod l-classe lewla mn `photo_top3` (`mean_probs`).
5. **Doute Photo (`F4`) :**
   `is_photo_doubtful = True` ila `doubt_ratio >= 0.40` **OR** `mean_sharpness < tau_blur` **OR** `mean_cos_dist > tau_cos_dist` **OR** `max(msp) < tau_msp`.

---

## 4. Khotwa 4 : `Grad-CAM` (`F3`) & Performance (`C8` — [gradcam_utils.py](file:///D:/FissurScan/backend/vision/gradcam_utils.py))

### Kifach kat-khdem `GradCAM.generate` ?
Kat-jawb 3la sou2al *« Fin chaf l-modèle l-cha9 bach qal `mur_fissure` ? »* :
1. Hooks PyTorch (`register_forward_hook` + `register_full_backward_hook`) kay-sejjlo l-activations w gradients f `target_layer` (**`layer4[-1]`** f `ResNet-34`, **`cam_layer`** f `CrackCNN`). *(Darouri `inplace=False` f ga3 `ReLU`!)*.
2. Kan-diro `score.backward()` 3la l-classe l-mostahdafa.
3. Kan-7esbo ahammiyat kolla carte (`weights = gradients.mean(dim=(2, 3))`), kan-ḍerboha f `activations`, kan-diro `F.relu(cam)`, w kan-kebbro l-khorita l `256×256` (`bilinear`).
4. `overlay_cam_on_image` kat-telwenha b **`jet`** (**7mer/sfar** = zone dyal cha9; **zreq** = zone 3adiya) b transparence `alpha = 0.45`.

### Astuce Performance (`C8 < 30s`) : `generate_top_k_tile_cam_overlay(top_k = 4)`
* Tswira DSLR `2560×1707` fiha **`70` tuiles**. N-diro `Grad-CAM` (`backward`) 3la `70` kamlin kay-teqqel l'app!
* Alors kan-khtaro **GHIR Top-4 tuiles** li 3endhom akbar score (`crack_scores + 0.5 * top1_scores`), kan-rsemo lihom `Grad-CAM`, w kan-laseqohom foug tswira kamla (b moyenne f blayess t-tlaqi).

---

## 5. As'ila dyal l-Jury (Soutenance) 3la Chapitre 5

1. **Q : 3lach ma khedemtouch `padding` k7el melli tswira ma kat-t-qsemch 3la `256` ?**
   * **R :** Hit bordure k7la kat-khleq khett k7el sṭina3i li kay-ghlet l-CNN y-7sabo fissure; **`_axis_starts` (edge-clamped)** kay-kheyyef l-tuile l-akhera l-dakhel bach t-bqa 100 % pixels 7a9i9iyin.
2. **Q : 3lach ma khditouch ghir `mean_probs` bach t-7ekmo 3la tswira kamla ?**
   * **R :** Hit f tswira kbira (`20`–`70` tuiles), fissure r9iqa kat-koun ghir f `1` wla `2` tuiles; l-moyenne kat-ḍeyye3ha. `pipeline.py` kay-raqeb ila kanet **7ta tuile wa7da** fissurée (`cracked_tiles`), kay-signali `crack_detected = True`.
3. **Q : Kifach dmentou `Grad-CAM` t-bqa sri3a ta7t `30s` (`C8`) ?**
   * **R :** Kan-t-executiw `Grad-CAM` **ghir 3la Top-4 tuiles** (`top_k=4`) b-priorité `crack_scores + 0.5 * top1_scores` f blasset `70` tuiles kamlin.
4. **Q : 3lach `GradCAM.__init__` kat-checki `inplace=False` ?**
   * **R :** Hit `register_full_backward_hook` f PyTorch kay-reje3 erreur autograd ila chi `ReLU` beddel t-tenseur f blassto (`inplace=True`).
