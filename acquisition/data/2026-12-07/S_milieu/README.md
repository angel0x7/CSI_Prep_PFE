> **Réorganisé le 09/12/2026** : les noms de dossiers cités ci-dessous sont les anciens. Nouveaux noms : `acquisition/data/index.csv` (colonne `ancien_chemin`) et `acquisition/data/README.md`.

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
| Localisation 16 repères | `venv\Scripts\python.exe enregistrer_classe.py localisation --sujet P1 --ordre 1 --montage S_milieu` | 5 min 15 | `02_localisation/P1/ordre1_NNN/` |
| Respiration | `venv\Scripts\python.exe enregistrer_classe.py respiration --sujet P1 --montage S_milieu` | 7 min 50 | `07_respiration/P1/` |
| Push | `venv\Scripts\python.exe copier_vers_depot.py CLASSE_2026-12-07_S_milieu` puis git | – | – |

Protocole de localisation et format de `labels.csv` : voir `../CLASSE_2026-12-07/README.md`
(30 s vide, 10 s placement, 15 s A1, puis 4 × [7 s marche, 15 s D4] et 3 × [7 s marche, 15 s A1]).

## Prises courtes (`09_prises/`) – plan `ORDRE_PRISES_2026-12-07.md`

Une seule commande, on appuie sur **Entrée** avant chaque prise :

```
venv\Scripts\python.exe enregistrer_classe.py prises --montage S_milieu
```

- Le script suit le plan dans l'ordre (EMPTY_01-02, P1 ×33, P2 ×33, P3 ×33, EMPTY_03), affiche la consigne, la zone et la prise suivante, annonce à voix haute.
- Entrée = lancer · `p` = passer · `r` = refaire la prise précédente · `q` = quitter. Relancer la commande reprend là où on s'est arrêté (les prises faites sont sautées).
- Options : `--sujet P2` (seulement P2), `--depuis FA_P1_03`, `--essai` (affiche le plan).
- Rangement : `09_prises/<P1|P2|P3|vide>/<PRISE>/` (ex. `09_prises/P1/SD_P1_01/RX1.csv`). Les prises refaites partent dans `09_prises/_rejets/` (pas poussées sur git).

**Zones** (colonne Zone du plan ; aussi dans `protocole.json` → `zone_cases`, et colonne `zone` de `reperes.csv`) :

| Zone | Côté | Cases |
|---|---|---|
| Z1 | RX1 | A1 B1 A2 B2 |
| Z2 | RX2 | A3 A4 B3 B4 |
| Z3 | RX3 | C3 C4 D3 D4 |
| Z4 | RX4 | C1 C2 D1 D2 |
| centre | S | à côté de l'émetteur, ≥ 50 cm |

**Pour l'équipe IA :**
- **Classe = préfixe du nom** : EMPTY vide · ST debout immobile · SI assis immobile · WA marche · SD s'asseoir · GU se lever · LD s'allonger · FA chute (`protocole.json` → `classe`, `zone`, `sens`).
- `RXn.csv` sont **recoupés exactement sur la prise** (20 s ou 60 s, ~1 800 trames à 90 trames/s) à partir de la 1re trame reçue. `summary.json` décrit l'enregistrement brut (durée + 5 s).
- Transitions (SD, GU, LD, FA) : top vocal à **8 s** (« Asseyez-vous », « Chutez vers l'avant »…), réaction ~1 s. `labels.csv` : état avant 0–8 s, action 8–12 s (chute 8–11 s, allonger 8–13 s), état après jusqu'à 20 s.

## Séance chutes (plan `ORDRE_PRISES_CHUTES.md`)

```
venv\Scripts\python.exe enregistrer_classe.py prises --montage S_milieu --plan ORDRE_PRISES_CHUTES.md
```

24 chutes (P1 FA_P1_06-13, P2 FA_P2_04-11, P3 FA_P3_01-08 : avant, côté gauche, côté droit, arrière, zones variées) + pièces vides **EMPTY_04 / EMPTY_05** (EMPTY_01-02 existent déjà).
Mêmes règles et même rangement que les prises courtes (`09_prises/<Px>/<PRISE>/`). Étiquettes : debout 0-8 s · chute 8-11 s · au_sol 11-20 s ; `sens` = avant / gauche / droit / arriere.
Les noms FA_P2_04-05 et FA_P3_01-05 figurent aussi dans le plan du matin : si on reprend ce plan, ces prises seront considérées comme faites (avec la zone de la séance chutes, notée dans `protocole.json`).

## Tests à l'aveugle (`10_test_aveugle/`)

`venv\Scripts\python.exe enregistrer_classe.py aveugle --montage S_milieu` : prises de 20 s **sans consigne** (`TEST_NNN`). Juste après, un petit modèle (`modele_prises.py`, numpy, k plus proches voisins appris sur `09_prises` + `01_vide`) donne la classe, le groupe (vide / immobile / marche / transition / chute) et la zone. La vérité est notée après coup dans `resultats.csv`.
Validation croisée au 07/12 (60 prises) : classe 42 %, groupe 62 %, zone 40 % (hasard : 12 % / 20 % / 20 %). C'est une référence de départ, pas le modèle de l'équipe IA.

## Positions à l'aveugle (`11_positions_aveugle/`)

`venv\Scripts\python.exe enregistrer_classe.py position --montage S_milieu` : **un seul enregistrement** de 235 s (`positions16_NNN`) : 16 cases **inconnues** (choisies librement, non notées), 10 s immobile sur chaque case, 5 s pour changer de case. Pas de modèle, pas de vérité.
`labels.csv` : `position` (detail 01 à 16, numéro d'ordre, pas la case) et `deplacement` (detail 01>02…). Options : `--positions`, `--duree-pos`, `--duree-depl`.

## Journal

| Heure | Bloc / prise | Remarque |
|---|---|---|
| | (test : voir `../CLASSE_2026-12-07/00_test/test_021`) | S déjà au milieu : 0–1,1 % de pertes, 98 % de trames communes |
| | localisation P1 A1-D4_4a3r_001 | enregistrée d'abord sous `CLASSE_2026-12-07/.../A1-D4_4a3r_002`, déplacée ici ; 209 s ; pertes 0,8 / 2,3 / 1,3 / 2,8 % ; 95 % communes |
| | vide_001 à 006 | 6 × 60 s, pièce vide avec S au milieu ; RX1 0,1–0,2 %, RX2–4 0,9–1,9 % de pertes, 96–97 % de trames communes |
| | 09_prises : EMPTY_01 → SI_P2_04 | 54 prises valides (EMPTY_01-02, P1 ×33, P2 n°1 à 21 sauf SD_P2_02). Refaites pendant la séance : voir `_rejets/` (non poussé) |
| | SD_P2_02 | RX4 : 0 trame → **à refaire** (mise de côté) ; la reprise commencera par elle, puis FA_P2_04 |
| | WA_P1_02 | RX4 à 77,8 trames/s (seuil 80) : gardée, légèrement dégradée |
| 12:30 | (00_test de l'ancien dossier, test_023-034) | après la pause : RX2 hors réseau, RX1 lent (ping 300-600 ms) → batteries RX1/RX2 échangées, RX2 relancé |
| 12:51-12:56 | 10_test_aveugle/TEST_001 à 006 | enregistrés avec `test` (copies de `00_test/test_001-006`, CSV recoupés sur 20 s). RX2 encore instable (pertes 11 / 18 / 11 / **55** / 2 / 29 %). Vérité à remplir dans `resultats.csv`. Le modèle répond « assis immobile, Z1 » pour les 6 : probablement un décalage du signal après les resets / changements de batterie (référence pièce vide du matin) → refaire 2 pièces vides avant d'autres tests |
| après-midi | 01_vide/vide_007, vide_008 | pièces vides après les resets de RX |
| après-midi | séance chutes : EMPTY_04, 24 chutes (FA_P1_06-13, FA_P2_04-11, FA_P3_01-08), EMPTY_05 | 26/26 complètes. **RX1 très faible sur les chutes de P1** (10 à 77 trames/s sur FA_P1_06-12, sur 90 attendues) et FA_P2_04/06/08/09 ; RX3 souvent 60-80 trames/s. P3 propre. Qualité par RX : `protocole.json` → `csv_decoupe` ; filtrer ou utiliser RX2-RX4 seuls pour les prises où RX1 < 80 trames/s |
| ~14:05-14:27 | 01_vide/vide_009-011 ; 02_localisation/P1/ordre1_001, ordre2_001, ordre3_001 | localisation 16 repères (même protocole que le 01/12 : 15 s immobile par repère, 5 s de marche ; ordres du plan §6), cette fois avec **S au milieu**. 315 s complets ; pertes ≤ 2,2 % (ordre 1), ≤ 4 % (ordre 2), RX1 6,4 % (ordre 3) ; 90-94 % de trames communes |
| après-midi | 11_positions_aveugle/positions16_001 (+ POS_001-002, essais 10 s) | 235 s complets, 16 cases inconnues. **RX1 : 47 % de pertes** (48 trames/s), RX3 10,6 % ; RX2/RX4 ok |
