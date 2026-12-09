# Interface WISEE : écran de veille de nuit (EHPAD)

```
python -m pip install streamlit plotly scikit-learn pandas numpy scipy
streamlit run interface/app.py
```

Puis ouvrir http://localhost:8501. Rien ne sort du PC. La première ouverture calcule tout le
scénario (environ 1 minute), les suivantes sont immédiates.

## Ce que voit le veilleur

Un écran de veille de nuit pour l'étage : un enregistrement réel est diffusé **comme un direct**
(horloge du poste, badge « EN DIRECT », le flux reboucle à la fin).

| Zone | Contenu |
|---|---|
| Barre du haut | heure, nombre d'alertes en cours |
| Chambres | la 101 (équipée, Mme B., résidente fictive) avec son état ; les autres « capteurs non installés » |
| Plan de la chambre | porte en haut ; point turquoise = au calme, orange = en mouvement ; **aucun point** si la chambre est vide ou si la position n'est pas assez sûre (le texte le dit) |
| Phrase principale | « Mme B. est au calme · au milieu de la chambre, à gauche », « se déplace », « n'est pas dans sa chambre »… |
| Alertes | hors de la chambre, capteurs muets |
| Journal de la nuit | sorties, retours, déplacements, pertes de signal, avec l'heure |

Pas d'affichage de chute, de respiration ni de rythme cardiaque : aucun n'est validé (pied de page).

Barre latérale (repliée, flèche en haut à gauche) :
- **Vitesse** : temps réel par défaut.
- **Mode démonstration** : vraie position (◇) et score depuis le début, pour le jury.
- **Écran technique** : chiffres et courbes de tout le scénario.

## Comment c'est calculé (`veille.py`)

Le rejeu utilise le calcul du vrai direct (`direct.py`, classe `Direct`) : on lui donne les trames
enregistrées dans leur ordre d'arrivée et on relève l'état toutes les 0,5 s.

Le scénario de la séance du 07/12, 15 h (émetteur au milieu) enchaîne :
1. 45 s de pièce vide (`vide_011`) : Mme B. n'est pas dans sa chambre ;
2. les ordres 1, 2 et 3 : elle va d'un endroit à l'autre de la chambre.

| Question | Méthode | Rien de ce qui est rejoué n'a servi à l'apprendre |
|---|---|---|
| Où est-elle ? | LDA sur l'amplitude moyenne, fenêtres de 2 s ; affichée si la probabilité ≥ 60 % | chaque ordre est rejoué avec un modèle appris sur les deux autres |
| Bouge-t-elle ? | indice de mouvement, seuil appris sur la calibration | idem |
| Est-elle dans la chambre ? | écart du spectre à la pièce vide (dB) au-dessus du seuil ; chambre déclarée vide après 10 s sans changement **si elle a été vue en dernier près de la porte** | pièce vide de référence : `vide_009`, `vide_010` |

Ces trois calculs sont dans `direct.py` : l'écran de veille et le direct font exactement la même chose.
L'ancien modèle « pièce vide » appris (forêt aléatoire) a été retiré : il ne reconnaissait la pièce
vide rejouée que 25 % du temps.

## Le direct (`direct.py`, page `direct.html`)

Pour tester avec les capteurs et régler le montage (port 8502, à part de Streamlit) :

```
python interface/direct.py --campagne CLASSE_<date>_<montage> --coins RX1=D4 RX3=A1 --enregistrer
```

- La page s'ouvre toute seule dans le navigateur quand le modèle est prêt (`--sans-navigateur` sinon).
- Le modèle apprend au démarrage sur les prises « ordre » de la campagne : il faut une calibration
  **du jour, avec le même montage** (voir `acquisition/PROTOCOLE_LOCALISATION.md`).
- `--coins` : coin de chaque RX sur le plan, s'il diffère du 07/12 (RX1 A1, RX2 D1, RX3 D4, RX4 A4).
  Depuis le 09/12, RX1 et RX3 sont échangés : `--coins RX1=D4 RX3=A1`.
- PC connecté au Wi-Fi `WISEE_CSI` (mot de passe `WiseeCsi_0912`). Les RX en firmware binaire WSE1
  (depuis le 09/12) et en ancien format texte sont lus tous les deux.

Calibration seul, guidée à la voix (environ 35 min : test, pièce vide, ordres 1-2-3, pièce vide,
ordre 4 = séquence mystère), puis direct :

```
python acquisition/python/seance_localisation.py --montage S_milieu_b --sujet P1 --racine <dépôt>/acquisition/data
python interface/direct.py --campagne CLASSE_<date>_S_milieu_b --coins RX1=D4 RX3=A1 --enregistrer
```

Exemple avec la calibration du 09/12, 15 h (dans le dépôt) :
`python interface/direct.py --campagne CLASSE_2026-12-09_S_milieu_b --coins RX1=D4 RX3=A1`.

Même plan que l'écran de veille, plus ce qu'il faut pour améliorer le montage :
- les 4 lignes émetteur → RX, qui s'épaississent et passent à l'orange quand on les coupe,
  avec leur baisse en dB ;
- par récepteur : trames/s, écart de RSSI à la calibration (> 3 dB : le montage a bougé),
  écart à la pièce vide et baisse (dB) ;
- un diagnostic en clair (RX qui perd ses trames, montage qui a bougé, pas de pièce vide enregistrée) ;
- la recalibration rapide par les 4 coins.

Sans matériel : `--calib ordre1_001 ordre2_001 --rejeu 02_localisation/P1/ordre3_001`.

## Résultats mesurés sur ce scénario (écran technique)

| | |
|---|---|
| Chambre vide reconnue | 100 % |
| Fausse « chambre vide » alors qu'elle est là | 2,6 % du temps (immobile sur A3, B4, B1, D3, C2) |
| Position affichée quand elle est debout | 89 % du temps |
| Position juste quand elle est affichée | 74 % (case de 1 m), 81 % (quart de chambre) |

## Résultats de localisation du 09/12 (modèle `direct.py`, séquences jamais vues à l'entraînement)

| Séance | Calibration | Test | Cases justes | Zones justes | Top 3 |
|---|---|---|---|---|---|
| 09/12 matin (`CLASSE_2026-12-09_S_milieu`, branche `michael`) | ordres 1-4 | mystère 1, 12 h 50 | **14/16** | 16/16 | 16/16 |
| 09/12 15 h (`CLASSE_2026-12-09_S_milieu_b`) | ordres 1-3 | ordre 4 | **11/16** | 13/16 | 15/16 |
| 09/12 après la pause (montage touché : RX4 +7 dB) | ordres 1-4 seuls | mystère 2, 14 h 09 | 4/16 | 6/16 | – |
| idem | ordres 1-4 recalés par l'ordre 5 + ordre 5 | mystère 2 | 12/16 | 14/16 | 14/16 |

Validation croisée (un ordre testé, appris sur les autres) : 1 ordre de calibration ≈ 55-64 % de
fenêtres justes, 2 ordres ≈ 71-84 %, 3 ordres ≈ 85 %. Cases les moins bien reconnues (3 séances) :
A4, A3, B2, C2, B1, C1 ; erreurs typiques : une case du centre prise pour le coin de la même diagonale
(C3 → D4, C2 → D1, B2 → A1).

Si un RX bouge après la calibration (RSSI à plus de 3 dB dans le tableau), le modèle répond n'importe
quoi avec assurance (09/12, 16 h : « C3 à 100 % » où qu'on soit) : remettre le RX en place,
essayer la recalibration rapide des 4 coins, sinon refaire une calibration.

## Limites

- Ce n'est pas un vrai direct : pour le direct avec les capteurs, utiliser `direct.py`.
- Un seul montage, une seule personne (P1), des arrêts de 15 s : une personne immobile plus longtemps
  sur une case où le signal change peu pourrait être déclarée sortie.
- `moteur.py` et `tableau.html` sont l'ancienne version de l'interface et ne servent plus.
