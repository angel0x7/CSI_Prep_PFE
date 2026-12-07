# -*- coding: utf-8 -*-
"""
WISEE - copie les prises d'une campagne vers le depot git CSI_Prep_PFE (sans les .txt).

Copie dans CSI_Prep_PFE/acquisition/data/<campagne>/ toutes les prises COMPLETES
(scenario alle jusqu'au bout), sauf les tests de reception (00_test), puis refait index.csv.
Ne copie que ce qui est nouveau ou modifie. Ne lance AUCUNE commande git.

Usage (depuis PFE\\code\\wisee) :
  venv\\Scripts\\python.exe copier_vers_depot.py                    (campagne CLASSE_<aujourd'hui>)
  venv\\Scripts\\python.exe copier_vers_depot.py CLASSE_2026-12-01
  venv\\Scripts\\python.exe copier_vers_depot.py CLASSE_2026-12-07_S_milieu
Ensuite, dans CSI_Prep_PFE : git pull --rebase, git add acquisition/data/<campagne>, git commit, git push.
"""
import datetime as dt
import filecmp
import glob
import json
import os
import shutil
import subprocess
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
DEPOT = os.path.normpath(os.path.join(ICI, "..", "CSI_Prep_PFE", "acquisition"))
DOCS = ["README.md", "fiche_seance.md", "montage.csv", "reperes.csv", "sujets.csv"]


def complete(d):
    """Prise complete = la derniere etiquette finit a la duree prevue du scenario."""
    p, lab = os.path.join(d, "protocole.json"), os.path.join(d, "labels.csv")
    if not (os.path.exists(p) and os.path.exists(lab)):
        return False
    duree = json.load(open(p, encoding="utf-8")).get("duree_scenario_s", 0)
    lignes = open(lab, encoding="utf-8").read().strip().splitlines()[1:]
    return bool(lignes) and float(lignes[-1].split(",")[3]) >= duree - 0.5


def main():
    camp = sys.argv[1] if len(sys.argv) > 1 else "CLASSE_%s" % dt.date.today().isoformat()
    src = os.path.join(ICI, "data", camp)
    dst = os.path.join(DEPOT, "data", camp)
    if not os.path.isdir(src):
        raise SystemExit("introuvable : %s" % src)
    if not os.path.isdir(DEPOT):
        raise SystemExit("depot introuvable : %s" % DEPOT)
    nouv, ecart = [], []
    for f in DOCS + [os.path.basename(x) for x in glob.glob(os.path.join(src, "ORDRE_PRISES_*.md"))]:   # docs : copies seulement si absentes (le README du depot est enrichi a la main)
        if os.path.exists(os.path.join(src, f)) and not os.path.exists(os.path.join(dst, f)):
            os.makedirs(dst, exist_ok=True)
            shutil.copy2(os.path.join(src, f), os.path.join(dst, f))
    for s in sorted(glob.glob(os.path.join(src, "**", "summary.json"), recursive=True)):
        d = os.path.dirname(s)
        rel = os.path.relpath(d, src)
        if rel.replace("\\", "/").startswith("00_test") or "_rejets" in rel:
            continue
        if not complete(d):
            ecart.append(rel)
            continue
        cible = os.path.join(dst, rel)
        os.makedirs(cible, exist_ok=True)
        change = False
        for f in os.listdir(d):
            if f.endswith(".txt"):
                continue
            a, b = os.path.join(d, f), os.path.join(cible, f)
            if not os.path.exists(b) or not filecmp.cmp(a, b, shallow=False):
                shutil.copy2(a, b)
                change = True
        if change:
            nouv.append(rel)
    print("Prises copiees ou mises a jour (%d) :" % len(nouv))
    for r in nouv:
        print("  + " + r)
    if ecart:
        print("Prises incompletes NON copiees (%d) : %s" % (len(ecart), ", ".join(ecart)))
    subprocess.run([sys.executable, os.path.join(ICI, "enregistrer_classe.py"), "index",
                    "--racine", os.path.join(DEPOT, "data"), "--date", camp.replace("CLASSE_", "")])
    print("\nEnsuite, dans PowerShell :")
    print("  cd %s" % os.path.dirname(DEPOT))
    print("  git pull --rebase")
    print("  git add acquisition/data/%s" % camp)
    print("  git status          (aucun .txt ne doit apparaitre)")
    print('  git commit -m "Classe : nouvelles prises"')
    print("  git push")


if __name__ == "__main__":
    main()
