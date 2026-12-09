> **Réorganisé le 09/12/2026** : les noms de dossiers cités ci-dessous sont les anciens. Nouveaux noms : `acquisition/data/index.csv` (colonne `ancien_chemin`) et `acquisition/data/README.md`.

# Campagne WISEE – 2026-12-07 : vide, localisation, respiration

**Montage 1** (position de l'émetteur S : voir `montage.csv`). La suite de la séance, avec S au milieu, est dans `../CLASSE_2026-12-07_S_milieu/`.

Même outil et même format que la campagne du 01/12 (voir `../CLASSE_2026-12-01/README.md` pour le détail des scénarios et de `labels.csv`).

## Test de début de séance

`00_test/test_006` : RX1 à RX4 à 89–91 trames/s, pertes 0,3 / 0,6 / 0,5 / 2,7 %, 96 % des trames vues par les 4 RX. Meilleur résultat du projet.

## Protocole de localisation (nouveau, 07/12)

Trajet A1 ↔ D4 (diagonale du quadrillage), 4 allers et 3 retours, fin sur D4 : **209 s**.

| Étape | Durée | `etiquette` | `detail` |
|---|---|---|---|
| Pièce vide (personne dans la zone) | 30 s | `vide` | |
| Se placer sur A1 | 10 s | `placement` | `A1` |
| Immobile sur A1 | 15 s | `debout` | `A1` |
| Puis 4 fois : marche A1→D4 | 7 s | `marche` | `A1>D4` |
| immobile sur D4 | 15 s | `debout` | `D4` |
| et (sauf après le 4e aller) marche D4→A1 | 7 s | `marche` | `D4>A1` |
| immobile sur A1 | 15 s | `debout` | `A1` |

Les heures de `labels.csv` sont celles des annonces vocales : compter ~1 s de réaction ; ignorer la 1re seconde de chaque segment pour l'entraînement.
Paramètres dans `protocole.json` → `trajet`.

## Commandes (depuis `PFE\code\wisee`)

| Bloc | Commande | Durée | Rangement |
|---|---|---|---|
| Test | `venv\Scripts\python.exe enregistrer_classe.py test` | 20 s | `00_test/` |
| Pièce vide | `venv\Scripts\python.exe enregistrer_classe.py vide` | 60 s | `01_vide/vide_NNN/` |
| Localisation | `venv\Scripts\python.exe enregistrer_classe.py localisation --sujet P1` | 3 min 29 (209 s) | `02_localisation/P1/A1-D4_4a3r_NNN/` |
| Respiration | `venv\Scripts\python.exe enregistrer_classe.py respiration --sujet P1` | 7 min 50 | `07_respiration/P1/respiration_NNN/` |
| Index | `venv\Scripts\python.exe enregistrer_classe.py index` | – | `index.csv` |

Chaque prise : RX1–4.csv (format équipe IA), RX1–4.txt (bruts, pas sur git), summary.json, labels.csv, protocole.json.
Push : `venv\Scripts\python.exe copier_vers_depot.py` puis git.

## Journal

| Heure | Bloc / prise | Remarque |
|---|---|---|
| | test_006 | 0,3–2,7 % de pertes, 96 % de trames communes |
| | vide_001 à 005 | 5 × 60 s, RX1–3 < 1 % de pertes, RX4 2,2–5,4 % |
| 10:05 | localisation P1 A1-D4_4a3r_001 | 209 s complet ; pertes 0,7 / 0,2 / 0,9 / 2,3 % ; 96 % de trames communes |
| | test_008 à 021 | déplacement de S au milieu + réglages (pertes fortes sur RX1, RX3 ou RX4 pendant les réglages) ; test_021 : 0–1,1 % de pertes, 98 % de trames communes |
| | ~~localisation P1 A1-D4_4a3r_002~~ | enregistrée avec S déjà au milieu → **déplacée** dans `../CLASSE_2026-12-07_S_milieu/02_localisation/P1/A1-D4_4a3r_001` |
