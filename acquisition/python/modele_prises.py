# -*- coding: utf-8 -*-
"""
WISEE - petit modele de reconnaissance (numpy seul) appris sur les prises courtes 09_prises/.

Il predit pour une prise de 20 s (RX1..RX4.csv) :
  - la CLASSE  : EMPTY vide, ST debout, SI assis, WA marche, SD s'asseoir, GU se lever,
                 LD s'allonger, FA chute ;
  - la ZONE    : Z1..Z4 (cote RX1..RX4) ou centre (a cote de S).
Methode : caracteristiques simples par RX (profil d'amplitude par bande de sous-porteuses
relatif a la piece vide, energie de mouvement sur 0-8 / 8-12 / 12-20 s, changement de profil
entre le debut et la fin), standardisees, puis k plus proches voisins.
Valable UNIQUEMENT pour le montage ou il a ete appris (S au milieu, cartes non touchees).

Usage (depuis PFE\\code\\wisee) :
  venv\\Scripts\\python.exe modele_prises.py --montage S_milieu                 (validation croisee)
  venv\\Scripts\\python.exe modele_prises.py --montage S_milieu --predire DOSSIER_PRISE
"""
import argparse
import datetime as dt
import glob
import json
import os

import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
RX = ["RX1", "RX2", "RX3", "RX4"]
NB = 8                       # bandes de sous-porteuses
SEG = [(0, 8), (8, 12), (12, 20)]
NOMS = {"EMPTY": "piece vide", "ST": "debout immobile", "SI": "assis immobile", "WA": "marche",
        "SD": "s'asseoir", "GU": "se lever", "LD": "s'allonger", "FA": "chute",
        "BS": "s'asseoir brusquement", "PU": "ramasser un objet", "LR": "s'allonger rapidement",
        "CR": "s'accroupir", "SF": "s'asseoir par terre"}


def lire_rx(f):
    try:
        a = np.loadtxt(f, delimiter=",", ndmin=2)
    except (OSError, ValueError):
        return None
    if a.shape[0] < 50 or a.shape[1] < 129:
        return None
    t = (a[:, 0] - a[0, 0]) / 1000.0
    v = a[:, 1:129]
    amp = np.sqrt(v[:, 0::2] ** 2 + v[:, 1::2] ** 2)
    return t, amp


def bandes(amp, utiles):
    x = amp[:, utiles]
    return np.stack([b.mean(1) for b in np.array_split(x, NB, axis=1)], 1)   # (T, NB)


def sous_porteuses_utiles(dossiers):
    """Sous-porteuses non nulles (bandes de garde exclues), communes a tous les RX."""
    s = None
    for d in dossiers[:10]:
        for n in RX:
            r = lire_rx(os.path.join(d, n + ".csv"))
            if r is None:
                continue
            m = r[1].mean(0) > 1.0
            s = m if s is None else (s & m)
    return np.where(s)[0] if s is not None else np.arange(64)


def caracteristiques(d, utiles, ref):
    f = []
    for n in RX:
        r = lire_rx(os.path.join(d, n + ".csv"))
        if r is None:
            return None
        t, amp = r
        b = bandes(amp, utiles)                                       # (T, NB)
        db = 20 * np.log10(b + 1e-6)
        f += list(db.mean(0) - ref[n])                                # profil vs piece vide
        dif = np.abs(np.diff(b, axis=0)).mean(1) / (b.mean() + 1e-6)  # mouvement trame a trame
        for a0, a1 in SEG:
            m = (t[1:] >= a0) & (t[1:] < a1)
            f.append(np.log(dif[m].mean() + 1e-6) if m.any() else 0.0)
            m2 = (t >= a0) & (t < a1)
            f.append(np.log(b[m2].std(0).mean() / (b.mean() + 1e-6) + 1e-6) if m2.sum() > 2 else 0.0)
        m0, m1 = t < 6, t >= 14
        if m0.any() and m1.any():
            f += list(db[m1].mean(0) - db[m0].mean(0))                # changement debut -> fin
        else:
            f += [0.0] * NB
    return np.array(f)


def reference_vide(dossiers_vides, utiles):
    ref = {}
    for n in RX:
        prof = []
        for d in dossiers_vides:
            r = lire_rx(os.path.join(d, n + ".csv"))
            if r is not None:
                prof.append((20 * np.log10(bandes(r[1], utiles) + 1e-6)).mean(0))
        ref[n] = np.mean(prof, 0) if prof else np.zeros(NB)
    return ref


LRX = NB + 6 + NB      # caracteristiques par RX : profil (NB), mouvement (6), changement (NB)
COL_CLASSE = [r * LRX + NB + j for r in range(4) for j in range(6)]      # mouvement
COL_ZONE = [r * LRX + j for r in range(4) for j in range(NB)]            # profil vs piece vide
GROUPES = {"EMPTY": "vide", "ST": "immobile", "SI": "immobile", "WA": "marche",
           "SD": "transition", "GU": "transition", "LD": "transition", "FA": "chute",
           "BS": "presque_chute", "PU": "presque_chute", "LR": "presque_chute", "CR": "presque_chute",
           "SF": "presque_chute"}


class Modele:
    def __init__(self, camp, k=3):
        self.camp, self.k = camp, k
        protos = [p for p in glob.glob(os.path.join(camp, "09_prises", "*", "*", "protocole.json"))
                  if "_rejets" not in p]
        self.meta, dossiers = [], []
        for p in sorted(protos):
            j = json.load(open(p, encoding="utf-8"))
            dossiers.append(os.path.dirname(p))
            self.meta.append({"prise": j["prise"], "classe": j.get("classe", ""), "zone": j.get("zone", "") or "-",
                              "sujet": j.get("sujet", "")})
        for f in sorted(glob.glob(os.path.join(camp, "01_vide", "*", "RX1.csv"))):   # pieces vides 60 s
            dossiers.append(os.path.dirname(f))
            self.meta.append({"prise": os.path.basename(os.path.dirname(f)), "classe": "EMPTY", "zone": "-", "sujet": ""})
        if not dossiers:
            raise SystemExit("aucune prise d'apprentissage dans %s\\09_prises" % camp)
        self.utiles = sous_porteuses_utiles(dossiers)
        vides = [d for d, m in zip(dossiers, self.meta) if m["classe"] == "EMPTY"]
        self.ref = reference_vide(vides, self.utiles)
        X, garde = [], []
        for i, d in enumerate(dossiers):
            x = caracteristiques(d, self.utiles, self.ref)
            if x is not None:
                X.append(x)
                garde.append(i)
        self.meta = [self.meta[i] for i in garde]
        self.X = np.array(X)
        self.mu, self.sd = self.X.mean(0), self.X.std(0) + 1e-6
        self.Z = (self.X - self.mu) / self.sd
        for q in self.meta:
            q["groupe"] = GROUPES.get(q["classe"], q["classe"])

    def _voisins(self, z, cols, exclure=None):
        d = np.sqrt(((self.Z[:, cols] - z[cols]) ** 2).sum(1))
        if exclure is not None:
            d[exclure] = np.inf
        return np.argsort(d)[:self.k], d

    def _vote(self, idx, d, cle):
        sc = {}
        for i in idx:
            sc[self.meta[i][cle]] = sc.get(self.meta[i][cle], 0) + 1.0 / (d[i] + 1e-6)
        tot = sum(sc.values())
        best = max(sc, key=sc.get)
        return best, sc[best] / tot

    def predire_z(self, z, exclure=None):
        idx, d = self._voisins(z, COL_CLASSE, exclure)
        c, pc = self._vote(idx, d, "classe")
        g, pg = self._vote(idx, d, "groupe")
        voisins = [self.meta[i]["prise"] for i in idx]
        idz, dz = self._voisins(z, COL_ZONE, exclure)
        mz = [i for i in range(len(self.meta)) if self.meta[i]["classe"] != "EMPTY"]
        idz = [i for i in np.argsort(dz) if i in mz][:self.k]
        zo, pz = self._vote(idz, dz, "zone")
        if c == "EMPTY":
            zo, pz = "-", 1.0
        return c, pc, zo, pz, voisins, g, pg

    def predire(self, dossier):
        x = caracteristiques(dossier, self.utiles, self.ref)
        if x is None:
            return None
        return self.predire_z((x - self.mu) / self.sd)

    def validation(self):
        """Laisser-un-dehors : chaque prise predite par toutes les autres."""
        okc = okz = nz = okg = 0
        par = {}
        for i, m in enumerate(self.meta):
            c, _, zo, _, _, g, _ = self.predire_z(self.Z[i], exclure=i)
            okc += c == m["classe"]
            okg += g == m["groupe"]
            par.setdefault(m["classe"], [0, 0])
            par[m["classe"]][0] += c == m["classe"]
            par[m["classe"]][1] += 1
            if m["classe"] != "EMPTY":
                nz += 1
                okz += zo == m["zone"]
        n = len(self.meta)
        print("Apprentissage : %d prises (%s)" % (n, ", ".join("%s %d" % (k, v[1]) for k, v in sorted(par.items()))))
        print("Validation (chaque prise predite par les autres) : classe %d/%d = %.0f %%, "
              "groupe %d/%d = %.0f %%, zone %d/%d = %.0f %%"
              % (okc, n, 100.0 * okc / n, okg, n, 100.0 * okg / n, okz, nz, 100.0 * okz / max(nz, 1)))
        print("  par classe : " + "  ".join("%s %d/%d" % (k, v[0], v[1]) for k, v in sorted(par.items())))
        print("  (hasard : classe ~%.0f %%, groupe ~20 %%, zone ~20 %%)" % (100.0 / max(len(par), 1)))
        return okc / n, okg / n, okz / max(nz, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=dt.date.today().isoformat())
    ap.add_argument("--montage", default="S_milieu")
    ap.add_argument("--racine", default=os.path.join(ICI, "data"))
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--predire", nargs="*", default=[])
    a = ap.parse_args()
    camp = os.path.join(a.racine, "CLASSE_%s" % a.date + ("_" + a.montage if a.montage else ""))
    m = Modele(camp, k=a.k)
    m.validation()
    for d in a.predire:
        r = m.predire(d)
        if r is None:
            print("%s : CSV illisibles" % d)
            continue
        c, pc, zo, pz, v, g, pg = r
        print("%s -> %s (%s, %.0f %%)  groupe %s (%.0f %%)  zone %s (%.0f %%)  voisins %s"
              % (os.path.basename(d), c, NOMS.get(c, c), 100 * pc, g, 100 * pg, zo, 100 * pz, " ".join(v)))


if __name__ == "__main__":
    main()
