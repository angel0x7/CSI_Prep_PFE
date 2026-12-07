# Campagne WISEE – 2026-12-07, montage 2 : émetteur S au milieu

⚠️ **Montage différent de `../CLASSE_2026-12-07/`** : l'émetteur S a été déplacé **au milieu de la zone**.
Les RX n'ont pas bougé (à confirmer dans `montage.csv`). La CSI dépend de la géométrie S–RX :
**ne pas mélanger les deux campagnes** pour entraîner un modèle sans en tenir compte (variable `montage` dans `protocole.json`).

## Commandes (depuis `PFE\code\wisee`) – toujours avec `--montage S_milieu`

| Bloc | Commande | Durée | Rangement |
|---|---|---|---|
| Test | `venv\Scripts\python.exe enregistrer_classe.py test --montage S_milieu` | 20 s | `00_test/` |
| Pièce vide | `venv\Scripts\python.exe enregistrer_classe.py vide --montage S_milieu` | 60 s | `01_vide/vide_NNN/` |
| Localisation | `venv\Scripts\python.exe enregistrer_classe.py localisation --sujet P1 --montage S_milieu` | 209 s | `02_localisation/P1/A1-D4_4a3r_NNN/` |
| Respiration | `venv\Scripts\python.exe enregistrer_classe.py respiration --sujet P1 --montage S_milieu` | 7 min 50 | `07_respiration/P1/` |
| Push | `venv\Scripts\python.exe copier_vers_depot.py CLASSE_2026-12-07_S_milieu` puis git | – | – |

Protocole de localisation et format de `labels.csv` : voir `../CLASSE_2026-12-07/README.md`
(30 s vide, 10 s placement, 15 s A1, puis 4 × [7 s marche, 15 s D4] et 3 × [7 s marche, 15 s A1]).

## Journal

| Heure | Bloc / prise | Remarque |
|---|---|---|
| | (test : voir `../CLASSE_2026-12-07/00_test/test_021`) | S déjà au milieu : 0–1,1 % de pertes, 98 % de trames communes |
| | localisation P1 A1-D4_4a3r_001 | enregistrée d'abord sous `CLASSE_2026-12-07/.../A1-D4_4a3r_002`, déplacée ici ; 209 s ; pertes 0,8 / 2,3 / 1,3 / 2,8 % ; 95 % communes |
| | vide_001 à 006 | 6 × 60 s, pièce vide avec S au milieu ; RX1 0,1–0,2 %, RX2–4 0,9–1,9 % de pertes, 96–97 % de trames communes |
