# nosupervision-2026 — Transcription avec (presque) aucune supervision

| Champ | Valeur |
|---|---|
| Référence | Saebyeol Shin, Chao Wan, Zhenzhen Liu, Justin Lovelace, Daniel C. Lin, Kilian Q. Weinberger, John Thickstun (Cornell). *Music Transcription with (Almost) No Supervision*. arXiv:2605.24193, mai 2026. |
| Lien | https://arxiv.org/abs/2605.24193 |
| Lecture | partielle (résumé, §4, T1-T3) |
| Thème | axe fondation : données non appariées, transfert vers instrument nouveau |
| Pertinence | 2 |

## 1. Problème
Exploiter les masses d'audio et de partitions **non appariées** quand les paires alignées manquent.

## 2. Méthode
Traduction à cohérence de cycle audio ↔ partition ; une petite quantité de paires sert d'ancre.

## 3. Données et licences
MAESTRO (scindé en apparié / non apparié), GuitarSet.

## 4. Résultats chiffrés
MAESTRO, F1 trame : 1,6 h appariée seule **66,93** ; + 100× non apparié **75,45** ; supervision complète **87,43**.
L'audio non apparié apporte plus que les partitions non appariées (T2). Ajouter de l'audio de guitare **sans étiquette**
donne 64,81 F1 trame sur GuitarSet, mieux qu'une baseline supervisée hors domaine, sans dégrader le piano (T3).

## 5. Code, poids, licences
Non vérifiés.

## 6. Limites avouées
Instabilité de l'entraînement non supervisé pur (décalages de hauteur).

## 7. Applicable à piano2score
Axe fondation : le non apparié comble une partie de l'écart seulement (≈ 40 % ici) ; pertinent pour **ajouter un
instrument** à faible coût d'annotation, pas pour améliorer le piano.

## 8. Effort estimé
—
