> **Réorganisé le 09/12/2026** : les noms de dossiers cités ci-dessous sont les anciens. Nouveaux noms : `acquisition/data/index.csv` (colonne `ancien_chemin`) et `acquisition/data/README.md`.

# Campagne WISEE – salle de classe, 2026-12-01

Séance définie par `PFE/PLAN_SEANCE_CLASSE.pdf` : 4 récepteurs ESP32-S3 (RX1 à RX4) en UDP, émetteur S, point d'accès `wisee_ap`.
Les commandes `skeleton.session` / `skeleton.direct` du plan n'existent pas dans notre dépôt.
On les remplace par **`enregistrer_classe.py`**, qui s'appuie sur `record_multi.py`, déjà validé.

## Lancer une mesure

Toujours depuis `PFE\code\wisee`, dans PowerShell :

```
venv\Scripts\python.exe enregistrer_classe.py <bloc> [--sujet P1] [--ordre N] [--sens avant|cote|arriere]
```

- Le script annonce le bloc, fait un compte à rebours, lance l'enregistrement des 4 RX, puis **annonce chaque consigne** : voix Windows, bip et texte à l'écran.
- À la fin, il affiche trames/s et pertes par RX, puis met à jour `index.csv`.
- **Entrée** = refaire le même bloc, **q** = quitter.
- `--essai` affiche le scénario sans rien enregistrer. `--rx RX1 RX2 RX3` permet de travailler sans RX4. `--sans-voix` coupe la voix.

| Plan | Bloc | Commande | Durée d'une prise | Prises |
|---|---|---|---|---|
| 5.1 | Vérification réception | `enregistrer_classe.py test` | 20 s | jusqu'à ≥ 80 trames/s sur les 4 RX et pertes ≤ 5 % |
| 5.2 | Pièce vide (début et fin) | `enregistrer_classe.py vide` | 60 s | 2 au début, 1 à la fin |
| 5.3 | Localisation (16 repères) | `enregistrer_classe.py localisation --sujet P1 --ordre 1` | 5 min 15 | 2 par sujet, avec deux ordres différents |
| 5.3 | Marche libre | `enregistrer_classe.py marche_libre --sujet P1` | 3 min | 1 par sujet |
| 5.4 | Chutes | `enregistrer_classe.py chute --sujet P1 --sens avant` | 35 s | 8 par sujet (3 avant, 3 côté, 2 arrière, facultatif) |
| 5.4 | Faux amis | `enregistrer_classe.py faux_amis --sujet P1` | 3 min 50 | 1 par sujet |
| 5.5 | Enchaînement | `enregistrer_classe.py enchainement --sujet P1` | 4 min 30 | 1 par sujet, à un endroit différent à chaque fois |
| 5.6 | Respiration | `enregistrer_classe.py respiration --sujet P1` | 7 min 50 | 1 |
| test | Allers-retours A1 ↔ D1 | `enregistrer_classe.py aller_retour --sujet P1` | 3 min 35 | essai ajouté le jour même |
| – | Refaire l'index | `enregistrer_classe.py index` | – | – |

Pour les chutes, après chaque prise : **Entrée** = même sens ; taper `cote` ou `arriere` puis Entrée = changer de sens.

### Scénarios annoncés

- **Localisation** :
  - Pendant le compte à rebours (10 s), le sujet se place sur la 1re croix de l'ordre.
  - Puis : « Immobile sur C 2 » (15 s), « Allez en D 2 » (5 s de marche), « Stop, immobile » (15 s), etc., jusqu'au 16e repère.
  - Au total : 16 × 15 s debout et 15 × 5 s de marche, soit 315 s.
  - Étiquettes : `debout` (détail = repère) et `marche` (détail = départ>arrivée, ex. `C2>D2`).
  - La voix dit le repère suivant : l'observateur n'a plus qu'à vérifier et cocher.
  - Ordres 1 à 6 du plan (§6).
- **Allers-retours** (`08_aller_retour`, essai ajouté le 01/12) :
  - 30 s de pièce vide (étiquette `vide`), puis 10 s pour se placer sur A1 (`placement`).
  - Ensuite, 4 allers-retours A1 ↔ D1 : 15 s immobile sur chaque repère (`debout`), 5 s de marche entre deux (`marche`, détail `A1>D1` ou `D1>A1`).
  - Le sujet passe par A1, D1, A1, … et finit sur A1 : 9 segments debout et 8 marches, soit 215 s.
  - Options : `--de`, `--a`, `--n`.
- **Chute** : debout 10 s, marche jusqu'au matelas 10 s, « chutez … maintenant » puis rester au sol 15 s.
- **Faux amis** : 6 gestes × 2, avec 10 s debout immobile entre deux gestes.
  - Gestes : s'asseoir brusquement, ramasser, s'allonger lentement, s'accroupir, sauter, laisser tomber le sac.
  - Le script donne l'heure de chaque geste : plus besoin de la noter à la main.
- **Enchaînement** (270 s) : debout 30, marche 30, assis 40, debout 20, marche 30, debout 20, marche 20, assis 30, debout 20, marche vers le matelas 15, chute + au sol 15.
- **Respiration** : sync 10 s (3 tapes sur le téléphone + clap). Ensuite, pour 6, 10, 15 et 20 resp/min : 10 s pour régler le métronome, puis 90 s. Pour finir : 10 s de transition, puis 60 s avec 15 s d'apnée au milieu.

## Rangement

```
CLASSE_2026-12-01/
├── README.md            ce fichier
├── fiche_seance.md      fiche du plan (§7), à remplir pendant la séance
├── montage.csv          positions (x, y, h) des cartes, origine RX1
├── reperes.csv          positions (x, y) des 16 croix A1…D4
├── sujets.csv           P1, P2, P3 : taille, vêtements (pas de nom)
├── index.csv            une ligne par prise (créé et mis à jour par le script)
├── 00_test/             tests de réception
├── 01_vide/             pièce vide, début et fin
├── 02_localisation/P1, P2, P3/ordre<N>_<NNN>/
├── 03_marche_libre/P1, P2, P3/
├── 04_chutes/P1, P2/<sens>_<NNN>/
├── 05_faux_amis/P1, P2/
├── 06_enchainements/P1, P2, P3/
├── 07_respiration/P1/
└── _media/              vidéo webcam, photos du montage, fichiers phyphox (JAMAIS sur git)
```

Chaque prise contient :

| Fichier | Contenu |
|---|---|
| `RXn.csv` | Format de l'équipe IA : 129 colonnes, `timestamp_ms` + 64 sous-porteuses LLTF |
| `RXn.txt` | Brut, non versionné |
| `summary.json` | Trames/s, pertes, synchronisation |
| `labels.csv` | Une ligne par consigne : `debut_ms, fin_ms` (heure Unix en ms, même horloge que `timestamp_ms`), `debut_s, fin_s` (depuis la 1re trame), `etiquette`, `detail` (repère, sens, geste, rythme) |
| `protocole.json` | Bloc, sujet, ordre ou sens, liste des étapes |

Les heures de `labels.csv` sont celles de l'**annonce** : la personne réagit environ 1 s plus tard.
Les CSV contiennent environ 10 s d'enregistrement en plus après la dernière consigne.
Ces trames sont hors étiquettes.

## Pour l'équipe IA : données poussées (mise à jour 2026-12-01, 10 h 30 ; liste complète dans `index.csv`)

**Disponible :**

| Prise | Durée | Contenu | Qualité |
|---|---|---|---|
| `01_vide/vide_001`, `vide_002` | 60 s chacune | pièce vide (référence) | pertes 4 à 7 % |
| `02_localisation/P1/ordre1_002` | 315 s | sujet P1, ordre 1 (C2 → C1) | pertes 17,3 à 19,6 %, 71 % des trames vues par les 4 RX |
| `02_localisation/P1/ordre2_001` | 315 s | sujet P1, ordre 2 (D2 → A1) | pertes 4,5 à 6,8 %, 89 % des trames vues par les 4 RX |
| `02_localisation/P1/ordre3_001` | 315 s | sujet P1, ordre 3 (D4 → C1) | pertes 4,5 à 6,0 %, 90 % des trames vues par les 4 RX |
| `02_localisation/P1/ordre4_001` | 315 s | sujet P1, ordre 4 (D3 → A1) | pertes 8,5 à 9,4 %, 84 % des trames vues par les 4 RX |
| `02_localisation/P1/ordre5_001` | 315 s | sujet P1, ordre 5 (B2 → C2) | pertes 7,9 à 12,0 %, 83 % des trames vues par les 4 RX |
| `02_localisation/P1/ordre6_002` | 315 s | sujet P1, ordre 6 (A1 → A2) | pertes 6,1 à 11,2 %, 83 % des trames vues par les 4 RX |

Les prises interrompues (`ordre1_001` à 55 s, `ordre6_001` à 30 s) ne sont pas poussées. Le sujet P1 a fait les **6 ordres** : chaque repère a 6 segments `debout` de 15 s.
Les tests de réception (`00_test`) non plus.

**Exploiter une prise :**

1. Pour chaque `labels.csv`, garder les lignes des `RXn.csv` dont `timestamp_ms` est entre `debut_ms` et `fin_ms` (même horloge).
   - Pour la localisation, `etiquette` vaut `debout` (`detail` = repère, ex. `C2`) ou `marche` (`detail` = trajet, ex. `C2>D2`).
2. Les heures sont celles de l'annonce vocale : la personne réagit environ 1 s plus tard.
   - Pour les segments `debout`, enlever 1 à 2 s au début (fin du déplacement).
3. Les pertes laissent des trous dans le temps : rééchantillonner (`csi_preprocess.py --fs`) ou interpoler.
   - Les numéros de trame de S, pour aligner les RX trame par trame, sont dans les `.txt`. Ces fichiers ne sont pas sur git : nous les demander.

**Position des repères :** grille 4 × 4 au sol, A1 à D4 (A → D vers RX2, 1 → 4 vers RX4, origine RX1).
Les coordonnées en mètres (`reperes.csv`, `montage.csv`) seront remplies en fin de séance et poussées avec la suite.
D'ici là, on peut travailler en classification sur 16 classes de repères.

## Points de vigilance

- **Pertes Wi-Fi.** Le 10/11, on a eu 11 à 96 % de pertes (≈ 0,5 % le 04/11).
  - Faire `test` avant de commencer et refaire dès qu'un bloc affiche « A SURVEILLER ».
  - Pistes : PC tout près du point d'accès, redémarrer le point d'accès et les RX, couper les autres appareils sur le Wi-Fi WISEE_CSI.
- Mettre le PC sur le Wi-Fi `WISEE_CSI` avant de lancer quoi que ce soit.
- L'opérateur reste assis hors zone, au même endroit, pendant toute la séance.
- **Clap devant la webcam** au départ de chaque prise (le premier bip) : il sert à caler la vidéo sur les étiquettes.
- Fin de séance : vérifier que chaque dossier contient RX1.csv à RX4.csv non vides avant de démonter. Ensuite, copier tout le dossier de campagne et `_media` sur une clé.

## Journal

| Heure | Bloc / prise | Remarque |
|---|---|---|
| 9 h 17 – 9 h 27 | test_001 à 005 | RX3/RX4 à 0–20 trames/s, 25–98 % de pertes (canal saturé) ; corrigé après réinstallation : 85–89 /s, 2–6 % |
| 9 h 28 – 9 h 31 | vide_001, vide_002 | OK, 4–7 % |
| 9 h 32 | localisation ordre1_001 | interrompue à 55 s |
| 9 h 34 | localisation ordre1_002 | complète ; pertes 17–20 % |
| 9 h 47 | localisation ordre2_001 (P1) | complète ; pertes 4,5–6,8 % |
| 9 h 55 | localisation ordre3_001 (P1) | complète ; pertes 4,5–6 % |
| 10 h 05 | localisation ordre4_001 (P1) | complète ; pertes jusqu'à 9,4 % |
| 10 h 11 | localisation ordre5_001 (P1) | complète ; pertes jusqu'à 12 % |
| 10 h 18 | localisation ordre6_001 (P1) | interrompue à 30 s |
| 10 h 19 | localisation ordre6_002 (P1) | complète ; pertes jusqu'à 11 % |
