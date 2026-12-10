# -*- coding: utf-8 -*-
"""
WISEE - seance de mesures en salle de classe (plan PLAN_SEANCE_CLASSE.pdf).

Remplace les commandes "skeleton.session / skeleton.direct" du plan, qui n'existent pas
dans notre depot : on s'appuie sur record_multi.py (UDP, 4 RX), deja valide.

Pour chaque prise, le script :
  1. annonce le bloc et fait un compte a rebours (bips) ;
  2. lance record_multi.py (RX1..RX4 en UDP) ;
  3. des la premiere trame recue, deroule le scenario du protocole : il ANNONCE chaque
     consigne (voix Windows + bip + texte a l'ecran) et note son heure ;
  4. a la fin, ecrit labels.csv et protocole.json dans le dossier de la prise,
     affiche trames/s et pertes par RX, puis met a jour index.csv de la campagne.
Entree = refaire le meme bloc, q = quitter.

Usage (depuis PFE\\code\\wisee) :
  venv\\Scripts\\python.exe enregistrer_classe.py test
  venv\\Scripts\\python.exe enregistrer_classe.py vide
  venv\\Scripts\\python.exe enregistrer_classe.py localisation --sujet P1               (A1<->D4, 4 allers 3 retours)
  venv\\Scripts\\python.exe enregistrer_classe.py localisation --sujet P1 --ordre 1     (ancien protocole des reperes)
  venv\\Scripts\\python.exe enregistrer_classe.py marche_libre --sujet P1
  venv\\Scripts\\python.exe enregistrer_classe.py chute --sujet P1 --sens avant      (avant|cote|arriere)
  venv\\Scripts\\python.exe enregistrer_classe.py faux_amis --sujet P1
  venv\\Scripts\\python.exe enregistrer_classe.py enchainement --sujet P1
  venv\\Scripts\\python.exe enregistrer_classe.py respiration --sujet P1
  venv\\Scripts\\python.exe enregistrer_classe.py aller_retour --sujet P1            (--de A1 --a D1 --n 4 par defaut)
  venv\\Scripts\\python.exe enregistrer_classe.py prises --montage S_milieu          (suit ORDRE_PRISES_<date>.md, Entree entre chaque prise)
  venv\\Scripts\\python.exe enregistrer_classe.py prises --montage S_milieu --plan ORDRE_PRISES_CHUTES.md   (seance chutes)
  venv\\Scripts\\python.exe enregistrer_classe.py aveugle --montage S_milieu         (tests 20 s sans consigne, le modele devine)
  venv\\Scripts\\python.exe enregistrer_classe.py position --montage S_milieu        (16 cases inconnues, 10 s + 5 s, 1 enregistrement)
  venv\\Scripts\\python.exe enregistrer_classe.py index                              (refait index.csv)
  venv\\Scripts\\python.exe enregistrer_classe.py localisation --sujet P1 --essai     (affiche le scenario, n'enregistre rien)
Options : --date AAAA-MM-JJ (defaut : aujourd'hui), --rx RX1 RX2 RX3 (sans RX4), --sans-voix,
          --udp 5005, --map IP=NOM ... (remplace --rx), --racine data.

Rangement : data\\CLASSE_<date>[_<montage>]\\<NN_bloc>\\<sujet>\\<nom>_<NNN>\\
            RXn.txt, RXn.csv, summary.json (record_multi), labels.csv, protocole.json

labels.csv : une ligne par consigne : debut_ms, fin_ms (heure Unix en ms, comme timestamp_ms
des CSV), debut_s, fin_s (depuis la 1re trame), etiquette, detail (repere, sens, geste...).
Les heures sont celles de l'ANNONCE : la personne reagit environ 1 s apres.
"""

import argparse
import csv
import datetime as dt
import glob
import json
import os
import subprocess
import sys
import threading
import time

ICI = os.path.dirname(os.path.abspath(__file__))
RX_TOUS = ["RX1", "RX2", "RX3", "RX4"]
# Le NOM d'un RX dans les fichiers = son COIN (RX1 = A1, RX2 = A4, RX3 = D4, RX4 = D1, comme les zones).
# Adresse IP de la carte posee dans chaque coin (IP = 192.168.4.200 + RX_ID flashe dans la carte).
# 09/12/2026 apres-midi : les cartes RX1 et RX3 ont echange de coin SANS reflash
#   -> le coin RX1 (A1) contient la carte .203 et le coin RX3 (D4) la carte .201.
IP_PAR_COIN = {"RX1": 203, "RX2": 202, "RX3": 201, "RX4": 204}
SEUIL_FPS = 80        # plan 5.1 : >= 80 trames/s par recepteur
SEUIL_PERTES = 5      # % : au-dessus, la prise est "degradee"
MARGE_S = 10          # duree d'enregistrement en plus du scenario (demarrage de record_multi)

# Plan 6 : ordres des 16 reperes
ORDRES = {
    1: "C2 D2 B1 B2 C4 B3 B4 D1 D4 A1 C3 A4 A2 D3 A3 C1",
    2: "D2 D3 C1 B4 D4 A4 D1 A2 A3 C2 B3 B2 C4 B1 C3 A1",
    3: "D4 B2 A1 D1 B4 D3 A2 C2 B3 D2 A3 B1 C3 C4 A4 C1",
    4: "D3 A2 B2 A3 C2 B1 D1 D4 C1 C3 B3 A4 D2 B4 C4 A1",
    5: "B2 B4 A1 C4 A3 B3 C3 C1 D3 D2 A2 D4 B1 D1 A4 C2",
    6: "A1 C2 D1 D3 A4 C1 B4 D4 B1 B2 D2 A3 C3 B3 C4 A2",
}
SENS = {"avant": "vers l'avant", "cote": "sur le côté", "arriere": "vers l'arrière",
        "gauche": "sur le côté gauche", "droit": "sur le côté droit"}
# Plan 5.4 : faux amis, chaque geste 2 fois, 10 s d'attente entre deux gestes
GESTES = [  # (etiquette, duree du geste en s, consigne)
    ("assis_brusque", 8, "Asseyez-vous brusquement sur la chaise"),
    ("ramasser", 8, "Baissez-vous pour ramasser l'objet"),
    ("allonger", 15, "Allongez-vous lentement sur le matelas"),
    ("accroupir", 8, "Accroupissez-vous, puis relevez-vous"),
    ("saut", 6, "Sautez sur place"),
    ("sac", 6, "Laissez tomber le sac sur le matelas"),
]
# Blocs : dossier de rangement, sujet obligatoire, annonce avant le depart
BLOCS = {
    "test": ("00_test", False),
    "vide": ("01_vide", False),
    "localisation": ("02_localisation", True),
    "marche_libre": ("03_marche_libre", True),
    "chute": ("04_chutes", True),
    "faux_amis": ("05_faux_amis", True),
    "enchainement": ("06_enchainements", True),
    "respiration": ("07_respiration", True),
    "aller_retour": ("08_aller_retour", True),
    "position": ("11_positions_aveugle", False),   # 16 cases INCONNUES dans un seul enregistrement
}


def epeler(rep):
    """'C2' -> 'C 2' pour que la voix lise bien le repere."""
    return "%s %s" % (rep[0], rep[1:])


def scenario(bloc, args):
    """Renvoie (nom de base de la prise, annonce de depart, liste d'etapes).
    Etape = (etiquette, duree_s, detail, consigne a annoncer)."""
    if bloc == "test":
        return "test", "Test de réception, 20 secondes.", [("test", 20, "", "")]
    if bloc == "vide":
        return "vide", "Pièce vide : tout le monde sort de la zone.", [("vide", 60, "", "")]
    if bloc == "localisation" and not args.ordre:
        # Protocole du 07/12 : 30 s piece vide, 10 s pour se placer sur --de (A1),
        # --pause-de s immobile sur A1, --trajet s de marche jusqu'a --a (D4), --pause-a s immobile
        # sur D4, retour... --allers allers et --allers-1 retours : on finit sur D4.
        de, a = args.de.upper(), (args.a.upper() if args.a else "D4")
        et = [("vide", 30, "", ""),
              ("placement", 10, de, "Placez-vous sur %s" % epeler(de)),
              ("debout", args.pause_de, de, "Immobile sur %s" % epeler(de))]
        for k in range(args.allers):
            et.append(("marche", args.trajet, "%s>%s" % (de, a), "Allez en %s" % epeler(a)))
            et.append(("debout", args.pause_a, a, "Stop, immobile"))
            if k < args.allers - 1:
                et.append(("marche", args.trajet, "%s>%s" % (a, de), "Retour en %s" % epeler(de)))
                et.append(("debout", args.pause_de, de, "Stop, immobile"))
        return ("%s-%s_%da%dr" % (de, a, args.allers, args.allers - 1),
                "Localisation %s %s : d'abord 30 secondes de pièce vide, tout le monde hors de la zone."
                % (epeler(de), epeler(a)), et)
    if bloc == "localisation":
        if args.ordre not in ORDRES:
            raise SystemExit("--ordre 1 a 6 pour l'ancien protocole des reperes")
        # On part DEBOUT sur le 1er repere : 15 s immobile, 5 s pour aller au suivant, 15 s immobile...
        reps = ORDRES[args.ordre].split()
        et = [("debout", 15, reps[0], "Immobile sur %s" % epeler(reps[0]))]
        for prec, rep in zip(reps, reps[1:]):
            et.append(("marche", 5, "%s>%s" % (prec, rep), "Allez en %s" % epeler(rep)))
            et.append(("debout", 15, rep, "Stop, immobile"))
        return ("ordre%d" % args.ordre,
                "Localisation, ordre %d. Placez-vous debout sur la croix %s." % (args.ordre, epeler(reps[0])),
                et)
    if bloc == "marche_libre":
        return "marche_libre", "Marche libre pendant 3 minutes.", [
            ("marche_libre", 180, "", "Marchez librement dans toute la zone")]
    if bloc == "chute":
        if args.sens not in SENS:
            raise SystemExit("--sens avant, cote ou arriere obligatoire pour les chutes")
        s = SENS[args.sens]
        return args.sens, "Chute %s. Placez-vous debout près du matelas." % s, [
            ("debout", 10, "", "Debout, immobile"),
            ("marche", 10, "", "Marchez, puis allez au matelas"),
            ("chute", 15, args.sens, "Chutez %s maintenant, puis restez au sol" % s)]
    if bloc == "faux_amis":
        et = []
        for lab, d, txt in GESTES:
            for _ in range(2):
                et.append(("attente", 10, "", "Debout, immobile"))
                et.append((lab, d, lab, txt))
        et.append(("attente", 10, "", "Debout, immobile"))
        return "faux_amis", "Faux amis : six gestes, deux fois chacun.", et
    if bloc == "enchainement":   # ~4 min 30, se termine par une chute sur le matelas
        et = [("debout", 30, "", "Debout, immobile"),
              ("marche", 30, "", "Marchez"),
              ("assis", 40, "", "Asseyez-vous sur la chaise"),
              ("debout", 20, "", "Levez-vous, restez debout"),
              ("marche", 30, "", "Marchez"),
              ("debout", 20, "", "Stop, debout immobile"),
              ("marche", 20, "", "Marchez"),
              ("assis", 30, "", "Asseyez-vous sur la chaise"),
              ("debout", 20, "", "Levez-vous, restez debout"),
              ("marche", 15, "", "Marchez jusqu'au matelas"),
              ("chute", 15, "", "Chutez sur le matelas, puis restez au sol")]
        return "standard", "Enchaînement d'activités, environ 4 minutes 30.", et
    if bloc == "respiration":
        et = [("sync", 10, "", "Trois tapes sur le téléphone, puis clap devant la caméra")]
        for r in (6, 10, 15, 20):
            et.append(("transition", 10, str(r), "Réglez le métronome à %d par minute" % r))
            et.append(("respiration", 90, str(r), "Respirez à %d par minute" % r))
        et += [("transition", 10, "", "Respiration normale"),
               ("respiration_libre", 22.5, "", "Respirez normalement"),
               ("apnee", 15, "", "Apnée, retenez votre respiration"),
               ("respiration_libre", 22.5, "", "Respirez")]
        return "respiration", "Respiration : sujet assis, très immobile, téléphone sur le thorax.", et
    if bloc == "aller_retour":
        # 30 s piece vide, 10 s pour se placer sur --de, puis n allers-retours --de <-> --a :
        # 15 s immobile sur chaque repere, 5 s de marche entre deux
        de, a = args.de.upper(), (args.a.upper() if args.a else "D1")
        et = [("vide", 30, "", ""),
              ("placement", 10, de, "Placez-vous sur %s" % epeler(de)),
              ("debout", 15, de, "Immobile sur %s" % epeler(de))]
        pos = de
        for _ in range(2 * args.n):
            dest = a if pos == de else de
            et.append(("marche", 5, "%s>%s" % (pos, dest), "Allez en %s" % epeler(dest)))
            et.append(("debout", 15, dest, "Stop, immobile"))
            pos = dest
        return ("%s-%s_x%d" % (de, a, args.n),
                "Allers-retours %s %s : d'abord 30 secondes de pièce vide, tout le monde hors de la zone."
                % (epeler(de), epeler(a)), et)
    if bloc == "position":
        # cases inconnues : --duree-pos s immobile, --duree-depl s pour changer de case, rien n'est nomme
        n = args.positions
        et = [("position", args.duree_pos, "01", "Immobile")]
        for k in range(2, n + 1):
            et.append(("deplacement", args.duree_depl, "%02d>%02d" % (k - 1, k), "Changez de case"))
            et.append(("position", args.duree_pos, "%02d" % k, "Stop, immobile"))
        return ("positions%d" % n,
                "%d positions inconnues. Placez-vous sur la première case de votre choix." % n, et)
    raise SystemExit("bloc inconnu : %s" % bloc)


# ----------------------------------------------------------------------------- sons et voix
class Annonceur:
    """Voix Windows (System.Speech, via un PowerShell resident) + bips. Sans effet ailleurs."""

    def __init__(self, voix=True):
        self.ps = None
        self.win = sys.platform.startswith("win")
        if voix and self.win:
            boucle = (
                "[Console]::InputEncoding=[Text.Encoding]::UTF8;"
                "Add-Type -AssemblyName System.Speech;"
                "$s=New-Object System.Speech.Synthesis.SpeechSynthesizer;"
                "$v=$s.GetInstalledVoices()|Where-Object{$_.VoiceInfo.Culture.Name -like 'fr*'}|Select-Object -First 1;"
                "if($v){$s.SelectVoice($v.VoiceInfo.Name)};$s.Rate=1;"
                "while(($l=[Console]::In.ReadLine()) -ne $null){$s.SpeakAsyncCancelAll();[void]$s.SpeakAsync($l)}")
            try:
                import base64
                enc = base64.b64encode(boucle.encode("utf-16-le")).decode()
                self.ps = subprocess.Popen(["powershell", "-NoProfile", "-EncodedCommand", enc],
                                           stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                                           stderr=subprocess.DEVNULL)
            except OSError:
                self.ps = None
                print("(voix indisponible : bips et texte seulement)")

    def bip(self, freq=1000, ms=200):
        if self.win:
            import winsound
            threading.Thread(target=winsound.Beep, args=(freq, ms), daemon=True).start()
        else:
            sys.stdout.write("\a")

    def dire(self, texte):
        if texte and self.ps and self.ps.poll() is None:
            try:
                self.ps.stdin.write((texte + "\n").encode("utf-8"))
                self.ps.stdin.flush()
            except OSError:
                pass

    def fermer(self):
        if self.ps:
            try:
                self.ps.stdin.close()
                self.ps.wait(timeout=5)
            except Exception:
                self.ps.kill()


# ----------------------------------------------------------------------------- outils
def dossier_campagne(args):
    nom = "CLASSE_%s" % args.date
    if args.montage:
        nom += "_" + args.montage
    return os.path.join(args.racine, nom)


def prochain_nom(dossier, base):
    n = 1
    while os.path.exists(os.path.join(dossier, "%s_%03d" % (base, n))):
        n += 1
    return "%s_%03d" % (base, n)


def attendre_jusqua(t):
    while True:
        r = t - time.time()
        if r <= 0:
            return
        time.sleep(min(r, 0.05))


def premiere_trame(sess_dir, rx, proc, timeout=20):
    """Attend qu'un RXn.txt grossisse (record_multi a recu des trames)."""
    t_lim = time.time() + timeout
    while time.time() < t_lim:
        if proc.poll() is not None:
            return None
        for n in rx:
            f = os.path.join(sess_dir, n + ".txt")
            if os.path.exists(f) and os.path.getsize(f) > 0:
                return time.time()
        time.sleep(0.05)
    return None


def bilan(sess_dir):
    f = os.path.join(sess_dir, "summary.json")
    if not os.path.exists(f):
        print("!! pas de summary.json : enregistrement interrompu ?")
        return
    r = json.load(open(f, encoding="utf-8")).get("receivers", {})
    alerte = False
    print("\n  RX      trames/s   pertes")
    for n in sorted(r):
        fps, perte = r[n].get("mean_fps", 0), r[n].get("loss_pct", 100)
        ko = fps < SEUIL_FPS or perte > SEUIL_PERTES
        alerte |= ko
        print("  %-6s  %7.1f   %6.1f %%   %s" % (n, fps, perte, "<-- A SURVEILLER" if ko else "ok"))
    if alerte:
        print("  !! trames/s < %d ou pertes > %d %% : verifier le point d'acces / refaire la prise"
              % (SEUIL_FPS, SEUIL_PERTES))
    else:
        print("  OK")


# ----------------------------------------------------------------------------- une prise
def une_prise(bloc, args, voix):
    base, annonce, etapes = scenario(bloc, args)
    sous, avec_sujet = BLOCS[bloc]
    camp = dossier_campagne(args)
    dossier = os.path.join(camp, sous, args.sujet) if avec_sujet else os.path.join(camp, sous)
    os.makedirs(dossier, exist_ok=True)
    nom = prochain_nom(dossier, base)
    total = sum(e[1] for e in etapes)
    rx = [m.split("=", 1)[1] for m in args.map] if args.map else args.rx
    carte = args.map or ["192.168.4.%d=%s" % (IP_PAR_COIN[n], n) for n in args.rx]

    print("\n" + "=" * 70)
    print(" %s / %s / %s   (%d etapes, %.0f s ~ %.1f min)   RX : %s"
          % (bloc.upper(), args.sujet if avec_sujet else "-", nom, len(etapes), total, total / 60, " ".join(rx)))
    print("=" * 70)
    if args.essai:
        t = 0
        for lab, d, det, txt in etapes:
            print("  %6.1f s  %-18s %-8s %s" % (t, lab, det, txt))
            t += d
        return

    voix.dire(annonce + " Départ dans %d secondes." % args.compte)
    print(">> " + annonce)
    for k in range(args.compte, 0, -1):
        sys.stdout.write("\r   depart dans %2d s " % k)
        sys.stdout.flush()
        if k <= 3:
            voix.bip(800, 120)
        time.sleep(1)
    print()

    note = "%s %s %s %s" % (bloc, args.sujet if avec_sujet else "", nom, args.note)
    cmd = [sys.executable, os.path.join(ICI, "record_multi.py"), "--udp", str(args.udp),
           "--map", *carte, "--duration", str(total + MARGE_S),
           "--outdir", dossier, "--name", nom, "--note", " ".join(note.split())]
    proc = subprocess.Popen(cmd, cwd=ICI)
    sess_dir = os.path.join(dossier, nom)

    t0 = premiere_trame(sess_dir, rx, proc)
    if t0 is None:
        voix.dire("Aucune trame reçue")
        print("\n!! aucune trame recue en 20 s : on arrete cette prise (verifier RX / point d'acces)")
        proc.terminate()
        proc.wait()
        return
    labels, t = [], t0
    try:
        for i, (lab, d, det, txt) in enumerate(etapes):
            attendre_jusqua(t)
            voix.bip(1200 if i == 0 else 1000, 180)
            voix.dire(txt)
            if txt:
                print("\n>>> [%6.1f s] %s   (%s %s)" % (t - t0, txt.upper(), lab, det))
            labels.append([int(round(t * 1000)), int(round((t + d) * 1000)),
                           round(t - t0, 2), round(t + d - t0, 2), lab, det])
            t += d
        attendre_jusqua(t)
        voix.bip(600, 600)
        voix.dire("Terminé")
        print("\n>>> FIN DU SCENARIO, fin de l'enregistrement dans quelques secondes")
    except KeyboardInterrupt:
        print("\n!! interrompu : les etiquettes deja annoncees sont gardees")
        if labels:
            labels[-1][1] = int(time.time() * 1000)
            labels[-1][3] = round(time.time() - t0, 2)
    proc.wait()

    os.makedirs(sess_dir, exist_ok=True)
    with open(os.path.join(sess_dir, "labels.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["debut_ms", "fin_ms", "debut_s", "fin_s", "etiquette", "detail"])
        w.writerows(labels)
    proto = {"bloc": bloc, "sujet": args.sujet if avec_sujet else "", "prise": nom, "date": args.date, "montage": args.montage,
             "ordre": args.ordre if bloc == "localisation" else None,
             "trajet": ({"de": args.de.upper(), "a": (args.a or "D4").upper(), "allers": args.allers,
                         "pause_de_s": args.pause_de, "pause_a_s": args.pause_a, "trajet_s": args.trajet}
                        if bloc == "localisation" and not args.ordre else None),
             "sens": args.sens if bloc == "chute" else None,
             "debut_scenario_ms": int(round(t0 * 1000)), "duree_scenario_s": total,
             "etapes": [{"etiquette": e[0], "duree_s": e[1], "detail": e[2], "consigne": e[3]} for e in etapes],
             "rx": rx, "cartes": carte, "note": args.note}
    with open(os.path.join(sess_dir, "protocole.json"), "w", encoding="utf-8") as fh:
        json.dump(proto, fh, indent=2, ensure_ascii=False)
    bilan(sess_dir)
    indexer(camp, quiet=True)


# ----------------------------------------------------------------------------- serie de prises (ORDRE_PRISES_*.md)
# Une prise = un dossier 09_prises/<P1|P2|P3|vide>/<PRISE>/ (ex. SD_P1_01) avec RX1..RX4.csv
# DECOUPES exactement sur la duree de la prise (20 s ou 60 s), labels.csv, protocole.json.
DOSSIER_PRISES = "09_prises"
MARGE_PRISE_S = 5      # record_multi tourne duree + 5 s ; les CSV sont ensuite recoupes
T_ACTION = 8           # top vocal de l'action (le plan dit "vers 8-10 s")
ACTIONS = {            # code : (etat avant, action, etat apres, consigne au top, duree action s)
    "SD": ("debout", "s_asseoir", "assis", "Asseyez-vous", 4),
    "GU": ("assis", "se_lever", "debout", "Levez-vous", 4),
    "LD": ("debout_ou_assis", "s_allonger", "allonge", "Allongez-vous", 5),
    "FA": ("debout", "chute", "au_sol", "Chutez %s", 3),
    # seance chutes (ORDRE_PRISES_CHUTES) : "presque chutes"
    "BS": ("debout", "s_asseoir", "assis", "Asseyez-vous brusquement", 3),
    "PU": ("debout", "ramasser", "debout", "Ramassez l'objet, puis relevez-vous", 4),
    "LR": ("debout", "s_allonger", "allonge", "Allongez-vous rapidement", 3),
    "CR": ("debout", "s_accroupir", "accroupi", "Accroupissez-vous", 3),
    "SF": ("debout", "s_asseoir_sol", "assis_sol", "Asseyez-vous par terre", 3),
}
SENS_CHAISE = "chaise"   # FA depuis la chaise : assis 0-8 s, glisse et tombe au top
# Zones du plan (definies le 07/12) : un quart du carre chacun, cote du RX du meme numero
ZONES = {"Z1": "A1 B1 A2 B2", "Z2": "A3 A4 B3 B4", "Z3": "C3 C4 D3 D4", "Z4": "C1 C2 D1 D2"}
CONTINUS = {           # code : (etiquette, consigne au depart)
    "EMPTY": ("vide", ""),
    "ST": ("debout", "Restez debout, immobile"),
    "SI": ("assis", "Restez assis, immobile"),
    "WA": ("marche", "Marchez"),
    "POS": ("inconnu", ""),        # positions a l'aveugle : rien n'est annonce ni note
}


def lire_plan(chemin):
    """Lit les tableaux markdown du plan. Colonnes reperees par leur titre (#, Prise, Posture/Type,
    Ce qu'il faut faire, Duree, Zone) : la colonne Posture est facultative."""
    import re
    if not os.path.exists(chemin):
        raise SystemExit("plan introuvable : %s (option --plan)" % chemin)
    prises, section, col = [], "", None
    for l in open(chemin, encoding="utf-8"):
        if l.startswith("## "):
            section = l[3:].strip()
            continue
        if not l.startswith("|"):
            continue
        cel = [c.strip() for c in l.strip().strip("|").split("|")]
        if cel and cel[0] == "#":
            low = [c.lower() for c in cel]
            trouve = lambda *mots: next((i for i, c in enumerate(low) if any(m in c for m in mots)), None)
            col = {"prise": trouve("prise"), "posture": trouve("posture", "type"),
                   "consigne": trouve("faire", "consigne"), "duree": trouve("durée", "duree"),
                   "zone": trouve("zone")}
            continue
        if col is None or not re.match(r"^\d+$", cel[0]) or col["prise"] is None or col["duree"] is None:
            continue
        nom = cel[col["prise"]].replace("*", "").strip()
        if not re.match(r"^[A-Z]+_(?:P\d+_)?\d+$", nom):
            continue
        md = re.match(r"([\d.,]+)", cel[col["duree"]])
        if not md:
            continue
        parts = nom.split("_")
        cons = cel[col["consigne"]].replace("**", "") if col["consigne"] is not None else ""
        sens = ""
        if parts[0] == "FA":
            c = cons.lower()
            sens = (SENS_CHAISE if "chaise" in c else "gauche" if "gauche" in c else "droit" if "droit" in c
                    else "avant" if "avant" in c else "arriere" if "arri" in c
                    else "cote" if ("côté" in c or "cote" in c) else "")
        posture = cel[col["posture"]] if col["posture"] is not None else ""
        if not posture:
            posture = ("Chute " + SENS.get(sens, "")).strip() if parts[0] == "FA" else (
                "Pièce vide" if parts[0] == "EMPTY" else cons)
        zone = cel[col["zone"]] if col["zone"] is not None else ""
        prises.append({"num": int(cel[0]), "prise": nom, "code": parts[0],
                       "sujet": parts[1] if len(parts) == 3 else "", "posture": posture,
                       "consigne": cons, "duree": float(md.group(1).replace(",", ".")),
                       "zone": zone.replace("—", "").replace("-", "").strip(), "sens": sens,
                       "section": section})
    return prises


def dire_zone(z):
    return "zone %s" % z[1:] if z.startswith("Z") else (z or "")


def etapes_prise(p):
    d, code, det = p["duree"], p["code"], p["zone"] + ("/" + p["sens"] if p["sens"] else "")
    if code in ACTIONS:
        avant, act, apres, top, da = ACTIONS[code]
        if code == "FA" and p["sens"] == SENS_CHAISE:
            avant, top = "assis", "Glissez de la chaise et tombez"
        txt = top % SENS.get(p["sens"], "") if "%s" in top else top
        return [(avant, T_ACTION, det, ""), (act, da, det, txt.strip()),
                (apres, d - T_ACTION - da, det, "")]
    lab, txt = CONTINUS.get(code, (code.lower(), ""))
    return [(lab, d, det, txt)]


def dossier_prise(camp, p):
    return os.path.join(camp, DOSSIER_PRISES, p["sujet"] or "vide", p["prise"])


def prise_faite(d):
    p, lab = os.path.join(d, "protocole.json"), os.path.join(d, "labels.csv")
    if not (os.path.exists(p) and os.path.exists(lab) and os.path.exists(os.path.join(d, "summary.json"))):
        return False
    duree = json.load(open(p, encoding="utf-8")).get("duree_scenario_s", 0)
    lignes = open(lab, encoding="utf-8").read().strip().splitlines()[1:]
    return bool(lignes) and float(lignes[-1].split(",")[3]) >= duree - 0.5


def rejeter(camp, d):
    """Deplace une prise ratee dans 09_prises/_rejets/ (rien n'est efface)."""
    if not os.path.exists(d):
        return
    rej = os.path.join(camp, DOSSIER_PRISES, "_rejets")
    os.makedirs(rej, exist_ok=True)
    base = os.path.basename(d)
    n = 1
    while os.path.exists(os.path.join(rej, "%s_rejet%d" % (base, n))):
        n += 1
    os.rename(d, os.path.join(rej, "%s_rejet%d" % (base, n)))
    print("  (ancienne version deplacee dans _rejets/%s_rejet%d)" % (base, n))


def decouper_csv(sess_dir, rx, t0_ms, t1_ms):
    res = {}
    for n in rx:
        f = os.path.join(sess_dir, n + ".csv")
        if not os.path.exists(f):
            continue
        lignes = open(f, encoding="utf-8").read().splitlines()
        garde = []
        for l in lignes:
            try:
                ts = int(float(l.split(",", 1)[0]))
            except ValueError:
                garde.append(l)          # en-tete eventuel
                continue
            if t0_ms <= ts < t1_ms:
                garde.append(l)
        with open(f, "w", encoding="utf-8", newline="") as fh:
            fh.write("\n".join(garde) + "\n")
        res[n] = {"lignes_brutes": len(lignes), "lignes_gardees": len(garde)}
    return res


def une_prise_plan(p, args, voix, camp, sess_dir=None, bloc="prises"):
    etapes = etapes_prise(p)
    total = sum(e[1] for e in etapes)
    sess_dir = sess_dir or dossier_prise(camp, p)
    dossier, nom = os.path.dirname(sess_dir), p["prise"]
    os.makedirs(dossier, exist_ok=True)
    rx = [m.split("=", 1)[1] for m in args.map] if args.map else args.rx
    carte = args.map or ["192.168.4.%d=%s" % (IP_PAR_COIN[n], n) for n in args.rx]

    for k in range(args.compte, 0, -1):
        sys.stdout.write("\r   depart dans %d s " % k)
        sys.stdout.flush()
        voix.bip(800, 120)
        time.sleep(1)
    print()
    note = "%s zone=%s %s %s" % (nom, p["zone"] or "-", p["sens"], args.note)
    cmd = [sys.executable, os.path.join(ICI, "record_multi.py"), "--udp", str(args.udp),
           "--map", *carte, "--duration", str(total + MARGE_PRISE_S),
           "--outdir", dossier, "--name", nom, "--note", " ".join(note.split())]
    proc = subprocess.Popen(cmd, cwd=ICI)
    t0 = premiere_trame(sess_dir, rx, proc)
    if t0 is None:
        voix.dire("Aucune trame reçue")
        print("\n!! aucune trame recue en 20 s : prise annulee (verifier RX / point d'acces)")
        proc.terminate()
        proc.wait()
        return False
    labels, t = [], t0
    try:
        for i, (lab, d, det, txt) in enumerate(etapes):
            attendre_jusqua(t)
            voix.bip(1200 if i == 0 else 1000, 180)
            voix.dire(txt)
            print(">>> [%5.1f s] %-16s %s" % (t - t0, lab, txt.upper()))
            labels.append([int(round(t * 1000)), int(round((t + d) * 1000)),
                           round(t - t0, 2), round(t + d - t0, 2), lab, det])
            t += d
        attendre_jusqua(t)
        voix.bip(600, 500)
        voix.dire("Fin")
        print(">>> FIN (%.0f s)" % total)
    except KeyboardInterrupt:
        print("\n!! prise interrompue")
        proc.terminate()
        proc.wait()
        return False
    proc.wait()

    t0_ms = int(round(t0 * 1000))
    dec = decouper_csv(sess_dir, rx, t0_ms, t0_ms + int(total * 1000))
    with open(os.path.join(sess_dir, "labels.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["debut_ms", "fin_ms", "debut_s", "fin_s", "etiquette", "detail"])
        w.writerows(labels)
    proto = {"bloc": bloc, "sujet": p["sujet"], "prise": nom, "classe": p["code"],
             "posture": p["posture"], "zone": p["zone"], "sens": p["sens"] or None,
             "zone_cases": ZONES.get(p["zone"], "").split(),
             "zone_def": ("cote RX%s : %s" % (p["zone"][1:], ZONES[p["zone"]])) if p["zone"] in ZONES
             else ("a cote de l'emetteur S (>= 50 cm)" if p["zone"] == "centre" else "hors du carre"),
             "consigne_plan": p["consigne"], "date": args.date, "montage": args.montage,
             "debut_scenario_ms": t0_ms, "duree_scenario_s": total,
             "top_action_s": T_ACTION if p["code"] in ACTIONS else None,
             "csv_decoupe": {"debut_ms": t0_ms, "fin_ms": t0_ms + int(total * 1000), "par_rx": dec,
                             "remarque": "RXn.csv recoupes sur la duree de la prise ; RXn.txt et summary.json = enregistrement brut complet"},
             "etapes": [{"etiquette": e[0], "duree_s": e[1], "detail": e[2], "consigne": e[3]} for e in etapes],
             "rx": rx, "cartes": carte, "note": args.note}
    with open(os.path.join(sess_dir, "protocole.json"), "w", encoding="utf-8") as fh:
        json.dump(proto, fh, indent=2, ensure_ascii=False)
    print("\n  RX      trames gardees   trames/s")
    alerte = False
    for n in rx:
        g = dec.get(n, {}).get("lignes_gardees", 0)
        fps = g / total
        ko = fps < SEUIL_FPS
        alerte |= ko
        print("  %-6s  %8d        %6.1f   %s" % (n, g, fps, "<-- A SURVEILLER" if ko else "ok"))
    if alerte:
        voix.dire("Attention, prise dégradée")
        print("  !! moins de %d trames/s sur un RX : tapez r pour refaire cette prise" % SEUIL_FPS)
    return True


def serie_prises(args, voix):
    camp = dossier_campagne(args)
    plan = args.plan or os.path.join(camp, "ORDRE_PRISES_%s.md" % args.date)
    if args.plan and not os.path.exists(plan) and os.path.exists(os.path.join(camp, args.plan)):
        plan = os.path.join(camp, args.plan)          # --plan ORDRE_PRISES_CHUTES.md (nom seul)
    prises = lire_plan(plan)
    if args.sujet:
        prises = [p for p in prises if p["sujet"] == args.sujet or (args.sujet == "VIDE" and p["code"] == "EMPTY")]
    if not prises:
        raise SystemExit("aucune prise dans le plan %s" % plan)
    noms = [p["prise"] for p in prises]
    i = 0
    if args.depuis:
        if args.depuis.upper() not in noms:
            raise SystemExit("--depuis %s : prise absente du plan" % args.depuis)
        i = noms.index(args.depuis.upper())
    if args.essai:
        for p in prises[i:]:
            print("%-10s %-16s %-7s %4.0f s  " % (p["prise"], p["posture"], p["zone"] or "-", p["duree"])
                  + " | ".join("%s %g s%s" % (e[0], e[1], (" [\"%s\"]" % e[3]) if e[3] else "") for e in etapes_prise(p)))
        print("%d prises, plan : %s -> %s" % (len(prises), plan, os.path.join(camp, DOSSIER_PRISES)))
        return
    # reprise : "r" peut refaire la derniere prise deja faite avant le point de depart
    precedente = next((q for q in reversed(prises[:i] if args.depuis else prises)
                       if prise_faite(dossier_prise(camp, q))), None)
    while i < len(prises):
        p = prises[i]
        d = dossier_prise(camp, p)
        if prise_faite(d):
            i += 1
            continue
        if os.path.exists(d):
            rejeter(camp, d)               # reste d'une prise interrompue
        faites = sum(prise_faite(dossier_prise(camp, q)) for q in prises)
        suiv = next((q for q in prises[i + 1:] if not prise_faite(dossier_prise(camp, q))), None)
        print("\n" + "=" * 74)
        print(" [%d/%d faites]  %s  -  %s  -  %s  -  %.0f s   (%s, n°%d)"
              % (faites, len(prises), p["prise"], p["posture"].upper(), p["zone"] or "hors du carré",
                 p["duree"], p["section"].split("(")[0].strip(), p["num"]))
        print("  " + p["consigne"])
        if p["zone"] in ZONES:
            print("  Zone %s = cases %s (cote RX%s)" % (p["zone"], ZONES[p["zone"]], p["zone"][1:]))
        if suiv:
            print("  (ensuite : %s, %s, %s)" % (suiv["prise"], suiv["posture"], suiv["zone"] or "-"))
        print("=" * 74)
        voix.dire("%s, %s." % (p["posture"], dire_zone(p["zone"]) or "pièce vide"))
        aide = "Entree = LANCER   p = passer   " + ("r = refaire %s   " % precedente["prise"] if precedente else "") + "q = quitter : "
        r = input(aide).strip().lower()
        if r == "q":
            break
        if r == "p":
            i += 1
            continue
        if r == "r" and precedente:
            rejeter(camp, dossier_prise(camp, precedente))
            i = noms.index(precedente["prise"])
            precedente = None
            continue
        if r != "":
            print("  ? touche non reconnue (Entree, p, r ou q)")
            continue
        if une_prise_plan(p, args, voix, camp):
            precedente = p
            i += 1
        else:
            rejeter(camp, d)
    indexer(camp, quiet=True)
    reste = [q["prise"] for q in prises if not prise_faite(dossier_prise(camp, q))]
    print("\nPrises restantes (%d) : %s" % (len(reste), " ".join(reste) if reste else "aucune, bravo !"))


# ----------------------------------------------------------------------------- test a l'aveugle
DOSSIER_AVEUGLE = "10_test_aveugle"


def serie_aveugle(args, voix):
    """Prises de 20 s SANS consigne : le modele (appris sur 09_prises) devine ce qui a ete fait."""
    import modele_prises
    camp = dossier_campagne(args)
    dossier = os.path.join(camp, DOSSIER_AVEUGLE)
    os.makedirs(dossier, exist_ok=True)
    print("Apprentissage du modele sur %s ..." % os.path.join(camp, DOSSIER_PRISES))
    mod = modele_prises.Modele(camp, k=3)
    mod.validation()
    res_f = os.path.join(dossier, "resultats.csv")
    if not os.path.exists(res_f):
        with open(res_f, "w", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerow(["test", "heure", "pred_classe", "pred_nom", "conf_classe", "pred_groupe",
                                     "pred_zone", "conf_zone", "voisins", "vrai_classe", "vrai_zone",
                                     "classe_ok", "groupe_ok", "zone_ok"])
    score = [0, 0, 0, 0]          # classe ok, groupe ok, zone ok, nb tests avec verite
    while True:
        nom = prochain_nom(dossier, "TEST")
        print("\n" + "=" * 74)
        print(" %s  -  20 s, AUCUNE consigne : faites ce que vous voulez (une seule action), sans le dire"
              % nom)
        print("=" * 74)
        r = input("Entree = LANCER   q = quitter : ").strip().lower()
        if r == "q":
            break
        if r:
            continue
        p = {"prise": nom, "code": "TEST", "sujet": "", "posture": "inconnue", "consigne": "test a l'aveugle",
             "duree": float(args.duree_test), "zone": "", "sens": "", "section": "test", "num": 0}
        if not une_prise_plan(p, args, voix, camp, sess_dir=os.path.join(dossier, nom), bloc="test_aveugle"):
            rejeter(camp, os.path.join(dossier, nom))
            continue
        pr = mod.predire(os.path.join(dossier, nom))
        if pr is None:
            print("!! CSV illisibles, pas de prediction")
            continue
        c, pc, zo, pz, vois, g, pg = pr
        print("\n  >>> LE MODELE DIT : %s (%s)  %.0f %%   |  groupe : %s  |  zone : %s  %.0f %%"
              % (c, modele_prises.NOMS.get(c, c), 100 * pc, g, zo, 100 * pz))
        print("      (prises les plus proches : %s)" % " ".join(vois))
        voix.dire("Le modèle dit : %s%s" % (modele_prises.NOMS.get(c, c),
                                            (", " + dire_zone(zo)) if zo not in ("-", "") else ""))
        v = input("  Verite ? (ex. SD Z2, ST centre, EMPTY ; Entree = ne pas noter) : ").strip().upper().split()
        vc = v[0] if v else ""
        vz = (v[1] if len(v) > 1 else "").replace("CENTRE", "centre")
        oks = ["", "", ""]
        if vc:
            oks = [int(vc == c), int(modele_prises.GROUPES.get(vc, vc) == g),
                   int(vz == zo) if vz else ""]
            score[0] += oks[0]
            score[1] += oks[1]
            score[2] += oks[2] or 0
            score[3] += 1
            print("  -> classe %s, groupe %s%s   | total : classe %d/%d, groupe %d/%d, zone %d"
                  % ("OK" if oks[0] else "faux", "OK" if oks[1] else "faux",
                     (", zone " + ("OK" if oks[2] else "fausse")) if vz else "",
                     score[0], score[3], score[1], score[3], score[2]))
        with open(res_f, "a", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerow([nom, time.strftime("%H:%M:%S"), c, modele_prises.NOMS.get(c, c),
                                     round(pc, 2), g, zo, round(pz, 2), " ".join(vois), vc, vz] + oks)
    indexer(camp, quiet=True)
    print("Resultats : %s" % res_f)


# ----------------------------------------------------------------------------- index
def indexer(camp, quiet=False):
    rows = []
    for f in sorted(glob.glob(os.path.join(camp, "**", "summary.json"), recursive=True)):
        d = os.path.dirname(f)
        rel = os.path.relpath(d, camp).replace("\\", "/")
        parts = rel.split("/")
        j = json.load(open(f, encoding="utf-8"))
        r = j.get("receivers", {})
        if not r:
            continue
        p = {}
        if os.path.exists(os.path.join(d, "protocole.json")):
            p = json.load(open(os.path.join(d, "protocole.json"), encoding="utf-8"))
        nlab = 0
        if os.path.exists(os.path.join(d, "labels.csv")):
            nlab = sum(1 for _ in open(os.path.join(d, "labels.csv"), encoding="utf-8")) - 1
        frames = min(v["frames"] for v in r.values())
        lmax = max(v["loss_pct"] for v in r.values())
        fmin = min(v["mean_fps"] for v in r.values())
        q = "inutilisable" if frames < 100 else ("ok" if lmax <= SEUIL_PERTES else "degradee")
        s = j.get("date", "")
        date = "%s-%s-%s %s:%s:%s" % (s[:4], s[4:6], s[6:8], s[9:11], s[11:13], s[13:15]) if len(s) == 15 else s
        rows.append([rel, parts[0], p.get("sujet", parts[1] if len(parts) > 2 else ""), parts[-1], date,
                     round(max(v["duration_s"] for v in r.values()), 1)]
                    + [r.get(k, {}).get("mean_fps", "") for k in RX_TOUS]
                    + [r.get(k, {}).get("loss_pct", "") for k in RX_TOUS]
                    + [round(fmin, 1), lmax, j.get("sync", {}).get("common_pct_of_emitted", ""), q,
                       nlab, p.get("ordre") or p.get("sens") or ""])
    hdr = (["chemin", "bloc", "sujet", "prise", "date", "duree_s"]
           + ["fps_%s" % k for k in RX_TOUS] + ["pertes_%s_pct" % k for k in RX_TOUS]
           + ["fps_min", "pertes_max_pct", "trames_communes_pct", "qualite", "n_etiquettes", "ordre_ou_sens"])
    os.makedirs(camp, exist_ok=True)
    with open(os.path.join(camp, "index.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(hdr)
        w.writerows(rows)
    n = {k: sum(1 for x in rows if x[-3] == k) for k in ("ok", "degradee", "inutilisable")}
    if not quiet:
        print("%d prises indexees -> %s   %s" % (len(rows), os.path.join(camp, "index.csv"), n))
    else:
        print("  index.csv : %d prises %s" % (len(rows), n))


# ----------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description="WISEE - seance de mesures en salle de classe")
    ap.add_argument("bloc", choices=list(BLOCS) + ["prises", "aveugle", "index"])
    ap.add_argument("--sujet", default="", help="P1, P2, P3...")
    ap.add_argument("--ordre", type=int, default=0, help="localisation : ordre des reperes 1 a 6")
    ap.add_argument("--sens", default="", help="chute : avant, cote ou arriere")
    ap.add_argument("--de", default="A1", help="aller_retour : repere de depart")
    ap.add_argument("--a", default="", help="repere d'arrivee (localisation : D4, aller_retour : D1)")
    ap.add_argument("--allers", type=int, default=4, help="localisation : nombre d'allers (retours = allers - 1)")
    ap.add_argument("--pause-de", type=float, default=15, help="localisation : secondes immobile sur A1")
    ap.add_argument("--pause-a", type=float, default=15, help="localisation : secondes immobile sur D4")
    ap.add_argument("--trajet", type=float, default=7, help="localisation : secondes de marche A1<->D4")
    ap.add_argument("--n", type=int, default=4, help="aller_retour : nombre d'allers-retours")
    ap.add_argument("--date", default=dt.date.today().isoformat())
    ap.add_argument("--montage", default="", help="variante de montage, ex. S_milieu -> data/CLASSE_<date>_S_milieu")
    ap.add_argument("--racine", default=os.path.join(ICI, "data"))
    ap.add_argument("--rx", nargs="+", default=RX_TOUS)
    ap.add_argument("--map", nargs="*", default=[], help="IP=NOM (remplace --rx, pour les essais)")
    ap.add_argument("--udp", type=int, default=5005)
    ap.add_argument("--compte", type=int, default=5, help="compte a rebours avant le depart (s)")
    ap.add_argument("--note", default="")
    ap.add_argument("--sans-voix", action="store_true")
    ap.add_argument("--essai", action="store_true", help="affiche le scenario sans enregistrer")
    ap.add_argument("--une-fois", action="store_true", help="une seule prise, sans boucle")
    ap.add_argument("--plan", default="", help="prises : fichier ORDRE_PRISES (defaut : <campagne>/ORDRE_PRISES_<date>.md)")
    ap.add_argument("--positions", type=int, default=16, help="position : nombre de cases")
    ap.add_argument("--duree-pos", type=float, default=10, help="position : secondes immobile par case")
    ap.add_argument("--duree-depl", type=float, default=5, help="position : secondes pour changer de case")
    ap.add_argument("--duree-test", type=float, default=20, help="aveugle : duree d'une prise (s)")
    ap.add_argument("--depuis", default="", help="prises : commencer a cette prise (ex. FA_P1_03)")
    args = ap.parse_args()

    if args.bloc == "index":
        indexer(dossier_campagne(args))
        return
    if args.bloc in ("prises", "aveugle"):
        args.sujet = args.sujet.upper()
        if args.compte == 5:
            args.compte = 3
        voix = Annonceur(voix=not (args.sans_voix or args.essai))
        try:
            {"prises": serie_prises, "aveugle": serie_aveugle}[args.bloc](args, voix)
        except KeyboardInterrupt:
            print("\nArret.")
        finally:
            voix.fermer()
        return
    if BLOCS[args.bloc][1] and not args.sujet:
        raise SystemExit("--sujet obligatoire pour ce bloc (ex : --sujet P1)")
    if args.bloc in ("vide", "localisation", "aller_retour", "position") and args.compte == 5:
        args.compte = 10      # le temps de sortir de la zone / d'aller sur la 1re croix
    args.sujet = args.sujet.upper()
    voix = Annonceur(voix=not (args.sans_voix or args.essai))
    try:
        while True:
            une_prise(args.bloc, args, voix)
            if args.essai or args.une_fois:
                break
            r = input("\nEntree = refaire une prise '%s'%s   (q = quitter) : "
                      % (args.bloc, " sens " + args.sens if args.bloc == "chute" else ""))
            if r.strip().lower() == "q":
                break
            if args.bloc == "chute" and r.strip().lower() in SENS:
                args.sens = r.strip().lower()     # taper avant / cote / arriere pour changer de sens
    except KeyboardInterrupt:
        print("\nArret.")
    finally:
        voix.fermer()


if __name__ == "__main__":
    main()
