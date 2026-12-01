# Résultats — reconnaissance d'activité par CSI (données non apprises uniquement)

Modèle SkeletonTCN (CPU, ~214 k paramètres) · DATASET du 10/11 · 4 RX ESP32-S3 · mis à jour le 18/11/2026

## 1. Test en direct — 30 prises jamais vues par le modèle

Prises mises de côté : 9 assis, 10 chute, 8 debout, 3 marche (`holdout_prises.json`). Modèle `skeleton_tcn_holdout.pt`.
6 scénarios × 5 tirages = 30 enchaînements, analysés en temps réel (passé uniquement).

| Indicateur | Résultat |
|---|---|
| Accord avec la vérité | **90 %** (87 – 93 % selon le scénario) |
| Chutes alertées | **25 / 25** |
| Fausses alertes de chute | **0** |
| Changements d'état détectés | **115 / 135 (85 %)** |
| Délai médian de détection | **−0,1 à 0,5 s** |
| Démarrage sans décision | 3,1 s |

| Scénario | Accord | Changements détectés |
|---|---|---|
| marche → debout → marche → chute | 89 % | 20/25 |
| marche → assis → chute | 90 % | 15/20 |
| debout → marche → assis → debout → marche | 89 % | 20/20 |
| assis → marche → debout → chute | 93 % | 25/25 |
| marche → chute | 91 % | 10/15 |
| debout → assis → debout → marche → chute | 87 % | 25/30 |

## 2. Validation croisée — 149 prises réelles, 5 plis (test toujours sur des prises non vues)

| | Temps réel (causal) | Prise entière (8 s) |
|---|---|---|
| Prises bien classées | **98,0 % ± 2,7** | **98,0 % ± 2,7** |
| Instants bien classés | 94,1 % ± 2,5 | 93,7 % ± 3,0 |
| Instants, moyenne par classe | 83,2 % ± 2,8 | 89,9 % ± 4,3 |
| Chutes détectées | **50 / 50** | **50 / 50** |
| Erreur médiane sur l'instant de chute | 0,65 s | 0,53 s |

Taux de reconnaissance par état (instants) :

| | debout | assis | marche | chute (phase de 1,2 s) | au sol |
|---|---|---|---|---|---|
| Temps réel | 88 % | 97 % | 100 % | 31 % | 98 % |
| Prise entière | 88 % | 97 % | 100 % | 69 % | 95 % |

La phase « chute » est courte ; l'alerte se déclenche sur chute + au sol, d'où 50/50 malgré 31 %.

## Limites

- **Une seule séance, une seule salle, une seule personne** : aucun chiffre ne garantit le résultat dans une autre pièce.
- Test en direct : montages de prises (raccords artificiels) ; réglages du direct choisis sur ces montages.
- L'augmentation a pu mélanger la dynamique de prises de test dans l'entraînement (15 copies sur 476 au test en direct, aucune pour les chutes ; colonne « prise entière » de la CV concernée aussi). Colonne « temps réel » de la CV : sans augmentation, non concernée.
- Squelette 17 points et localisation : **pas de résultat sur données réelles** (aucune vérité terrain).
