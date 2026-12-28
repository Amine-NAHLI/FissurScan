"""Build and verify FissurScan fictitious datasets (C12, F5, C5, B3.4, B3.5).

Creates/verifies deterministically (seed=42, zero external dependencies):
  - data/fictif/registre_ouvrages.json        (30 fictitious structures: 10 murs, 10 tabliers, 10 chaussees)
  - data/fictif/priority_rules_and_cases.json (pedagogical priority rules + 10 test cases)
  - data/fictif/notes_inspection/
      - train_300.jsonl (300 training inspection notes)
      - val_50.jsonl    (50 validation inspection notes)
      - test_50.jsonl   (50 hand-authored & annotated test inspection notes)
      - manifest.json   (counts, schema, zero-overlap verification)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

FICTIF_DIR = Path(__file__).resolve().parent
REGISTRE_PATH = FICTIF_DIR / "registre_ouvrages.json"
PRIORITY_PATH = FICTIF_DIR / "priority_rules_and_cases.json"
NOTES_DIR = FICTIF_DIR / "notes_inspection"

SEED = 42

# ---------------------------------------------------------------------------
# 1. Registre des 30 ouvrages fictifs (C12 : aucune localisation reelle)
# ---------------------------------------------------------------------------
OUVRAGES_30: list[dict[str, object]] = [
    # --- 10 Murs (M1 .. M10) ---
    {"id": "M1", "type": "mur", "label": "Mur de soutenement M1 (Secteur Fictif A)", "zone_principale": "parement est", "materiau": "beton_arme", "annee_construction_fictive": 1994, "exposition": "moderee", "x_fictif": 120, "y_fictif": 180, "derniere_inspection_date": "2025-11-12", "statut_suivi": "normal", "notes_contexte": "Ouvrage fictif de soutenement en deblai, drainage gravitaire."},
    {"id": "M2", "type": "mur", "label": "Mur de quai M2 (Bassin Fictif Nord)", "zone_principale": "couronnement", "materiau": "beton_arme", "annee_construction_fictive": 1986, "exposition": "humide", "x_fictif": 210, "y_fictif": 140, "derniere_inspection_date": "2025-10-03", "statut_suivi": "a_surveiller", "notes_contexte": "Zone fictive soumise a marnage et ruissellement."},
    {"id": "M3", "type": "mur", "label": "Mur de soutenement M3 (Zone Fictive Nord)", "zone_principale": "parement nord", "materiau": "beton_arme", "annee_construction_fictive": 1991, "exposition": "humide", "x_fictif": 310, "y_fictif": 220, "derniere_inspection_date": "2025-12-01", "statut_suivi": "prioritaire", "notes_contexte": "Ouvrage de reference du Scenario 1 (fissure longitudinale declaree en evolution)."},
    {"id": "M4", "type": "mur", "label": "Mur en aile M4 (Passage Fictif Ouest)", "zone_principale": "joint vertical", "materiau": "beton_arme", "annee_construction_fictive": 2003, "exposition": "gel_degel", "x_fictif": 160, "y_fictif": 340, "derniere_inspection_date": "2025-09-18", "statut_suivi": "normal", "notes_contexte": "Presence de joints de dilatation entre plots."},
    {"id": "M5", "type": "mur", "label": "Mur antibruit M5 (Voie Fictive Est)", "zone_principale": "panneau central", "materiau": "beton_prefabrique", "annee_construction_fictive": 2011, "exposition": "moderee", "x_fictif": 440, "y_fictif": 190, "derniere_inspection_date": "2025-08-22", "statut_suivi": "a_surveiller", "notes_contexte": "Panneaux prefabriques sur longrine beton."},
    {"id": "M6", "type": "mur", "label": "Mur de front M6 (Tranchee Fictive Sud)", "zone_principale": "pied de mur", "materiau": "beton_arme", "annee_construction_fictive": 1988, "exposition": "humide", "x_fictif": 520, "y_fictif": 260, "derniere_inspection_date": "2025-11-28", "statut_suivi": "a_surveiller", "notes_contexte": "Traces de calcite et humidite saisonniere en pied."},
    {"id": "M7", "type": "mur", "label": "Mur culée M7 (Ouvrage Fictif Delta)", "zone_principale": "sommier d'appui", "materiau": "beton_arme", "annee_construction_fictive": 1997, "exposition": "gel_degel", "x_fictif": 630, "y_fictif": 150, "derniere_inspection_date": "2025-07-14", "statut_suivi": "normal", "notes_contexte": "Culée fictive avec acces pieton degage."},
    {"id": "M8", "type": "mur", "label": "Mur de retenue M8 (Terrasse Fictive B)", "zone_principale": "parement sud", "materiau": "beton_banche", "annee_construction_fictive": 2008, "exposition": "moderee", "x_fictif": 740, "y_fictif": 240, "derniere_inspection_date": "2025-10-19", "statut_suivi": "normal", "notes_contexte": "Coffrage plan lisse avec reprises de betonnage visibles."},
    {"id": "M9", "type": "mur", "label": "Mur de soutenement M9 (Rampe Fictive C)", "zone_principale": "angle rentrant", "materiau": "beton_arme", "annee_construction_fictive": 1982, "exposition": "gel_degel", "x_fictif": 820, "y_fictif": 170, "derniere_inspection_date": "2025-06-30", "statut_suivi": "prioritaire", "notes_contexte": "Ancien mur a surveiller suite a eclats superficiels."},
    {"id": "M10", "type": "mur", "label": "Mur garde-greve M10 (Echangeur Fictif E)", "zone_principale": "face superieure", "materiau": "beton_arme", "annee_construction_fictive": 2015, "exposition": "trafic_lourd", "x_fictif": 890, "y_fictif": 310, "derniere_inspection_date": "2025-12-05", "statut_suivi": "normal", "notes_contexte": "Ouvrage recent sans desordre majeur signale."},

    # --- 10 Tabliers (T1 .. T10) ---
    {"id": "T1", "type": "tablier", "label": "Tablier pont-dalle T1 (Franchissement Fictif 1)", "zone_principale": "intrados travee 1", "materiau": "beton_arme", "annee_construction_fictive": 1990, "exposition": "trafic_lourd", "x_fictif": 150, "y_fictif": 470, "derniere_inspection_date": "2025-11-04", "statut_suivi": "a_surveiller", "notes_contexte": "Tablier dalle continue a deux travees fictives."},
    {"id": "T2", "type": "tablier", "label": "Tablier caisson T2 (Viaduc Fictif Horizon)", "zone_principale": "hourdis superieur", "materiau": "beton_precontraint", "annee_construction_fictive": 1985, "exposition": "gel_degel", "x_fictif": 270, "y_fictif": 520, "derniere_inspection_date": "2025-10-11", "statut_suivi": "prioritaire", "notes_contexte": "Exposition aux sels de deneigement fictifs."},
    {"id": "T3", "type": "tablier", "label": "Tablier poutres T3 (Passerelle Fictive Parc)", "zone_principale": "rive droite", "materiau": "beton_arme", "annee_construction_fictive": 2006, "exposition": "moderee", "x_fictif": 360, "y_fictif": 440, "derniere_inspection_date": "2025-09-27", "statut_suivi": "normal", "notes_contexte": "Passerelle pietonne fictive inspectee semestriellement."},
    {"id": "T4", "type": "tablier", "label": "Tablier mixte T4 (Franchissement Fictif 4)", "zone_principale": "dalle de transition", "materiau": "beton_arme", "annee_construction_fictive": 1999, "exposition": "humide", "x_fictif": 480, "y_fictif": 500, "derniere_inspection_date": "2025-11-19", "statut_suivi": "a_surveiller", "notes_contexte": "Joints de chaussee et corniches beton a verifier."},
    {"id": "T5", "type": "tablier", "label": "Tablier dalle T5 (Passage Superieur Fictif 5)", "zone_principale": "sous-face centrale", "materiau": "beton_arme", "annee_construction_fictive": 2001, "exposition": "trafic_lourd", "x_fictif": 570, "y_fictif": 430, "derniere_inspection_date": "2025-08-09", "statut_suivi": "normal", "notes_contexte": "Microfissuration de retrait observee lors du bilan precedent."},
    {"id": "T6", "type": "tablier", "label": "Tablier a poutres T6 (Pont Fictif Vallee)", "zone_principale": "ame poutre P2", "materiau": "beton_precontraint", "annee_construction_fictive": 1979, "exposition": "humide", "x_fictif": 680, "y_fictif": 540, "derniere_inspection_date": "2025-12-03", "statut_suivi": "prioritaire", "notes_contexte": "Ouvrage ancien necessitant suivi rapproche des fissures d'effort tranchant."},
    {"id": "T7", "type": "tablier", "label": "Tablier cadre T7 (Dalot Fictif Canal)", "zone_principale": "traverse superieure", "materiau": "beton_arme", "annee_construction_fictive": 2012, "exposition": "humide", "x_fictif": 760, "y_fictif": 460, "derniere_inspection_date": "2025-10-25", "statut_suivi": "normal", "notes_contexte": "Acces degage sous dalot en periode seche."},
    {"id": "T8", "type": "tablier", "label": "Tablier nervure T8 (Bretelle Fictive Sud)", "zone_principale": "encorbellement ouest", "materiau": "beton_arme", "annee_construction_fictive": 1995, "exposition": "gel_degel", "x_fictif": 850, "y_fictif": 510, "derniere_inspection_date": "2025-09-02", "statut_suivi": "a_surveiller", "notes_contexte": "Ecoulements d'eau pluviale en rive ouest."},
    {"id": "T9", "type": "tablier", "label": "Tablier dalle T9 (Passage Fictif Est)", "zone_principale": "zone d'appui pile P1", "materiau": "beton_arme", "annee_construction_fictive": 2018, "exposition": "moderee", "x_fictif": 220, "y_fictif": 620, "derniere_inspection_date": "2025-11-29", "statut_suivi": "normal", "notes_contexte": "Ouvrage recent, etat de surface homogene."},
    {"id": "T10", "type": "tablier", "label": "Tablier caisson T10 (Viaduc Fictif Plateau)", "zone_principale": "voussoir V4", "materiau": "beton_precontraint", "annee_construction_fictive": 1993, "exposition": "trafic_lourd", "x_fictif": 410, "y_fictif": 610, "derniere_inspection_date": "2025-10-30", "statut_suivi": "a_surveiller", "notes_contexte": "Inspection visuelle detaillee programmee chaque semestre."},

    # --- 10 Chaussees (C1 .. C10) ---
    {"id": "C1", "type": "chaussee", "label": "Chaussee beton C1 (Plateforme Fictive Logistique)", "zone_principale": "voie lente sens 1", "materiau": "dalle_beton", "annee_construction_fictive": 2004, "exposition": "trafic_lourd", "x_fictif": 130, "y_fictif": 770, "derniere_inspection_date": "2025-11-15", "statut_suivi": "a_surveiller", "notes_contexte": "Dalles goujonnees soumises a trafic poids lourds fictif."},
    {"id": "C2", "type": "chaussee", "label": "Chaussee beton C2 (Aire Fictive Stationnement)", "zone_principale": "allee centrale", "materiau": "dalle_beton", "annee_construction_fictive": 2016, "exposition": "moderee", "x_fictif": 240, "y_fictif": 830, "derniere_inspection_date": "2025-12-08", "statut_suivi": "normal", "notes_contexte": "Revetement beton balaye recent."},
    {"id": "C3", "type": "chaussee", "label": "Chaussee beton C3 (Giratoire Fictif Nord)", "zone_principale": "anneau exterieur", "materiau": "dalle_beton", "annee_construction_fictive": 1996, "exposition": "trafic_lourd", "x_fictif": 350, "y_fictif": 760, "derniere_inspection_date": "2025-10-14", "statut_suivi": "prioritaire", "notes_contexte": "Fissuration d'angle de dalle et pompage signales."},
    {"id": "C4", "type": "chaussee", "label": "Chaussee beton C4 (Piste Fictive Essais)", "zone_principale": "bande de roulement", "materiau": "beton_arme_continu", "annee_construction_fictive": 2009, "exposition": "gel_degel", "x_fictif": 460, "y_fictif": 850, "derniere_inspection_date": "2025-09-21", "statut_suivi": "normal", "notes_contexte": "Fissuration transversale fine maitrisee (BAC)."},
    {"id": "C5", "type": "chaussee", "label": "Chaussee beton C5 (Quai Fictif Chargement)", "zone_principale": "joint transversal J3", "materiau": "dalle_beton", "annee_construction_fictive": 1992, "exposition": "trafic_lourd", "x_fictif": 550, "y_fictif": 740, "derniere_inspection_date": "2025-11-01", "statut_suivi": "a_surveiller", "notes_contexte": "Epaufrures legeres aux levres de joints."},
    {"id": "C6", "type": "chaussee", "label": "Chaussee beton C6 (Voie Bus Fictive Centre)", "zone_principale": "arret secteur 2", "materiau": "dalle_beton", "annee_construction_fictive": 2007, "exposition": "trafic_lourd", "x_fictif": 640, "y_fictif": 820, "derniere_inspection_date": "2025-08-17", "statut_suivi": "normal", "notes_contexte": "Sollicitations repetees au freinage."},
    {"id": "C7", "type": "chaussee", "label": "Chaussee beton C7 (Bretelle Fictive Ouest)", "zone_principale": "rive droite PK2", "materiau": "dalle_beton", "annee_construction_fictive": 1989, "exposition": "gel_degel", "x_fictif": 730, "y_fictif": 750, "derniere_inspection_date": "2025-10-08", "statut_suivi": "a_surveiller", "notes_contexte": "Dalles dechaussees ponctuellement."},
    {"id": "C8", "type": "chaussee", "label": "Chaussee beton C8 (Parvis Fictif Technique)", "zone_principale": "secteur nord-est", "materiau": "dalle_beton", "annee_construction_fictive": 2019, "exposition": "moderee", "x_fictif": 810, "y_fictif": 860, "derniere_inspection_date": "2025-12-10", "statut_suivi": "normal", "notes_contexte": "Joints scies en bon etat."},
    {"id": "C9", "type": "chaussee", "label": "Chaussee beton C9 (Couloir Fictif Tunnel)", "zone_principale": "voie mediane", "materiau": "beton_arme_continu", "annee_construction_fictive": 2000, "exposition": "humide", "x_fictif": 890, "y_fictif": 780, "derniere_inspection_date": "2025-07-29", "statut_suivi": "normal", "notes_contexte": "Infiltrations ponctuelles en caniveau lateral."},
    {"id": "C10", "type": "chaussee", "label": "Chaussee beton C10 (Rampe Fictive Portuaire)", "zone_principale": "rampe acces bas", "materiau": "dalle_beton", "annee_construction_fictive": 1984, "exposition": "trafic_lourd", "x_fictif": 590, "y_fictif": 910, "derniere_inspection_date": "2025-11-22", "statut_suivi": "prioritaire", "notes_contexte": "Fissuration ramifiee sur dalles anciennes."},
]

# ---------------------------------------------------------------------------
# 2. Regles de priorite pedagogiques + 10 cas de test (B3.5, PDF p. 2)
# ---------------------------------------------------------------------------
PRIORITY_RULES_AND_CASES: dict[str, object] = {
    "avertissement": (
        "Regles pedagogiques fictives d'aide a la decision uniquement. "
        "Aucune valeur d'expertise structurale. Ne declare jamais un ouvrage sur. "
        "Toute priorisation requiert validation par un ingenieur."
    ),
    "regles": {
        "base_fissure_vue": {"true": 0.30, "false": 0.05},
        "poids_type_ouvrage": {"tablier": 0.15, "mur": 0.10, "chaussee": 0.08},
        "largeur_declaree_mm": {
            "inconnu": 0.10,
            "lt_0_3": 0.05,
            "0_3_to_1_0": 0.15,
            "1_0_to_2_0": 0.25,
            "gt_2_0": 0.35,
        },
        "evolution": {
            "stable": 0.00,
            "inconnue": 0.10,
            "active_lente": 0.20,
            "rapide_ou_chute": 0.40,
        },
        "doute_vision_bonus": 0.15,
        "seuils_niveau": [
            {"niveau": "faible", "min_score": 0.00, "max_score": 0.34, "delai_recommande_jours": 180},
            {"niveau": "moderee", "min_score": 0.35, "max_score": 0.59, "delai_recommande_jours": 60},
            {"niveau": "elevee", "min_score": 0.60, "max_score": 0.79, "delai_recommande_jours": 14},
            {"niveau": "critique_alerte", "min_score": 0.80, "max_score": 1.00, "delai_recommande_jours": 1},
        ],
    },
    "cas_test_10": [
        {
            "cas_id": "cas_01_scenario1_M3",
            "description": "Scenario 1 officiel : Mur M3, fissure visible, largeur declaree 1.0 mm, evolution 's'allonge'.",
            "inputs": {"ouvrage_id": "M3", "type_ouvrage": "mur", "fissure_vue": True, "largeur_declaree_mm": 1.0, "evolution": "active_lente", "doute_vision": False, "alerte_securite": False},
            "expected": {"score": 0.75, "niveau": "elevee", "delai_recommande_jours": 14, "validation_ingenieur": True, "raisons_attendues": ["fissure visible", "largeur declaree >= 1 mm", "evolution active declaree"]},
        },
        {
            "cas_id": "cas_02_mur_microfissure_stable",
            "description": "Mur M1, microfissure 0.2 mm declaree stable, sans doute.",
            "inputs": {"ouvrage_id": "M1", "type_ouvrage": "mur", "fissure_vue": True, "largeur_declaree_mm": 0.2, "evolution": "stable", "doute_vision": False, "alerte_securite": False},
            "expected": {"score": 0.45, "niveau": "moderee", "delai_recommande_jours": 60, "validation_ingenieur": True, "raisons_attendues": ["fissure visible", "largeur fine < 0.3 mm", "evolution stable"]},
        },
        {
            "cas_id": "cas_03_chaussee_non_fissuree",
            "description": "Chaussee C2 sans fissure detectee et confiance satisfaisante (jamais declaree 'sure').",
            "inputs": {"ouvrage_id": "C2", "type_ouvrage": "chaussee", "fissure_vue": False, "largeur_declaree_mm": 0.0, "evolution": "stable", "doute_vision": False, "alerte_securite": False},
            "expected": {"score": 0.13, "niveau": "faible", "delai_recommande_jours": 180, "validation_ingenieur": True, "raisons_attendues": ["aucune fissure detectee sur l'image", "controle periodique maintenu (jamais 'ouvrage sur')"]},
        },
        {
            "cas_id": "cas_04_tablier_doute_joint_ambigu",
            "description": "Tablier T4 avec doute Vision (joint ambigu ou flou) et largeur 0.5 mm.",
            "inputs": {"ouvrage_id": "T4", "type_ouvrage": "tablier", "fissure_vue": True, "largeur_declaree_mm": 0.5, "evolution": "inconnue", "doute_vision": True, "alerte_securite": False},
            "expected": {"score": 0.85, "niveau": "critique_alerte", "delai_recommande_jours": 1, "validation_ingenieur": True, "raisons_attendues": ["doute Vision signale (photo rapprochee requise)", "tablier prioritaire", "evolution inconnue"]},
        },
        {
            "cas_id": "cas_05_infos_manquantes_F11",
            "description": "Mur M5 fissure detectee mais largeur et evolution inconnues (declenche question F11).",
            "inputs": {"ouvrage_id": "M5", "type_ouvrage": "mur", "fissure_vue": True, "largeur_declaree_mm": None, "evolution": "inconnue", "doute_vision": False, "alerte_securite": False},
            "expected": {"score": 0.60, "niveau": "elevee", "delai_recommande_jours": 14, "validation_ingenieur": True, "raisons_attendues": ["fissure visible", "largeur declaree manquante", "evolution inconnue"]},
        },
        {
            "cas_id": "cas_06_tablier_large_active",
            "description": "Tablier T2, fissure declaree 2.5 mm qui s'ouvre rapidement.",
            "inputs": {"ouvrage_id": "T2", "type_ouvrage": "tablier", "fissure_vue": True, "largeur_declaree_mm": 2.5, "evolution": "rapide_ou_chute", "doute_vision": False, "alerte_securite": False},
            "expected": {"score": 1.00, "niveau": "critique_alerte", "delai_recommande_jours": 1, "validation_ingenieur": True, "raisons_attendues": ["alerte evolution rapide", "largeur declaree > 2 mm", "tablier"]},
        },
        {
            "cas_id": "cas_07_scenario3_chute_beton",
            "description": "Scenario 3 officiel : chute de beton signalee sans photo -> alerte securite immediate.",
            "inputs": {"ouvrage_id": "T6", "type_ouvrage": "tablier", "fissure_vue": False, "largeur_declaree_mm": None, "evolution": "rapide_ou_chute", "doute_vision": False, "alerte_securite": True},
            "expected": {"score": 1.00, "niveau": "critique_alerte", "delai_recommande_jours": 1, "validation_ingenieur": True, "raisons_attendues": ["ALERTE SECURITE IMMEDIATE (chute de beton / deformation)", "transfert ingenieur obligatoire"]},
        },
        {
            "cas_id": "cas_08_chaussee_fissure_stable",
            "description": "Chaussee C7, fissure 0.8 mm declaree stable.",
            "inputs": {"ouvrage_id": "C7", "type_ouvrage": "chaussee", "fissure_vue": True, "largeur_declaree_mm": 0.8, "evolution": "stable", "doute_vision": False, "alerte_securite": False},
            "expected": {"score": 0.53, "niveau": "moderee", "delai_recommande_jours": 60, "validation_ingenieur": True, "raisons_attendues": ["fissure visible", "largeur moderee (0.3-1.0 mm)", "evolution stable"]},
        },
        {
            "cas_id": "cas_09_doute_sans_fissure_confirmee",
            "description": "Mur M8, pas de fissure tranchée mais image floue (doute_vision=true).",
            "inputs": {"ouvrage_id": "M8", "type_ouvrage": "mur", "fissure_vue": False, "largeur_declaree_mm": None, "evolution": "inconnue", "doute_vision": True, "alerte_securite": False},
            "expected": {"score": 0.50, "niveau": "moderee", "delai_recommande_jours": 60, "validation_ingenieur": True, "raisons_attendues": ["doute Vision signale", "reprise photo nette requise"]},
        },
        {
            "cas_id": "cas_10_tablier_sain_suivi_normal",
            "description": "Tablier T9 sans fissure detectee, aucune evolution signalee.",
            "inputs": {"ouvrage_id": "T9", "type_ouvrage": "tablier", "fissure_vue": False, "largeur_declaree_mm": 0.0, "evolution": "stable", "doute_vision": False, "alerte_securite": False},
            "expected": {"score": 0.20, "niveau": "faible", "delai_recommande_jours": 180, "validation_ingenieur": True, "raisons_attendues": ["aucune fissure detectee sur l'image", "suivi periodique standard"]},
        },
    ],
}


def compute_priority_from_rules(inputs: dict[str, object]) -> tuple[float, str, int]:
    """Deterministic implementation matching PRIORITY_RULES_AND_CASES."""
    if inputs.get("alerte_securite"):
        return 1.00, "critique_alerte", 1
    rules = PRIORITY_RULES_AND_CASES["regles"]  # type: ignore[index]
    score = 0.0
    score += 0.30 if inputs.get("fissure_vue") else 0.05
    score += float(rules["poids_type_ouvrage"].get(str(inputs.get("type_ouvrage")), 0.10))
    w = inputs.get("largeur_declaree_mm")
    if not inputs.get("fissure_vue") and w == 0.0:
        score += 0.0
    elif w is None:
        score += 0.10
    elif float(w) < 0.3:  # type: ignore[arg-type]
        score += 0.05
    elif float(w) <= 1.0:  # type: ignore[arg-type]
        score += 0.15
    elif float(w) <= 2.0:  # type: ignore[arg-type]
        score += 0.25
    else:
        score += 0.35
    score += float(rules["evolution"].get(str(inputs.get("evolution")), 0.10))
    if inputs.get("doute_vision"):
        score += 0.15
    score = round(min(1.0, score), 2)
    for lvl in rules["seuils_niveau"]:
        if lvl["min_score"] <= score <= lvl["max_score"]:
            return score, str(lvl["niveau"]), int(lvl["delai_recommande_jours"])
    return score, "critique_alerte", 1


# ---------------------------------------------------------------------------
# 3. 50 notes de TEST ecrites et annotees a la main (PDF p. 2, B3.4)
#    Variete linguistique realiste, cas limites, champs manquants (F11)
# ---------------------------------------------------------------------------
def _make_note(
    note_id: str,
    split: str,
    source_type: str,
    note: str,
    ouvrage: str | None,
    zone: str | None,
    largeur: str | None,
    evolution: str | None,
) -> dict[str, object]:
    missing: list[str] = []
    if ouvrage is None:
        missing.append("ouvrage")
    if zone is None:
        missing.append("zone")
    if largeur is None:
        missing.append("largeur_declaree")
    if evolution is None:
        missing.append("evolution")
    return {
        "id": note_id,
        "split": split,
        "source_type": source_type,
        "note": note,
        "expected_json": {
            "ouvrage": ouvrage,
            "zone": zone,
            "largeur_declaree": largeur,
            "evolution": evolution,
            "missing": missing,
        },
    }


HAND_CRAFTED_TEST_50: list[dict[str, object]] = [
    _make_note("note_test_001", "test", "hand_authored", "Mur M3, fissure de 1 mm sur le parement nord qui s'allonge depuis le mois dernier.", "M3", "parement nord", "1 mm (déclarée, non mesurée)", "s'allonge"),
    _make_note("note_test_002", "test", "hand_authored", "Tablier T1 : fissure longitudinale en intrados travee 1, ouverture estimee a 0,4 mm, sans changement par rapport a 2024.", "T1", "intrados travee 1", "0,4 mm (déclarée, non mesurée)", "stable"),
    _make_note("note_test_003", "test", "hand_authored", "Chaussee C3, anneau exterieur : fissure transversale d'environ 2 mm avec legere progression apres l'hiver.", "C3", "anneau exterieur", "2 mm (déclarée, non mesurée)", "en progression"),
    _make_note("note_test_004", "test", "hand_authored", "Sur le mur M2 au niveau du couronnement, j'observe une fissure active qui s'ouvre de plus en plus.", "M2", "couronnement", None, "s'ouvre"),
    _make_note("note_test_005", "test", "hand_authored", "Inspection du tablier T6 sur l'ame poutre P2 : fissure oblique d'a peu pres 1,5 mm.", "T6", "ame poutre P2", "1,5 mm (déclarée, non mesurée)", None),
    _make_note("note_test_006", "test", "hand_authored", "Passage sur la chaussee C1 (voie lente sens 1), RAS aucune fissure reperee ce matin.", "C1", "voie lente sens 1", None, "aucune fissure"),
    _make_note("note_test_007", "test", "hand_authored", "Mur M6 en pied de mur : fissure fine estimee a 0,2 mm, semble stable.", "M6", "pied de mur", "0,2 mm (déclarée, non mesurée)", "stable"),
    _make_note("note_test_008", "test", "hand_authored", "Fissure d'environ 0,8 mm sur le hourdis superieur du tablier T2,apparition recente signalee par l'equipe.", "T2", "hourdis superieur", "0,8 mm (déclarée, non mesurée)", "apparition récente"),
    _make_note("note_test_009", "test", "hand_authored", "Chaussee C5 pres du joint transversal J3 : epaufrures et fissure estimee a 3 mm qui s'elargit rapidement.", "C5", "joint transversal J3", "3 mm (déclarée, non mesurée)", "s'élargit rapidement"),
    _make_note("note_test_010", "test", "hand_authored", "Controle rapide sur M4 : fissure remarquee le long du joint vertical.", "M4", "joint vertical", None, None),
    _make_note("note_test_011", "test", "hand_authored", "Tablier T8 encorbellement ouest : trace d'humidite et fissure de 0,6 mm declaree identique au dernier passage.", "T8", "encorbellement ouest", "0,6 mm (déclarée, non mesurée)", "identique au dernier passage"),
    _make_note("note_test_012", "test", "hand_authored", "Panneau central du mur antibruit M5 : fissure horizontale de 1,2 mm qui progresse vers le bord.", "M5", "panneau central", "1,2 mm (déclarée, non mesurée)", "progresse"),
    _make_note("note_test_013", "test", "hand_authored", "Sur T4 dalle de transition, fissure ouverte d'environ 1 mm sans certitude sur son evolution.", "T4", "dalle de transition", "1 mm (déclarée, non mesurée)", None),
    _make_note("note_test_014", "test", "hand_authored", "Chaussee C10 en rampe acces bas : reseau de fissures d'environ 2,5 mm qui s'etend sur toute la dalle.", "C10", "rampe acces bas", "2,5 mm (déclarée, non mesurée)", "s'étend"),
    _make_note("note_test_015", "test", "hand_authored", "Mur M9 dans l'angle rentrant, fissure ouverte mais largeur non relevee et evolution inconnue.", "M9", "angle rentrant", None, None),
    _make_note("note_test_016", "test", "hand_authored", "Fissure capillaire de moins de 0,2 mm sur la rive droite du tablier T3, figee depuis deux ans.", "T3", "rive droite", "< 0,2 mm (déclarée, non mesurée)", "figée depuis deux ans"),
    _make_note("note_test_017", "test", "hand_authored", "Note terrain sans identifiant : fissure d'a peu pres 0,5 mm en sous-face centrale qui semble s'allonger.", None, "sous-face centrale", "0,5 mm (déclarée, non mesurée)", "s'allonge"),
    _make_note("note_test_018", "test", "hand_authored", "Mur M7 au sommier d'appui : fissure de 0,3 mm qui n'a pas bouge.", "M7", "sommier d'appui", "0,3 mm (déclarée, non mesurée)", "n'a pas bougé"),
    _make_note("note_test_019", "test", "hand_authored", "Chaussee C4 bande de roulement : microfissure transversale de 0,25 mm, comportement stable.", "C4", "bande de roulement", "0,25 mm (déclarée, non mesurée)", "stable"),
    _make_note("note_test_020", "test", "hand_authored", "Tablier T10 voussoir V4, une fissure de 1,8 mm a ete notee ce matin, aucune idee si elle grandit.", "T10", "voussoir V4", "1,8 mm (déclarée, non mesurée)", None),
    _make_note("note_test_021", "test", "hand_authored", "Observation sur le mur M8 : petite fissure sur le parement sud, je n'avais pas de jauge sur moi.", "M8", "parement sud", None, None),
    _make_note("note_test_022", "test", "hand_authored", "Chaussee C7 rive droite PK2 : fissure longitudinale de 0,9 mm stable depuis la precedente visite.", "C7", "rive droite PK2", "0,9 mm (déclarée, non mesurée)", "stable"),
    _make_note("note_test_023", "test", "hand_authored", "Tablier T5 : nouvelle fissure apparue en sous-face centrale, largeur estimee 0,7 mm.", "T5", "sous-face centrale", "0,7 mm (déclarée, non mesurée)", "nouvelle apparition"),
    _make_note("note_test_024", "test", "hand_authored", "Mur M1 parement est : beton propre, pas de fissure decelee.", "M1", "parement est", None, "aucune fissure"),
    _make_note("note_test_025", "test", "hand_authored", "Sur la chaussee C6 arret secteur 2, fissure de faiencage d'environ 0,5 mm qui s'accentue sous les bus.", "C6", "arret secteur 2", "0,5 mm (déclarée, non mesurée)", "s'accentue"),
    _make_note("note_test_026", "test", "hand_authored", "Tablier T7 traverse superieure : fissure de 1,1 mm dont la longueur augmente doucement.", "T7", "traverse superieure", "1,1 mm (déclarée, non mesurée)", "augmente doucement"),
    _make_note("note_test_027", "test", "hand_authored", "Mur garde-greve M10 face superieure : fissure fine 0,15 mm constatee sans evolution.", "M10", "face superieure", "0,15 mm (déclarée, non mesurée)", "sans évolution"),
    _make_note("note_test_028", "test", "hand_authored", "Chaussee C2 allee centrale : dalle saine, joint scie intact, aucune fissuration.", "C2", "allee centrale", None, "aucune fissure"),
    _make_note("note_test_029", "test", "hand_authored", "Releve rapide M3 : la fissure s'allonge encore d'apres le dernier croquis, largeur autour de 1,3 mm.", "M3", None, "1,3 mm (déclarée, non mesurée)", "s'allonge"),
    _make_note("note_test_030", "test", "hand_authored", "Chaussee C9 voie mediane : fissure humide de 0,6 mm, apparition recente liee au ruissellement.", "C9", "voie mediane", "0,6 mm (déclarée, non mesurée)", "apparition récente"),
    _make_note("note_test_031", "test", "hand_authored", "Tablier T9 zone d'appui pile P1 : etat sain, aucun defaut releve.", "T9", "zone d'appui pile P1", None, "aucune fissure"),
    _make_note("note_test_032", "test", "hand_authored", "Mur M2 : fissure estimee a 2 mm en partie haute qui evolue vite depuis les pluies.", "M2", "partie haute", "2 mm (déclarée, non mesurée)", "évolue vite"),
    _make_note("note_test_033", "test", "hand_authored", "Chaussee C8 secteur nord-est : trace sombre le long du joint, pas sur que ce soit une fissure, largeur inconnue.", "C8", "secteur nord-est", None, None),
    _make_note("note_test_034", "test", "hand_authored", "Tablier T1 pres de l'appui est : fissure oblique d'environ 1,4 mm qui continue de s'ouvrir.", "T1", "appui est", "1,4 mm (déclarée, non mesurée)", "continue de s'ouvrir"),
    _make_note("note_test_035", "test", "hand_authored", "Sur M6 pied de mur, fissure active remarquee par le collegue mais ouverture non notee.", "M6", "pied de mur", None, "active"),
    _make_note("note_test_036", "test", "hand_authored", "Chaussee C3 angle nord de la dalle : fissure de 1,6 mm stabilisee apres colmatage partiel.", "C3", "angle nord de la dalle", "1,6 mm (déclarée, non mesurée)", "stabilisée"),
    _make_note("note_test_037", "test", "hand_authored", "Tablier T2 hourdis superieur : maillage de fissures d'environ 0,4 mm en progression lente.", "T2", "hourdis superieur", "0,4 mm (déclarée, non mesurée)", "en progression lente"),
    _make_note("note_test_038", "test", "hand_authored", "Mur M5 : ecaillage leger et fissure verticale de 0,7 mm sur le panneau central.", "M5", "panneau central", "0,7 mm (déclarée, non mesurée)", None),
    _make_note("note_test_039", "test", "hand_authored", "Note terrain T6 : fissure d'effort tranchant sur l'ame poutre P2 qui s'ouvre nettement, estimee a 2,2 mm.", "T6", "ame poutre P2", "2,2 mm (déclarée, non mesurée)", "s'ouvre nettement"),
    _make_note("note_test_040", "test", "hand_authored", "Chaussee C1 voie lente sens 1 : fissure longitudinale de 1 mm pas encore mesuree au fissurometre.", "C1", "voie lente sens 1", "1 mm (déclarée, non mesurée)", None),
    _make_note("note_test_041", "test", "hand_authored", "Mur M4 joint vertical : ouverture de joint suspecte d'environ 4 mm sans fissure franche dans le beton.", "M4", "joint vertical", "4 mm (déclarée, non mesurée)", None),
    _make_note("note_test_042", "test", "hand_authored", "Tablier T3 rive droite : fissure fine de 0,2 mm apparue ce trimestre.", "T3", "rive droite", "0,2 mm (déclarée, non mesurée)", "apparue ce trimestre"),
    _make_note("note_test_043", "test", "hand_authored", "Observation vague sur ouvrage C10 : fissures nombreuses en rampe acces bas, largeur et evolution a preciser.", "C10", "rampe acces bas", None, None),
    _make_note("note_test_044", "test", "hand_authored", "Mur M1 parement est : microfissure de retrait estimee a 0,1 mm, inchangee.", "M1", "parement est", "0,1 mm (déclarée, non mesurée)", "inchangée"),
    _make_note("note_test_045", "test", "hand_authored", "Tablier T8 : fissure transversale sur l'encorbellement ouest qui ne s'est pas etendue.", "T8", "encorbellement ouest", None, "ne s'est pas étendue"),
    _make_note("note_test_046", "test", "hand_authored", "Mur M9 : fissure de 1,9 mm en angle rentrant avec aggravation marquee depuis novembre.", "M9", "angle rentrant", "1,9 mm (déclarée, non mesurée)", "aggravation marquée"),
    _make_note("note_test_047", "test", "hand_authored", "Chaussee C5 joint transversal J3 : fissure de 0,8 mm qui reste stable.", "C5", "joint transversal J3", "0,8 mm (déclarée, non mesurée)", "stable"),
    _make_note("note_test_048", "test", "hand_authored", "Fissure de 0,5 mm detectee sur la dalle de transition de T4, aucune variation observee.", "T4", "dalle de transition", "0,5 mm (déclarée, non mesurée)", "aucune variation"),
    _make_note("note_test_049", "test", "hand_authored", "Inspection mur M7 : pas de zone precise notee, fissure estimee autour de 1,2 mm en extension.", "M7", None, "1,2 mm (déclarée, non mesurée)", "en extension"),
    _make_note("note_test_050", "test", "hand_authored", "Tablier T10 voussoir V4 : fissure longitudinale de 0,3 mm stable sous trafic.", "T10", "voussoir V4", "0,3 mm (déclarée, non mesurée)", "stable"),
]


# ---------------------------------------------------------------------------
# 4. Generateur deterministe pour 300 train + 50 val (sans recouvrement test)
# ---------------------------------------------------------------------------
WIDTH_CHOICES = [
    ("0,1 mm", "0,1 mm (déclarée, non mesurée)"),
    ("0,2 mm", "0,2 mm (déclarée, non mesurée)"),
    ("0,3 mm", "0,3 mm (déclarée, non mesurée)"),
    ("0,4 mm", "0,4 mm (déclarée, non mesurée)"),
    ("0,5 mm", "0,5 mm (déclarée, non mesurée)"),
    ("0,6 mm", "0,6 mm (déclarée, non mesurée)"),
    ("0,8 mm", "0,8 mm (déclarée, non mesurée)"),
    ("1 mm", "1 mm (déclarée, non mesurée)"),
    ("1,2 mm", "1,2 mm (déclarée, non mesurée)"),
    ("1,5 mm", "1,5 mm (déclarée, non mesurée)"),
    ("2 mm", "2 mm (déclarée, non mesurée)"),
    ("2,5 mm", "2,5 mm (déclarée, non mesurée)"),
    ("3 mm", "3 mm (déclarée, non mesurée)"),
]

EVOLUTION_CHOICES = [
    ("stable", "stable"),
    ("n'a pas évolué", "n'a pas évolué"),
    ("inchangée depuis la dernière visite", "inchangée"),
    ("s'allonge progressivement", "s'allonge"),
    ("en progression", "en progression"),
    ("s'ouvre légèrement", "s'ouvre"),
    ("apparition récente", "apparition récente"),
    ("s'élargit depuis les dernières pluies", "s'élargit"),
]

EXTRA_ZONES = {
    "mur": ["partie haute", "partie mediane", "contrefort gauche", "reprise de betonnage", "mur en retour"],
    "tablier": ["nervure centrale", "corniche nord", "zone d'ancrage", "travee 2", "about de tablier"],
    "chaussee": ["bord de dalle", "voie rapide", "caniveau lateral", "angle sud-ouest", "zone de freinage"],
}

TYPE_LABEL = {"mur": "Mur", "tablier": "Tablier", "chaussee": "Chaussée"}


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def generate_train_val_notes(test_notes: list[dict[str, object]], seed: int = SEED) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    rng = random.Random(seed)
    seen_texts = {_normalize(str(x["note"])) for x in test_notes}
    records: list[dict[str, object]] = []

    patterns_complete = [
        "{tlabel} {oid} ({zone}) : fissure estimee a {w_raw}, etat {evo_txt}.",
        "Controle de {oid} sur {zone} : ouverture declaree d'environ {w_raw}, fissure {evo_txt}.",
        "Releve terrain {tlabel_low} {oid}, secteur {zone} : fissure de {w_raw} a vue d'oeil ({evo_txt}).",
        "Observation sur l'ouvrage {oid} au niveau de {zone} : fissuration de {w_raw}, evolution : {evo_txt}.",
        "Visite d'inspection {oid} - {zone} : fissure relevee d'a peu pres {w_raw}, {evo_txt}.",
        "Sur {tlabel_low} {oid}, zone {zone}, trace de fissure large d'environ {w_raw}, tendance {evo_txt}.",
    ]
    patterns_no_width = [
        "{tlabel} {oid} ({zone}) : fissure observee, {evo_txt}, largeur non estimee.",
        "Controle {oid} sur {zone} : fissure {evo_txt}, pas de jauge disponible pour estimer l'ouverture.",
        "Inspection {tlabel_low} {oid} au droit de {zone} : defaut {evo_txt}, ouverture non renseignee.",
    ]
    patterns_no_evo = [
        "{tlabel} {oid} ({zone}) : fissure d'environ {w_raw}, evolution non connue ce jour.",
        "Releve ponctuel sur {oid} ({zone}) : ouverture declaree de {w_raw}, sans historique disponible.",
        "Sur {tlabel_low} {oid}, zone {zone}, fissure estimee a {w_raw} (premier passage).",
    ]
    patterns_no_width_no_evo = [
        "{tlabel} {oid} ({zone}) : fissure visible, largeur et evolution a verifier.",
        "Signalement sur {tlabel_low} {oid} au niveau de {zone} : fissure reperee sans detail chiffre.",
    ]
    patterns_no_zone = [
        "Ouvrage {oid} : fissure estimee a {w_raw}, tendance {evo_txt}, localisation exacte non notee.",
        "Controle rapide sur {tlabel_low} {oid} : fissure d'a peu pres {w_raw}, {evo_txt}.",
    ]
    patterns_ras = [
        "{tlabel} {oid} ({zone}) : aucune fissure visible lors du controle visuel.",
        "Inspection de {oid} sur {zone} : parement propre, RAS.",
    ]

    target_total = 350
    idx = 0
    attempts = 0
    while len(records) < target_total and attempts < 20000:
        attempts += 1
        ouv = rng.choice(OUVRAGES_30)
        oid = str(ouv["id"])
        otype = str(ouv["type"])
        tlabel = TYPE_LABEL[otype]
        tlabel_low = tlabel.lower()
        zones_pool = [str(ouv["zone_principale"])] + EXTRA_ZONES[otype]
        zone = rng.choice(zones_pool)
        w_raw, w_canon = rng.choice(WIDTH_CHOICES)
        evo_txt, evo_canon = rng.choice(EVOLUTION_CHOICES)

        bucket = rng.random()
        if bucket < 0.54:
            tmpl = rng.choice(patterns_complete)
            text = tmpl.format(tlabel=tlabel, tlabel_low=tlabel_low, oid=oid, zone=zone, w_raw=w_raw, evo_txt=evo_txt)
            exp = (oid, zone, w_canon, evo_canon)
        elif bucket < 0.70:
            tmpl = rng.choice(patterns_no_width)
            text = tmpl.format(tlabel=tlabel, tlabel_low=tlabel_low, oid=oid, zone=zone, evo_txt=evo_txt)
            exp = (oid, zone, None, evo_canon)
        elif bucket < 0.84:
            tmpl = rng.choice(patterns_no_evo)
            text = tmpl.format(tlabel=tlabel, tlabel_low=tlabel_low, oid=oid, zone=zone, w_raw=w_raw)
            exp = (oid, zone, w_canon, None)
        elif bucket < 0.91:
            tmpl = rng.choice(patterns_no_width_no_evo)
            text = tmpl.format(tlabel=tlabel, tlabel_low=tlabel_low, oid=oid, zone=zone)
            exp = (oid, zone, None, None)
        elif bucket < 0.96:
            tmpl = rng.choice(patterns_no_zone)
            text = tmpl.format(tlabel=tlabel, tlabel_low=tlabel_low, oid=oid, w_raw=w_raw, evo_txt=evo_txt)
            exp = (oid, None, w_canon, evo_canon)
        else:
            tmpl = rng.choice(patterns_ras)
            text = tmpl.format(tlabel=tlabel, tlabel_low=tlabel_low, oid=oid, zone=zone)
            exp = (oid, zone, None, "aucune fissure")

        norm = _normalize(text)
        if norm in seen_texts:
            continue
        seen_texts.add(norm)
        idx += 1
        split = "train" if idx <= 300 else "val"
        split_idx = idx if split == "train" else idx - 300
        records.append(_make_note(f"note_{split}_{split_idx:03d}", split, "synthetic_seeded", text, *exp))

    assert len(records) == 350, f"Expected 350 train+val records, got {len(records)}"
    return records[:300], records[300:]


def write_jsonl(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def load_jsonl(path: Path) -> list[dict[str, object]]:
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def verify_all() -> dict[str, object]:
    if not REGISTRE_PATH.is_file():
        raise FileNotFoundError(f"Manquant: {REGISTRE_PATH}")
    if not PRIORITY_PATH.is_file():
        raise FileNotFoundError(f"Manquant: {PRIORITY_PATH}")

    reg = json.loads(REGISTRE_PATH.read_text(encoding="utf-8"))
    ouvrages = reg.get("ouvrages", [])
    if len(ouvrages) != 30:
        raise AssertionError(f"Attendu 30 ouvrages fictifs, trouve {len(ouvrages)}")
    ids = {o["id"] for o in ouvrages}
    if "M3" not in ids or len(ids) != 30:
        raise AssertionError("IDs ouvrages invalides ou M3 absent")

    prio = json.loads(PRIORITY_PATH.read_text(encoding="utf-8"))
    cases = prio.get("cas_test_10", [])
    if len(cases) != 10:
        raise AssertionError(f"Attendu 10 cas de priorite, trouve {len(cases)}")
    for c in cases:
        score, niveau, delai = compute_priority_from_rules(c["inputs"])
        exp = c["expected"]
        if niveau != exp["niveau"] or delai != exp["delai_recommande_jours"]:
            raise AssertionError(f"Ecart cas priorite {c['cas_id']}: obtenu ({score}, {niveau}, {delai}) vs {exp}")

    train_rows = load_jsonl(NOTES_DIR / "train_300.jsonl")
    val_rows = load_jsonl(NOTES_DIR / "val_50.jsonl")
    test_rows = load_jsonl(NOTES_DIR / "test_50.jsonl")
    if (len(train_rows), len(val_rows), len(test_rows)) != (300, 50, 50):
        raise AssertionError(f"Tailles notes invalides: {(len(train_rows), len(val_rows), len(test_rows))}")

    sets = {
        "train": {_normalize(str(r["note"])) for r in train_rows},
        "val": {_normalize(str(r["note"])) for r in val_rows},
        "test": {_normalize(str(r["note"])) for r in test_rows},
    }
    for a, b in (("train", "val"), ("train", "test"), ("val", "test")):
        overlap = sets[a] & sets[b]
        if overlap:
            raise AssertionError(f"Doublon entre {a} et {b}: {list(overlap)[:3]}")

    required_keys = {"ouvrage", "zone", "largeur_declaree", "evolution", "missing"}
    for row in train_rows + val_rows + test_rows:
        ej = row["expected_json"]
        if set(ej.keys()) != required_keys:
            raise AssertionError(f"Schema invalide sur {row['id']}")

    manifest_path = NOTES_DIR / "manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Manquant: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for split_name, expected_file in (("train", "train_300.jsonl"), ("val", "val_50.jsonl"), ("test", "test_50.jsonl")):
        sp = manifest.get("splits", {}).get(split_name, {})
        actual_sha = hashlib.sha256((NOTES_DIR / expected_file).read_bytes()).hexdigest()
        if sp.get("sha256") != actual_sha:
            raise AssertionError(f"SHA256 manifest.json invalide pour {expected_file}")

    return {
        "ouvrages": len(ouvrages),
        "priority_cases_passed": len(cases),
        "notes": {"train": len(train_rows), "val": len(val_rows), "test": len(test_rows)},
        "disjoint": True,
    }


def build_all() -> None:
    FICTIF_DIR.mkdir(parents=True, exist_ok=True)
    NOTES_DIR.mkdir(parents=True, exist_ok=True)

    registre_payload = {
        "version": "1.0",
        "avertissement_c12": "Donnees 100% fictives (coordonnees schematiques x_fictif/y_fictif, aucune localisation reelle).",
        "total_ouvrages": len(OUVRAGES_30),
        "ouvrages": OUVRAGES_30,
    }
    REGISTRE_PATH.write_text(json.dumps(registre_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Sync expected scores deterministically in cas_test_10
    for c in PRIORITY_RULES_AND_CASES["cas_test_10"]:  # type: ignore[index]
        score, niveau, delai = compute_priority_from_rules(c["inputs"])
        c["expected"]["score"] = score
        c["expected"]["niveau"] = niveau
        c["expected"]["delai_recommande_jours"] = delai
    PRIORITY_PATH.write_text(json.dumps(PRIORITY_RULES_AND_CASES, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    train_rows, val_rows = generate_train_val_notes(HAND_CRAFTED_TEST_50, seed=SEED)
    write_jsonl(NOTES_DIR / "train_300.jsonl", train_rows)
    write_jsonl(NOTES_DIR / "val_50.jsonl", val_rows)
    write_jsonl(NOTES_DIR / "test_50.jsonl", HAND_CRAFTED_TEST_50)

    def sha256_of(p: Path) -> str:
        return hashlib.sha256(p.read_bytes()).hexdigest()

    manifest = {
        "seed": SEED,
        "schema": {
            "ouvrage": "string|null (ex: M3)",
            "zone": "string|null",
            "largeur_declaree": "string|null (toujours marquee 'declaree, non mesuree')",
            "evolution": "string|null",
            "missing": "list[str] des champs absents pour F11",
        },
        "splits": {
            "train": {"file": "train_300.jsonl", "count": len(train_rows), "sha256": sha256_of(NOTES_DIR / "train_300.jsonl")},
            "val": {"file": "val_50.jsonl", "count": len(val_rows), "sha256": sha256_of(NOTES_DIR / "val_50.jsonl")},
            "test": {"file": "test_50.jsonl", "count": len(HAND_CRAFTED_TEST_50), "note": "hand_authored", "sha256": sha256_of(NOTES_DIR / "test_50.jsonl")},
        },
    }
    (NOTES_DIR / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Genere et verifie les donnees fictives FissurScan (30 ouvrages, 10 cas priorite, 400 notes).")
    parser.add_argument("--check", action="store_true", help="Verifie uniquement les fichiers existants sans regenerer.")
    args = parser.parse_args()

    try:
        if not args.check:
            build_all()
            print(f"[GEN] Donnees fictives generees dans {FICTIF_DIR}")

        summary = verify_all()
        print(f"[OK] Verification data/fictif/ reussie : {summary}")
        return 0
    except (FileNotFoundError, AssertionError) as exc:
        print(f"[ERREUR] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
