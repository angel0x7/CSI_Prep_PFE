# Acquisition CSI WISEE (partie systèmes embarqués)

Ce dossier contient la partie **acquisition** de WISEE : les firmwares ESP32-S3, les scripts d'enregistrement
et toutes nos prises, exportées en CSV au même format que `data/Datasets/` : elles passent directement dans
`csi_preprocess.py`.

```
acquisition/
├── README.md               ce fichier : vue d'ensemble
├── firmware/               ESP32-S3, ESP-IDF 5.5.5            -> firmware/README.md
│   ├── csi_recv_udp/       récepteurs RX1..RX4 : CSI de S -> UDP binaire (WSE1) vers le PC
│   ├── wisee_ap/           point d'accès Wi-Fi WISEE_CSI (canal 11, 40 MHz)
│   ├── tests_hote/         test du format binaire compilé sur PC (gcc)
│   ├── docs/               design et plan du reflash du 09/12/2026
│   └── README_UDP.md       procédure pas à pas : flasher, connecter le PC, enregistrer, dépanner
├── python/                 enregistrement, export, outils réseau, petit modèle  -> python/README.md
└── data/                   toutes les prises : data/<date>/[<variante>/]<activité>_<NNN>/ + index.csv -> data/README.md
```

## Le système

```
 S (csi_send, ESP-NOW, ~90 trames/s, canal 11 HT40)        ── inchangé depuis octobre
        │  (le CSI est mesuré sur ces trames)
        ▼
 RX1..RX4 (csi_recv_udp) ── UDP binaire WSE1, 5 trames/paquet ──► point d'accès wisee_ap ──► PC
                                                                (au centre, sur secteur)     record_multi.py
```

- **Émetteur S** : `esp-csi/examples/get-started/csi_send` d'Espressif, **non modifié** (HT40, MCS0, compteur de trames).
- **Récepteurs** : chacun mesure le CSI des trames de S et l'envoie au PC. Depuis le **09/12/2026** : LLTF seul
  (128 valeurs), en binaire, 5 trames par paquet de 1 448 octets (jamais fragmenté), file qui jette les trames les plus
  anciennes ; le journal série affiche la raison des déconnexions et le signal vers le point d'accès.
- **Point d'accès** : 6 appareils maximum, mot de passe dans `firmware/README_UDP.md`, liste des appareils + RSSI dans son journal.
- **PC** : `record_multi.py` accepte l'ancien format texte et le nouveau binaire, et écrit toujours les mêmes lignes
  `CSI_DATA` : **les CSV et les modèles ne voient aucune différence**.

## Enregistrer une séance (PC d'acquisition)

```
cd PFE\code\wisee
venv\Scripts\python.exe enregistrer_classe.py test --montage S_milieu        # 20 s, vérifie les 4 RX
venv\Scripts\python.exe enregistrer_classe.py vide --montage S_milieu        # référence pièce vide
venv\Scripts\python.exe enregistrer_classe.py prises --montage S_milieu --plan ORDRE_PRISES_xxx.md
venv\Scripts\python.exe copier_vers_depot.py CLASSE_<date>_S_milieu          # -> acquisition/data/<date>/S_milieu/
```

Puis `git add -A acquisition/data` et commit. Détails des scripts : `python/README.md`.

## Format des CSV

Une ligne par trame, **129 colonnes, sans en-tête** (même format que `data/Datasets/Activity/…`) :

```
timestamp_ms, v0, v1, ..., v127
```

- **`timestamp_ms`** : heure Unix en ms, tirée de l'horloge de l'ESP32 et calée sur l'heure du PC à la première trame.
  Régulière, environ **90 Hz** (dt ≈ 11 ms). `csi_preprocess.py --fs` rééchantillonne.
- **`v0..v127`** : les **64 sous-porteuses du LLTF**, pour chacune la partie imaginaire puis la partie réelle, dans
  l'**ordre ESP32 standard 0..31, −32..−1**. Sous-porteuses nulles : indices 27 à 37 et 0 (fréquence centrale).
  En 40 MHz, l'ESP32-S3 fournit le LLTF dans l'ordre −32..31 : `export_csv.py` remet les deux moitiés dans l'ordre.
- **Un fichier par récepteur.** Pour aligner les récepteurs trame par trame : numéro de trame de S (champ `id` des `.txt`).

## Données

Un dossier par date, un sous-dossier quand le montage change, des prises toutes nommées `<activité>_<NNN>`.
**`data/index.csv`** liste toutes les prises (activité, zone, nb de RX, trames/s, pertes, qualité, ancien chemin) ;
contenu détaillé et exemple de lecture dans **`data/README.md`**. Les `.txt` bruts ne sont pas versionnés.

## Installation Python

```
cd acquisition/python
python -m venv venv
venv\Scripts\activate          (Windows)
pip install -r requirements.txt
python -m unittest discover tests     # 11 tests, dont le format binaire et le module C (gcc requis, sinon ignoré)
```
