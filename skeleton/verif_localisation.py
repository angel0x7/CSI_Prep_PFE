# -*- coding: utf-8 -*-
"""
Vérifie une prise de LOCALISATION (bloc 1 du plan de séance) juste après l'enregistrement.

    python -m skeleton.verif_localisation <dossier_session> --ordre 1
    python -m skeleton.verif_localisation <session_passage1> <session_passage2> --ordre 1 2

<dossier_session> = dossier session_AAAAMMJJ_HHMMSS écrit par skeleton.session ; --ordre = numéro de l'ordre
des 16 repères utilisé (tableau §6 du plan, à noter sur la fiche).

A. Qualité de l'acquisition : trames/s, coupures, trames corrompues, durée couverte par chaque RX.
B. Présence de la personne : le signal bouge-t-il plus pendant « marche » que pendant « debout » ?
C. Signal de position : l'empreinte du canal change-t-elle d'un repère à l'autre ?
   - 1 passage  : 1re moitié de chaque arrêt contre 2e moitié (test de COHÉRENCE, optimiste).
   - 2 passages : passage 2 reconnu à partir du passage 1 (test plus réaliste, même jour).
   Hasard : 1/16 = 6 % pour le repère exact, 25 % pour le quadrant.
Ces tests disent si la prise est exploitable, PAS la précision finale de la localisation.
"""
import argparse
import json
import os
import sys

import numpy as np

from . import config as cfg
from .features import clean_frames, load_rx_csv, take_features
from .labels import motion_energy

# ordres du plan de séance (PLAN_SEANCE_CLASSE, §6)
ORDRES = {
    1: "C2 D2 B1 B2 C4 B3 B4 D1 D4 A1 C3 A4 A2 D3 A3 C1",
    2: "D2 D3 C1 B4 D4 A4 D1 A2 A3 C2 B3 B2 C4 B1 C3 A1",
    3: "D4 B2 A1 D1 B4 D3 A2 C2 B3 D2 A3 B1 C3 C4 A4 C1",
    4: "D3 A2 B2 A3 C2 B1 D1 D4 C1 C3 B3 A4 D2 B4 C4 A1",
    5: "B2 B4 A1 C4 A3 B3 C3 C1 D3 D2 A2 D4 B1 D1 A4 C2",
    6: "A1 C2 D1 D3 A4 C1 B4 D4 B1 B2 D2 A3 C3 B3 C4 A2",
}
ORDRES = {k: v.split() for k, v in ORDRES.items()}
SKIP_S = 3.0          # début d'arrêt ignoré (la personne finit d'arriver sur la croix)
END_S = 1.0           # fin d'arrêt ignorée (elle repart)

OK, WARN, BAD = "OK ", "!! ", "XX "


def quadrant(p):
    return ("AB".find(p[0]) < 0) * 2 + (int(p[1]) > 2)          # A/B vs C/D  x  rangées 1-2 vs 3-4


def load_session(d):
    meta_p = os.path.join(d, "consignes.json")
    if not os.path.exists(meta_p):
        raise SystemExit("%s : pas de consignes.json (session interrompue ou mauvais dossier ?)" % d)
    with open(meta_p, encoding="utf-8") as f:
        meta = json.load(f)
    raw = {}
    for n in cfg.RX_NAMES:
        r = load_rx_csv(os.path.join(d, n + ".csv"))
        if r is not None:
            raw[n] = r
    return meta, raw


# --------------------------------------------------------------------------
def check_acquisition(meta, raw, verdict):
    print("\nA. Acquisition")
    segs = meta["consignes"]
    dur = segs[-1][1] if segs else 0
    t0 = meta["t0_ms"]
    print("   durée prévue %.0f s, %d consignes" % (dur, len(segs)))
    for n in cfg.RX_NAMES:
        if n not in raw:
            print("   %s%s : AUCUNE trame" % (BAD, n))
            verdict.append((BAD, "%s n'a rien enregistré" % n))
            continue
        t, H = raw[n]
        inside = (t >= t0) & (t < t0 + dur * 1000)
        ti = t[inside]
        n_bad = len(t) - len(clean_frames(t, H)[0])
        rate = len(ti) / max(dur, 1e-3)
        gaps = np.diff(np.concatenate([[t0], ti, [t0 + dur * 1000]])) / 1000.0
        longest = gaps.max() if len(gaps) else dur
        n_gaps = int((gaps > 0.5).sum())
        lvl = OK if rate >= 80 and longest < 1 else BAD if rate < 40 or longest > 3 else WARN
        print("   %s%s : %5.1f trames/s · coupures > 0,5 s : %d (max %.1f s) · corrompues %.1f %%"
              % (lvl, n, rate, n_gaps, longest, 100 * n_bad / max(len(t), 1)))
        if lvl != OK:
            verdict.append((lvl, "%s : %.0f trames/s, coupure max %.1f s" % (n, rate, longest)))
    n_stop = sum(1 for s in segs if s[2] == "debout")
    if n_stop != 16:
        print("   %s%d arrêts « debout » au lieu de 16 (session interrompue ?)" % (WARN, n_stop))
        verdict.append((WARN, "%d arrêts au lieu de 16" % n_stop))


def check_presence(meta, raw, verdict):
    print("\nB. Présence de la personne")
    segs = meta["consignes"]
    rx = {n: v for n, v in raw.items() if len(v[0]) >= 5}
    if len(rx) == 0:
        return None
    X, _, _ = take_features(rx, t_start_ms=meta["t0_ms"], duration=segs[-1][1])
    E = motion_energy(X)
    t = (np.arange(len(E)) + 0.5) / cfg.FS
    def mean_in(state, skip):
        m = np.zeros(len(t), bool)
        for a, b, s in segs:
            if s == state:
                m |= (t >= a + skip) & (t < b - END_S)
        return float(E[m].mean()) if m.any() else np.nan
    e_walk, e_stop = mean_in("marche", 1.0), mean_in("debout", SKIP_S)
    ratio = e_walk / max(e_stop, 1e-9)
    lvl = OK if ratio >= 2 else WARN if ratio >= 1.3 else BAD
    print("   %smouvement marche / debout = %.1f (attendu ≥ 2 : la personne se voit dans le signal)" % (lvl, ratio))
    if lvl != OK:
        verdict.append((lvl, "marche et arrêts peu différents (rapport %.1f) : personne hors des liens, "
                             "ou arrêts pas immobiles ?" % ratio))
    return X


def stop_profiles(meta, raw, order):
    """Pour chaque arrêt : empreinte (forme moyenne de l'amplitude, 4 RX) sur chaque moitié de l'arrêt."""
    stops = [s for s in meta["consignes"] if s[2] == "debout"]
    t0 = meta["t0_ms"]
    out = []
    for k, (a, b, _) in enumerate(stops):
        if k >= len(order):
            break
        lo, hi = a + SKIP_S, b - END_S
        mid = (lo + hi) / 2
        halves = []
        for h0, h1 in ((lo, mid), (mid, hi)):
            vec = []
            for n in cfg.RX_NAMES:
                if n not in raw:
                    vec.append(np.full(len(cfg.SC_COLS), np.nan))
                    continue
                t, H = clean_frames(*raw[n])
                m = (t >= t0 + h0 * 1000) & (t < t0 + h1 * 1000)
                if m.sum() < 10:
                    vec.append(np.full(H.shape[1], np.nan))
                    continue
                A = np.abs(H[m])
                A = A / np.maximum(A.mean(1, keepdims=True), 1e-6)     # forme (indépendante du gain AGC)
                vec.append(A.mean(0))
            halves.append(np.concatenate(vec))
        out.append({"repere": order[k], "h": halves, "all": np.nanmean(halves, 0)})
    return out


def match(queries, refs):
    """1 plus proche voisin (distance euclidienne sur dimensions standardisées)."""
    Q = np.array(queries)
    R = np.array(refs)
    keep = ~np.isnan(Q).any(0) & ~np.isnan(R).any(0)
    Q, R = Q[:, keep], R[:, keep]
    mu, sd = R.mean(0), R.std(0) + 1e-6
    Q, R = (Q - mu) / sd, (R - mu) / sd
    d = ((Q[:, None, :] - R[None, :, :]) ** 2).sum(-1)
    return d.argmin(1), int(keep.sum())


def report_matching(title, q_names, r_names, pred, verdict, cross):
    exact = np.mean([q_names[i] == r_names[j] for i, j in enumerate(pred)])
    quad = np.mean([quadrant(q_names[i]) == quadrant(r_names[j]) for i, j in enumerate(pred)])
    print("   %s" % title)
    good = exact >= (0.5 if cross else 0.8)
    lvl = OK if good else WARN if exact >= 0.25 else BAD
    print("   %srepère exact : %d %% (hasard 6 %%) · bon quadrant : %d %% (hasard 25 %%)" % (lvl, 100 * exact, 100 * quad))
    # carte 4 x 4 : rangée 4 en haut (côté RX4), colonne A à gauche (côté RX1)
    res = {q_names[i]: ("ok" if q_names[i] == r_names[j] else r_names[j]) for i, j in enumerate(pred)}
    print("        RX4 côté haut ; chaque case = repère reconnu ('ok' ou repère confondu ; '--' = absent)")
    for row in "4321":
        print("        " + "  ".join("%s:%-3s" % (c + row, res.get(c + row, "--")) for c in "ABCD"))
    if lvl != OK:
        verdict.append((lvl, "%s : repères mal distingués (%d %%)" % (title.strip(" :"), 100 * exact)))


# --------------------------------------------------------------------------
def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sessions", nargs="+", help="1 ou 2 dossiers de session (2 = deux passages du même sujet)")
    ap.add_argument("--ordre", type=int, nargs="+", required=True, choices=sorted(ORDRES),
                    help="numéro de l'ordre des repères de chaque session (même nombre que de sessions)")
    a = ap.parse_args()
    if len(a.ordre) != len(a.sessions):
        raise SystemExit("donner un --ordre par session")

    verdict = []
    profs = []
    for d, o in zip(a.sessions, a.ordre):
        print("=" * 78)
        print("Session %s  (ordre %d)" % (os.path.basename(os.path.normpath(d)), o))
        meta, raw = load_session(d)
        check_acquisition(meta, raw, verdict)
        check_presence(meta, raw, verdict)
        P = stop_profiles(meta, raw, ORDRES[o])
        profs.append(P)
        print("\nC. Signal de position")
        if len(P) < 4:
            print("   %strop peu d'arrêts exploitables" % BAD)
            verdict.append((BAD, "trop peu d'arrêts"))
            continue
        names = [p["repere"] for p in P]
        pred, dims = match([p["h"][1] for p in P], [p["h"][0] for p in P])
        report_matching("même passage (2e moitié de chaque arrêt reconnue d'après la 1re) :", names, names,
                        pred, verdict, cross=False)
        print("   NB : un bon score ici ne prouve PAS que la position est captée (une dérive du signal dans le temps\n"
              "        suffit à le réussir). Un mauvais score, en revanche, signale un problème. Le test qui compte\n"
              "        est C' : deux passages du même sujet dans deux ordres différents.")
    if len(profs) == 1:
        verdict.append((WARN, "un seul passage : la position n'est pas vérifiable (donner les 2 passages du sujet)"))
    if len(profs) == 2 and len(profs[0]) >= 4 and len(profs[1]) >= 4:
        print("=" * 78)
        print("C'. Entre les deux passages")
        r_names = [p["repere"] for p in profs[0]]
        q_names = [p["repere"] for p in profs[1]]
        pred, _ = match([p["all"] for p in profs[1]], [p["all"] for p in profs[0]])
        report_matching("passage 2 reconnu d'après le passage 1 :", q_names, r_names, pred, verdict, cross=True)

    print("=" * 78)
    bad = [v for v in verdict if v[0] == BAD]
    if bad:
        print("VERDICT : À REFAIRE")
    elif verdict:
        print("VERDICT : UTILISABLE, avec réserves")
    else:
        print("VERDICT : BONNE PRISE")
    for lvl, msg in verdict:
        print("  %s%s" % (lvl, msg))


if __name__ == "__main__":
    main()
