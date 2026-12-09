# -*- coding: utf-8 -*-
"""
WISEE - copie les prises d'une campagne enregistree sur ce PC (data/CLASSE_<date>[_<montage>]/, rangee par
enregistrer_classe.py) vers le depot git, AU FORMAT DU DEPOT (depuis le 09/12/2026) :

    CSI_Prep_PFE/acquisition/data/<date>/[<variante>/]<activite>_<NNN>/
        RX1..RX4.csv, labels.csv, protocole.json (+ activite, detail, nb_rx, ancien_chemin), summary.json

- seules les prises COMPLETES sont copiees ; jamais 00_test, _rejets ni les .txt ;
- une prise deja copiee est reconnue par protocole.json -> ancien_chemin (elle est mise a jour, pas dupliquee) ;
- les nouvelles prises prennent les numeros suivants, dans l'ordre chronologique ;
- a la fin, data/index.csv est regenere (index_data.py du depot).

Usage (depuis PFE\\code\\wisee) :
  venv\\Scripts\\python.exe copier_vers_depot.py                             (CLASSE_<aujourd'hui>)
  venv\\Scripts\\python.exe copier_vers_depot.py CLASSE_2026-12-07_S_milieu
  venv\\Scripts\\python.exe copier_vers_depot.py CLASSE_2026-12-07_S_milieu --essai   (affiche sans copier)
Ensuite, dans CSI_Prep_PFE : git pull --rebase ; git add -A acquisition/data ; git commit ; git push.
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import shutil
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
DEPOT = os.path.normpath(os.path.join(ICI, "..", "CSI_Prep_PFE", "acquisition"))
sys.path.insert(0, os.path.join(DEPOT, "python"))
DOCS = ["README.md", "fiche_seance.md", "montage.csv", "reperes.csv", "sujets.csv"]
CODES = {"EMPTY": "vide", "ST": "debout", "SI": "assis", "WA": "marche", "SD": "s-asseoir", "GU": "se-lever",
         "LD": "s-allonger", "FA": "chute", "BS": "s-asseoir-brusque", "PU": "ramasser",
         "LR": "s-allonger-vite", "CR": "s-accroupir", "SF": "s-asseoir-sol"}
VARIANTE_DEFAUT = {"CLASSE_2026-12-07": "S_position1",            # campagnes enregistrees sans --montage
                   "CLASSE_2026-12-09": "S_milieu_ancien_firmware"}


def jlit(f):
    return json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}


def complete(d):
    """Prise complete = la derniere etiquette finit a la duree prevue du scenario."""
    p, lab = os.path.join(d, "protocole.json"), os.path.join(d, "labels.csv")
    if not (os.path.exists(p) and os.path.exists(lab)):
        return False
    duree = jlit(p).get("duree_scenario_s", 0)
    lignes = open(lab, encoding="utf-8").read().strip().splitlines()[1:]
    return bool(lignes) and float(lignes[-1].split(",")[3]) >= duree - 0.5


def activite(p):
    b = p.get("bloc", "")
    if b in ("prises",):
        return CODES.get(p.get("classe", ""), p.get("classe", "").lower())
    return {"vide": "vide", "aller_retour": "allers-retours", "test_aveugle": "aveugle",
            "position": "positions-aveugle", "position_aveugle": "aveugle", "chute": "chute",
            "marche_libre": "marche"}.get(b) or (
        ("localisation" if p.get("ordre") else "allers-retours") if b == "localisation" else b.replace("_", "-"))


def detail(p):
    b = p.get("bloc", "")
    if b == "localisation" and p.get("ordre"):
        return "ordre %s, 16 reperes" % p["ordre"]
    t = p.get("trajet")
    if t:
        return "%s-%s, %d allers %d retours" % (t["de"], t["a"], t["allers"], t["allers"] - 1)
    if b == "test":
        return "test de reception %g s" % p.get("duree_scenario_s", 0)
    if b in ("test_aveugle", "position_aveugle"):
        return "%g s, verite non notee" % p.get("duree_scenario_s", 0)
    if b == "position":
        et = p.get("etapes", [])
        pos = [e["duree_s"] for e in et if e["etiquette"] == "position"]
        dep = [e["duree_s"] for e in et if e["etiquette"] == "deplacement"]
        return "%d cases inconnues, %g s immobile + %g s de deplacement" % (len(pos), pos[0] if pos else 0,
                                                                          dep[0] if dep else 0)
    return p.get("posture") or p.get("sens") or ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("campagne", nargs="?", default="CLASSE_%s" % dt.date.today().isoformat())
    ap.add_argument("--essai", action="store_true", help="affiche ce qui serait copie, sans rien ecrire")
    ap.add_argument("--avec-tests", action="store_true", help="copie aussi les tests de reception (00_test -> test_NNN)")
    a = ap.parse_args()
    camp = a.campagne
    src = os.path.join(ICI, "data", camp)
    if not os.path.isdir(src):
        raise SystemExit("introuvable : %s" % src)
    m = re.match(r"^CLASSE_(\d{4}-\d{2}-\d{2})(?:_(.+))?$", camp)
    if not m:
        raise SystemExit("nom de campagne attendu : CLASSE_AAAA-MM-JJ[_montage]")
    date, variante = m.group(1), m.group(2) or VARIANTE_DEFAUT.get(camp, "")
    base = os.path.join(DEPOT, "data", date, variante) if variante else os.path.join(DEPOT, "data", date)

    deja, nums = {}, {}
    for pf in glob.glob(os.path.join(base, "*_[0-9][0-9][0-9]", "protocole.json")):
        d = os.path.dirname(pf)
        act, n = os.path.basename(d).rsplit("_", 1)
        nums[act] = max(nums.get(act, 0), int(n))
        anc = jlit(pf).get("ancien_chemin")
        if anc:
            deja[anc] = d

    prises, ecart = [], []
    for s in glob.glob(os.path.join(src, "**", "summary.json"), recursive=True):
        d = os.path.dirname(s)
        rel = os.path.relpath(d, src).replace("\\", "/")
        if (rel.startswith("00_test") and not a.avec_tests) or "_rejets" in rel:
            continue
        if not complete(d):
            ecart.append(rel)
            continue
        prises.append((jlit(s).get("date", ""), rel, d))
    prises.sort()

    nouv, maj = [], []
    for _, rel, d in prises:
        p = jlit(os.path.join(d, "protocole.json"))
        anc = "%s/%s" % (camp, rel)
        act = activite(p)
        if anc in deja:
            cible = deja[anc]
        else:
            nums[act] = nums.get(act, 0) + 1
            cible = os.path.join(base, "%s_%03d" % (act, nums[act]))
        nb_rx = len(glob.glob(os.path.join(d, "RX*.csv")))
        p.update({"activite": act, "detail": detail(p), "variante": variante, "date_campagne": date,
                  "nb_rx": nb_rx, "nb_personnes": 0 if act == "vide" else 1, "ancien_chemin": anc})
        change = anc not in deja
        if not a.essai:
            os.makedirs(cible, exist_ok=True)
            for f in os.listdir(d):
                if f.endswith(".txt") or f == "protocole.json" or os.path.isdir(os.path.join(d, f)):
                    continue
                x, y = os.path.join(d, f), os.path.join(cible, f)
                if not os.path.exists(y) or open(x, "rb").read() != open(y, "rb").read():
                    shutil.copy2(x, y)
                    change = True
            txt = json.dumps(p, indent=2, ensure_ascii=False)
            py = os.path.join(cible, "protocole.json")
            if not os.path.exists(py) or open(py, encoding="utf-8").read() != txt:
                open(py, "w", encoding="utf-8").write(txt)
                change = True
        if change:
            (maj if anc in deja else nouv).append("%s -> %s" % (rel, os.path.relpath(cible, os.path.join(DEPOT, "data"))))

    if not a.essai:
        for f in DOCS + [os.path.basename(x) for x in glob.glob(os.path.join(src, "ORDRE_PRISES_*.md"))]:
            if os.path.exists(os.path.join(src, f)) and not os.path.exists(os.path.join(base, f)):
                os.makedirs(base, exist_ok=True)
                shutil.copy2(os.path.join(src, f), os.path.join(base, f))
    print("%s -> %s" % (camp, os.path.relpath(base, DEPOT)))
    print("Nouvelles prises (%d) :" % len(nouv))
    for r in nouv:
        print("  + " + r)
    if maj:
        print("Prises deja dans le depot, mises a jour (%d) :" % len(maj))
        for r in maj:
            print("  ~ " + r)
    if ecart:
        print("Prises incompletes NON copiees (%d) : %s" % (len(ecart), ", ".join(sorted(ecart))))
    if a.essai:
        print("(essai : rien n'a ete copie)")
        return
    import index_data
    index_data.construire_index(os.path.join(DEPOT, "data"))
    print("\nEnsuite, dans PowerShell :")
    print("  cd %s" % os.path.dirname(DEPOT))
    print("  git pull --rebase")
    print("  git add -A acquisition/data")
    print("  git status          (aucun .txt ne doit apparaitre)")
    print('  git commit -m "<date> : nouvelles prises"')
    print("  git push")


if __name__ == "__main__":
    main()
