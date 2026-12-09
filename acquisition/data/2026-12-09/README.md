# 09/12/2026 – diagnostic des pertes et reflash des cartes

Montage **S au milieu** (identique au 07/12 : 4 RX aux coins du carré 4 × 4 m, S au centre). Seulement des **tests de
réception de 20 s** (`test_NNN`, étiquette `test`) : aucune prise d'activité ce jour-là.

| Dossier | Firmware | Tests |
|---|---|---|
| `S_milieu_ancien_firmware/` | texte (1 ligne CSI_DATA de 384 valeurs par paquet UDP) | test_001 à 017 (09h50 – 11h01) |
| `S_milieu/` | **binaire WSE1** (LLTF seul, 5 trames par paquet), reflashé vers 11h10 | test_001 à 004 (11h27 – 11h31) |

## Ce qui s'est passé

1. **Matin (ancien firmware)** : un RX différent décroche à chaque fois : RX3 (test_001-008 : 0 à 2 trames/s, trames
   arrivant 10 à 16 s en retard), puis RX1 et RX2 (test_009-017). RX4 reste à ~90 trames/s.
2. **Audit réseau** (`python/audit_reseau.ps1`) : liaison PC ↔ point d'accès parfaite (−42 dBm, 2 ms), aucun autre Wi-Fi
   visible, aucun programme parasite ; mais 3 RX sur 4 absents du réseau et une coupure du point d'accès à 10h14.
   Sur le plan réel, le point d'accès était à l'extérieur du carré, près de RX3 : RX1 et RX2 à ~6 m.
3. **Causes trouvées dans le firmware** : chaque trame (≈ 1,7 ko) dépassait la taille d'un paquet Wi-Fi et partait en
   2 morceaux ; la file d'attente gardait les vieilles trames (d'où les 10-16 s de retard).
4. **Reflash** (voir `../../firmware/docs/`) : format binaire, 5 trames par paquet de 1 448 o, file qui jette les plus
   anciennes, raison des déconnexions et RSSI vers le point d'accès dans le journal ; point d'accès limité à 6 appareils,
   nouveau mot de passe. S inchangé. Validation sur RX1 seul : 91,2 trames/s, 0 % de perte.
5. **Après reflash** : **RX2, RX3 et RX4 à 90-91 trames/s avec moins de 1,1 % de pertes** (contre jusqu'à 100 % le matin).
   **RX1 reste en dessous** (9 à 45 trames/s, retards de plusieurs secondes) : problème propre à RX1 ou à son
   emplacement (coin A1), en cours de diagnostic.

| Test (après reflash) | RX1 | RX2 | RX3 | RX4 |
|---|---|---|---|---|
| test_001 | 9,2 /s | 90,9 /s | 90,6 /s | 90,6 /s |
| test_002 | 45,1 /s | 90,9 /s | 90,6 /s | 90,5 /s |
| test_003 | 28,5 /s | 90,8 /s | 90,5 /s | 90,4 /s |
| test_004 | 33,5 /s | 91,1 /s | 90,6 /s | 90,1 /s |

Ces tests servent à documenter la qualité du réseau ; ils ne contiennent aucune activité à apprendre.

## Collecte n° 2 guidée à voix haute (après-midi, `S_milieu/`)

Enregistrée avec `Modèle Posture/collecte/collecte_chutes.py` (consignes dites par les haut-parleurs, aucune touche),
1 personne (sujet « ESSAI »), tapis au sol. **Les cartes RX1 et RX3 étaient échangées dans la pièce** : la collecte
les a remises dans l'ordre des coins par IP (`192.168.4.203=RX1`, `.201=RX3`, cf. `map` de `protocole.json`).

- `chute_001`…`chute_024` : prises de 35 s, top « chute » à 8 s. Départ en marchant / debout / de la chaise,
  5 sens (avant, arrière, gauche, droite, genoux), 5 zones. Après la chute (`apres` dans `protocole.json`) :
  A reste immobile au sol, B bouge au sol, C se relève lentement, D se relève et repart en marchant.
- Gestes qui ressemblent à une chute (25 s, action à 8 s) : `entree` (pièce vide puis entrée), `s-allonger`,
  `s-asseoir-sol`, `ramasser`, `s-asseoir` (s'asseoir sur la chaise puis se lever).
- `labels.csv` : phases étiquetées (`debout`, `marche`, `chute`, `au_sol`, `au_sol_mouvement`, `releve`, `entree`...).
- `summary.json` : pertes **estimées** depuis les écarts entre trames (les CSV n'ont pas de numéro de trame).

Tests en direct (`temps_reel_3rx.py --enregistrer`, IP par défaut, donc RX1 / RX3 échangés par rapport aux coins) :
`aveugle_001` (12:27, actions non notées) et `aveugle_002` (12:45, entrée vers 12:46:20, chute vers 12:47:30,
heures approximatives). L'enregistrement de 12:02 est écarté (fichiers corrompus).
Modèle entraîné sur ces données : branche `Maxime`, dossier `modele_chute_v2/`.
