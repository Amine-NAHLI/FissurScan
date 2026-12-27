# Chapitre 6 : Les Résultats, Métriques & Analyse d'Erreurs (`02_eval_tiling_gradcam_errors.ipynb`)

Had l-fichier kay-jma3 koulchi li dwina 3lih f **Partie 6** b darija nichan — les scores officiels mn [02_eval_tiling_gradcam_errors.ipynb](file:///D:/FissurScan/notebooks/02_eval_tiling_gradcam_errors.ipynb) w t-tahlil dyal l-akhta2 l-soutenance.

---

## 1. Benchmark Officiel 3la `sdnet2018_balanced/test` (`1 620` tswira — `C3`)

Mn [comparison_table.csv](file:///D:/FissurScan/shared_docs/vision/comparison_table.csv), [per_class_f1.csv](file:///D:/FissurScan/shared_docs/vision/per_class_f1.csv), w [confusion_matrices_test.png](file:///D:/FissurScan/shared_docs/vision/confusion_matrices_test.png) :

| Modèle | Params / Taille | `test_accuracy` | `test_macro_f1` | Objectif `C3` | `Binary Crack-F1` | Latence (`CPU / GPU`) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`CrackCNN`** *(scratch)* | `390 438` (`1.50 MB`) | `0.7222` | **`0.7195`** | `≥ 0.50` ✅ | `0.7216` (`Prec 0.8140`, `Rec 0.6481`) | `125.41 / 2.78 ms` |
| **`ResNet-34`** *(pré-entraîné)* | `21 287 750` (`81.34 MB`) | **`0.8636`** | **`0.8636`** | `≥ 0.70` ✅ | **`0.8735`** (`Prec 0.9254`, `Rec 0.8272`) | `412.22 / 13.88 ms` |

### Détail par classe (`F1`) :
| Classe | `CrackCNN` | **`ResNet-34`** |
| :--- | :--- | :--- |
| `chaussee_fissuree` | `0.6682` | **`0.9004`** |
| `chaussee_non_fissuree` | `0.7299` | **`0.8746`** |
| `mur_fissure` | `0.7754` | **`0.8794`** |
| `mur_non_fissure` | `0.7629` | **`0.8869`** |
| `tablier_fissure` | `0.6598` | **`0.8112`** |
| `tablier_non_fissure` | `0.7209` | **`0.8291`** |

* **`ResNet-34` rbe7 f les 6 classes kamlin** w 7essen **Binary Crack Recall** mn `64.81 %` l **`82.72 %`**.

---

## 2. Test de Doute `doubt_20` (`F4`)

Mn [doubt_20_results.csv](file:///D:/FissurScan/shared_docs/vision/doubt_20_results.csv) & [doubt_20_breakdown.png](file:///D:/FissurScan/shared_docs/vision/doubt_20_breakdown.png) :
* **`MSP-only`** *(proba max bo7dha)* : **`12 / 20`** ❌ (`5/7` floues, `5/6` hors_sujet, `2/7` sans_beton — ta7t objectif `14/20`).
* **`Multi-signal OOD + Blur`** *(5 Gardiens)* : **`19 / 20`** ✅ (`7/7` floues, `7/7` sans_beton, `5/6` hors_sujet).

---

## 3. Généralisation & Domain Gap 3la `external_50`

Mn [external_50_results.csv](file:///D:/FissurScan/shared_docs/vision/external_50_results.csv) :
* **Scores (`tile_size = 256`) :** `6-cls Acc = 0.3000`, `Macro-F1 = 0.1717`, **`Binary Crack-F1 = 0.6667`**.
  * *Ablation `tile_size = 512` :* `Macro-F1` tle3 chwiya mn `0.1717` l **`0.1863`**.
* **Domain Gap (`SDNET test` vs `external_50`) :** `0.8636 - 0.1717 =` **`+0.6919`**.
* **Tafsil par source :**
  * **`HU_InfraCracks` (`mur_fissure`, `8` photos DSLR) :** **`87.5 %` 6-cls / `100 %` binary**.
  * **`Wikimedia` (`24` photos) :** `33.3 %` 6-cls / `33.3 %` binary (`8/8` `chaussee_fissuree` s7a7, walakin `8/8` `chaussee_non_fissuree` + `8/8` `mur_non_fissure` khdaw faux positifs).
  * **`BD5` (`18` ponts) :** `0 %` 6-cls / **`50 %` binary** (`9/9` ponts fissurés t-katchfaw fissurés walakin b smiyat `chaussee` wla `mur`).
* **Points importants :**
  1. **`25 / 25` (`100 %` Recall binaire)** mn tsawer fissurées dyal `external_50` t-katchfaw!
  2. **`46 / 50`** mn `external_50` t-signalew **`is_doubtful = True`** mn `OODCalibrator` (ya3ni l-système 3ref beli had tsawer b3ad 3la domaine SDNET2018!).

---

## 4. Analyse d'Erreurs (`256` erreurs — Top 15 f [error_analysis_top15.csv](file:///D:/FissurScan/shared_docs/vision/error_analysis_top15.csv) & [error_analysis_top15_gradcam.png](file:///D:/FissurScan/shared_docs/vision/error_analysis_top15_gradcam.png))

### A. L-akhta2 f `external_50` (Top 15 par confiance) :
1. **`joint_ou_tache_faux_positif` (`10 / 15`) :**
   * Joints de dilatation f trottoirs propres (`chaussee_non_fissuree_04/05/08.jpg`), lignes de coffrage / dhel f murs (`mur_non_fissure_03/04/05/08.jpg`).
   * Hit f `pipeline.py` **ghir `1` tuile ghalṭa mn `48`–`80`** kat-rje3 l-photo kamla `fissuree`!
2. **`confusion_de_support` (`5 / 15`) :**
   * Ch9a9at 7a9i9iyin walakin t-khellet nou3 l-binaa (`tablier_fissure_07` → `mur_fissure`, `tablier_fissure_09` → `chaussee_fissuree`, `mur_fissure_01` → `chaussee_fissuree`).
   * *Sabab :* Crop `256×256` dyal béton rmadi m-zoomi kay-chbeh l-ba3ḍo bla contexte global.

### B. Fissures manquées f `SDNET test` ([confusion_matrices_test.png](file:///D:/FissurScan/shared_docs/vision/confusion_matrices_test.png)) :
* **`CrackCNN` :** Flet `108` `chaussee_fissuree`, `102` `tablier_fissure`, w `60` `mur_fissure` (ch9a9at r-r9a9 foug surfaces 7erchin).
* **`ResNet-34` :** Neqqes hom l-`31` `chaussee_fissuree`, `64` `tablier_fissure`, w `39` `mur_fissure`.

*(W chouf [gradcam_showcase.png](file:///D:/FissurScan/shared_docs/vision/gradcam_showcase.png) l-mitalat dyal Grad-CAM 3la TP, Missed Crack, False Positive, Doubt, w Photo kbira).*

---

## 5. As'ila dyal l-Jury (Soutenance) 3la Chapitre 6

1. **Q : 3lach l-score ta7 mn `0.8636` 3la `SDNET test` l-`0.1717` 3la `external_50` ?**
   * **R :** 3 asbab wadh7in: **(1) Domain Shift** (SDNET2018 tsawer campus Amérique qrab vs photos DSLR/téléphone l-waqi3 b échelles mkhtalfa; ablating `tile_size=512` tle3 l `0.1863`), **(2) Faux positifs 3la joints & coffrage** (`10/15` top errors — 1 tuile ghalṭa mn 80 kat-qleb l-photo kamla), w **(3) Confusion de support** (`5/15` — crop `256×256` bla contexte). Walakin **`25/25` (`100 %`) mn l-fissures t-katchfaw**, w `46/50` t-signalew `is_doubtful = True`!
2. **Q : Kifach n-qadro n-7essno `external_50` f l-mostaqbal ?**
   * **R :** N-zido tsawer b joints négatifs (hard negative mining) f `train`, w n-zido étape multi-échelle / contextuelle wla seuil dyal `cracked_tile_count` (ex: `≥ 2` tuiles f blasset `1` seule) 3la 7ssab tolérance.
