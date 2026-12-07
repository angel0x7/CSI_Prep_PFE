"""
Localisation EN DIRECT : la personne se déplace, la page montre la case détectée.

Lancement (depuis la racine du dépôt, PC connecté au Wi-Fi WISEE_CSI) :
    python interface/direct.py --campagne CLASSE_2026-12-07_S_milieu
puis ouvrir http://localhost:8502

Sans le matériel, pour essayer (rejoue une prise enregistrée à vitesse réelle) :
    python interface/direct.py --campagne CLASSE_2026-12-07_S_milieu \
        --calib ordre1_001 ordre2_001 --rejeu 02_localisation/P1/ordre3_001

Fonctionnement :
  1. Calibration : le modèle est entraîné sur les prises « ordre » de la campagne
     (arrêts debout sur les 16 repères). Il faut donc enregistrer les ordres le jour
     même, sans rien toucher au montage ensuite (voir deviner.py pour le contrôle).
  2. Réception : comme record_multi.py --udp (même port, même WISEE_HELLO). Les deux
     ne peuvent pas tourner en même temps. Option --enregistrer : les trames brutes
     sont aussi écrites au format de record_multi (RXn.txt), réutilisables ensuite.
  3. Toutes les 0,5 s : caractéristiques sur les dernières secondes de chaque RX,
     probabilité de chaque case, lissage dans le temps, indice de mouvement.
  4. Une page web locale (serveur http de Python, sans framework) interroge /etat
     4 fois par seconde et anime la position. Rien ne sort du PC.

Les sous-porteuses sont remises dans l'ordre de export_csv.py (lltf_standard_order)
puis réduites aux 47 utiles, exactement comme les CSV de calibration.
"""
import argparse
import collections
import json
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "model/localisation"))
sys.path.insert(0, str(RACINE / "acquisition/python"))
import baseline_rf as b                                # noqa: E402
from export_csv import lltf_standard_order             # noqa: E402
from wisee_csi.parser import parse_line                # noqa: E402

ICI = Path(__file__).resolve().parent
IPS = {f"192.168.4.{200 + k}": f"RX{k}" for k in range(1, 5)}

# Réglage retenu par validation croisée sur les ordres 1-3 du 07/12 à 15 h (on teste
# sur un ordre, on entraîne sur les deux autres ; 48 arrêts, ~300 combinaisons essayées) :
#   LDA (analyse discriminante linéaire, rétrécissement automatique), moyenne seule des
#   47 sous-porteuses par RX, fenêtres de 2 s -> 75 % de cases, 0,63 m d'erreur moyenne
#   sans centrage (RF moyenne + écart-type : 65 %, 0,96 m). L'écart-type ajoutait du bruit,
#   surtout quand un RX perd des trames.
REGLAGE = {"fenetre_s": 2.0, "caracteristiques": "mean", "modele": "lda"}


def construire_modele(nom: str):
    if nom == "lda":
        from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
        return LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto")
    return b.construire_modele(nom)                      # rf ou logreg


# ---------------------------------------------------------------- caractéristiques

def caracteristiques(signaux: dict, a: float, c: float, quoi: str):
    """signaux : {rx: (t_ms, amplitude[n, 47])}. Une ligne pour l'intervalle [a, c[ (ms)."""
    f = []
    for rx in b.RX:
        t, x = signaux[rx]
        m = (t >= a) & (t < c)
        if m.sum() < 10:
            return None
        seg = np.log(x[m] + 1) if "log" in quoi else x[m]
        f.append(seg.mean(axis=0))
        if "std" in quoi:
            f.append(seg.std(axis=0))
    return np.concatenate(f)


def indice_mouvement(signaux: dict, a: float, c: float):
    """Variabilité relative médiane des sous-porteuses (même calcul que moteur.py)."""
    v = []
    for rx in b.RX:
        t, x = signaux[rx]
        m = (t >= a) & (t < c)
        if m.sum() >= 20:
            v.append(np.median(x[m].std(axis=0) / (x[m].mean(axis=0) + 1e-9)))
    return float(np.mean(v)) if v else None


# ---------------------------------------------------------------- calibration

def _bornes(dossier: Path, sig):
    return max(t[0] for t, _ in sig.values()), min(t[-1] for t, _ in sig.values())


def _rssi(dossier: Path) -> dict:
    try:
        r = json.load(open(dossier / "summary.json", encoding="utf-8"))["receivers"]
        return {rx: r[rx]["rssi_mean_dbm"] for rx in b.RX if rx in r}
    except (OSError, KeyError, ValueError):
        return {}


def entrainer(campagne: Path, prises: list[str], reglage: dict) -> dict:
    """Trois choses apprises sur la calibration du jour :
      - le modèle des 16 cases (arrêts debout des ordres) ;
      - le seuil de mouvement : entre l'indice des arrêts debout (90e centile) et
        celui de la marche (25e centile) ;
      - un modèle « pièce vide / quelqu'un », si la campagne a des enregistrements de
        pièce vide faits avec le MÊME montage (RSSI à moins de 3 dB de la calibration).
        Mesuré le 07/12 : pièce vide reconnue 97-100 %, personne prise pour vide 1-10 %.
        L'indice de mouvement seul ne sait pas faire : une personne immobile a le même
        indice qu'une pièce vide.
    """
    w = reglage["fenetre_s"] * 1000
    X, y, Xp, yp, rssi = [], [], [], [], collections.defaultdict(list)
    ind_debout, ind_marche = [], []
    for nom in prises:
        dossier = next(campagne.glob(f"02_localisation/*/{nom}"))
        sig = b.signaux_prise(dossier)
        lab = pd.read_csv(dossier / "labels.csv")
        for _, s in lab.iterrows():
            debout = s.etiquette == "debout"
            for a in np.arange(s.debut_ms + (2000 if debout else 500), s.fin_ms - 2000 + 1, 500):
                i = indice_mouvement(sig, a, a + 2000)
                if i is not None:
                    (ind_debout if debout else ind_marche).append(i)
                fp = caracteristiques(sig, a, a + 2000, "mean+std")
                if fp is not None and s.etiquette in ("debout", "marche"):
                    Xp.append(fp)
                    yp.append("présent")
            if debout:
                for a in np.arange(s.debut_ms + 2000, s.fin_ms - w + 1, 500):   # fenêtres qui se chevauchent
                    f = caracteristiques(sig, a, a + w, reglage["caracteristiques"])
                    if f is not None:
                        X.append(f)
                        y.append(s.detail)
        for rx, v in _rssi(dossier).items():
            rssi[rx].append(v)
    rssi = {rx: float(np.mean(v)) for rx, v in rssi.items()}
    modele = construire_modele(reglage["modele"]).fit(np.array(X), np.array(y))
    seuil = float((np.percentile(ind_debout, 90) + np.percentile(ind_marche, 25)) / 2) if ind_marche else 0.14

    vides = []
    for dossier in sorted(list(campagne.glob("01_vide/*")) + list(campagne.glob("09_prises/vide/*"))):
        r = _rssi(dossier)
        if (dossier / "RX1.csv").exists() and r and all(abs(r[rx] - rssi[rx]) <= 3 for rx in rssi if rx in r):
            sig = b.signaux_prise(dossier)
            t0, t1 = _bornes(dossier, sig)
            n0 = len(Xp)
            for a in np.arange(t0 + 3000, t1 - 2000 + 1, 500):
                fp = caracteristiques(sig, a, a + 2000, "mean+std")
                if fp is not None:
                    Xp.append(fp)
                    yp.append("vide")
            if len(Xp) > n0:
                vides.append(dossier.name)
    presence = b.construire_modele("rf").fit(np.array(Xp), np.array(yp)) if vides else None
    return {"modele": modele, "rssi": rssi, "n": len(X), "seuil_mouvement": seuil,
            "presence": presence, "vides": vides}


# ---------------------------------------------------------------- état partagé

class Direct:
    """Tampons des 4 RX + calcul périodique de la position."""

    def __init__(self, calib: dict, reglage, infos):
        self.modele, self.rssi_calib = calib["modele"], calib["rssi"]
        self.presence, self.seuil = calib["presence"], calib["seuil_mouvement"]
        self.reglage, self.infos = reglage, infos
        self.classes = list(self.modele.classes_)
        self.xy = np.array([b.POS[c] for c in self.classes], float)       # (ligne, colonne)
        self.tampons = {rx: collections.deque() for rx in b.RX}
        self.rssi = {rx: collections.deque(maxlen=300) for rx in b.RX}
        self.verrou = threading.Lock()
        self.lisse = None
        self.p_vide = 0.0
        self.labels = None                    # rejeu : vraies positions (labels.csv)
        self.horloge = lambda: time.time() * 1000
        self.etat = {"pret": False}

    def ajouter(self, rx, t_ms, amp, rssi=None):
        with self.verrou:
            self.tampons[rx].append((t_ms, amp))
            if rssi is not None:
                self.rssi[rx].append(rssi)

    def calculer(self, maintenant_ms):
        w = self.reglage["fenetre_s"] * 1000
        with self.verrou:
            for d in self.tampons.values():                   # on garde 10 s
                while d and d[0][0] < maintenant_ms - 10000:
                    d.popleft()
            signaux = {rx: (np.array([t for t, _ in d]), np.array([a for _, a in d]))
                       if d else (np.zeros(0), np.zeros((0, len(b.SC_UTILES))))
                       for rx, d in self.tampons.items()}
            rssi = {rx: (float(np.mean(v)) if v else None) for rx, v in self.rssi.items()}
        fps = {rx: int(((t >= maintenant_ms - 2000) & (t < maintenant_ms)).sum() / 2) for rx, (t, _) in signaux.items()}
        indice = indice_mouvement(signaux, maintenant_ms - 2000, maintenant_ms)
        f = caracteristiques(signaux, maintenant_ms - w, maintenant_ms, self.reglage["caracteristiques"])
        fp = caracteristiques(signaux, maintenant_ms - 2000, maintenant_ms, "mean+std")

        verite = None
        if self.labels is not None:
            l = self.labels[(self.labels.debut_ms <= maintenant_ms) & (self.labels.fin_ms > maintenant_ms)]
            if not l.empty:
                verite = {"etiquette": l.etiquette.iloc[0], "detail": str(l.detail.iloc[0])}
        etat = {"pret": True, "t": maintenant_ms, "fps": fps, "indice": indice, "verite": verite,
                "seuil_mouvement": self.seuil,
                "rssi": {rx: {"direct": rssi[rx], "calib": self.rssi_calib.get(rx)} for rx in b.RX},
                "infos": self.infos}

        # pièce vide : modèle de présence, lissé sur ~3 s pour ne pas clignoter
        if self.presence is not None and fp is not None:
            p = self.presence.predict_proba(fp[None])[0][list(self.presence.classes_).index("vide")]
            self.p_vide = 0.3 * p + 0.7 * self.p_vide
        etat["p_vide"] = float(self.p_vide)
        etat["absent"] = bool(self.p_vide > 0.6)
        if indice is None:
            etat["activite"] = "signal insuffisant"
        elif etat["absent"]:
            etat["activite"] = "pièce vide"
        elif indice >= self.seuil:
            etat["activite"] = "en déplacement"
        else:
            etat["activite"] = "immobile"

        if f is not None:
            p = self.modele.predict_proba(f[None])[0]
            # lissage : réagit vite pendant un déplacement, plus calme à l'arrêt
            alpha = 0.6 if etat["activite"] == "en déplacement" else 0.35
            self.lisse = p if self.lisse is None else alpha * p + (1 - alpha) * self.lisse
            q = self.lisse / self.lisse.sum()
            k = int(q.argmax())
            ligne, col = (q[:, None] * self.xy).sum(axis=0)
            etat.update(case=self.classes[k], confiance=float(q[k]),
                        probas={c: float(v) for c, v in zip(self.classes, q)},
                        position={"ligne": float(ligne), "colonne": float(col)})
        with self.verrou:
            self.etat = etat


# ---------------------------------------------------------------- sources de trames

def recevoir_udp(direct: Direct, port: int, stop: threading.Event, fichiers=None):
    """Comme record_multi.udp_reader : un socket, WISEE_HELLO chaque seconde."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 8 * 1024 * 1024)
    sock.bind(("0.0.0.0", port))
    sock.settimeout(0.2)
    tampons, dernier_hello = {}, 0.0
    while not stop.is_set():
        if time.time() - dernier_hello >= 1.0:
            for ip in IPS:
                try:
                    sock.sendto(b"WISEE_HELLO", (ip, port))
                except OSError:
                    pass
            dernier_hello = time.time()
        try:
            data, (ip, _) = sock.recvfrom(65535)
        except (socket.timeout, ConnectionResetError):
            continue
        maintenant = time.time()
        rx = IPS.get(ip)
        if rx is None:
            continue
        buf = tampons.get(rx, "") + data.decode("ascii", errors="replace")
        while "\n" in buf:
            ligne, buf = buf.split("\n", 1)
            fr = parse_line(ligne, host_ts=maintenant)
            if fr is None or fr.raw.size < 128:
                continue
            v = lltf_standard_order(fr.raw, fr.meta.get("secondary_channel", 0)).astype(float)
            amp = np.sqrt(v[0::2] ** 2 + v[1::2] ** 2)[b.SC_UTILES]
            if amp.mean() > 0:
                rssi = fr.meta.get("rssi")
                direct.ajouter(rx, maintenant * 1000, amp, rssi if isinstance(rssi, int) else None)
            if fichiers:
                fichiers[rx].write("%.6f\t%s\n" % (maintenant, ligne.strip()))
        tampons[rx] = buf


def rejouer(direct: Direct, dossier: Path, vitesse: float, stop: threading.Event):
    """Rejoue une prise enregistrée (CSV) en temps réel, avec la vraie position si elle est connue.
    L'horloge du calcul suit celle de la prise : les fenêtres gardent leur durée réelle."""
    sig = b.signaux_prise(dossier)
    if (dossier / "labels.csv").exists():
        direct.labels = pd.read_csv(dossier / "labels.csv")
    t0 = min(t[0] for t, _ in sig.values())
    evenements = sorted((t, rx, k) for rx, (ts, _) in sig.items() for k, t in enumerate(ts))
    debut = time.time()
    direct.horloge = lambda: t0 + (time.time() - debut) * 1000 * vitesse
    for t, rx, k in evenements:
        if stop.is_set():
            return
        attente = (t - t0) / 1000 / vitesse - (time.time() - debut)
        if attente > 0:
            time.sleep(attente)
        direct.ajouter(rx, t, sig[rx][1][k])
    direct.infos["fin_rejeu"] = True


# ---------------------------------------------------------------- serveur web

def serveur(direct: Direct, port: int):
    page = (ICI / "direct.html").read_bytes()

    class Gestion(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path.startswith("/etat"):
                with direct.verrou:
                    corps = json.dumps(direct.etat, ensure_ascii=False).encode("utf-8")
                type_ = "application/json; charset=utf-8"
            else:
                corps, type_ = page, "text/html; charset=utf-8"
            self.send_response(200)
            self.send_header("Content-Type", type_)
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corps)

        def log_message(self, *args):          # pas de ligne par requête dans la console
            pass

    return ThreadingHTTPServer(("127.0.0.1", port), Gestion)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--campagne", required=True, help="dossier de acquisition/data (montage du jour)")
    ap.add_argument("--calib", nargs="*", default=[], help="prises de calibration (défaut : tous les ordreN de la campagne)")
    ap.add_argument("--rejeu", default="", help="chemin d'une prise dans la campagne, au lieu du direct")
    ap.add_argument("--vitesse", type=float, default=1.0, help="rejeu : vitesse")
    ap.add_argument("--udp", type=int, default=5005)
    ap.add_argument("--port", type=int, default=8502, help="port de la page web")
    ap.add_argument("--enregistrer", action="store_true", help="direct : écrit aussi les trames brutes (RXn.txt)")
    ap.add_argument("--fenetre", type=float, default=REGLAGE["fenetre_s"])
    ap.add_argument("--caracteristiques", default=REGLAGE["caracteristiques"])
    ap.add_argument("--modele", default=REGLAGE["modele"])
    args = ap.parse_args()

    campagne = b.DONNEES / args.campagne
    calib = args.calib or sorted(p.name for p in campagne.glob("02_localisation/*/ordre*") if (p / "labels.csv").exists())
    if not calib:
        raise SystemExit(f"Aucune prise « ordre » dans {campagne.name} : enregistrer d'abord la calibration.")
    reglage = {"fenetre_s": args.fenetre, "caracteristiques": args.caracteristiques, "modele": args.modele}
    print(f"Calibration sur {', '.join(calib)} ({reglage}) ...")
    cal = entrainer(campagne, calib, reglage)
    print(f"  {cal['n']} fenêtres, {len(cal['modele'].classes_)} cases ; seuil de mouvement {cal['seuil_mouvement']:.3f}")
    print(f"  pièce vide apprise sur : {', '.join(cal['vides']) or 'AUCUN enregistrement du même montage (détection désactivée)'}")

    infos = {"campagne": args.campagne, "calibration": calib, "reglage": reglage,
             "source": f"rejeu {args.rejeu} ×{args.vitesse:g}" if args.rejeu else f"direct UDP {args.udp}"}
    infos["vides"] = cal["vides"]
    direct = Direct(cal, reglage, infos)
    stop = threading.Event()

    fichiers = None
    if args.rejeu:
        threading.Thread(target=rejouer, args=(direct, campagne / args.rejeu, args.vitesse, stop), daemon=True).start()
    else:
        if args.enregistrer:
            dossier = campagne / "12_direct" / time.strftime("direct_%H%M%S")
            dossier.mkdir(parents=True, exist_ok=True)
            fichiers = {rx: open(dossier / f"{rx}.txt", "w") for rx in b.RX}
            print(f"  trames brutes écrites dans {dossier}")
        threading.Thread(target=recevoir_udp, args=(direct, args.udp, stop, fichiers), daemon=True).start()

    def boucle():
        while not stop.is_set():
            direct.calculer(direct.horloge())
            time.sleep(0.5 / (args.vitesse if args.rejeu else 1))
    threading.Thread(target=boucle, daemon=True).start()

    httpd = serveur(direct, args.port)
    print(f"Page : http://localhost:{args.port}   (Ctrl+C pour arrêter)")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        httpd.server_close()
        for f in (fichiers or {}).values():
            f.close()


if __name__ == "__main__":
    main()
