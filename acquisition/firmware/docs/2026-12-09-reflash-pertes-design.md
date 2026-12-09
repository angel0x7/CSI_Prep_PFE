# Reflash WISEE pour reduire les pertes de trames — design (09/12/2026)

## Pourquoi
Pertes et decrochages des RX (RX3 le matin, RX1/RX2 ensuite), trames arrivant 10-16 s en retard,
cartes qui ne se reconnectent plus. Objectif : ~90 trames/s et < 3 % de pertes par RX, avec le
MEME placement et SANS changer ce que les modeles recoivent.

## Constats (code relu)
- Chaque trame = 1 ligne texte ~1,7 ko > MTU 1,5 ko : fragmentee en 2 paquets Wi-Fi (perte de l'un = perte de la trame).
- File RX de 12 lignes : quand elle est pleine on jette la NOUVELLE trame, on garde les anciennes
  -> avec une liaison lente, 12 x ~1,3 s = ~16 s de retard (mesure sur RX3/RX1).
- Valeurs envoyees = int16(compensate_gain * buf[i]) : peuvent depasser un octet.
- CSV : timestamp = horloge carte (local_timestamp) recalee une seule fois sur le PC.
- Point d'acces ESP32 : chaque trame passe 2 fois par radio (RX->AP, AP->PC). Pas de routeur disponible.
- S (csi_send) : ESP-NOW broadcast, compteur uint32, HT40 MCS0, ~91 trames/s. INCHANGE.

## Objectifs / non-objectifs / anti-objectifs
- Objectifs : moins de pertes, plus de retard cumule, diagnostic clair des deconnexions.
- Non-objectifs : changer S, le canal (11 HT40-), le placement, la cadence (a revoir apres simulation du 1er collegue).
- Anti-objectif : toute modification des 128 valeurs LLTF ou de leurs horodatages (les modeles ne doivent rien voir).

## Approches considerees
- A (retenue) : binaire sur le reseau, converti sur le PC en lignes CSI_DATA identiques (len=128).
  export_csv.py, parser.py, labels, CSV : inchanges. temps_reel.py : 1 ligne a changer (appel du decodeur).
- B : binaire de bout en bout (nouveau parser partout) : plus de code a changer chez l'equipe IA, aucun gain.
- C : texte LLTF seul (~0,6 ko, plus de fragmentation) sans regroupement : plus simple mais ~5x moins efficace que A.

## Decisions
RX (csi_recv_udp) :
- LLTF seul (128 valeurs, ordre ESP inchange + secondary_channel transmis) en int16, binaire.
- 5 trames par paquet UDP (en-tete 8 o + 5 x 288 o = 1448 o < 1472 o), envoi des que 5 trames ou 50 ms.
- File de TRAMES (32 = ~0,35 s) ; pleine -> on jette la plus ANCIENNE.
- Log : raison de chaque deconnexion, RSSI vers le point d'acces, compteurs (jetees anciennes, paquets, erreurs).
- 802.11b desactive (11g/n) pour l'envoi vers le PC. Option de compilation pour revenir au texte.
Point d'acces (wisee_ap) : 6 appareils max, nouveau mot de passe (RX + README), 11g/n,
liste des appareils + RSSI toutes les 10 s. Place au centre a cote de S, alimente sur secteur/PC.
PC : wisee_csi/binary.py (decodeur -> lignes CSI_DATA), record_multi.py accepte texte et binaire,
simulate_esp32.py --binaire, tests (aller-retour, equivalence avec de vraies lignes, test hote du C).

## Format binaire (little-endian)
Paquet : magic "WSE1" (4), version u8=1, rx_id u8, n_trames u8, reserve u8.
Trame (288 o) : seq u32 (compteur S), local_timestamp u32, sig_len u16, len_orig u16,
rssi i8, noise_floor i8, rate, sig_mode, mcs, cwb, smoothing, not_sounding, aggregation, stbc,
fec_coding, sgi, ampdu_cnt, channel, secondary_channel, ant, first_word_invalid (u8), n_valeurs u8 (=128),
reserve u8 x2 -> 32 o d'en-tete ; puis 128 x int16.

## Laisse au constructeur
Noms internes, taille exacte de pile, details du test hote.
