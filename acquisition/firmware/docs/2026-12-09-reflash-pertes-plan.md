# Reflash WISEE (pertes de trames) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** RX et point d'acces envoient les trames LLTF en binaire, 5 par paquet, sans retard cumule ; le PC les reconvertit en lignes CSI_DATA identiques pour que rien ne change en aval.

**Architecture:** Un module C pur `wisee_paquet.c` (empaquetage + regle d'envoi, testable sur PC avec gcc) utilise par `csi_recv_udp`. Cote PC, `wisee_csi/binary.py` encode/decode le meme format ; `record_multi.py` accepte texte ET binaire par datagramme et ecrit toujours des lignes CSI_DATA (len=128) dans RXn.txt. `export_csv.py`, `parser.py`, labels et CSV ne changent pas.

**Tech Stack:** ESP-IDF 5.5.5 (ESP32-S3, C), Python 3 + numpy, unittest, gcc (test hote).

**Spec:** `C:\Users\bouke\Documents\ING5\PFE\code\firmware\docs\2026-12-09-reflash-pertes-design.md`

Chemins (racine `C:\Users\bouke\Documents\ING5\PFE\code\`) : `FW = firmware/`, `PY = CSI_Prep_PFE/acquisition/python/`, `WI = wisee/` (copie de travail de PY utilisee sur le PC d'acquisition).

## Global Constraints

- Les 128 valeurs = les 128 PREMIERES valeurs de `info->buf`, chacune `(int16_t)(compensate_gain * info->buf[i])`, ordre ESP inchange (pas de remise en ordre dans le firmware).
- Format little-endian. Paquet = en-tete 8 o (`"WSE1"`, version u8 = 1, rx_id u8, n_trames u8 1..5, reserve u8) + n x trame 288 o. Taille max 1448 o.
- Trame = `seq u32, local_timestamp u32, sig_len u16, len_orig u16, rssi i8, noise_floor i8`, puis 16 x u8 dans cet ordre : `rate, sig_mode, mcs, cwb, smoothing, not_sounding, aggregation, stbc, fec_coding, sgi, ampdu_cnt, channel, secondary_channel, ant, first_word_invalid, n_valeurs(=128)`, 2 o de reserve, puis 128 x int16. Struct Python : `"<IIHHbb16B2x128h"`.
- Ligne reconstruite = exactement le format actuel du firmware (`CSI_DATA,<seq>,1a:00:00:00:00:00,<rssi>,<rate>,<sig_mode>,<mcs>,<cwb>,<smoothing>,<not_sounding>,<aggregation>,<stbc>,<fec_coding>,<sgi>,<noise_floor>,<ampdu_cnt>,<channel>,<secondary_channel>,<local_timestamp>,<ant>,<sig_len>,<sig_mode>,128,<first_word_invalid>,"[v0,...,v127]"`).
- Envoi : des que 5 trames OU 50 ms apres la 1re trame du lot. File de 32 trames ; pleine -> jeter la plus ancienne.
- S (csi_send), canal 11 HT40 secondaire en dessous, positions : INCHANGES.
- Nouveau mot de passe Wi-Fi : `WiseeCsi_0912` (AP + 4 RX + README). Point d'acces : 6 appareils max.
- Pas de commandes git par l'agent : Octavio commite (PY est dans le depot CSI_Prep_PFE ; FW et WI ne le sont pas).

## Review Focus

- Reflash partiel (anciens RX en texte + nouveaux en binaire en meme temps) : record_multi doit traiter chaque datagramme selon son format -> test `test_datagramme_mixte` (Task 1) + sim (Task 4).
- Datagramme tronque/corrompu (taille != 8 + n x 288, magic faux, n = 0 ou > 5) : ignore sans exception -> `test_paquet_corrompu` (Task 1).
- `secondary_channel = 2` : les valeurs restent en ordre brut et `lltf_standard_order` donne le meme resultat qu'avant -> `test_equivalence_vraies_lignes` (Task 1).
- S s'arrete au milieu d'un lot : le lot partiel doit partir apres 50 ms -> `test_regle_envoi` (Task 2, fonction C pure).
- `local_timestamp` proche de 2^32 : transmis tel quel (u32) -> valeur 4294967000 dans `test_aller_retour` (Task 1).

---

### Task 1: Decodeur/encodeur binaire Python

**Files:**
- Create: `PY/wisee_csi/binary.py`
- Test: `PY/tests/test_binary.py`

**Interfaces:**
- Produces:
  - `MAGIC = b"WSE1"`, `TAILLE_ENTETE = 8`, `TAILLE_TRAME = 288`, `N_VALEURS = 128`, `MAX_TRAMES = 5`
  - `encode_paquet(rx_id: int, trames: list[dict]) -> bytes` (dict : les champs de la trame + `"valeurs"` : 128 int)
  - `decode_paquet(data: bytes) -> list[str] | None` (lignes CSI_DATA sans `\n` ; None si ce n'est pas un paquet valide)
  - `trame_depuis_ligne(ligne: str) -> dict` (pour tests/simulateur : parse_line + 128 premieres valeurs)
  - `lignes_depuis_datagramme(data: bytes) -> tuple[bool, list[str]]` : (True, lignes) si binaire valide ; (False, []) sinon -> l'appelant traite alors le texte comme aujourd'hui.

- [ ] **Step 1: Tests**
  - `test_aller_retour` : 5 trames (seq 1..5, local_timestamp 4294967000, secondary_channel 2, valeurs `range(-64, 64)`), `decode_paquet(encode_paquet(3, t))` -> 5 lignes ; `parse_line` de chaque ligne : `meta["id"] == seq`, `meta["len"] == 128`, `meta["rx_state"] == meta["sig_mode"]`, `raw.tolist() == valeurs`. `len(encode_paquet(3, t)) == 1448`.
  - `test_equivalence_vraies_lignes` : 50 premieres lignes CSI_DATA de `PY/../../../wisee/data/CLASSE_2026-12-07_S_milieu/01_vide/vide_001/RX1.txt` (format `heure_PC<TAB>ligne` ; `skipTest` si absent). Pour chacune : `ligne_decodee = decode_paquet(encode_paquet(1, [trame_depuis_ligne(l)]))[0]` ; `lltf_standard_order(parse_line(decodee).raw, sec)` == `lltf_standard_order(parse_line(l).raw, sec)` et toutes les metas egales sauf `len`.
  - `test_paquet_corrompu` : `decode_paquet` renvoie None pour : `b""`, magic `b"XXXX"`, n_trames = 0, n_trames = 6, paquet de 1448 o tronque a 1000 o. `lignes_depuis_datagramme(b"CSI_DATA,...")` -> `(False, [])`.
  - `test_datagramme_mixte` : `lignes_depuis_datagramme` sur un paquet binaire puis sur une ligne texte : (True, 5 lignes) puis (False, []).
- [ ] **Step 2:** `cd PY && python -m unittest tests.test_binary -v` -> FAIL (module absent).
- [ ] **Step 3:** Implementer `binary.py` avec `struct` (`"<4sBBBB"` + `"<IIHHbb16B2x128h"`) ; reconstruction de la ligne via `format_line_s3` n'est PAS utilisable (ordre/champs differents) : ecrire la ligne avec l'ordre exact des Global Constraints.
- [ ] **Step 4:** meme commande -> PASS ; `python -m unittest discover tests` -> tout PASS.

### Task 2: Module C d'empaquetage + test hote

**Files:**
- Create: `FW/csi_recv_udp/main/wisee_paquet.h`, `FW/csi_recv_udp/main/wisee_paquet.c`
- Create: `FW/tests_hote/test_paquet.c`, `PY/tests/test_paquet_c.py`

**Interfaces:**
- Produces (C) :
  - `typedef struct __attribute__((packed)) {...} wse_trame_t;` (288 o, `_Static_assert`)
  - `size_t wse_ecrire_paquet(uint8_t *out, size_t cap, uint8_t rx_id, const wse_trame_t *trames, uint8_t n);` -> octets ecrits, 0 si n hors 1..5 ou cap trop petit
  - `bool wse_doit_envoyer(uint8_t n_en_attente, uint32_t age_ms);` -> `n >= 5 || (n > 0 && age_ms >= 50)`
- Consumes : format de Task 1.

- [ ] **Step 1:** `test_paquet.c` : remplit 5 trames (memes valeurs que `test_aller_retour`), ecrit le paquet dans le fichier passe en argument ; teste `wse_doit_envoyer` : (0,1000)->false, (1,49)->false, (1,50)->true, (5,0)->true ; code retour != 0 si echec.
- [ ] **Step 2:** `test_paquet_c.py` : `skipTest` si `gcc` absent ; compile `gcc -std=c11 -Wall -Werror -I FW/csi_recv_udp/main FW/tests_hote/test_paquet.c FW/csi_recv_udp/main/wisee_paquet.c -o <tmp>` ; execute ; `decode_paquet(contenu)` == lignes attendues de Task 1. Lancer -> FAIL.
- [ ] **Step 3:** Implementer `wisee_paquet.c` (memcpy, aucune dependance ESP-IDF).
- [ ] **Step 4:** `python -m unittest tests.test_paquet_c -v` -> PASS.

### Task 3: Firmware RX (csi_recv_udp)

**Files:**
- Modify: `FW/csi_recv_udp/main/app_main.c`, `FW/csi_recv_udp/main/CMakeLists.txt` (`SRCS "app_main.c" "wisee_paquet.c"`)

**Interfaces:**
- Consumes : `wse_trame_t`, `wse_ecrire_paquet`, `wse_doit_envoyer` (Task 2).

- [ ] **Step 1:** Reglages : `WISEE_PASSWORD "WiseeCsi_0912"`, `#define WISEE_FORMAT_TEXTE 0` (1 = ancien chemin texte conserve tel quel sous `#if`), `#define FILE_TRAMES 32`.
- [ ] **Step 2:** Callback : remplir un `wse_trame_t` (seq = `*(uint32_t *)(info->payload + 15)`, champs de `rx_ctrl`, `len_orig = info->len`, 128 valeurs compensees) ; `xQueueSend(q, &t, 0)` ; si echec : `xQueueReceive(q, &jetee, 0)`, `s_jetees_anciennes++`, puis `xQueueSend(q, &t, 0)` a nouveau.
- [ ] **Step 3:** `udp_task` : lot local de 5 trames + heure de la 1re ; `xQueueReceive` avec timeout 10 ms ; si `wse_doit_envoyer(n, age)` -> `wse_ecrire_paquet` puis `sendto` ; HELLO inchange.
- [ ] **Step 4:** Journal 5 s : ajouter RSSI vers l'AP (`esp_wifi_sta_get_ap_info`), paquets/s, `jetees anciennes` ; deconnexion : `Deconnecte (raison %d)` avec `((wifi_event_sta_disconnected_t *)data)->reason`.
- [ ] **Step 5:** `esp_wifi_set_protocol(WIFI_IF_STA, WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N)` avant `esp_wifi_start()`.
- [ ] **Step 6 (Octavio, PowerShell ESP-IDF):** `cd FW\csi_recv_udp ; idf.py build` -> `Project build complete`.

### Task 4: PC : record_multi + simulateur

**Files:**
- Modify: `PY/record_multi.py` (`udp_reader`), `PY/simulate_esp32.py`
- Test: `PY/tests/test_udp_binaire.py`
- Copier ensuite `record_multi.py`, `simulate_esp32.py`, `wisee_csi/binary.py` dans `WI/`.

**Interfaces:**
- Consumes : `lignes_depuis_datagramme`, `encode_paquet`, `trame_depuis_ligne` (Task 1).

- [ ] **Step 1:** Test : `simulate_esp32.py --binaire --rate 100 --scenario empty:6` vers 127.0.0.1 + `record_multi.py --udp <port> --map 127.0.0.1=RX1 --duration 5` dans un dossier temporaire -> `summary.json` RX1 `mean_fps > 80`, `bad_lines == 0`, `RX1.csv` lignes de 129 colonnes. Lancer -> FAIL (`--binaire` inconnu).
- [ ] **Step 2:** `udp_reader` : `ok, lignes = lignes_depuis_datagramme(data)` ; si ok : `q.put((name, now, l))` pour chaque ligne ; sinon chemin texte actuel.
- [ ] **Step 3:** `simulate_esp32.py --binaire` : lots de 5 lignes -> `encode_paquet(1, [trame_depuis_ligne(l) ...])`.
- [ ] **Step 4:** test -> PASS ; `python -m unittest discover tests` -> tout PASS ; copie vers `WI/` et `diff -q` vide.

### Task 5: Point d'acces (wisee_ap) + documentation

**Files:**
- Modify: `FW/wisee_ap/main/app_main.c`, `FW/README_UDP.md`

- [ ] **Step 1:** `WISEE_PASSWORD "WiseeCsi_0912"`, `MAX_STATIONS 6`, `esp_wifi_set_protocol(WIFI_IF_AP, WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N)`.
- [ ] **Step 2:** Au demarrage : `Demarrage (raison %d)` avec `esp_reset_reason()`. Toutes les 10 s : une ligne par appareil `MAC  RSSI` (`list.sta[i].mac`, `list.sta[i].rssi`).
- [ ] **Step 3:** README_UDP : nouveau mot de passe, format binaire (lien vers le design), placement de l'AP au centre sur secteur, procedure de flash ci-dessous, ligne a changer dans `temps_reel.py` pour l'equipe IA (`lignes_depuis_datagramme`).
- [ ] **Step 4 (Octavio):** `cd FW\wisee_ap ; idf.py build` -> OK.

### Task 6: Flash et validation (Octavio, avec l'agent)

- [ ] AP : `idf.py -p COMx flash monitor` -> `Point d'acces WISEE_CSI pret` + `Demarrage (raison 1)`.
- [ ] PC : oublier `WISEE_CSI`, se reconnecter avec `WiseeCsi_0912`.
- [ ] Pour RX = 1..4 : `RX_ID` dans app_main.c, `idf.py -p COMx flash monitor` -> `Connecte a WISEE_CSI, IP fixe 192.168.4.20x`, `CSI ~90/s`, `RSSI AP` affiche.
- [ ] Remettre chaque RX a sa place (marques au scotch), AP au centre pres de S, S inchange. Ordre d'allumage : AP, S, RX (piece vide).
- [ ] `enregistrer_classe.py test --montage S_milieu` -> 4 RX ≥ 88 trames/s, pertes < 3 %, trames communes > 95 %, retards medians ≈ 0 ms.
- [ ] Puis `vide` x 2 (nouvelle reference de gain).
- [ ] Commit (Octavio) dans CSI_Prep_PFE : `acquisition/python/wisee_csi/binary.py`, `record_multi.py`, `simulate_esp32.py`, tests.
