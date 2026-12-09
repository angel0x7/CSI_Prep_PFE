"""
Moteur de l'écran de veille WISEE : rejoue des enregistrements « comme en direct ».

On utilise exactement le calcul du vrai direct (interface/direct.py, classe Direct) : on
lui donne les trames enregistrées dans l'ordre où elles sont arrivées et on lui demande
l'état de la chambre toutes les 0,5 s, comme le fait la boucle du direct. Position,
mouvement et présence (chambre vide ou non, voir direct.ABSENCE_S) viennent donc du même
code que le direct.

Honnêteté : le rejeu d'un ordre de calibration utilise un modèle de cases entraîné sur les
AUTRES ordres de la même séance ; la pièce vide rejouée ne sert pas de référence de pièce
vide. Rien de ce qui est rejoué n'a été vu à l'entraînement.

Un scénario enchaîne une pièce vide (la résidente n'est pas dans sa chambre) puis les
ordres de la séance (elle va et vient d'un endroit à l'autre de la chambre). L'état de
présence passe d'un enregistrement au suivant comme si le flux était continu.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import direct as d                                     # noqa: E402  (même calcul que le direct)

b = d.b
PAS_MS = 500                     # comme la boucle du direct (un calcul toutes les 0,5 s)
VIDE_S = 45                      # secondes de pièce vide rejouées en début de scénario

SCENARIOS = {
    "Séance du 07/12, 15 h (émetteur au milieu)": {
        "campagne": "CLASSE_2026-12-07_S_milieu",
        "vide": "01_vide/vide_011",
        "ordres": ["ordre1_001", "ordre2_001", "ordre3_001"],
    },
}


def _dossier(campagne: Path, nom: str) -> Path:
    return b.prise(campagne, f"02_localisation/*/{nom}")   # ancien ou nouveau rangement des données


def _simuler(direct: d.Direct, dossier: Path, debut_ms=None) -> list[dict]:
    """Donne les trames de la prise au calcul du direct, dans l'ordre d'arrivée, et relève
    l'état toutes les PAS_MS. Temps relatif au début, en s."""
    sig = b.signaux_prise(dossier)
    direct.labels = pd.read_csv(dossier / "labels.csv") if (dossier / "labels.csv").exists() else None
    t0 = min(t[0] for t, _ in sig.values())
    fin = max(t[-1] for t, _ in sig.values())
    debut = t0 if debut_ms is None else max(t0, debut_ms)
    idx = {rx: int(np.searchsorted(sig[rx][0], debut - 10000)) for rx in b.RX}
    etats = []
    t = debut + 2000                                    # il faut 2 s de trames pour le 1er calcul
    while t <= fin:
        for rx, (ts, amp) in sig.items():
            j = int(np.searchsorted(ts, t, side="left"))
            for q in range(idx[rx], j):
                direct.ajouter(rx, float(ts[q]), amp[q])
            idx[rx] = j
        direct.calculer(t)
        e = direct.etat
        v = e["verite"]
        etats.append({
            "t": round((t - debut) / 1000, 1),
            "etat": e["etat"],
            "position": e["case_affichee"],
            "case": e.get("case"),
            "confiance": None if e.get("confiance") is None else round(e["confiance"], 3),
            "indice": None if e["indice"] is None else round(e["indice"], 4),
            "changement": None if e["changement"] is None else round(e["changement"], 2),
            "ecarts": None if e["lignes"] is None else {rx: round(x["ecart"], 2) for rx, x in e["lignes"].items()},
            "fps": e["fps"],
            "verite": None if v is None else {"etiquette": str(v["etiquette"]),
                                              "detail": "" if v["detail"] == "nan" else v["detail"]},
        })
        t += PAS_MS
    return etats


def scenario(nom: str) -> dict:
    """Calcule tout le scénario (environ une minute, à mettre en cache)."""
    sc = SCENARIOS[nom]
    campagne = b.DONNEES / sc["campagne"]
    vide = b.prise(campagne, sc["vide"])
    nom_vide = Path(sc["vide"]).name                 # nom d'enregistrement (vide_011), pas le nom rangé
    segments, calibrations, precedent = [], [], None

    def passer_presence(direct):
        """Le flux est continu : la présence reprend là où l'enregistrement précédent l'a laissée."""
        if precedent is not None:
            direct.present, direct.calme, direct.agite, direct.derniere_case = (
                precedent.present, precedent.calme, precedent.agite, precedent.derniere_case)

    # 1) Pièce vide rejouée : ni le modèle ni la référence de pièce vide ne l'ont vue.
    cal = d.entrainer(campagne, sc["ordres"], d.REGLAGE, exclure_vides=(nom_vide,))
    if cal["ref_vide"] is None:
        raise RuntimeError("aucune autre pièce vide du même montage : impossible de reconnaître la chambre vide")
    ref = cal["ref_vide"]
    direct = d.Direct(cal, d.REGLAGE, {})
    sig = b.signaux_prise(vide)
    t1 = max(t[-1] for t, _ in sig.values())
    segments.append({"nom": f"pièce vide ({nom_vide})", "etats": _simuler(direct, vide, debut_ms=t1 - VIDE_S * 1000 - 2000)})
    calibrations.append({"rejoue": nom_vide, "cases_apprises_sur": ", ".join(sc["ordres"]),
                         "seuil_mouvement": round(cal["seuil_mouvement"], 3), "fenetres": cal["n"]})
    precedent = direct

    # 2) Chaque ordre, avec un modèle des cases qui ne l'a jamais vu (appris sur les autres)
    for o in sc["ordres"]:
        autres = [x for x in sc["ordres"] if x != o]
        cal = d.entrainer(campagne, autres, d.REGLAGE, exclure_vides=(nom_vide,))
        direct = d.Direct(cal, d.REGLAGE, {})
        passer_presence(direct)
        segments.append({"nom": o, "etats": _simuler(direct, _dossier(campagne, o))})
        calibrations.append({"rejoue": o, "cases_apprises_sur": ", ".join(autres),
                             "seuil_mouvement": round(cal["seuil_mouvement"], 3), "fenetres": cal["n"]})
        precedent = direct

    # Mise bout à bout : un seul fil de temps
    pas, decalage = [], 0.0
    for k, s in enumerate(segments):
        for e in s["etats"]:
            pas.append({**e, "t": round(decalage + e["t"], 1), "segment": k})
        decalage = pas[-1]["t"] + PAS_MS / 1000
    return {"nom": nom, "campagne": sc["campagne"], "pas": pas, "calibrations": calibrations,
            "segments": [s["nom"] for s in segments], "pas_s": PAS_MS / 1000,
            "seuil_confiance": d.SEUIL_CONFIANCE, "seuil_changement": round(ref["seuil"], 2),
            "reference_vide": ref["sur"], "absence_s": d.ABSENCE_S}


# ---------------------------------------------------------------- chiffres honnêtes

def _zone(case: str) -> str:
    l, c = case[0], int(case[1])
    return ("Z1" if c <= 2 else "Z2") if l in "AB" else ("Z4" if c <= 2 else "Z3")


def bilan(pas: list[dict]) -> dict:
    """Sur les arrêts debout (vérité connue) : part du temps où une position est affichée,
    part des positions affichées justes (case et zone). Sur la pièce vide : part du temps
    où la chambre est bien vue vide. Pendant les ordres : fausses « chambre vide »."""
    debout = [p for p in pas if p["verite"] and p["verite"]["etiquette"] == "debout"]
    affiche = [p for p in debout if p.get("position")]
    vide = [p for p in pas if p["segment"] == 0]
    occupe = [p for p in pas if p["segment"] > 0]
    return {
        "debout": len(debout),
        "affiche": len(affiche),
        "case_juste": sum(p["position"] == p["verite"]["detail"] for p in affiche),
        "zone_juste": sum(_zone(p["position"]) == _zone(p["verite"]["detail"]) for p in affiche),
        "vide": len(vide),
        "vide_vue": sum(p["etat"] == "absent" for p in vide),
        "occupe": len(occupe),
        "fausse_absence": sum(p["etat"] == "absent" for p in occupe),
    }
