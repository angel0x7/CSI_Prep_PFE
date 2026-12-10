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

## Échange des cartes RX1 et RX3 (09/12 vers 11h45)

Les cartes flashées « RX1 » (IP .201, MAC …a7:74) et « RX3 » (IP .203, MAC …af:d8) ont été **échangées de coin, sans reflash**.
Depuis, plus aucune perte sur aucune carte. **Règle conservée : le nom d'un RX dans les fichiers = son coin**
(RX1 = A1, RX2 = A4, RX3 = D4, RX4 = D1, comme les zones Z1-Z4). Pour la respecter, `enregistrer_classe.py` associe
maintenant chaque coin à l'IP de la carte qui s'y trouve (`IP_PAR_COIN` : RX1 <- .203, RX3 <- .201) et l'écrit dans
`protocole.json` → `cartes`. Les tests `test_001` à `test_010` de `S_milieu/` ont été faits AVANT l'échange (noms = coins).

Pour enregistrer avec un autre outil (`record_multi.py`, `temps_reel.py`), utiliser la même correspondance :
`--map 192.168.4.203=RX1 192.168.4.202=RX2 192.168.4.201=RX3 192.168.4.204=RX4`
