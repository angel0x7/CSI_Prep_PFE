"""Contrôle des 4 lignes émetteur -> récepteur, à faire AVANT la calibration.

La localisation repose sur l'ombre du corps : quand on se tient sur la ligne S -> RXn, le signal
de RXn baisse. Le 07/12, seules 2 lignes sur 4 réagissaient (RX1 : -17,5 dB en B2 ; RX2 et RX4 :
aucune baisse). Ce script dit, ligne par ligne, si elle réagit assez pour être utile.

Enregistrement (depuis la racine du dépôt, montage M) :
    python acquisition\\python\\enregistrer_classe.py vide --montage M --racine <dépôt>\\acquisition\\data
    python acquisition\\python\\enregistrer_classe.py position --positions 4 --duree-pos 20 --duree-depl 8 \\
        --montage M --racine <dépôt>\\acquisition\\data
    -> se placer successivement en B2, C2, C3, B3 (case à côté de S sur chaque ligne).

Puis :
    python acquisition\\python\\controle_lignes.py --campagne CLASSE_<date>_M

Par défaut : dernière pièce vide de 01_vide/ et dernière prise positions* de 11_positions_aveugle/.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

RACINE_DONNEES = Path(__file__).resolve().parents[1] / "data"
RX = ["RX1", "RX2", "RX3", "RX4"]
# sous-porteuses utiles (mêmes que le modèle) : indices 2-26 et 42-63
SC = list(range(2, 27)) + list(range(42, 64))
# coin de chaque RX (montage de 15 h le 07/12) -> case à côté de S sur sa ligne
COINS = {"RX1": "A1", "RX2": "D1", "RX3": "D4", "RX4": "A4"}
PRES_DE_S = {"A1": "B2", "D1": "C2", "D4": "C3", "A4": "B3"}
SEUIL_OK, SEUIL_FAIBLE = -5.0, -3.0


def lire_db(prise: Path, debut=None, fin=None):
    """Niveau moyen (dB) par RX et par sous-porteuse entre debut et fin (ms), et trames/s."""
    out, fps = {}, {}
    for rx in RX:
        brut = pd.read_csv(prise / f"{rx}.csv", header=None, on_bad_lines="skip").to_numpy(dtype=float)
        brut = brut[~np.isnan(brut).any(axis=1)]
        t, v = brut[:, 0], brut[:, 1:]
        amp = np.hypot(v[:, 0::2], v[:, 1::2])[:, SC]
        garde = amp.mean(axis=1) > 0
        t, amp = t[garde], amp[garde]
        a = t[0] + 2000 if debut is None else debut + 2000   # on laisse 2 s pour s'immobiliser
        z = t[-1] - 500 if fin is None else fin - 500
        m = (t >= a) & (t < z)
        if m.sum() < 20:
            raise SystemExit(f"{prise.name} : {rx} n'a que {m.sum()} trames dans [{a:.0f}, {z:.0f}] ms")
        out[rx] = 20 * np.log10(amp[m].mean(axis=0) + 1e-9)
        fps[rx] = m.sum() / ((z - a) / 1000)
    return out, fps


def derniere(dossier: Path, motif: str) -> Path:
    prises = [p for p in dossier.glob(motif) if (p / "RX1.csv").exists()]
    if not prises:
        # Campagne déjà rangée dans le dépôt (data/README.md, depuis le 09/12) : index.csv
        # garde le chemin d'enregistrement de chaque prise ; on prend le dernier numéro.
        import fnmatch
        racine = dossier.parents[1]
        index = racine / "index.csv"
        rel = dossier.relative_to(racine).as_posix() + "/"
        if index.exists():
            idx = pd.read_csv(index, dtype=str).fillna("")
            noms = sorted((a, c) for a, c in zip(idx.ancien_chemin, idx.chemin)
                          if a.startswith(rel) and fnmatch.fnmatchcase(a[len(rel):], motif))
            if noms:
                return racine / noms[-1][1]
    if not prises:
        raise SystemExit(f"aucune prise {motif} avec RX1.csv dans {dossier}")
    return max(prises, key=lambda p: (p / "RX1.csv").stat().st_mtime)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--campagne", required=True, help="ex. CLASSE_2026-12-08_S_milieu")
    ap.add_argument("--racine", default=str(RACINE_DONNEES))
    ap.add_argument("--vide", help="dossier de la pièce vide (défaut : la dernière de 01_vide/)")
    ap.add_argument("--prise", help="dossier de la prise positions (défaut : la dernière)")
    ap.add_argument("--cases", nargs="+", default=["B2", "C2", "C3", "B3"],
                    help="case de chaque position, dans l'ordre (défaut : B2 C2 C3 B3)")
    ap.add_argument("--coins", nargs="+", default=[f"{r}={c}" for r, c in COINS.items()],
                    help="coin de chaque RX, ex. RX2=A4 RX4=D1 si le montage est inversé")
    args = ap.parse_args()

    camp = Path(args.racine) / args.campagne
    vide = Path(args.vide) if args.vide else derniere(camp / "01_vide", "*")
    prise = Path(args.prise) if args.prise else derniere(camp / "11_positions_aveugle", "positions*")
    coins = dict(c.split("=") for c in args.coins)
    ligne_de = {PRES_DE_S[coin]: rx for rx, coin in coins.items()}      # case près de S -> RX
    ligne_de.update({coin: rx for rx, coin in coins.items()})          # case du coin -> RX

    ref, fps_v = lire_db(vide)
    print(f"Pièce vide : {vide.name}   trames/s " + "  ".join(f"{r} {fps_v[r]:.0f}" for r in RX))
    print(f"Positions  : {prise.name}\n")

    lab = pd.read_csv(prise / "labels.csv")
    lab = lab[lab.etiquette == "position"].reset_index(drop=True)
    if len(lab) != len(args.cases):
        print(f"!! {len(lab)} positions enregistrées mais {len(args.cases)} cases données (--cases)")
    print("Baisse par rapport à la pièce vide (dB)")
    print("case   " + "".join(f"{r:>8s}" for r in RX) + "   trames/s min")
    verdict = {}
    for (_, s), case in zip(lab.iterrows(), args.cases):
        db, fps = lire_db(prise, s.debut_ms, s.fin_ms)
        baisse = {r: float((db[r] - ref[r]).mean()) for r in RX}
        rx_ligne = ligne_de.get(case)
        cellules = []
        for r in RX:
            txt = f"{baisse[r]:+6.1f}"
            cellules.append(f"[{txt}]" if r == rx_ligne else f" {txt} ")
        print(f"{case:5s} " + "".join(f"{c:>8s}" for c in cellules) + f"   {min(fps.values()):.0f}")
        if rx_ligne:
            verdict.setdefault(rx_ligne, []).append((case, baisse[rx_ligne], min(baisse, key=baisse.get)))

    print("\n[ ] = RX dont la ligne passe par cette case\n")
    for r in RX:
        if r not in verdict:
            print(f"{r} (coin {coins[r]}) : pas de position sur sa ligne")
            continue
        for case, b, plus_touche in verdict[r]:
            if b <= SEUIL_OK:
                etat = "OK"
            elif b <= SEUIL_FAIBLE:
                etat = "FAIBLE : utilisable, mais moins fiable"
            else:
                etat = "NE RÉAGIT PAS : tourner S, redresser l'antenne du RX ou le déplacer, puis refaire le contrôle"
            autre = "" if plus_touche == r else f" (c'est {plus_touche} qui baisse le plus)"
            print(f"{r} (coin {coins[r]}), en {case} : {b:+.1f} dB -> {etat}{autre}")


if __name__ == "__main__":
    main()
