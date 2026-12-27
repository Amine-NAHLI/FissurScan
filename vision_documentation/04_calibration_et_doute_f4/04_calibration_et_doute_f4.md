# Chapitre 4 : La Calibration (`Temperature Scaling`) & La Détection de Doute (`F4`)

Had l-fichier kay-jma3 koulchi li dwina 3lih f **Partie 4** b darija nichan — kifach kan-regliw tiqa dyal l-modèle (`Temperature Scaling`) w kifach kan-katchfiw tsawer li khasshom alerte **« Doute » (`F4`)** f [calibration.py](file:///D:/FissurScan/backend/vision/calibration.py).

---

## 1. L-Mochkil : L-Modèle kay-kdeb b « Tiqa Zayda »
Un réseau dyal 6 classes ma kay-3refch y-goul *« Ma 3reftch »*.
Ila 3titih tswira dyal **zift (asphalte)**, **khechb**, **bureau**, wla tswira **m-dhebba (`floue`)**, `Softmax` kat-jbro y-khtar classe mn 6 w kay-qder y-goul lik *« chaussée fissurée 92 % »*.

**Exigence `F4` (Cahier des charges) :** Ta7t seuil d tiqa, l'app khassha t-goul **« Doute — sewwer mn qrib wla dir contrôle visuel »** (objectif : **`≥ 14 / 20`** 3la `doubt_20`).

---

## 2. Chnou huwa `Softmax` ?
Akhir couche (`Linear`) f `ResNet-34` kat-khrej **6 scores bruts (*logits*)** (ex: `[-1.2, -0.5, +3.8, +1.1, -1.8, -2.1]`).
**`Softmax`** kat-7ewel hadok 6 ar9am l **6 POURCENTAGES** :
1. Kolla pourcentage bin **`0 %` w `100 %`**.
2. **Majmou3hom b-6 = `100 %` (`1.0`).**
3. Akbar score kay-akhod akbar pourcentage *(ex: `+3.8` → `91.3 %`)*.

---

## 3. Mar7ala 1 : `Temperature Scaling` (`T = 1.4108`) — *N-rje3o l-pourcentages sadiqin*

Mor ma sala l-entraînement dyal `ResNet-34`, khdina **`val` (`1 830` tswira)** bo7dha w 7sebna raqm wahed smiyto **`Temperature` (`T = 1.4108`)** b `L-BFGS` (`TemperatureScaler.fit`, `max_iter=100`).

* **Chnou kat-dir ?** Kat-9sem kolla `logit` 3la `1.4108` qbel `Softmax` (`logits / T`).
* **L-fayda :** Kat-naqqes l-confiance l-mubalagh fiha (*overconfidence*) bla ma t-beddel tartib dyal les classes (`argmax`)!
* **N-natija 3la `val` ([vision_config.json](file:///D:/FissurScan/models/vision/vision_config.json)) :**

| Métrique 3la `val` | Qbel `T` (`T = 1.0`) | Mor `T = 1.4108` | Chnou wqa3 ? |
| :--- | :--- | :--- | :--- |
| **`ECE`** *(ghalat dyal calibration)* | `0.0392` | **`0.0250`** | **Hbet b `-36 %`!** *(t-tiqa welat sadiqa)* |
| **`NLL`** | `0.3979` | **`0.3763`** | T-7essen |
| **`Brier`** | `0.2140` | **`0.2129`** | T-7essen |
| **`Accuracy`** | `0.8612` | **`0.8612`** | **Bqat hiya hiya 100 %!** |

---

## 4. Mar7ala 2 : Les **5 Gardiens** dyal Doute (`OODCalibrator`)

### 3lach signal wahed (`MSP` = akbar proba) ma kfach ?
Ila qelna ghir *« ila akbar pourcentage < 54.5 % = Doute »*, jebna ghir **`12 / 20`** 3la `doubt_20` ❌ (hit f `sans_beton`, zift w r-remla kay-chebho l-tri9 w kay-akhdo proba 3alya → `MSP` qbed ghir `2/7`!).

Dakchi 3lach b-nina **5 gardiens (5 signaux)** f [calibration.py](file:///D:/FissurScan/backend/vision/calibration.py) — ila saqṭet tswira 3end **GHIR WA7ED** fihom → **🚨 Doute!**

| Gardien (Signal) | Chnou kay-raqeb b-darija ? | Seuil (calibré 3la `train+val`) | Chnou kay-qbed ? |
| :--- | :--- | :--- | :--- |
| **1. `MSP`** *(Max Softmax Prob)* | Ch7al akbar pourcentage mn `Softmax` ? | **`< 0.5452`** *(aḍ3af 5 % f `val`)* | T-taraddod (l-modèle ma m-te2ekkedch) |
| **2. `Norm Entropy`** | Wach l-pourcentages m-chettin bin 6 classes ? | **`> 0.4422`** *(a3la 5 % f `val`)* | T-talf (ex: `22% / 20% / 18%...`) |
| **3. `Energy`** | Wach l-logits qbel Softmax m-che3lin wla d3af kamlin ? | **`> -4.3209`** *(a3la 5 % f `val`)* | Tsawer ma kay-che3lo 7ta classe qbel Softmax |
| **4. `Min Cos Dist`** 🔥 | B-ch7al « fiche d'identité `512`-d » b3ida 3la **les 6 fiches modèles (`class_centroids`) dyal béton f `train`** ? | **`> 0.1779`** *(a3la 5 % f `val`)* | **Machi béton!** *(qbed **`7/7`** f `sans_beton`: zift, khechb, toub, 7did, remla...)* |
| **5. `Sharpness`** *(Laplacien)* | Wach l-7wafi 7addin wla tswira m-dhebba ? | **`< 0.00142`** *(1 % aḍ3af f `val × 0.5`)* | Tsawer **m-dhebbin (`floues`)** |

### Kifach kay-t-7seb `Min Cos Dist` (Gardien 4) ?
1. Mn `train` (`8 682` tsawer), kharrejna **`class_centroids`** : **6 fiches d'identité moyennes** (`512`-d, normalisées L2 — we7da l-kolla classe dyal béton) w khbinahom f `vision_config.json`.
2. Melli kat-ji tswira jdida, kan-khrejjo l-fiche dyalha b `extract_features()` w kan-9arnoha m3a dak **6 fiches modèles** :
   $$\text{Min Cos Dist} = 1 - \max(\text{chabaha m3a 6 classes})$$
3. Ila qriba l-bton (`ex: 0.08`) → béton s7i7 ✅. Ila b3ida (`> 0.1779`, ex: `0.28` 3la khechb) → **machi béton (🚨 Doute)**!

### Mnin jaw had l-ar9am (`0.5452`, `0.4422`, `-4.3209`, `0.1779`, `0.00142`) ?
* **MA 7ettinahomch b l-yed w ma cheffnach `test` wla `doubt_20`!**
* Kolhom kharjo b `np.quantile(..., 0.05 / 0.95 / 0.01)` **GHIR 3la `val` (`1 830` tsawer)**.
* Mital : **`54.52 %` (`0.545157`)** huwa l-5ème percentile dyal `val` — ya3ni **`95 %` dyal tsawer l-bton f `val` kay-futo `54.52 %`**, w ghir aḍ3af `5 %` li kay-ti7o ta7to.

### Qanoun dyal Tuile vs Photo Kbiira :
* **Tuile (`256×256`) :** Kat-t-sejel **Doute** ila tche3el **AY wahed** mn 5 gardiens (`OR`).
* **Photo kbiira :** Kat-akhod alerte **`Doute (F4)`** ila kan **`≥ 40 %` (`photo_doubt_ratio_thresh = 0.40`)** mn les tuiles dyalha fihom Doute.

---

## 5. N-Nata2ij 3la `doubt_20` ([doubt_20_results.csv](file:///D:/FissurScan/shared_docs/vision/doubt_20_results.csv))

| Méthode | `floues` (7) | `sans_beton` (7) | `hors_sujet` (6) | Total (Target `≥ 14/20`) |
| :--- | :--- | :--- | :--- | :--- |
| **`MSP-only`** *(Gardien 1 bo7do)* | `5 / 7` | `2 / 7` ❌ | `5 / 6` | **`12 / 20`** ❌ |
| **`Multi-signal OOD + Blur`** *(5 Gardiens)* | **`7 / 7`** ✅ | **`7 / 7`** ✅ | **`5 / 6`** ✅ | **`19 / 20`** ✅ |

*(L-image l-wa7ida li fletat `hors_sujet_02.jpg` jabet `doubt_ratio = 0.333`, qriba l-seuil `0.40`).*

---

## 6. As'ila dyal l-Jury (Soutenance) 3la Chapitre 4

1. **Q : Mnin jebtou seuil `54.5 %` (`0.5452`) ?**
   * **R :** Machi seuil 3achwa2i b l-yed; huwa l-**5ème percentile (`quantile 0.05`)** dyal les prédictions calibrées 3la `val` (`1 830` images), ya3ni 95 % dyal tsawer l-bton f `val` kay-kono foq `54.5 %` — w hadchi bla 7ta fuite mn `test` wla `doubt_20`.
2. **Q : 3lach `MSP` bo7do ma kfach w zadto `Cosine Distance` ?**
   * **R :** Hit `MSP` kay-3ber ghir chkon rbe7 bin 6 classes; 3la zift wla remla (`sans_beton`), `ResNet-34` kay-3ti proba 3alya (qbed ghir `2/7`!). `Min Cos Dist` kat-9aren embedding `512`-d m3a les `6 class_centroids` dyal `train`, fa-kat-katchfi `7/7` mn `sans_beton`.
3. **Q : Wach `Temperature = 1.4108` beddlat Accuracy dyal `ResNet-34` ?**
   * **R :** La, Accuracy bqat `86.12 %` 3la `val` (w `86.36 %` 3la `test`); `Temperature` kat-9sem ghir logits 3la `1.4108` bach t-ne9es `ECE` mn `0.0392` l-`0.0250` (`-36 %`) w t-qadd les probabilités l-F4.
