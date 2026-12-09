# Prises – salle vide du 07/12

Montage : 4 RX aux coins du carré 4 × 4 m, émetteur S au centre (~1-1,2 m de haut), point d'accès dehors. **Ne jamais toucher aux cartes.**

Commande (une prise = une ligne) :

```
python record_multi.py --udp 5005 --map 192.168.4.201=RX1 192.168.4.202=RX2 192.168.4.203=RX3 192.168.4.204=RX4 --duration <DURÉE> --outdir ../data/SALLE_2026-12-07 --name <PRISE> --note "<zone, sens...>"
```

Zones : Z1 à Z4 = un quart du carré chacun, centre = à côté de l'émetteur (≥ 50 cm). Déplacer chaise / matelas selon la colonne Zone.

| Zone | Côté | Cases |
|---|---|---|
| Z1 | RX1 | A1 B1 A2 B2 |
| Z2 | RX2 | A3 A4 B3 B4 |
| Z3 | RX3 | C3 C4 D3 D4 |
| Z4 | RX4 | C1 C2 D1 D2 |
| centre | émetteur S | à côté de S, à 50 cm minimum |

(Définition des zones ajoutée le 07/12 pendant la séance : elle n'était pas écrite au départ.)

## Début de séance

| # | Prise | Posture | Ce qu'il faut faire | Durée | Zone | ✓ |
|---|---|---|---|---|---|---|
| 1 | EMPTY_01 | Pièce vide | Tout le monde hors du carré, l'opérateur reste au PC sans bouger. 60 s. | 60 s | — | |
| 2 | EMPTY_02 | Pièce vide | Tout le monde hors du carré, l'opérateur reste au PC sans bouger. 60 s. | 60 s | — | |

## Personne P1 (33 prises, ~25 min)

| # | Prise | Posture | Ce qu'il faut faire | Durée | Zone | ✓ |
|---|---|---|---|---|---|---|
| 1 | SD_P1_01 | S'asseoir | Debout immobile → s'assoit sur la chaise vers 8-10 s → reste assis. | 20 s | centre | |
| 2 | FA_P1_01 | Chute | Debout immobile → chute en avant sur le matelas vers 8-10 s → reste au sol jusqu'à la fin. | 20 s | centre | |
| 3 | LD_P1_01 | S'allonger | Debout ou assis → s'allonge sur le matelas vers 8-10 s → reste allongé. | 20 s | centre | |
| 4 | LD_P1_02 | S'allonger | Debout ou assis → s'allonge sur le matelas vers 8-10 s → reste allongé. | 20 s | Z1 | |
| 5 | GU_P1_01 | Se lever | Assis immobile → se lève vers 8-10 s → reste debout. | 20 s | Z1 | |
| 6 | WA_P1_01 | Marcher | Marche (allers-retours) dès le début et pendant les 20 s. | 20 s | Z1 | |
| 7 | SD_P1_02 | S'asseoir | Debout immobile → s'assoit sur la chaise vers 8-10 s → reste assis. | 20 s | Z2 | |
| 8 | GU_P1_02 | Se lever | Assis immobile → se lève vers 8-10 s → reste debout. | 20 s | Z2 | |
| 9 | ST_P1_01 | Debout immobile | Déjà debout avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | Z2 | |
| 10 | LD_P1_03 | S'allonger | Debout ou assis → s'allonge sur le matelas vers 8-10 s → reste allongé. | 20 s | Z3 | |
| 11 | WA_P1_02 | Marcher | Marche (allers-retours) dès le début et pendant les 20 s. | 20 s | Z3 | |
| 12 | SI_P1_01 | Assis immobile | Déjà assis avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | Z3 | |
| 13 | FA_P1_02 | Chute | Debout immobile → chute sur le côté sur le matelas vers 8-10 s → reste au sol jusqu'à la fin. | 20 s | Z4 | |
| 14 | WA_P1_03 | Marcher | Marche (allers-retours) dès le début et pendant les 20 s. | 20 s | Z4 | |
| 15 | ST_P1_02 | Debout immobile | Déjà debout avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | Z4 | |
| 16 | GU_P1_03 | Se lever | Assis immobile → se lève vers 8-10 s → reste debout. | 20 s | centre | |
| 17 | WA_P1_04 | Marcher | Marche (allers-retours) dès le début et pendant les 20 s. | 20 s | centre | |
| 18 | SD_P1_03 | S'asseoir | Debout immobile → s'assoit sur la chaise vers 8-10 s → reste assis. | 20 s | centre | |
| 19 | FA_P1_03 | Chute | Debout immobile → chute en arrière sur le matelas vers 8-10 s → reste au sol jusqu'à la fin. | 20 s | Z1 | |
| 20 | SI_P1_02 | Assis immobile | Déjà assis avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | Z1 | |
| 21 | ST_P1_03 | Debout immobile | Déjà debout avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | Z1 | |
| 22 | SD_P1_04 | S'asseoir | Debout immobile → s'assoit sur la chaise vers 8-10 s → reste assis. | 20 s | Z2 | |
| 23 | SD_P1_05 | S'asseoir | Debout immobile → s'assoit sur la chaise vers 8-10 s → reste assis. | 20 s | Z2 | |
| 24 | ST_P1_04 | Debout immobile | Déjà debout avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | Z2 | |
| 25 | FA_P1_04 | Chute | Debout immobile → chute en avant sur le matelas vers 8-10 s → reste au sol jusqu'à la fin. | 20 s | Z3 | |
| 26 | FA_P1_05 | Chute | Debout immobile → chute sur le côté sur le matelas vers 8-10 s → reste au sol jusqu'à la fin. | 20 s | Z3 | |
| 27 | ST_P1_05 | Debout immobile | Déjà debout avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | Z3 | |
| 28 | SI_P1_03 | Assis immobile | Déjà assis avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | Z4 | |
| 29 | WA_P1_05 | Marcher | Marche (allers-retours) dès le début et pendant les 20 s. | 20 s | Z4 | |
| 30 | SI_P1_04 | Assis immobile | Déjà assis avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | Z4 | |
| 31 | SI_P1_05 | Assis immobile | Déjà assis avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | centre | |
| 32 | GU_P1_04 | Se lever | Assis immobile → se lève vers 8-10 s → reste debout. | 20 s | centre | |
| 33 | GU_P1_05 | Se lever | Assis immobile → se lève vers 8-10 s → reste debout. | 20 s | centre | |

## Personne P2 (33 prises, ~25 min)

| # | Prise | Posture | Ce qu'il faut faire | Durée | Zone | ✓ |
|---|---|---|---|---|---|---|
| 1 | LD_P2_01 | S'allonger | Debout ou assis → s'allonge sur le matelas vers 8-10 s → reste allongé. | 20 s | centre | |
| 2 | LD_P2_02 | S'allonger | Debout ou assis → s'allonge sur le matelas vers 8-10 s → reste allongé. | 20 s | centre | |
| 3 | FA_P2_01 | Chute | Debout immobile → chute en avant sur le matelas vers 8-10 s → reste au sol jusqu'à la fin. | 20 s | centre | |
| 4 | SI_P2_01 | Assis immobile | Déjà assis avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | Z1 | |
| 5 | FA_P2_02 | Chute | Debout immobile → chute sur le côté sur le matelas vers 8-10 s → reste au sol jusqu'à la fin. | 20 s | Z1 | |
| 6 | LD_P2_03 | S'allonger | Debout ou assis → s'allonge sur le matelas vers 8-10 s → reste allongé. | 20 s | Z1 | |
| 7 | SD_P2_01 | S'asseoir | Debout immobile → s'assoit sur la chaise vers 8-10 s → reste assis. | 20 s | Z2 | |
| 8 | ST_P2_01 | Debout immobile | Déjà debout avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | Z2 | |
| 9 | GU_P2_01 | Se lever | Assis immobile → se lève vers 8-10 s → reste debout. | 20 s | Z2 | |
| 10 | SI_P2_02 | Assis immobile | Déjà assis avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | Z3 | |
| 11 | ST_P2_02 | Debout immobile | Déjà debout avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | Z3 | |
| 12 | SI_P2_03 | Assis immobile | Déjà assis avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | Z3 | |
| 13 | WA_P2_01 | Marcher | Marche (allers-retours) dès le début et pendant les 20 s. | 20 s | Z4 | |
| 14 | GU_P2_02 | Se lever | Assis immobile → se lève vers 8-10 s → reste debout. | 20 s | Z4 | |
| 15 | FA_P2_03 | Chute | Debout immobile → chute en arrière sur le matelas vers 8-10 s → reste au sol jusqu'à la fin. | 20 s | Z4 | |
| 16 | WA_P2_02 | Marcher | Marche (allers-retours) dès le début et pendant les 20 s. | 20 s | centre | |
| 17 | GU_P2_03 | Se lever | Assis immobile → se lève vers 8-10 s → reste debout. | 20 s | centre | |
| 18 | SD_P2_02 | S'asseoir | Debout immobile → s'assoit sur la chaise vers 8-10 s → reste assis. | 20 s | centre | |
| 19 | WA_P2_03 | Marcher | Marche (allers-retours) dès le début et pendant les 20 s. | 20 s | Z1 | |
| 20 | SI_P2_04 | Assis immobile | Déjà assis avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | Z1 | |
| 21 | FA_P2_04 | Chute | Debout immobile → chute en avant sur le matelas vers 8-10 s → reste au sol jusqu'à la fin. | 20 s | Z1 | |
| 22 | ST_P2_03 | Debout immobile | Déjà debout avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | Z2 | |
| 23 | WA_P2_04 | Marcher | Marche (allers-retours) dès le début et pendant les 20 s. | 20 s | Z2 | |
| 24 | FA_P2_05 | Chute | Debout immobile → chute sur le côté sur le matelas vers 8-10 s → reste au sol jusqu'à la fin. | 20 s | Z2 | |
| 25 | ST_P2_04 | Debout immobile | Déjà debout avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | Z3 | |
| 26 | SI_P2_05 | Assis immobile | Déjà assis avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | Z3 | |
| 27 | WA_P2_05 | Marcher | Marche (allers-retours) dès le début et pendant les 20 s. | 20 s | Z3 | |
| 28 | GU_P2_04 | Se lever | Assis immobile → se lève vers 8-10 s → reste debout. | 20 s | Z4 | |
| 29 | SD_P2_03 | S'asseoir | Debout immobile → s'assoit sur la chaise vers 8-10 s → reste assis. | 20 s | Z4 | |
| 30 | SD_P2_04 | S'asseoir | Debout immobile → s'assoit sur la chaise vers 8-10 s → reste assis. | 20 s | Z4 | |
| 31 | GU_P2_05 | Se lever | Assis immobile → se lève vers 8-10 s → reste debout. | 20 s | centre | |
| 32 | ST_P2_05 | Debout immobile | Déjà debout avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | centre | |
| 33 | SD_P2_05 | S'asseoir | Debout immobile → s'assoit sur la chaise vers 8-10 s → reste assis. | 20 s | centre | |

## Personne P3 (33 prises, ~25 min)

| # | Prise | Posture | Ce qu'il faut faire | Durée | Zone | ✓ |
|---|---|---|---|---|---|---|
| 1 | ST_P3_01 | Debout immobile | Déjà debout avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | centre | |
| 2 | GU_P3_01 | Se lever | Assis immobile → se lève vers 8-10 s → reste debout. | 20 s | centre | |
| 3 | GU_P3_02 | Se lever | Assis immobile → se lève vers 8-10 s → reste debout. | 20 s | centre | |
| 4 | SI_P3_01 | Assis immobile | Déjà assis avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | Z1 | |
| 5 | FA_P3_01 | Chute | Debout immobile → chute en avant sur le matelas vers 8-10 s → reste au sol jusqu'à la fin. | 20 s | Z1 | |
| 6 | WA_P3_01 | Marcher | Marche (allers-retours) dès le début et pendant les 20 s. | 20 s | Z1 | |
| 7 | LD_P3_01 | S'allonger | Debout ou assis → s'allonge sur le matelas vers 8-10 s → reste allongé. | 20 s | Z2 | |
| 8 | SD_P3_01 | S'asseoir | Debout immobile → s'assoit sur la chaise vers 8-10 s → reste assis. | 20 s | Z2 | |
| 9 | LD_P3_02 | S'allonger | Debout ou assis → s'allonge sur le matelas vers 8-10 s → reste allongé. | 20 s | Z2 | |
| 10 | GU_P3_03 | Se lever | Assis immobile → se lève vers 8-10 s → reste debout. | 20 s | Z3 | |
| 11 | WA_P3_02 | Marcher | Marche (allers-retours) dès le début et pendant les 20 s. | 20 s | Z3 | |
| 12 | SI_P3_02 | Assis immobile | Déjà assis avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | Z3 | |
| 13 | SD_P3_02 | S'asseoir | Debout immobile → s'assoit sur la chaise vers 8-10 s → reste assis. | 20 s | Z4 | |
| 14 | LD_P3_03 | S'allonger | Debout ou assis → s'allonge sur le matelas vers 8-10 s → reste allongé. | 20 s | Z4 | |
| 15 | SI_P3_03 | Assis immobile | Déjà assis avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | Z4 | |
| 16 | ST_P3_02 | Debout immobile | Déjà debout avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | centre | |
| 17 | ST_P3_03 | Debout immobile | Déjà debout avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | centre | |
| 18 | WA_P3_03 | Marcher | Marche (allers-retours) dès le début et pendant les 20 s. | 20 s | centre | |
| 19 | GU_P3_04 | Se lever | Assis immobile → se lève vers 8-10 s → reste debout. | 20 s | Z1 | |
| 20 | SD_P3_03 | S'asseoir | Debout immobile → s'assoit sur la chaise vers 8-10 s → reste assis. | 20 s | Z1 | |
| 21 | WA_P3_04 | Marcher | Marche (allers-retours) dès le début et pendant les 20 s. | 20 s | Z1 | |
| 22 | GU_P3_05 | Se lever | Assis immobile → se lève vers 8-10 s → reste debout. | 20 s | Z2 | |
| 23 | SD_P3_04 | S'asseoir | Debout immobile → s'assoit sur la chaise vers 8-10 s → reste assis. | 20 s | Z2 | |
| 24 | FA_P3_02 | Chute | Debout immobile → chute sur le côté sur le matelas vers 8-10 s → reste au sol jusqu'à la fin. | 20 s | Z2 | |
| 25 | FA_P3_03 | Chute | Debout immobile → chute en arrière sur le matelas vers 8-10 s → reste au sol jusqu'à la fin. | 20 s | Z3 | |
| 26 | FA_P3_04 | Chute | Debout immobile → chute en avant sur le matelas vers 8-10 s → reste au sol jusqu'à la fin. | 20 s | Z3 | |
| 27 | SD_P3_05 | S'asseoir | Debout immobile → s'assoit sur la chaise vers 8-10 s → reste assis. | 20 s | Z3 | |
| 28 | ST_P3_04 | Debout immobile | Déjà debout avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | Z4 | |
| 29 | ST_P3_05 | Debout immobile | Déjà debout avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | Z4 | |
| 30 | SI_P3_04 | Assis immobile | Déjà assis avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | Z4 | |
| 31 | SI_P3_05 | Assis immobile | Déjà assis avant le lancement, ne bouge pas pendant 20 s (respire normalement). | 20 s | centre | |
| 32 | WA_P3_05 | Marcher | Marche (allers-retours) dès le début et pendant les 20 s. | 20 s | centre | |
| 33 | FA_P3_05 | Chute | Debout immobile → chute sur le côté sur le matelas vers 8-10 s → reste au sol jusqu'à la fin. | 20 s | centre | |

## Fin de séance

| # | Prise | Posture | Ce qu'il faut faire | Durée | Zone | ✓ |
|---|---|---|---|---|---|---|
| 1 | EMPTY_03 | Pièce vide | Tout le monde hors du carré, l'opérateur reste au PC sans bouger. 60 s. | 60 s | — | |
