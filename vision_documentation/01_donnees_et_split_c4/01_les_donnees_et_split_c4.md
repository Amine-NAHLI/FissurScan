# Chapitre 1 : L-Data, les Splits (`train / val / test`) w Kifach Mne3na l-Ghoch (`C4`)

![Infographie FissurScan — Split C4 fiable](./Infographie%20FissurScan%20_%20split%20C4%20fiable.png)

Had l-fichier kay-chr7 b darija l-partie lewla dyal l-modèle **Vision + Grad-CAM** f **FissurScan**, bach t-koun wajed t-fhem w t-jawb 3la ay sou2al f soutenance.

---

## 1. Chnou houma les 3 jeux de données li khdemna bihom ?

F FissurScan, ma khdemnach b dataset wahed — 3endna **3 jeux de données**, kolla wahed 3endo dawr mo7edded :

| Dataset | Fin kayn f l-code | Ch7al mn tswira & Taille | L-ach kay-sle7 ? |
|---|---|---|---|
| **`sdnet2018_balanced`** | `data/processed/sdnet2018_balanced/` | **12 132** images (`256×256` RGB) | **L-asass:** Entraînement (`train`), réglage (`val`), w évaluation officielle (`test`). |
| **`external_50`** | `data/processed/external_50/` | **50** photos kbar (`800×600` 7tal `2560×1707`) | **Test externe (Généralisation + Tuilage F1):** tsawer 7a9i9iyin mn `BD5` (ponts), `HU_InfraCracks_v4` (murs DSLR), w `Wikimedia` (trottoirs/murs). |
| **`doubt_20`** | `data/processed/doubt_20/` | **20** images | **Test dyal Doute (F4):** `7` floues + `7` sans béton (`Poly Haven CC0`) + `6` hors sujet (chats, arbres, bureaux...). |

> **9a3ida dahabiya (p. 5 dyal l-PDF) :** `sdnet2018_balanced/test`, `external_50`, w `doubt_20` **mamnou3** n-st3mlohom f SDNET2018 training wla f ikhtiyar seuils! Koulchi kay-tregla ghir 3la `train` w `val`.

---

## 2. Les 6 Classes exactes (`backend/vision/data.py`)

PyTorch (`datasets.ImageFolder`) kay-retteb les dossiers b l-ordre alphabétique mn `0` 7tal `5` :

| Indice | Nom f l-dossier | Ma3naha | Fissuré ? (`CRACKED_CLASS_INDICES`) |
|---|---|---|---|
| `0` | `chaussee_fissuree` | Tri9 / trottoir fih cha9 | ✅ Oui (`0`) |
| `1` | `chaussee_non_fissuree` | Tri9 / trottoir s7i7 | ❌ Non |
| `2` | `mur_fissure` | 7it fih cha9 | ✅ Oui (`2`) |
| `3` | `mur_non_fissure` | 7it s7i7 | ❌ Non |
| `4` | `tablier_fissure` | Pont / tablier fih cha9 | ✅ Oui (`4`) |
| `5` | `tablier_non_fissure` | Pont / tablier s7i7 | ❌ Non |

* **Astuce mohimma:** Melli kan-bghiw n-7esbo score binaire (*fissuré* vs *non fissuré*), kan-jm3o ghir les probabilités dyal `(0, 2, 4)` : `P(fissure) = P(0) + P(2) + P(4)`.

---

## 3. L-Mochkil l-kbir dyal SDNET2018 w Kifach 7ellinah (Contrainte **C4**)

Dataset **SDNET2018** l-asli fih **56 092 morceaux (`256×256`)**, walakin fih **jouj d l-mafahim khass t-3refhom mzyan** :

### A. L-mochkil 1 : Déséquilibre kbir (Imbalance)
F l-brut kayn ghir `2 025` image dyal `tablier_fissure` (`CD`), moqabil `21 726` image dyal `chaussee_non_fissuree` (`UP`)!
* Ila khdemti bihom bla équilibrage, l-modèle kay-t3ellem y-goul dima « non fissuré » bach y-jib accuracy 3alya b l-ghoch.

### B. L-mochkil 2 : Data Leakage (Tasarrub d l-ma3loumat)
Dak 56 092 morceaux ma jawch mn 56 092 tswira mkhtalfa — **khrejohom mn ghir 230 tswira kbira** (`54` tabliers `D`, `72` murs `W`, `104` chaussées `P`) li t-9ett3o l-tuiles (`7001-1.jpg`, `7001-2.jpg`...).
* **W l-fakh l-khatir:** Les tuiles fissurées (`CD`) w non fissurées (`UD`) **jaw mn NAFS 54 tswira l-asliya!**
* Ila derti split 3achwa2i (random), tuile `7001-1` kat-mchi l-`train` w jaret-ha `7001-2` (nafs l-7it, nafs l-dhel, nafs l-loun!) kat-mchi l-`test`! L-modèle kay-7fed l-7it machi l-cha9, w kay-3tik faux score de 98%.

### C. L-7el dyalna f `scripts/prepare_sdnet2018.py` :
1. **7iyedna doublons exacts b `MD5`:** t-mes7o `13` images m-3awdin.
2. **Groupement par photo mère (`surface + base_id`, ex: `D_7001`):** **tous les morceaux** dyal nafs tswira l-asliya (swa fissuré wla non fissuré!) kay-b9aw mjmou3in f split wahed (`160` photos f `train`, `35` f `val`, `35` f `test`).
3. **Équilibrage strict:** khdina nafs l-3adad f les 6 classes :
   * **`train` :** `1 447 × 6 = 8 682` images *(≤ 12 000 kima m-tloub f l-PDF)*
   * **`val` :** `305 × 6 = 1 830` images
   * **`test` :** `270 × 6 = 1 620` images
4. **Vérification automatique (`verify_c4_split_disjointness`):** kat-vérifier b-lli **`0` photo d'origine** w **`0` MD5** m-chtarek bin `train`, `val`, w `test`.

---

## 4. L-Far9 bin `train`, `val`, w `test` (+ Early Stopping & Temperature)

### L-mitale b l-imti7an :
* **`train` (8 682):** L-kour w l-ktouba li kat-9ra mnhom.
* **`val` (1 830):** L-imti7anat t-tajribiya (devoirs blancs).
* **`test` (1 620):** L-imti7an l-watani / final (ma kat-chofo 7ta kat-kmmel koulchi!).

### Kifach kay-tkhdem `val` f `01_train_vision_models.ipynb` ?
1. **F tali dyal kolla Epoch *(Early Stopping + Checkpointing)* :**
   * L-modèle kay-t3ellem (`loss.backward()`) **GHIR 3la `train`**.
   * F akhir kolla epoch, kan-dowzo lih mini-test 3la **`val`** b `with torch.no_grad():` (ya3ni bla ma y-t3ellem mnno!).
   * Ila `val_macro_f1` fat a7san score qdim → kan-sauvegardiw **`best.pt`** w `no_improve = 0`.
   * Ila b9a **`PATIENCE = 5`** epochs bla ta7asson → kay-7bes (`break`) automatiquement bach ma y-dirch **Overfitting**.
2. **Mn ba3d ma y-sali l-entraînement *(Calibration Post-hoc f < 1s)* :**
   * **Temperature `T = 1.4108` ma kat-tbeddelch f les epochs!**
   * Kat-7seb **marra we7da mn ba3d ma y-sali l-entraînement**, 3la l-modèle l-fiji (`pretrained_best.pt`) b-istikhdam **`val` bo7do** (algorithme `L-BFGS`).
   * Kat-9sem l-logits 3la `1.4108` qbel `Softmax` bach t-ne9es l-confiance l-mubalagh fiha (*overconfidence*, ex: 99.9% → pourcentage sadi9), **bla ma t-beddel l-classe prédit (`argmax`)**!
   * W 3la **`val`** nit kan-regliw seuils dyal Doute (`tau_msp`, `tau_entropy`, `tau_energy`, `tau_cos_dist`, `tau_blur`).

---

## 5. Détails teqniyin dyal pré-traitement (`data.py` & `tiling.py`)
* **Taille native `256×256`:** Ma hbbatnach l-`224×224` bach l-ch9a9at r9a9 (`0.06 mm`) ma y-dhebbouch.
* **Normalisation ImageNet:** `(mean=(0.485, 0.456, 0.406), std=(0.229, 0.224, 0.225))` — obligatoire bach `ResNet-34` (pré-entraîné 3la ImageNet) y-fhem l-alwan mzyan.
* **Fix RGB & EXIF:** F `external_50`, l9ina `mur_non_fissure_08.jpg` kant **noir & blanc (`L`, 1 canal)**. L-code kay-dir `ImageOps.exif_transpose(img).convert("RGB")` bach dima y-khrjo 3 canaux `RGB` b-orientation s7i7a.

---

## 6. As'ila dyal l-Jury (Soutenance) & L-Ijabate dyalhom

1. **Q : 3lach jme3tou `CD` w `UD` ta7t nafs `parent_photo_id` (`D_7001`) f blasset `CD_7001` w `UD_7001` ?**
   * **R :** Hit f SDNET2018, les tuiles fissurées (`CD`) w non fissurées (`UD`) kharjo mn nafs 54 tswira l-asliya. Ila ferre9nahom, nafs tswira kat-dkhol f `train` w f `test` (data leakage), w hada mkhalef l-contrainte **C4**.
2. **Q : 3lach ma st3meltouch `test` bach t-khtaro seuil dyal doute ?**
   * **R :** Hit f page 5 dyal l-cahier des charges mamnou3 n-regliw 7ta chi paramètre 3la `test`. Kolchi t-regla 3la `val` (`1 830` images) bach l-évaluation 3la `test` w `doubt_20` t-bqa sadi9a 100 %.
3. **Q : Wach `Temperature T = 1.4108` kat-beddel l-Accuracy wla Macro-F1 dyal `ResNet-34` ?**
   * **R :** La, kat-9sem ghir l-logits 3la ra9m mojab (`1.4108`), donc tartib dyal les classes (`argmax`) ma kay-tbeddelch — Accuracy w F1 kay-b9aw homma nit (`0.8636`), ghir l-probabilités kay-weliw m-calibréyin bach Doute (**F4**) y-khdem mzyan.
