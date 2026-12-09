# Acquisition CSI WISEE (partie systèmes embarqués)

Ce dossier contient la partie **acquisition** de WISEE : les firmwares ESP32-S3, les scripts
d'enregistrement et nos sessions déjà exportées en CSV, au même format que `data/Datasets/`.
Ces CSV passent donc directement dans `csi_preprocess.py`.

```
acquisition/
├── firmware/            ESP32-S3 (ESP-IDF 5.5.5)
│   ├── README_UDP.md    procédure complète : flasher, connecter le PC, enregistrer
│   ├── wisee_ap/        point d'accès Wi-Fi WISEE_CSI (canal 11, 40 MHz)
│   └── csi_recv_udp/    récepteurs RX1..RX4 : CSI de l'émetteur -> UDP vers le PC
├── python/              enregistrement et export
│   ├── record_multi.py  enregistre N récepteurs (--udp ou --serial) et exporte les CSV
│   ├── export_csv.py    convertit des sessions brutes (.txt) en CSV au format de l'équipe IA
│   ├── enregistrer_classe.py   séances guidées (voix, labels) ; copier_vers_depot.py -> data/
│   ├── index_data.py    régénère data/index.csv ; modele_prises.py   petit modèle de test (kNN)
│   ├── record_csi.py, analyze_session.py, compare_sessions.py, simulate_esp32.py
│   ├── wisee_csi/       parser des lignes CSI_DATA, métriques, modèle de canal du simulateur
│   └── tests/
└── data/                nos prises : data/<date>/[<variante>/]<activité>_<NNN>/  + index.csv (voir data/README.md)
```

## Le système

- **Émetteur S** (`esp-csi/examples/get-started/csi_send`, non modifié) : il envoie environ 90 trames/s en ESP-NOW, canal 11, 40 MHz.
- **4 récepteurs** (`csi_recv_udp`) dans les coins de la pièce : chacun mesure le CSI des trames de S et l'envoie au PC en UDP, via le point d'accès `wisee_ap`.
- **PC** :
  ```
  python record_multi.py --udp 5005 --map 192.168.4.201=RX1 192.168.4.202=RX2 192.168.4.203=RX3 192.168.4.204=RX4 \
         --duration 20 --outdir ../data/AAAA-MM-JJ_campagne --name WA_sujet_01 --note "marche, sujet X, essai 1"
  ```

Chaque session crée un dossier contenant :

| Fichier | Contenu |
|---|---|
| `RXn.csv` | **Format de l'équipe IA** (voir plus bas) |
| `RXn.txt` | Brut complet : heure PC + ligne `CSI_DATA` (384 valeurs : LLTF 64 + HT-LTF 128 sous-porteuses), RSSI, numéro de trame de S. Non versionné (trop lourd) |
| `summary.json` | Date, note, trames/s, pertes par récepteur, part de trames vues par tous les récepteurs |

## Format des CSV

Une ligne par trame, **129 colonnes, sans en-tête** (même format que `data/Datasets/Activity/…`) :

```
timestamp_ms, v0, v1, ..., v127
```

- **`timestamp_ms`** : heure Unix en ms, tirée de l'horloge de l'ESP32 et calée sur l'heure du PC à la première trame. Elle est régulière, environ **90 Hz** (dt ≈ 11 ms). `csi_preprocess.py --fs` rééchantillonne.
- **`v0..v127`** : les **64 sous-porteuses du LLTF**, pour chacune la partie imaginaire puis la partie réelle, dans l'**ordre ESP32 standard 0..31, −32..−1**.
  - Les sous-porteuses nulles sont aux indices 27 à 37, comme dans `data/Datasets`.
  - L'indice 0 (la fréquence centrale) vaut 0 chez nous.
  - En 40 MHz, l'ESP32-S3 fournit le LLTF dans l'ordre −32..31 : `export_csv.py` remet les deux moitiés dans l'ordre standard.
- **Un fichier par récepteur.** Pour aligner les 4 récepteurs trame par trame, utiliser le numéro de trame de S, présent dans les `.txt`.

## Données (`data/`)

Depuis le 09/12/2026 : **un dossier par date** (`data/AAAA-MM-JJ/`), un sous-dossier quand le montage change
(`1RX_gain_libre`, `2RX`, `2pers`, `S_milieu`…), et des prises toutes nommées **`<activité>_<NNN>`**
avec les mêmes fichiers (`RX1-n.csv`, `labels.csv`, `protocole.json`, `summary.json`).
**`data/index.csv`** liste toutes les prises (activité, zone, nb de RX, qualité, ancien chemin) ; le détail et un exemple
de lecture sont dans **`data/README.md`**.

- `python/index_data.py` : régénère `data/index.csv`.
- `python/enregistrer_classe.py` : enregistrement des séances (sur le PC d'acquisition).
- `python/copier_vers_depot.py <campagne>` : copie les prises enregistrées vers `data/` au bon format.
- `python/reorganiser_data.py` : script de la réorganisation du 09/12 (une seule fois, gardé pour mémoire).

## Installation Python

```
cd acquisition/python
python -m venv venv
venv\Scripts\activate          (Windows)
pip install numpy matplotlib pyserial
python -m unittest discover tests
```
