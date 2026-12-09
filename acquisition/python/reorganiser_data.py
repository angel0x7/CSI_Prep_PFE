# -*- coding: utf-8 -*-
"""
WISEE - reorganisation unique de acquisition/data (09/12/2026) : un dossier par date, une sous-variante
si le montage change, prises nommees <activite>_<NNN>. Rien n'est efface : les fichiers sont deplaces,
les anciens index et dossiers vides partent dans --sauvegarde (hors du depot).

  python reorganiser_data.py                 (simulation : affiche le plan)
  python reorganiser_data.py --appliquer --sauvegarde ../../../wisee/_sauvegardes/reorg_20261209
"""
import argparse
import csv
import glob
import json
import os
import shutil
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import index_data  # noqa: E402

DATA = index_data.DATA
CODES = {"EMPTY": "vide", "ST": "debout", "SI": "assis", "WA": "marche", "SD": "s-asseoir",
         "GU": "se-lever", "LD": "s-allonger", "FA": "chute"}


def jlit(f):
    return json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}


def date_sum(d):
    s = jlit(os.path.join(d, "summary.json"))
    if not s:
        for f in glob.glob(os.path.join(d, "*_summary.json")):
            s = jlit(f)
    return s.get("date", "")


def plan():
    """-> liste de dict(src, date, var, act, detail, nb_pers, nb_rx, cle, zone, sens)."""
    P = []

    def add(src, date, var, act, detail="", nb_pers=1, cle=None, **kw):
        d = os.path.join(DATA, src)
        if not os.path.isdir(d):
            raise SystemExit("introuvable : %s" % src)
        P.append(dict(src=src, date=date, var=var, act=act, detail=detail, nb_pers=nb_pers,
                      cle=cle or date_sum(d), **kw))

    # 14/10 : 1 RX (serie), gain libre puis gain fige
    b = "2026-10-14_1RX/"
    add(b + "test1_A-B_branchees_PC", "2026-10-14", "1RX_gain_libre", "test", "essai : A et B branchees au PC", 0)
    add(b + "test2_2Mbauds", "2026-10-14", "1RX_gain_libre", "test", "essai : liaison serie 2 Mbauds", 0)
    add(b + "P1_vide_gain_libre", "2026-10-14", "1RX_gain_libre", "vide", "piece vide, A-B 3 m (P1)", 0)
    add(b + "P2_marche_gain_libre", "2026-10-14", "1RX_gain_libre", "marche", "(P2)")
    add(b + "P3_assis_gain_libre", "2026-10-14", "1RX_gain_libre", "assis", "(P3)")
    add(b + "T2.1_vide_gain_fixe", "2026-10-14", "1RX_gain_fixe", "vide", "(T2.1)", 0)
    add(b + "T2.2_marche_gain_fixe", "2026-10-14", "1RX_gain_fixe", "marche", "(T2.2)")
    add(b + "T2.3_assis_gain_fixe", "2026-10-14", "1RX_gain_fixe", "assis", "(T2.3)")
    # 14/10 : 2 RX, S au centre
    b = "2026-10-14_2RX/"
    add(b + "test_2RX_S_au_centre", "2026-10-14", "2RX", "test", "essai 2 RX, S au centre", 0)
    add(b + "L1_vide", "2026-10-14", "2RX", "vide", "L1", 0)
    add(b + "L2_marche_S-RX1", "2026-10-14", "2RX", "marche", "L2 : marche entre S et RX1")
    add(b + "L3_marche_S-RX2", "2026-10-14", "2RX", "marche", "L3 : marche entre S et RX2")
    add(b + "L1bis_vide_apres_reboot_RX1", "2026-10-14", "2RX", "vide", "L1bis : apres reboot de RX1", 0)
    # 21/10 : soutenance intermediaire, 2 RX
    b = "2026-10-21_soutenance_inter/"
    for qui in ("repetition_12h", "jury"):
        add(b + qui + "/D1_presence_immobile", "2026-10-21", "", "debout", "D1 presence immobile (%s)" % qui)
        add(b + qui + "/D2_allers_retours", "2026-10-21", "", "marche", "D2 allers-retours (%s)" % qui)
    # 04/11 : 3 RX en UDP
    b = "2026-11-04_3RX_UDP/"
    add(b + "test_transport_30s", "2026-11-04", "", "test", "transport UDP 30 s", 0)
    add(b + "vide", "2026-11-04", "", "vide", "debut perturbe", 0)
    add(b + "marche_allers-retours", "2026-11-04", "", "marche", "allers-retours")
    add(b + "vide_sortie_15s", "2026-11-04", "", "vide", "reference : piece vraiment vide (vide_sortie_15s)", 0)
    # 10/11 : ex-DATASET, 4 RX ; p<N> = nombre de personnes
    for d in sorted(glob.glob(os.path.join(DATA, "DATASET", "*", "p*", "prise_*"))):
        rel = os.path.relpath(d, DATA).replace("\\", "/")
        _, act, pn, pr = rel.split("/")
        n = int(pn[1:])
        add(rel, "2026-11-10", "%dpers" % max(n, 1), act, "%d personne(s)" % n if n != 1 else "", n,
            cle=pr)
    # 01/12 : classe, S position 1
    b = "CLASSE_2026-12-01/"
    for d in sorted(glob.glob(os.path.join(DATA, b, "01_vide", "vide_*"))):
        add(os.path.relpath(d, DATA), "2026-12-01", "", "vide", "", 0)
    for d in sorted(glob.glob(os.path.join(DATA, b, "02_localisation", "*", "ordre*"))):
        o = os.path.basename(d)[5]
        add(os.path.relpath(d, DATA), "2026-12-01", "", "localisation", "ordre %s, 16 reperes" % o)
    # 07/12 matin : S position 1
    b = "CLASSE_2026-12-07/"
    for d in sorted(glob.glob(os.path.join(DATA, b, "01_vide", "vide_*"))):
        add(os.path.relpath(d, DATA), "2026-12-07", "S_position1", "vide", "", 0)
    for d in sorted(glob.glob(os.path.join(DATA, b, "02_localisation", "*", "A1-D4*"))):
        add(os.path.relpath(d, DATA), "2026-12-07", "S_position1", "allers-retours", "A1-D4, 4 allers 3 retours")
    # 07/12 : S au milieu
    b = "CLASSE_2026-12-07_S_milieu/"
    V = ("2026-12-07", "S_milieu")
    for d in sorted(glob.glob(os.path.join(DATA, b, "01_vide", "vide_*"))):
        add(os.path.relpath(d, DATA), *V, "vide", "", 0)
    for d in sorted(glob.glob(os.path.join(DATA, b, "02_localisation", "*", "*"))):
        n = os.path.basename(d)
        if n.startswith("ordre"):
            add(os.path.relpath(d, DATA), *V, "localisation", "ordre %s, 16 reperes" % n[5])
        else:
            add(os.path.relpath(d, DATA), *V, "allers-retours", "A1-D4, 4 allers 3 retours")
    for d in sorted(glob.glob(os.path.join(DATA, b, "09_prises", "*", "*"))):
        n = os.path.basename(d)
        if n.startswith("_"):
            continue
        p = jlit(os.path.join(d, "protocole.json"))
        code = n.split("_")[0]
        add(os.path.relpath(d, DATA), *V, CODES[code], p.get("posture", ""), 0 if code == "EMPTY" else 1,
            zone=p.get("zone"), sens=p.get("sens"))
    for d in sorted(glob.glob(os.path.join(DATA, b, "10_test_aveugle", "TEST_*"))):
        add(os.path.relpath(d, DATA), *V, "aveugle", "20 s, verite non notee")
    for d in sorted(glob.glob(os.path.join(DATA, b, "11_positions_aveugle", "POS_*"))):
        add(os.path.relpath(d, DATA), *V, "aveugle", "10 s, verite non notee")
    for d in sorted(glob.glob(os.path.join(DATA, b, "11_positions_aveugle", "positions*"))):
        add(os.path.relpath(d, DATA), *V, "positions-aveugle", "16 cases inconnues, 10 s immobile + 5 s de deplacement")

    # numerotation chronologique par (date, variante, activite)
    groupes = {}
    for x in P:
        groupes.setdefault((x["date"], x["var"], x["act"]), []).append(x)
    for k, g in groupes.items():
        g.sort(key=lambda x: (x["cle"], x["src"]))
        for i, x in enumerate(g, 1):
            x["dst"] = "/".join([s for s in (x["date"], x["var"]) if s] + ["%s_%03d" % (x["act"], i)])
    return P


DOCS = [  # (source, destination) relatifs a data/
    ("CLASSE_2026-12-01/%s", "2026-12-01/%s", ["README.md", "fiche_seance.md", "montage.csv", "reperes.csv", "sujets.csv"]),
    ("CLASSE_2026-12-07/%s", "2026-12-07/S_position1/%s", ["README.md", "fiche_seance.md", "montage.csv", "reperes.csv", "sujets.csv"]),
    ("CLASSE_2026-12-07_S_milieu/%s", "2026-12-07/S_milieu/%s",
     ["README.md", "fiche_seance.md", "montage.csv", "reperes.csv", "sujets.csv", "ORDRE_PRISES_2026-12-07.md",
      "ORDRE_PRISES_CHUTES.md"]),
    ("DATASET/%s", "2026-11-10/%s", ["README.md", "correspondance_anciens_noms.csv"]),
]
NOTE = ("> **Réorganisé le 09/12/2026** : les noms de dossiers cités ci-dessous sont les anciens. "
        "Nouveaux noms : `acquisition/data/index.csv` (colonne `ancien_chemin`) et `acquisition/data/README.md`.\n\n")


def completer(dst, x):
    """Dans le dossier deplace : RX1.csv / summary.json pour les sessions 1 RX, protocole.json, labels.csv."""
    for f in glob.glob(os.path.join(dst, "session_*_summary.json")):
        s = jlit(f)
        stats = {k: s[k] for k in ("frames", "duration_s", "mean_fps", "lost", "loss_pct", "duplicates",
                                   "reordered", "bad_lines", "interval_mean_ms", "interval_p95_ms",
                                   "interval_max_ms", "rssi_mean_dbm") if k in s}
        s["receivers"] = {"RX1": stats}
        json.dump(s, open(os.path.join(dst, "summary.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
        os.rename(f, os.path.join(dst, "_ancien_" + os.path.basename(f)))
    for f in glob.glob(os.path.join(dst, "session_*.csv")):
        os.rename(f, os.path.join(dst, "RX1.csv"))
    nb_rx = len(glob.glob(os.path.join(dst, "RX*.csv")))
    pf = os.path.join(dst, "protocole.json")
    p = jlit(pf)
    p.update({"activite": x["act"], "detail": x["detail"] or p.get("detail", ""), "variante": x["var"],
              "date_campagne": x["date"], "nb_rx": nb_rx, "nb_personnes": x["nb_pers"],
              "ancien_chemin": x["src"].replace("\\", "/")})
    if x.get("zone") is not None:
        p["zone"] = x["zone"]
    if x.get("sens") is not None:
        p["sens"] = x["sens"]
    json.dump(p, open(pf, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    lf = os.path.join(dst, "labels.csv")
    if not os.path.exists(lf):
        ts = []
        for f in sorted(glob.glob(os.path.join(dst, "RX*.csv"))):
            lignes = open(f, encoding="utf-8").read().strip().splitlines()
            if lignes:
                ts += [int(float(lignes[0].split(",")[0])), int(float(lignes[-1].split(",")[0]))]
        t0, t1 = (min(ts), max(ts)) if ts else (0, 0)
        with open(lf, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["debut_ms", "fin_ms", "debut_s", "fin_s", "etiquette", "detail"])
            w.writerow([t0, t1, 0.0, round((t1 - t0) / 1000, 2), x["act"], x["detail"]])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--appliquer", action="store_true")
    ap.add_argument("--sauvegarde", default="")
    a = ap.parse_args()
    memo = os.path.join(ICI, "_plan_reorg.json")
    if os.path.exists(memo):
        P = json.load(open(memo, encoding="utf-8"))      # reprise apres interruption
    else:
        P = plan()
        if a.appliquer:
            json.dump(P, open(memo, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    dst = [x["dst"] for x in P]
    assert len(dst) == len(set(dst)), "collision de noms"
    for x in P:   # reprise possible : source deja deplacee = on complete seulement
        assert not (os.path.exists(os.path.join(DATA, x["src"])) and os.path.exists(os.path.join(DATA, x["dst"]))), \
            "existe deja : " + x["dst"]
    res = {}
    for x in P:
        k = "/".join(x["dst"].split("/")[:-1])
        res.setdefault(k, {}).setdefault(x["act"], 0)
        res[k][x["act"]] += 1
    for k in sorted(res):
        print("%-28s %s" % (k, "  ".join("%s %d" % (a_, n) for a_, n in sorted(res[k].items()))))
    print("%d prises" % len(P))
    if not a.appliquer:
        for x in P[:5] + P[-5:]:
            print("  %s -> %s" % (x["src"], x["dst"]))
        return
    if not a.sauvegarde:
        raise SystemExit("--sauvegarde obligatoire avec --appliquer")
    sauve = os.path.abspath(a.sauvegarde)
    os.makedirs(sauve, exist_ok=True)
    for x in P:
        d = os.path.join(DATA, x["dst"])
        os.makedirs(os.path.dirname(d), exist_ok=True)
        if os.path.exists(os.path.join(DATA, x["src"])):
            os.rename(os.path.join(DATA, x["src"]), d)
        completer(d, x)
    for src, dst, fichiers in DOCS:
        for f in fichiers:
            s, t = os.path.join(DATA, src % f), os.path.join(DATA, dst % f)
            if os.path.exists(s):
                os.makedirs(os.path.dirname(t), exist_ok=True)
                os.rename(s, t)
                if f == "README.md":
                    txt = open(t, encoding="utf-8").read()
                    open(t, "w", encoding="utf-8").write(NOTE + txt)
    # resultats des tests a l'aveugle : nouveaux noms
    r = os.path.join(DATA, "CLASSE_2026-12-07_S_milieu", "10_test_aveugle", "resultats.csv")
    if os.path.exists(r):
        corr = {os.path.basename(x["src"]): os.path.basename(x["dst"]) for x in P if "/10_test_aveugle/" in x["src"]}
        rows = list(csv.reader(open(r, encoding="utf-8")))
        for row in rows[1:]:
            row[0] = corr.get(row[0], row[0])
        with open(os.path.join(DATA, "2026-12-07", "S_milieu", "resultats_aveugle.csv"), "w", newline="",
                  encoding="utf-8") as fh:
            csv.writer(fh).writerows(rows)
        os.rename(r, os.path.join(sauve, "resultats_10_test_aveugle_ancien.csv"))
    # restes (anciens index, dossiers vides) -> sauvegarde
    for old in ["2026-10-14_1RX", "2026-10-14_2RX", "2026-10-21_soutenance_inter", "2026-11-04_3RX_UDP",
                "DATASET", "CLASSE_2026-12-01", "CLASSE_2026-12-07", "CLASSE_2026-12-07_S_milieu"]:
        s = os.path.join(DATA, old)
        if os.path.exists(s):
            restes = [f for f in glob.glob(os.path.join(s, "**", "*"), recursive=True) if os.path.isfile(f)]
            os.rename(s, os.path.join(sauve, old))
            if restes:
                print("  restes deplaces dans la sauvegarde : %s (%d fichiers : %s)"
                      % (old, len(restes), ", ".join(sorted({os.path.basename(f) for f in restes})[:6])))
    index_data.construire_index(DATA)


if __name__ == "__main__":
    main()
