"""
Test à l'aveugle : la personne est immobile sur A1 ou sur D4 pendant ~20 s, le
modèle doit dire où elle est, sans connaître la réponse.

Principe :
  1. Calibration : le modèle (forêt aléatoire, comme baseline_rf.py) est entraîné
     sur les arrêts « debout » A1 et D4 d'une prise A1 <-> D4 de la MÊME campagne
     (enregistrer_classe.py localisation --sujet P1 --montage S_milieu).
     Si la campagne n'en a pas, on prend celle du 07/12 émetteur au milieu.
  2. Chaque prise à deviner (enregistrer_classe.py test --montage S_milieu, 20 s,
     rangée dans 00_test/) est découpée en fenêtres de 2 s (les 2 premières
     secondes sont retirées : la personne finit de se placer).
  3. Réponse = moyenne sur les fenêtres de la probabilité « A1 ».
     Le script n'ouvre jamais un fichier qui donnerait la réponse.
  4. Après coup, --reponses corrige : un CSV « prise,position » écrit à la main
     par l'équipe (ex. test_001,A1), à garder hors du dossier de données.

Ce qu'on a mesuré avant le test (07/12, entraîné sur la prise A1 <-> D4 de 10 h 45,
testé sur les prises immobiles 09_prises en zone Z1 (contient A1) ou Z3 (contient D4),
enregistrées 45 min à 1 h 20 plus tard) : 8/9 justes. Attention, 5 de ces 9 prises
étaient en Z3 et le modèle penche vers D4 : un test équilibré dira la vraie valeur.

Lancement (depuis la racine du dépôt) :
    python model/localisation/deviner.py --campagne CLASSE_2026-12-07_S_milieu
    python model/localisation/deviner.py --campagne CLASSE_<date>_S_milieu --reponses reponses.csv
    python model/localisation/deviner.py --prises chemin/prise1 chemin/prise2
"""
import argparse
import json
import sys
from math import comb
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import baseline_rf as b  # noqa: E402

# Calibration de secours : nom d'enregistrement (retrouvé via index.csv si les données ont été rangées)
CALIBRATION_DEFAUT = ("CLASSE_2026-12-07_S_milieu", "02_localisation/P1/A1-D4_4a3r_001")
FENETRE_MS = 2000
MARGE_MS = 2000


def features(dossier: Path, debut_ms: float, fin_ms: float) -> np.ndarray:
    """Une ligne par fenêtre de 2 s : moyenne et écart-type des 47 sous-porteuses, 4 RX."""
    signaux = b.signaux_prise(dossier)
    lignes = []
    for a in np.arange(debut_ms, fin_ms - FENETRE_MS + 1, FENETRE_MS):
        f = []
        for rx in b.RX:
            t, amp = signaux[rx]
            m = (t >= a) & (t < a + FENETRE_MS)
            if m.sum() < 10:              # trop de pertes sur ce RX : fenêtre écartée
                f = None
                break
            f += [amp[m].mean(axis=0), amp[m].std(axis=0)]
        if f is not None:
            lignes.append(np.concatenate(f))
    return np.array(lignes)


def calibrations(campagne: Path | None) -> list[Path]:
    """Prises A1 <-> D4 de la campagne, sinon celle du 07/12 (émetteur au milieu)."""
    if campagne:
        trouvees = [p for _, p in b.prises_campagne(campagne, "02_localisation/*/A1-D4*")
                    if (p / "labels.csv").exists()]
        if trouvees:
            return trouvees
        print(f"Pas de prise A1-D4 dans {campagne.name} : calibration du 07/12 (moins fiable, "
              "le signal dérive d'un jour à l'autre).")
    return [b.prise(b.DONNEES / CALIBRATION_DEFAUT[0], CALIBRATION_DEFAUT[1])]


def entrainer(prises_calib: list[Path]):
    X, y = [], []
    for p in prises_calib:
        lab = pd.read_csv(p / "labels.csv")
        for _, s in lab[(lab.etiquette == "debout") & lab.detail.isin(["A1", "D4"])].iterrows():
            F = features(p, s.debut_ms + MARGE_MS, s.fin_ms)
            X.append(F)
            y += [s.detail] * len(F)
    X, y = np.vstack(X), np.array(y)
    modele = b.construire_modele("rf").fit(X, y)
    return modele, X, y


def bornes(prise: Path):
    """Début et fin de l'enregistrement, lus dans les CSV (pas dans les étiquettes)."""
    signaux = b.signaux_prise(prise)
    debut = max(t[0] for t, _ in signaux.values())
    fin = min(t[-1] for t, _ in signaux.values())
    return debut + MARGE_MS, fin


SEUIL_RSSI_DB = 3.0      # écart de RSSI moyen au-delà duquel le montage a probablement bougé
SEUIL_DERIVE = 1.5       # dérive calibration -> tests, en multiples de l'écart A1 <-> D4


def rssi_moyen(prise: Path) -> dict:
    """RSSI moyen par RX (dBm), écrit par record_multi dans summary.json."""
    try:
        r = json.load(open(prise / "summary.json", encoding="utf-8"))["receivers"]
        return {rx: r[rx]["rssi_mean_dbm"] for rx in b.RX if rx in r}
    except (OSError, KeyError, ValueError):
        return {}


def verifier_calibration(prises_calib, Xcal, ycal, prises_test, Ftests) -> bool:
    """Prévient si la calibration ne correspond plus au montage des tests.

    Deux contrôles, sans regarder les réponses :
      - RSSI : un récepteur qui reçoit S plus de 3 dB plus fort ou plus faible
        qu'à la calibration -> matériel déplacé, réorienté ou redémarré ;
      - dérive : distance entre la moyenne de la calibration et celle des tests,
        comparée à la distance entre A1 et D4 dans la calibration. Si la dérive est
        plus grande que ce qu'on cherche à distinguer, la réponse ne vaut rien.
    Le 07/12 (calibration 10 h 45, tests 13 h 51) : RSSI jusqu'à 11 dB d'écart,
    dérive 3,5 fois l'écart A1 <-> D4 -> 3/6 au test à l'aveugle.
    """
    valable = True
    r_cal = [rssi_moyen(p) for p in prises_calib]
    r_test = [rssi_moyen(p) for p in prises_test]
    print("Contrôle du montage (RSSI moyen, dBm) :")
    for rx in b.RX:
        c = [r[rx] for r in r_cal if rx in r]
        t = [r[rx] for r in r_test if rx in r]
        if c and t:
            ecart = np.mean(t) - np.mean(c)
            alerte = abs(ecart) > SEUIL_RSSI_DB
            valable &= not alerte
            print(f"  {rx} : calibration {np.mean(c):6.1f}   tests {np.mean(t):6.1f}   "
                  f"écart {ecart:+5.1f} dB{'   <- a bougé' if alerte else ''}")

    sd = Xcal.std(axis=0) + 1e-9
    def dist(A, B):
        return np.linalg.norm((A.mean(0) - B.mean(0)) / sd) / np.sqrt(Xcal.shape[1])
    ecart_ad = dist(Xcal[ycal == "A1"], Xcal[ycal == "D4"])
    derive = dist(Xcal, np.vstack([F for F in Ftests if len(F)]))
    ratio = derive / ecart_ad
    valable &= ratio <= SEUIL_DERIVE
    print(f"  Dérive calibration -> tests : {ratio:.1f} fois l'écart A1 <-> D4 "
          f"(au-delà de {SEUIL_DERIVE}, la calibration ne correspond plus)")
    if valable:
        print("  -> calibration valable pour ces tests.\n")
    else:
        print("  -> CALIBRATION À REFAIRE : les réponses ci-dessous ne sont pas fiables.\n")
    return valable


def deviner(modele, prise: Path, F=None) -> dict:
    if F is None:
        F = features(prise, *bornes(prise))
    if len(F) == 0:
        return {"prise": prise.name, "reponse": "?", "p_A1": np.nan, "fenetres": 0, "votes": "-"}
    p = modele.predict_proba(F)[:, list(modele.classes_).index("A1")]
    return {"prise": prise.name, "reponse": "A1" if p.mean() >= 0.5 else "D4",
            "p_A1": p.mean(), "fenetres": len(F),
            "votes": f"{(p >= 0.5).sum()} A1 / {(p < 0.5).sum()} D4"}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--campagne", default="", help="dossier de acquisition/data, ex. CLASSE_2026-12-08_S_milieu")
    ap.add_argument("--prises", nargs="*", default=[], help="dossiers de prises à deviner (défaut : 00_test/*)")
    ap.add_argument("--reponses", default="", help="CSV prise,position pour corriger APRÈS avoir lu les réponses")
    args = ap.parse_args()

    campagne = b.DONNEES / args.campagne if args.campagne else None
    prises = [Path(p) for p in args.prises]
    if not prises and campagne:
        prises = [p for _, p in b.prises_campagne(campagne, "00_test/*")
                  + b.prises_campagne(campagne, "10_test_aveugle/TEST_*")]
    if not prises:
        raise SystemExit("Aucune prise à deviner : --campagne (avec un dossier 00_test) ou --prises.")

    calib = calibrations(campagne)
    modele, Xcal, ycal = entrainer(calib)
    print(f"Calibration : {', '.join(p.name for p in calib)} "
          f"({(ycal == 'A1').sum()} fenêtres A1, {(ycal == 'D4').sum()} fenêtres D4)\n")

    Ftests = [features(p, *bornes(p)) for p in prises]
    verifier_calibration(calib, Xcal, ycal, prises, Ftests)

    res = pd.DataFrame([deviner(modele, p, F) for p, F in zip(prises, Ftests)])
    res["confiance"] = (res.p_A1 - 0.5).abs().mul(2).map(lambda c: f"{c:.0%}")
    res["p_A1"] = res.p_A1.map(lambda v: f"{v:.0%}")
    print(res.to_string(index=False))

    if args.reponses:
        vrai = pd.read_csv(args.reponses, header=None, names=["prise", "position"], comment="#")
        vrai["position"] = vrai.position.str.strip().str.upper()
        res = res.merge(vrai, on="prise", how="inner")
        ok, total = int((res.reponse == res.position).sum()), len(res)
        # Probabilité d'avoir au moins ce score en répondant au hasard (pile ou face)
        p_hasard = sum(comb(total, k) for k in range(ok, total + 1)) / 2**total
        print(f"\nCorrection : {ok}/{total} justes ({ok / total:.0%}).")
        print(f"Au hasard, on ferait au moins aussi bien avec une probabilité de {p_hasard:.1%}.")
        for c in ("A1", "D4"):
            sous = res[res.position == c]
            if len(sous):
                print(f"  vraie position {c} : {int((sous.reponse == c).sum())}/{len(sous)}")


if __name__ == "__main__":
    main()
