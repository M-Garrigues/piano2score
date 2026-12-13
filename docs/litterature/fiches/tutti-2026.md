# tutti-2026 — TUTTI : transcription audio → partition généralisable par données entièrement synthétiques

| Champ | Valeur |
|---|---|
| Référence | Jianhuai Hu, Yashan Wang, Shangda Wu, et al., Maosong Sun (Conservatoire central de Pékin, Tsinghua). *TUTTI: Toward Generalizable Audio-to-Score Transcription via Fully Synthesized Data*. arXiv:2609.00640 (ISMIR 2026, licence CC BY de l'article). |
| Lien | https://arxiv.org/abs/2609.00640 · code https://github.com/a-musiclover/TUTTI |
| Lecture | partielle (résumé, données, modèle) |
| Thème | A2S multi-instrument ; données synthétiques ; axe fondation |
| Pertinence | 2 |

## 1. Problème
Pas assez de paires audio-partition pour un A2S multi-instrument.

## 2. Méthode
Générateur symbolique de partitions + rendu (sfizz, banques SFZ) → TuttiCorpus ; modèle encodeur-décodeur de 88,9 M
paramètres ; alignement par `parangonar` pour l'évaluation.

## 3. Données et licences
**Code MIT ; TuttiCorpus CC BY-NC 4.0** (README du dépôt, vérifié).

## 4. Résultats chiffrés
Bon transfert vers des instruments non vus (résumé) ; chiffres non relus en détail.

## 5. Code, poids, licences
Voir 3.

## 6. Limites avouées
Non lues en détail.

## 7. Applicable à piano2score
Axe fondation et données : preuve qu'un pré-entraînement A2S **100 % synthétique** transfère ; le générateur (MIT)
peut produire nos propres données libres (le corpus, lui, est NC).

## 8. Effort estimé
Évaluation du générateur : 3-5 j.
